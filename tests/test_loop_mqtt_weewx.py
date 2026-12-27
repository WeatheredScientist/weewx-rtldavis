"""The MQTT output in real WeeWX with a real broker (DEC-0274, docs/MQTT-OUTPUT-DESIGN.md §9).

`extensions/loopmqtt/`, installed with weectl into stock WeeWX 5 behind the simulated Heltec board
of tests/uwn_sim/, beside our loop writer and InfluxDB uploader, and Mosquitto. The broker is down
when WeeWX starts, and later gone for 40 minutes of the station's time.

Needs a Python that has WeeWX 5 and paho-mqtt, Mosquitto, openssl, and the network for the board's
driver:

    python3 -m venv /tmp/wx && /tmp/wx/bin/pip install weewx==5.6.0 paho-mqtt
    WEEWX_TEST_PYTHON=/tmp/wx/bin/python .venv/bin/python -m pytest tests/test_loop_mqtt_weewx.py

MOSQUITTO names a broker program that is not on PATH. Without one of these the tests are skipped;
REQUIRE_SIMULATED_BOARD=1 makes that a failure. LOOPMQTT_RECORD=file keeps what the first test's
station sent, for tests/ha_mqtt/.
"""
import calendar
import json
import os
import subprocess
import sys
import time

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'contract'))
import check_contract  # noqa: E402
from uwn_sim import station as station_module  # noqa: E402
from uwn_sim.mqtt import Broker, Listener, find_mosquitto  # noqa: E402
from uwn_sim.run import HOUR, START, Run  # noqa: E402

MIDNIGHT = calendar.timegm((2035, 1, 16, 5, 0, 0))      # in the Eastern time WeeWX runs on
LOOP, DAY, STATUS = 'weewx/weewx/loop', 'weewx/weewx/day', 'weewx/weewx/status'
DISCOVERY = 'homeassistant/device/weewx/config'
SECRET = 'correct, horse battery'


def _need(message):
    if os.environ.get('REQUIRE_SIMULATED_BOARD') == '1':
        pytest.fail(message)
    pytest.skip(message)


@pytest.fixture(scope='module')
def python():
    if not os.environ.get('WEEWX_TEST_PYTHON'):
        _need('WEEWX_TEST_PYTHON is not set')
    if not find_mosquitto():
        _need('there is no mosquitto')
    found = subprocess.run([os.environ['WEEWX_TEST_PYTHON'], '-c', 'import paho.mqtt.client'],
                           capture_output=True)
    if found.returncode:
        _need('that Python has no paho-mqtt')
    return os.environ['WEEWX_TEST_PYTHON']


@pytest.fixture(scope='module')
def driver(python, tmp_path_factory):
    try:
        return station_module.fetch_driver(str(tmp_path_factory.mktemp('uwn')))
    except OSError as e:
        _need('cannot fetch the board driver: %s' % e)


class Watched(Run):
    """A run with a broker and a listener."""

    def __init__(self, folder, driver, broker, mqtt, **more):
        self.broker, self.listeners = broker, []
        super().__init__(folder, driver, loop_mqtt=more.pop('loop_mqtt', 'last'), mqtt=dict(
            {'host': 'localhost', 'port': str(broker.port)}, **mqtt), **more)

    def broker_up(self):
        self.broker.start()
        self.listeners.append(Listener(self.broker.spy_port, lambda: self.board.now))

    def broker_gone(self):
        self.broker.kill()
        self.listeners[-1].close()

    def on(self, topic):
        return [m for one in self.listeners for m in one.on(topic)]

    def wait_status(self, want):
        self.station.wait('status %s' % want, lambda: [
            m.payload for m in self.listeners[-1].on(STATUS)][-1:] == [want], timeout=40)

    def caught_up(self):
        """Wait until the listener has the newest packet. WeeWX is done with a packet before its
        message has crossed the broker, so a test that looks at once can miss the last one."""
        newest = self.feeds()[-1][0]
        self.station.wait('the message of the newest packet', lambda: [
            json.loads(m.payload)['dateTime'] for m in self.listeners[-1].on(LOOP)[-1:]] == [newest])

    def close(self):
        super().close()
        self.broker.kill()
        for one in self.listeners:
            one.close()


