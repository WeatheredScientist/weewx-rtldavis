# SPDX-License-Identifier: GPL-3.0-or-later
"""Run stock weewxd on a clock a test controls (S247): weewxd_at.py CLOCK_FILE weewxd args...

CLOCK_FILE holds one 8-byte double, the time in epoch seconds. Nothing of WeeWX is changed; only
time.time() and time.monotonic() read the file. The standard library's own waits bound the real
clock when they were imported, so they keep working.
"""
import mmap
import runpy
import struct
import sys
import threading  # noqa: F401  (imported before the clock changes, so its waits stay real)
import queue      # noqa: F401
import time

try:
    # The library of the loopmqtt extension, for the same reason: against a clock that jumps, it
    # would take a broker that answers at once for one that has been silent for minutes.
    import paho.mqtt.client  # noqa: F401
except ImportError:
    pass

with open(sys.argv[1], 'rb') as _f:
    _clock = mmap.mmap(_f.fileno(), 8, access=mmap.ACCESS_READ)


def now():
    return struct.unpack('d', _clock[:8])[0]


time.time = now
time.monotonic = now
sys.argv = sys.argv[2:]
runpy.run_path(sys.argv[0], run_name='__main__')
