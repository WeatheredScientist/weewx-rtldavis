"""The bad-reading checks for any WeeWX driver: the rules alone (DEC-0272, #475).

`extensions/readingqc/reading_qc.py` without WeeWX: every case of docs/PORTABLE-QC-DESIGN.md §3
to §6 and §9, on the conftest stand-in. The unit conversions here use a small table written in
this file; tests/test_reading_qc_weewx.py repeats them, and the rest, in real WeeWX.
"""
import importlib.util
import logging
import os
import sys
import types

import pytest

import reading_qc as rq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXTENSION = os.path.join(ROOT, 'extensions', 'readingqc')
ME = 'user.reading_qc.ReadingQC'
STOCK = ['weewx.engine.StdConvert', 'weewx.engine.StdCalibrate', 'weewx.engine.StdQC',
         'weewx.wxservices.StdWXCalculate']
WRITER = 'user.loop_json_writer.LoopJsonWriter'
US, METRIC, METRICWX = 1, 16, 17


def metricwx(**changes):
    """The shipped settings in METRICWX units, worked out by hand."""
    rules = rq.Resolved(
        limits={'windGust': (0.0, 89.408), 'UV': (0.0, 20.0), 'radiation': (0.0, 1800.0)},
        steps={'outTemp': 4.0, 'outHumidity': 10.0, 'windSpeed': 20.0, 'windGust': 20.0,
               'UV': 8.0},
        rain_rate=400.0, rain_allowance=5.0,
        units={'outTemp': 'degree_C', 'windGust': 'meter_per_second'})
    for name, value in changes.items():
        setattr(rules, name, value)
    return rules


RULES = metricwx()


def feed(checker, *packets, rules=RULES):
    """Send packets through; return them as the checker left them."""
    out = []
    for packet in packets:
        packet = dict(packet, usUnits=METRICWX)
        checker.loop(packet, rules)
        out.append(packet)
    return out


def temps(checker, *readings):
    """(time, outTemp) pairs in; the outTemp left in each packet out."""
    return [p['outTemp'] for p in feed(
        checker, *[{'dateTime': t, 'outTemp': v} for t, v in readings])]


# --- §3, the step rule ----------------------------------------------------------------------

def test_a_single_false_reading_is_refused_and_the_next_good_one_passes_at_once():
    assert temps(rq.Checker(), (0, 1.0), (10, 13.8), (20, 1.1)) == [1.0, None, 1.1]


def test_a_real_change_passes_from_its_second_reading():
    assert temps(rq.Checker(), (0, 1.0), (10, 13.8), (20, 13.9), (30, 14.0)) == [
        1.0, None, 13.9, 14.0]


def test_the_same_number_again_does_not_confirm_a_refused_temperature():
    """A board repeats its last temperature every cycle until a new one arrives."""
    assert temps(rq.Checker(), (0, 1.0), (10, 13.8), (20, 13.8), (30, 13.8), (40, 1.1)) == [
        1.0, None, None, None, 1.1]


def test_the_same_number_confirms_after_120_s():
    out = temps(rq.Checker(), (0, 1.0), (10, 13.8), (60, 13.8), (129, 13.8), (130, 13.8),
                (140, 13.8))
    assert out == [1.0, None, None, None, 13.8, 13.8]


@pytest.mark.parametrize('field', ['outHumidity', 'UV'])
def test_humidity_and_uv_hold_repeats_too(field):
    step = {'outHumidity': 30.0, 'UV': 9.0}[field]
    checker = rq.Checker()
    out = feed(checker, *[{'dateTime': t, field: v} for t, v in (
        (0, 1.0), (10, 1.0 + step), (20, 1.0 + step), (30, 1.2))])
    assert [p[field] for p in out] == [1.0, None, None, 1.2]


@pytest.mark.parametrize('field', ['windSpeed', 'windGust'])
def test_wind_is_fresh_every_packet_so_the_same_number_confirms(field):
    """Keep a gust when in doubt (DEC-0259): a real jump costs one reading."""
    out = feed(rq.Checker(), *[{'dateTime': t, field: v} for t, v in (
        (0, 3.0), (10, 30.0), (20, 30.0))])
    assert [p[field] for p in out] == [3.0, None, 30.0]


def test_near_neither_is_refused_and_becomes_the_one_remembered():
    assert temps(rq.Checker(), (0, 1.0), (10, 13.8), (20, 30.0), (30, 30.5)) == [
        1.0, None, None, 30.5]


def test_after_300_s_with_nothing_accepted_the_next_reading_is_taken_as_it_is():
    out = temps(rq.Checker(), (0, 1.0), (100, 20.0), (200, 40.0), (300, 60.0), (301, 80.0),
                (311, 80.1))
    assert out == [1.0, None, None, None, 80.0, 80.1]