def rain_in(run, begin, end):
    """Inches in the board's records after `begin` up to `end`."""
    return sum(r['rain'] for r in run.board.records if begin < r['dateTime'] <= end) / 25.4


# --- a broker that comes and goes ---------------------------------------------------------------

@pytest.fixture(scope='module')
def comes_and_goes(driver, tmp_path_factory):
    folder = tmp_path_factory.mktemp('comes')
    run = Watched(folder, driver, Broker(folder), {})
    try:
        run.board.run(START + 2 * HOUR)
        run.start()
        run.live(600)                       # no broker yet
        run.broker_up()
        run.wait_status(b'online')
        run.first_up = run.board.now
        run.live(600)
        run.board.missing = {'UV', 'radiation'}
        run.silent_from = run.board.now
        run.live(1230)
        run.stop()
        run.wait_status(b'offline')
        run.wait_offline = [m.payload for m in run.on(STATUS)]
        run.board.run(run.board.now + 2 * HOUR)
        run.board.missing = set()
        run.start()
        run.wait_status(b'online')
        run.live(1200)
        run.gone = run.board.now
        run.caught_up()
        run.broker_gone()
        run.live(2400)
        run.back = run.board.now
        run.broker_up()
        run.wait_status(b'online')
        run.live(1800)
        run.stop()
        run.wait_status(b'offline')
        run.rows = run.station.rows()
        if os.environ.get('LOOPMQTT_RECORD'):
            with open(os.environ['LOOPMQTT_RECORD'], 'w') as f:
                json.dump([[m.seen, m.topic, m.payload.decode('utf-8')]
                           for one in run.listeners for m in one.messages], f)
        yield run
    finally:
        run.close()


def test_weewx_never_stops_and_every_record_is_archived(comes_and_goes):
    run = comes_and_goes
    want = [r['dateTime'] for r in run.board.records]
    assert len(want) == 74
    assert [r['dateTime'] for r in run.rows] == want
    # every packet of the board had its loop file: `live` waits for each
    assert len(run.feeds()) > 600


def test_loop_messages_are_the_loop_file_byte_for_byte(comes_and_goes):
    files = {raw for stretch in comes_and_goes.stretches for _, raw, _ in stretch}
    sent = comes_and_goes.on(LOOP)
    assert len(sent) > 350
    for message in sent:
        assert message.payload in files
        now = json.loads(message.payload)['dateTime']
        result = check_contract.check_loop(message.payload, now=now, max_age=30)
        assert result.status == 0 and not result.findings, result


def test_nothing_is_replayed_and_every_connected_packet_is_sent(comes_and_goes):
    """Each packet of the time the broker was there, once (the newest again on connecting), and
    none of the time it was not."""
    run = comes_and_goes
    times = [json.loads(m.payload)['dateTime'] for m in run.on(LOOP)]
    assert times == sorted(times)
    packets = [t for t, _, _ in run.feeds()]
    want = [t for t in packets if run.first_up < t <= run.gone or t > run.back]
    extra = set(times) - set(want)
    assert set(want) <= set(times)
    assert extra <= {run.first_up, run.back}
    assert len(times) <= len(want) + 4


def test_messages_come_back_after_the_broker(comes_and_goes):
    after = [m for m in comes_and_goes.listeners[-1].on(LOOP)]
    assert json.loads(after[0].payload)['dateTime'] <= comes_and_goes.back + 10
    topics = [m.topic for m in comes_and_goes.listeners[-1].messages]
    assert topics.index(STATUS) < topics.index(DISCOVERY) < topics.index(LOOP)


def test_a_clean_stop_says_offline(comes_and_goes):
    assert comes_and_goes.wait_offline == [b'online', b'offline']
    assert [m.payload for m in comes_and_goes.listeners[-1].on(STATUS)] == [
        b'online', b'offline']


