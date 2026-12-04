"""ERR-0013 backfill (ops/err0013_gust10_backfill.py): the rule, and a safe re-run.

The script imports the driver's own `calc_wind_speed_ec`; tests/conftest.py supplies the
shared weewx fake. Run: pytest only.
"""
import importlib.util
import os
import sqlite3
import types

import pytest

import rtldavis as R

_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location(
    'err0013_backfill', os.path.join(_HERE, '..', 'ops', 'err0013_gust10_backfill.py'))
assert _spec is not None and _spec.loader is not None
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)

T0 = M.START_TS


def row(i, g10=None, gust=None, gustdir=None, winddir=None):
    return M.Row(T0 + 60 * i, g10, gust, gustdir, winddir)


def deg_for(raw_angle):
    # the inverse of raw_angle(): a degree value that maps back to this raw byte
    return 9.0 + (raw_angle - 1) * 342.0 / 253.0


def test_uses_the_drivers_function_and_probes_pass():
    assert M.calc_wind_speed_ec is R.calc_wind_speed_ec
    M.self_check()


def test_raw_angle_round_trips_the_drivers_formula():
    for a in (1, 10, 64, 100, 127):
        assert M.raw_angle(deg_for(a)) == a
    assert M.raw_angle(deg_for(200)) == 256 - 200       # folded like the table's own fold


def test_angle_comes_from_the_strongest_gust_in_the_window():
    # raw 13 mph: +1 at angle 20, +3 at angle 116 (the table's south corner)
    rows = [row(0, gust=9, gustdir=deg_for(116)), row(1, gust=4, gustdir=deg_for(20)),
            row(2, g10=13, gust=3, gustdir=deg_for(20), winddir=deg_for(20))]
    p = M.build_plan(rows)[0]
    assert p.source == 'gustdir' and p.raw == 13
    assert p.target == M._ec(13, 116) and p.target == 16


def test_falls_back_to_winddir_then_to_the_modal_offset():
    p = M.build_plan([row(0, g10=13, winddir=deg_for(20))])[0]
    assert (p.source, p.target) == ('winddir', 14)
    p = M.build_plan([row(0, g10=13)])[0]
    assert (p.source, p.target) == ('modal', 14)
    p = M.build_plan([row(0, g10=2)])[0]                 # under the table's floor: unchanged
    assert p.target == 2 and p.spread == 0


def test_a_gust_older_than_ten_records_is_out_of_the_window():
    rows = [row(0, gust=9, gustdir=deg_for(116))] + [row(i) for i in range(1, 10)] + [
        row(10, g10=13, winddir=deg_for(20))]
    assert M.build_plan(rows)[0].source == 'winddir'


def test_rows_from_the_v250_start_on_are_left_alone():
    rows = [row(0, g10=13, winddir=deg_for(20)), M.Row(M.CUTOFF_TS, 13.0, None, None, None)]
    assert [p.ts for p in M.build_plan(rows)] == [T0]


def test_a_value_that_is_not_a_whole_mph_is_refused():
    with pytest.raises(SystemExit, match='not a whole mph'):
        M.build_plan([row(0, g10=13.4)])


def test_originals_beat_the_current_value():
    rows = [row(0, g10=14.0, winddir=deg_for(20))]       # already corrected by an earlier run
    assert M.build_plan(rows, {T0: 13})[0].target == 14
    assert M.build_plan(rows, {T0: 13})[0].raw == 13


def test_error_bound_is_the_table_spread_around_the_angle():
    assert M.spread_at(13, 20) == 0
    assert M.spread_at(13, 110) >= 1
    assert M.spread_at(13, None) >= 2


# ── an end-to-end run on a scratch archive and a fake InfluxDB ───────────────

