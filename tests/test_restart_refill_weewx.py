"""DEC-0276 (S255) against real WeeWX: weewxd is killed at many seconds of the minute and started
again, and its archive is compared with that of one that heard the same frames and was never
stopped (docs/RESTART-REFILL-DESIGN.md section 6, tests 3 and 4).

WeeWX, its engine, its database and the driver are the real ones. The decoder is
tests/restart_player.py. Local run (about 20 s):

    WEEWX_TEST_PYTHON=/tmp/wx/bin/python .venv/bin/python -m pytest tests/test_restart_refill_weewx.py

CI runs it with WeeWX 5.0.0 and with the newest; REQUIRE_REAL_WEEWX=1 turns the skip into a failure.
"""
import calendar
import json
import os
import random
import shutil
import signal
import sqlite3
import subprocess
import sys

import pytest

from uwn_sim import station

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CHECKER = os.path.join(ROOT, 'contract', 'check_contract.py')

# WeeWX waits for a clock later than its own installation, so the date is ahead.
START = calendar.timegm((2035, 1, 16, 15, 0, 0))
PERIOD = 2.5625

# (minute, second of the kill, seconds until the next start). The first 15 s of a minute are the
# ones in which WeeWX has not written the last record yet.
CUTS = [(4, 0.2, 3), (7, 2, 3), (10, 5, 4), (13, 9, 20), (16, 13.9, 3), (19, 14.9, 3), (22, 16, 3),
        (25, 31, 5), (28, 45, 13), (31, 57, 8), (34, 59.9, 3), (37, 5, 45), (40, 14, 58),
        # killed again within seconds, before or right after the frames were sent again
        (43, 6, 3), (43, 9.5, 3), (43, 15, 3), (46, 58, 3), (47, 2, 3)]
MINUTES = 51


def crc16(data):
    crc = 0
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            crc = (crc << 1 ^ (0x1021 if crc & 0x8000 else 0)) & 0xFFFF
    return crc


def frames_of(seconds):
    rng, out, tips, wind = random.Random(276), [], 100, 8
    kinds = [0x8, 0xE, 0x9, 0xA, 0xE, 0x5, 0x4, 0x6]
    for n in range(int(seconds / PERIOD)):
        tips += rng.random() < 0.05
        wind = max(3, min(40, wind + rng.choice([-2, -1, 0, 1, 2])))
        kind = kinds[n % len(kinds)]
        b3, b4 = {0x8: (0x20 + rng.randrange(2), 0x10), 0xA: (0x26, 0x70), 0xE: (tips & 0x7F, 0),
                  0x9: (wind + 5, 0), 0x5: (0xFF, 0x70), 0x4: (0x10, 0x40), 0x6: (0x20, 0x40)}[kind]
        body = bytes([kind << 4, wind, rng.randrange(1, 255), b3, b4, rng.randrange(256)])
        out.append((START + 1.4 + n * PERIOD, n * 19 % 51,
                    (body + crc16(body).to_bytes(2, 'big')).hex().upper()))
    return out


def _python():
    if not os.environ.get('WEEWX_TEST_PYTHON'):
        if os.environ.get('REQUIRE_REAL_WEEWX') == '1':
            pytest.fail('WEEWX_TEST_PYTHON is not set')
        pytest.skip('WEEWX_TEST_PYTHON is not set')
    return os.environ['WEEWX_TEST_PYTHON']