def test_a_first_reading_that_is_false_passes_and_costs_one_good_reading():
    """Nothing to compare it with. The good readings are back from the second."""
    assert temps(rq.Checker(), (0, 57.0), (10, 1.0), (20, 1.1), (30, 1.2)) == [
        57.0, None, 1.1, 1.2]


def test_a_clock_that_steps_back_a_little_keeps_the_check():
    assert temps(rq.Checker(), (1000, 1.0), (999, 13.8), (1009, 1.1)) == [1.0, None, 1.1]


def test_a_clock_that_steps_back_far_starts_again_and_cannot_lock():
    out = temps(rq.Checker(), (5000, 1.0), (1000, 13.8), (1010, 13.9), (1020, 1.0), (1030, 1.1))
    assert out == [1.0, 13.8, 13.9, None, 1.1]


def test_a_packet_without_the_field_changes_nothing():
    """The board's time-only packets."""
    checker = rq.Checker()
    out = feed(checker, {'dateTime': 0, 'outTemp': 1.0}, {'dateTime': 10},
               {'dateTime': 20, 'outTemp': None}, {'dateTime': 30, 'outTemp': 13.8},
               {'dateTime': 40}, {'dateTime': 50, 'outTemp': 1.1})
    assert [p.get('outTemp') for p in out] == [1.0, None, None, None, None, 1.1]
    assert 'outTemp' not in out[1] and 'outTemp' not in out[4]
    assert checker.refused == 1


def test_a_step_exactly_at_the_limit_passes():
    assert temps(rq.Checker(), (0, 1.0), (10, 5.0), (20, 9.001)) == [1.0, 5.0, None]


def test_a_field_with_no_step_setting_is_never_judged():
    out = feed(rq.Checker(), {'dateTime': 0, 'barometer': 1000.0},
               {'dateTime': 10, 'barometer': 500.0}, {'dateTime': 20, 'radiation': 0.0},
               {'dateTime': 30, 'radiation': 1500.0})
    assert out[1]['barometer'] == 500.0 and out[3]['radiation'] == 1500.0


def test_values_that_are_not_finite_numbers_are_left_alone():
    out = feed(rq.Checker(), {'dateTime': 0, 'outTemp': 1.0},
               {'dateTime': 10, 'outTemp': float('nan'), 'UV': 'high', 'windGust': True},
               {'dateTime': 20, 'outTemp': 1.1})
    assert out[1]['UV'] == 'high' and out[1]['windGust'] is True
    assert out[1]['outTemp'] != out[1]['outTemp'] and out[2]['outTemp'] == 1.1


# --- §2, limits -----------------------------------------------------------------------------

def test_a_value_outside_its_limits_is_refused_and_is_never_the_value_compared_with():
    out = feed(rq.Checker(), {'dateTime': 0, 'windGust': 5.0}, {'dateTime': 10, 'windGust': 133.0},
               {'dateTime': 20, 'windGust': 133.0}, {'dateTime': 30, 'windGust': 6.0})
    assert [p['windGust'] for p in out] == [5.0, None, None, 6.0]


def test_limits_cover_uv_and_radiation():
    out = feed(rq.Checker(), {'dateTime': 0, 'UV': 32.0, 'radiation': 2000.0},
               {'dateTime': 10, 'UV': 3.0, 'radiation': 1800.0})
    assert (out[0]['UV'], out[0]['radiation']) == (None, None)
    assert (out[1]['UV'], out[1]['radiation']) == (3.0, 1800.0)


# --- §5, rain -------------------------------------------------------------------------------

def test_rain_may_be_5_mm_plus_400_mm_an_hour_times_the_time_since_the_last_rain_value():
    checker = rq.Checker()
    out = feed(checker, {'dateTime': 0, 'rain': 0.0},
               {'dateTime': 10, 'rain': 6.11},                   # 5 + 400 * 10 / 3600 = 6.111
               {'dateTime': 20, 'rain': 6.12, 'rainRate': 99.0},
               {'dateTime': 80, 'rain': 11.66},                  # one minute: 11.67
               {'dateTime': 140, 'rain': 11.68})
    assert [p['rain'] for p in out] == [0.0, 6.11, None, 11.66, None]
    assert out[2]['rainRate'] is None


def test_the_first_rain_value_is_allowed_300_s():
    out = feed(rq.Checker(), {'dateTime': 0, 'rain': 38.3})     # 5 + 400 / 12 = 38.33
    assert out[0]['rain'] == 38.3
    out = feed(rq.Checker(), {'dateTime': 0, 'rain': 38.4})
    assert out[0]['rain'] is None


def test_a_packet_without_rain_does_not_shorten_the_time_rain_covers():
    out = feed(rq.Checker(), {'dateTime': 0, 'rain': 0.0}, {'dateTime': 50},
               {'dateTime': 60, 'rain': 11.6})
    assert out[2]['rain'] == 11.6


