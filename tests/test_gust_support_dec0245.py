"""DEC-0245 (#584): message 9's 10-minute gust is nulled when the wind received over the
last 11 minutes cannot support it.

Every test drives real frames through genLoopPackets on a fake clock: decode, repeat
suppression (DEC-0135), SensorQC and the gust check together, as in production. The two
reported events use the adopter's own frames from #584.

weewx is not installed in CI; tests/conftest.py supplies the shared fake. Run: pytest only.
"""
import contextlib
import sys
from unittest.mock import patch

import pytest
import weewx

import rtldavis as R
from rtldavis import MPH_TO_MPS, RtldavisDriver

PERIOD = 2.5625                    # channel 1
SAMPLE_58 = 'A73A30303B0503AF'     # #584, November: a 58 mph sample (channel 8)
GUST_117 = '9700A575B10AEF58'      # #584, December: calm, held gust 117 mph (channel 8)
# The types a VP2 cycles through, so consecutive frames differ as they do on the air.
TYPES = (0x8, 0xE, 0x5, 0x4, 0xA, 0x2, 0x7)


def _crc(data):
    crc = 0
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021 if crc & 0x8000 else crc << 1) & 0xFFFF
    return crc


def _frame(mtype, wind=0, payload=(0, 0, 0), channel=1, direction=64):
    body = bytes([mtype << 4 | (channel - 1), wind, direction]) + bytes(payload)
    crc = _crc(body)
    return (body + bytes([crc >> 8, crc & 0xFF])).hex().upper()


class _Mgr:
    """Hands genLoopPackets one frame per pass, setting the clock to its arrival time."""

    def __init__(self, frames, clock):
        self.frames, self.clock, self.i = frames, clock, 0

    def running(self):
        return self.i < len(self.frames)

    def get_stderr(self):
        t, hexframe = self.frames[self.i]
        self.i += 1
        self.clock[0] = t
        yield ['00:00:00.000000 %s %d 0 0 0 0 msg.ID=0' % (hexframe, self.i)]

    def drain_stderr(self, _n=0):
        return []


def _driver(channel=1, **conf):
    cfg = {'iss_channel': channel, 'anemometer_channel': 0, 'leaf_soil_channel': 0,
           'temp_hum_1_channel': 0, 'temp_hum_2_channel': 0}
    cfg.update(conf)
    with patch('rtldavis.ProcManager.startup', return_value=None):
        return RtldavisDriver(None, {'Rtldavis': cfg})


def _run(drv, frames):
    """[(time, packet)] and the error lines."""
    clock, errors, out = [frames[0][0]], [], []
    drv._mgr = _Mgr(frames, clock)
    with patch.object(R.time, 'time', lambda: clock[0]), \
            patch.object(R.time, 'monotonic', lambda: clock[0]), \
            patch.object(R, 'logerr', errors.append), \
            contextlib.suppress(weewx.WeeWxIOError):      # the frames ran out
        for pkt in drv.genLoopPackets():
            out.append((clock[0], pkt))
    return out, [e for e in errors if 'wind_gust_10' in e]


def _wind(start, seconds, wind=0, channel=1, period=PERIOD):
    n = int(seconds / period)
    return [(start + i * period,
             _frame(TYPES[i % len(TYPES)], wind, (0, i % 2, 0), channel)) for i in range(n)]


def _gust(raw, sector=4, wind=0, channel=1, age=0):
    return _frame(0x9, wind, (raw, 0, age << 4 | sector), channel)


def _judge(frames, raw=None, gust=None, drv=None, wind=0, sector=4):
    """Run FRAMES, then one message 9 a period later: (windGust10 in mph or None, errors)."""
    gust = gust or _gust(raw, sector, wind)
    out, errors = _run(drv or _driver(), frames + [(frames[-1][0] + PERIOD, gust)])
    v = out[-1][1]['windGust10']
    return (None if v is None else round(v / MPH_TO_MPS, 3)), errors


