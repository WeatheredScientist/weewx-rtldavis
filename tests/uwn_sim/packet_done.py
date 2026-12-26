# SPDX-License-Identifier: GPL-3.0-or-later
"""A WeeWX service for the tests only (S249): it says when a loop packet is finished.

It runs last, after every other service has had the packet, and writes the packet's time to a
file. A test that moves the clock must wait for that. The loop file appears a moment before
its writer reads the clock for `loop_interval_s`, so a test that moved the clock on seeing the
file sometimes moved it first, and the writer then measured 20 s and 0 s for two 10 s gaps
(seen in CI, S249).
"""
import struct

import weewx
from weewx.engine import StdService


class PacketDone(StdService):
    def __init__(self, engine, config_dict):
        super().__init__(engine, config_dict)
        self.path = config_dict['PacketDone']['file']
        self.bind(weewx.NEW_LOOP_PACKET, self.new_loop_packet)

    def new_loop_packet(self, event):
        with open(self.path, 'r+b') as f:
            f.write(struct.pack('d', event.packet['dateTime']))