def test_refused_rain_still_counts_as_the_last_rain_value():
    out = feed(rq.Checker(), {'dateTime': 0, 'rain': 0.0}, {'dateTime': 10, 'rain': 20.0},
               {'dateTime': 20, 'rain': 6.2})
    assert [p['rain'] for p in out] == [0.0, None, None]


def test_rain_check_off():
    out = feed(rq.Checker(), {'dateTime': 0, 'rain': 0.0}, {'dateTime': 10, 'rain': 500.0},
               rules=metricwx(rain_rate=None))
    assert out[1]['rain'] == 500.0


# --- §6, what goes with a refused value -----------------------------------------------------

def test_what_the_station_worked_out_from_a_refused_temperature_goes_too():
    out = feed(rq.Checker(), {'dateTime': 0, 'outTemp': 1.0}, {
        'dateTime': 10, 'outTemp': 13.8, 'dewpoint': 9.0, 'heatindex': 13.8, 'windchill': 13.0,
        'humidex': 14.0, 'appTemp': 12.0, 'outHumidity': 70.0, 'barometer': 1000.0})
    assert out[1] == {
        'dateTime': 10, 'usUnits': METRICWX, 'outTemp': None, 'dewpoint': None,
        'heatindex': None, 'windchill': None, 'humidex': None, 'appTemp': None,
        'outHumidity': 70.0, 'barometer': 1000.0}


def test_only_fields_the_packet_has_are_set_to_none():
    out = feed(rq.Checker(), {'dateTime': 0, 'outHumidity': 50.0},
               {'dateTime': 10, 'outHumidity': 90.0})
    assert out[1] == {'dateTime': 10, 'usUnits': METRICWX, 'outHumidity': None}


@pytest.mark.parametrize('field', ['windSpeed', 'windGust'])
def test_all_of_the_wind_goes_with_a_refused_speed_or_gust(field):
    good = {'windSpeed': 3.0, 'windGust': 4.0, 'windDir': 180.0, 'windGustDir': 190.0,
            'windchill': 1.0, 'appTemp': 0.5, 'outTemp': 1.0}
    out = feed(rq.Checker(), dict(good, dateTime=0), dict(good, dateTime=10, **{field: 55.0}))
    assert [out[1][k] for k in ('windSpeed', 'windGust', 'windDir', 'windGustDir', 'windchill',
                                'appTemp')] == [None] * 6
    assert out[1]['outTemp'] == 1.0


def test_the_field_that_was_not_refused_keeps_its_own_last_accepted_value():
    """A false gust beside a good speed: the speed still counts for the next comparison."""
    out = feed(rq.Checker(), {'dateTime': 0, 'windSpeed': 3.0, 'windGust': 4.0},
               {'dateTime': 10, 'windSpeed': 22.0, 'windGust': 55.0},
               {'dateTime': 20, 'windSpeed': 40.0, 'windGust': 5.0})
    assert out[1]['windSpeed'] is None      # went with the gust
    assert out[2]['windSpeed'] == 40.0      # 18 from 22; from 3 it would have been refused
    assert out[2]['windGust'] == 5.0


# --- §6, the log ----------------------------------------------------------------------------

def test_one_line_when_a_run_starts_and_one_when_it_ends(caplog):
    caplog.set_level(logging.INFO, logger='reading_qc')
    temps(rq.Checker(), (0, 1.0), (10, 13.8), (20, 13.8), (30, 13.8), (40, 1.1), (50, 1.2))
    lines = [(r.levelname, r.getMessage()) for r in caplog.records]
    assert lines == [
        ('WARNING', 'ReadingQC: outTemp 13.8 degree_C refused: +12.8 from the last accepted 1, '
                    'limit 4'),
        ('INFO', 'ReadingQC: outTemp 1.1 degree_C accepted after 3 refused: they were false')]


def test_the_end_line_says_when_the_change_was_real(caplog):
    caplog.set_level(logging.INFO, logger='reading_qc')
    temps(rq.Checker(), (0, 1.0), (10, 13.8), (20, 13.9))
    assert caplog.records[-1].getMessage().endswith('after 1 refused: the change was real')


def test_a_field_with_a_limit_and_a_step_gets_one_pair_of_lines(caplog):
    """windGust passes its limit and fails its step in the same packet."""
    caplog.set_level(logging.INFO, logger='reading_qc')
    feed(rq.Checker(), {'dateTime': 0, 'windGust': 4.0}, {'dateTime': 10, 'windGust': 55.0},
         {'dateTime': 20, 'windGust': 133.0}, {'dateTime': 30, 'windGust': 5.0})
    assert [r.levelname for r in caplog.records] == ['WARNING', 'INFO']
    assert 'after 2 refused' in caplog.records[1].getMessage()


