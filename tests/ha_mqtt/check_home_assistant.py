# SPDX-License-Identifier: GPL-3.0-or-later
"""What the real Home Assistant makes of our MQTT messages (DEC-0274, design §4 and §9.3).

It runs Home Assistant's own MQTT code, fed what a real WeeWX sent: the file that
tests/test_loop_mqtt_weewx.py writes when LOOPMQTT_RECORD names one. In a Python of its own:

    python3 -m venv /tmp/ha && /tmp/ha/bin/pip install pytest-homeassistant-custom-component paho-mqtt
    LOOPMQTT_RECORD=/tmp/record.json /tmp/ha/bin/python -m pytest \
        --confcutdir=tests/ha_mqtt tests/ha_mqtt/check_home_assistant.py

The name does not start with test_, so the repository's own suite leaves it alone.
"""
import datetime
import importlib.util
import json
import os
import sys
import types

import pytest
from homeassistant.helpers import entity_registry
from homeassistant.util.unit_system import METRIC_SYSTEM, US_CUSTOMARY_SYSTEM
from pytest_homeassistant_custom_component.common import (
    async_fire_mqtt_message, async_fire_time_changed)

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LOOP, DAY, STATUS = 'weewx/weewx/loop', 'weewx/weewx/day', 'weewx/weewx/status'
DISCOVERY = 'homeassistant/device/weewx/config'
UNAVAILABLE, UNKNOWN = 'unavailable', 'unknown'

with open(os.environ['LOOPMQTT_RECORD']) as _f:
    RECORD = [tuple(m) for m in json.load(_f)]


