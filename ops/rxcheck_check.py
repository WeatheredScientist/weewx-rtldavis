#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Check each archive record's missed slots against the frames' own times (DEC-0264).

WHY THIS EXISTS
---------------
DEC-0264 cuts `rxCheckPercent` at the record's own end and owes one live check:
a day of packet logging, then no record may show a missed slot that is not its
own, or hide one that is. This script rebuilds every record's slots from the
Go decoder's frame times and compares them with the figure the driver logged.
It only reads log files.

INPUT
-----
weewx.log files, plain or .gz, in time order, written with packet logging on
(`ops/packet_logging.sh`: `debug_rtld = 2` and the DEBUG logger for
user.rtldavis). From marvin:

  marvinctl --tenant weewx cat /srv/docker/weewx/logs/weewx.log.2026-12-23 > a.log
  python3 ops/rxcheck_check.py a.log b.log

THE RULE (fixed before the v2.9.0 data was read; change it only with a new DEC)
------------------------------------------------------------------------------
1. Frames are the `data:` lines, timed by Go's own stamp (`ops/ab_frames.py`
   reads them). Two frames n+1 periods apart have n missed slots between them,
   spaced evenly. The period is (41 + id) / 16 s.
2. The record ending at T holds the slots in [T - 59.5 s, T + 0.5 s): the
   driver's own cut.
3. The driver's figure is `total_missed` in the ARCHIVE_STATS line that comes
   before the record's `Added record` line.
4. A record SHOWS a miss that is not its own when the driver's figure is higher
   than the rebuilt one, and HIDES one when it is lower. Both counts must be 0.
5. A driver start, a decoder start or a stall breaks the frame stream: no slot
   is counted across it, and a record is scored only when its whole window
   lies between two frames of one unbroken stream.
6. DEC-0264 leaves one case unchanged on purpose: a record with no packet
   writes no value, and its slots are booked by the next record that has one.
   That record's rebuilt figure includes them, and it is listed as `carried`.
7. One transmitter only.