def test_a_run_ended_by_a_limit_or_the_rain_check_gives_no_reason(caplog):
    caplog.set_level(logging.INFO, logger='reading_qc')
    feed(rq.Checker(), {'dateTime': 0, 'rain': 0.0}, {'dateTime': 10, 'rain': 20.0},
         {'dateTime': 20, 'rain': 0.25})
    assert [r.getMessage() for r in caplog.records] == [
        'ReadingQC: rain 20 refused: more than 6.111 in 10 s',
        'ReadingQC: rain 0.25 accepted after 1 refused']


def test_the_log_text_is_not_the_drivers(caplog):
    """weewx_monitor.py reads the driver's 'rejecting implausible' lines."""
    caplog.set_level(logging.INFO, logger='reading_qc')
    checker = rq.Checker()
    temps(checker, (0, 1.0), (10, 13.8), (20, 1.1))
    feed(checker, {'dateTime': 30, 'rain': 0.0}, {'dateTime': 40, 'rain': 20.0})
    text = ' '.join(r.getMessage() for r in caplog.records).lower()
    assert 'refused' in text and 'rejecting' not in text and 'implausible' not in text


# --- §4, records the station made -----------------------------------------------------------

def record(end, minutes=5, **values):
    return dict(values, dateTime=end, interval=minutes, usUnits=METRICWX)


def test_a_record_gets_the_limits_and_loses_all_its_wind_with_the_gust(caplog):
    checker = rq.Checker()
    rec = record(600, windSpeed=7.0, windGust=133.0, windDir=90.0, UV=3.0, outTemp=1.0)
    checker.record(rec, RULES)
    said = [r.getMessage() for r in caplog.records]
    assert len(said) == 1 and said[0].endswith(
        ' (600): windGust 133 meter_per_second removed: outside 0 to 89.408')
    assert (rec['windSpeed'], rec['windGust'], rec['windDir']) == (None, None, None)
    assert rec['UV'] == 3.0 and rec['outTemp'] == 1.0 and checker.removed == 1


def test_a_record_may_hold_5_mm_plus_400_mm_an_hour_for_its_own_length():
    checker = rq.Checker()
    five, one = record(600, rain=38.3, rainRate=5.0), record(660, 1, rain=11.6)
    checker.record(five, RULES)
    checker.record(one, RULES)
    assert five['rain'] == 38.3 and one['rain'] == 11.6
    five, one = record(900, rain=38.4, rainRate=5.0), record(960, 1, rain=11.7)
    checker.record(five, RULES)
    checker.record(one, RULES)
    assert (five['rain'], five['rainRate'], one['rain']) == (None, None, None)


def test_no_step_check_between_records():
    checker = rq.Checker()
    first, second = record(300, outTemp=1.0, windGust=2.0), record(600, outTemp=20.0,
                                                                   windGust=40.0)
    checker.record(first, RULES)
    checker.record(second, RULES)
    assert (second['outTemp'], second['windGust']) == (20.0, 40.0)


def live_false_gust(checker, at=450, gust=55.0):
    feed(checker, {'dateTime': at - 10, 'windSpeed': 3.0, 'windGust': 4.0},
         {'dateTime': at, 'windSpeed': 3.0, 'windGust': gust},
         {'dateTime': at + 10, 'windSpeed': 3.0, 'windGust': 4.0})


def test_a_record_loses_its_wind_when_it_holds_the_gust_refused_live():
    checker = rq.Checker()
    live_false_gust(checker)
    rec = record(600, windSpeed=3.0, windGust=55.0, windDir=90.0, outTemp=1.0)
    checker.record(rec, RULES)
    assert (rec['windSpeed'], rec['windGust'], rec['windDir']) == (None, None, None)
    assert rec['outTemp'] == 1.0


def test_a_record_keeps_its_wind_when_the_station_left_the_bad_gust_out():
    checker = rq.Checker()
    live_false_gust(checker)
    rec = record(600, windSpeed=3.0, windGust=4.5, windDir=90.0)
    checker.record(rec, RULES)
    assert rec['windGust'] == 4.5 and checker.removed == 0


def test_a_false_low_wind_does_not_cost_the_record_its_wind():
    """A lowest reading cannot raise the record's highest."""
    checker = rq.Checker()
    feed(checker, {'dateTime': 400, 'windGust': 30.0}, {'dateTime': 410, 'windGust': 1.0},
         {'dateTime': 420, 'windGust': 30.5})
    rec = record(600, windSpeed=20.0, windGust=30.5)
    checker.record(rec, RULES)
    assert rec['windGust'] == 30.5


