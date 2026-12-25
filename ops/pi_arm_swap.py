#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""On the Pi test bed, run the receiver the day calls for: our Go decoder or the Python port.

WHY THIS EXISTS
---------------
The #514 port comparison (`docs/PI4-TESTBED-DESIGN.md` §5) has one stick, so the two receivers
take turns: eight scored days, midnight to midnight in prod's time zone, in the order Go, port,
port, Go, port, Go, Go, port. Only one program can hold the stick. This script decides which arm
today belongs to, stops the other, starts the right one, and writes down what it did. A systemd
timer runs it at midnight and after every boot (`ops/pi-arm-swap.timer`). It is never run on
prod and reaches nothing but this Pi.

THE TWO ARMS
------------
  go    our image, as `docs/QUICKSTART.md` installs it: the container `weewx-rtldavis`, started
        with `docker compose up -d` in --go-dir and ended with `docker kill` (DEC-0008).
  port  stock WeeWX with the port, as the systemd unit `weewx`. Disable it once
        (`systemctl disable weewx`) so that a boot starts nothing before this script decides.

USAGE (as root, on the Pi)
--------------------------
  pi_arm_swap.py plan 2027-01-12    # the first scored day; every day before it is Go (burn-in)
  pi_arm_swap.py status             # the plan, today's arm, what is running
  pi_arm_swap.py ensure             # make today's arm the one running (the timer's command)

After the eighth day `ensure` changes nothing. Each `ensure` appends one JSON line to
<state-dir>/swap.jsonl: the local time, the day's arm, what was running, what it did, the boot
id, and for each receiver process its CPU seconds, its age and its peak memory. `ops/ab_compare.py`
reads that file for the reported CPU and memory figures and to see a reboot inside a scored day.

EXIT
----
0 done or nothing to do, 1 a start or stop command failed, 2 no plan or a bad date.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
from zoneinfo import ZoneInfo

# The order the design fixes. A test checks it against ab_compare.ORDER.
ORDER = ("go", "port", "port", "go", "port", "go", "go", "port")
TZ = "America/New_York"
CONTAINER = "weewx-rtldavis"
PORT_UNIT = "weewx"
PROC_NAMES = ("weewxd", "rtldavis")


def arm_for(day: dt.date, first: dt.date) -> str | None:
    """The arm a calendar day belongs to; None once the eight days are over."""
    i = (day - first).days
    if i < 0:
        return "go"                    # burn-in
    return ORDER[i] if i < len(ORDER) else None


class Shell:
    """The commands this script runs. Tests replace it."""

    def run(self, cmd: list[str], cwd: str | None = None) -> tuple[int, str]:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=180)
        return p.returncode, (p.stdout + p.stderr).strip()


def running(sh: Shell) -> dict[str, bool]:
    rc, out = sh.run(["docker", "inspect", "-f", "{{.State.Running}}", CONTAINER])
    go = rc == 0 and out.strip() == "true"
    rc, _ = sh.run(["systemctl", "is-active", "--quiet", PORT_UNIT])
    return {"go": go, "port": rc == 0}


def proc_usage(proc_root: str = "/proc") -> list[dict]:
    """CPU seconds, age and peak memory of each receiver process, read from /proc."""
    ticks = os.sysconf("SC_CLK_TCK")
    try:
        with open(os.path.join(proc_root, "uptime")) as fh:
            uptime = float(fh.read().split()[0])
    except OSError:
        return []
    out = []
    for pid in sorted(p for p in os.listdir(proc_root) if p.isdigit()):
        base = os.path.join(proc_root, pid)
        try:
            with open(os.path.join(base, "cmdline"), "rb") as fb:
                args = [a.decode("utf-8", "replace") for a in fb.read().split(b"\0") if a]
            with open(os.path.join(base, "stat")) as fh:
                stat = fh.read()
            with open(os.path.join(base, "status")) as fh:
                status = fh.read()
        except OSError:
            continue                    # the process ended, or it is not ours to read
        name = next((n for n in PROC_NAMES
                     if any(os.path.basename(a) in (n, n + ".py") for a in args[:2])), None)
        if name is None:
            continue
        # Fields after the "(comm)" entry, which may hold spaces: utime is the 14th field
        # overall, stime the 15th, starttime the 22nd.
        f = stat.rsplit(")", 1)[1].split()
        hwm = next((int(line.split()[1]) for line in status.splitlines()
                    if line.startswith("VmHWM:")), 0)
        out.append({"name": name, "pid": int(pid),
                    "cpu_s": round((int(f[11]) + int(f[12])) / ticks, 2),
                    "elapsed_s": round(uptime - int(f[19]) / ticks, 1),
                    "hwm_kb": hwm})
    return out


