# SPDX-License-Identifier: GPL-3.0-or-later
"""A small InfluxDB 2 write endpoint for tests (S247).

It takes POST /api/v2/write, parses the line protocol as strictly as the real server where it
matters here (a point without a field, or a field that is not a finite number, is refused with 400) and
keeps every write, so a test can see a point written twice.
"""
import collections
import json
import math
import re
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

Point = collections.namedtuple('Point', 'bucket series time_ns fields')

_LINE = re.compile(r'^(?P<series>[A-Za-z0-9_]+(?:,[A-Za-z0-9_]+=[A-Za-z0-9_]+)*)'
                   r' (?P<fields>[^ ]+) (?P<time>[0-9]+)$')


def parse_line(line):
    """(series, fields, time in ns); ValueError for what InfluxDB refuses."""
    m = _LINE.match(line)
    if not m:
        raise ValueError('unable to parse %r' % line)
    fields = {}
    for part in m.group('fields').split(','):
        name, eq, value = part.partition('=')
        number = float(value)
        if not name or not eq or not math.isfinite(number):
            raise ValueError('bad field %r' % part)
        if name in fields:
            raise ValueError('field %s twice in one point' % name)
        fields[name] = number
    return m.group('series'), fields, int(m.group('time'))


class InfluxSink:
    def __init__(self):
        self.points = []      # every accepted Point, in order of arrival
        self.refused = []     # bodies answered with 400
        self.down = False     # True: answer 503, as a server that is still starting does
        self.turned_away = 0  # writes answered that way
        self._server = ThreadingHTTPServer(('127.0.0.1', 0), _handler(self))
        self._server.daemon_threads = True
        self.url = 'http://127.0.0.1:%d' % self._server.server_address[1]
        threading.Thread(target=self._server.serve_forever, daemon=True).start()

    def close(self):
        self._server.shutdown()
        self._server.server_close()

    def series(self, name):
        return [p for p in self.points if p.series == name]


def _handler(sink):
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = self.rfile.read(int(self.headers['Content-Length'])).decode('utf-8')
            url = urllib.parse.urlsplit(self.path)
            query = dict(urllib.parse.parse_qsl(url.query))
            if sink.down:
                sink.turned_away += 1
                self._answer(503, 'service unavailable')
                return
            if url.path != '/api/v2/write' or not self.headers.get('Authorization'):
                self._answer(404, 'not found')
                return
            try:
                points = [Point(query['bucket'], series, time_ns, fields)
                          for series, fields, time_ns in map(parse_line, body.splitlines())]
                if not points:
                    raise ValueError('no points')
            except (KeyError, ValueError) as e:
                sink.refused.append(body)
                self._answer(400, str(e))
                return
            sink.points.extend(points)
            self.send_response(204)
            self.end_headers()

        def _answer(self, status, message):
            body = json.dumps({'message': message}).encode('utf-8')
            self.send_response(status)
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    return Handler
