"""Offline tests for ops/pi_arm_swap.py, the Pi test bed's midnight receiver swap.

Only one program can hold the stick. A swap that starts the new arm before stopping the old
one, or that runs the wrong arm for a day, spoils that day of the #514 comparison without any
error (docs/PI4-TESTBED-DESIGN.md §5).

POSITIVE CONTROL (DEC-0045): test_control_fake_shell_reports_what_runs. The fake shell must
show an arm as running only when the test says so; every other test's "nothing to do" rests on it.
"""

import datetime as dt
import json
import os

import pi_arm_swap as sw

FIRST = "2027-01-12"


class FakeShell(sw.Shell):
    def __init__(self, go=False, port=False, fail=()):
        self.state = {"go": go, "port": port}
        self.fail = set(fail)
        self.calls = []

    def run(self, cmd, cwd=None):
        self.calls.append((tuple(cmd), cwd))
        if cmd[:2] == ["docker", "inspect"]:
            return (0, "true" if self.state["go"] else "false")
        if cmd[:2] == ["systemctl", "is-active"]:
            return (0 if self.state["port"] else 3, "")
        key = " ".join(cmd[:2])
        if key in self.fail:
            return (1, "boom")
        effect = {"docker kill": ("go", False), "docker compose": ("go", True),
                  "systemctl stop": ("port", False), "systemctl start": ("port", True)}[key]
        self.state[effect[0]] = effect[1]
        return (0, "")

    def actions(self):
        return [" ".join(c) for c, _ in self.calls
                if c[:2] not in (("docker", "inspect"), ("systemctl", "is-active"))]


def _args(tmp_path, *rest):
    return [*rest, "--state-dir", str(tmp_path / "state"), "--go-dir", str(tmp_path / "weewx")]


def _at(day, hour=0, second=5):
    return dt.datetime.combine(dt.date.fromisoformat(day), dt.time(hour, 0, second))


def _planned(tmp_path):
    assert sw.main(_args(tmp_path, "plan", FIRST), sh=FakeShell(), now=_at(FIRST)) == 0


def test_control_fake_shell_reports_what_runs():
    assert sw.running(FakeShell(go=True)) == {"go": True, "port": False}
    assert sw.running(FakeShell(port=True)) == {"go": False, "port": True}
    assert sw.running(FakeShell()) == {"go": False, "port": False}


def test_arm_for_follows_the_designs_order():
    first = dt.date.fromisoformat(FIRST)
    days = [sw.arm_for(first + dt.timedelta(days=i), first) for i in range(-2, 10)]
    assert days == ["go", "go", "go", "port", "port", "go", "port", "go", "go", "port", None, None]


def test_swap_stops_the_old_arm_before_starting_the_new(tmp_path):
    _planned(tmp_path)
    sh = FakeShell(go=True)
    assert sw.main(_args(tmp_path, "ensure"), sh=sh, now=_at("2027-01-13")) == 0     # day 2: port
    assert sh.actions() == ["docker kill weewx-rtldavis", "systemctl start weewx"]
    assert sh.state == {"go": False, "port": True}
    sh = FakeShell(port=True)
    assert sw.main(_args(tmp_path, "ensure"), sh=sh, now=_at("2027-01-15")) == 0     # day 4: go
    assert sh.actions() == ["systemctl stop weewx", "docker compose up -d"]
    assert sh.calls[-1][1] == str(tmp_path / "weewx")                                # compose's folder


def test_never_docker_stop(tmp_path):
    _planned(tmp_path)
    sh = FakeShell(go=True)
    sw.main(_args(tmp_path, "ensure"), sh=sh, now=_at("2027-01-13"))
    assert not any(c[:2] == ("docker", "stop") for c, _ in sh.calls)                 # DEC-0008


def test_right_arm_already_running_changes_nothing(tmp_path):
    _planned(tmp_path)
    sh = FakeShell(port=True)
    assert sw.main(_args(tmp_path, "ensure"), sh=sh, now=_at("2027-01-14", hour=9)) == 0
    assert sh.actions() == []


def test_after_a_boot_with_both_or_neither_running(tmp_path):
    _planned(tmp_path)
    sh = FakeShell(go=True, port=True)
    sw.main(_args(tmp_path, "ensure"), sh=sh, now=_at("2027-01-13", hour=3))
    assert sh.actions() == ["docker kill weewx-rtldavis"]
    sh = FakeShell()
    sw.main(_args(tmp_path, "ensure"), sh=sh, now=_at("2027-01-12", hour=3))
    assert sh.actions() == ["docker compose up -d"]


def test_burn_in_is_go_and_after_the_run_nothing_changes(tmp_path):
    _planned(tmp_path)
    sh = FakeShell(port=True)
    sw.main(_args(tmp_path, "ensure"), sh=sh, now=_at("2027-01-10"))
    assert sh.state == {"go": True, "port": False}
    sh = FakeShell(port=True)
    assert sw.main(_args(tmp_path, "ensure"), sh=sh, now=_at("2027-01-20")) == 0
    assert sh.actions() == [] and sh.state["port"]


