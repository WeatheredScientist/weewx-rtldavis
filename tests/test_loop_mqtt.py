"""The MQTT output's rules alone: no WeeWX, no broker (DEC-0274, docs/MQTT-OUTPUT-DESIGN.md).

`extensions/loopmqtt/loop_mqtt.py` on stand-ins for WeeWX and for paho-mqtt, in the shape of both
versions of that library. tests/test_loop_mqtt_weewx.py runs it in real WeeWX with a real broker,
and tests/ha_mqtt/ feeds the result to the real Home Assistant.
"""
import calendar
import importlib.util
import json
import logging
import os
import re
import sys
import threading
import time
import types

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXTENSION = os.path.join(ROOT, 'extensions', 'loopmqtt')
NOW = calendar.timegm((2026, 12, 26, 18, 0, 0))
LOOP, DAY, STATUS = 'weewx/weewx/loop', 'weewx/weewx/day', 'weewx/weewx/status'
DISCOVERY = 'homeassistant/device/weewx/config'


def _load(name, path, fakes):
    """The module at path, with `fakes` in sys.modules while it loads and not after."""
    saved = {n: sys.modules.get(n) for n in fakes}
    sys.modules.update(fakes)
    try:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        for n, old in saved.items():
            if old is None:
                del sys.modules[n]
            else:
                sys.modules[n] = old


class _StdService:
    def __init__(self, engine, config_dict):
        self.engine, self.bound = engine, {}

    def bind(self, event_type, handler):
        self.bound[event_type] = handler


def _module(name, **attrs):
    module = types.ModuleType(name)
    module.__path__ = []
    vars(module).update(attrs)
    return module


class _Span:
    def __init__(self, start, stop):
        self.start, self.stop = start, stop


_weewx = _module('weewx', __version__='5.6.0', STARTUP='startup', NEW_LOOP_PACKET='loop',
                 NEW_ARCHIVE_RECORD='archive')
# WeeWX gives the total of an empty archive no unit, and cannot convert that.
_weewx.units = _module('weewx.units', convert=lambda total, unit: {'inch': total}[total[1]])
_weewx.xtypes = _module('weewx.xtypes', get_aggregate=lambda obs, span, how, manager: manager(
    obs, span, how))
