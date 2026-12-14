#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Make DEC-0236's config edits on one receiver's weewx.conf, touching only those lines.

WHY THIS EXISTS

DEC-0236's NAS run needs both receivers to log every decoded frame: `debug_rtld = 2` plus a
scoped `[[[user.rtldavis]]]` DEBUG logger (DEC-0060: `debug_rtld` alone logs nothing). The NAS
side also needs prod's archive interval and gain. The logger is a four-line block, which a
one-line sed through ssh, sudo and docker cannot carry without fragile quoting, and prod's
config holds credentials, so it must be edited in place and never copied off the box.

This script edits the text line by line, with no third-party parser: every line it does not
target stays byte-for-byte as it was (a configobj round trip would rewrite the whole file). It
prints only the keys it touches, never any other value, so its output is safe in a transcript.

USAGE (run as the config's owner, in place; no copy)

    python3 ops/dec0236_logging.py check    CONF   # print the touched keys' current values
    python3 ops/dec0236_logging.py nas      CONF   # archive_interval 60, gain 372, debug 2, logger
    python3 ops/dec0236_logging.py nas      CONF GAIN  # the same at another tuner gain (S216 sweep)
    python3 ops/dec0236_logging.py prod-on  CONF   # debug_rtld 2 + the logger
    python3 ops/dec0236_logging.py prod-off CONF   # debug_rtld 1, logger removed (the revert)

Each mode is idempotent. Exit 0 = done (or nothing to change); exit 2 = the file does not have
the shape this expects (a key missing or duplicated, no `[[loggers]]` or `rotate` handler), and
nothing was written.

The image's Python runs it in a throwaway container with the data directory mounted, e.g.
`docker run --rm ... -v <data>:/opt/weewx-data -v <repo>/ops:/ops:ro <image>
/opt/weewx-venv/bin/python3 /ops/dec0236_logging.py nas /opt/weewx-data/weewx.conf`.
"""
import re
import sys

NAS_CMD = '/usr/local/bin/rtldavis -gain %d -v -fc 0 -ppm 0'
NAS_GAIN = 372
# The R820T/R828D gain table in tenths of a dB, plus 0 (rtldavis: automatic gain).
GAINS = (0, 9, 14, 27, 37, 77, 87, 125, 144, 157, 166, 197, 207, 229, 254, 280, 297, 328, 338,
         364, 372, 386, 402, 421, 434, 439, 445, 480, 496)
LOGGER_HEAD = '        [[[user.rtldavis]]]'
LOGGER = [LOGGER_HEAD,
          '            level = DEBUG',
          '            handlers = rotate,',
          '            propagate = 0']

_TOP = re.compile(r'^\[([^\[\]]+)\]\s*$')


class ShapeError(Exception):
    """The config is not the shape this script edits; nothing is written."""


def _span(lines, section):
    """(start, end) line indexes of a top-level [section]'s body."""
    start = None
    for i, line in enumerate(lines):
        m = _TOP.match(line)
        if m and start is not None:
            return start, i
        if m and m.group(1).strip() == section:
            start = i + 1
    if start is None:
        raise ShapeError('no [%s] section' % section)
    return start, len(lines)


def _key_line(lines, section, key):
    """Index of `    key = ...`, the section's own key (indent 4), exactly once."""
    start, end = _span(lines, section)
    pat = re.compile(r'^    %s\s*=' % re.escape(key))
    hits = [i for i in range(start, end) if pat.match(lines[i])]
    if len(hits) != 1:
        raise ShapeError('[%s] %s found %d times, expected 1' % (section, key, len(hits)))
    return hits[0]


_KV = re.compile(r'^(?P<head>    \S+\s*=\s*)(?P<val>[^#]*?)(?P<tail>\s*(?:#.*)?)$')


def get_key(lines, section, key):
    return _KV.match(lines[_key_line(lines, section, key)]).group('val')


def set_key(lines, section, key, value):
    """Set the value, keeping the key's spacing and any inline comment. Returns the old value."""
    i = _key_line(lines, section, key)
    m = _KV.match(lines[i])
    lines[i] = m.group('head') + value + m.group('tail')
    return m.group('val')


def _logging_checks(lines):
    start, end = _span(lines, 'Logging')
    body = lines[start:end]
    if '    [[loggers]]' not in [ln.rstrip() for ln in body]:
        raise ShapeError('[Logging] has no [[loggers]]')
    if '        [[[rotate]]]' not in [ln.rstrip() for ln in body]:
        raise ShapeError('[Logging] has no rotate handler')
    return start, end


def has_logger(lines):
    start, end = _span(lines, 'Logging')
    return any(ln.rstrip() == LOGGER_HEAD for ln in lines[start:end])


def add_logger(lines):
    """Insert the block right after `    [[loggers]]`. Returns True if it was added."""
    start, end = _logging_checks(lines)
    if has_logger(lines):
        return False
    at = next(i for i in range(start, end) if lines[i].rstrip() == '    [[loggers]]')
    lines[at + 1:at + 1] = list(LOGGER)
    return True


def remove_logger(lines):
    """Remove the block and its keys (lines indented deeper than its header). Returns True if removed."""
    start, end = _span(lines, 'Logging')
    hits = [i for i in range(start, end) if lines[i].rstrip() == LOGGER_HEAD]
    if not hits:
        return False
    i = hits[0]
    j = i + 1
    while j < end and (lines[j].startswith('            ') and lines[j].strip()):
        j += 1
    del lines[i:j]
    return True


def report(lines, mode):
    out = ['debug_rtld = %s' % get_key(lines, 'Rtldavis', 'debug_rtld'),
           'logger user.rtldavis: %s' % ('present' if has_logger(lines) else 'absent')]
    if mode in ('nas', 'check'):
        try:
            out.insert(0, 'archive_interval = %s' % get_key(lines, 'StdArchive', 'archive_interval'))
            out.insert(1, 'cmd = %s' % get_key(lines, 'Rtldavis', 'cmd'))
        except ShapeError:
            pass
    return out


def apply(lines, mode, gain=NAS_GAIN):
    """Edit `lines` (no newlines) in place for `mode`; return the change lines to print."""
    changes = []

    def setk(section, key, value):
        old = set_key(lines, section, key, value)
        if old != value:
            changes.append('%s: %s -> %s' % (key, old, value))

    if mode == 'nas':
        setk('StdArchive', 'archive_interval', '60')
        setk('Rtldavis', 'cmd', NAS_CMD % gain)
    if mode in ('nas', 'prod-on'):
        setk('Rtldavis', 'debug_rtld', '2')
        if add_logger(lines):
            changes.append('logger user.rtldavis: added (DEBUG, rotate, propagate 0)')
    elif mode == 'prod-off':
        setk('Rtldavis', 'debug_rtld', '1')
        if remove_logger(lines):
            changes.append('logger user.rtldavis: removed')
    return changes


def main(argv):
    modes = ('check', 'nas', 'prod-on', 'prod-off')
    ok = (len(argv) == 3 and argv[1] in modes) or (len(argv) == 4 and argv[1] == 'nas')
    gain = NAS_GAIN
    if ok and len(argv) == 4:
        try:
            gain = int(argv[3])
        except ValueError:
            gain = -1
        ok = gain in GAINS
    if not ok:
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
            print('\n'.join(report(lines, mode)))
            return 0
        changes = apply(lines, mode, gain)
    except ShapeError as e:
        print('dec0236_logging: %s; nothing written' % e)
        return 2
    if changes:
        # open(..., 'w') truncates in place: same inode, owner and mode (prod's is 0600).
        with open(path, 'w') as f:
            f.write('\n'.join(lines) + ('\n' if trailing_nl else ''))
    print('\n'.join(changes) if changes else 'nothing to change')
    print('now: ' + '; '.join(report(lines, mode)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
