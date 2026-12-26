"""Our two extensions on stock WeeWX 5 behind a Heltec board, simulated (DEC-0266, S247).

Real WeeWX, the board's own driver at a pinned commit, `loop_json_writer.py` and `influx.py`,
installed with weectl and fed by `uwn_sim/board.py`, a stand-in for the board. WeeWX runs on the
stand-in's clock, so six hours take a few seconds. Simulated results: they do not replace Part A
(docs/PI4-TESTBED-DESIGN.md §11).

The WeeWX half needs a Python that has WeeWX 5, and the network for the driver:

    python3 -m venv /tmp/wx && /tmp/wx/bin/pip install weewx==5.6.0
    WEEWX_TEST_PYTHON=/tmp/wx/bin/python .venv/bin/python -m pytest tests/test_simulated_board.py

It is skipped without one; REQUIRE_SIMULATED_BOARD=1 makes that a failure.
"""
import calendar
import hashlib
import http.server
import json
import os
import sys
import threading
import time
import urllib.error

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                'contract'))
import check_contract  # noqa: E402
from uwn_sim import station as station_module  # noqa: E402
from uwn_sim.board import FIELDS, SimulatedBoard  # noqa: E402
from uwn_sim.influx_sink import InfluxSink, parse_line  # noqa: E402

# 8 PM Eastern. WeeWX waits for a clock later than its own installation, so the date is ahead;
# local midnight falls inside the outage, where dayRain has to start again.
START = calendar.timegm((2035, 1, 16, 1, 0, 0))
MIDNIGHT = calendar.timegm((2035, 1, 16, 5, 0, 0))
HOUR = 3600
NS = 1000000000
TTL = 300   # the loop file's cache
DRIVER = b'# a stand-in for the driver file\n'

# METRICWX to US, worked out here and not taken from WeeWX.
TO_US = {
    'degree_C': lambda v: v * 9 / 5 + 32,
    'mbar': lambda v: v / 33.86389,
    'meter_per_second': lambda v: v * 3600 / 1609.344,
    'mm': lambda v: v / 25.4,
    'mm_per_hour': lambda v: v / 25.4,
}
US_FIELD = {
    'outTemp': 'outTemp_F', 'outHumidity': 'outHumidity', 'barometer': 'barometer_inHg',
    'pressure': 'pressure_inHg', 'windSpeed': 'windSpeed_mph', 'windGust': 'windGust_mph',
    'windDir': 'windDir', 'rain': 'rain_in', 'rainRate': 'rainRate_inch_per_hour',
    'radiation': 'radiation_Wpm2', 'UV': 'UV',
}
METRICWX_FIELD = {
    'outTemp': 'outTemp_C', 'outHumidity': 'outHumidity', 'barometer': 'barometer_mbar',
    'pressure': 'pressure_mbar', 'windSpeed': 'windSpeed_mps', 'windGust': 'windGust_mps',
    'windDir': 'windDir', 'rain': 'rain_mm', 'rainRate': 'rainRate_mm_per_hour',
    'radiation': 'radiation_Wpm2', 'UV': 'UV',
}
NOT_IN_FEED = {'pressure', 'rain'}      # not among the loop file's keys


def us(name, value):
    return TO_US.get(FIELDS[name][0], lambda v: v)(value)


def close(value):
    return pytest.approx(value, rel=1e-4, abs=1e-4)


def sent_values(record):
    """What WeeWX should keep of a board record: all of it, but no direction in calm air."""
    out = {k: v for k, v in record.items() if k in FIELDS}
    if out.get('windSpeed') == 0:
        out.pop('windDir', None)
    return out


# --- the stand-in itself ------------------------------------------------------------------

@pytest.fixture
def board():
    b = SimulatedBoard(START)
    yield b
    b.close()


def test_board_records_end_on_the_interval_and_keep_all_the_rain(board):
    board.run(START + HOUR + 60)
    assert [r['dateTime'] for r in board.records] == [
        START + 300 * n for n in range(1, 13)]
    tips = (START + HOUR) // 170 - (START + 10) // 170
    assert sum(r['rain'] for r in board.records) == pytest.approx(tips * 0.254, rel=0.02)


