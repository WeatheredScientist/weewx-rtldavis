"""DEC-0251 / #620: message 9's 10-minute gust goes through the Envoy speed correction.

Every message-1 speed is corrected by `calc_wind_speed_ec`; message 9's gust was stored raw,
so the archive's `windGust` sat ~1 mph above the ISS's own 10-minute max (dashboard S470,
1,440 rows). The gust now takes the same table. Its angle is its own: `pkt[5]`'s low nibble
is the direction it blew from, one of 16 sectors (DEC-0254, #668). Until then the driver used
`pkt[2]`, the vane's direction now, so a gust the ISS held for ten minutes changed value as
the vane moved.

weewx is not installed in CI; tests/conftest.py supplies the shared fake. Run: pytest only.
"""
import pytest

import rtldavis as R
from rtldavis import MPH_TO_MPS, RtldavisDriver


class _IssOnly:
    channels = {'iss': 1, 'anemometer': 0, 'leaf_soil': 0,
                'temp_hum_1': 0, 'temp_hum_2': 0, 'wind_channel': 1}


def _msg9(gust_raw, sector=0, angle_raw=0, speed_raw=0, index=0):
    # channel 1: pkt[1] speed, pkt[2] direction (every packet), pkt[3] the gust,
    # pkt[5] its age (high nibble) and its own direction (low nibble)
    return bytearray([0x90, speed_raw, angle_raw, gust_raw, 0, index << 4 | sector, 0, 0])


def _gust_mph(pkt):
    return RtldavisDriver.parse_raw(_IssOnly(), pkt)['wind_gust_10'] / MPH_TO_MPS


def test_mid_range_gust_gains_one_mph():
    # the bin the dashboard measured: raw 7 to 19 is +1 at almost every angle
    assert _gust_mph(_msg9(13)) == pytest.approx(14)


def test_below_the_tables_boundary_is_unchanged():
    assert _gust_mph(_msg9(5)) == pytest.approx(5)
    assert _gust_mph(_msg9(2)) == pytest.approx(2)


def test_the_angle_is_the_middle_of_the_gusts_own_sector():
    # at raw 40: 41 at sector 0 (angle 8), 42 at sector 4 (72), 46 at sector 7 (120)
    assert _gust_mph(_msg9(40, sector=0)) == pytest.approx(41)
    assert _gust_mph(_msg9(40, sector=4)) == pytest.approx(42)
    assert _gust_mph(_msg9(40, sector=7)) == pytest.approx(46)


@pytest.mark.parametrize('raw', [3, 6, 13, 19, 25, 40, 80])
@pytest.mark.parametrize('sector', range(16))
def test_the_vanes_current_direction_never_moves_the_gust(raw, sector):
    seen = {_gust_mph(_msg9(raw, sector=sector, angle_raw=a)) for a in range(256)}
    assert len(seen) == 1


def test_the_age_never_moves_the_gust():
    assert len({_gust_mph(_msg9(19, sector=7, index=i)) for i in range(10)}) == 1


# One held gust, 2026-12-07 07:12 to 07:19 ET, message 9 as received (repeats dropped).
# The gust itself came in at 07:11:42 as E4 13 BE...: 19 mph from raw 190, sector 11.
HELD_GUST = ['94049A13410B7A92', '94055B13E31B7CFE', '94017913812B74C5', '94023713033B391A',
             '94005613E35B2EEB', '94028213416B45D5', '94027B13B18BC700']


def test_a_held_gust_keeps_one_value_on_real_frames():
    # pkt[2] as the angle gave 20, 20, 22, 20, 20, 19, 21 mph for these seven (#668)
    class Iss5(_IssOnly):
        channels = dict(_IssOnly.channels, iss=5, wind_channel=5)

    frames = [bytearray.fromhex(h) for h in HELD_GUST]
    assert [round(R.calc_wind_speed_ec(f[3], f[2])) for f in frames] == [20, 20, 22, 20, 20, 19, 21]
    assert {f[5] & 0xF for f in frames} == {190 >> 4}
    got = [RtldavisDriver.parse_raw(Iss5(), f)['wind_gust_10'] / MPH_TO_MPS for f in frames]
    assert got == pytest.approx([20] * 7)
    # the same value message 1's path gives the frame that carried the gust
    assert got[0] == pytest.approx(round(R.calc_wind_speed_ec(19, 190)))


@pytest.mark.parametrize('raw', [3, 6, 7, 12, 19, 20, 25, 33, 40, 55, 80])
@pytest.mark.parametrize('sector', range(16))
def test_gust_matches_the_corrected_speed_at_its_sectors_middle(raw, sector):
    # the invariant #620 asks for: one raw value at one angle, one corrected value
    data = RtldavisDriver.parse_raw(
        _IssOnly(), _msg9(raw, sector=sector, angle_raw=sector * 16 + 8, speed_raw=raw))
    assert data['wind_gust_10'] / MPH_TO_MPS == pytest.approx(data['wind_speed_ec'])


def test_gust_is_whole_mph_like_message_1():
    mph = _gust_mph(_msg9(40, sector=6))
    assert mph == pytest.approx(round(mph))
    assert mph == pytest.approx(round(R.calc_wind_speed_ec(40, 104)))


def test_no_sensor_frame_still_silent():
    assert 'wind_gust_10' not in RtldavisDriver.parse_raw(_IssOnly(), _msg9(0))