class FakeInflux:
    def __init__(self, conf):
        self.points = FakeInflux.store

    store: dict = {}

    def read_gust10(self):
        return dict(self.points), {'binding'}

    def write(self, lines):
        for ln in lines:
            head, fields, ns = ln.rsplit(' ', 2)
            assert head == 'record,binding=archive'
            self.points[int(ns) // 10**9] = float(fields.split(',')[0].split('=')[1])
            assert fields.endswith(',windGust10_ec_qc=1')   # a float, and a name no earlier write used


@pytest.fixture
def world(tmp_path, monkeypatch):
    db = str(tmp_path / 'weewx.sdb')
    con = sqlite3.connect(db)
    con.execute('CREATE TABLE archive (dateTime INTEGER PRIMARY KEY, usUnits INTEGER, windGust10 REAL, '
                'windGust REAL, windGustDir REAL, windDir REAL)')
    con.execute('CREATE TABLE archive_day_windGust10 (dateTime INTEGER PRIMARY KEY, min REAL, max REAL)')
    ang = deg_for(116)
    data = [(T0, 1, 13.0, 9.0, ang, ang), (T0 + 60, 1, 7.0, 3.0, ang, ang), (T0 + 120, 1, 2.0, 1.0, None, None),
            (T0 + 180, 1, None, 1.0, None, None), (M.CUTOFF_TS + 60, 1, 13.0, 1.0, None, None)]
    con.executemany('INSERT INTO archive VALUES (?,?,?,?,?,?)', data)
    con.commit()
    con.close()
    FakeInflux.store = {T0: 13.0, T0 + 60: 7.0, T0 + 120: 2.0}
    monkeypatch.setattr(M, 'Influx', FakeInflux)

    def fake_rebuild(cmd, **kw):                 # stands in for weectl: fill the day table from the archive
        c = sqlite3.connect(db)
        c.execute('DELETE FROM archive_day_windGust10')
        for d in {M.local_day(t) for (t,) in c.execute('SELECT dateTime FROM archive')}:
            lo, hi = M.day_start(d), M.day_start(d) + 86400
            mx = c.execute('SELECT MAX(windGust10) FROM archive WHERE dateTime > ? AND dateTime <= ?',
                           (lo, hi)).fetchone()[0]
            if mx is not None:
                c.execute('INSERT INTO archive_day_windGust10 VALUES (?,?,?)', (lo, 0.0, mx))
        c.commit()
        c.close()
        return types.SimpleNamespace(returncode=0, stdout='Processed ok', stderr='')

    monkeypatch.setattr(M.subprocess, 'run', fake_rebuild)
    args = ['--db', db, '--conf', 'unused', '--out-dir', str(tmp_path / 'snap')]
    return db, args, tmp_path


def values(db):
    c = sqlite3.connect(db)
    out = dict(c.execute('SELECT dateTime, windGust10 FROM archive'))
    c.close()
    return out


def test_dry_run_writes_nothing(world, capsys):
    db, args, tmp = world
    before = values(db)
    assert M.main(args) == 0
    assert values(db) == before and not (tmp / 'snap').exists()
    assert FakeInflux.store == {T0: 13.0, T0 + 60: 7.0, T0 + 120: 2.0}
    assert 'DRY RUN: nothing written' in capsys.readouterr().out


def test_apply_corrects_both_stores_and_a_rerun_changes_nothing(world, capsys):
    db, args, tmp = world
    assert M.main(args + ['--apply']) == 0
    now = values(db)
    assert now[T0] == 16.0 and now[T0 + 60] == 9.0 and now[T0 + 120] == 2.0   # south corner: +3, +2, floor
    assert now[M.CUTOFF_TS + 60] == 13.0                                       # after the start: untouched
    assert FakeInflux.store[T0] == 16.0 and FakeInflux.store[T0 + 120] == 2.0
    assert (tmp / 'snap' / 'weewx.sdb.pre-err0013').exists()
    first = dict(now)
    assert M.main(args + ['--apply']) == 0                                    # re-run: the offset is not added twice
    assert values(db) == first
    assert 'RESULT: PASS' in capsys.readouterr().out


def test_a_half_done_run_finishes_without_adding_twice(world):
    db, args, _ = world
    assert M.main(args + ['--apply']) == 0
    c = sqlite3.connect(db)
    c.execute('UPDATE archive SET windGust10 = 13.0 WHERE dateTime = ?', (T0,))   # one cell as if never written
    c.commit()
    c.close()
    assert M.main(args + ['--apply']) == 0
    assert values(db)[T0] == 16.0


def test_a_cell_that_is_neither_original_nor_target_stops_the_run_and_rolls_back(world):
    db, args, _ = world
    assert M.main(args + ['--apply']) == 0
    c = sqlite3.connect(db)
    c.execute('UPDATE archive SET windGust10 = 99.0 WHERE dateTime = ?', (T0 + 60,))
    c.execute('UPDATE archive SET windGust10 = 13.0 WHERE dateTime = ?', (T0,))
    c.commit()
    c.close()
    with pytest.raises(SystemExit, match='neither the original'):
        M.main(args + ['--apply'])
    assert values(db)[T0] == 13.0                                            # the earlier UPDATE rolled back


def test_influx_value_matching_neither_stops_before_any_write(world):
    db, args, tmp = world
    FakeInflux.store[T0] = 40.0
    before = values(db)
    with pytest.raises(SystemExit, match='differ from both'):
        M.main(args + ['--apply'])
    assert values(db) == before and not (tmp / 'snap').exists()


def test_revert_restores_the_originals(world):
    db, args, _ = world
    orig = values(db)
    assert M.main(args + ['--apply']) == 0
    assert M.main(args + ['--apply', '--revert']) == 0
    assert values(db) == orig
    assert FakeInflux.store[T0] == 13.0


def test_apply_without_influx_is_refused(world):
    _, args, _ = world
    with pytest.raises(SystemExit, match='both stores'):
        M.main(args + ['--apply', '--no-influx'])


def test_write_only_token_applies_without_reading_influx(world, monkeypatch):
    db, args, _ = world

    def refuse(self):
        raise SystemExit('FATAL: InfluxDB /api/v2/query answered 404')

    monkeypatch.setattr(FakeInflux, 'read_gust10', refuse)
    with pytest.raises(SystemExit, match='404'):
        M.main(args + ['--apply'])
    assert M.main(args + ['--apply', '--influx-write-only']) == 0
    assert values(db)[T0] == 16.0 and FakeInflux.store[T0] == 16.0


def test_float_noise_in_a_stored_cell_still_matches(world):
    db, args, _ = world
    c = sqlite3.connect(db)
    c.execute('UPDATE archive SET windGust10 = 13.000000000000002 WHERE dateTime = ?', (T0,))   # unit-conversion residue
    c.commit()
    c.close()
    assert M.main(args + ['--apply']) == 0
    assert values(db)[T0] == 16.0


def test_a_rebuild_in_the_wrong_zone_fails_the_readback(world, monkeypatch, capsys):
    db, args, _ = world
    seen = {}

    def utc_rebuild(cmd, **kw):                  # what weectl did in a container with no TZ
        seen['tz'] = kw['env']['TZ']
        c = sqlite3.connect(db)
        c.execute('INSERT INTO archive_day_windGust10 VALUES (?,?,?)', (M.day_start(M.local_day(T0)) - 4 * 3600, 0.0, 16.0))
        c.commit()
        c.close()
        return types.SimpleNamespace(returncode=0, stdout='', stderr='')

    monkeypatch.setattr(M.subprocess, 'run', utc_rebuild)
    assert M.main(args + ['--apply']) == 1
    assert seen['tz'] == 'America/New_York'
    assert 'RESULT: FAIL' in capsys.readouterr().out
