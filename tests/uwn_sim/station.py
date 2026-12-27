# SPDX-License-Identifier: GPL-3.0-or-later
"""Stock WeeWX 5 with the board's own driver and our two extensions, for tests (S247).

Everything is installed the way a user would: `weectl station create`, then three
`weectl extension install`. Only what a test must change is changed in weewx.conf, in
`Station.configure`.
"""
import hashlib
import http.client
import json
import os
import shutil
import signal
import sqlite3
import struct
import subprocess
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))

# Universal Weather Node's driver 1.0.1 (MIT), from firmware 4.1.17. Fetched, checked and used,
# never kept here (DEC-0266 item 2). To test a newer one, change the commit and both sums.
UWN_COMMIT = '1baf9e2010db9a3a07b6ea7db69c6273baf67fc0'
UWN_URL = 'https://raw.githubusercontent.com/franzenhof/universal-weather-node/%s/tools/weewx/%s'
UWN_FILES = {
    'install.py': '406474a11470217ec3f8b5a4ea35993edcd51474efad367a908cb70fded26f97',
    'bin/user/uwn.py': 'f8a82504bcd95084f39e4adcbc36bb784ece5a606aa9f86585aa1b01d9919eab',
}
# Seconds to wait before each new try. GitHub answers 503 now and then, for a few seconds.
FETCH_WAITS = (2, 5, 15)


def fetch(url):
    """The body at url. Tried again when nothing answers, the answer is cut short, or it is a 429
    or a 5xx; any other refusal is final. OSError when it cannot be had."""
    for wait in FETCH_WAITS + (None,):
        try:
            with urllib.request.urlopen(url, timeout=30) as response:
                return response.read()
        except urllib.error.HTTPError as e:
            if wait is None or (e.code != 429 and e.code < 500):
                raise
        except OSError:
            if wait is None:
                raise
        except http.client.HTTPException as e:
            if wait is None:
                raise OSError('%s: %r' % (url, e)) from e
        time.sleep(wait)