def test_only_refusals_inside_the_records_own_period_count():
    checker = rq.Checker()
    live_false_gust(checker, at=300)            # the last second of the period before
    rec = record(600, windSpeed=3.0, windGust=55.0)
    checker.record(rec, RULES)
    assert rec['windGust'] == 55.0
    earlier = record(300, windSpeed=3.0, windGust=55.0)
    checker.record(earlier, RULES)
    assert earlier['windGust'] is None


def test_an_averaged_field_always_goes_with_a_false_live_reading():
    checker = rq.Checker()
    temps(checker, (400, 1.0), (410, 13.8), (420, 13.8), (430, 1.1))
    feed(checker, {'dateTime': 440, 'UV': 3.0}, {'dateTime': 450, 'UV': 32.0})
    rec = record(600, outTemp=2.3, dewpoint=0.5, outHumidity=70.0, UV=4.0)
    checker.record(rec, RULES)
    assert (rec['outTemp'], rec['dewpoint'], rec['UV']) == (None, None, None)
    assert rec['outHumidity'] == 70.0


def test_a_change_that_proved_real_leaves_the_record_alone():
    checker = rq.Checker()
    temps(checker, (400, 1.0), (410, 13.8), (420, 13.9))
    rec = record(600, outTemp=9.0)
    checker.record(rec, RULES)
    assert rec['outTemp'] == 9.0


def test_a_refusal_still_undecided_when_the_record_arrives_keeps_the_record():
    checker = rq.Checker()
    temps(checker, (580, 1.0), (590, 13.8))
    rec = record(600, outTemp=1.4)
    checker.record(rec, RULES)
    assert rec['outTemp'] == 1.4


def test_refused_live_rain_costs_the_record_its_rain_only_if_the_record_holds_it():
    checker = rq.Checker()
    feed(checker, {'dateTime': 400, 'rain': 0.0}, {'dateTime': 410, 'rain': 20.0})
    held, left_out = record(600, rain=20.5, rainRate=3.0), record(600, rain=0.5, rainRate=3.0)
    checker.record(held, RULES)
    checker.record(left_out, RULES)
    assert (held['rain'], held['rainRate']) == (None, None)
    assert (left_out['rain'], left_out['rainRate']) == (0.5, 3.0)


def test_a_refilled_gust_far_above_its_mean_wind_is_logged_and_kept(caplog):
    caplog.set_level(logging.INFO, logger='reading_qc')
    checker = rq.Checker()
    rec = record(600, windSpeed=3.0, windGust=52.0)
    checker.record(rec, RULES)
    assert rec['windGust'] == 52.0 and checker.removed == 0
    said = [r.getMessage() for r in caplog.records]
    assert len(said) == 1 and said[0].startswith('ReadingQC: record ')
    assert said[0].endswith(' (600): windGust 52 meter_per_second is 49 above its mean wind, '
                            'with no live packets to compare: kept')


def test_a_record_with_live_packets_in_its_period_gets_no_such_line(caplog):
    caplog.set_level(logging.INFO, logger='reading_qc')
    checker = rq.Checker()
    feed(checker, {'dateTime': 450, 'windSpeed': 3.0})
    checker.record(record(600, windSpeed=3.0, windGust=52.0), RULES)
    assert not caplog.records


def test_a_record_without_a_usable_time_or_length_is_left_alone():
    checker = rq.Checker()
    for rec in ({'windGust': 133.0, 'usUnits': METRICWX},
                {'dateTime': 600, 'interval': 0, 'windGust': 133.0}):
        checker.record(rec, RULES)
        assert rec['windGust'] == 133.0


def test_refusals_are_forgotten_after_a_day():
    checker = rq.Checker()
    live_false_gust(checker)
    feed(checker, {'dateTime': 450 + rq.KEEP_S + 1})
    rec = record(600, windSpeed=3.0, windGust=55.0)
    checker.record(rec, RULES)
    assert rec['windGust'] == 55.0


# --- §7, the service and its units ----------------------------------------------------------

# A unit as (scale, offset) to a base unit of its group. Written here, not taken from WeeWX.
_UNITS = {
    'degree_C': (1.0, 0.0), 'degree_F': (5 / 9, -32 * 5 / 9),
    'meter_per_second': (1.0, 0.0), 'mile_per_hour': (0.44704, 0.0),
    'km_per_hour': (1 / 3.6, 0.0),
    'mm': (1.0, 0.0), 'cm': (10.0, 0.0), 'inch': (25.4, 0.0),
    'mm_per_hour': (1.0, 0.0), 'cm_per_hour': (10.0, 0.0), 'inch_per_hour': (25.4, 0.0),
    'percent': (1.0, 0.0), 'uv_index': (1.0, 0.0), 'watt_per_meter_squared': (1.0, 0.0),
}
_GROUPS = {'outTemp': 'group_temperature', 'outHumidity': 'group_percent',
           'windSpeed': 'group_speed', 'windGust': 'group_speed', 'UV': 'group_uv',
           'radiation': 'group_radiation', 'rain': 'group_rain', 'inTemp': 'group_temperature'}