def test_board_pages_through_its_records(board):
    board.run(START + HOUR + 60)
    seen, since, more = [], 0, True
    while more:
        page = json.loads(board.page(since, 5))
        seen += [r['dateTime'] for r in page['records']]
        since, more = page['next'], page['more']
    assert seen == [r['dateTime'] for r in board.records]


def test_board_leaves_out_a_silent_sensor(board):
    board.missing = {'UV'}
    board.run(START + 700)
    assert board.records and all('UV' not in r and 'radiation' in r for r in board.records)


@pytest.mark.parametrize('line', [
    'record,binding=loop  100', 'record outTemp=nan 100', 'record outTemp= 100', 'record a=1'])
def test_sink_refuses_what_influxdb_refuses(line):
    with pytest.raises(ValueError):
        parse_line(line)


# --- fetching the driver ----------------------------------------------------------------------

@pytest.fixture
def github(monkeypatch):
    """A stand-in for GitHub. It gives the answers in `answers`, in order, and repeats the last:
    a status, 'short' for a 200 that ends early, or 'drop' for none at all. `waits` is what
    fetch slept."""
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            answer = server.answers[min(server.asked, len(server.answers) - 1)]
            server.asked += 1
            if answer == 'drop':
                return
            self.send_response(200 if answer == 'short' else answer)
            self.send_header('Content-Length', str(len(DRIVER) + (answer == 'short')))
            self.end_headers()
            self.wfile.write(DRIVER)

        def log_message(self, *args):
            pass

    server = http.server.HTTPServer(('127.0.0.1', 0), Handler)
    server.asked, server.answers, server.waits = 0, [200], []
    monkeypatch.setattr(station_module, 'UWN_URL',
                        'http://127.0.0.1:%d/%%s/%%s' % server.server_port)
    monkeypatch.setattr(station_module, 'UWN_FILES',
                        {'install.py': hashlib.sha256(DRIVER).hexdigest()})
    monkeypatch.setattr(station_module.time, 'sleep', server.waits.append)
    thread = threading.Thread(target=server.serve_forever, kwargs={'poll_interval': 0.01})
    thread.start()
    yield server
    server.shutdown()
    thread.join()
    server.server_close()


@pytest.mark.parametrize('trouble', [503, 500, 429, 'short', 'drop'])
def test_fetch_tries_again_after_a_passing_fault(github, tmp_path, trouble):
    github.answers = [trouble, trouble, 200]
    station_module.fetch_driver(str(tmp_path))
    assert (tmp_path / 'install.py').read_bytes() == DRIVER
    assert github.asked == 3 and github.waits == [2, 5]


@pytest.mark.parametrize('trouble', [503, 'short', 'drop'])
def test_fetch_gives_up_with_an_oserror(github, tmp_path, trouble):
    github.answers = [trouble]
    with pytest.raises(OSError):
        station_module.fetch_driver(str(tmp_path))
    assert github.asked == 4 and github.waits == [2, 5, 15]


def test_fetch_tries_again_when_it_cannot_connect(tmp_path, monkeypatch):
    # Raised here: on a Mac a real connection to a closed port can hang for seconds.
    asked, waits = [], []

    def refuse(url, timeout):
        asked.append(url)
        raise urllib.error.URLError(ConnectionRefusedError())

    monkeypatch.setattr(station_module.urllib.request, 'urlopen', refuse)
    monkeypatch.setattr(station_module.time, 'sleep', waits.append)
    with pytest.raises(OSError):
        station_module.fetch_driver(str(tmp_path))
    assert len(asked) == 4 and waits == [2, 5, 15]


def test_fetch_does_not_repeat_a_refusal(github, tmp_path):
    github.answers = [404, 200]
    with pytest.raises(OSError):
        station_module.fetch_driver(str(tmp_path))
    assert github.asked == 1 and github.waits == []


def test_fetch_does_not_repeat_a_file_that_is_not_the_pinned_one(github, tmp_path, monkeypatch):
    monkeypatch.setattr(station_module, 'UWN_FILES', {'install.py': '0' * 64})
    with pytest.raises(ValueError):
        station_module.fetch_driver(str(tmp_path))
    assert github.asked == 1 and not list(tmp_path.iterdir())


