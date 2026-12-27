# SPDX-License-Identifier: GPL-3.0-or-later
"""loop_mqtt.py: sends WeeWX's loop file to an MQTT broker, with Home Assistant discovery
(DEC-0274). The design and its reasons are in docs/MQTT-OUTPUT-DESIGN.md.

  weewx/<id>/loop     the loop file, byte for byte, at most every `interval` seconds
  weewx/<id>/day      {"dateTime": ..., "dayRain_in": ...}, after each archive record
  weewx/<id>/status   online or offline, kept by the broker; it sends offline if we vanish
  homeassistant/device/<id>/config    what the values are, for Home Assistant

It reads the file that loop_json_writer.py (the loopjson extension, 1.2.0 or newer) writes, not
the packet: US units, strict JSON and the age limit of every value are already settled there. A
value that is missing from the file is "unknown" in Home Assistant, never its last number.

Nothing here may harm WeeWX. The network belongs to paho-mqtt's own thread, which tries for ever;
the packet loop only hands it messages. What cannot be sent is dropped, never queued or replayed:
the database is the record. Without paho-mqtt, a broker address or a valid setting the service
logs one line and does nothing.

Two threads run this code. WeeWX's calls the new_* methods, paho-mqtt's calls the _on_* ones.
They share only attributes that are replaced whole, never changed in place, so there is no lock,
and none can be held while paho-mqtt takes its own.
"""
import json
import logging
import os
import re
import ssl
import threading
import time

import weewx
import weewx.units
import weewx.xtypes
import weeutil.weeutil
from weewx.engine import StdService

log = logging.getLogger(__name__)

# Keep equal to VERSION in extensions/loopmqtt/install.py; the build script checks.
__version__ = '1.0.0'

# The major version of the loop file's contract (docs/INTERFACES.md) this code knows.
CONTRACT_MAJOR = '1'

HA_STATUS = 'homeassistant/status'      # where Home Assistant says it is back
KEEPALIVE_S = 60        # the broker calls us gone after one and a half of these
RETRY_MAX_S = 120       # the longest wait between two tries to connect
SETTLED_S = 60          # a connection that lasts this long is a good one
STOP_S = 5              # the longest that stopping WeeWX may wait for the network
DAY_EXPIRE_MIN_S = 900  # the day's rain is good for three archive intervals, or this

_ID_RE = re.compile(r'^[A-Za-z0-9_-]{1,64}$')


def _measured(name, device_class, unit, digits, state_class='measurement'):
    about = {'name': name, 'state_class': state_class, 'suggested_display_precision': digits}
    if device_class:
        about['device_class'] = device_class
    if unit:
        about['unit_of_measurement'] = unit
    return about


def _entities():
    """Loop file key -> what Home Assistant is told about it. A key that is not here is still in
    the JSON, but gets no entity: a driver may store radio diagnostics under a sensor's name."""
    table = {
        'outTemp_F': _measured('Outdoor temperature', 'temperature', '°F', 1),
        'outHumidity': _measured('Outdoor humidity', 'humidity', '%', 0),
        'dewpoint_F': _measured('Dew point', 'temperature', '°F', 1),
        'heatindex_F': _measured('Heat index', 'temperature', '°F', 1),
        'windchill_F': _measured('Wind chill', 'temperature', '°F', 1),
        'inTemp_F': _measured('Indoor temperature', 'temperature', '°F', 1),
        'inHumidity': _measured('Indoor humidity', 'humidity', '%', 0),
        'windSpeed_mph': _measured('Wind speed', 'wind_speed', 'mph', 0),
        'windGust_mph': _measured('Wind gust', 'wind_speed', 'mph', 0),
        'windGust10_mph': _measured('Wind gust, 10 minutes', 'wind_speed', 'mph', 0),
        'windDir': _measured('Wind direction', 'wind_direction', '°', 0, 'measurement_angle'),
        'barometer_inHg': _measured('Barometer', 'atmospheric_pressure', 'inHg', 2),
        'rainRate_inch_per_hour': _measured('Rain rate', 'precipitation_intensity', 'in/h', 2),
        'radiation_Wpm2': _measured('Solar radiation', 'irradiance', 'W/m²', 0),
        'UV': _measured('UV index', None, None, 1),
        'cloudbase_foot': _measured('Cloud base', 'distance', 'ft', 0),
        'dateTime': {'name': 'Last packet', 'device_class': 'timestamp',
                     'entity_category': 'diagnostic'},
    }
    for n in range(1, 9):
        table['extraTemp%d_F' % n] = _measured('Temperature %d' % n, 'temperature', '°F', 1)
        table['extraHumid%d' % n] = _measured('Humidity %d' % n, 'humidity', '%', 0)
    return table


