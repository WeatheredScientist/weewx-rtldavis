#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""The Pi test bed's readout: the Python port and the Heltec board against our Go decoder.

WHY THIS EXISTS
---------------
`docs/PI4-TESTBED-DESIGN.md` pre-registers two comparisons over the same eight days
(DEC-0260 §5, DEC-0261 §11, order set by DEC-0262). One stick on the Pi alternates between our
Go decoder and the Python port; a Heltec board runs beside it throughout; prod is the common
reference. This script turns the four logs into the bars' figures. It is merged before the run,
so the arithmetic is fixed before any data exists. It runs once, at the end.

INPUT
-----
  --prod    prod's `data:` lines (`marvinctl --tenant weewx grep data: <log>` extracts)
  --go      the Pi's Go arm: our image's weewx.log files, `debug_rtld = 2` and the DEBUG logger
  --port    the Pi's port arm: its weewx.log files (`ops/ab_adapt.py` says what it must log)
  --board   the saved board captures (`ops/heltec_capture.py`); optional
  --first-day  the first scored day, YYYY-MM-DD
  --exclude 'START,END'  local 'YYYY-MM-DD HH:MM'; cut from every arm; repeatable
  --swap-log  the Pi's `ops/pi_arm_swap.py` record file; optional, for CPU, memory and reboots

All times are local and every host logs in prod's time zone.

METHOD (fixed by the design; change it only with a new DEC)
-----------------------------------------------------------
1. Eight days from --first-day, midnight to midnight, arms in the order ORDER. The first
   30 minutes of each day are not scored.
2. Cut from every arm: the --exclude windows, every stretch where prod decoded nothing for more
   than 90 s, and every stretch no board capture covers.
3. Each day, each arm's frames are paired with prod's by `ab_frames.pair` (DEC-0236's method,
   unchanged). Coverage = paired / prod frames.
4. The port's figure is the mean of four differences, port minus Go, one per neighboring pair
   of days (1-2, 3-4, 5-6, 7-8). The board's is the mean over the four Go days of board minus Go.
5. A silence is a stretch over 60 s with no frame from an arm while prod decoded 10 or more.
   Its length is the recovery time.
6. Inconclusive, not a fail: the four Go days differ by more than 4 points of coverage.
7. Void: a day with a Pi reboot, more than an hour of prod silence or more than an hour of
   lost board capture. A void day's pair of days is run again. An antenna move also voids a
   pair; only the owner knows of one, so it is declared by hand.

BARS
----
Port (§5): mean difference >= -2.0 points; disagreement <= 1 per 10,000 paired; no payload
published twice within 2 s; no receiver start or dongle error inside a scored window; every
silence <= 10 minutes; no `Processing fell behind` line.
Board (§11): mean difference on the Go days >= -2.0 points; coverage over all eight days
>= 0.90; disagreement <= 1 per 10,000 paired; no restart; every silence <= 10 minutes.
"Better" for the board is +2.0 points or more.