def test_only_the_status_is_kept_by_the_broker(comes_and_goes):
    late = Listener(comes_and_goes.broker.spy_port, lambda: 0)
    try:
        time.sleep(0.5)
        assert [(m.topic, m.payload, m.retained) for m in late.messages] == [
            (STATUS, b'offline', True)]
    finally:
        late.close()


def test_day_rain_is_the_board_rain_since_midnight(comes_and_goes):
    sent = [json.loads(m.payload) for m in comes_and_goes.on(DAY)]
    assert len({d['dateTime'] for d in sent}) > 15
    assert {d['dateTime'] > MIDNIGHT for d in sent} == {True, False}
    for d in sent:
        begin = MIDNIGHT if d['dateTime'] > MIDNIGHT else MIDNIGHT - 24 * HOUR
        assert d['dayRain_in'] == pytest.approx(
            rain_in(comes_and_goes, begin, d['dateTime']), abs=2e-4)


def test_a_silent_sensor_leaves_the_messages(comes_and_goes):
    run = comes_and_goes
    seen = [json.loads(m.payload) for m in run.listeners[0].on(LOOP)]
    after = [d for d in seen if run.silent_from + 320 < d['dateTime'] < run.silent_from + 1231]
    assert after and not [d for d in after if 'UV' in d or 'radiation_Wpm2' in d]
    # and Home Assistant is still told about it, so its entity is "unknown" and not gone
    newest = [m for m in run.listeners[0].on(DISCOVERY)
              if run.silent_from < m.seen < run.silent_from + 1231]
    assert all('UV' in json.loads(m.payload)['components'] for m in newest)


def test_the_log_has_a_line_for_each_change_and_no_error(comes_and_goes):
    lines = comes_and_goes.station.log_lines()
    assert not [line for line in lines
                if line.startswith(('ERROR', 'CRITICAL')) or 'Traceback' in line]
    ours = [line.split('LoopMQTT', 1)[1] for line in lines if 'LoopMQTT' in line]
    said = [('cannot connect' in t, 'lost the' in t, ': connected' in t) for t in ours]
    assert sum(a for a, _, _ in said) == 1
    assert sum(b for _, b, _ in said) == 1
    assert sum(c for _, _, c in said) == 3
    assert len(ours) == 7, ours         # and two starts
    with open(comes_and_goes.station.output) as f:
        assert 'Traceback' not in f.read()


# --- sign-in, TLS, a metric database, every packet, live over midnight ----------------------------

@pytest.fixture(scope='module')
def guarded(driver, tmp_path_factory):
    folder = tmp_path_factory.mktemp('guarded')
    broker = Broker(folder, user=('station', SECRET), tls=True)
    run = Watched(folder, driver, broker, {
        'port': str(broker.tls_port), 'username': 'station', 'password': SECRET, 'interval': '0',
        'name': 'Smith, garden', 'tls': {'enable': 'true', 'ca_certs': broker.ca}},
        loop_mqtt='first', target_unit='METRICWX')
    try:
        run.board.run(MIDNIGHT - 1200)
        run.broker_up()
        run.start()
        run.wait_status(b'online')
        run.from_time = run.board.now
        run.live(2430)
        run.caught_up()
        yield run
    finally:
        run.close()


def test_signed_in_over_tls_every_packet_is_sent(guarded):
    times = [json.loads(m.payload)['dateTime'] for m in guarded.on(LOOP)]
    assert sorted(set(times)) == [t for t, _, _ in guarded.feeds()]
    assert json.loads(guarded.on(DISCOVERY)[-1].payload)['device']['name'] == 'Smith, garden'


def test_day_rain_starts_again_after_midnight(guarded):
    """In inches from a metric database. The 00:00 record still counts for the day before."""
    day = {}
    for m in guarded.on(DAY):
        d = json.loads(m.payload)
        day[d['dateTime']] = d['dayRain_in']
    ends = [t for t in day if t % 300 == 0]
    assert MIDNIGHT in ends and max(ends) > MIDNIGHT
    for t in ends:
        begin = MIDNIGHT if t > MIDNIGHT else MIDNIGHT - 24 * HOUR
        assert day[t] == pytest.approx(rain_in(guarded, begin, t), abs=2e-4)
    assert day[MIDNIGHT] > 0.5 > day[MIDNIGHT + 300]