ENTITIES = _entities()
DAY_RAIN = 'dayRain_in'
DAY_ENTITY = _measured('Rain today', 'precipitation', 'in', 2, 'total_increasing')


def topics(station_id):
    base = 'weewx/%s/' % station_id
    return {'loop': base + 'loop', 'day': base + 'day', 'status': base + 'status',
            'discovery': 'homeassistant/device/%s/config' % station_id}


def discovery(station_id, name, keys, expire_after, day_expire_after=None):
    """The discovery message: one device, one entity for each key of `keys` that ENTITIES knows,
    and the day's rain when `day_expire_after` is given."""
    where = topics(station_id)
    components = {}
    for key in sorted(keys):
        if key in ENTITIES:
            wanted = 'as_datetime' if key == 'dateTime' else 'default(none)'
            components[key] = dict(ENTITIES[key], expire_after=expire_after, value_template=(
                '{{ value_json.%s | %s }}' % (key, wanted)))
    if day_expire_after is not None:
        components[DAY_RAIN] = dict(
            DAY_ENTITY, expire_after=day_expire_after, state_topic=where['day'],
            value_template='{{ value_json.%s | default(none) }}' % DAY_RAIN)
    for key, component in components.items():
        component.update(platform='sensor', unique_id='loopmqtt_%s_%s' % (station_id, key))
    return {
        'device': {'identifiers': ['loopmqtt_' + station_id], 'name': name,
                   'manufacturer': 'WeeWX', 'sw_version': weewx.__version__},
        'origin': {'name': 'weewx-loopmqtt', 'sw_version': __version__,
                   'support_url': 'https://github.com/WeatheredScientist/weewx-rtldavis'},
        'state_topic': where['loop'],
        'availability_topic': where['status'],
        'components': components,
    }


def read_loop(raw):
    """(the loop file as a dict, None), or (None, why it cannot be sent)."""
    try:
        data = json.loads(raw.decode('utf-8'))
    except ValueError:
        return None, 'it is not JSON'
    if not isinstance(data, dict) or type(data.get('dateTime')) is not int:
        return None, 'it has no dateTime'
    contract = data.get('contract')
    if not isinstance(contract, str):
        return None, 'it names no contract version; loopjson 1.2.0 or newer is needed'
    if contract.split('.')[0] != CONTRACT_MAJOR:
        return None, 'its contract version is %.20s, and this service knows %s.x' % (
            contract, CONTRACT_MAJOR)
    return data, None


# --- settings -------------------------------------------------------------------------------

class BadSetting(ValueError):
    """A setting nobody can work with. The text never holds the value of a password."""


def _text(section, name, default=''):
    value = section.get(name, default)
    if isinstance(value, (list, tuple)):
        # ConfigObj splits a line at its commas
        raise BadSetting('%s has a comma in it: put the value in quotes' % name)
    return str(value).strip()


def _whole(section, name, default, lowest, highest):
    text = _text(section, name, default)
    try:
        value = int(text)
    except ValueError:
        value = None
    if value is None or not lowest <= value <= highest:
        raise BadSetting('%s = %.40s is not a whole number from %d to %d' % (
            name, text, lowest, highest))
    return value


def _switch(section, name, default):
    text = _text(section, name, default).lower()
    if text in ('true', 'yes', 'on', '1'):
        return True
    if text in ('false', 'no', 'off', '0'):
        return False
    raise BadSetting('%s = %.40s is neither true nor false' % (name, text))


