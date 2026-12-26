# SPDX-License-Identifier: GPL-3.0-or-later
"""A stand-in for a Heltec board running Universal Weather Node (DEC-0266, S247).

Written from the project's published API (docs/api.md, "WeeWX", and
docs/api/schemas/weewx.schema.json, firmware 4.1.17), and from its source where the API text is
silent: the order of events, when a record closes, how values are rounded. No code of theirs is
here. It serves the three WeeWX addresses:

    GET /api/weewx                         state and field list
    GET /api/weewx/records?since=&limit=   archive records, paged
    GET /api/weewx/live                    server-sent events, one client

The board has no clock of its own. A test moves it with `run(until)`, so hours of weather take
seconds, and every value follows from its time alone, so a test can work out what WeeWX should
have stored.

A Davis station sends a new temperature about every 10 s and a new humidity, solar and UV value
about every 51 s. Between them the board sends its last one again in every cycle (firmware
4.1.17, by its source), and so does this stand-in (S249, DEC-0272): SENSOR_S. `faults` adds
false readings, which reach the loop packets and the board's own records alike.
"""
import collections
import json
import math
import queue
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

CLOSE_LATE_S = 20   # a record nobody closed is closed by the clock this long after its period
PAGE_DEFAULT, PAGE_MAX = 100, 500
TIP_MM = 0.254      # one tip of a US station's 0.01 in bucket

# Column: (unit, rule, decimals), in the board's order. Its default mapping for a Davis station
# with a pressure value; the columns that are off until a user maps them are left out.
FIELDS = collections.OrderedDict([
    ('outTemp', ('degree_C', 'mean', 1)),
    ('outHumidity', ('percent', 'mean', 1)),
    ('barometer', ('mbar', 'mean', 1)),
    ('pressure', ('mbar', 'mean', 1)),
    ('windSpeed', ('meter_per_second', 'mean', 1)),
    ('windGust', ('meter_per_second', 'max', 1)),
    ('windDir', ('degree_compass', 'vector', 0)),
    ('rain', ('mm', 'sum', 2)),
    ('rainRate', ('mm_per_hour', 'mean', 1)),
    ('radiation', ('watt_per_meter_squared', 'mean', 0)),
    ('UV', ('uv_index', 'mean', 1)),
])