_SYSTEMS = {
    US: {'group_temperature': 'degree_F', 'group_speed': 'mile_per_hour', 'group_rain': 'inch',
         'group_rainrate': 'inch_per_hour'},
    METRIC: {'group_temperature': 'degree_C', 'group_speed': 'km_per_hour', 'group_rain': 'cm',
             'group_rainrate': 'cm_per_hour'},
    METRICWX: {'group_temperature': 'degree_C', 'group_speed': 'meter_per_second',
               'group_rain': 'mm', 'group_rainrate': 'mm_per_hour'},
}


class _Converter:
    def __init__(self, system):
        self.targets = dict({'group_percent': 'percent', 'group_uv': 'uv_index',
                             'group_radiation': 'watt_per_meter_squared'}, **_SYSTEMS[system])

    def convert(self, value_tuple):
        value, unit, group = value_tuple
        target = self.targets[group]
        (scale, offset), (to_scale, to_offset) = _UNITS[unit], _UNITS[target]
        return ((value * scale + offset - to_offset) / to_scale, target, group)


@pytest.fixture
def service(monkeypatch):
    """Build the service on the stand-in WeeWX. Returns make(**sections) -> service."""
    units = rq.weewx.units
    monkeypatch.setattr(units, 'StdUnitConverters', {s: _Converter(s) for s in _SYSTEMS},
                        raising=False)
    monkeypatch.setattr(units, 'getUnitGroup', _GROUPS.get, raising=False)

    def bind(self, event_type, handler):
        self.__dict__.setdefault('bound', {})[event_type] = handler
    monkeypatch.setattr(rq.ReadingQC, 'bind', bind, raising=False)

    def make(services=None, station=None, **reading_qc):
        config = {'Engine': {'Services': {'process_services': services or (
            STOCK[:3] + [ME] + STOCK[3:])}}}
        if reading_qc.pop('section', True):
            config['ReadingQC'] = reading_qc
        config.update(station or {})
        return rq.ReadingQC(None, config)
    return make


def pairs(limits):
    """{field: (lowest, highest)} as a flat dict: pytest.approx takes no nested one."""
    return {'%s %d' % (field, i): v for field, pair in limits.items() for i, v in enumerate(pair)}


def loop(svc, **packet):
    svc.new_loop_packet(types.SimpleNamespace(packet=packet))
    return packet


def test_the_shipped_settings_in_each_unit_system(service):
    svc = service()
    us, metric, wx = (svc._rules({'usUnits': s}) for s in (US, METRIC, METRICWX))
    assert wx.steps == pytest.approx(RULES.steps)
    assert pairs(wx.limits) == pytest.approx(pairs(RULES.limits))
    assert (wx.rain_rate, wx.rain_allowance) == (400.0, 5.0)
    # The trap of §7: a step of 4 degree_C is 7.2 degree_F, not the temperature 39.2.
    assert us.steps == pytest.approx({'outTemp': 7.2, 'outHumidity': 10.0, 'UV': 8.0,
                                      'windSpeed': 44.738725841088, 'windGust': 44.738725841088})
    assert us.limits['windGust'] == pytest.approx((0.0, 200.0))
    assert (us.rain_rate, us.rain_allowance) == pytest.approx((400 / 25.4, 5 / 25.4))
    assert metric.steps['outTemp'] == pytest.approx(4.0)
    assert metric.steps['windGust'] == pytest.approx(72.0)
    assert metric.limits['windGust'] == pytest.approx((0.0, 321.8688))
    assert (metric.rain_rate, metric.rain_allowance) == pytest.approx((40.0, 0.5))
    assert us.units['outTemp'] == 'degree_F' and metric.units['windGust'] == 'km_per_hour'


@pytest.mark.parametrize('system,cold,false,gust,far,wet', [
    (US, 34.0, 57.0, 9.0, 116.0, 0.8), (METRIC, 1.0, 13.8, 14.0, 187.0, 2.0),
    (METRICWX, 1.0, 13.8, 4.0, 52.0, 20.0)])
def test_the_same_false_readings_are_refused_in_every_unit_system(
        service, system, cold, false, gust, far, wet):
    svc = service()
    loop(svc, dateTime=0, usUnits=system, outTemp=cold, windGust=gust, rain=0.0)
    bad = loop(svc, dateTime=10, usUnits=system, outTemp=false, windGust=far, rain=wet)
    good = loop(svc, dateTime=20, usUnits=system, outTemp=cold, windGust=gust, rain=0.0)
    assert (bad['outTemp'], bad['windGust'], bad['rain']) == (None, None, None)
    assert (good['outTemp'], good['windGust'], good['rain']) == (cold, gust, 0.0)