def test_a_failed_stop_does_not_start_the_other_arm(tmp_path, capsys):
    _planned(tmp_path)
    sh = FakeShell(go=True, fail={"docker kill"})
    assert sw.main(_args(tmp_path, "ensure"), sh=sh, now=_at("2027-01-13")) == 1
    assert sh.actions() == ["docker kill weewx-rtldavis"]
    assert "stop go failed" in capsys.readouterr().err


def test_each_run_is_recorded(tmp_path):
    _planned(tmp_path)
    sw.main(_args(tmp_path, "ensure"), sh=FakeShell(go=True), now=_at("2027-01-13"))
    sw.main(_args(tmp_path, "ensure"), sh=FakeShell(port=True), now=_at("2027-01-14"))
    recs = [json.loads(ln) for ln in (tmp_path / "state" / "swap.jsonl").read_text().splitlines()]
    assert [r["local"] for r in recs] == ["2027-01-13 00:00:05", "2027-01-14 00:00:05"]
    assert recs[0]["want"] == "port" and recs[0]["running"] == "go"
    assert [d["step"] for d in recs[0]["did"]] == ["stop go", "start port"]
    assert recs[1]["did"] == [] and "boot_id" in recs[1] and "procs" in recs[1]


def test_no_plan_and_bad_date(tmp_path, capsys):
    assert sw.main(_args(tmp_path, "ensure"), sh=FakeShell(), now=_at(FIRST)) == 2
    assert sw.main(_args(tmp_path, "status"), sh=FakeShell(), now=_at(FIRST)) == 2
    assert sw.main(_args(tmp_path, "plan", "next tuesday"), sh=FakeShell(), now=_at(FIRST)) == 2
    assert sw.main(_args(tmp_path, "plan"), sh=FakeShell(), now=_at(FIRST)) == 2
    capsys.readouterr()
    assert sw.main(_args(tmp_path, "plan", FIRST), sh=FakeShell(go=True), now=_at("2027-01-13")) == 0
    out = capsys.readouterr().out
    assert "day 2  2027-01-13  port  <- today" in out and "running now: go" in out


def _proc(root, pid, cmdline, comm, utime, stime, start, hwm):
    d = root / str(pid)
    d.mkdir(parents=True)
    (d / "cmdline").write_bytes(b"\0".join(a.encode() for a in cmdline) + b"\0")
    rest = ["S"] + ["0"] * 10 + [str(utime), str(stime)] + ["0"] * 6 + [str(start)] + ["0"] * 20
    (d / "stat").write_text("%d (%s) %s\n" % (pid, comm, " ".join(rest)))
    (d / "status").write_text("Name:\t%s\nVmHWM:\t%8d kB\nVmRSS:\t   100 kB\n" % (comm, hwm))


def test_proc_usage_reads_cpu_age_and_peak_memory(tmp_path):
    root = tmp_path / "proc"
    root.mkdir()
    (root / "uptime").write_text("10000.00 39000.00\n")
    ticks = os.sysconf("SC_CLK_TCK")
    _proc(root, 41, ["/opt/weewx-venv/bin/python3", "/opt/weewx-venv/bin/weewxd", "/x/weewx.conf"],
          "weewxd", 300 * ticks, 60 * ticks, 6400 * ticks, 51200)
    _proc(root, 42, ["/usr/local/bin/rtldavis", "-gain", "0"], "rtl davis) x", 90 * ticks, 0,
          6500 * ticks, 20480)
    _proc(root, 43, ["python3", "/usr/share/weewx/weewxd.py", "/etc/weewx/weewx.conf"], "python3",
          10 * ticks, 0, 9000 * ticks, 30000)
    _proc(root, 44, ["sshd"], "sshd", 5, 5, 100, 999)
    (root / "self").mkdir()
    got = {p["pid"]: p for p in sw.proc_usage(str(root))}
    assert sorted(got) == [41, 42, 43]
    assert got[41] == {"name": "weewxd", "pid": 41, "cpu_s": 360.0, "elapsed_s": 3600.0, "hwm_kb": 51200}
    assert got[42]["name"] == "rtldavis" and got[42]["cpu_s"] == 90.0     # a comm with ") " in it
    assert got[43]["name"] == "weewxd"                                    # the packaged WeeWX's form
    assert sw.proc_usage(str(tmp_path / "nowhere")) == []


def test_unit_files_point_at_the_scripts_and_prods_time_zone():
    ops = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ops")
    timer = open(os.path.join(ops, "pi-arm-swap.timer")).read()
    assert "OnCalendar=*-*-* 00:00:05 %s" % sw.TZ in timer and "OnBootSec=" in timer
    for unit, script in (("pi-arm-swap.service", "pi_arm_swap.py ensure"),
                         ("heltec-capture.service", "heltec_capture.py --host")):
        text = open(os.path.join(ops, unit)).read()
        assert "/ops/" + script in text
        assert os.path.exists(os.path.join(ops, script.split()[0]))
    assert "OnCalendar=*:0/15" in open(os.path.join(ops, "heltec-capture.timer")).read()
