#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Raise `[StdQC] [[MinMax]] rain` from 0.3 to 0.6 in one weewx.conf, touching only that line.

WHY THIS EXISTS

DEC-0249 books a confirmed rain catch-up of up to 45 tips (0.45 in) in one packet. Prod's live
config (and its tenant-root `weewx.conf.rx-baseline` copy, which a campaign `restore_baseline`
copies over the live one) still holds the old 0.3 limit, so WeeWX would null a 31 to 45 tip
recovery. The config is mounted, so the image change alone does not do this (DEC-0046).
`docs/RAIN-CAP-DESIGN.md` section 7 step 1 is the rollout this script performs.

Line-level, like `ops/dec0236_logging.py`: every other line stays byte-for-byte, and the output
names only the one key it touched, never another value (the live config holds credentials).

USAGE (run as the config's owner, in place; no copy)

    python3 ops/rain_cap_conf.py check CONF     # print the rain line's value, change nothing
    python3 ops/rain_cap_conf.py apply CONF     # 0.3 -> 0.6, exactly one line
    python3 ops/rain_cap_conf.py revert CONF    # 0.6 -> 0.3 (the rollback)

Each mode is idempotent. Exit 0 = done, or already in the target state; exit 2 = the file is not
the shape this expects (no `rain` line under `[StdQC]` `[[MinMax]]`, more than one, or a value
other than 0.3 or 0.6), and nothing was written.
"""
import re
import sys

OLD = '0.3'
NEW = '0.6'
RAIN = re.compile(r'^(\s*rain\s*=\s*0\s*,\s*)(0\.[0-9]+)(\s*,\s*inch\s*)$')
HEADER = re.compile(r'^\s*(\[+)\s*([^\]]+?)\s*\]+\s*(?:#.*)?$')


class ShapeError(Exception):
    pass


def find_rain(lines):
    """Indexes of `rain = 0, X, inch` lines inside [StdQC] / [[MinMax]] (any other section ignored)."""
    path = []
    hits = []
    for i, line in enumerate(lines):
        m = HEADER.match(line)
        if m:
            depth = len(m.group(1))
            path = path[:depth - 1] + [m.group(2)]
            continue
        if path == ['StdQC', 'MinMax'] and RAIN.match(line):
            hits.append(i)
    return hits


def apply(lines, mode):
    hits = find_rain(lines)
    if len(hits) != 1:
        raise ShapeError('expected exactly one [StdQC] [[MinMax]] rain line, found %d' % len(hits))
    i = hits[0]
    m = RAIN.match(lines[i])
    want, other = (NEW, OLD) if mode == 'apply' else (OLD, NEW)
    if m.group(2) == want:
        return []
    if m.group(2) != other:
        raise ShapeError('the rain limit is a value this does not touch (not %s or %s)' % (OLD, NEW))
    lines[i] = m.group(1) + want + m.group(3)
    return ['rain limit %s -> %s' % (other, want)]


def main(argv):
    if len(argv) != 3 or argv[1] not in ('check', 'apply', 'revert'):
        print(__doc__.split('USAGE')[1].split('Each mode')[0].strip())
        return 2
    mode, path = argv[1], argv[2]
    with open(path) as f:
        text = f.read()
    trailing_nl = text.endswith('\n')
    lines = text.split('\n')
    if trailing_nl:
        lines.pop()
    try:
        if mode == 'check':
            hits = find_rain(lines)
            if len(hits) != 1:
                raise ShapeError('expected exactly one [StdQC] [[MinMax]] rain line, found %d' % len(hits))
            print('rain limit now: %s' % RAIN.match(lines[hits[0]]).group(2))
            return 0
        changes = apply(lines, mode)
    except ShapeError as e:
        print('rain_cap_conf: %s; nothing written' % e)
        return 2
    if changes:
        # open(..., 'w') truncates in place: same inode, owner and mode (the live conf is 0600).
        with open(path, 'w') as f:
            f.write('\n'.join(lines) + ('\n' if trailing_nl else ''))
    print('\n'.join(changes) if changes else 'nothing to change')
    print('rain limit now: %s' % RAIN.match(lines[find_rain(lines)[0]]).group(2))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
