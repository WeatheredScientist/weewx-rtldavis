"""The bad-reading checks in real WeeWX (DEC-0272, #475; docs/PORTABLE-QC-DESIGN.md §10).

`extensions/readingqc/`, installed with weectl into stock WeeWX 5 behind the simulated Heltec
board of tests/uwn_sim/, beside our loop writer and InfluxDB uploader. Simulated results: no
board, and no station but our Davis, has been seen.

Needs a Python that has WeeWX 5, and the network for the board's driver:

    python3 -m venv /tmp/wx && /tmp/wx/bin/pip install weewx==5.6.0
    WEEWX_TEST_PYTHON=/tmp/wx/bin/python .venv/bin/python -m pytest tests/test_reading_qc_weewx.py

It is skipped without one; REQUIRE_SIMULATED_BOARD=1 makes that a failure.
"""
import json
import os
import subprocess

import pytest

from uwn_sim import station as station_module
from uwn_sim.board import FIELDS
from uwn_sim.run import HOUR, NS, START, Run, play_outage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXTENSION = os.path.join(ROOT, 'extensions', 'readingqc')
ME = 'user.reading_qc.ReadingQC'
WRITER = 'user.loop_json_writer.LoopJsonWriter'
TTL = 300

MPS = 3600 / 1609.344       # m/s to mph
TO_US = {'degree_C': lambda v: v * 9 / 5 + 32, 'mbar': lambda v: v / 33.86389,
         'meter_per_second': lambda v: v * MPS, 'mm': lambda v: v / 25.4,
         'mm_per_hour': lambda v: v / 25.4}
US_FIELD = {
    'outTemp': 'outTemp_F', 'outHumidity': 'outHumidity', 'barometer': 'barometer_inHg',
    'pressure': 'pressure_inHg', 'windSpeed': 'windSpeed_mph', 'windGust': 'windGust_mph',
    'windDir': 'windDir', 'rain': 'rain_in', 'rainRate': 'rainRate_inch_per_hour',
    'radiation': 'radiation_Wpm2', 'UV': 'UV'}
NOT_IN_FEED = {'pressure', 'rain'}
WIND = {'windSpeed', 'windGust', 'windDir'}


def us(name, value):
    return TO_US.get(FIELDS[name][0], lambda v: v)(value)


def close(value):
    return pytest.approx(value, rel=1e-4, abs=1e-4)


def sent_values(record):
    out = {k: v for k, v in record.items() if k in FIELDS}
    if out.get('windSpeed') == 0:
        out.pop('windDir', None)
    return out


def _need(message):
    if os.environ.get('REQUIRE_SIMULATED_BOARD') == '1':
        pytest.fail(message)
    pytest.skip(message)


@pytest.fixture(scope='module')
def python():
    if not os.environ.get('WEEWX_TEST_PYTHON'):
        _need('WEEWX_TEST_PYTHON is not set')
    return os.environ['WEEWX_TEST_PYTHON']


@pytest.fixture(scope='module')
def driver(python, tmp_path_factory):
    try:
        return station_module.fetch_driver(str(tmp_path_factory.mktemp('uwn')))
    except OSError as e:
        _need('cannot fetch the board driver: %s' % e)


# --- §10.2: every false reading of the design's §1, live and refilled -------------------------

# Seconds after START. The board runs an hour alone, then WeeWX listens. Each false reading has
# a five-minute record to itself; the wind is calm for the first 20 minutes of every hour, and
# every wind fault is outside that.
REFILLED_298 = 1510     # gust +130 m/s, in a record WeeWX refills: over the limit
REFILLED_116 = 2410     # gust +52 m/s, refilled: nothing to compare it with, so kept
LIVE_GUST = 5110        # gust +52 m/s for one cycle
LIVE_TEMP = 5710        # temperature +12.8 degC for 30 s
LIVE_RAIN = 6310        # rain +20 mm in one packet
END = 7230


def record_end(at):
    return START + (at + 299) // 300 * 300


# record end -> the fields the record must lose
REMOVED = {
    record_end(REFILLED_298): WIND,
    record_end(LIVE_GUST): WIND,
    record_end(LIVE_TEMP): {'outTemp'},
    record_end(LIVE_RAIN): {'rain'},
}
# The board's rain rate goes with refused rain, and WeeWX then works out its own from the rain
# that passed (stock `rainRate = prefer_hardware`), as it does for the board's time-only packets
# (tests/test_simulated_board.py). So the rate is not empty there: it is WeeWX's, and small.
BOARD_RATE = 5.4 / 25.4     # in/h, the stand-in's constant