def _load_service():
    """loop_mqtt.py, for its table and its discovery message, with just enough of a WeeWX."""
    for name in ('weewx', 'weewx.units', 'weewx.xtypes', 'weewx.engine', 'weeutil',
                 'weeutil.weeutil'):
        sys.modules[name] = types.ModuleType(name)
    sys.modules['weewx'].__version__ = '5.6.0'
    sys.modules['weewx.engine'].StdService = object
    spec = importlib.util.spec_from_file_location('loop_mqtt', os.path.join(
        ROOT, 'extensions', 'loopmqtt', 'loop_mqtt.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


service = _load_service()


class Home:
    """Home Assistant on a clock the test sets."""

    def __init__(self, hass, freezer):
        self.hass, self.freezer, self.status = hass, freezer, None

    async def at(self, seconds):
        when = datetime.datetime.fromtimestamp(seconds, datetime.UTC)
        self.freezer.move_to(when)
        async_fire_time_changed(self.hass, when)
        await self.hass.async_block_till_done()

    async def hear(self, topic, payload):
        async_fire_mqtt_message(self.hass, topic, payload)
        await self.hass.async_block_till_done()
        if topic == STATUS:
            self.status = payload
        elif topic == DISCOVERY and self.status:
            # What a broker does and the test's stand-in for one does not: a new entity listens
            # to the status, and the broker sends it the one it has kept.
            async_fire_mqtt_message(self.hass, STATUS, self.status, retain=True)
            await self.hass.async_block_till_done()

    def entity(self, key):
        found = entity_registry.async_get(self.hass).async_get_entity_id(
            'sensor', 'mqtt', 'loopmqtt_weewx_' + key)
        return found and self.hass.states.get(found)

    def value(self, key):
        entity = self.entity(key)
        return entity and entity.state


@pytest.fixture
async def home(hass, mqtt_mock, freezer, caplog):
    hass.config.units = US_CUSTOMARY_SYSTEM
    yield Home(hass, freezer)
    said = [r for r in caplog.records if r.levelname in ('WARNING', 'ERROR', 'CRITICAL')
            and ('mqtt' in r.name or 'sensor' in r.name or 'mqtt' in r.getMessage())]
    assert not said, [r.getMessage() for r in said]


def _same(state, value):
    return state not in (None, UNKNOWN, UNAVAILABLE) and float(state) == pytest.approx(value)


async def test_every_value_that_weewx_sent_is_shown_and_no_other(home):
    """The whole record: after each message, each entity is that message's value or unknown."""
    known, checked, unknown, days, offline = set(), 0, set(), 0, 0
    for seen, topic, payload in RECORD:
        await home.at(seen)
        await home.hear(topic, payload)
        if topic == DISCOVERY:
            known |= set(json.loads(payload)['components'])
        elif topic == LOOP and known:
            data = json.loads(payload)
            for key in known - {'dateTime', 'dayRain_in'}:
                if key in data:
                    assert _same(home.value(key), data[key]), (seen, key)
                    checked += 1
                else:
                    assert home.value(key) == UNKNOWN, (seen, key)
                    unknown.add(key)
            shown = datetime.datetime.fromisoformat(home.value('dateTime'))
            assert shown.timestamp() == data['dateTime']
        elif topic == DAY and 'dayRain_in' in known:
            assert _same(home.value('dayRain_in'), json.loads(payload)['dayRain_in'])
            days += 1
        elif topic == STATUS and payload == 'offline':
            assert {home.value(key) for key in known} == {UNAVAILABLE}
            offline += 1
    assert checked > 3000 and days > 15 and offline == 2
    # the two sensors the test silenced, and the direction of a calm wind
    assert unknown == {'UV', 'radiation_Wpm2', 'windDir'}


def _first(topic):
    return next(m for m in RECORD if m[1] == topic)


async def _set_up(home, keys, data, now=2052522000):
    await home.at(now)
    await home.hear(STATUS, 'online')
    await home.hear(DISCOVERY, json.dumps(service.discovery(
        'weewx', 'Weather station', keys, 300, 900)))
    await home.hear(LOOP, json.dumps(dict(data, dateTime=now)))
    await home.hear(DAY, json.dumps({'dateTime': now, 'dayRain_in': 0.25}))
    return now


async def test_every_row_of_the_table_is_accepted(home):
    data = {key: 7.5 for key in service.ENTITIES if key != 'dateTime'}
    await _set_up(home, service.ENTITIES, data)
    assert len(service.ENTITIES) == 33
    for key, about in list(service.ENTITIES.items()) + [('dayRain_in', service.DAY_ENTITY)]:
        entity = home.entity(key)
        assert entity, key
        for name in ('device_class', 'state_class', 'unit_of_measurement'):
            assert entity.attributes.get(name) == about.get(name), (key, name)
        assert entity.state not in (UNKNOWN, UNAVAILABLE), key


async def test_home_assistant_converts_to_the_users_units(home):
    home.hass.config.units = METRIC_SYSTEM
    await _set_up(home, ['outTemp_F', 'barometer_inHg'],
                  {'outTemp_F': 50.0, 'barometer_inHg': 29.92})
    assert float(home.value('outTemp_F')) == pytest.approx(10.0)
    assert float(home.value('dayRain_in')) == pytest.approx(6.35)


async def test_silence_makes_everything_unavailable(home):
    now = await _set_up(home, ['outTemp_F', 'dateTime'], {'outTemp_F': 50.0})
    await home.at(now + 298)
    assert _same(home.value('outTemp_F'), 50.0)
    await home.at(now + 302)
    assert home.value('outTemp_F') == home.value('dateTime') == UNAVAILABLE
    assert _same(home.value('dayRain_in'), 0.25)
    await home.at(now + 902)
    assert home.value('dayRain_in') == UNAVAILABLE
    await home.hear(LOOP, json.dumps({'outTemp_F': 51.0, 'dateTime': now + 902}))
    assert _same(home.value('outTemp_F'), 51.0)


async def test_a_shorter_description_removes_nothing(home):
    """WeeWX starts again and has not heard one of the sensors yet."""
    await _set_up(home, ['outTemp_F', 'UV'], {'outTemp_F': 50.0, 'UV': 3})
    await _set_up(home, ['outTemp_F'], {'outTemp_F': 52.0}, now=2052522600)
    assert _same(home.value('outTemp_F'), 52.0) and home.value('UV') == UNKNOWN
