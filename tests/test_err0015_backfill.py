"""ops/err0015_backfill.py: the 12-07 outage backfill (#646). No marvin, no InfluxDB."""
import json
import os
import sqlite3
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'ops'))
import err0015_backfill as m  # noqa: E402

ROWS = m.load_rows()
FIRST, LAST = ROWS[0]['dateTime'], ROWS[-1]['dateTime']
SOD = m.day_start(FIRST)


def make_db(path):
    db = sqlite3.connect(path)
    cols = ', '.join('%s REAL' % c for c in ROWS[0] if c != 'dateTime')
    db.execute('CREATE TABLE archive (dateTime INTEGER PRIMARY KEY, %s, barometer REAL)' % cols)
    for ts in (FIRST - 60, LAST + 60):
        db.execute('INSERT INTO archive (dateTime, usUnits, interval, rain, outTemp, barometer) '
                   'VALUES (?, 1, 1, 0.01, 56.4, 29.7)', (ts,))
    db.commit()
    return db


def test_rows_are_the_35_missing_minutes():
    assert [r['dateTime'] for r in ROWS] == list(range(FIRST, LAST + 1, 60))
    assert len(ROWS) == 35
    assert sum(r['rain'] for r in ROWS) == pytest.approx(0.11)
    assert all(r['usUnits'] == 1 and r['interval'] == 1 for r in ROWS)


def test_rows_carry_nothing_the_second_receiver_could_not_know():
    left_out = {'barometer', 'pressure', 'altimeter', 'inTemp', 'windGust10', 'ET',
                'maxSolarRad', 'cloudbase', 'rxCheckPercent'}
    assert not left_out & set(ROWS[0])
    assert set(ROWS[0]) - {'dateTime', 'usUnits', 'interval'} == set(m.FIELDS)


def test_night_floors_are_zeroed_as_prod_does():
    assert {r['radiation'] for r in ROWS} <= {0.0, None}
    assert {r['UV'] for r in ROWS} <= {0.0, None}
    assert m.calibrate({'radiation': 12.0, 'UV': 0.5}) == {'radiation': 12.0, 'UV': 0.5}


def test_day_start_gives_midnight_to_the_day_before():
    assert m.day_start(SOD) == SOD - 86400
    assert m.day_start(SOD + 60) == SOD
    # the uploader's dayRain has already reset on the midnight record
    assert m.total({SOD + 86400: 0.0, SOD + 86400 - 60: 0.01}, SOD + 86400, None) == 0


def test_totals_rise_only_where_the_gap_rain_is_in_the_window():
    rain = {FIRST - 60: 0.01}
    stored = {t: {'hourRain_in': m.total(rain, t, 3600), 'rain24_in': m.total(rain, t, 86400),
                  'dayRain_in': m.total(rain, t, None)}
              for t in (LAST + 60, LAST + 7200, SOD + 86400 + 60)}
    got = m.total_changes(ROWS, rain, stored, False)
    assert got[LAST + 60]['dayRain_in'] == pytest.approx(0.12)
    assert set(got[LAST + 7200]) == {'rain24_in', 'dayRain_in'}      # past the hour
    assert SOD + 86400 + 60 not in got or set(got[SOD + 86400 + 60]) == {'rain24_in'}
    for t, f in got.items():
        stored[t].update(f)
    assert m.total_changes(ROWS, rain, stored, False) == {}          # safe to re-run
    back = m.total_changes(ROWS, rain, stored, True)
    assert back[LAST + 60]['dayRain_in'] == pytest.approx(0.01)


def test_an_unexpected_total_stops_the_run():
    with pytest.raises(SystemExit, match='ABORT'):
        m.total_changes(ROWS, {}, {LAST + 60: {'dayRain_in': 9.0}}, False)


def test_new_points_carry_totals_and_flag():
    pts = m.new_points(ROWS, {FIRST - 60: 0.01})
    assert pts[LAST]['dayRain_in'] == pytest.approx(0.12)
    assert pts[LAST][m.QC_FIELD] == 1.0
    assert 'barometer_inHg' not in pts[LAST]


def test_parse_points_refuses_another_series():
    head = '#datatype,x\n,result,table,_time,_value,_field,binding\n'
    row = ',,0,2026-12-07T05:30:00Z,56.4,outTemp_F,%s\n'
    assert m.parse_points(head + row % 'archive') == {FIRST: {'outTemp_F': 56.4}}
    with pytest.raises(SystemExit):
        m.parse_points(head + row % 'loop')


def test_row_state_is_safe_to_re_run_and_refuses_a_stranger(tmp_path):
    db = make_db(tmp_path / 'a.sdb')
    absent, present = m.row_state(db, ROWS)
    assert (len(absent), len(present)) == (35, 0)
    r = ROWS[0]
    db.execute('INSERT INTO archive (%s) VALUES (%s)' % (','.join(r), ','.join('?' * len(r))), list(r.values()))
    assert len(m.row_state(db, ROWS)[1]) == 1
    db.execute('UPDATE archive SET barometer = 30 WHERE dateTime = ?', (FIRST,))
    with pytest.raises(SystemExit, match='different row'):
        m.row_state(db, ROWS)


