"""DEC-0251 / #620: message 9's 10-minute gust goes through the Envoy speed correction.

Every message-1 speed is corrected by `calc_wind_speed_ec`; message 9's gust was stored raw,
so the archive's `windGust` sat ~1 mph above the ISS's own 10-minute max (dashboard S470,
1,440 rows). The gust now takes the same table, with the packet's current raw direction
(`pkt[2]`) as the angle, since message 9 carries none of its own.

weewx is not installed in CI; tests/conftest.py supplies the shared fake. Run: pytest only.
"""
import pytest

import rtldavis as R
from rtldavis import MPH_TO_MPS, RtldavisDriver


class _IssOnly:
    channels = {'iss': 1, 'anemometer': 0, 'leaf_soil': 0,
                'temp_hum_1': 0, 'temp_hum_2': 0, 'wind_channel': 1}


def _msg9(gust_raw, angle_raw=0, speed_raw=0):
    # channel 1: pkt[1] speed, pkt[2] direction (every packet), pkt[3] the gust
    return bytearray([0x90, speed_raw, angle_raw, gust_raw, 0, 0, 0, 0])


def _gust_mph(pkt):
    return RtldavisDriver.parse_raw(_IssOnly(), pkt)['wind_gust_10'] / MPH_TO_MPS


def test_mid_range_gust_gains_one_mph():
    # the bin the dashboard measured: raw 7 to 19 is +1 at almost every angle
    assert _gust_mph(_msg9(13)) == pytest.approx(14)


def test_below_the_tables_boundary_is_unchanged():
    assert _gust_mph(_msg9(5)) == pytest.approx(5)
    assert _gust_mph(_msg9(2)) == pytest.approx(2)


def test_the_angle_comes_from_pkt2():
    # at raw 40 the table differs by angle: 41 at 0, 42 at 64, 39 at 128
    assert _gust_mph(_msg9(40, angle_raw=0)) == pytest.approx(41)
    assert _gust_mph(_msg9(40, angle_raw=64)) == pytest.approx(42)
    assert _gust_mph(_msg9(40, angle_raw=128)) == pytest.approx(39)


@pytest.mark.parametrize('raw', [3, 6, 7, 12, 19, 20, 25, 33, 40, 55, 80])
@pytest.mark.parametrize('angle', [1, 32, 64, 100, 128, 160, 200, 254])
def test_gust_matches_the_corrected_speed_for_the_same_raw_bytes(raw, angle):
    # the invariant #620 asks for: one raw value, one corrected value, either field
    data = RtldavisDriver.parse_raw(_IssOnly(), _msg9(raw, angle_raw=angle, speed_raw=raw))
    assert data['wind_gust_10'] / MPH_TO_MPS == pytest.approx(data['wind_speed_ec'])


def test_gust_is_whole_mph_like_message_1():
    mph = _gust_mph(_msg9(40, angle_raw=100))
    assert mph == pytest.approx(round(mph))
    assert mph == pytest.approx(round(R.calc_wind_speed_ec(40, 100)))


def test_no_sensor_frame_still_silent():
    assert 'wind_gust_10' not in RtldavisDriver.parse_raw(_IssOnly(), _msg9(0))
