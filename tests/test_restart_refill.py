"""DEC-0276 (S255): what the driver does so that a restart loses as little as possible.

The driver runs its real genLoopPackets on a scripted decoder and a scripted clock. WeeWX is
played by `Weewx` below, which files packets and closes records the way 5.0.0 does, the stricter
of the two (tests/test_restart_refill_weewx.py has the real ones). The main test cuts a synthetic
day at many points and compares it, packet by packet, with a driver that was never stopped and
heard the same frames (docs/RESTART-REFILL-DESIGN.md section 6, test 2).
"""
import copy
import os
import random

import pytest

import rtldavis as R
from conftest import DEFAULT_CHANNELS, make_driver

T0 = 1_800_000_000.0        # the start of a minute
PERIOD = 2.5625             # transmitter ID 0
MONO = 5000.0               # uptime at T0
DELAY = 15                  # WeeWX's archive_delay


class Clock:
    """The host's two clocks. A boot sets the monotonic one back."""

    def __init__(self, wall=T0, booted=T0 - MONO):
        self.wall, self.booted = wall, booted

    def time(self):
        return self.wall

    def monotonic(self):
        return self.wall - self.booted


@pytest.fixture
def clock(monkeypatch):
    c = Clock()
    monkeypatch.setattr(R.time, 'time', c.time)
    monkeypatch.setattr(R.time, 'monotonic', c.monotonic)
    # The driver that is never stopped has to sit through the gap too.
    monkeypatch.setattr(R, 'INIT_GRACE_S', 1e9)
    monkeypatch.setattr(R, 'STALL_TIMEOUT_S', 1e9)
    return c


class Mgr:
    """A decoder that prints one frame a pass, with the hop line before it, and then exits."""

    def __init__(self, frames, clock):
        self.frames, self.clock, self.count = iter(frames), clock, 0

    def running(self):
        self.now = next(self.frames, None)
        if self.now is not None:
            self.clock.wall = self.now[0]
        return self.now is not None

    def get_stderr(self):
        _, channel, payload = self.now
        self.count += 1
        yield ["12:00:00.000000 Hop: {ChannelIdx:%d ChannelFreq:902355835 FreqError:0 "
               "Transmitter:0}\n" % channel]
        yield ["12:00:00.000000 %s %d 0 0 0 0 msg.ID=0\n" % (payload, self.count)]

    def drain_stderr(self, max_lines=50):
        return []


def driver(clock, frames, log=None):
    """A driver as weewxd builds one, but for the process; LOG is its frame log's path."""
    d = make_driver(active_tr_ids=(0,))
    d.tr_count, d.frequency, d.channels = 1, 'US', dict(DEFAULT_CHANNELS)
    d.anemometer_type = 'vp2'
    d.sensor_map = dict(R.RtldavisDriver.DEFAULT_SENSOR_MAP)
    d.last_hum, d._last_pkt, d._stderr_sample_count, d._pending_freq_fields = None, None, 0, {}
    d._hotswap_path = None
    d._sensor_qc_enabled, d._sensor_qc, d._log_humidity_raw = True, R.SensorQC(), False
    d._sensor_qc.gust_support.period = d._sensor_qc.wind_hold.period = PERIOD
    d.rain_per_tip = 0.254
    d._forget_rain()
    d._clock, d._archive_interval = R.FrameClock(), 60
    if log:
        d._frame_log = R.FrameLog(str(log))
        d._old_frames = d._frame_log.frames
    d._mgr = Mgr(frames, clock)
    return d


