#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Fit a COPY of the prod weewx.conf to the lifeboat host (docs/LIFEBOAT-RUNBOOK.md).

WHY THIS EXISTS

The lifeboat runs prod's own config, copied across before the outage. Two lines of that copy are
wrong on the second box, and only those two are touched:

  1. `[Rtldavis]` `cmd`: the tuner gain. Prod's value is tuned for the prod host's antenna
     position; the lifeboat host has its own (CONSTANTS.md, "Live-config deviations").
  2. `[StdRESTful]` `[[Influx]]` `enable`: the InfluxDB store lives on the prod host, so it is
     unreachable for the whole outage. Off here; the store is refilled from the archive afterward.

Line-level, like `ops/rain_cap_conf.py`: every other line stays byte-for-byte, and the output
names only the two keys it touched, never another value (the config holds credentials).

USAGE (in place, on the lifeboat's copy; never on prod's config)

    python3 ops/lifeboat_conf.py check CONF          # print the two values, change nothing
    python3 ops/lifeboat_conf.py apply CONF GAIN     # gain -> GAIN, Influx enable -> false

Idempotent. Exit 0 = done, or already in the target state; exit 2 = the file is not the shape this
expects (not exactly one `cmd` with a `-gain N` under `[Rtldavis]`, or not exactly one `enable`
under `[[Influx]]`), and nothing was written.
"""
import re
import sys

HEADER = re.compile(r'^\s*(\[+)\s*([^\]]+?)\s*\]+\s*(?:#.*)?$')
CMD = re.compile(r'^(\s*cmd\s*=.*?\s-gain\s+)(\d+)(\b.*)$')
ENABLE = re.compile(r'^(\s*enable\s*=\s*)(\w+)(\s*(?:#.*)?)$')


class ShapeError(Exception):
    pass


def find(lines):
    """(index of the [Rtldavis] cmd line, index of the [[Influx]] enable line)."""
    path = []
    cmd = []
    enable = []
    for i, line in enumerate(lines):
        m = HEADER.match(line)
        if m:
            depth = len(m.group(1))
            path = path[:depth - 1] + [m.group(2)]
            continue
        if path == ['Rtldavis'] and CMD.match(line):
            cmd.append(i)
        elif path == ['StdRESTful', 'Influx'] and ENABLE.match(line):
            enable.append(i)
    if len(cmd) != 1:
        raise ShapeError('expected exactly one [Rtldavis] cmd line with -gain N, found %d' % len(cmd))
    if len(enable) != 1:
        raise ShapeError('expected exactly one [StdRESTful] [[Influx]] enable line, found %d' % len(enable))
    return cmd[0], enable[0]


def state(lines):
    ci, ei = find(lines)
    return CMD.match(lines[ci]).group(2), ENABLE.match(lines[ei]).group(2)


def apply(lines, gain):
    ci, ei = find(lines)
    changes = []
    m = CMD.match(lines[ci])
    if m.group(2) != gain:
        lines[ci] = m.group(1) + gain + m.group(3)
        changes.append('gain %s -> %s' % (m.group(2), gain))
    m = ENABLE.match(lines[ei])
    if m.group(2).lower() != 'false':
        lines[ei] = m.group(1) + 'false' + m.group(3)
        changes.append('Influx enable %s -> false' % m.group(2))
    return changes


def main(argv):
    ok = (len(argv) == 3 and argv[1] == 'check') or \
         (len(argv) == 4 and argv[1] == 'apply' and argv[3].isdigit())
    if not ok:
        print(__doc__.split('USAGE')[1].split('Idempotent')[0].strip())
        return 2
    path = argv[2]
    with open(path) as f:
        text = f.read()
    trailing_nl = text.endswith('\n')
    lines = text.split('\n')
    if trailing_nl:
        lines.pop()
    try:
        changes = apply(lines, argv[3]) if argv[1] == 'apply' else []
        gain, enable = state(lines)
    except ShapeError as e:
        print('lifeboat_conf: %s; nothing written' % e)
        return 2
    if changes:
        # open(..., 'w') truncates in place: same inode, owner and mode (the copy is 0600).
        with open(path, 'w') as f:
            f.write('\n'.join(lines) + ('\n' if trailing_nl else ''))
    if argv[1] == 'apply':
        print('\n'.join(changes) if changes else 'nothing to change')
    print('gain now: %s; Influx enable now: %s' % (gain, enable))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