def weather(t):
    """The sensors at time t, METRICWX. `rain` is the bucket's running total, as the sensor
    counts it. The temperature passes through 0 °C and the wind has calm spells: a real zero
    must arrive as a zero, or a missing value could hide behind it."""
    calm = (t // 1200) % 3 == 0
    speed = 0.0 if calm else 3.0 + 2.5 * math.sin(t / 97.0)
    return {
        'outTemp': 4.0 * math.sin(t / 3000.0),
        'outHumidity': 70.0 + 20.0 * math.sin(t / 5000.0),
        'barometer': 1013.0 + 6.0 * math.sin(t / 20000.0),
        'pressure': 1001.0 + 6.0 * math.sin(t / 20000.0),
        'windSpeed': speed,
        'windGust': speed * 1.5,
        'windDir': (t / 60.0) % 360,
        'rain': (t // 170) * TIP_MM,
        'rainRate': 5.4,
        'radiation': max(0.0, 400.0 * math.sin(t / 4000.0)),
        'UV': max(0.0, 4.0 * math.sin(t / 4000.0)),
    }


# Seconds between new readings of a sensor that is slower than the board's cycle. Wind and rain
# are new in every cycle.
SENSOR_S = {'outTemp': 10.25, 'outHumidity': 51.25, 'radiation': 51.25, 'UV': 51.25}


def quantize(value, decimals):
    """Round half away from zero, as the board does before it sends or stores a value."""
    scaled = value * 10 ** decimals
    whole = math.floor(abs(scaled) + 0.5)
    return (whole if scaled > 0 else -whole) / 10 ** decimals     # never -0.0


def _text(record):
    """The JSON the board writes: `decimals` fixed digits, a missing column left out."""
    parts = ['"dateTime":%d' % record['dateTime']]
    if 'interval' in record:
        parts.append('"interval":%d' % record['interval'])
    for name, (_unit, _rule, decimals) in FIELDS.items():
        if name in record:
            parts.append('"%s":%.*f' % (name, decimals, record[name]))
    return '{%s}' % ','.join(parts)


class _Client:
    """The one live connection."""

    def __init__(self):
        self.events = queue.Queue()   # bytes to send; None closes the connection


class SimulatedBoard:
    def __init__(self, start, cycle_s=10, interval_min=5):
        self.now = start
        self.cycle_s, self.interval_min = cycle_s, interval_min
        self.records = []        # every record held, oldest first
        self.loops = []          # every loop packet sent to a client
        self.missing = set()     # columns whose sensor is silent
        # False readings: (column, begin, end, added). From `begin` until `end` the sensor
        # reads what it read at `begin`, plus `added`: one false reading, sent again each
        # cycle as the board does. For rain, `added` is on the bucket's total from `begin`
        # on, so it arrives once; its `end` is not used.
        self.faults = []
        self.online = True
        self.requests = []       # paths asked for, in order
        self.on_time = None      # called with each new time, before anything is sent
        self._lock = threading.RLock()
        self._client = None
        self.connects = 0        # live connections taken so far
        self._connected = threading.Condition(self._lock)
        self._window, self._window_end = {}, None
        self._rain_ref = None                         # archive rain reference
        self._loop_rain_ref, self._loop_rain = None, 0.0
        self._last_loop_t = 0
        self._closed_for = 0
        self._server = ThreadingHTTPServer(('127.0.0.1', 0), _handler(self))
        self._server.daemon_threads = True
        self.port = self._server.server_address[1]
        threading.Thread(target=self._server.serve_forever, daemon=True).start()

    def close(self):
        self.go_offline()
        self._server.shutdown()
        self._server.server_close()

    # --- moving time ----------------------------------------------------------------------

    def run(self, until, on_step=None):
        """Advance to `until`. on_step(t, sent) runs after each moment something happened;
        `sent` says whether a loop packet went out to a client."""
        step = self.interval_min * 60
        while True:
            cycle = (self.now // self.cycle_s + 1) * self.cycle_s
            close = self.now // step * step + CLOSE_LATE_S
            if close <= self.now:
                close += step
            t = min(cycle, close)
            if t > until:
                self._set_time(until)
                return
            self._set_time(t)
            with self._lock:
                sent = False
                if t == cycle:
                    sent = self._cycle(t)
                if t == close:
                    sent = self._close_by_clock(t) or sent
            if on_step:
                on_step(t, sent)

    def _set_time(self, t):
        self.now = t
        if self.on_time:
            self.on_time(t)

    def sensors(self, t):
        """What the board holds at time t: the newest reading of each sensor, with any false
        reading in force."""
        now, values = weather(t), {}
        for name, value in now.items():
            if name in SENSOR_S:
                read_at = math.floor(t / SENSOR_S[name]) * SENSOR_S[name]
                value = weather(read_at)[name]
            else:
                read_at = t
            for column, begin, end, added in self.faults:
                if column != name:
                    continue
                if name == 'rain':
                    if t >= begin:
                        value += added
                elif begin <= read_at < end:
                    value = weather(begin)[name] + added
            values[name] = value
        return values

    def _cycle(self, t):
        """One measurement cycle: a loop packet if a client listens, and the open record."""
        values = {k: v for k, v in self.sensors(t).items() if k not in self.missing}
        sent = False
        if self._client:
            packet = {'dateTime': t}
            for name, value in values.items():
                if name != 'rain':
                    packet[name] = quantize(value, FIELDS[name][2])
            if 'rain' in values:
                # the increase since the previous packet; none until there is a reference
                if self._loop_rain_ref is not None:
                    self._loop_rain += values['rain'] - self._loop_rain_ref
                    packet['rain'] = quantize(self._loop_rain, FIELDS['rain'][2])
                    self._loop_rain -= packet['rain']
                self._loop_rain_ref = values['rain']
            self._send('loop', packet)
            sent = True
        # a sample exactly on a boundary belongs to the period that ends there
        step = self.interval_min * 60
        end = (t + step - 1) // step * step
        if self._window and end > self._window_end:
            self._finish()
        self._window_end = end
        for name, value in values.items():
            if name == 'rain':
                if self._rain_ref is not None:
                    self._window.setdefault('rain', []).append(value - self._rain_ref)
                else:
                    self._window.setdefault('rain', []).append(0.0)
                self._rain_ref = value
            else:
                self._window.setdefault(name, []).append(value)
        return sent

    def _close_by_clock(self, t):
        """CLOSE_LATE_S after a period: close its record if no cycle has, and send a packet
        with a dateTime and nothing else unless a loop packet went out late enough already."""
        end = t - CLOSE_LATE_S
        if self._window and self._window_end <= end:
            self._finish()
        if not self._client or self._last_loop_t >= t - 4:
            return False
        self._send('loop', {'dateTime': t})
        return True

    def _finish(self):
        record = {'dateTime': self._window_end, 'interval': self.interval_min}
        for name, (_unit, rule, decimals) in FIELDS.items():
            samples = self._window.get(name)
            if not samples:
                continue
            if rule == 'max':
                value = max(samples)
            elif rule == 'sum':
                value = sum(samples)
            elif rule == 'vector':
                x = sum(math.cos(math.radians(s)) for s in samples)
                y = sum(math.sin(math.radians(s)) for s in samples)
                value = quantize(math.degrees(math.atan2(y, x)) % 360, decimals) % 360
            else:
                value = sum(samples) / len(samples)
            record[name] = quantize(value, decimals)
        self._window = {}
        self.records.append(record)
        if self._client:
            self._send('archive', record)

    def _send(self, event, record):
        if event == 'loop':
            self.loops.append(record)
            self._last_loop_t = record['dateTime']
        self._client.events.put(
            ('event: %s\ndata: %s\n\n' % (event, _text(record))).encode('ascii'))

    # --- the network ----------------------------------------------------------------------

    def go_offline(self):
        """The Wi-Fi drops: the live connection dies and new requests get no answer."""
        with self._lock:
            self.online = False
            self._drop_client()

    def go_online(self):
        self.online = True

    def _drop_client(self):
        if self._client:
            self._client.events.put(None)
            self._client = None

    def _take_client(self):
        with self._connected:
            self._drop_client()          # a new connection replaces the old one
            self._client = _Client()
            self.connects += 1
            self._loop_rain_ref, self._loop_rain, self._last_loop_t = None, 0.0, 0
            self._connected.notify_all()
            return self._client

    def _release(self, client):
        with self._lock:
            if self._client is client:
                self._client = None

    def wait_for_client(self, after, timeout=30):
        """Wait for a live connection later than number `after` (see `connects`). A client that
        has gone is not noticed until the next event, so "one is connected" is not enough."""
        with self._connected:
            return self._connected.wait_for(lambda: self.connects > after, timeout)

    # --- the answers ----------------------------------------------------------------------

    def info(self):
        with self._lock:
            out = {'enabled': True, 'clockOk': True, 'interval': self.interval_min,
                   'usUnits': 17, 'unitSystem': 'METRICWX', 'persistent': False}
            if self.records:
                out['oldest'] = self.records[0]['dateTime']
                out['newest'] = self.records[-1]['dateTime']
            out.update(ramRecords=len(self.records), ramDays=7, pageMax=PAGE_MAX, fields=[
                {'name': name, 'unit': unit, 'rule': rule, 'decimals': decimals}
                for name, (unit, rule, decimals) in FIELDS.items()])
            return json.dumps(out)

    def page(self, since, limit):
        with self._lock:
            found = [r for r in self.records if r['dateTime'] > since]
        some = found[:limit]
        return '{"usUnits":17,"records":[%s],"more":%s,"next":%d}' % (
            ','.join(_text(r) for r in some), 'true' if len(found) > limit else 'false',
            some[-1]['dateTime'] if some else since)


def _handler(board):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            url = urllib.parse.urlsplit(self.path)
            if not board.online:
                self.close_connection = True      # no answer at all
                return
            board.requests.append(self.path)
            if url.path == '/api/weewx':
                self._answer(200, 'application/json', board.info())
            elif url.path == '/api/weewx/records':
                query = dict(urllib.parse.parse_qsl(url.query))
                try:
                    since = int(query.get('since') or 0)
                    limit = int(query.get('limit') or PAGE_DEFAULT)
                    if since < 0 or limit < 1:
                        raise ValueError
                except ValueError:
                    self._answer(400, 'text/plain', 'bad since or limit')
                    return
                self._answer(200, 'application/json', board.page(since, min(limit, PAGE_MAX)))
            elif url.path == '/api/weewx/live':
                self._live()
            else:
                self._answer(404, 'text/plain', 'not found')

        def _answer(self, status, kind, text):
            body = text.encode('utf-8')
            self.send_response(status)
            self.send_header('Content-Type', kind)
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _live(self):
            self.send_response(200)
            self.send_header('Content-Type', 'text/event-stream')
            self.end_headers()
            self.wfile.flush()
            client = board._take_client()
            self.close_connection = True
            try:
                while True:
                    try:
                        chunk = client.events.get(timeout=20)
                    except queue.Empty:
                        chunk = b'event: ping\ndata: 1\n\n'
                    if chunk is None:
                        return
                    self.wfile.write(chunk)
                    self.wfile.flush()
            except OSError:
                pass
            finally:
                board._release(client)

        def log_message(self, *args):
            pass

    return Handler