_weewx.engine = _module('weewx.engine', StdService=_StdService)
_weeutil = _module('weeutil')
_weeutil.weeutil = _module('weeutil.weeutil', TimeSpan=_Span, archiveDaySpan=lambda t: _Span(
    (t - 1) // 86400 * 86400, (t - 1) // 86400 * 86400 + 86400))
lm = _load('loop_mqtt', os.path.join(EXTENSION, 'loop_mqtt.py'), {
    'weewx': _weewx, 'weewx.units': _weewx.units, 'weewx.xtypes': _weewx.xtypes,
    'weewx.engine': _weewx.engine, 'weeutil': _weeutil, 'weeutil.weeutil': _weeutil.weeutil})


# --- stand-ins ----------------------------------------------------------------------------------

class FakeClient:
    """What the service uses of paho.mqtt.client.Client."""

    def __init__(self, **about):
        self.about, self.calls, self.sent = about, [], []
        self._thread = None
        self.fail = None

    def __getattr__(self, name):
        if name.startswith('_'):
            raise AttributeError(name)
        return lambda *a, **k: self.calls.append((name, a, k))

    def loop_start(self):
        self.calls.append(('loop_start', (), {}))
        self._thread = types.SimpleNamespace(is_alive=lambda: True)

    def publish(self, topic, payload=None, qos=0, retain=False):
        if self.fail:
            raise self.fail
        self.sent.append((topic, payload, retain))

    def named(self, name):
        return [(a, k) for n, a, k in self.calls if n == name]

    def on(self, topic):
        return [payload for t, payload, _ in self.sent if t == topic]


class Reason:
    def __init__(self, text, is_failure):
        self.text, self.is_failure = text, is_failure

    def __str__(self):
        return self.text


def paho(version):
    client = _module('paho.mqtt.client', Client=FakeClient)
    if version == 2:
        client.CallbackAPIVersion = types.SimpleNamespace(VERSION2='v2')
    else:
        client.connack_string = lambda rc: 'Connection Refused: code %d.' % rc
    mqtt = _module('paho.mqtt', client=client)
    return {'paho': _module('paho', mqtt=mqtt), 'paho.mqtt': mqtt, 'paho.mqtt.client': client}


class Bench:
    """A service with a loop file, a clock and an archive the test sets."""

    def __init__(self, folder, monkeypatch, version=2, section=None, **config):
        self.path = folder / 'loop-data.txt'
        self.version, self.now, self.rain = version, NOW, {}
        for name, module in paho(version).items():
            monkeypatch.setitem(sys.modules, name, module)
        monkeypatch.setattr(lm.time, 'time', lambda: self.now)
        monkeypatch.setattr(lm.time, 'monotonic', lambda: self.now)
        engine = types.SimpleNamespace(db_binder=types.SimpleNamespace(
            get_manager=lambda binding: self._total))
        self.config = dict({
            'WEEWX_ROOT': str(folder), 'LoopJsonWriter': {'path': 'loop-data.txt'},
            'StdArchive': {'archive_interval': '300'},
            'LoopMQTT': dict({'host': 'broker'}, **(section or {}))}, **config)
        self.service = lm.LoopMQTT(engine, self.config)
        self.client = self.service.client

    def _total(self, obs, span, how):
        assert (obs, how) == ('rain', 'sum')
        found = [v for t, v in self.rain.items() if span.start < t <= span.stop]
        return (sum(found), 'inch', 'group_rain') if found else (None, None, 'group_rain')

    def connect(self):
        if self.version == 2:
            self.service._on_connect(self.client, None, {}, Reason('Success', False), None)
        else:
            self.service._on_connect(self.client, None, {}, 0)

    def lose(self):
        args = ({}, Reason('Unspecified error', True), None) if self.version == 2 else (1,)
        self.service._on_disconnect(self.client, None, *args)

    def packet(self, seconds=0, **values):
        """`seconds` later, a packet and the loop file the writer makes of it."""
        self.now += seconds
        self.path.write_text(json.dumps(dict(
            {'contract': '1.2', 'dateTime': int(self.now)}, **values)))
        self.event(self.now)

    def event(self, when):
        self.service.new_loop_packet(types.SimpleNamespace(packet={'dateTime': when}))

    def record(self, when, rain=0.0, interval=5):
        self.rain[when] = rain
        self.service.new_archive_record(types.SimpleNamespace(
            record={'dateTime': when, 'interval': interval}))

    def home_assistant_is_back(self, payload=b'online'):
        self.service._on_message(self.client, None, types.SimpleNamespace(
            topic='homeassistant/status', payload=payload))

    def times(self):
        return [json.loads(p)['dateTime'] - NOW for p in self.client.on(LOOP)]

    def components(self):
        return json.loads(self.client.on(DISCOVERY)[-1])['components']


@pytest.fixture(params=[1, 2], ids=['paho-1.6', 'paho-2'])
def bench(request, tmp_path, monkeypatch):
    return Bench(tmp_path, monkeypatch, request.param)


@pytest.fixture
def make(tmp_path, monkeypatch):
    return lambda **more: Bench(tmp_path, monkeypatch, **more)


def lines(caplog):
    return [(r.levelname, r.getMessage()) for r in caplog.records]


# --- loop messages --------------------------------------------------------------------------------

def test_the_loop_file_is_sent_as_it_is(bench):
    bench.connect()
    bench.path.write_bytes(b'{"dateTime":  %d, "contract": "1.9", "outTemp_F": 31.50}' % NOW)
    bench.event(NOW)
    assert bench.client.on(LOOP) == [bench.path.read_bytes()]


@pytest.mark.parametrize('interval,step,want', [
    ('10', 2.5, [0, 10, 20, 30]), ('10', 10, [0, 10, 20, 30]), ('0', 10, [0, 10, 20, 30]),
    ('15', 10, [0, 20])])
def test_at_most_one_message_in_an_interval(make, interval, step, want):
    b = make(section={'interval': interval})
    b.connect()
    b.packet()
    while b.now < NOW + 30:
        b.packet(step)
    assert b.times() == want


def test_a_clock_set_back_does_not_silence_it(bench):
    bench.connect()
    bench.packet()
    bench.packet(-3600)
    assert bench.times() == [0, -3600]


def test_a_file_that_did_not_change_is_not_sent_again(bench):
    bench.connect()
    bench.packet()
    for later in range(20, 100, 20):
        bench.event(NOW + later)
    assert bench.times() == [0]


@pytest.mark.parametrize('age,count', [(300, 1), (301, 0)])
def test_an_old_file_is_not_sent(bench, age, count):
    """The writer failed, or has not written since the start."""
    bench.connect()
    bench.path.write_text(json.dumps({'contract': '1.2', 'dateTime': NOW - age}))
    bench.event(NOW)
    assert len(bench.client.on(LOOP)) == count


@pytest.mark.parametrize('text,why', [
    ('{"dateTime": 1', 'not JSON'), ('[1]', 'no dateTime'), ('{"contract": "1.2"}', 'no dateTime'),
    ('{"contract": "1.2", "dateTime": true}', 'no dateTime'),
    ('{"dateTime": %d}' % NOW, 'loopjson 1.2.0'),
    ('{"dateTime": %d, "contract": "2.0"}' % NOW, 'version is 2.0'),
    ('{"dateTime": %d, "contract": "11.0"}' % NOW, 'version is 11.0')])
def test_a_file_it_does_not_know_is_not_sent_and_named_once(bench, caplog, text, why):
    bench.connect()
    bench.path.write_text(text)
    for n in range(5):
        bench.event(NOW + n)
    said = [m for level, m in lines(caplog) if level == 'ERROR']
    assert len(said) == 1 and why in said[0]
    assert not bench.client.on(LOOP)
    bench.packet(10)
    assert bench.times() == [10]
    bench.path.write_text(text)
    bench.event(NOW + 30)
    assert len([1 for level, _ in lines(caplog) if level == 'ERROR']) == 2, 'a new fault is said'


def test_nothing_is_queued_while_there_is_no_connection(bench):
    bench.packet()
    bench.packet(20)
    assert bench.client.sent == []
    bench.connect()
    assert bench.times() == [20]            # the newest, which is still current
    bench.lose()
    bench.packet(20)
    bench.now += 301
    bench.connect()
    assert bench.times() == [20]            # and nothing once it is not


# --- what Home Assistant is told --------------------------------------------------------------------

def test_an_entity_for_each_value_seen_since_the_start(bench):
    bench.connect()
    assert not bench.client.on(DISCOVERY)
    bench.packet(outTemp_F=31.0, heatingTemp=12, writer='x/1')
    assert set(bench.components()) == {'outTemp_F', 'dateTime'}
    bench.packet(10, outTemp_F=31.0)
    assert len(bench.client.on(DISCOVERY)) == 1
    bench.packet(10, UV=1)
    assert set(bench.components()) == {'outTemp_F', 'dateTime', 'UV'}
    order = [t for t, _, _ in bench.client.sent if t != DAY]
    assert order == [STATUS, DISCOVERY, LOOP, LOOP, DISCOVERY, LOOP]
    bench.packet(10, notOurs=1)
    assert len(bench.client.on(DISCOVERY)) == 2, 'a key without an entity announces nothing'


def test_the_message_names_no_place_and_keeps_the_ids(make):
    b = make(section={'station_id': 'roof_2', 'name': 'Garden'},
             Station={'location': '1 Main Street', 'latitude': '40.1', 'longitude': '-75.2'})
    b.connect()
    b.packet(outTemp_F=31.0)
    raw = b.client.on('homeassistant/device/roof_2/config')[0]
    assert not re.search('Main|40\\.1|75\\.2', raw)
    message = json.loads(raw)
    assert message['device']['identifiers'] == ['loopmqtt_roof_2']
    assert message['device']['name'] == 'Garden'
    assert message['state_topic'] == 'weewx/roof_2/loop'
    assert message['availability_topic'] == 'weewx/roof_2/status'
    assert message['components']['outTemp_F'] == {
        'platform': 'sensor', 'unique_id': 'loopmqtt_roof_2_outTemp_F',
        'name': 'Outdoor temperature', 'device_class': 'temperature',
        'state_class': 'measurement', 'unit_of_measurement': '°F',
        'suggested_display_precision': 1, 'expire_after': 300,
        'value_template': '{{ value_json.outTemp_F | default(none) }}'}


def test_the_table_is_the_designs(make):
    """Each row of the design's §4, and no key that is not there."""
    with open(os.path.join(ROOT, 'docs', 'MQTT-OUTPUT-DESIGN.md'), encoding='utf-8') as f:
        rows = re.findall(r'^\| (`.*?) \| (.*?) \| (.*?) \|$', f.read(), re.M)
    found = {}
    for keys, kind, unit in rows:
        names = re.findall(r'`([^`]+)`', keys)
        for name in names:
            if name in ('extraTemp1_F', 'extraHumid1'):
                found.update({name.replace('1', str(n)): (kind, unit) for n in range(1, 9)})
            elif name != '8':
                found[name] = (kind, unit)
    table = dict(lm.ENTITIES, dayRain_in=lm.DAY_ENTITY)
    assert {k for k in found if k in table} == set(table)
    for key, about in table.items():
        kind, unit = found[key]
        assert unit == about.get('unit_of_measurement', '-'), key
        if about.get('device_class'):
            assert '`%s`' % about['device_class'] in kind, key


def test_discovery_can_be_off(make):
    b = make(section={'discovery': 'false'})
    b.connect()
    b.packet(outTemp_F=31.0)
    b.record(NOW)
    assert {t for t, _, _ in b.client.sent} == {STATUS, LOOP, DAY}
    assert not b.client.named('subscribe')


def test_home_assistant_coming_back_gets_what_is_current(bench):
    bench.connect()
    assert bench.client.named('subscribe') == [(('homeassistant/status',), {})]
    bench.packet(outTemp_F=31.0)
    bench.record(NOW, 0.1)
    del bench.client.sent[:]
    bench.home_assistant_is_back(b'offline')
    assert not bench.client.sent
    bench.home_assistant_is_back()
    assert [t for t, _, _ in bench.client.sent] == [DISCOVERY, LOOP, DAY]
    del bench.client.sent[:]
    bench.now += 301
    bench.home_assistant_is_back()
    assert [t for t, _, _ in bench.client.sent] == [DISCOVERY, DAY]
    del bench.client.sent[:]
    bench.now += 600
    bench.home_assistant_is_back()
    assert [t for t, _, _ in bench.client.sent] == [DISCOVERY]


def test_only_the_status_is_retained(bench):
    bench.connect()
    bench.packet(outTemp_F=31.0)
    bench.record(NOW, 0.1)
    bench.service.shutDown()
    assert {(t, retain) for t, _, retain in bench.client.sent} == {
        (STATUS, True), (DISCOVERY, False), (LOOP, False), (DAY, False)}
    assert bench.client.on(STATUS) == ['online', 'offline']
    assert bench.client.named('will_set') == [((STATUS, 'offline'), {'retain': True})]


# --- the day's rain ---------------------------------------------------------------------------------

def test_the_day_is_added_up_from_the_archive(bench):
    bench.connect()
    bench.rain = {NOW - 86400: 5.0, NOW - 300: 0.1}
    bench.service.startup(None)
    bench.record(NOW, 0.2)
    sent = [json.loads(p) for p in bench.client.on(DAY)]
    assert sent == [{'dateTime': NOW, 'dayRain_in': 0.1}, {'dateTime': NOW, 'dayRain_in': 0.3}]
    day = bench.components()['dayRain_in']
    assert day['state_topic'] == DAY
    assert day['value_template'] == '{{ value_json.dayRain_in | default(none) }}'


def test_the_midnight_record_belongs_to_the_day_before(bench):
    midnight = NOW // 86400 * 86400 + 86400
    bench.connect()
    for when, rain in ((midnight - 300, 0.4), (midnight, 0.1), (midnight + 300, 0.02)):
        bench.now = when + 15
        bench.record(when, rain)
    assert [json.loads(p)['dayRain_in'] for p in bench.client.on(DAY)] == [0.4, 0.5, 0.02]


def test_refilled_records_are_not_sent_as_today(bench):
    bench.connect()
    for back in range(7200, -1, -300):
        bench.record(NOW - back, 0.01)
    sent = [json.loads(p) for p in bench.client.on(DAY)]
    assert [NOW - d['dateTime'] for d in sent] == [900, 600, 300, 0]
    assert sent[-1]['dayRain_in'] == 0.25


def test_no_rain_gauge_means_no_message_and_no_entity(bench, caplog):
    bench.connect()
    bench.service.startup(None)
    bench.service.new_archive_record(types.SimpleNamespace(
        record={'dateTime': NOW, 'interval': 5}))
    bench.packet(outTemp_F=31.0)
    assert not bench.client.on(DAY) and 'dayRain_in' not in bench.components()
    assert not lines(caplog)


@pytest.mark.parametrize('minutes,want', [(1, 900), (5, 900), (10, 1800)])
def test_the_day_expires_after_three_archive_intervals(bench, minutes, want):
    bench.connect()
    bench.record(NOW, interval=5)
    bench.record(NOW, interval=minutes)
    assert bench.components()['dayRain_in']['expire_after'] == want


def test_the_day_is_repeated_after_a_new_description(bench):
    """Home Assistant hears nothing until it has set the entity up."""
    bench.connect()
    bench.record(NOW)
    for _ in range(5):
        bench.packet(10, outTemp_F=31.0)
    assert len(bench.client.on(DAY)) == 3


# --- it must never harm WeeWX -------------------------------------------------------------------------

def test_a_fault_is_logged_once_until_it_clears(bench, caplog):
    bench.connect()
    for n in range(5):
        bench.event(NOW + n)                # there is no file
    bench.packet(10)
    os.remove(bench.path)
    for n in range(5):
        bench.event(NOW + 100 + n)
    assert [level for level, _ in lines(caplog)].count('ERROR') == 2


@pytest.mark.parametrize('error', [RuntimeError('x'), ValueError('x'), OSError('x')])
def test_no_fault_of_the_library_reaches_weewx(bench, error):
    bench.connect()
    bench.client.fail = error
    bench.packet(outTemp_F=31.0)
    bench.record(NOW)
    bench.home_assistant_is_back()
    bench.connect()


@pytest.mark.parametrize('call', ['packet', 'record'])
def test_weewx_can_stop_anywhere(bench, call):
    class Terminate(Exception):
        """weewxd's own, raised by its signal handler wherever WeeWX is."""
    bench.connect()
    bench.record(NOW)
    bench.client.fail = Terminate()
    with pytest.raises(Terminate):
        getattr(bench, call)(*([NOW + 300] if call == 'record' else [10]))


@pytest.mark.parametrize('ended', [None, types.SimpleNamespace(is_alive=lambda: False)])
def test_a_library_thread_that_ended_is_started_again(bench, caplog, ended):
    bench.connect()
    bench.client._thread = ended
    bench.packet()
    assert len(bench.client.named('loop_start')) == 2
    assert not bench.service.connected
    bench.connect()
    bench.packet(10)
    assert bench.times()[-1] == 10
    assert len([m for level, m in lines(caplog) if level == 'ERROR']) == 1
    bench.client._thread = ended
    bench.packet(10)
    assert len([m for level, m in lines(caplog) if level == 'ERROR']) == 2, 'a new fault is said'


def test_stopping_does_not_wait_for_ever(bench, monkeypatch):
    monkeypatch.setattr(lm, 'STOP_S', 0.2)
    bench.connect()
    bench.client.loop_stop = lambda: threading.Event().wait(30)
    began = time.perf_counter()
    bench.service.shutDown()
    assert time.perf_counter() - began < 5
    bench.packet(10)                        # a late event finds nobody
    assert not bench.client.on(LOOP)


# --- the log ------------------------------------------------------------------------------------------

def test_one_line_when_the_connection_goes_and_one_when_it_is_back(bench, caplog):
    caplog.set_level(logging.INFO)
    for _ in range(5):
        bench.service._on_connect_fail(bench.client, None)
    bench.connect()
    bench.now += 3600
    bench.lose()
    for _ in range(5):
        bench.service._on_connect_fail(bench.client, None)
    bench.connect()
    said = [m for _, m in lines(caplog)]
    assert ['cannot connect' in said[0], 'connected to' in said[1], 'lost the' in said[2],
            'connected to' in said[3], len(said)] == [True] * 4 + [4]


def test_two_stations_with_one_id_do_not_fill_the_log(bench, caplog):
    caplog.set_level(logging.INFO)
    for _ in range(50):
        bench.connect()
        bench.now += 1
        bench.lose()
    said = [m for _, m in lines(caplog)]
    assert len(said) == 2 and 'station_id' in said[1]


def test_a_refusal_gives_the_brokers_reason(bench, caplog):
    if bench.version == 2:
        reason, want = Reason('Not authorized', True), 'Not authorized'
    else:
        reason, want = 5, 'Refused: code 5'
    for _ in range(3):
        bench.service._on_connect(bench.client, None, {}, reason)
    assert len(lines(caplog)) == 1 and want in lines(caplog)[0][1]
    assert not bench.service.connected and not bench.client.sent


# --- settings -------------------------------------------------------------------------------------------

@pytest.mark.parametrize('section,named', [
    ({'port': 'x'}, 'port'), ({'port': '0'}, 'port'), ({'interval': '-1'}, 'interval'),
    ({'interval': '2.5'}, 'interval'), ({'expire_after': '10'}, 'expire_after'),
    ({'station_id': 'a/b'}, 'station_id'), ({'station_id': ''}, 'station_id'),
    ({'station_id': 'a#'}, 'station_id'), ({'discovery': 'maybe'}, 'discovery'),
    ({'host': 'a..b'}, 'host'), ({'tls': 'true'}, 'tls'), ({'tls': {'enable': 'x'}}, 'enable'),
    ({'tls': {'enable': 'true', 'ca_certs': '/no/such/file'}}, 'ca_certs'),
    ({'password': ['correct', ' horse']}, 'password')])
def test_a_bad_setting_is_one_line_and_nothing_else(make, caplog, section, named):
    b = make(section=dict(section))
    assert b.client is None and not b.service.bound
    assert len(lines(caplog)) == 1 and named in lines(caplog)[0][1]
    assert 'horse' not in lines(caplog)[0][1]
    b.service.shutDown()


def test_no_host_no_loopjson_no_library(make, caplog, monkeypatch):
    caplog.set_level(logging.INFO)
    assert make(section={'host': ''}).client is None
    config = make().config
    del config['LoopJsonWriter']
    assert lm.LoopMQTT(None, config).client is None
    monkeypatch.setitem(sys.modules, 'paho', None)
    monkeypatch.setitem(sys.modules, 'paho.mqtt', None)
    monkeypatch.setitem(sys.modules, 'paho.mqtt.client', None)
    assert lm.LoopMQTT(None, dict(config, LoopJsonWriter={})).client is None
    said = lines(caplog)
    assert [level for level, _ in said] == ['INFO', 'INFO', 'ERROR', 'ERROR']
    assert 'no host' in said[0][1] and 'loopjson' in said[2][1]
    assert 'pip install paho-mqtt' in said[3][1]


def test_the_connection_is_made_as_asked(make):
    b = make(section={'port': '8883', 'username': 'u', 'password': 'p',
                      'tls': {'enable': 'yes', 'ca_certs': ''}})
    assert b.client.about == {'client_id': 'loopmqtt-weewx', 'callback_api_version': 'v2'}
    assert b.client.named('username_pw_set') == [(('u', 'p'), {})]
    assert b.client.named('connect_async') == [(('broker', 8883, 60), {})]
    context = b.client.named('tls_set_context')[0][0][0]
    assert context.check_hostname and context.verify_mode == lm.ssl.CERT_REQUIRED
    plain = make(version=1)
    assert plain.client.about == {'client_id': 'loopmqtt-weewx'}
    assert not plain.client.named('tls_set_context') + plain.client.named('username_pw_set')


# --- the extension ----------------------------------------------------------------------------------------

@pytest.fixture(scope='module')
def installer():
    class ExtensionInstaller(dict):
        def __init__(self, **about):
            super().__init__(about)
    extension = _module('weecfg.extension', ExtensionInstaller=ExtensionInstaller)
    return _load('loopmqtt_install', os.path.join(EXTENSION, 'install.py'), {
        'weecfg': _module('weecfg', extension=extension), 'weecfg.extension': extension})


def test_installer_module_and_readme_agree(installer):
    about = installer.loader()
    assert installer.VERSION == lm.__version__ == about['version']
    assert about['restful_services'] == 'user.loop_mqtt.LoopMQTT'
    section = about['config']['LoopMQTT']
    with open(os.path.join(EXTENSION, 'README.md')) as f:
        readme = f.read()
    shown = dict(re.findall(r'^ {4,8}(\w+) = ?(.*?)\s*(?:#.*)?$', readme, re.M))
    flat = dict(section, **section['tls'])
    del flat['tls']
    assert shown == flat
    assert 'loopmqtt-v%s/weewx-loopmqtt-%s.zip' % ((installer.VERSION,) * 2) in readme


def test_the_shipped_settings_are_the_defaults(installer):
    shipped = vars(lm.Settings(installer.loader()['config']['LoopMQTT']))
    assert shipped == vars(lm.Settings({}))
