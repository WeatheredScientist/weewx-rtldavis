#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Turn another receiver's frame log into the lines ops/ab_frames.py reads (DEC-0260, DEC-0261).

WHY THIS EXISTS
---------------
`ops/ab_frames.py` (DEC-0236) pairs the frames two receivers decoded from one ISS. It reads our
driver's `data:` lines. The Pi test bed compares two receivers that log differently
(`docs/PI4-TESTBED-DESIGN.md` §5 and §11):

  * the Python port of the receiver (weewx-packages/weewx-rtldavis), and
  * a Heltec V4 board running Universal Weather Node.

This script reads either log and prints one `data:` line per accepted frame, so the pairing
method stays the one DEC-0236 fixed. `ops/ab_compare.py` imports the parsers here for the
readout. Merged before the run, so the reading of each format is fixed before any data exists.

THE PORT (checked against v0.23.0, `bin/user/rtldavis_receiver.py`)
--------------------------------------------------------------------
With `debug_rtld = 1` the port logs every accepted frame at DEBUG on the logger
`user.rtldavis_receiver`:

  2027-01-12 20:31:04,105 user.rtldavis_receiver DEBUG frame e000000505009f3d from channel 5 on 911415000 Hz, error +120 Hz

The payload is the same eight bytes our driver logs. The frame time is the log line's own time,
to the millisecond (the design's choice: the port has no other clock in its log). The port arm's
`weewx.conf` therefore needs a file handler with the same formatter as ours
(`%(asctime)s %(name)s %(levelname)s %(message)s`) and `user.rtldavis_receiver` at DEBUG.
Event lines are counted for the readout: a receiver start (`Using RTL-SDR dongle`), a lost
transmitter, a dongle error and `Processing fell behind`.

THE BOARD (checked against the firmware's `src/davis_rx.cpp` and `src/rf_trace.cpp`, 2026-12-25)
-------------------------------------------------------------------------------------------------
In Davis mode the board keeps its newest 256 KB of receiver lines in a radio trace, served at
`/api/rf/trace` (older firmware: `/api/davis/log`). `ops/heltec_capture.py` saves it every
15 minutes, with the Pi's clock before and after the request on the first line. A packet line is

       3605.140 20:31:04 Davis   DV 3605.101 ch12 911.4150 MHz -33.0k -54 dBm ok id5 temp | E0 00 .. (10 bytes) | air .. | ...

Only lines the board accepted (`ok`) are kept. The first 8 of the 10 bytes are the bytes our
driver logs; their CRC is checked, and more than 1 in 100 failing means the byte order is not
the one read here, which stops the run (exit 2). The time is the packet's own uptime stamp
(`DV <s.ms>`), turned into clock time with the file's `# Uptime:` header and the Pi's clock for
that request. The header counts whole seconds, so each file's anchor is off by up to a second;
the median anchor over neighboring files of one boot is used. A frame saved in two files is
kept once. A stretch no saved file covers is a capture gap, and the uptime starting again is a
board restart; both are reported.

USAGE
-----
  ops/ab_adapt.py port   weewx.log* > port-frames.txt
  ops/ab_adapt.py heltec captures/uwn-*.txt > board-frames.txt
  ops/ab_frames.py --prod prod-*.txt --nas port-frames.txt --start ... --end ...

Times are local to the Pi, which must be in prod's time zone (`--tz`, America/New_York by
default, is used for the board, whose capture times are UTC).

EXIT
----
0 written, 2 bad input (no frames, no capture header, or the board's bytes fail their CRC).
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import statistics
import sys
from dataclasses import dataclass, field
from typing import Iterable
from zoneinfo import ZoneInfo

import ab_frames as ab

DEFAULT_TZ = "America/New_York"
CRC_FAIL_SHARE = 0.01       # more ok lines than this failing their CRC: the format moved
ANCHOR_NEIGHBORS = 4        # files on each side whose anchors share a median
GAP_SLACK_S = 5.0           # a file's oldest line this much after the last file's end: a gap

PORT_PREFIX = re.compile(r"^(\d{4}-\d\d-\d\d) (\d\d):(\d\d):(\d\d),(\d{1,6}) ")
PORT_FRAME = re.compile(r" frame ([0-9a-f]{16}) from channel (\d+) on ")
PORT_START = "Using RTL-SDR dongle"
PORT_LOST = "Lost transmitter on channel"
PORT_ERROR = re.compile(r"RTL-SDR error: |dongle stopped delivering samples|USB read did not end")
PORT_BEHIND = re.compile(r"Processing fell behind; (\d+) sample blocks lost")

CAPTURE = re.compile(r"^# capture: pi_before=([\d.]+) pi_after=([\d.]+)")
UPTIME = re.compile(r"^# Uptime:\s+(\d+) s")
FIRMWARE = re.compile(r"^# Firmware:\s+(\S+)")
LINE_UPTIME = re.compile(r"^\s*(\d+)\.(\d{3}) ")
PACKET = re.compile(r"\bDV (\d+)\.(\d{3}) ch\d+ .*? dBm (\S+)(?: id(\d+))?[^|]*\|((?: [0-9A-F]{2}){10}) \| air")


class FormatError(Exception):
    """The input is not in the form this script reads; nothing is written."""


def crc16(data: bytes) -> int:
    """CRC-16/XMODEM (CCITT, 0x1021, start 0), the Davis frame check. A whole 8-byte frame gives 0."""
    crc = 0
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
    return crc


def data_line(t: float, hexs: str) -> str:
    """One line in our driver's `data:` form, for ab_frames.parse_lines. `t` is ab_frames' time."""
    d = dt.datetime.fromtimestamp(t, dt.timezone.utc)
    return "%s,%03d user.rtldavis DEBUG data: %s.%06d %s 0 0 0 0" % (
        d.strftime("%Y-%m-%d %H:%M:%S"), d.microsecond // 1000, d.strftime("%H:%M:%S"),
        d.microsecond, hexs.upper())


def _dedupe(frames: list[ab.Frame]) -> list[ab.Frame]:
    frames.sort(key=lambda f: (f.t, f.hex))
    return [f for i, f in enumerate(frames) if i == 0 or f != frames[i - 1]]


# ---------------------------------------------------------------------------- the port

@dataclass
class PortLog:
    frames: list[ab.Frame] = field(default_factory=list)
    starts: list[float] = field(default_factory=list)
    lost: list[float] = field(default_factory=list)
    errors: list[float] = field(default_factory=list)
    behind: list[tuple[float, int]] = field(default_factory=list)   # (time, blocks lost)


def parse_port(lines: Iterable[str]) -> PortLog:
    """Read the port's log. Lines without the weewx log prefix are skipped."""
    out = PortLog()
    for line in lines:
        m = PORT_PREFIX.match(line)
        if not m:
            continue
        day = dt.datetime.strptime(m.group(1), "%Y-%m-%d")
        t = (ab._epoch(day) + int(m.group(2)) * 3600 + int(m.group(3)) * 60 + int(m.group(4))
             + int(m.group(5).ljust(6, "0")[:6]) / 1e6)
        f = PORT_FRAME.search(line)
        if f:
            out.frames.append(ab.Frame(t, f.group(1).upper()))
        elif PORT_START in line:
            out.starts.append(t)
        elif PORT_LOST in line:
            out.lost.append(t)
        elif PORT_ERROR.search(line):
            out.errors.append(t)
        else:
            b = PORT_BEHIND.search(line)
            if b:
                out.behind.append((t, int(b.group(1))))
    out.frames = _dedupe(out.frames)
    return out


# --------------------------------------------------------------------------- the board

@dataclass
class _Capture:
    name: str
    pi_mid: float            # the Pi's clock for the request, real UTC seconds
    hdr_uptime: int          # the board's uptime when it wrote the file, whole seconds
    firmware: str
    first_uptime: float | None
    packets: list[tuple[float, str, str, bool]]   # (uptime, class, 8-byte hex, crc ok)


@dataclass
class BoardLog:
    frames: list[ab.Frame] = field(default_factory=list)
    restarts: list[float] = field(default_factory=list)              # ab_frames time of each
    gaps: list[tuple[float, float]] = field(default_factory=list)    # stretches no file covers
    firmware: set[str] = field(default_factory=set)
    files: int = 0
    ok_lines: int = 0
    crc_bad: int = 0
    classes: dict[str, int] = field(default_factory=dict)


def _read_capture(name: str, lines: Iterable[str]) -> _Capture:
    pi_mid = hdr = None
    firmware = "?"
    first = None
    packets = []
    for line in lines:
        if line.startswith("#"):
            c = CAPTURE.match(line)
            if c:
                pi_mid = (float(c.group(1)) + float(c.group(2))) / 2
            u = UPTIME.match(line)
            if u:
                hdr = int(u.group(1))
            fw = FIRMWARE.match(line)
            if fw:
                firmware = fw.group(1)
            continue
        lu = LINE_UPTIME.match(line)
        if lu and first is None:
            first = int(lu.group(1)) + int(lu.group(2)) / 1000
        p = PACKET.search(line)
        if p:
            raw = bytes.fromhex(p.group(5).replace(" ", ""))[:8]
            packets.append((int(p.group(1)) + int(p.group(2)) / 1000, p.group(3),
                            raw.hex().upper(), crc16(raw) == 0))
    if pi_mid is None:
        raise FormatError("%s has no '# capture:' line (was it saved by heltec_capture.py?)" % name)
    if hdr is None:
        raise FormatError("%s has no '# Uptime:' header; the board's file format has changed" % name)
    return _Capture(name, pi_mid, hdr, firmware, first, packets)


def _local(utc: float, tz: ZoneInfo) -> float:
    """Real UTC seconds to ab_frames' time: the local wall clock read as if it were UTC."""
    wall = dt.datetime.fromtimestamp(utc, tz).replace(tzinfo=None)
    return ab._epoch(wall)


def parse_board(files: list[tuple[str, Iterable[str]]], tz_name: str = DEFAULT_TZ) -> BoardLog:
    """Read capture files, given as (name, lines), in any order."""
    tz = ZoneInfo(tz_name)
    caps = sorted((_read_capture(n, ls) for n, ls in files), key=lambda c: c.pi_mid)
    out = BoardLog(files=len(caps))
    # Split into boots: the uptime going down, or rising less than the clock did, is a restart.
    boots: list[list[_Capture]] = []
    for c in caps:
        prev = boots[-1][-1] if boots else None
        if prev is not None and c.hdr_uptime >= prev.hdr_uptime and \
                abs((c.hdr_uptime - prev.hdr_uptime) - (c.pi_mid - prev.pi_mid)) < 30:
            boots[-1].append(c)
        else:
            boots.append([c])
    seen: set[tuple[int, float]] = set()
    prev_end = None                       # the last file's header time, ab_frames time
    for b, boot in enumerate(boots):
        # boot time = clock minus uptime; +0.5 s is the mean of the header's dropped fraction
        anchors = [c.pi_mid - (c.hdr_uptime + 0.5) for c in boot]
        for i, c in enumerate(boot):
            lo, hi = max(0, i - ANCHOR_NEIGHBORS), min(len(boot), i + ANCHOR_NEIGHBORS + 1)
            boot_utc = statistics.median(anchors[lo:hi])
            out.firmware.add(c.firmware)
            end = _local(boot_utc + c.hdr_uptime, tz)
            start = _local(boot_utc + c.first_uptime, tz) if c.first_uptime is not None else end
            if b > 0 and i == 0:
                out.restarts.append(_local(boot_utc, tz))
            if prev_end is not None and start > prev_end + GAP_SLACK_S:
                out.gaps.append((prev_end, start))
            prev_end = end if prev_end is None else max(prev_end, end)
            for up, cls, hexs, crc_ok in c.packets:
                if (b, up) in seen:
                    continue
                seen.add((b, up))
                out.classes[cls] = out.classes.get(cls, 0) + 1
                if cls != "ok":
                    continue
                out.ok_lines += 1
                if not crc_ok:
                    out.crc_bad += 1
                    continue
                out.frames.append(ab.Frame(_local(boot_utc + up, tz), hexs))
    if out.ok_lines and out.crc_bad / out.ok_lines > CRC_FAIL_SHARE:
        raise FormatError("%d of %d accepted board frames fail their CRC: the byte order in the "
                          "trace is not the one this script reads" % (out.crc_bad, out.ok_lines))
    out.frames = _dedupe(out.frames)
    return out


# --------------------------------------------------------------------------------- CLI

def _fmt(t: float) -> str:
    return dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime(ab.TIME_FMT)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("kind", choices=("port", "heltec"))
    ap.add_argument("files", nargs="+", help="the port's weewx.log files, or saved board captures")
    ap.add_argument("--tz", default=DEFAULT_TZ, help="prod's time zone, for the board's times")
    a = ap.parse_args(argv)
    try:
        if a.kind == "port":
            port = parse_port(line for p in a.files for line in ab._open(p))
            frames = port.frames
            note = "%d frames, %d starts, %d lost-transmitter lines, %d fell-behind lines" % (
                len(frames), len(port.starts), len(port.lost), len(port.behind))
        else:
            board = parse_board([(p, list(ab._open(p))) for p in a.files], a.tz)
            frames = board.frames
            note = "%d frames from %d files, firmware %s, %d restarts, %d capture gaps" % (
                len(frames), board.files, ",".join(sorted(board.firmware)), len(board.restarts),
                len(board.gaps))
            for lo, hi in board.gaps:
                print("ab_adapt: capture gap --exclude '%s,%s'" % (_fmt(lo), _fmt(hi)),
                      file=sys.stderr)
    except FormatError as e:
        print("ab_adapt: %s" % e, file=sys.stderr)
        return 2
    if not frames:
        print("ab_adapt: no accepted frames in the input", file=sys.stderr)
        return 2
    for f in frames:
        print(data_line(f.t, f.hex))
    print("ab_adapt: %s" % note, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