def test_a_step_just_inside_the_converted_limit_passes(service):
    svc = service()
    loop(svc, dateTime=0, usUnits=US, outTemp=34.0)
    assert loop(svc, dateTime=10, usUnits=US, outTemp=41.1)['outTemp'] == 41.1
    assert loop(svc, dateTime=20, usUnits=US, outTemp=48.4)['outTemp'] is None


def test_weewx_own_records_are_left_alone_and_the_stations_are_checked(service):
    svc = service()
    for origin, want in (('software', 133.0), (None, 133.0), ('hardware', None)):
        rec = record(600, windGust=133.0)
        event = types.SimpleNamespace(record=rec)
        if origin:
            event.origin = origin
        svc.new_archive_record(event)
        assert rec['windGust'] == want, origin


def test_settings_off_added_and_without_a_unit(service):
    svc = service(MaxStep={'outTemp': 'off', 'inTemp': ['3', 'degree_C'], 'UV': '2'},
                  Limits={'radiation': 'off', 'outTemp': ['-40', '50', 'degree_C']},
                  Rain={'max_rate': 'off'})
    rules = svc._rules({'usUnits': US})
    assert set(rules.steps) == {'outHumidity', 'windSpeed', 'windGust', 'UV', 'inTemp'}
    assert rules.steps['inTemp'] == pytest.approx(5.4) and rules.steps['UV'] == 2.0
    assert set(rules.limits) == {'windGust', 'UV', 'outTemp'}
    assert rules.limits['outTemp'] == pytest.approx((-40.0, 122.0))
    assert rules.rain_rate is None


def test_a_deleted_line_gives_the_default_back(service):
    svc = service(MaxStep={'UV': ['8', 'uv_index']}, section=True)
    assert set(svc._rules({'usUnits': METRICWX}).steps) == set(RULES.steps)
    bare = service(section=False)
    assert bare._rules({'usUnits': METRICWX}).steps == pytest.approx(RULES.steps)


def test_a_setting_that_cannot_be_used_is_said_once_and_the_rest_works(service, caplog):
    svc = service(MaxStep={'outTemp': ['4', 'furlong'], 'outHumidity': 'ten'},
                  Limits={'UV': ['0']})
    for _ in range(2):
        rules = svc._rules({'usUnits': US})
        loop(svc, dateTime=0, usUnits=US, outTemp=34.0)
    assert set(rules.steps) == {'windSpeed', 'windGust', 'UV'} and 'UV' not in rules.limits
    errors = [r.getMessage() for r in caplog.records if r.levelname == 'ERROR']
    assert len(errors) == 3 and all('is not usable' in e for e in errors)


@pytest.mark.parametrize('reached', ['Limits', 'MaxStep', 'Rain'])
def test_a_stop_of_weewx_is_not_taken_for_a_bad_setting(service, monkeypatch, caplog, reached):
    """weewxd stops by raising `Terminate`, a plain Exception, wherever the engine is."""
    class Terminate(Exception):
        pass

    def stopped(*args, **kwargs):
        raise Terminate()
    off = {name: {field: 'off' for field in rq.DEFAULTS[name]} for name in ('Limits', 'MaxStep')}
    off.pop(reached, None)
    svc = service(**off)
    monkeypatch.setattr(svc, '_convert', stopped)
    with pytest.raises(Terminate):
        svc._rules({'usUnits': US})
    assert not [r for r in caplog.records if r.levelname == 'ERROR']


def test_a_packet_without_usunits_is_not_checked_and_said_once(service, caplog):
    svc = service()
    for t in (0, 10):
        assert loop(svc, dateTime=t, windGust=133.0)['windGust'] == 133.0
    assert [r.levelname for r in caplog.records if 'usUnits' in r.getMessage()] == ['ERROR']


def test_enable_false_binds_nothing(service, caplog):
    caplog.set_level(logging.INFO, logger='reading_qc')
    svc = service(enable='false')
    assert 'bound' not in vars(svc)
    assert 'off (enable = false)' in caplog.records[-1].getMessage()


# --- §9, with our own driver ----------------------------------------------------------------

def _station(driver='user.rtldavis', **stanza):
    return {'Station': {'station_type': 'Rtldavis'}, 'Rtldavis': dict(stanza, driver=driver)}


@pytest.mark.parametrize('stanza', [{}, {'sensor_qc': 'true'}, {'sensor_qc': 'True'}])
def test_it_stands_down_behind_the_rtldavis_driver(service, caplog, stanza):
    caplog.set_level(logging.INFO, logger='reading_qc')
    svc = service(station=_station(**stanza))
    assert 'bound' not in vars(svc)
    lines = [r.getMessage() for r in caplog.records]
    assert len(lines) == 1 and 'doing nothing' in lines[0]