@pytest.fixture(scope='module')
def faulted(driver, tmp_path_factory):
    run = Run(tmp_path_factory.mktemp('faulted'), driver, reading_qc='last',
              influx={'binding': 'loop,archive'})
    try:
        run.board.faults = [
            ('windGust', START + REFILLED_298, START + REFILLED_298 + 10, 130.0),
            ('windGust', START + REFILLED_116, START + REFILLED_116 + 10, 52.0),
            ('windGust', START + LIVE_GUST, START + LIVE_GUST + 10, 52.0),
            ('outTemp', START + LIVE_TEMP, START + LIVE_TEMP + 30, 12.8),
            ('rain', START + LIVE_RAIN, None, 20.0)]
        run.board.run(START + HOUR)
        run.start()
        run.live(END - HOUR)
        run.stop()
        run.rows = run.station.rows()
        run.sent = {p['dateTime']: p for p in run.board.loops}
        # (time, field) of every loop value that must be refused
        run.refused = {(START + LIVE_GUST, name) for name in WIND}
        run.refused.add((START + LIVE_RAIN, 'rain'))
        run.refused |= {(t, 'outTemp') for t, p in run.sent.items() if p.get('outTemp', 0) > 10}
        yield run
    finally:
        run.close()


def test_the_board_really_sent_the_false_readings(faulted):
    """Without this, every test below could pass on a fault that never happened."""
    records = {r['dateTime']: r for r in faulted.board.records}
    assert records[record_end(REFILLED_298)]['windGust'] > 130
    assert 52 < records[record_end(REFILLED_116)]['windGust'] < 62
    assert 52 < records[record_end(LIVE_GUST)]['windGust'] < 62
    assert faulted.sent[START + LIVE_GUST]['windGust'] > 52
    assert faulted.sent[START + LIVE_RAIN]['rain'] >= 20
    assert records[record_end(LIVE_RAIN)]['rain'] >= 20
    hot = sorted(t for t, name in faulted.refused if name == 'outTemp')
    assert len(hot) == 3 and hot[0] >= START + LIVE_TEMP and hot[-1] - hot[0] == 20
    # one false reading sent again each cycle, as the board does: the same number three times
    assert len({faulted.sent[t]['outTemp'] for t in hot}) == 1
    neighbors = (records[record_end(LIVE_TEMP) - 300]['outTemp']
                 + records[record_end(LIVE_TEMP) + 300]['outTemp']) / 2
    assert records[record_end(LIVE_TEMP)]['outTemp'] - neighbors == pytest.approx(1.28, abs=0.2)


def test_the_loop_file_never_shows_a_false_reading_and_loses_nothing_else(faulted):
    """A refused value does not blank its key: the writer keeps the last good one."""
    checked = 0
    for stretch in faulted.stretches:
        cache = {}
        for t, raw, packet in stretch:
            feed = json.loads(raw)
            for name, value in sent_values(packet).items():
                if (t, name) not in faulted.refused:
                    cache[name] = (value, t)
            for name in set(FIELDS) - NOT_IN_FEED:
                value, seen = cache.get(name, (None, 0))
                if (t, name) == (START + LIVE_RAIN, 'rainRate'):
                    assert 0 < feed['rainRate_inch_per_hour'] < BOARD_RATE
                elif value is not None and t - seen <= TTL:
                    assert feed.get(US_FIELD[name]) == close(us(name, value)), (t, name)
                    checked += 1
                else:
                    assert US_FIELD[name] not in feed, (t, name)
            assert feed.get('windGust_mph', 0) < 30 and feed.get('outTemp_F', 0) < 45
    assert checked > 3000