def boot_id(proc_root: str = "/proc") -> str:
    try:
        with open(os.path.join(proc_root, "sys/kernel/random/boot_id")) as fh:
            return fh.read().strip()
    except OSError:
        return "?"


def ensure(sh: Shell, state_dir: str, go_dir: str, now: dt.datetime,
           proc_root: str = "/proc") -> int:
    plan_path = os.path.join(state_dir, "plan.json")
    try:
        with open(plan_path) as fh:
            first = dt.date.fromisoformat(json.load(fh)["first_day"])
    except (OSError, ValueError, KeyError) as e:
        print("pi_arm_swap: no usable plan at %s (%s); run `plan` first" % (plan_path, e),
              file=sys.stderr)
        return 2
    want = arm_for(now.date(), first)
    was = running(sh)
    did: list[dict] = []
    rec = {"local": now.strftime("%Y-%m-%d %H:%M:%S"), "want": want,
           "running": "+".join(k for k, v in was.items() if v) or None,
           "boot_id": boot_id(proc_root), "procs": proc_usage(proc_root), "did": did}
    rc = 0
    if want is not None:
        # Stop the other arm first: only one program can hold the stick.
        stop = {"go": ["docker", "kill", CONTAINER], "port": ["systemctl", "stop", PORT_UNIT]}
        start = {"go": (["docker", "compose", "up", "-d"], go_dir),
                 "port": (["systemctl", "start", PORT_UNIT], None)}
        other = "port" if want == "go" else "go"
        steps: list[tuple[str, list[str], str | None]] = []
        if was[other]:
            steps.append(("stop " + other, stop[other], None))
        if not was[want]:
            steps.append(("start " + want, start[want][0], start[want][1]))
        for what, cmd, cwd in steps:
            code, out = sh.run(cmd, cwd)
            did.append({"step": what, "rc": code, "out": out[-300:]})
            if code != 0:
                rc = 1
                print("pi_arm_swap: %s failed (exit %d): %s" % (what, code, out[-300:]),
                      file=sys.stderr)
                break
    os.makedirs(state_dir, exist_ok=True)
    with open(os.path.join(state_dir, "swap.jsonl"), "a") as fh:
        fh.write(json.dumps(rec, sort_keys=True) + "\n")
    print("pi_arm_swap: %s: today is %s, was running %s, did %s" % (
        rec["local"], want or "after the run (no change)", rec["running"] or "nothing",
        ", ".join(d["step"] for d in did) or "nothing"))
    return rc


def main(argv: list[str] | None = None, sh: Shell | None = None,
         now: dt.datetime | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=("plan", "status", "ensure"))
    ap.add_argument("first_day", nargs="?", help="for `plan`: the first scored day, YYYY-MM-DD")
    ap.add_argument("--state-dir", default="/var/lib/pi-arm-swap")
    ap.add_argument("--go-dir", default="/home/pi/weewx",
                    help="the folder docs/QUICKSTART.md made, holding docker-compose.yml")
    a = ap.parse_args(argv)
    sh = sh or Shell()
    now = now or dt.datetime.now(ZoneInfo(TZ)).replace(tzinfo=None)
    plan_path = os.path.join(a.state_dir, "plan.json")
    if a.cmd == "plan":
        try:
            first = dt.date.fromisoformat(a.first_day or "")
        except ValueError:
            print("pi_arm_swap: plan needs the first scored day as YYYY-MM-DD", file=sys.stderr)
            return 2
        os.makedirs(a.state_dir, exist_ok=True)
        with open(plan_path, "w") as fh:
            json.dump({"first_day": first.isoformat()}, fh)
        a.cmd = "status"
    if a.cmd == "status":
        try:
            with open(plan_path) as fh:
                first = dt.date.fromisoformat(json.load(fh)["first_day"])
        except (OSError, ValueError, KeyError):
            print("pi_arm_swap: no plan at %s" % plan_path, file=sys.stderr)
            return 2
        print("burn-in (go) until %s; then, midnight to midnight %s:" % (first, TZ))
        for i, arm in enumerate(ORDER):
            day = first + dt.timedelta(days=i)
            print("  day %d  %s  %-4s%s" % (i + 1, day, arm, "  <- today" if day == now.date() else ""))
        was = running(sh)
        print("today %s: %s; running now: %s" % (
            now.date(), arm_for(now.date(), first) or "after the run",
            "+".join(k for k, v in was.items() if v) or "nothing"))
        return 0
    return ensure(sh, a.state_dir, a.go_dir, now)


if __name__ == "__main__":
    sys.exit(main())