@pytest.mark.parametrize('station', [
    _station(sensor_qc='false'), _station(driver='user.uwn'), {},
    {'Station': {'station_type': 'Missing'}}])
def test_it_works_with_sensor_qc_off_and_behind_any_other_driver(service, station):
    svc = service(station=station)
    assert set(svc.bound) == {rq.weewx.NEW_LOOP_PACKET, rq.weewx.NEW_ARCHIVE_RECORD}
    loop(svc, dateTime=0, usUnits=METRICWX, outTemp=1.0)
    assert loop(svc, dateTime=10, usUnits=METRICWX, outTemp=13.8)['outTemp'] is None


# --- §8, where it runs ----------------------------------------------------------------------

@pytest.mark.parametrize('services,wrong', [
    (STOCK[:3] + [ME] + STOCK[3:] + [WRITER], None),
    ([ME, WRITER], None),
    ('weewx.engine.StdQC, %s, %s' % (ME, WRITER), None),
    (STOCK + [WRITER, ME], 'it runs after weewx.wxservices.StdWXCalculate, ' + WRITER),
    (STOCK[:2] + [ME] + STOCK[2:], 'it runs before weewx.engine.StdQC'),
    (STOCK, 'it is not in process_services'),
])
def test_the_service_says_at_start_when_it_is_in_the_wrong_place(
        service, caplog, services, wrong):
    service(services=services)
    errors = [r.getMessage() for r in caplog.records if r.levelname == 'ERROR']
    if wrong is None:
        assert not errors
    else:
        assert len(errors) == 1 and errors[0].startswith('ReadingQC: %s. ' % wrong)


@pytest.fixture(scope='module')
def installer():
    """extensions/readingqc/install.py, loaded beside a stand-in for WeeWX's installer base."""
    class ExtensionInstaller(dict):
        def __init__(self, **kwargs):
            super().__init__(kwargs)
    fakes = {'weecfg': types.ModuleType('weecfg'),
             'weecfg.extension': types.ModuleType('weecfg.extension')}
    fakes['weecfg.extension'].ExtensionInstaller = ExtensionInstaller
    saved = {name: sys.modules.get(name) for name in fakes}
    sys.modules.update(fakes)
    try:
        spec = importlib.util.spec_from_file_location(
            'readingqc_install', os.path.join(EXTENSION, 'install.py'))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        for name, old in saved.items():
            if old is None:
                del sys.modules[name]
            else:
                sys.modules[name] = old
    return module


def test_installer_and_module_agree(installer):
    assert installer.VERSION == rq.__version__
    assert installer.SERVICE == rq.SERVICE == ME
    assert installer.RUNS_AFTER == rq.RUNS_AFTER and installer.RUNS_BEFORE == rq.RUNS_BEFORE
    assert installer.loader()['config']['ReadingQC'] == dict(rq.DEFAULTS, enable='true')
    assert installer.loader()['process_services'] == ME


@pytest.mark.parametrize('before,after', [
    (STOCK + [WRITER, ME], STOCK[:3] + [ME, STOCK[3], WRITER]),         # as WeeWX appends it
    (STOCK + [ME], STOCK[:3] + [ME, STOCK[3]]),
    (STOCK[:2] + [STOCK[3], WRITER, ME], STOCK[:2] + [ME, STOCK[3], WRITER]),   # no StdQC
    ([STOCK[3], WRITER, ME], [ME, STOCK[3], WRITER]),
    (['user.other.Thing', WRITER, ME], ['user.other.Thing', ME, WRITER]),
    (['user.other.Thing', ME], ['user.other.Thing', ME]),
    ([ME] + STOCK, STOCK[:3] + [ME, STOCK[3]]),
    (STOCK[:3] + ['user.other.Thing', ME, STOCK[3]], STOCK[:3] + ['user.other.Thing', ME,
                                                                  STOCK[3]]),   # already right
])
def test_the_installer_puts_the_service_in_its_place(installer, before, after):
    assert installer.placed(before) == after
    assert rq.misplaced(after) is None
    assert installer.placed(after) == after


@pytest.mark.parametrize('dry_run', [False, True])
def test_configure_moves_it_and_says_whether_it_changed_the_file(installer, dry_run):
    said = []
    engine = types.SimpleNamespace(
        config_dict={'Engine': {'Services': {'process_services': STOCK + [WRITER, ME]}}},
        dry_run=dry_run, printer=types.SimpleNamespace(out=lambda *a, **k: said.append(a)))
    changed = installer.loader().__class__.configure(installer.loader(), engine)
    services = engine.config_dict['Engine']['Services']['process_services']
    assert changed is (not dry_run) and said
    assert services == (STOCK + [WRITER, ME] if dry_run else STOCK[:3] + [ME, STOCK[3], WRITER])
    assert installer.loader().configure(engine) is False or dry_run
