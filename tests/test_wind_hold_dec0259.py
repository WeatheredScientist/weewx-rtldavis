"""DEC-0259 (#584): a sharp rise in wind waits for the station's next stored gust (message 9)
and is dropped only if that gust is lower. A lone spike the station confirms is published and
logged, never dropped.

Real frames through genLoopPackets on a fake clock, with test_gust_support_dec0245's helpers.
Run: pytest only.
"""
import contextlib
from unittest.mock import patch

import pytest
from test_gust_support_dec0245 import (
    PERIOD, T0, TYPES, _Mgr, _driver, _frame, _gust,
)

import rtldavis as R
from rtldavis import MPH_TO_MPS


def _ec(raw, direction=64):
    return round(R.calc_wind_speed_ec(raw, direction))


def _frames(winds, start=T0, period=PERIOD):
    """One frame per item: a raw speed, or ('gust', stored raw, wind). A running payload
    keeps neighbors distinct, so nothing is suppressed as a repeat."""
    out = []
    for i, w in enumerate(winds):
        if isinstance(w, tuple):
            frame = _gust(w[1], wind=w[2])
        else:
            frame = _frame(TYPES[i % len(TYPES)], w, (0, i % 2, 0))
        out.append((start + i * period, frame))
    return out


def _run(frames, drv=None):
    """[(time, wind mph or None)] for every packet that carries wind, and the wind log lines."""
    drv = drv or _driver()
    clock, log, out = [frames[0][0]], [], []
    drv._mgr = _Mgr(frames, clock)
    with patch.object(R.time, 'time', lambda: clock[0]), \
            patch.object(R.time, 'monotonic', lambda: clock[0]), \
            patch.object(R, 'logerr', log.append), patch.object(R, 'loginf', log.append), \
            contextlib.suppress(R.weewx.WeeWxIOError):
        for p in drv.genLoopPackets():
            if 'windSpeed' in p:
                v = p['windSpeed']
                out.append((clock[0], None if v is None else round(v / MPH_TO_MPS), p))
    return out, [e for e in log if 'wind_speed' in e]


def _speeds(out):
    return [v for _, v, _ in out if v is not None]


CALM = [1] * 5 + [('gust', 2, 1)] + [1] * 5


@pytest.mark.parametrize('raw', [12, 20, 30, 40, 58, 117])
@pytest.mark.parametrize('count', [1, 2])
def test_a_reading_above_the_stations_own_gust_is_dropped(raw, count):
    """2026-10-31: 30 mph received, the station's own gust 4 (ERR-0012). Two in a row used to
    pass the step limit at any size."""
    out, log = _run(_frames(CALM + [raw] * count + [1] * 3 + [('gust', 4, 1)] + [1] * 3))
    assert max(_speeds(out)) <= 2
    assert any('rejecting implausible' in e for e in log)


def test_a_one_packet_gust_the_station_confirms_is_published_and_flagged():
    out, log = _run(_frames(CALM + [28] + [1] * 3 + [('gust', 28, 1)] + [1] * 3))
    assert _speeds(out).count(_ec(28)) == 1
    assert len(log) == 1 and 'lone spike' in log[0]


def test_the_strongest_real_gust_measured_is_published_without_a_flag():
    """2026-12-07: 6, 6, 7, 20, 12, 5, 3 mph, one packet at the peak."""
    winds = [6, 6, 7, 17, 11, 5, 3]
    out, log = _run(_frames(CALM + winds + [('gust', 17, 3)] + [3] * 3))
    assert max(_speeds(out)) == _ec(17)
    assert log == []


def test_a_held_reading_keeps_its_direction_and_is_stamped_when_cleared():
    frames = _frames(CALM + [28] + [1] * 3 + [('gust', 28, 1)])
    out, _ = _run(frames)
    held = [p for t, v, p in out if t == frames[len(CALM)][0]]
    assert held[0]['windSpeed'] is None and held[0]['windDir'] is None
    late = [p for _, v, p in out if v == _ec(28)][0]
    assert late['windDir'] == pytest.approx(9.0 + 63 * 342.0 / 253.0)
    assert late['dateTime'] == int(frames[-1][0] + 0.5)
    assert set(late) <= {'windSpeed', 'windDir', 'dateTime', 'usUnits',
                         'windSpeedRaw', 'windSpeedEc'}