def fetch_driver(dest):
    """Put the pinned driver extension in dest. OSError when it cannot be fetched, ValueError
    when a file is not the one that was read and pinned."""
    for name, want in UWN_FILES.items():
        data = fetch(UWN_URL % (UWN_COMMIT, name))
        if hashlib.sha256(data).hexdigest() != want:
            raise ValueError('%s does not match its pinned checksum' % name)
        path = os.path.join(dest, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as f:
            f.write(data)
    return dest


def stage_extension(dest, name, module):
    """The layout scripts/build_*_zip.sh packs, as a directory."""
    os.makedirs(os.path.join(dest, 'bin', 'user'))
    shutil.copy(os.path.join(ROOT, 'extensions', name, 'install.py'), dest)
    shutil.copy(os.path.join(ROOT, module), os.path.join(dest, 'bin', 'user'))
    return dest


def weectl(python, *args):
    """Run the weectl beside `python`. RuntimeError, with its output, when it fails."""
    done = subprocess.run([os.path.join(os.path.dirname(python), 'weectl')] + list(args),
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if done.returncode:
        raise RuntimeError('weectl %s failed:\n%s' % (' '.join(args), done.stdout))
    return done.stdout


def stage_reading_qc(dest):
    return stage_extension(dest, 'readingqc', os.path.join('extensions', 'readingqc',
                                                           'reading_qc.py'))


def stage_loop_mqtt(dest):
    return stage_extension(dest, 'loopmqtt', os.path.join('extensions', 'loopmqtt',
                                                          'loop_mqtt.py'))


class Station:
    """One WeeWX folder, its config and, while it runs, its weewxd. `reading_qc` and
    `loop_mqtt` add the other extensions of ours: 'first' installs one before the loop writer,
    'last' after it."""

    def __init__(self, python, folder, driver_dir, board, sink, reading_qc=None,
                 loop_mqtt=None):
        self.python, self.board, self.sink = python, board, sink
        self.bin = os.path.dirname(python)
        self.root = os.path.join(folder, 'weewx-uwn')
        self.conf = os.path.join(self.root, 'weewx.conf')
        self.log = os.path.join(folder, 'weewx.log')
        self.output = os.path.join(folder, 'weewxd.out')
        self.feed = os.path.join(self.root, 'feed', 'loop-data.txt')
        self.process = None
        self.clock_file = os.path.join(folder, 'clock')
        self.done_file = os.path.join(folder, 'done')
        with open(self.done_file, 'wb') as f:
            f.write(struct.pack('d', 0.0))
        self.set_clock(board.now)
        board.on_time = self.set_clock
        self.weectl('station', 'create', self.root, '--no-prompt',
                    '--driver=weewx.drivers.simulator', '--location=Simulated board',
                    '--latitude=40.0', '--longitude=-75.0', '--altitude=100,meter')
        extensions = [
            driver_dir,
            stage_extension(os.path.join(folder, 'loopjson'), 'loopjson', 'loop_json_writer.py'),
            stage_extension(os.path.join(folder, 'influx'), 'influx', 'influx.py')]
        if reading_qc:
            extensions.insert(1 if reading_qc == 'first' else 3,
                              stage_reading_qc(os.path.join(folder, 'readingqc')))
        if loop_mqtt:
            extensions.insert(1 if loop_mqtt == 'first' else len(extensions),
                              stage_loop_mqtt(os.path.join(folder, 'loopmqtt')))
        for extension in extensions:
            self.weectl('extension', 'install', extension, '--config', self.conf, '--yes')
        # not an extension: a user has no such thing, and the tests of installing see none
        shutil.copy(os.path.join(HERE, 'packet_done.py'), os.path.join(self.root, 'bin', 'user'))

    def weectl(self, *args):
        return weectl(self.python, *args)

    def configure(self, influx=None, target_unit=None, rain_rate=None, mqtt=None):
        import configobj    # here, so the rest of the file loads in a bare venv
        conf = configobj.ConfigObj(self.conf, file_error=True)
        conf['Station']['station_type'] = 'UWN'
        conf['UWN'].update({'host': '127.0.0.1', 'port': str(self.board.port), 'page_limit': '10'})
        conf['StdArchive']['record_generation'] = 'hardware'
        if target_unit:
            conf['StdConvert']['target_unit'] = target_unit
        if rain_rate:
            conf['StdWXCalculate']['Calculations']['rainRate'] = rain_rate
        # asked for, as an adopter with a Davis station might; the board does not send it
        conf['LoopJsonWriter']['extra_fields'] = 'windGust10'
        conf['StdRESTful']['Influx'].update(
            {'server_url': self.sink.url, 'org': 'test', 'bucket': 'weewx', 'token': 'test'})
        conf['StdRESTful']['Influx'].update(influx or {})
        if mqtt:
            conf['LoopMQTT'].update(mqtt)
        # The two stock services left out print and make web pages; neither reads or feeds ours.
        # In their place, last of all, the tests' own mark that a packet is finished.
        conf['Engine']['Services']['report_services'] = ['user.packet_done.PacketDone']
        conf['PacketDone'] = {'file': self.done_file}
        conf['Logging'] = {
            'root': {'level': 'INFO', 'handlers': ['file']},
            'handlers': {'file': {'class': 'logging.FileHandler', 'formatter': 'plain',
                                  'filename': self.log}},
            'formatters': {'plain': {'format': '%(levelname)s %(name)s: %(message)s'}}}
        conf.write()

    def set_clock(self, t):
        mode = 'r+b' if os.path.exists(self.clock_file) else 'wb'
        with open(self.clock_file, mode) as f:
            f.write(struct.pack('d', t))

    # --- running --------------------------------------------------------------------------

    def start(self):
        before = self.board.connects
        with open(self.output, 'a') as out:
            self.process = subprocess.Popen(
                [self.python, os.path.join(HERE, 'weewxd_at.py'), self.clock_file,
                 os.path.join(self.bin, 'weewxd'), self.conf],
                stdout=out, stderr=subprocess.STDOUT,
                env=dict(os.environ, TZ='America/New_York'),
                start_new_session=True)     # on SIGTERM weewxd signals its whole process group
        if not self.board.wait_for_client(before):
            raise RuntimeError('WeeWX never opened the live stream\n' + self.tail())

    def stop(self):
        """Stop WeeWX as a service manager does. Returns its exit status."""
        if self.process is None:
            return None
        process, self.process = self.process, None
        if process.poll() is None:
            process.send_signal(signal.SIGTERM)
        try:
            return process.wait(40)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
            raise RuntimeError('weewxd did not stop\n' + self.tail()) from None

    def tail(self):
        text = ''
        for path in (self.output, self.log):
            if os.path.exists(path):
                with open(path) as f:
                    text += '--- %s\n%s\n' % (os.path.basename(path), f.read()[-6000:])
        return text

    def wait(self, what, test, timeout=30):
        """Wait on the real clock (this process keeps it) until test() is true."""
        deadline = time.monotonic() + timeout
        while not test():
            if self.process is not None and self.process.poll() is not None:
                raise RuntimeError('weewxd ended while waiting for %s\n%s' % (what, self.tail()))
            if time.monotonic() > deadline:
                raise RuntimeError('no %s after %d s\n%s' % (what, timeout, self.tail()))
            time.sleep(0.002)

    # --- reading --------------------------------------------------------------------------

    def read_feed(self):
        with open(self.feed, 'rb') as f:
            return f.read()

    def feed_time(self):
        try:
            return json.loads(self.read_feed())['dateTime']
        except FileNotFoundError:
            return None

    def done_time(self):
        """The time of the newest loop packet that every service has finished with."""
        with open(self.done_file, 'rb') as f:
            return struct.unpack('d', f.read(8))[0]

    def rows(self):
        """The archive table as a list of dicts, oldest first; [] before it exists."""
        path = os.path.join(self.root, 'archive', 'weewx.sdb')
        if not os.path.exists(path):
            return []
        con = sqlite3.connect('file:%s?mode=ro' % path, uri=True, timeout=10)
        try:
            con.row_factory = sqlite3.Row
            return [dict(r) for r in con.execute('SELECT * FROM archive ORDER BY dateTime')]
        except sqlite3.OperationalError:
            return []
        finally:
            con.close()

    def log_lines(self):
        with open(self.log) as f:
            return f.read().splitlines()
