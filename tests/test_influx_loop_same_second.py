"""With `binding = loop`, loop packets that share a second are all kept (DEC-0259 follow-up).

A wind reading the driver held is published as its own packet, stamped with the same second as
the packet that cleared it. InfluxDB overwrites a field written twice at one time in one
series, so the second packet's windSpeed replaced the confirmed gust. Archive points must not
change at all.

Run: pytest only.
"""
import pytest
from test_influx_lease_dir_ignored import influx
from test_wind_hold_dec0259 import CALM, _ec, _frames, _run

from rtldavis import MPH_TO_MPS

NS = 1000000000
OPTIONS = {'server_url': 'http://x', 'org': 'o', 'bucket': 'b', 'token': 't',
           'augment_record': False, 'append_units_label': False}


def _store(packets, binding='loop', **options):
    """What InfluxDB keeps: {(series, field, time ns): value}, a later write winning."""
    thread = influx.InfluxThread(None, **{**OPTIONS, **options})
    kept = {}
    for p in packets:
        body, _ = thread.get_post_body({'binding': binding, **p})
        for line in body.split('\n'):
            series, fields, when = line.split(' ')
            for f in fields.split(','):
                name, value = f.split('=')
                kept[series, name, int(when)] = float(value)
    return kept


def _wind(kept, name='windSpeed'):
    return [round(v / MPH_TO_MPS) for (_, n, _), v in kept.items() if n == name]


@pytest.mark.parametrize('gusts', [[28], [20, 22, 21]])
def test_every_late_gust_survives_the_packet_that_follows_it(gusts):
    """Real driver output, from one held reading and from three cleared together."""
    out, _ = _run(_frames(CALM + gusts + [('gust', max(gusts), 1)] + [1] * 3))
    kept = _wind(_store(p for _, _, p in out))
    assert sorted(v for v in kept if v > 5) == sorted(_ec(g) for g in gusts)
    assert len(kept) == sum(v is not None for _, v, _ in out)


def test_multi_line_points_are_kept_too():
    packets = [{'dateTime': 100, 'usUnits': 17, 'windSpeed': w} for w in (12.0, 13.0, 1.0)]
    kept = _store(packets, line_format='multi-line')
    assert sorted(v for (_, n, _), v in kept.items() if n == 'value') == [1.0, 12.0, 13.0]


def test_only_packets_that_share_a_second_move_and_by_a_nanosecond():
    packets = [{'dateTime': t, 'usUnits': 17, 'windSpeed': 1.0} for t in (100, 100, 100, 103, 106)]
    assert [when for _, _, when in _store(packets)] == [
        100 * NS, 100 * NS + 1, 100 * NS + 2, 103 * NS, 106 * NS]


def test_archive_points_keep_the_record_time_even_beside_loop_packets():
    thread = influx.InfluxThread(None, **OPTIONS)
    record = {'dateTime': 120, 'usUnits': 17, 'windSpeed': 1.0}
    bodies = [thread.get_post_body({'binding': b, **record})[0]
              for b in ('loop', 'archive', 'archive', 'loop')]
    assert [int(b.split(' ')[-1]) for b in bodies] == [
        120 * NS, 120 * NS, 120 * NS, 120 * NS + 1]