T0 = 1_000_000.0
SECTOR4 = 4 * 16 + 8
FULL = 700     # seconds: more than the window


def _ec(raw, sector=4):
    return round(R.calc_wind_speed_ec(raw, sector * 16 + 8))


# --- the two reported events ------------------------------------------------------------

def test_november_58_mph_is_nulled_though_its_sample_was_received():
    """The step limit drops the 58 mph sample, so it cannot vouch for its own gust."""
    frames = _wind(T0, FULL, wind=1, channel=8, period=3.0)
    t = frames[-1][0]
    frames += [(t + 3, SAMPLE_58)] + _wind(t + 6, 30, channel=8, period=3.0)
    drv = _driver(channel=8)
    frames.append((frames[-1][0] + 3, _gust(58, 3, channel=8)))
    out, errors = _run(drv, frames)
    spike = [p for ts, p in out if ts == t + 3][0]
    assert spike['windSpeed'] is None
    assert out[-1][1]['windGust10'] is None
    assert out[-1][1]['windSpeed'] == 0          # only the gust goes, not the frame
    assert len(errors) == 1 and 'rejecting implausible' in errors[0]


def test_december_117_mph_is_nulled_for_as_long_as_it_is_held():
    frames = _wind(T0, FULL, wind=2, channel=8, period=3.0)
    for minute in range(10):
        t = frames[-1][0] + 3
        held = GUST_117 if minute == 0 else _gust(117, 10, channel=8, age=minute)
        frames += [(t, held)] + _wind(t + 3, 57, channel=8, period=3.0)
    out, errors = _run(_driver(channel=8), frames)
    held = [p['windGust10'] for _, p in out if 'windGust10' in p]
    assert held == [None] * 10 and len(errors) == 10


def test_a_calm_station_whose_frames_repeat_is_still_judged():
    """The driver drops a repeated reading before QC (DEC-0135); its wind still counts."""
    same = _frame(0x8)
    frames = [(T0 + i * PERIOD, same) for i in range(int(FULL / PERIOD))]
    out, _ = _run(_driver(), list(frames))
    assert len(out) == 1                                   # the repeats were dropped
    assert _judge(frames, 117)[0] is None


# --- real gusts pass ---------------------------------------------------------------------

def test_the_largest_real_difference_measured_passes():
    """15 mph against 11 received (2026-12-07), +4."""
    assert (_ec(14), _ec(10)) == (15, 11)
    assert _judge(_wind(T0, FULL, wind=10), 14, wind=10) == (15, [])


@pytest.mark.parametrize('wind,passes,fails', [
    (0, 9, 10),      # the 10 mph floor: 10 against 0 passes, 11 does not
    (12, 24, 25),    # 13 received, half the gust: 26 passes, 27 does not
])
def test_the_threshold_boundary(wind, passes, fails):
    strongest = _ec(wind)
    assert _ec(passes) - strongest == max(10, _ec(passes) / 2)
    assert _judge(_wind(T0, FULL, wind=wind), passes, wind=wind) == (_ec(passes), [])
    assert _judge(_wind(T0, FULL, wind=wind), fails, wind=wind)[0] is None


def test_a_single_received_sample_supports_the_gust_until_it_leaves_the_window():
    def judge(age):
        calm = _wind(T0, 1500)
        i = len(calm) - int(age / PERIOD)
        calm[i] = (calm[i][0], _frame(0x8, 30))
        return _judge(calm, 30)[0]
    assert judge(640) == _ec(30)
    assert judge(690) is None


# --- every doubt passes the gust ---------------------------------------------------------

def test_a_cold_window_is_not_judged():
    assert _judge(_wind(T0, 590), 117)[0] == _ec(117)
    assert _judge(_wind(T0, 610), 117)[0] is None


def test_the_first_frame_of_all_is_not_judged():
    out, errors = _run(_driver(), [(T0, _gust(117))])
    assert out[0][1]['windGust10'] is not None and errors == []