class Box:
    """One WeeWX folder that is started and killed."""

    def __init__(self, folder, frames, **rtldavis):
        self.folder, self.python, self.frames = str(folder), _python(), frames
        import configobj    # after the skip: a bare venv has none
        self.root = os.path.join(self.folder, 'weewx')
        self.log = os.path.join(self.folder, 'weewx.log')
        self.feed = os.path.join(self.folder, 'loop-data.txt')
        self.database = os.path.join(self.root, 'archive', 'weewx.sdb')
        conf_path = os.path.join(self.root, 'weewx.conf')
        station.weectl(self.python, 'station', 'create', self.root, '--no-prompt',
                       '--driver=weewx.drivers.simulator', '--location=Restarts',
                       '--latitude=40.0', '--longitude=-75.0', '--altitude=100,meter')
        writer = station.stage_extension(os.path.join(self.folder, 'loopjson'), 'loopjson',
                                         'loop_json_writer.py')
        station.weectl(self.python, 'extension', 'install', writer, '--config', conf_path, '--yes')
        user = os.path.join(self.root, 'bin', 'user')
        shutil.copy(os.path.join(ROOT, 'rtldavis.py'), user)
        shutil.copy(os.path.join(HERE, 'restart_player.py'), user)
        conf = configobj.ConfigObj(conf_path, file_error=True)
        conf['Station']['station_type'] = 'Rtldavis'
        conf['Rtldavis'] = dict({'driver': 'user.restart_player', 'transceiver_frequency': 'US',
                                 'iss_channel': '1', 'rain_bucket_type': '0'}, **rtldavis)
        conf['StdArchive'].update({'archive_interval': '60', 'record_generation': 'software'})
        conf['DataBindings']['wx_binding']['schema'] = 'user.rtldavis.schema'
        conf['LoopJsonWriter']['path'] = self.feed
        conf['Engine']['Services']['restful_services'] = []
        conf['Engine']['Services']['report_services'] = []
        conf['Logging'] = {
            'root': {'level': 'INFO', 'handlers': ['file']},
            'handlers': {'file': {'class': 'logging.FileHandler', 'formatter': 'plain',
                                  'filename': self.log}},
            'formatters': {'plain': {'format': '%(levelname)s %(name)s: %(message)s'}}}
        conf.write()
        self.conf = conf_path

    def run(self, start, kill, booted=START - 5000):
        play = os.path.join(self.folder, 'play.json')
        with open(play, 'w') as f:
            json.dump({'frames': self.frames, 'start': start, 'kill': kill, 'booted': booted}, f)
        done = subprocess.run(
            [self.python, os.path.join(os.path.dirname(self.python), 'weewxd'), self.conf],
            env=dict(os.environ, RESTART_PLAY=play, TZ='America/New_York'), timeout=60,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        assert done.returncode == -signal.SIGKILL, done.stdout + self.log_text()[-4000:]

    def log_text(self):
        with open(self.log) as f:
            return f.read()

    def query(self, sql):
        con = sqlite3.connect(self.database)
        try:
            con.row_factory = sqlite3.Row
            return [dict(r) for r in con.execute(sql)]
        finally:
            con.close()

    def rows(self):
        return {r['dateTime']: r for r in self.query('SELECT * FROM archive')}


def play_cuts(box, cuts, end):
    start = START
    for minute, second, gap in cuts:
        kill = START + minute * 60 + second
        box.run(start, kill)
        start = kill + gap
    box.run(start, end)


@pytest.fixture(scope='module')
def played(tmp_path_factory):
    frames, end = frames_of(MINUTES * 60 + 40), START + MINUTES * 60 + 30
    stopped = Box(tmp_path_factory.mktemp('stopped'), frames)
    play_cuts(stopped, CUTS, end)
    gaps = [(START + m * 60 + s, START + m * 60 + s + gap) for m, s, gap in CUTS]
    heard = [f for f in frames if not any(a <= f[0] < b for a, b in gaps)]
    whole = Box(tmp_path_factory.mktemp('whole'), heard)
    whole.run(START, end)
    return stopped, whole


# The radio's frequency errors come from lines the file does not keep, and reception is left out
# of a record that was partly heard before the start.
NOT_COMPARED = {'consBatteryVoltage', 'hail', 'hailRate', 'heatingTemp', 'heatingVoltage',
                'rxCheckPercent', 'extraTemp1', 'extraTemp2', 'extraTemp3', 'leafTemp2'}


def test_no_record_is_missing_and_none_doubled(played):
    stopped, whole = played
    assert list(stopped.rows()) == [START + 60 * n for n in range(1, MINUTES + 1)]
    # The 58 s gap skips a minute. WeeWX 5.0.0 then drops a record even when it is not stopped.
    assert len(whole.rows()) >= MINUTES - 1


def test_every_record_is_what_a_weewx_that_was_never_stopped_wrote(played):
    stopped, whole = (box.rows() for box in played)
    for ts in whole:
        for name, value in whole[ts].items():
            # WeeWX's own rain rate counts back 15 minutes, and after a start it takes them from
            # the archive, by the minute and no longer by the tip.
            near = {'abs': 0.1} if name == 'rainRate' else {}
            if name not in NOT_COMPARED:
                assert stopped[ts][name] == pytest.approx(value, **near), (name, (ts - START) / 60)


def test_the_rain_is_the_counters(played):
    stopped, _ = played
    counts = [int(f[2][6:8], 16) for f in stopped.frames
              if f[2][0] == 'E' and f[0] < START + MINUTES * 60]
    total = sum(r['rain'] or 0 for r in stopped.rows().values())
    assert total * 100 == pytest.approx((counts[-1] - counts[0]) % 128)


def test_the_day_summary_counts_each_record_once(played):
    stopped, _ = played
    day = stopped.query('SELECT sum, count FROM archive_day_rain')[0]
    rain = [r['rain'] for r in stopped.rows().values() if r['rain'] is not None]
    assert day['sum'] == pytest.approx(sum(rain)) and day['count'] == len(rain)


def test_reception_is_only_in_records_heard_whole(played):
    stopped, _ = played
    # from the first record that was not written at the kill to the one the next start is in
    partial = {START + 60 * n for m, second, gap in CUTS
               for n in range(m + (second > 18), m + int((second + gap) // 60) + 2)}
    for ts, row in stopped.rows().items():
        if row['rxCheckPercent'] is not None:
            assert row['rxCheckPercent'] == pytest.approx(100, abs=5), (ts - START) / 60
        elif ts != START + 60:
            assert ts in partial, (ts - START) / 60


def test_the_loop_file_ends_on_the_newest_packet_and_keeps_the_contract(played):
    stopped, _ = played
    with open(stopped.feed) as f:
        feed = json.load(f)
    newest = [f for f in stopped.frames if f[0] < START + MINUTES * 60 + 30][-1][0]
    assert feed['dateTime'] == int(newest + 0.5)
    done = subprocess.run([sys.executable, CHECKER, 'loop', stopped.feed], stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True)
    assert done.returncode == 0, done.stdout


def test_every_start_has_a_hint_for_the_decoder(played):
    stopped, _ = played
    hints = [line.split('PLAYER hint ')[1] for line in stopped.log_text().splitlines()
             if 'PLAYER hint' in line]
    assert hints[0] == 'None' and len(hints) == len(CUTS) + 1
    for hint, (_, _, gap) in zip(hints[1:], CUTS):
        ident, channel, age = hint.split(':')
        assert ident == '0' and 0 <= int(channel) < 51
        assert gap * 1000 - 100 <= int(age) <= (gap + 2 * PERIOD) * 1000 + 100


@pytest.mark.parametrize('second', [7, 40])
def test_a_long_gap_with_a_boot_in_it(tmp_path, second):
    """The records on both sides of twelve minutes are there, and the rain of the gap."""
    frames = frames_of(20 * 60 + 40)
    box = Box(tmp_path, frames)
    kill, start = START + 5 * 60 + second, START + 17 * 60 + second
    box.run(START, kill)
    box.run(start, START + 20 * 60 + 30, booted=start - 30)
    assert list(box.rows()) == [START + 60 * n for n in [1, 2, 3, 4, 5, 6, 18, 19, 20]]
    counts = [int(f[2][6:8], 16) for f in frames if f[2][0] == 'E' and f[0] < START + 20 * 60]
    total = sum(r['rain'] or 0 for r in box.rows().values())
    assert total * 100 == pytest.approx((counts[-1] - counts[0]) % 128)


def test_without_the_file_records_are_lost(tmp_path):
    """The control: the same kill with frame_log switched off."""
    box = Box(tmp_path, frames_of(10 * 60), frame_log='')
    play_cuts(box, [(5, 7, 3)], START + 8 * 60 + 30)
    assert START + 5 * 60 not in box.rows()