# --- real WeeWX -----------------------------------------------------------------------------

def _need(message):
    if os.environ.get('REQUIRE_SIMULATED_BOARD') == '1':
        pytest.fail(message)
    pytest.skip(message)


@pytest.fixture(scope='module')
def driver(tmp_path_factory):
    if not os.environ.get('WEEWX_TEST_PYTHON'):
        _need('WEEWX_TEST_PYTHON is not set')
    try:
        return station_module.fetch_driver(str(tmp_path_factory.mktemp('uwn')))
    except OSError as e:
        _need('cannot fetch the board driver: %s' % e)


class Run:
    """A board, a database server and a WeeWX station, and the loop files seen on the way."""

    def __init__(self, folder, driver_dir, cycle_s=10, **config):
        self.board = SimulatedBoard(START, cycle_s=cycle_s)
        self.sink = InfluxSink()
        self.station = station_module.Station(
            os.environ['WEEWX_TEST_PYTHON'], str(folder), driver_dir, self.board, self.sink)
        self.station.configure(**config)
        self.stretches = []      # one list of (time, raw file, board packet) per connection

    def live(self, seconds):
        """Run on while WeeWX listens, reading the loop file after every packet."""
        def on_step(t, sent):
            if sent:
                self.station.wait('loop file at %d' % t, lambda: self.station.feed_time() == t)
                self.stretches[-1].append((t, self.station.read_feed(), self.board.loops[-1]))
        self.board.run(self.board.now + seconds, on_step)

    def start(self):
        self.stretches.append([])
        self.station.start()

    def stop(self):
        newest = self.board.records[-1]['dateTime']
        self.station.wait('point for the newest record', lambda: any(
            p.time_ns == newest * NS for p in self.archive_points()))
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


@pytest.fixture(scope='module')
def outage(driver, tmp_path_factory):
    """The board runs 2 h before WeeWX is first started. 20 min in, its solar and UV sensors go
    silent. WeeWX is then stopped for 2 h, and later the network is cut for 40 min."""
    run = Run(tmp_path_factory.mktemp('outage'), driver)
    try:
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
        yield run
    finally:
        run.close()


def test_every_board_record_is_archived_once(outage):
    want = [r['dateTime'] for r in outage.board.records]
    assert len(want) == 74
    assert [r['dateTime'] for r in outage.rows] == want


def test_the_outages_were_real_and_refilled_in_pages(outage):
    """Without this, the test above could pass on an outage that never happened."""
    for (begin, end), count in ((outage.first_refill, 23), (outage.stopped, 24),
                                (outage.cut, 8)):
        times = [r['dateTime'] for r in outage.rows if begin < r['dateTime'] < end]
        assert len(times) == count
        assert not [t for t, _, _ in outage.feeds() if begin < t < end]
    assert len(outage.pages) >= 3


def test_every_record_is_uploaded_once_with_its_own_time(outage):
    assert [p.time_ns for p in outage.archive_points()] == [
        r['dateTime'] * NS for r in outage.board.records]
    assert not outage.sink.refused