EXIT
----
0 = both counts are 0. 1 = at least one record differs. 2 = the input cannot be
scored (no frames, no driver figures, or no scored record).
"""

from __future__ import annotations

import argparse
import bisect
import datetime as dt
import re
import sys
from dataclasses import dataclass, field
from typing import Iterable, Iterator, Sequence

import ab_frames as ab

EDGE_S = 0.5          # a loop packet's dateTime is its arrival rounded to the second
INTERVAL_S = 60.0     # the archive interval
STATION_ID = 4        # the transmitter ID this station's Davis ISS sends (0-7)

FIGURE = re.compile(r"ARCHIVE_STATS: total_max_count=(\d+) total_count=(\d+) total_missed=(-?\d+)")
EVENT = re.compile(r" new_archive_record\b")
RECORD = re.compile(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d),\d+ weewx\.manager INFO Added record "
                    r".*\((\d+)\) to database ")
SPAWN = "startup process '"


@dataclass(frozen=True)
class Record:
    end: float            # the record's dateTime, epoch
    stamp: str            # its local time as logged
    missed: int | None    # the driver's figure; None = it wrote no value
    count: int | None     # the frames the driver counted


@dataclass
class Log:
    """Frames and breaks in the log's local time, records in epoch time, and
    the (naive local, offset) pairs that convert the one into the other."""

    side: ab.Side
    records: list[Record] = field(default_factory=list)
    offsets: list[tuple[float, float]] = field(default_factory=list)
    spawns: list[float] = field(default_factory=list)


@dataclass(frozen=True)
class Row:
    record: Record
    own: int              # rebuilt missed slots in the record's window
    carried: int          # of silent records before it (rule 6)
    frames: int           # frames whose Go time is in the window
    edge_s: float | None  # how close a rebuilt slot or frame lies to either cut

    @property
    def diff(self) -> int:
        assert self.record.missed is not None
        return self.record.missed - self.own - self.carried


def period_for(station_id: int) -> float:
    return (41 + station_id) / 16.0


def parse_log(lines: Iterable[str]) -> Log:
    records: list[Record] = []
    offsets: list[tuple[float, float]] = []
    spawns: list[float] = []
    figure: list[tuple[int, int]] = []

    def watched() -> Iterator[str]:
        for line in lines:
            m = FIGURE.search(line)
            if m:
                figure[:] = [(int(m.group(3)), int(m.group(2)))]
            elif EVENT.search(line) or SPAWN in line:
                figure.clear()
                if SPAWN in line:
                    spawns.append(_naive(line[:19]))
            else:
                r = RECORD.match(line)
                if r:
                    end = float(r.group(2))
                    stamp = _stamp(line, r)
                    offsets.append((_naive(stamp), end - _naive(stamp)))
                    missed, count = figure.pop() if figure else (None, None)
                    records.append(Record(end, stamp, missed, count))
            yield line

    side = ab.parse_lines(watched())
    return Log(side, records, offsets, spawns)


def _naive(stamp: str) -> float:
    """A local 'YYYY-MM-DD HH:MM:SS' read as UTC, the scale ab_frames uses."""
    return dt.datetime.fromisoformat(stamp).replace(tzinfo=dt.timezone.utc).timestamp()


def _stamp(line: str, match: re.Match[str]) -> str:
    """The record's own local time (not the log line's, which is ~15 s later)."""
    m = re.search(r"Added record (\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) ", line)
    return m.group(1) if m else match.group(1)


def _epoch(naive: float, offsets: list[tuple[float, float]], keys: list[float]) -> float:
    """Convert with the offset of the nearest earlier record (the first record
    for times before it), so a DST change inside a log stays right."""
    i = max(0, bisect.bisect_right(keys, naive) - 1)
    return naive + offsets[i][1]


def segments(log: Log) -> list[list[float]]:
    """Frame times in epoch seconds, split wherever the stream was restarted."""
    keys = [k for k, _ in log.offsets]
    breaks = sorted(log.side.starts + log.side.stalls + log.spawns)
    out: list[list[float]] = []
    last_group = -1
    for f in log.side.frames:
        group = bisect.bisect_right(breaks, f.t)
        if group != last_group:
            out.append([])
            last_group = group
        out[-1].append(_epoch(f.t, log.offsets, keys))
    return out


def missed_slots(frames: Sequence[float], period: float) -> list[float]:
    slots: list[float] = []
    for a, b in zip(frames, frames[1:]):
        n = round((b - a) / period) - 1
        slots.extend(a + k * (b - a) / (n + 1) for k in range(1, n + 1))
    return slots


def _between(times: Sequence[float], a: float, b: float) -> int:
    return bisect.bisect_left(times, b) - bisect.bisect_left(times, a)


def score(log: Log, period: float, interval: float = INTERVAL_S) -> list[Row]:
    """One Row for every record that has a driver figure and a fully known window."""
    if not log.offsets:
        return []
    rows: list[Row] = []
    for frames in segments(log):
        if len(frames) < 2:
            continue
        slots = missed_slots(frames, period)
        silent_from: float | None = None      # start of a run of records with no value
        for rec in log.records:
            start, stop = rec.end - interval + EDGE_S, rec.end + EDGE_S
            if stop <= frames[0] or start > frames[-1]:
                continue
            if rec.missed is None:
                if start >= frames[0] and _between(frames, start, stop) == 0:
                    silent_from = start if silent_from is None else silent_from
                continue
            carried = 0 if silent_from is None else _between(slots, silent_from, start)
            silent_from = None
            if start < frames[0] or stop > frames[-1]:
                continue
            near = [abs(t - edge) for edge in (start, stop)
                    for ts in (slots, frames)
                    for t in ts[max(0, bisect.bisect_left(ts, edge) - 1):
                                bisect.bisect_left(ts, edge) + 1]]
            rows.append(Row(rec, _between(slots, start, stop), carried,
                            _between(frames, start, stop), min(near) if near else None))
    return rows


def report(log: Log, rows: list[Row]) -> str:
    shows = [r for r in rows if r.diff > 0]
    hides = [r for r in rows if r.diff < 0]
    with_figure = sum(1 for r in log.records if r.missed is not None)
    out = [
        f"records scored: {len(rows)} ({rows[0].record.stamp} to {rows[-1].record.stamp}); "
        f"with a driver figure: {with_figure}; frames: {len(log.side.frames)}",
        f"missed slots: rebuilt {sum(r.own + r.carried for r in rows)}, "
        f"driver {sum(r.record.missed or 0 for r in rows)}",
        f"records showing a miss that is not their own: {len(shows)}",
        f"records hiding a miss: {len(hides)}",
        f"records with carried slots (rule 6): {sum(1 for r in rows if r.carried)}",
        f"records whose frame count differs from the driver's (information only): "
        f"{sum(1 for r in rows if r.frames != r.record.count)}",
    ]
    for r in shows + hides:
        out.append(f"  {r.record.stamp}  driver {r.record.missed}  rebuilt {r.own}"
                   f" + {r.carried} carried  nearest slot or frame to a cut: "
                   f"{'-' if r.edge_s is None else f'{r.edge_s:.3f} s'}")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("logs", nargs="+", help="weewx.log files, in time order")
    ap.add_argument("--station-id", type=int, default=STATION_ID, choices=range(8))
    args = ap.parse_args(argv)

    def lines() -> Iterator[str]:
        for path in args.logs:
            yield from ab._open(path)

    log = parse_log(lines())
    rows = score(log, period_for(args.station_id))
    if not rows:
        print(f"nothing to score: {len(log.side.frames)} frames, {len(log.records)} records, "
              f"{sum(1 for r in log.records if r.missed is not None)} driver figures",
              file=sys.stderr)
        return 2
    print(report(log, rows))
    return 1 if any(r.diff for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