def test_archive_rain_leaves_out_the_backfilled_minutes(tmp_path, capsys):
    make_db(tmp_path / 'a.sdb').close()
    assert m.main(['archive', 'rain', '--db', str(tmp_path / 'a.sdb')]) == 0
    assert [t for t, _ in json.loads(capsys.readouterr().out)] == [FIRST - 60, LAST + 60]


def test_dry_run_writes_nothing(tmp_path):
    make_db(tmp_path / 'a.sdb').close()
    before = (tmp_path / 'a.sdb').read_bytes()
    assert m.main(['archive', '--db', str(tmp_path / 'a.sdb'), '--out-dir', str(tmp_path / 'o')]) == 0
    assert (tmp_path / 'a.sdb').read_bytes() == before
    assert not (tmp_path / 'o').exists()


def test_revert_removes_the_rows_and_restores_the_day(tmp_path):
    db = make_db(tmp_path / 'a.sdb')
    db.execute('CREATE TABLE archive_day__metadata (name TEXT, value TEXT)')
    db.execute('CREATE TABLE archive_day_rain (dateTime INTEGER, sum REAL)')
    db.execute('INSERT INTO archive_day_rain VALUES (?, 0.19)', (SOD,))
    db.commit()
    db.isolation_level = None
    saved = str(tmp_path / 'day.json')
    m.save_day(db, SOD, saved)
    db.execute('UPDATE archive_day_rain SET sum = 0.3')
    m.save_day(db, SOD, saved)                         # the first copy is never replaced
    r = ROWS[0]
    db.execute('INSERT INTO archive (%s) VALUES (%s)' % (','.join(r), ','.join('?' * len(r))), list(r.values()))
    m.remove_records(db, ROWS, saved)
    assert len(m.row_state(db, ROWS)[0]) == 35
    assert db.execute('SELECT sum FROM archive_day_rain').fetchone()[0] == 0.19


def test_a_half_filled_window_stops_the_run(tmp_path):
    db = make_db(tmp_path / 'a.sdb')
    r = ROWS[0]
    db.execute('INSERT INTO archive (%s) VALUES (%s)' % (','.join(r), ','.join('?' * len(r))), list(r.values()))
    db.commit()
    db.close()
    with pytest.raises(SystemExit, match='only part'):
        m.main(['archive', '--db', str(tmp_path / 'a.sdb'), '--apply'])



class FakeInflux:
    """Stands in for every marvinctl call influx_main makes."""

    def __init__(self, points):
        self.points = points
        self.saved = None

    def run(self, argv, stdin=None):
        if 'write' in argv:
            for text in stdin.strip().split('\n'):
                _, fields, ts = text.split(' ')
                self.points.setdefault(int(ts), {}).update(
                    {k: float(v) for k, v in (f.split('=') for f in fields.split(','))})
        elif 'sh' in argv:
            assert 'influx delete' in stdin
            for ts in [t for t in self.points if FIRST <= t <= LAST]:
                del self.points[ts]
        elif 'tee' in argv:
            self.saved = stdin
        return ''

    def query(self, start, stop, fields=()):
        out = {t: {k: v for k, v in f.items() if not fields or k in fields}
               for t, f in self.points.items() if start <= t < stop}
        return {t: f for t, f in out.items() if f}


def test_influx_apply_rerun_and_revert(monkeypatch, capsys):
    rain = {FIRST - 60: 0.01}
    later = {'dayRain_in': 0.01, 'rain24_in': 0.01, 'hourRain_in': 0.01, 'outTemp_F': 57.8}
    fake = FakeInflux({LAST + 60: dict(later)})
    monkeypatch.setattr(m, 'run', fake.run)
    monkeypatch.setattr(m, 'query', fake.query)
    monkeypatch.setattr(m.subprocess, 'run', lambda *a, **k: type('P', (), {'returncode': 1})())

    m.influx_main(False, False, rain)
    assert fake.points == {LAST + 60: later}                       # dry run writes nothing

    m.influx_main(True, False, rain)
    assert len([t for t in fake.points if t <= LAST]) == 35
    assert fake.points[LAST + 60]['dayRain_in'] == pytest.approx(0.12)
    assert fake.points[LAST + 60]['outTemp_F'] == 57.8
    assert '%d,dayRain_in,0.01' % (LAST + 60) in fake.saved
    m.influx_main(True, False, rain)                               # safe to re-run
    assert 'to write 0; later points whose running totals change 0' in capsys.readouterr().out

    m.influx_main(True, True, rain)
    assert fake.points == {LAST + 60: later}