def test_a_rebuilt_driver_starts_cold():
    """weewxd's retry builds a new driver in the same process."""
    frames = _wind(T0, FULL)
    first = _driver()
    assert _judge(frames, 117, drv=first)[0] is None
    again = _driver()
    assert again._sensor_qc.gust_support is not first._sensor_qc.gust_support
    assert _judge(_wind(frames[-1][0] + 60, 60), 117, drv=again)[0] == _ec(117)


def test_low_coverage_is_not_judged():
    frames = _wind(T0, FULL)
    lost = [f for i, f in enumerate(frames) if i % 8]          # 87.5%, no hole over 6 s
    assert _judge(lost, 117)[0] == _ec(117)
    lost = [f for i, f in enumerate(frames) if i % 12]         # 91.7%
    assert _judge(lost, 117)[0] is None


def _with_gap(gap, after):
    """Calm, a hole of GAP seconds, then AFTER seconds of calm."""
    before = _wind(T0, FULL)
    return before + _wind(before[-1][0] + gap, after)


def test_a_front_hidden_in_a_16_second_gap_is_not_judged():
    """The 2026-07-04 front rose from 3 to 24 mph within a minute; coverage alone (about
    98% here) would let the check null a real gust whose samples fell in the hole."""
    assert _judge(_with_gap(16, 30), 24)[0] == _ec(24)
    assert _judge(_with_gap(14, 30), 24)[0] is None


def test_a_gap_stops_the_judgment_only_while_it_is_in_the_window():
    assert _judge(_with_gap(16, 640), 24)[0] == _ec(24)
    assert _judge(_with_gap(16, 680), 24)[0] is None


def test_a_gap_just_before_the_gust_counts():
    """A message 9 whose own wind was rejected must not hide the hole before it."""
    frames = _wind(T0, FULL)
    out, _ = _run(_driver(), frames + [(frames[-1][0] + 16, _gust(24, wind=60))])
    assert out[-1][1]['windSpeed'] is None                     # 0 to 60 trips the step limit
    assert out[-1][1]['windGust10'] is not None


# --- Vue, config, log --------------------------------------------------------------------

def test_a_vue_is_judged_on_raw_values():
    """10 raw mph over calm sits on the floor and passes; vp2 corrects the same frame to 11
    and nulls it. Sector 7 is where the table adds most."""
    assert _ec(10, 7) == 12
    frames = _wind(T0, FULL)
    assert _judge(frames, 10, sector=7, drv=_driver(anemometer_type='vue'))[0] == 10
    assert _judge(frames, 10, sector=7)[0] is None
    assert _judge(frames, 11, sector=7, drv=_driver(anemometer_type='vue'))[0] is None


def test_the_margin_is_configurable_in_meters_per_second():
    drv = _driver(qc_wind_gust_10_margin='20')
    assert _judge(_wind(T0, FULL), 30, drv=drv)[0] == _ec(30)


def test_sensor_qc_false_turns_the_check_off():
    assert _judge(_wind(T0, FULL), 117, drv=_driver(sensor_qc='false'))[0] == _ec(117)


@pytest.mark.parametrize('channel,anemometer,period', [(1, 0, 2.5625), (5, 0, 2.8125),
                                                       (8, 0, 3.0), (1, 2, 2.625)])
def test_the_frame_period_follows_the_wind_channel(channel, anemometer, period):
    drv = _driver(channel=channel, anemometer_channel=anemometer)
    assert drv._sensor_qc.gust_support.period == period


def test_the_log_line_is_not_a_rain_alert(monkeypatch):
    monkeypatch.setattr(sys, 'argv', [sys.argv[0], '--test-alert'])   # no PID guard on import
    import weewx_monitor
    _, errors = _judge(_wind(T0, FULL), 117)
    line = '2026-12-21 12:00:00,000 user.rtldavis ERROR ' + errors[0]
    assert 'wind_gust_10: rejecting implausible value' in line and 'DEC-0245' in line
    assert weewx_monitor.parse_rain_glitch(line) is None