EXIT
----
0 every arm given PASSes, 1 otherwise (FAIL, INCONCLUSIVE or VOID), 2 bad input.
"""

from __future__ import annotations

import argparse
import bisect
import datetime as dt
import json
import sys
from dataclasses import dataclass, field

import ab_adapt
import ab_frames as ab

# What the design fixes. Tests assert these values.
ORDER = ("go", "port", "port", "go", "port", "go", "go", "port")
PAIRS = ((0, 1), (2, 3), (4, 5), (6, 7))
SETTLE_S = 30 * 60
DIFF_BAR = -0.02
BETTER_BAR = 0.02
BOARD_COVERAGE_BAR = 0.90
DISAGREE_PER_10K_BAR = 1.0
DOUBLE_WINDOW_S = 2.0
RECOVERY_BAR_S = 600.0
GO_SPREAD_BAR = 0.04
PROD_GAP_S = 90.0
SILENCE_S = 60.0
SILENCE_PROD_FRAMES = 10
VOID_S = 3600.0
BIN_S = 300.0
BIN_MIN_PROD = 50

DAY_S = 86400.0


@dataclass
class DayScore:
    prod: int = 0
    arm: int = 0
    paired: int = 0
    disagree: int = 0
    offset: float = 0.0
    silences: list[tuple[float, float]] = field(default_factory=list)
    worst_bin: float | None = None

    @property
    def coverage(self) -> float:
        return self.paired / self.prod if self.prod else 0.0


def prod_gaps(frames: list[ab.Frame], start: float, end: float) -> list[tuple[float, float]]:
    """Stretches inside [start, end) where prod decoded nothing for more than PROD_GAP_S."""
    out = []
    last = start
    for f in frames:
        if f.t < start or f.t >= end:
            continue
        if f.t - last > PROD_GAP_S:
            out.append((last, f.t))
        last = f.t
    if end - last > PROD_GAP_S:
        out.append((last, end))
    return out


def _cut(frames: list[ab.Frame], start: float, end: float,
         exclude: list[tuple[float, float]]) -> list[ab.Frame]:
    return [f for f in frames if start <= f.t < end and not ab._inside(f.t, exclude)]


def silences(arm: list[ab.Frame], prod: list[ab.Frame], start: float, end: float,
             exclude: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Stretches over SILENCE_S with no arm frame while prod decoded SILENCE_PROD_FRAMES or more.

    `arm` times are on prod's clock already. An excluded window ends a stretch and starts
    another, so a cut is never counted as silence."""
    times = [f.t for f in prod]
    edges = sorted([start, end] + [f.t for f in arm] + [x for w in exclude for x in w
                                                         if start <= x <= end])
    out = []
    for a, b in zip(edges, edges[1:]):
        if b - a <= SILENCE_S or ab._inside((a + b) / 2, exclude):
            continue
        if bisect.bisect_left(times, b) - bisect.bisect_right(times, a) >= SILENCE_PROD_FRAMES:
            out.append((a, b))
    return out


def doubles(frames: list[ab.Frame]) -> list[tuple[ab.Frame, ab.Frame]]:
    """The same payload twice within DOUBLE_WINDOW_S."""
    last: dict[str, ab.Frame] = {}
    out = []
    for f in sorted(frames, key=lambda x: x.t):
        p = last.get(f.hex)
        if p is not None and f.t - p.t <= DOUBLE_WINDOW_S:
            out.append((p, f))
        last[f.hex] = f
    return out


