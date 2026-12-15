"""DEC-0255: `[Rtldavis] anemometer_type = vp2 | vue`.

vp2 (the default) is today's behavior: the Envoy speed table and the Pro direction formula. vue
takes raw speed and gust (Davis's console applies no correction to a Vue: wind cup setting
OTHER) and the Vue vane formula. The Vue values come from Davis's documentation and community
decoders, not from a Vue here.

weewx is not installed in CI; tests/conftest.py supplies the shared fake. Run: pytest only.
"""
import pytest

import rtldavis as R
from rtldavis import MPH_TO_MPS, RtldavisDriver

_CH = {'iss': 1, 'anemometer': 0, 'leaf_soil': 0, 'temp_hum_1': 0, 'temp_hum_2': 0,
       'wind_channel': 1}


class _Stn:
    channels = _CH

    def __init__(self, kind=None):
        if kind is not None:
            self.anemometer_type = kind


def _wind(speed, raw_dir, kind=None):
    pkt = bytearray([0x80, speed, raw_dir, 0, 0, 0, 0, 0])   # message 8 carries the wind too
    return RtldavisDriver.parse_raw(_Stn(kind), pkt)


def _gust(raw, sector, kind=None):
    pkt = bytearray([0x90, 0, 0, raw, 0, 3 << 4 | sector, 0, 0])
    return RtldavisDriver.parse_raw(_Stn(kind), pkt)['wind_gust_10'] / MPH_TO_MPS


def _pro(r):
    return 5.0 if r == 0 else 355.0 if r == 255 else 9.0 + (r - 1) * 342.0 / 253.0


@pytest.mark.parametrize('kind', [None, 'vp2'])
@pytest.mark.parametrize('speed', [3, 7, 15, 30, 60])
@pytest.mark.parametrize('raw_dir', [1, 8, 64, 117, 128, 200, 254, 255])
def test_vp2_and_unset_keep_todays_output(kind, speed, raw_dir):
    d = _wind(speed, raw_dir, kind)
    ec = round(R.calc_wind_speed_ec(speed, raw_dir))
    assert d['wind_speed_ec'] == ec
    assert d['wind_speed'] == pytest.approx(ec * MPH_TO_MPS)
    assert d['wind_dir'] == pytest.approx(_pro(raw_dir))


@pytest.mark.parametrize('kind', [None, 'vp2'])
def test_vp2_gust_is_unchanged(kind):
    assert _gust(40, 7, kind) == pytest.approx(round(R.calc_wind_speed_ec(40, 7 * 16 + 8)))


@pytest.mark.parametrize('speed', [3, 7, 15, 30, 60])
@pytest.mark.parametrize('raw_dir', [1, 64, 117, 128, 254])
def test_vue_speed_is_raw(speed, raw_dir):
    d = _wind(speed, raw_dir, 'vue')
    assert d['wind_speed_ec'] == speed
    assert d['wind_speed'] == pytest.approx(speed * MPH_TO_MPS)
    assert d['wind_speed_raw'] == speed


@pytest.mark.parametrize('raw_dir', [1, 64, 128, 192, 254, 255])
def test_vue_direction_is_the_vue_formula(raw_dir):
    assert _wind(10, raw_dir, 'vue')['wind_dir'] == pytest.approx(raw_dir * 1.40625 + 0.3)


def test_vue_direction_has_no_dead_band():
    # the Pro formula never reports inside 352..8 degrees; the Vue formula does
    assert _wind(10, 1, 'vue')['wind_dir'] < 8
    assert _wind(10, 255, 'vue')['wind_dir'] > 352


@pytest.mark.parametrize('sector', range(16))
def test_vue_gust_is_raw_at_every_sector(sector):
    assert _gust(40, sector, 'vue') == pytest.approx(40)
    assert _gust(13, sector, 'vue') == pytest.approx(13)


def test_vue_calm_gate_still_applies():
    d = _wind(2, 0, 'vue')
    assert d['wind_speed'] == 0.0 and d['wind_dir'] is None
    # raw 0 mph with direction 0 is the calm gate too, for either type
    assert _wind(0, 0, 'vue')['wind_speed'] == 0.0
    assert _wind(0, 0, 'vue')['wind_dir'] is None


def test_vue_gust_still_needs_the_wind_channel():
    class _Other(_Stn):
        channels = dict(_CH, wind_channel=2)
    pkt = bytearray([0x90, 0, 0, 40, 0, 0x30, 0, 0])
    assert 'wind_gust_10' not in RtldavisDriver.parse_raw(_Other('vue'), pkt)


def test_the_values_are_the_two_known_types():
    assert R.ANEMOMETER_TYPES == ('vp2', 'vue')


def _drv(**extra):
    from unittest.mock import patch
    cfg = {'Rtldavis': {'iss_channel': 1, 'anemometer_channel': 0, 'leaf_soil_channel': 0,
                        'temp_hum_1_channel': 0, 'temp_hum_2_channel': 0}}
    cfg['Rtldavis'].update(extra)
    with patch('rtldavis.ProcManager.startup', return_value=None):
        return RtldavisDriver(None, cfg)


@pytest.mark.parametrize('value,kind', [(None, 'vp2'), ('vp2', 'vp2'), ('Vue', 'vue'),
                                         (' VUE ', 'vue')])
def test_config_reads_the_type(value, kind):
    extra = {} if value is None else {'anemometer_type': value}
    assert _drv(**extra).anemometer_type == kind


@pytest.mark.parametrize('bad', ['pro', 'vantage', '', 'vue2'])
def test_a_bad_type_stops_the_start(bad):
    with pytest.raises(ValueError, match='anemometer_type'):
        _drv(anemometer_type=bad)


def test_vue_with_an_anemometer_channel_logs_an_error():
    from unittest.mock import patch
    with patch('rtldavis.logerr') as logerr:
        _drv(anemometer_type='vue', anemometer_channel=2)
    assert any('Anemometer Transmitter Kit' in c.args[0] for c in logerr.call_args_list)