class Settings:
    """[LoopMQTT], checked. `host` is empty when the user has not chosen a broker."""

    def __init__(self, section):
        self.host = _text(section, 'host')
        try:
            self.host.encode('idna')
        except UnicodeError:
            raise BadSetting('host = %.80s is not a host name' % self.host) from None
        self.port = _whole(section, 'port', 1883, 1, 65535)
        self.username = _text(section, 'username')
        self.password = _text(section, 'password')
        self.station_id = _text(section, 'station_id', 'weewx')
        if not _ID_RE.match(self.station_id):
            raise BadSetting('station_id = %.80s may hold only letters, digits, _ and -, '
                             'at most 64' % self.station_id)
        self.name = _text(section, 'name', 'Weather station') or 'Weather station'
        self.interval = _whole(section, 'interval', 10, 0, 86400)
        self.expire_after = _whole(section, 'expire_after', 300, 1, 604800)
        if self.expire_after <= self.interval:
            raise BadSetting('expire_after = %d has to be longer than interval = %d' % (
                self.expire_after, self.interval))
        self.discovery = _switch(section, 'discovery', True)
        tls = section.get('tls', {})
        if not hasattr(tls, 'get'):
            raise BadSetting('tls is a section, [[tls]], not a value')
        self.tls = _switch(tls, 'enable', False)
        self.ca_certs = _text(tls, 'ca_certs') or None


# --- the service ----------------------------------------------------------------------------

def _let_stop_through(error):
    """For every `except Exception` that WeeWX's own thread can reach. weewxd stops by raising
    its own `Terminate`, a plain Exception, from its signal handler, wherever the engine happens
    to be. Caught here, the stop would be lost and WeeWX would run on. Known by its name: the
    class is in the script that was started, not in a module to import."""
    if type(error).__name__ == 'Terminate':
        raise error