def test_every_reading_of_a_sudden_onset_is_kept():
    out, log = _run(_frames(CALM + [20, 22, 21, ('gust', 22, 20), 18, 19]))
    assert [v for v in _speeds(out) if v > 5] == [_ec(w) for w in (20, 22, 21, 20, 18, 19)]
    assert log == []


def test_a_reading_already_covered_by_the_stations_gust_is_not_held():
    frames = _frames([1] * 5 + [('gust', 25, 1), 1, 1, 24, 1, 1])
    out, _ = _run(frames)
    assert (frames[8][0], _ec(24)) in [(t, v) for t, v, _ in out]


def test_no_stored_gust_for_two_minutes_publishes_it():
    out, log = _run(_frames(CALM + [28] + [1] * 60))
    when = [t for t, v, _ in out if v == _ec(28)]
    assert len(when) == 1 and 120 < when[0] - (T0 + len(CALM) * PERIOD) < 130
    assert 'lone spike' in log[0]


def test_a_station_that_sends_no_stored_gust_is_never_held():
    frames = _frames([1] * 10 + [28] + [1] * 5)
    out, _ = _run(frames)
    assert (frames[10][0], _ec(28)) in [(t, v) for t, v, _ in out]


def test_a_stored_gust_of_zero_counts_after_ten_calm_minutes():
    calm_gust = _frame(0x9, 0, (0, 0, 0))
    frames = _frames([1] * 5 + [('gust', 3, 1)] + [1] * 6 + [30, 1, 1, 1])
    for i in (8, 15):
        frames[i] = (frames[i][0], calm_gust)
    out, log = _run(frames)
    assert max(_speeds(out)) <= 1
    assert any('rejecting implausible' in e for e in log)


def test_a_station_whose_stored_gust_is_always_zero_is_never_held():
    calm_gust = _frame(0x9, 0, (0, 0, 0))
    frames = _frames([1] * 12 + [30, 1, 1, 1])
    for i in (3, 8, 15):
        frames[i] = (frames[i][0], calm_gust)
    out, _ = _run(frames)
    assert (frames[12][0], _ec(30)) in [(t, v) for t, v, _ in out]


def test_a_reading_after_missed_packets_is_not_held():
    calm = _frames(CALM)
    later = _frames([28, 1, 1, ('gust', 4, 1)], start=calm[-1][0] + 4 * PERIOD)
    out, _ = _run(calm + later)
    assert (later[0][0], _ec(28)) in [(t, v) for t, v, _ in out]


@pytest.mark.parametrize('raw, held', [(6, False), (8, True)])
def test_only_readings_of_8_mph_or_more_are_held(raw, held):
    frames = _frames(CALM + [raw, 1])
    out, _ = _run(frames)
    assert ((frames[len(CALM)][0], _ec(raw)) not in [(t, v) for t, v, _ in out]) == held


def test_sensor_qc_off_holds_nothing():
    frames = _frames(CALM + [28, 1, ('gust', 4, 1)])
    out, _ = _run(frames, _driver(sensor_qc='false'))
    assert _ec(28) in _speeds(out)


def test_a_held_reading_does_not_vouch_for_a_gust_until_it_is_confirmed():
    """The gust check (DEC-0245) still sees the confirmed reading before it judges."""
    n = int(700 / PERIOD)
    winds = [1] * n
    winds[::20] = [('gust', 2, 1)] * len(winds[::20])
    out, _ = _run(_frames(winds + [1, 30, 1, ('gust', 30, 1)]))
    assert round(out[-1][2]['windGust10'] / MPH_TO_MPS) == round(
        R.calc_wind_speed_ec(30, 72))
