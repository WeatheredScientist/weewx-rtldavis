# SPDX-License-Identifier: GPL-3.0-or-later
"""A board, a database server and a WeeWX station run together, for tests (S247; moved here
at S249 so two test files can share it)."""
import calendar
import json
import os

from . import station
from .board import SimulatedBoard
from .influx_sink import InfluxSink

# 8 PM Eastern. WeeWX waits for a clock later than its own installation, so the date is ahead.
START = calendar.timegm((2035, 1, 16, 1, 0, 0))
HOUR = 3600
NS = 1000000000


class Run:
    """A board, a database server and a WeeWX station, and the loop files seen on the way."""

    def __init__(self, folder, driver_dir, cycle_s=10, reading_qc=None,
                 loop_mqtt=None, **config):
        self.board = SimulatedBoard(START, cycle_s=cycle_s)
        self.sink = InfluxSink()
        self.station = station.Station(
            os.environ['WEEWX_TEST_PYTHON'], str(folder), driver_dir, self.board, self.sink,
            reading_qc=reading_qc, loop_mqtt=loop_mqtt)
        self.station.configure(**config)
        self.stretches = []      # one list of (time, raw file, board packet) per connection

    def live(self, seconds):
        """Run on while WeeWX listens, reading the loop file after every packet."""
        def on_step(t, sent):
            if sent:
                self.station.wait('loop file at %d' % t, lambda: self.station.feed_time() == t)
                # and until WeeWX is done with the packet, or the clock moves under it
                self.station.wait('packet %d finished' % t, lambda: self.station.done_time() == t)
                self.stretches[-1].append((t, self.station.read_feed(), self.board.loops[-1]))
        self.board.run(self.board.now + seconds, on_step)

    def start(self):
        self.stretches.append([])
        self.station.start()

    def stop(self):
        newest = self.board.records[-1]['dateTime']
        self.station.wait('point for the newest record', lambda: any(
            p.time_ns == newest * NS for p in self.archive_points()))
        # Where loop packets are uploaded too, the newest may still be queued: WeeWX drops it
        # when it stops, and a count of loop points then comes out one short (seen once, S249).
        loops = [p['dateTime'] for p in self.board.loops if len(p) > 1]
        if loops and self.sink.series('record,binding=loop'):
            self.station.wait('point for the newest loop packet', lambda: any(
                p.time_ns == loops[-1] * NS for p in self.sink.series('record,binding=loop')))
        self.station.stop()

    def cut_network(self, seconds):
        before = self.board.connects
        self.board.go_offline()
        self.board.run(self.board.now + seconds)
        self.board.go_online()
        self.stretches.append([])
        assert self.board.wait_for_client(before), self.station.tail()

    def archive_points(self):
        return self.sink.series('record,binding=archive')

    def feeds(self):
        return [(t, json.loads(raw), packet)
                for stretch in self.stretches for t, raw, packet in stretch]

    def close(self):
        self.station.stop()
        self.board.close()
        self.sink.close()


def play_outage(run):
    """Six hours. The board runs 2 h before WeeWX is first started. 20 min in, its solar and UV
    sensors go silent. WeeWX is then stopped for 2 h, and later the network is cut for 40 min.
    Leaves the times of each on `run`, and the archive in `run.rows`."""
    run.board.run(START + 2 * HOUR)
    run.first_refill = (START, run.board.now)
    run.start()
    run.live(1200)
    run.board.missing = {'UV', 'radiation'}
    run.silent_from = run.board.now
    run.live(1230)
    run.stop()
    stopped, asked = run.board.now, len(run.board.requests)
    run.board.run(stopped + 2 * HOUR)
    run.start()
    run.pages = [r for r in run.board.requests[asked:] if '/records' in r]
    run.stopped = (stopped, run.board.now)
    run.live(1800)
    cut = run.board.now
    run.cut_network(2400)
    run.cut = (cut, run.board.now)
    run.live(1200)
    run.stop()
    run.rows = run.station.rows()