def score_day(prod: list[ab.Frame], arm: list[ab.Frame], start: float, end: float,
              exclude: list[tuple[float, float]]) -> DayScore:
    p, a = _cut(prod, start, end, exclude), _cut(arm, start, end, exclude)
    res = ab.pair(p, a)
    shifted = [ab.Frame(f.t - res.offset, f.hex) for f in a]
    # Per-frame status for the five-minute bins: same bytes within the pairing window.
    by_hex: dict[str, list[float]] = {}
    for f in shifted:
        by_hex.setdefault(f.hex, []).append(f.t)
    bins: dict[int, list[int]] = {}
    for f in p:
        ts = by_hex.get(f.hex, ())
        i = bisect.bisect_left(ts, f.t - ab.PAIR_WINDOW_S)
        hit = i < len(ts) and ts[i] <= f.t + ab.PAIR_WINDOW_S
        b = bins.setdefault(int((f.t - start) // BIN_S), [0, 0])
        b[0] += 1
        b[1] += hit
    full = [h / n for n, h in bins.values() if n >= BIN_MIN_PROD]
    return DayScore(res.prod_total, res.nas_total, res.paired, len(res.disagree), res.offset,
                    silences(shifted, p, start, end, exclude), min(full) if full else None)


@dataclass
class Readout:
    days: list[tuple[float, float]]
    go: list[DayScore | None]
    port: list[DayScore | None]
    board: list[DayScore | None]
    void: dict[int, list[str]]
    lines: list[str] = field(default_factory=list)
    verdicts: dict[str, str] = field(default_factory=dict)


def _check(lines: list[str], name: str, ok: bool, val: str) -> bool:
    lines.append("  %-52s %-6s %s" % (name, "ok" if ok else "FAIL", val))
    return ok


def _pooled(scores: list[DayScore]) -> tuple[float, float]:
    prod = sum(s.prod for s in scores)
    paired = sum(s.paired for s in scores)
    slots = paired + sum(s.disagree for s in scores)
    return (paired / prod if prod else 0.0,
            1e4 * sum(s.disagree for s in scores) / slots if slots else 0.0)


def compare(prod: list[ab.Frame], go: list[ab.Frame], port: ab_adapt.PortLog,
            board: ab_adapt.BoardLog | None, first_day: float,
            exclude: list[tuple[float, float]], reboots: list[float] | None = None) -> Readout:
    days = [(first_day + i * DAY_S + SETTLE_S, first_day + (i + 1) * DAY_S)
            for i in range(len(ORDER))]
    board_frames = board.frames if board else []
    cuts = list(exclude) + (list(board.gaps) if board else [])
    r = Readout(days, [], [], [], {})
    for i, (start, end) in enumerate(days):
        pg = prod_gaps(prod, start, end)
        ex = cuts + pg
        why = []
        if sum(b - a for a, b in pg) > VOID_S:
            why.append("prod silent over an hour")
        if board and sum(min(b, end) - max(a, start) for a, b in board.gaps
                         if a < end and b > start) > VOID_S:
            why.append("over an hour of board capture lost")
        if any(start <= t < end for t in (reboots or [])):
            why.append("the Pi rebooted")
        if why:
            r.void[i] = why
        arm = go if ORDER[i] == "go" else port.frames
        score = score_day(prod, arm, start, end, ex)
        r.go.append(score if ORDER[i] == "go" else None)
        r.port.append(score if ORDER[i] == "port" else None)
        r.board.append(score_day(prod, board_frames, start, end, ex) if board else None)

    def inside(ts: list[float]) -> list[float]:
        return [t for t in ts if any(a <= t < b for a, b in days)]

    go_days = [s for s in r.go if s]
    port_days = [s for s in r.port if s]
    spread = max(s.coverage for s in go_days) - min(s.coverage for s in go_days)
    inconclusive = spread > GO_SPREAD_BAR
    r.lines.append("Go days differ by %.1f points of coverage (inconclusive above %.1f)"
                   % (100 * spread, 100 * GO_SPREAD_BAR))

    # ---- the port (§5)
    diffs = []
    for a, b in PAIRS:
        g = r.go[a] or r.go[b]
        p = r.port[a] or r.port[b]
        assert g is not None and p is not None      # ORDER puts one of each in every pair
        diffs.append(p.coverage - g.coverage)
    mean_diff = sum(diffs) / len(diffs)
    _, port_dis = _pooled(port_days)
    port_frames = [f for i, (a, b) in enumerate(days) if ORDER[i] == "port"
                   for f in _cut(port.frames, a, b, [])]
    dbl = doubles(port_frames)
    longest = max([b - a for s in port_days for a, b in s.silences], default=0.0)
    behind = [t for t, _ in port.behind if inside([t])]
    lines = ["", "PORT (§5)"]
    ok = all([
        _check(lines, "coverage, port minus Go, mean of 4 pairs >= %.1f pts" % (100 * DIFF_BAR),
               mean_diff >= DIFF_BAR,
               "%+.2f pts (%s)" % (100 * mean_diff, ", ".join("%+.2f" % (100 * d) for d in diffs))),
        _check(lines, "disagreement <= %.1f per 10,000 paired" % DISAGREE_PER_10K_BAR,
               port_dis <= DISAGREE_PER_10K_BAR, "%.2f" % port_dis),
        _check(lines, "same payload twice within %.0f s == 0" % DOUBLE_WINDOW_S, not dbl,
               str(len(dbl))),
        _check(lines, "receiver starts and dongle errors in scored time == 0",
               not inside(port.starts) and not inside(port.errors),
               "%d starts, %d errors" % (len(inside(port.starts)), len(inside(port.errors)))),
        _check(lines, "every silence <= %.0f min" % (RECOVERY_BAR_S / 60),
               longest <= RECOVERY_BAR_S, "longest %.1f min" % (longest / 60)),
        _check(lines, "`Processing fell behind` lines == 0", not behind, str(len(behind))),
    ])
    r.verdicts["port"] = _verdict(ok, inconclusive, r.void)
    r.lines += lines
    r.lines.append("  reported: %d lost-transmitter lines in scored time" % len(inside(port.lost)))

    # ---- the board (§11 part B)
    if board:
        on_go = [(r.board[i], r.go[i]) for i in range(len(ORDER)) if ORDER[i] == "go"]
        b_diff = sum(b.coverage - g.coverage for b, g in on_go if b and g) / len(on_go)
        b_all = [s for s in r.board if s]
        b_cov, b_dis = _pooled(b_all)
        b_long = max([b - a for s in b_all for a, b in s.silences], default=0.0)
        lines = ["", "BOARD (§11 part B), firmware %s" % ", ".join(sorted(board.firmware))]
        ok = all([
            _check(lines, "coverage, board minus Go, mean of the 4 Go days >= %.1f pts"
                   % (100 * DIFF_BAR), b_diff >= DIFF_BAR, "%+.2f pts" % (100 * b_diff)),
            _check(lines, "coverage over all eight days >= %.2f" % BOARD_COVERAGE_BAR,
                   b_cov >= BOARD_COVERAGE_BAR, "%.4f" % b_cov),
            _check(lines, "disagreement <= %.1f per 10,000 paired" % DISAGREE_PER_10K_BAR,
                   b_dis <= DISAGREE_PER_10K_BAR, "%.2f" % b_dis),
            _check(lines, "board restarts in scored time == 0", not inside(board.restarts),
                   str(len(inside(board.restarts)))),
            _check(lines, "every silence <= %.0f min" % (RECOVERY_BAR_S / 60),
                   b_long <= RECOVERY_BAR_S, "longest %.1f min" % (b_long / 60)),
        ])
        r.verdicts["board"] = _verdict(ok, inconclusive, r.void)
        if ok and not inconclusive and not r.void and b_diff >= BETTER_BAR:
            r.verdicts["board"] = "PASS, and better than the stick (+%.1f pts or more)" % (
                100 * BETTER_BAR)
        r.lines += lines
        r.lines.append("  reported: %d accepted lines failed their CRC; classes %s; %d capture gaps"
                       % (board.crc_bad, dict(sorted(board.classes.items())), len(board.gaps)))
    return r


def _verdict(ok: bool, inconclusive: bool, void: dict[int, list[str]]) -> str:
    if void:
        return "VOID: run the pair again for day " + ", ".join(str(i + 1) for i in sorted(void))
    if inconclusive:
        return "INCONCLUSIVE: the Go days differ too much to judge"
    return "PASS" if ok else "FAIL"


def _row(i: int, name: str, s: DayScore | None) -> str:
    if s is None:
        return ""
    worst = "%.3f" % s.worst_bin if s.worst_bin is not None else "-"
    lost = sum(b - a for a, b in s.silences) / 60
    return "%-4d %-6s %8d %8d %8d %8d %9.4f %8s %5d %7.1f %+8.3f" % (
        i + 1, name, s.prod, s.arm, s.paired, s.disagree, s.coverage, worst, len(s.silences),
        lost, s.offset)


def read_swap_log(path: str) -> tuple[list[float], list[str]]:
    """The Pi's swap records: (reboot times in ab_frames time, lines to print)."""
    reboots: list[float] = []
    lines: list[str] = []
    boot = None
    with open(path, encoding="utf-8") as fh:
        for raw in fh:
            raw = raw.strip()
            if not raw:
                continue
            rec = json.loads(raw)
            t = ab._epoch(dt.datetime.strptime(rec["local"], "%Y-%m-%d %H:%M:%S"))
            if boot is not None and rec.get("boot_id") != boot:
                reboots.append(t)
            boot = rec.get("boot_id")
            for p in rec.get("procs", []):
                share = p["cpu_s"] / p["elapsed_s"] if p.get("elapsed_s") else 0.0
                lines.append("  %s  %-5s %-10s CPU %5.1f%% of one core over %5.1f h, peak %6.1f MB"
                             % (rec["local"], rec.get("running") or "-", p["name"], 100 * share,
                                p["elapsed_s"] / 3600, p["hwm_kb"] / 1024))
    return reboots, lines


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--prod", nargs="+", required=True)
    ap.add_argument("--go", nargs="+", required=True)
    ap.add_argument("--port", nargs="+", required=True)
    ap.add_argument("--board", nargs="+")
    ap.add_argument("--first-day", required=True, help="first scored day, YYYY-MM-DD")
    ap.add_argument("--exclude", action="append", default=[])
    ap.add_argument("--swap-log")
    ap.add_argument("--tz", default=ab_adapt.DEFAULT_TZ)
    a = ap.parse_args(argv)
    try:
        first = ab._epoch(dt.datetime.strptime(a.first_day, "%Y-%m-%d"))
        exclude = [ab._window(w) for w in a.exclude]
        prod = ab.parse_files(a.prod).frames
        go = ab.parse_files(a.go).frames
        port = ab_adapt.parse_port(line for p in a.port for line in ab._open(p))
        board = (ab_adapt.parse_board([(p, list(ab._open(p))) for p in a.board], a.tz)
                 if a.board else None)
        reboots, resources = read_swap_log(a.swap_log) if a.swap_log else ([], [])
    except (ValueError, KeyError, OSError, ab_adapt.FormatError) as e:
        print("ab_compare: %s" % e, file=sys.stderr)
        return 2
    end = first + len(ORDER) * DAY_S
    for name, frames in (("prod", prod), ("go", go), ("port", port.frames)) + (
            (("board", board.frames),) if board else ()):
        if not [f for f in frames if first <= f.t < end]:
            print("ab_compare: no frames on the %s side in the eight days from %s"
                  % (name, a.first_day), file=sys.stderr)
            return 2
    r = compare(prod, go, port, board, first, exclude, reboots)

    print("eight days from %s, arms %s; first %d min of each day unscored; %d declared exclusion(s)"
          % (a.first_day, " ".join(ORDER), SETTLE_S // 60, len(exclude)))
    print()
    print("%-4s %-6s %8s %8s %8s %8s %9s %8s %5s %7s %8s" % (
        "day", "arm", "prod", "arm", "paired", "disagree", "coverage", "worst5m", "gaps",
        "min lost", "offset s"))
    for i in range(len(ORDER)):
        for name, col in (("go", r.go), ("port", r.port), ("board", r.board)):
            row = _row(i, name, col[i])
            if row:
                print(row)
    for i in sorted(r.void):
        print("day %d VOID: %s" % (i + 1, "; ".join(r.void[i])))
    print()
    print("\n".join(r.lines))
    if resources:
        print()
        print("CPU and memory (reported, no bar; each line is a process since its own start):")
        print("\n".join(resources))
    print()
    for name, v in r.verdicts.items():
        print("verdict %-6s %s" % (name, v))
    return 0 if all(v.startswith("PASS") for v in r.verdicts.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