class LoopMQTT(StdService):

    def __init__(self, engine, config_dict):
        super().__init__(engine, config_dict)
        self.client = None
        self.connected = False
        self._ever_connected = False
        self._connected_at = 0.0
        self._trouble_said = False      # the log already has the line for this outage
        self._unsteady_said = False
        self._stopping = False
        self._said = set()              # faults already in the log, until they clear
        self._keys = frozenset()        # what the station has sent since WeeWX started
        self._loop = None               # the newest loop message sent, (dateTime, bytes)
        self._day = None                # the newest day message, (dateTime, bytes)
        self._day_repeats = 0
        try:
            self._set_up(config_dict)
        except BadSetting as e:
            log.error('LoopMQTT: [LoopMQTT] %s. Sending nothing', e)
        except Exception as e:
            _let_stop_through(e)
            log.error('LoopMQTT: cannot start (%s: %s). Sending nothing', type(e).__name__, e)

    def _set_up(self, config_dict):
        self.settings = settings = Settings(config_dict.get('LoopMQTT', {}))
        if not settings.host:
            log.info('LoopMQTT %s: no host in [LoopMQTT], sending nothing', __version__)
            return
        if 'LoopJsonWriter' not in config_dict:
            log.error('LoopMQTT: there is no [LoopJsonWriter] section. Install the loopjson '
                      'extension, 1.2.0 or newer: its file is what this service sends. Sending '
                      'nothing')
            return
        try:
            import paho.mqtt.client
        except ImportError:
            log.error('LoopMQTT: the Python library paho-mqtt is missing. Install it where WeeWX '
                      'runs: pip install paho-mqtt. Sending nothing')
            return
        self.path = os.path.join(config_dict.get('WEEWX_ROOT', ''),
                                 config_dict['LoopJsonWriter'].get('path', 'loop-data.txt'))
        archive = config_dict.get('StdArchive', {})
        self.binding = archive.get('data_binding', 'wx_binding')
        self.archive_s = int(archive.get('archive_interval', 300))
        self.topics = topics(settings.station_id)
        client = self._new_client(paho.mqtt.client)
        client.loop_start()
        self.client = client
        self.bind(weewx.STARTUP, self.startup)
        self.bind(weewx.NEW_LOOP_PACKET, self.new_loop_packet)
        self.bind(weewx.NEW_ARCHIVE_RECORD, self.new_archive_record)
        log.info('LoopMQTT %s: sending %s to %s:%d as weewx/%s/loop, at most every %d s',
                 __version__, self.path, settings.host, settings.port, settings.station_id,
                 settings.interval)

    def _new_client(self, mqtt):
        """A paho-mqtt client that is set up but has not started. Works with 1.6 and 2.x."""
        # The same client id every time: a broker that still holds our lost connection then ends
        # it, and says "offline" for it, before this one says "online", not a minute after.
        about = {'client_id': 'loopmqtt-' + self.settings.station_id}
        if hasattr(mqtt, 'CallbackAPIVersion'):
            about['callback_api_version'] = mqtt.CallbackAPIVersion.VERSION2
        client = mqtt.Client(**about)
        self._refusal = getattr(mqtt, 'connack_string', str)
        if self.settings.username:
            client.username_pw_set(self.settings.username, self.settings.password or None)
        if self.settings.tls:
            try:
                # Not client.tls_set(): in paho-mqtt 1.6 it needs a name that newer Pythons
                # no longer have.
                context = ssl.create_default_context(cafile=self.settings.ca_certs)
            except (OSError, ValueError) as e:
                raise BadSetting('ca_certs = %s cannot be used (%s)' % (
                    self.settings.ca_certs, e)) from e
            # Python 3.13 and later also refuse a certificate for its form. Those that people
            # make for a broker at home often fail that; who signed it, for which name and until
            # when are still checked.
            context.verify_flags &= ~ssl.VERIFY_X509_STRICT
            client.tls_set_context(context)
        client.will_set(self.topics['status'], 'offline', retain=True)
        client.reconnect_delay_set(1, RETRY_MAX_S)
        client.on_connect = self._on_connect
        client.on_connect_fail = self._on_connect_fail
        client.on_disconnect = self._on_disconnect
        client.on_message = self._on_message
        client.connect_async(self.settings.host, self.settings.port, KEEPALIVE_S)
        return client

    # --- WeeWX's thread ---

    def startup(self, _event):
        self._guarded('day', self._send_day, int(time.time()))

    def new_loop_packet(self, event):
        self._guarded('loop', self._send_loop, event.packet)

    def new_archive_record(self, event):
        self._guarded('day', self._new_record, event.record)

    def shutDown(self):
        """Say goodbye. If the network does not take it in STOP_S, the broker says it for us."""
        client, self.client, self._stopping = self.client, None, True
        if client is None:
            return
        if self.connected:
            client.publish(self.topics['status'], 'offline', retain=True)
        client.disconnect()
        # loop_stop() waits for paho-mqtt's thread without a limit, so it gets one of its own.
        waiter = threading.Thread(target=client.loop_stop, daemon=True)
        waiter.start()
        waiter.join(STOP_S)

    def _guarded(self, what, function, argument):
        if self.client is None:
            return
        try:
            function(argument)
        except Exception as e:
            _let_stop_through(e)
            self._say_once(what, 'the %s message failed (%s: %s)' % (what, type(e).__name__, e))
        else:
            self._said.discard(what)

    def _say_once(self, what, message):
        if what not in self._said:
            self._said.add(what)
            log.error('LoopMQTT: %s. Said once until it works again', message)

    def _send_loop(self, packet):
        self._revive()
        now = packet.get('dateTime') or time.time()
        # A clock that was set back must not silence us, so a negative wait is over too.
        if self._loop and 0 <= now - self._loop[0] < self.settings.interval:
            return
        with open(self.path, 'rb') as f:
            raw = f.read()
        data, why = read_loop(raw)
        if data is None:
            self._say_once('file', 'not sending %s: %s' % (self.path, why))
            return
        self._said.discard('file')
        stamp = data['dateTime']
        # The writer skips a packet without a time and may fail to write: then it is an old file.
        if (self._loop and stamp == self._loop[0]) or now - stamp > self.settings.expire_after:
            return
        self._loop = (stamp, raw)
        keys = self._keys.union(key for key in data if key in ENTITIES)
        if keys != self._keys:
            self._keys = keys
            self._discover()
        self._publish('loop', raw)
        if self._day_repeats and self._day:
            self._day_repeats -= 1
            self._publish('day', self._day[1])

    def _new_record(self, record):
        interval = record.get('interval')
        if interval and int(interval * 60) != self.archive_s:
            self.archive_s = int(interval * 60)
            if self._day:
                self._discover()
        # A record refilled after an outage is old news. The last one of a refill is not, and
        # its total holds the rest.
        if time.time() - record['dateTime'] <= self._day_expire():
            self._send_day(record['dateTime'])

    def _send_day(self, stamp):
        """Rain from local midnight to `stamp`, added up from the archive. WeeWX's own rule puts
        the record of 00:00 in the day before."""
        span = weeutil.weeutil.archiveDaySpan(stamp)
        manager = self.engine.db_binder.get_manager(self.binding)
        total = weewx.xtypes.get_aggregate(
            'rain', weeutil.weeutil.TimeSpan(span.start, stamp), 'sum', manager)
        if total[0] is None:    # no rain gauge, or no record of today yet
            return
        inches = weewx.units.convert(total, 'inch')[0]
        first = self._day is None
        self._day = (stamp, json.dumps(
            {'dateTime': int(stamp), DAY_RAIN: round(inches, 4)}).encode('ascii'))
        if first:
            self._discover()
        self._publish('day', self._day[1])

    def _revive(self):
        """paho-mqtt's thread handles its own network errors. If something else ended it, start
        it again; WeeWX is not told."""
        thread = getattr(self.client, '_thread', None)
        if thread is not None and thread.is_alive():
            self._said.discard('thread')
            return
        self._say_once('thread', "paho-mqtt's thread had stopped; starting it again")
        self.connected = False
        self.client.loop_stop()
        self.client.loop_start()

    # --- both threads ---

    def _publish(self, topic, payload, retain=False):
        # paho-mqtt would keep a message for a connection that is still being made
        client = self.client
        if self.connected and client is not None:
            client.publish(self.topics[topic], payload, retain=retain)

    def _day_expire(self):
        return max(3 * self.archive_s, DAY_EXPIRE_MIN_S)

    def _discover(self):
        if not self.settings.discovery:
            return
        # The day's rain comes minutes apart, and Home Assistant hears nothing on a topic until
        # it has set the entity up. So it is sent again with the next loop messages.
        self._day_repeats = 2
        self._publish('discovery', json.dumps(discovery(
            self.settings.station_id, self.settings.name, self._keys,
            self.settings.expire_after, self._day_expire() if self._day else None)))

    def _announce(self):
        """All that someone who has just come back needs: what there is, and the values if they
        still count as new."""
        if self._keys or self._day:
            self._discover()
        now = time.time()
        for topic, message, limit in (('loop', self._loop, self.settings.expire_after),
                                      ('day', self._day, self._day_expire())):
            if message and now - message[0] <= limit:
                self._publish(topic, message[1])

    # --- paho-mqtt's thread. An exception here would end it. ---

    def _on_connect(self, client, _userdata, _flags, reason, _properties=None):
        try:
            refused = reason.is_failure if hasattr(reason, 'is_failure') else reason != 0
            if refused:
                text = reason if hasattr(reason, 'is_failure') else self._refusal(reason)
                self._trouble('%s:%d refused the connection: %s' % (
                    self.settings.host, self.settings.port, text))
                return
            self._connected_at = time.monotonic()
            self.connected = True
            if self._trouble_said or not self._ever_connected:
                log.info('LoopMQTT: connected to %s:%d', self.settings.host, self.settings.port)
            self._ever_connected, self._trouble_said = True, False
            client.publish(self.topics['status'], 'online', retain=True)
            if self.settings.discovery:
                client.subscribe(HA_STATUS)
            self._announce()
        except Exception as e:
            log.error('LoopMQTT: after connecting: %s: %s', type(e).__name__, e)

    def _on_connect_fail(self, _client, _userdata):
        self._trouble('cannot connect to %s:%d (no answer, an unknown name or, with TLS, a '
                      'certificate that is not trusted)' % (
                          self.settings.host, self.settings.port))

    def _on_disconnect(self, _client, _userdata, *_details):
        was, self.connected = self.connected, False
        if self._stopping or not was:
            return
        if time.monotonic() - self._connected_at >= SETTLED_S:
            self._unsteady_said = False
            self._trouble('lost the connection to %s:%d' % (
                self.settings.host, self.settings.port))
        elif not self._unsteady_said:
            self._unsteady_said = True
            log.warning('LoopMQTT: the connection to %s:%d ended within %d s. If this goes on, '
                        'look for a second WeeWX with the same station_id. Not said again until '
                        'one has lasted', self.settings.host, self.settings.port, SETTLED_S)

    def _trouble(self, message):
        """One line when it starts. _on_connect writes the one that ends it."""
        if not self._trouble_said and not self._stopping:
            self._trouble_said = True
            log.warning('LoopMQTT: %s. Trying again until it works; WeeWX is not affected',
                        message)

    def _on_message(self, _client, _userdata, message):
        try:
            if message.topic == HA_STATUS and message.payload == b'online':
                self._announce()
        except Exception as e:
            log.error('LoopMQTT: after Home Assistant came back: %s: %s', type(e).__name__, e)
