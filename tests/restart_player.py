"""A WeeWX driver for tests/test_restart_refill_weewx.py: the real rtldavis driver, on a decoder
that plays frames from a file, on the clock the frames carry. It is copied to WeeWX's bin/user.

RESTART_PLAY names a JSON file: frames [[time, channel, payload]], start (the time weewxd is
started), kill (SIGKILL before the first frame at or after it) and booted (when the host was).
"""
import json
import os
import signal
import time

from user import rtldavis

with open(os.environ['RESTART_PLAY']) as f:
    PLAY = json.load(f)

now = PLAY['start']
time.time = lambda: now
time.monotonic = lambda: now - PLAY['booted']


class Player(rtldavis.ProcManager):
    def startup(self, *_args, **_kwargs):
        # not the env: what a real one would be started with
        rtldavis.loginf("PLAYER hint %s" % self.resume_hint())
        self.frames = iter([f for f in PLAY['frames'] if f[0] >= PLAY['start']])
        self.count = 0

    def running(self):
        global now
        self.frame = next(self.frames, None)
        if self.frame is None or self.frame[0] >= PLAY['kill']:
            os.kill(os.getpid(), signal.SIGKILL)
        now = self.frame[0]
        return True

    def get_stderr(self):
        _, channel, payload = self.frame
        self.count += 1
        yield ["12:00:00.000000 Hop: {ChannelIdx:%d ChannelFreq:902355835 FreqError:0 "
               "Transmitter:0}\n" % channel]
        yield ["12:00:00.000000 %s %d 0 0 0 0 msg.ID=0\n" % (payload, self.count)]

    def drain_stderr(self, max_lines=50):
        return []

    def shutdown(self):
        pass


rtldavis.ProcManager = Player


def loader(config_dict, engine):
    return rtldavis.loader(config_dict, engine)