def test_loop_points_lack_only_the_refused_values(faulted):
    points = {p.time_ns // NS: p.fields for p in faulted.sink.series('record,binding=loop')}
    assert len(points) == len(faulted.sent)
    for t, packet in faulted.sent.items():
        for name, value in sent_values(packet).items():
            if (t, name) in faulted.refused:
                assert US_FIELD[name] not in points[t], (t, name)
            elif (t, name) == (START + LIVE_RAIN, 'rainRate'):
                assert 0 < points[t]['rainRate_inch_per_hour'] < BOARD_RATE
            else:
                assert points[t][US_FIELD[name]] == close(us(name, value)), (t, name)


def test_records_lose_the_false_readings_and_nothing_else(faulted):
    points = {p.time_ns // NS: p.fields for p in faulted.sink.series('record,binding=archive')}
    rows = {r['dateTime']: r for r in faulted.rows}
    assert sorted(rows) == [r['dateTime'] for r in faulted.board.records] == sorted(points)
    assert len(rows) == 24
    for record in faulted.board.records:
        t = record['dateTime']
        gone = REMOVED.get(t, set())
        values = sent_values(record)
        for name in FIELDS:
            if (t, name) == (record_end(LIVE_RAIN), 'rainRate'):
                assert 0 < rows[t][name] < BOARD_RATE
                assert points[t]['rainRate_inch_per_hour'] == close(rows[t][name])
            elif name in values and name not in gone:
                assert rows[t][name] == close(us(name, values[name])), (t, name)
                assert points[t][US_FIELD[name]] == close(us(name, values[name])), (t, name)
            else:
                assert rows[t][name] is None, (t, name)
                assert US_FIELD[name] not in points[t], (t, name)
    assert not faulted.sink.refused


def test_what_weewx_works_out_from_a_removed_value_is_empty_too(faulted):
    rows = {r['dateTime']: r for r in faulted.rows}
    for t, row in rows.items():
        hot, windless = t == record_end(LIVE_TEMP), 'windSpeed' in REMOVED.get(t, ())
        assert (row['dewpoint'] is None) == hot, t
        assert (row['heatindex'] is None) == hot, t
        assert (row['windchill'] is None) == (hot or windless), t
        assert (row['windrun'] is None) == windless, t


def test_the_refilled_gust_with_nothing_to_compare_is_kept_and_logged(faulted):
    rows = {r['dateTime']: r for r in faulted.rows}
    assert 116 < rows[record_end(REFILLED_116)]['windGust'] < 140
    kept = [line for line in faulted.station.log_lines() if 'no live packets to compare' in line]
    assert len(kept) == 1 and '(%d): windGust' % record_end(REFILLED_116) in kept[0]


def test_the_log_has_one_line_as_a_run_starts_and_one_as_it_ends(faulted):
    lines = [line.split('ReadingQC: ', 1)[1] for line in faulted.station.log_lines()
             if 'ReadingQC: ' in line]
    ends = [line for line in lines if ' accepted after ' in line]
    starts = [line.split()[0] for line in lines if ' refused: ' in line and line not in ends]
    removed = [line.split('): ')[1].split()[0] for line in lines if ' removed: ' in line]
    assert starts == ['windGust', 'outTemp', 'rain']
    assert [line.split()[0] for line in ends] == ['windGust', 'outTemp', 'rain']
    assert 'after 3 refused: they were false' in ends[1]
    assert removed == ['windGust', 'windGust', 'outTemp', 'rain']
    text = '\n'.join(faulted.station.log_lines())
    assert 'rejecting' not in text and 'implausible' not in text


def test_nothing_was_logged_as_an_error(faulted):
    """Also the service's own check of its place in the list, which logs an ERROR."""
    lines = faulted.station.log_lines()
    assert not [line for line in lines
                if line.startswith(('ERROR', 'CRITICAL')) or 'Traceback' in line]
    assert len([line for line in lines if 'ReadingQC 1.' in line and 'step check on' in line]) == 1
    with open(faulted.station.output) as f:
        assert 'Traceback' not in f.read()


# --- §10.3: six hours without false readings ---------------------------------------------------

@pytest.fixture(scope='module')
def clean_pair(driver, tmp_path_factory):
    """The outage run of tests/test_simulated_board.py, with the service and without."""
    runs = []
    try:
        for name, reading_qc in (('plain', None), ('checked', 'first')):
            run = Run(tmp_path_factory.mktemp(name), driver, reading_qc=reading_qc,
                      influx={'binding': 'loop,archive'})
            runs.append(run)
            play_outage(run)
        yield runs
    finally:
        for run in runs:
            run.close()


def test_six_clean_hours_give_the_same_output_with_the_service_as_without(clean_pair):
    plain, checked = clean_pair
    assert len(plain.rows) == 74 and checked.rows == plain.rows
    feeds = [[(t, raw) for t, raw, _ in stretch] for stretch in plain.stretches]
    assert sum(map(len, feeds)) > 500
    assert [[(t, raw) for t, raw, _ in stretch] for stretch in checked.stretches] == feeds
    for series in ('record,binding=loop', 'record,binding=archive'):
        assert plain.sink.series(series) and checked.sink.series(series) == plain.sink.series(
            series)


def test_in_six_clean_hours_nothing_is_refused(clean_pair):
    lines = [line for line in clean_pair[1].station.log_lines() if 'ReadingQC' in line]
    assert len(lines) == 2 and all('step check on' in line for line in lines)   # two starts
    assert not [line for line in clean_pair[0].station.log_lines() if 'ReadingQC' in line]


# --- §10.4: installing ---------------------------------------------------------------------

def _services(conf):
    import configobj
    return configobj.ConfigObj(conf, file_error=True)['Engine']['Services']['process_services']


def _edit(conf, change):
    import configobj
    config = configobj.ConfigObj(conf, file_error=True)
    change(config)
    config.write()


@pytest.mark.parametrize('ours_first', [True, False])
def test_install_reinstall_and_uninstall_keep_the_order_and_the_users_settings(
        python, tmp_path, ours_first):
    root = str(tmp_path / 'station')
    conf = os.path.join(root, 'weewx.conf')
    station_module.weectl(python, 'station', 'create', root, '--no-prompt',
                          '--driver=weewx.drivers.simulator')
    stock = list(_services(conf))
    assert stock[:3] == ['weewx.engine.StdConvert', 'weewx.engine.StdCalibrate',
                         'weewx.engine.StdQC']

    def theirs(config):     # a limit of the user's own, written before we arrive
        config['StdQC']['MinMax']['windGust'] = ['0', '150', 'mile_per_hour']
    _edit(conf, theirs)

    ours = station_module.stage_reading_qc(str(tmp_path / 'readingqc'))
    writer = station_module.stage_extension(str(tmp_path / 'loopjson'), 'loopjson',
                                            'loop_json_writer.py')
    for extension in ((ours, writer) if ours_first else (writer, ours)):
        station_module.weectl(python, 'extension', 'install', extension, '--config', conf,
                              '--yes')
    want = stock[:3] + [ME] + stock[3:] + [WRITER]
    assert _services(conf) == want
    module = os.path.join(root, 'bin', 'user', 'reading_qc.py')
    assert os.path.exists(module)

    def edited(config):     # the user changes a setting, and the order gets broken
        config['ReadingQC']['MaxStep']['outTemp'] = ['6', 'degree_C']
        config['ReadingQC']['Rain']['max_rate'] = 'off'
        config['Engine']['Services']['process_services'] = stock + [WRITER, ME]
    _edit(conf, edited)
    station_module.weectl(python, 'extension', 'install', ours, '--config', conf, '--yes')
    import configobj
    config = configobj.ConfigObj(conf, file_error=True)
    assert config['Engine']['Services']['process_services'] == want
    assert config['ReadingQC']['MaxStep']['outTemp'] == ['6', 'degree_C']
    assert config['ReadingQC']['Rain']['max_rate'] == 'off'
    assert config['ReadingQC']['MaxStep']['windGust'] == ['20', 'meter_per_second']
    assert config['StdQC']['MinMax']['windGust'] == ['0', '150', 'mile_per_hour']

    station_module.weectl(python, 'extension', 'uninstall', 'readingqc', '--config', conf,
                          '--yes')
    config = configobj.ConfigObj(conf, file_error=True)
    assert config['Engine']['Services']['process_services'] == stock + [WRITER]
    assert 'ReadingQC' not in config
    assert config['StdQC']['MinMax']['windGust'] == ['0', '150', 'mile_per_hour']
    assert 'LoopJsonWriter' in config and not os.path.exists(module)


# --- §7 and §9 with WeeWX's own unit tables ------------------------------------------------

_IN_WEEWX = r'''
import json, sys
sys.path.insert(0, sys.argv[1])
import weewx
import reading_qc


class Engine:
    def __init__(self):
        self.bound = []

    def bind(self, event_type, callback):
        self.bound.append(event_type)


class Event:
    def __init__(self, packet):
        self.packet = packet


def service(**station):
    engine = Engine()
    config = {'Engine': {'Services': {'process_services': [
        'weewx.engine.StdQC', 'user.reading_qc.ReadingQC', 'weewx.wxservices.StdWXCalculate']}}}
    config.update(station)
    return reading_qc.ReadingQC(engine, config), engine


out = {'version': weewx.__version__, 'systems': {}, 'refused': {}}
svc, engine = service()
out['bound'] = engine.bound == [weewx.NEW_LOOP_PACKET, weewx.NEW_ARCHIVE_RECORD]
for name, system in (('US', weewx.US), ('METRIC', weewx.METRIC), ('METRICWX', weewx.METRICWX)):
    rules = svc._rules({'usUnits': system})
    out['systems'][name] = {'steps': rules.steps, 'limits': rules.limits,
                            'rain': [rules.rain_rate, rules.rain_allowance], 'units': rules.units}
for name, system, cold, false in (('US', weewx.US, 34.0, 57.0), ('METRIC', weewx.METRIC, 1.0, 13.8),
                                  ('METRICWX', weewx.METRICWX, 1.0, 13.8)):
    svc, _ = service()
    packets = [{'dateTime': t, 'usUnits': system, 'outTemp': v}
               for t, v in ((0, cold), (10, false), (20, cold))]
    for packet in packets:
        svc.new_loop_packet(Event(packet))
    out['refused'][name] = [p['outTemp'] for p in packets]
rtldavis = {'Station': {'station_type': 'Rtldavis'}, 'Rtldavis': {'driver': 'user.rtldavis'}}
out['behind_rtldavis'] = service(**rtldavis)[1].bound
rtldavis['Rtldavis']['sensor_qc'] = 'false'
out['sensor_qc_off'] = len(service(**rtldavis)[1].bound)
print(json.dumps(out))
'''


def test_units_and_standing_down_in_real_weewx(python):
    done = subprocess.run([python, '-c', _IN_WEEWX, EXTENSION], stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, text=True)
    assert done.returncode == 0, done.stderr
    out = json.loads(done.stdout.splitlines()[-1])
    us_, metric, wx = (out['systems'][s] for s in ('US', 'METRIC', 'METRICWX'))
    # A step of 4 degree_C is 7.2 degree_F. WeeWX's converter, given 4 degree_C, answers 39.2.
    assert us_['steps'] == pytest.approx({
        'outTemp': 7.2, 'outHumidity': 10.0, 'UV': 8.0, 'windSpeed': 20 * MPS,
        'windGust': 20 * MPS}, rel=1e-4)
    assert metric['steps'] == pytest.approx({
        'outTemp': 4.0, 'outHumidity': 10.0, 'UV': 8.0, 'windSpeed': 72.0, 'windGust': 72.0},
        rel=1e-6)
    assert wx['steps'] == pytest.approx({
        'outTemp': 4.0, 'outHumidity': 10.0, 'UV': 8.0, 'windSpeed': 20.0, 'windGust': 20.0},
        rel=1e-6)
    for system, gust in ((us_, 200.0), (metric, 321.8688), (wx, 89.408)):
        assert sorted(system['limits']) == ['UV', 'radiation', 'windGust']
        assert system['limits']['windGust'] == pytest.approx([0.0, gust], rel=1e-4)
        assert system['limits']['UV'] == pytest.approx([0.0, 20.0])
        assert system['limits']['radiation'] == pytest.approx([0.0, 1800.0])
    assert us_['rain'] == pytest.approx([400 / 25.4, 5 / 25.4], rel=1e-6)
    assert metric['rain'] == pytest.approx([40.0, 0.5], rel=1e-6)
    assert wx['rain'] == pytest.approx([400.0, 5.0], rel=1e-6)
    assert us_['units']['outTemp'] == 'degree_F' and wx['units']['windGust'] == 'meter_per_second'
    assert out['refused'] == {'US': [34.0, None, 34.0], 'METRIC': [1.0, None, 1.0],
                              'METRICWX': [1.0, None, 1.0]}
    assert out['bound'] is True
    assert out['behind_rtldavis'] == [] and out['sensor_qc_off'] == 2