def test_archive_and_points_hold_the_board_values_in_us_units(outage):
    points = {p.time_ns // NS: p.fields for p in outage.archive_points()}
    rows = {r['dateTime']: r for r in outage.rows}
    for record in outage.board.records:
        row, fields = rows[record['dateTime']], points[record['dateTime']]
        assert row['usUnits'] == 1 and row['interval'] == 5
        values = sent_values(record)
        for name in FIELDS:
            if name in values:
                assert row[name] == close(us(name, values[name])), name
                assert fields[US_FIELD[name]] == close(us(name, values[name])), name
            else:
                assert row[name] is None, name
                assert US_FIELD[name] not in fields, name


def test_refilled_points_carry_the_day_rain_of_their_own_time(outage):
    records = outage.board.records
    for point in outage.archive_points():
        t = point.time_ns // NS
        day = MIDNIGHT if t >= MIDNIGHT else MIDNIGHT - 24 * HOUR
        rain = sum(r['rain'] for r in records if day <= r['dateTime'] <= t)
        assert point.fields['dayRain_in'] == close(rain / 25.4)


def test_fields_the_board_does_not_send_are_absent_everywhere(outage):
    for _t, feed, _packet in outage.feeds():
        assert not [k for k in feed if k.startswith(('windGust10', 'rxCheckPercent'))]
    for point in outage.sink.points:
        assert not [k for k in point.fields if k.startswith(('windGust10', 'rxCheckPercent'))]
    assert all(r['rxCheckPercent'] is None for r in outage.rows)


def test_loop_file_meets_the_contract_until_the_next_packet(outage):
    checked = 0
    for stretch in outage.stretches:
        for (t, raw, _), (following, _, _) in zip(stretch, stretch[1:]):
            for now in (t, following):
                result = check_contract.check_loop(raw, now=now, max_age=30)
                assert result.status == 0 and not result.findings, result
            checked += 1
    assert checked > 500


def _check_feed(run, skip=()):
    """Every key the board feeds is its newest value, at most TTL old, or absent."""
    for stretch in run.stretches:
        cache = {}
        for t, raw, packet in stretch:
            feed = json.loads(raw)
            for name, value in sent_values(packet).items():
                cache[name] = (value, t)
            for name in set(FIELDS) - NOT_IN_FEED - set(skip):
                key = US_FIELD[name]
                value, seen = cache.get(name, (None, 0))
                if value is not None and t - seen <= TTL:
                    assert feed.get(key) == close(us(name, value)), (t, key)
                else:
                    assert key not in feed, (t, key)


def test_loop_file_holds_the_newest_value_in_us_units(outage):
    _check_feed(outage)


def test_a_silent_sensor_leaves_the_loop_file(outage):
    after = [f for t, f, _ in outage.feeds() if t > outage.silent_from + TTL + 10]
    before = [f for t, f, _ in outage.feeds() if t <= outage.silent_from]
    assert before and all('UV' in f and 'radiation_Wpm2' in f for f in before)
    assert after and not any('UV' in f or 'radiation_Wpm2' in f for f in after)


def test_loop_interval_is_the_board_cycle(outage):
    assert {f['loop_interval_s'] for _, f, _ in outage.feeds() if 'loop_interval_s' in f} == {10.0}


def test_nothing_was_logged_as_an_error(outage):
    bad = [line for line in outage.station.log_lines()
           if line.startswith(('ERROR', 'CRITICAL')) or 'Traceback' in line]
    assert not bad
    with open(outage.station.output) as f:
        assert 'Traceback' not in f.read()


@pytest.fixture(scope='module')
def slow_cycle(driver, tmp_path_factory):
    """The board's default 30 s cycle, where it sends a packet with a time and nothing else after
    each period; a METRICWX database; loop packets uploaded too."""
    run = Run(tmp_path_factory.mktemp('slow'), driver, cycle_s=30, target_unit='METRICWX',
              influx={'binding': 'loop,archive'})
    try:
        run.board.run(START + HOUR)
        run.start()
        run.live(HOUR)
        run.stop()
        run.rows = run.station.rows()
        yield run
    finally:
        run.close()


def _time_only(run):
    return [(t, feed) for t, feed, packet in run.feeds() if set(packet) == {'dateTime'}]


def test_metric_database_keeps_metric_values_and_the_loop_file_stays_us(slow_cycle):
    points = {p.time_ns // NS: p.fields for p in slow_cycle.archive_points()}
    assert len(points) == len(slow_cycle.board.records) == len(slow_cycle.rows)
    for record, row in zip(slow_cycle.board.records, slow_cycle.rows):
        assert row['usUnits'] == 17
        for name, value in sent_values(record).items():
            assert row[name] == close(value), name
            assert points[record['dateTime']][METRICWX_FIELD[name]] == close(value), name
    _check_feed(slow_cycle, skip=['rainRate'])


def test_a_packet_with_only_a_time_keeps_the_loop_file_whole(slow_cycle):
    """All but a run's first: nothing is cached yet when that one is time-only."""
    bare = _time_only(slow_cycle)
    assert len(bare) == 12
    for t, feed in bare[1:]:
        assert check_contract.check_loop(json.dumps(feed), now=t, max_age=30).status == 0
        assert {US_FIELD[n] for n in set(FIELDS) - NOT_IN_FEED - {'windDir'}} <= set(feed)


def test_weewx_works_out_its_own_rain_rate_for_a_time_only_packet(slow_cycle):
    """Not ours, and pinned here so a change is seen: with WeeWX's stock setting the loop file
    shows WeeWX's rate for one packet in each period and the board's for the rest."""
    assert all(feed['rainRate_inch_per_hour'] != close(us('rainRate', 5.4))
               for _, feed in _time_only(slow_cycle))
    assert all(feed['rainRate_inch_per_hour'] == close(us('rainRate', 5.4))
               for _, feed, packet in slow_cycle.feeds() if 'rainRate' in packet)


def test_loop_and_archive_points_do_not_mix(slow_cycle):
    loops = slow_cycle.sink.series('record,binding=loop')
    assert [p.time_ns for p in loops] == [r['dateTime'] * NS for r in slow_cycle.board.loops]
    assert not slow_cycle.sink.refused


def test_chosen_inputs_never_send_an_empty_point(driver, tmp_path):
    """With only some values chosen, a time-only packet has none of them. Also: rainRate =
    hardware keeps WeeWX's own rate out of the loop file."""
    run = Run(tmp_path, driver, cycle_s=30, rain_rate='hardware',
              influx={'binding': 'loop,archive', 'obs_to_upload': 'none',
                      'inputs': {'outTemp': {}}, 'retry_wait': '0'})
    try:
        run.board.run(START + 600)
        run.start()
        run.live(1230)
        run.stop()
        assert len(_time_only(run)) == 5
        assert not run.sink.refused
        assert len(run.sink.series('record,binding=loop')) == len(run.board.loops) - 5
        _check_feed(run)
    finally:
        run.close()


@pytest.mark.parametrize('binding', ['archive', 'loop,archive'])
def test_refill_reaches_a_late_influxdb(driver, tmp_path, binding):
    """A computer that restarts: WeeWX refills an hour while InfluxDB does not answer yet (#727)."""
    run = Run(tmp_path, driver, influx={'binding': binding, 'retry_wait': '0'})
    try:
        run.board.run(START + HOUR)
        run.sink.down = True
        run.start()
        # Far past the three tries that used to be the end of a record.
        run.station.wait('many refused writes', lambda: run.sink.turned_away >= 30)
        assert not run.sink.points
        run.sink.down = False
        run.live(630)
        run.stop()
        records = [r['dateTime'] for r in run.board.records]
        assert [r['dateTime'] for r in run.station.rows()] == records
        assert [p.time_ns // NS for p in run.archive_points()] == records
        # One line when it starts to hold, one when it ends, however long it takes.
        log = '\n'.join(run.station.log_lines())
        assert log.count('InfluxDB does not answer') == 1
        assert log.count('InfluxDB answers again') == 1
    finally:
        run.close()


def test_weewx_stops_while_the_loop_file_is_written(driver, tmp_path):
    """weewxd stops by raising an exception wherever it is. The writer caught it, and WeeWX ran
    on. A pipe nobody reads, in the place of the writer's temporary file, holds it there."""
    run = Run(tmp_path, driver)
    try:
        run.board.run(START + 600)
        run.start()
        run.live(30)
        before = run.station.feed_time()
        os.mkfifo(run.station.feed + '.tmp')
        run.board.run(run.board.now + 10)
        time.sleep(1)
        assert run.station.feed_time() == before      # it is held
        run.station.stop()
        assert 'failed to write' not in '\n'.join(run.station.log_lines())
    finally:
        run.close()


def test_weewx_stops_while_a_record_is_held(driver, tmp_path):
    """Holding must not use up the 20 s WeeWX gives the thread when it stops."""
    run = Run(tmp_path, driver, influx={'retry_wait': '0'})
    try:
        run.board.run(START + 600)
        run.sink.down = True
        run.start()
        run.station.wait('many refused writes', lambda: run.sink.turned_away >= 30)
        run.station.stop()
        assert not run.sink.points
        assert 'Unable to shut down' not in '\n'.join(run.station.log_lines())
    finally:
        run.close()