class Weewx:
    """Files loop packets the way WeeWX 5.0.0 does: one open record and the one before it, and
    the older one is written when a packet comes DELAY seconds after its end."""

    def __init__(self, archive):
        self.archive = archive                      # {record end: [packets]}
        self.open = self.old = None                 # (record end, [packets])
        self.break_at = None

    def run(self, d, now, on_record=lambda ts: None):
        end = (now // 60) * 60 + 60
        self.break_at = end + DELAY
        while True:
            try:
                for p in d.genLoopPackets():
                    ts = R.startOfInterval(p['dateTime'], 60) + 60
                    if self.open and self.open[0] != ts:
                        self.old, self.open = self.open, None       # an older `old` is lost
                    self.open = self.open or (ts, [])
                    self.open[1].append(p)
                    end = max(end, ts)
                    if p['dateTime'] >= self.break_at:
                        raise R.weewx.engine.BreakLoop()
            except R.weewx.engine.BreakLoop:
                if self.old:
                    ts, packets = self.old
                    assert ts not in self.archive, "record %d is written twice" % ts
                    self.archive[ts] = packets
                    self.old = None
                    on_record(ts)
                self.break_at = end + DELAY
            except R.weewx.WeeWxIOError:
                return              # the script ended: a kill, as far as WeeWX knows


def weather(seconds, seed=1, start=T0, rain=0.05, wrong=0.01):
    """[(time, channel, payload)]: a day of synthetic frames, some of them damaged."""
    rng = random.Random(seed)
    tips, wind, out = 100, 6, []
    kinds = [0x8, 0xE, 0x9, 0xA, 0xE, 0x5]
    for n in range(int(seconds / PERIOD)):
        tips += rng.random() < rain
        wind = max(3, min(40, wind + rng.choice([-2, -1, 0, 1, 2])))
        kind, w = kinds[n % len(kinds)], wind
        if rng.random() < 0.01:
            w = 60                                      # a sharp rise, for the wind hold
        b3, b4 = {0x8: (0x20 + rng.randrange(2), 0x10), 0xA: (0x26, 0x70), 0xE: (tips & 0x7F, 0),
                  0x9: (rng.choice([wind + 5, 62]), 0), 0x5: (0xFF, 0x70)}[kind]
        if rng.random() < wrong:
            b3 = rng.randrange(256)
        out.append((start + 1.1 + n * PERIOD, n * 19 % 51,
                    "%02X%02X%02X%02X%02X%02X0000" % (kind << 4, w, rng.randrange(1, 255), b3, b4,
                                                      rng.randrange(256))))
    return out


def rain_of(archive):
    return round(sum(p.get('rain') or 0 for ps in archive.values() for p in ps) / 0.254)


# --- cutting a day ------------------------------------------------------------------------

def cut(frames, clock, tmp_path, kill, start, boot=False):
    """Stop the driver before the first frame after KILL and start a new one at START. Returns the
    archive and what a driver that was never stopped makes of the same frames."""
    before = [f for f in frames if f[0] < kill]
    after = [f for f in frames if f[0] >= start]
    path = tmp_path / ("frames-%d-%d" % (kill * 1000, start * 1000))
    clock.wall, clock.booted = frames[0][0], T0 - MONO
    archive = {}
    Weewx(archive).run(driver(clock, before, path), clock.wall)
    whole = {}
    clock.wall = frames[0][0]
    for p in _until_exit(driver(clock, before + after)):
        whole.setdefault(R.startOfInterval(p['dateTime'], 60) + 60, []).append(p)

    if boot:
        clock.booted = start - 20
    clock.wall = start
    d = driver(clock, after, path)
    assert list(d.genStartupRecords(max(archive, default=None))) == []
    Weewx(archive).run(d, start)
    assert max(whole) - max(archive) <= 120         # the last record or two are still open
    return archive, {ts: packets for ts, packets in whole.items() if ts <= max(archive)}


# The radio's frequency errors come from the hop lines, which the file does not keep.
FREQ = {k for k, v in R.RtldavisDriver.DEFAULT_SENSOR_MAP.items() if v.startswith('freqError')}


def weather_of(packets):
    return [{k: v for k, v in p.items() if k not in FREQ} for p in packets]


@pytest.mark.parametrize('boot', [False, True])
@pytest.mark.parametrize('gap', [0.5, 3, 40, 95, 600, 3500])
def test_a_cut_day_has_the_records_of_a_driver_that_was_never_stopped(clock, tmp_path, gap, boot):
    """Kills at every fourth second of a minute, the 15 s before a record is written included."""
    if boot and gap < 40:
        pytest.skip("no host boots that fast")
    frames = weather(3 * 600 + 300 + gap + 400, seed=int(gap))
    for second in range(0, 60, 4):
        kill = T0 + 1500 + second + 0.3
        archive, whole = cut(frames, clock, tmp_path, kill, kill + gap, boot)
        assert sorted(archive) == sorted(whole), second
        for ts in whole:
            assert weather_of(archive[ts]) == weather_of(whole[ts]), (second, ts - T0)


def test_a_start_right_on_the_minute(clock, tmp_path):
    """The first live packet can round into the record that is just over (S255, logged days)."""
    frames = [(T0 + 300.3 + (n - 100) * PERIOD, 0, "80%02X%02X2010000000" % (9 + n % 3, n % 250 + 1))
              for n in range(200)]
    archive, whole = cut(frames, clock, tmp_path, T0 + 297, T0 + 300.1)
    assert sorted(archive) == sorted(whole) and T0 + 300 in archive


@pytest.mark.parametrize('gap', [3, 40, 600, 3500])
def test_the_rain_of_the_gap_is_counted(clock, tmp_path, gap):
    """Against the counter itself. At this rate no gap holds more than 16 tips."""
    frames = weather(2000 + gap + 400, seed=7, rain=0.008, wrong=0)
    counts = [int(f[2][6:8], 16) for f in frames if f[2][0] == 'E']
    kill = T0 + 1507
    archive, _ = cut(frames, clock, tmp_path, kill, kill + gap)
    end = max(archive)
    counts = [int(f[2][6:8], 16) for f in frames if f[2][0] == 'E' and int(f[0] + 0.5) <= end
              and not kill <= f[0] < kill + gap]
    assert rain_of(archive) == (counts[-1] - counts[0]) % 128 > 0


def test_without_the_frame_log_the_minutes_and_the_rain_are_lost(clock, tmp_path, monkeypatch):
    """The control for the tests above."""
    monkeypatch.setattr(R.RtldavisDriver, 'genStartupRecords', lambda self, ts: iter(()))
    frames = weather(2400, seed=3, rain=0.3, wrong=0)
    archive, whole = cut(frames, clock, tmp_path, T0 + 1514, T0 + 1522)
    assert len(archive) == len(whole) - 1 and rain_of(archive) < rain_of(whole)


def test_after_more_than_an_hour_the_rain_baseline_is_new(clock, tmp_path):
    for gap, counted in ((3500, 10), (3700, 0)):
        clock.wall, path = T0, tmp_path / ("f%d" % gap)
        before = [(T0 + 1 + n, 0, "E003%02X0A%02X000000" % (n + 1, n)) for n in range(30)]
        archive = {}
        Weewx(archive).run(driver(clock, before, path), T0)
        t = T0 + 30 + gap
        after = [(t + n, 0, "E003%02X14%02X000000" % (n + 1, n)) for n in range(100)]
        clock.wall = t
        d = driver(clock, after, path)
        d.genStartupRecords(None)
        Weewx(archive).run(d, t)
        assert rain_of(archive) == counted, gap


@pytest.mark.parametrize('away', [90, 600, 3000])
def test_rain_another_driver_recorded_is_not_counted_again(clock, tmp_path, away):
    """A rollback to an image without the frame log, and back within the hour: the file is older
    than the database (S256)."""
    frames = weather(1500 + away + 600, seed=11, rain=0.008, wrong=0)
    back = T0 + 1507 + away
    archive, path = {}, tmp_path / 'f'
    clock.wall = frames[0][0]
    Weewx(archive).run(driver(clock, [f for f in frames if f[0] < T0 + 1500], path), clock.wall)
    clock.wall = T0 + 1503
    Weewx(archive).run(driver(clock, [f for f in frames if T0 + 1503 <= f[0] < back]), clock.wall)
    counted = rain_of(archive)
    clock.wall = back
    d = driver(clock, [f for f in frames if f[0] >= back], path)
    d.genStartupRecords(max(archive))
    assert d._outbox == ()
    Weewx(archive).run(d, back)
    live = [int(f[2][6:8], 16) for f in frames
            if f[2][0] == 'E' and f[0] >= back and int(f[0] + 0.5) <= max(archive)]
    assert rain_of(archive) - counted == (live[-1] - live[0]) % 128


def test_a_reading_held_at_the_end_stays_in_its_own_minute(clock, tmp_path):
    """DEC-0259 holds a sharp rise until the station confirms it. Nobody does after a long gap."""
    gust = "90%02X40%02X00%02X0000"
    before = [(T0 + 1 + n * PERIOD, 0, gust % (4, 5, n)) for n in range(8)]
    before.append((before[-1][0] + PERIOD, 0, "801E4020100000" + "00"))
    clock.wall = T0
    first = driver(clock, before, tmp_path / 'f')
    packets = list(_until_exit(first))
    assert all(p['windSpeed'] < 5 for p in packets if p.get('windSpeed') is not None)
    clock.wall = T0 + 1000
    d = driver(clock, [(T0 + 1001, 0, gust % (4, 5, 99))], tmp_path / 'f')
    d.genStartupRecords(T0 - 60)
    fast = [p for p in _until_exit(d) if (p.get('windSpeed') or 0) > 10]
    assert [p['dateTime'] for p in fast] == [int(before[-1][0] + 0.5)]


def _until_exit(d):
    while True:
        try:
            yield from d.genLoopPackets()
        except R.weewx.engine.BreakLoop:
            continue
        except R.weewx.WeeWxIOError:
            return


# --- what a replay must not do --------------------------------------------------------------

def test_the_checks_do_not_log_a_second_time(clock, tmp_path, caplog):
    """The monitor mails on a rejection line, so a restart must not repeat one."""
    caplog.set_level('DEBUG')
    frames = weather(900, seed=5, wrong=0.1)
    list(_until_exit(driver(clock, frames, tmp_path / 'f')))
    assert 'rejecting implausible' in caplog.text
    caplog.clear()
    d = driver(clock, [], tmp_path / 'f')
    d.genStartupRecords(T0)
    assert [r.message[:7] for r in caplog.records] == ['replay:']
    R.logerr('and then')
    assert caplog.records[-1].message == 'and then'


def test_an_error_in_the_replay_does_not_stop_the_start(clock, tmp_path, monkeypatch, caplog):
    list(_until_exit(driver(clock, weather(60), tmp_path / 'f')))
    d = driver(clock, weather(60, start=clock.wall), tmp_path / 'f')
    monkeypatch.setattr(d, '_late_wind_packets', lambda: 1 / 0)
    assert list(d.genStartupRecords(None)) == []
    assert 'replay: failed (ZeroDivisionError' in caplog.text and not R._quiet
    assert d._outbox == () and d.last_rain_count is None


def test_weewxs_stop_signal_goes_through(clock, tmp_path, monkeypatch):
    class Terminate(Exception):
        pass

    def stop(since):
        raise Terminate()
    d = driver(clock, [], tmp_path / 'f')
    monkeypatch.setattr(d, '_replay', stop)
    with pytest.raises(Terminate):
        d.genStartupRecords(None)


def test_frames_of_a_clock_that_was_wrong_are_left_out(clock, tmp_path):
    """A Pi has no clock of its own: it can start in the past, before the frames it kept."""
    list(_until_exit(driver(clock, weather(60), tmp_path / 'f')))
    clock.wall, clock.booted = T0 - 500, T0 - 520
    d = driver(clock, [], tmp_path / 'f')
    d.genStartupRecords(None)
    assert d._outbox == () and d.last_rain_count is None


def test_frames_of_another_transmitter_are_left_out(clock, tmp_path):
    (tmp_path / 'f').write_text("%.3f 4999.000 3 E103401000000000\n" % (T0 - 1))
    d = driver(clock, [], tmp_path / 'f')
    d.genStartupRecords(None)
    assert d._outbox == ()


@pytest.mark.parametrize('kill,start,absent', [
    (1520, 1524, 1),        # a replayed half minute and a live one in one record
    (1498, 1504, 2),        # one record of replayed frames, then one that starts late
])
def test_rxcheckpercent_is_absent_until_a_whole_live_record(clock, tmp_path, kill, start, absent):
    frames = weather(2000, wrong=0)
    clock.wall = T0
    archive = {}
    Weewx(archive).run(driver(clock, [f for f in frames if f[0] < T0 + kill], tmp_path / 'f'), T0)
    clock.wall = T0 + start
    d = driver(clock, [f for f in frames if f[0] >= T0 + start], tmp_path / 'f')
    d.genStartupRecords(max(archive))
    seen = []

    def on_record(ts):
        event = type('Event', (), {'record': {'dateTime': ts, 'interval': 1}})
        d.new_archive_record(event)
        seen.append(event.record.get('rxCheckPercent'))
    Weewx(archive).run(d, clock.wall, on_record)
    assert seen[:absent] == [None] * absent
    assert seen[absent:] == [100.0] * len(seen[absent:]) and len(seen) > absent + 2


def test_a_packet_waits_when_weewx_ends_the_loop_before_it(clock, tmp_path):
    """WeeWX drops the generator at a record's end. What it had left used to be lost."""
    d = driver(clock, [])
    d._outbox = (({'dateTime': 1}, True), ({'dateTime': 2}, True))
    loop = d.genLoopPackets()
    assert next(loop) == {'dateTime': 1}
    loop.close()
    assert next(d.genLoopPackets()) == {'dateTime': 2}


# --- the file ---------------------------------------------------------------------------------

def test_the_file_survives_a_kill_in_the_middle_of_a_line(tmp_path):
    path = tmp_path / 'archive' / 'f'
    log = R.FrameLog(str(path))
    log.append(T0, 1.0, 17, 'E003401000000000')
    log.append(T0 + 3, 4.0, None, 'E003401100000000')
    with open(path, 'a') as f:
        f.write('%.3f 7.000 1' % (T0 + 6))
    log = R.FrameLog(str(path))
    want = [(T0, 1.0, 17, bytes.fromhex('E003401000000000')),
            (T0 + 3, 4.0, None, bytes.fromhex('E003401100000000'))]
    assert log.frames == want
    log.append(T0 + 9, 10.0, 5, 'E003401200000000')
    assert R.FrameLog(str(path)).frames == want + [(T0 + 9, 10.0, 5, bytes.fromhex('E003401200000000'))]


def test_the_file_keeps_ten_to_twenty_minutes(tmp_path):
    log = R.FrameLog(str(tmp_path / 'f'))
    for n in range(2000):
        log.append(T0 + n * PERIOD, n * PERIOD, n % 51, '%016X' % n)
        if n * PERIOD > 1200 and n % 50 == 0:
            held = R.FrameLog(str(tmp_path / 'f')).frames
            assert 600 - PERIOD <= T0 + n * PERIOD - held[0][0] <= 1200 + PERIOD
            assert held[-1][3] == bytes.fromhex('%016X' % n)
            log._rewrite()      # the reader above replaced the file, as a new driver would
    assert os.path.getsize(tmp_path / 'f') < 30000
    assert os.listdir(tmp_path) == ['f']


def test_the_last_runs_frames_are_not_trimmed_at_once(tmp_path):
    """They may not be archived yet when the first live frame comes, hours later."""
    R.FrameLog(str(tmp_path / 'f')).append(T0, 1.0, 1, 'E003401000000000')
    R.FrameLog(str(tmp_path / 'f')).append(T0 + 7200, 7201.0, 1, 'E003401100000000')
    assert len(R.FrameLog(str(tmp_path / 'f')).frames) == 2


def test_a_file_that_cannot_be_written_costs_one_log_line(tmp_path, caplog):
    (tmp_path / 'f').mkdir()
    log = R.FrameLog(str(tmp_path / 'f'))
    log.append(T0, 1.0, 1, 'E003401000000000')
    log.append(T0, 1.0, 1, 'E003401000000000')
    log.close()
    assert [r.message for r in caplog.records if 'frame_log: cannot write' in r.message] \
        == [r.message for r in caplog.records] and len(caplog.records) == 1


def test_a_disk_that_fills_up_costs_one_log_line(tmp_path, caplog):
    log = R.FrameLog(str(tmp_path / 'f'))

    class Full:
        def write(self, line):
            raise OSError(28, 'No space left on device')

        def close(self):
            pass
    log._file = Full()
    log.append(T0, 1.0, 1, 'E003401000000000')
    log.append(T0, 1.0, 1, 'E003401000000000')
    assert len(caplog.records) == 1


CONF = {'WEEWX_ROOT': '/w', 'DatabaseTypes': {'SQLite': {'SQLITE_ROOT': '/data/archive'}}}


@pytest.mark.parametrize('stanza,conf,want', [
    ({}, CONF, '/data/archive/rtldavis-frames.log'),
    ({}, {'WEEWX_ROOT': '/w'}, '/w/archive/rtldavis-frames.log'),
    ({}, {}, None),                             # run by hand: no archive to keep it in
    ({'frame_log': ''}, CONF, None),
    ({'frame_log': 'archive/x.log'}, CONF, '/w/archive/x.log'),
    ({'frame_log': '/tmp/x.log'}, CONF, '/tmp/x.log'),
])
def test_where_the_file_goes(stanza, conf, want):
    assert R.frame_log_path(stanza, conf) == want


# --- the hint for the decoder -------------------------------------------------------------------

def test_the_age_of_a_frame():
    assert R.frame_age(1000.0, 50.0, 1010.0, 60.0) == 10
    assert R.frame_age(1000.0, 50.0, 1010.449, 60.0) == 10              # the host's clock was set
    assert R.frame_age(1000.0, 50.0, 1090.0, 20.0) == 90                # a boot in between
    assert R.frame_age(1000.0, 50.0, 1180.0, 60.0) == 180               # and one with a longer uptime


def test_the_hint_needs_a_recent_frame_of_every_transmitter():
    frames = {0: (T0, 10.0, 17), 4: (T0 + 2, 12.0, 3)}
    assert R.resume_hint(frames, [0, 4], T0 + 5, 15.0) == '0:17:5000,4:3:3000'
    assert R.resume_hint(frames, [4], T0 + 5, 15.0) == '4:3:3000'
    assert R.resume_hint(frames, [0, 1], T0 + 5, 15.0) is None
    assert R.resume_hint(frames, [0, 4], T0 + 3600, 3610.0) is None     # one is too old
    assert R.resume_hint(frames, [0], T0 - 5, 4.0) is None              # from the future
    assert R.resume_hint({0: (T0, 10.0, None)}, [0], T0 + 5, 15.0) is None
    assert R.resume_hint({}, [], T0, 1.0) is None


def test_a_frame_is_kept_with_the_channel_it_came_on(clock, tmp_path):
    d = driver(clock, [(T0 + 1, 17, 'E003401000000000'), (T0 + 4, 5, 'E003401100000000')], tmp_path / 'f')
    list(_until_exit(d))
    assert [f[2] for f in R.FrameLog(str(tmp_path / 'f')).frames] == [17, 5]
    clock.wall += 2
    assert d._resume_hint() == '0:5:2000'


def _environment(monkeypatch, hint):
    """What a decoder started by ProcManager finds in its environment."""
    monkeypatch.setenv('RTLDAVIS_RESUME', 'left over')
    mgr = R.ProcManager()
    mgr.resume_hint = hint
    mgr.startup("/bin/sh -c 'echo =$RTLDAVIS_RESUME= >&2'")
    try:
        return mgr.stderr_queue.get(True, 10).decode().strip()
    finally:
        mgr.shutdown()


def test_the_decoder_gets_the_hint_and_never_an_old_one(monkeypatch):
    assert _environment(monkeypatch, lambda: '4:17:2812') == '=4:17:2812='
    assert _environment(monkeypatch, lambda: None) == '=='


def test_a_real_driver_reads_the_last_runs_file_before_it_starts_the_decoder(tmp_path, monkeypatch):
    now = R.time.time()
    (tmp_path / 'f').write_text('%.3f 1.000 17 E403401000000000\n%.3f 2.000 40 E103401000000000\n'
                                % (now - 60, now - 50))
    hints = []
    monkeypatch.setattr(R.ProcManager, 'startup', lambda self, *a: hints.append(self.resume_hint()))
    d = R.RtldavisDriver(None, {'WEEWX_ROOT': str(tmp_path), 'StdArchive': {'archive_interval': '60'},
                                'Rtldavis': {'iss_channel': 5, 'frame_log': 'f'}})
    tr_id, channel, age_ms = hints[0].split(':')        # one transmitter: the other is not ours
    # the file rounds to a millisecond, so a fast start can read 59999
    assert (tr_id, channel) == ('4', '17') and 59_999 <= int(age_ms) < 90_000
    assert d._archive_interval == 60 and len(d._old_frames) == 2


def test_the_drivers_state_is_not_shared():
    a, b = (copy.copy(make_driver()) for _ in range(2))
    a._outbox = (*a._outbox, 1)
    assert b._outbox == ()