def test_no_password_reaches_a_log(guarded):
    text = '\n'.join(guarded.station.log_lines()) + guarded.broker.log()
    with open(guarded.station.output) as f:
        text += f.read()
    assert 'LoopMQTT' in text and SECRET not in text and 'horse' not in text


def test_the_broker_says_offline_when_weewx_is_killed(guarded):
    """Last of this group: it ends the station."""
    guarded.station.process.kill()
    guarded.station.process.wait()
    guarded.station.process = None
    guarded.wait_status(b'offline')


# --- the ways it can go wrong ---------------------------------------------------------------------

def _short(driver, folder, broker, mqtt, seconds=330, up=True):
    run = Watched(folder, driver, broker, mqtt)
    run.board.run(START + 600)
    if up:
        run.broker_up()
    run.start()
    run.live(seconds)
    return run


def test_weewx_stops_in_time_when_the_network_swallows_everything(driver, tmp_path):
    run = _short(driver, tmp_path, Broker(tmp_path), {})
    try:
        run.wait_status(b'online')
        run.broker.freeze()
        run.live(600)
        began = time.monotonic()
        run.stop()
        assert time.monotonic() - began < 10
        assert [r['dateTime'] for r in run.station.rows()] == [
            r['dateTime'] for r in run.board.records]
    finally:
        run.close()


def _quiet(ear, seconds=1.0):
    """Wait until nothing has come for `seconds`: what WeeWX had queued before is then in."""
    seen, since = len(ear.messages), time.monotonic()
    while time.monotonic() - since < seconds:
        time.sleep(0.02)
        if len(ear.messages) != seen:
            seen, since = len(ear.messages), time.monotonic()


def test_home_assistant_coming_back_gets_everything_again(driver, tmp_path):
    run = _short(driver, tmp_path, Broker(tmp_path), {})
    try:
        run.wait_status(b'online')
        run.live(30)
        ear = run.listeners[-1]
        run.station.wait('a loop message', lambda: ear.on(LOOP))
        _quiet(ear)
        latest = ear.on(LOOP)[-1].payload
        ear.publish('homeassistant/status', 'online')
        run.station.wait('the question', lambda: ear.on('homeassistant/status'))
        _quiet(ear)
        again = ear.messages[-4:]
        assert [m.topic for m in again] == ['homeassistant/status', DISCOVERY, LOOP, DAY]
        assert again[2].payload == latest
        ear.publish('homeassistant/status', 'offline')
        _quiet(ear)
        assert ear.messages[-1].payload == b'offline', 'only "online" is answered'
    finally:
        run.close()


@pytest.mark.parametrize('case', ['wrong password', 'unknown authority', 'another name'])
def test_a_refused_station_runs_on(driver, tmp_path, case):
    broker = Broker(tmp_path, user=('station', SECRET), tls=True)
    mqtt = {'username': 'station', 'password': 'wrong'}
    said = 'refused the connection'
    if case == 'unknown authority':
        mqtt = {'port': str(broker.tls_port), 'tls': {'enable': 'true'}, 'password': SECRET}
        said = 'not trusted'
    if case == 'another name':      # the certificate is for localhost
        mqtt = {'host': '127.0.0.1', 'port': str(broker.tls_port), 'password': SECRET,
                'tls': {'enable': 'true', 'ca_certs': broker.ca}}
        said = 'not trusted'
    run = _short(driver, tmp_path, broker, mqtt)
    try:
        run.station.wait('its line', lambda: any(said in line for line in
                                                 run.station.log_lines()))
        run.stop()
        assert not run.on(LOOP) and not run.on(STATUS)
        lines = [line for line in run.station.log_lines() if 'LoopMQTT' in line]
        assert len(lines) == 2, lines
        assert [r['dateTime'] for r in run.station.rows()] == [
            r['dateTime'] for r in run.board.records]
    finally:
        run.close()
