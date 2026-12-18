"""The lifeboat tools (docs/LIFEBOAT-RUNBOOK.md): the archive merge, the config edit, the scripts."""
import os
import sqlite3
import subprocess
import sys

import pytest

OPS = os.path.join(os.path.dirname(__file__), '..', 'ops')
sys.path.insert(0, OPS)

import lifeboat_conf  # noqa: E402
import lifeboat_merge  # noqa: E402

SCRIPTS = ['lifeboat.sh', 'lifeboat_nas.sh', 'lifeboat_marvin_root.sh']
T0 = 1797600000


def _archive(path, stamps, cols=('dateTime', 'usUnits', 'interval', 'outTemp'), units=1, last_update=None):
    conn = sqlite3.connect(path)
    conn.execute('CREATE TABLE archive (dateTime INTEGER NOT NULL UNIQUE PRIMARY KEY, %s)'
                 % ', '.join('"%s" REAL' % c for c in cols[1:]))
    for ts in stamps:
        conn.execute('INSERT INTO archive (dateTime, usUnits, "interval") VALUES (?, ?, 1)', (ts, units))
    if last_update is not None:
        conn.execute('CREATE TABLE archive_day__metadata (name CHAR(20) PRIMARY KEY, value TEXT)')
        conn.execute("INSERT INTO archive_day__metadata VALUES ('lastUpdate', ?)", (str(last_update),))
    conn.commit()
    conn.close()
    return path


def _stamps(path):
    conn = sqlite3.connect(path)
    out = [r[0] for r in conn.execute('SELECT dateTime FROM archive ORDER BY dateTime')]
    conn.close()
    return out


def _minutes(a, b):
    return [T0 + 60 * i for i in range(a, b)]


@pytest.fixture
def pair(tmp_path):
    """Prod stopped after minute 9; the lifeboat was seeded with that and recorded minutes 15-24."""
    live = _archive(str(tmp_path / 'live.sdb'), _minutes(0, 10), last_update=T0 + 540)
    boat = _archive(str(tmp_path / 'boat.sdb'), _minutes(0, 10) + _minutes(15, 25))
    return live, boat


def test_merge_adds_only_the_newer_rows(pair, tmp_path, capsys):
    live, boat = pair
    window = str(tmp_path / 'window')
    assert lifeboat_merge.main(['merge', live, boat, '--window', window]) == 0
    assert _stamps(live) == _minutes(0, 10) + _minutes(15, 25)
    assert open(window).read().split() == [str(T0 + 900), str(T0 + 1440)]
    out = capsys.readouterr().out
    assert 'rows to merge: 10' in out and 'gap before the first merged row: 360 s' in out


def test_merge_twice_is_a_no_op(pair, capsys):
    live, boat = pair
    assert lifeboat_merge.main(['merge', live, boat]) == 0
    before = _stamps(live)
    assert lifeboat_merge.main(['merge', live, boat]) == 0
    assert _stamps(live) == before
    assert 'nothing to merge' in capsys.readouterr().out


def test_dry_run_writes_nothing(pair, tmp_path):
    live, boat = pair
    window = str(tmp_path / 'window')
    assert lifeboat_merge.main(['merge', live, boat, '--dry-run', '--window', window]) == 0
    assert _stamps(live) == _minutes(0, 10)
    assert not os.path.exists(window)


def test_merge_copies_the_values(tmp_path):
    live = _archive(str(tmp_path / 'live.sdb'), _minutes(0, 2))
    boat = _archive(str(tmp_path / 'boat.sdb'), _minutes(0, 3))
    conn = sqlite3.connect(boat)
    conn.execute('UPDATE archive SET outTemp = 41.5 WHERE dateTime = ?', (T0 + 120,))
    conn.commit()
    conn.close()
    assert lifeboat_merge.main(['merge', live, boat]) == 0
    conn = sqlite3.connect(live)
    assert conn.execute('SELECT outTemp FROM archive WHERE dateTime = ?', (T0 + 120,)).fetchone()[0] == 41.5
    conn.close()


def test_column_order_may_differ_but_the_set_may_not(tmp_path, capsys):
    live = _archive(str(tmp_path / 'live.sdb'), _minutes(0, 2))
    reordered = _archive(str(tmp_path / 'r.sdb'), _minutes(0, 3), cols=('dateTime', 'interval', 'outTemp', 'usUnits'))
    assert lifeboat_merge.main(['merge', live, reordered]) == 0
    assert _stamps(live) == _minutes(0, 3)
    extra = _archive(str(tmp_path / 'x.sdb'), _minutes(0, 5), cols=('dateTime', 'usUnits', 'interval', 'outTemp', 'extra'))
    assert lifeboat_merge.main(['merge', live, extra]) == 2
    assert _stamps(live) == _minutes(0, 3)
    assert 'different columns' in capsys.readouterr().out


def test_unit_system_mismatch_is_refused(tmp_path):
    live = _archive(str(tmp_path / 'live.sdb'), _minutes(0, 2))
    metric = _archive(str(tmp_path / 'm.sdb'), _minutes(0, 4), units=16)
    conn = sqlite3.connect(metric)
    conn.execute('UPDATE archive SET usUnits = 1 WHERE dateTime < ?', (T0 + 120,))
    conn.commit()
    conn.close()
    assert lifeboat_merge.main(['merge', live, metric]) == 2
    assert _stamps(live) == _minutes(0, 2)


def test_older_rows_the_live_archive_lacks_are_refused(tmp_path, capsys):
    """Positive control for the strictly-after rule: an interleaved row must stop the merge."""
    live = _archive(str(tmp_path / 'live.sdb'), [T0, T0 + 120])
    boat = _archive(str(tmp_path / 'boat.sdb'), [T0, T0 + 60, T0 + 180])
    assert lifeboat_merge.main(['merge', live, boat]) == 3
    assert _stamps(live) == [T0, T0 + 120]
    assert '1 rows older' in capsys.readouterr().out


def test_summaries_marked_past_the_last_record_are_refused(tmp_path):
    live = _archive(str(tmp_path / 'live.sdb'), _minutes(0, 2), last_update=T0 + 600)
    boat = _archive(str(tmp_path / 'boat.sdb'), _minutes(0, 5))
    assert lifeboat_merge.main(['merge', live, boat]) == 2
    assert _stamps(live) == _minutes(0, 2)


def test_not_an_archive_is_exit_2(tmp_path):
    live = _archive(str(tmp_path / 'live.sdb'), _minutes(0, 2))
    junk = str(tmp_path / 'junk.sdb')
    with open(junk, 'w') as f:
        f.write('not a database, and long enough to have a header-sized body ' * 4)
    assert lifeboat_merge.main(['merge', live, junk]) == 2


def test_export_is_a_complete_copy(tmp_path, capsys):
    src = _archive(str(tmp_path / 'src.sdb'), _minutes(0, 7))
    dst = str(tmp_path / 'dst.sdb')
    assert lifeboat_merge.main(['export', src, dst]) == 0
    assert _stamps(dst) == _minutes(0, 7)
    assert 'exported 7 records' in capsys.readouterr().out


CONF = '''[Station]
    station_type = Rtldavis
[Rtldavis]
    # cmd = /usr/local/bin/rtldavis -gain 100
    cmd = /usr/local/bin/rtldavis -gain 372 -v -fc 0 -ppm 0
    driver = user.rtldavis
[StdRESTful]
    [[Wunderground]]
        enable = true
        password = hunter2
    [[Influx]]
        enable = true
        token = sekrit
    [[OgoxeUploader]]
        enable = true
'''


def _conf(tmp_path, text=CONF):
    p = tmp_path / 'weewx.conf'
    p.write_text(text)
    return str(p)


def test_conf_apply_touches_two_lines_only(tmp_path, capsys):
    path = _conf(tmp_path)
    assert lifeboat_conf.main(['x', 'apply', path, '496']) == 0
    after = open(path).read().split('\n')
    before = CONF.split('\n')
    changed = [(a, b) for a, b in zip(before, after) if a != b]
    assert changed == [
        ('    cmd = /usr/local/bin/rtldavis -gain 372 -v -fc 0 -ppm 0',
         '    cmd = /usr/local/bin/rtldavis -gain 496 -v -fc 0 -ppm 0'),
        ('        enable = true', '        enable = false'),
    ]
    assert after[11] == '        enable = false' and after[8] == '        enable = true'
    out = capsys.readouterr().out
    assert 'gain 372 -> 496' in out and 'hunter2' not in out and 'sekrit' not in out


def test_conf_apply_is_idempotent(tmp_path, capsys):
    path = _conf(tmp_path)
    lifeboat_conf.main(['x', 'apply', path, '496'])
    once = open(path).read()
    capsys.readouterr()
    assert lifeboat_conf.main(['x', 'apply', path, '496']) == 0
    assert open(path).read() == once
    assert 'nothing to change' in capsys.readouterr().out


def test_conf_check_changes_nothing(tmp_path, capsys):
    path = _conf(tmp_path)
    assert lifeboat_conf.main(['x', 'check', path]) == 0
    assert open(path).read() == CONF
    assert 'gain now: 372; Influx enable now: true' in capsys.readouterr().out


@pytest.mark.parametrize('bad', [
    CONF.replace('    cmd = /usr/local/bin/rtldavis -gain 372 -v -fc 0 -ppm 0\n', ''),
    CONF.replace('    [[Influx]]\n        enable = true\n', '    [[Influx]]\n'),
    CONF.replace(' -gain 372', ''),
])
def test_conf_wrong_shape_writes_nothing(tmp_path, bad):
    path = _conf(tmp_path, bad)
    assert lifeboat_conf.main(['x', 'apply', path, '496']) == 2
    assert open(path).read() == bad


def test_conf_usage_errors(tmp_path):
    path = _conf(tmp_path)
    assert lifeboat_conf.main(['x', 'apply', path]) == 2
    assert lifeboat_conf.main(['x', 'apply', path, 'loud']) == 2
    assert open(path).read() == CONF


@pytest.mark.parametrize('name', SCRIPTS)
def test_bash_syntax(name):
    subprocess.run(['bash', '-n', os.path.join(OPS, name)], check=True)


@pytest.mark.parametrize('args', [[], ['nonsense'], ['start', '--force']])
def test_wrapper_usage_error(args):
    r = subprocess.run(['bash', os.path.join(OPS, 'lifeboat.sh')] + args, capture_output=True, text=True)
    assert r.returncode == 2 and 'lifeboat.sh check' in r.stderr


def test_wrapper_start_needs_a_version():
    r = subprocess.run(['bash', os.path.join(OPS, 'lifeboat.sh'), 'start'], capture_output=True, text=True)
    assert r.returncode == 1 and 'give the release' in r.stderr


@pytest.mark.parametrize('name', ['lifeboat_nas.sh', 'lifeboat_marvin_root.sh'])
def test_root_halves_refuse_without_root(name):
    if os.getuid() == 0:
        pytest.skip('running as root')
    r = subprocess.run(['bash', os.path.join(OPS, name), 'x', 'y'], capture_output=True, text=True)
    assert r.returncode == 1 and 'run as root' in r.stderr


def test_the_rehearsal_cannot_reach_the_network():
    """The rehearsal runs beside live prod with prod's uploader credentials: it must stay offline."""
    text = open(os.path.join(OPS, 'lifeboat_nas.sh')).read()
    rehearse = text.split('\nrehearse)\n')[1].split('\n    ;;\n')[0]
    assert 'run_container "$RNAME" "$REH" no --network none' in rehearse
    start = text.split('\nstart)\n')[1].split('\n    ;;\n')[0]
    assert 'resolve_node real' in start and '--network none' not in start


# ── the review fixes (ops#553) ───────────────────────────────────────────────────────────────

def test_a_stale_window_never_survives_a_merge(pair, tmp_path):
    live, boat = pair
    window = str(tmp_path / 'window')
    with open(window, 'w') as f:
        f.write('1 2\n')
    assert lifeboat_merge.main(['merge', live, boat, '--window', window]) == 0
    assert open(window).read().split() == [str(T0 + 900), str(T0 + 1440)]
    # A second real run merges nothing, and must not leave the first run's window to be reused.
    assert lifeboat_merge.main(['merge', live, boat, '--window', window]) == 0
    assert not os.path.exists(window)


def test_a_refused_merge_leaves_no_window(tmp_path):
    live = _archive(str(tmp_path / 'live.sdb'), [T0, T0 + 120])
    boat = _archive(str(tmp_path / 'boat.sdb'), [T0, T0 + 60, T0 + 180])
    window = str(tmp_path / 'window')
    with open(window, 'w') as f:
        f.write('1 2\n')
    assert lifeboat_merge.main(['merge', live, boat, '--window', window]) == 3
    assert not os.path.exists(window)


def test_a_lifeboat_not_seeded_from_this_archive_is_refused(tmp_path, capsys):
    live = _archive(str(tmp_path / 'live.sdb'), _minutes(0, 10))
    boat = _archive(str(tmp_path / 'boat.sdb'), _minutes(15, 25))
    assert lifeboat_merge.main(['merge', live, boat]) == 2
    assert _stamps(live) == _minutes(0, 10)
    assert 'not seeded from this archive' in capsys.readouterr().out


def test_the_merge_reports_the_lifeboats_last_record(pair, capsys):
    live, boat = pair
    assert lifeboat_merge.main(['merge', live, boat, '--dry-run']) == 0
    assert '(%d)' % (T0 + 1440) in [ln for ln in capsys.readouterr().out.splitlines()
                                    if ln.startswith('lifeboat last record: ')][0]


def test_a_real_merge_holds_the_write_lock_from_its_first_check(pair, monkeypatch):
    """Another writer must be shut out before the checks, not between them and the insert."""
    live, boat = pair
    seen = []
    real = lifeboat_merge._merge

    def probe(conn, dry_run, window):
        other = sqlite3.connect(live, timeout=0)
        try:
            other.execute('BEGIN IMMEDIATE')
            seen.append('second writer got in')
            other.execute('ROLLBACK')
        except sqlite3.OperationalError:
            seen.append('locked')
        finally:
            other.close()
        return real(conn, dry_run, window)

    monkeypatch.setattr(lifeboat_merge, '_merge', probe)
    assert lifeboat_merge.main(['merge', live, boat]) == 0
    assert lifeboat_merge.main(['merge', live, boat, '--dry-run']) == 0
    assert seen == ['locked', 'second writer got in']      # the dry run takes no write lock


TYPE_CHECK = "| cut -c1 | grep -v -e '^-$' -e '^d$' | sed -n 1p"


@pytest.mark.parametrize('name', ['lifeboat_nas.sh', 'lifeboat_marvin_root.sh'])
def test_both_ends_refuse_a_kit_entry_that_is_not_a_file_or_directory(name, tmp_path):
    """Positive control for the type check both scripts run on a tar listing."""
    assert TYPE_CHECK in open(os.path.join(OPS, name)).read()
    tree = tmp_path / 'kit'
    tree.mkdir()
    (tree / 'plain.py').write_text('x = 1\n')
    tar = str(tmp_path / 'kit.tar')
    subprocess.run(['tar', '-C', str(tmp_path), '-cf', tar, 'kit'], check=True)
    cmd = 'tar -tvf "$1" ' + TYPE_CHECK
    assert subprocess.run(['bash', '-c', cmd, '_', tar], capture_output=True, text=True).stdout == ''
    os.symlink('/etc/hosts', str(tree / 'link.py'))
    subprocess.run(['tar', '-C', str(tmp_path), '-cf', tar, 'kit'], check=True)
    assert subprocess.run(['bash', '-c', cmd, '_', tar], capture_output=True, text=True).stdout == 'l\n'


def test_the_root_stage_is_pinned_before_the_cleanup_trap():
    text = open(os.path.join(OPS, 'lifeboat_marvin_root.sh')).read()
    assert text.index('[ "$STAGE" = /root/weewx-lifeboat ]') < text.index("trap 'rm -rf")


def test_the_tenant_tree_is_read_as_the_tenant():
    kit = open(os.path.join(OPS, 'lifeboat_marvin_root.sh')).read().split('\nkit)\n')[1].split('\n    ;;\n')[0]
    assert 'cp -' not in kit and 'install -m' not in kit
    assert kit.count('take "$T/') == 4 and 'as_tenant tar -C "$T"' in kit and 'only_plain "$STAGE/out"' in kit


def test_stopped_means_inactive_or_failed_and_is_checked_three_times():
    text = open(os.path.join(OPS, 'lifeboat_marvin_root.sh')).read()
    assert 'is-active' not in text and 'case "$st" in inactive|failed) return 0' in text
    merge = text.split('\nmerge)\n')[1]
    before, after = merge.split('run_merge --window', 1)
    assert before.count('need_stopped "') == 2 and 'prod_stopped' in after


def test_leave_stops_the_monitor_first_and_return_starts_it_last():
    text = open(os.path.join(OPS, 'lifeboat.sh')).read()
    leave = text.split('\nleave)\n')[1].split('\n    ;;\n')[0]
    assert leave.index('disable --now "$MONITOR"') < leave.index('disable --now "$UNIT"')
    assert 'kit --require-stopped' in leave
    back = text.split('\nreturn)\n')[1].split('\n    ;;\n')[0]
    assert back.index('enable --now "$UNIT"') < back.index('enable --now "$MONITOR"') < back.index('\n    refill\n')


def test_a_failed_refill_cannot_print_green():
    text = open(os.path.join(OPS, 'lifeboat.sh')).read()
    refill = text.split('\nrefill() {\n')[1].split('\n}\n')[0]
    assert 'RED: the InfluxDB refill failed' in refill and 'exit 1' in refill


# ── the re-check (ops#553): a failed refill must fail ────────────────────────────────────────

@pytest.fixture
def backfill(tmp_path, monkeypatch):
    """ops/backfill_container.py against a small archive, with configobj and the network faked."""
    import importlib.util
    import types

    fake = types.ModuleType('configobj')
    fake.ConfigObj = lambda path: {'StdRESTful': {'Influx': {
        'server_url': 'http://influx.invalid', 'org': 'o', 'bucket': 'b', 'token': 't'}}}
    monkeypatch.setitem(sys.modules, 'configobj', fake)
    spec = importlib.util.spec_from_file_location('backfill_container_t', os.path.join(OPS, 'backfill_container.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    db = str(tmp_path / 'weewx.sdb')
    conn = sqlite3.connect(db)
    conn.execute('CREATE TABLE archive (dateTime INTEGER PRIMARY KEY, usUnits REAL, "interval" REAL, outTemp REAL)')
    for ts in _minutes(0, 5):
        conn.execute('INSERT INTO archive VALUES (?, 1, 1, 50.0)', (ts,))
    conn.commit()
    conn.close()
    monkeypatch.setattr(mod, 'DB_PATH', db)
    monkeypatch.setattr(mod.time, 'sleep', lambda s: None)
    return mod


def _window(a, b):
    import datetime
    return ['--start', datetime.datetime.fromtimestamp(T0 + 60 * a).isoformat(),
            '--end', datetime.datetime.fromtimestamp(T0 + 60 * b).isoformat()]


def test_backfill_exits_nonzero_when_a_write_fails(backfill, monkeypatch, capsys):
    def refused(req, timeout=None):
        raise OSError('connection refused')
    monkeypatch.setattr(backfill.urllib.request, 'urlopen', refused)
    assert backfill.main(_window(0, 4)) == 1
    out = capsys.readouterr()
    assert 'Errors: 5' in out.out and 'FAILED: 5 records were not written' in out.err


def test_backfill_exits_zero_only_when_every_write_landed(backfill, monkeypatch):
    class Ok:
        status = 204
        def __enter__(self):
            return self
        def __exit__(self, *a):
            return False
    monkeypatch.setattr(backfill.urllib.request, 'urlopen', lambda req, timeout=None: Ok())
    assert backfill.main(_window(0, 4)) == 0


def test_backfill_empty_window_is_red_only_when_records_are_required(backfill):
    assert backfill.main(_window(100, 110) + ['--dry-run']) == 0
    assert backfill.main(_window(100, 110) + ['--dry-run', '--require-records']) == 1


def test_the_refill_requires_records_and_tests_the_exit_status():
    text = open(os.path.join(OPS, 'lifeboat.sh')).read()
    refill = text.split('\nrefill() {\n')[1].split('\n}\n')[0]
    assert 'if ! "${MC[@]}" exec' in refill and '--require-records $mode < ops/backfill_container.py' in refill
    assert 'sys.exit(main())' in open(os.path.join(OPS, 'backfill_container.py')).read()


def test_a_failed_leave_says_prod_is_down_and_how_to_get_back():
    text = open(os.path.join(OPS, 'lifeboat.sh')).read()
    leave = text.split('\nleave)\n')[1].split('\n    ;;\n')[0]
    assert leave.index('disable --now "$MONITOR"') < leave.index('leave_failed') < leave.index('disable --now "$UNIT"')
    assert 'call_off' in leave
    r = subprocess.run(['bash', '-c', 'MC=(true); UNIT=u.service; MONITOR=m.service; %s\nleave_failed' % (
        text.split('\n# The way back when nothing')[1].split('\nmonitor_runs()')[0].split('\n', 2)[2])],
        capture_output=True, text=True)
    assert 'PROD IS NOT RECORDING' in r.stderr
    assert r.stderr.index('enable --now u.service') < r.stderr.index('enable --now m.service')


def test_refill_cannot_print_green_with_the_monitor_off():
    text = open(os.path.join(OPS, 'lifeboat.sh')).read()
    mode = text.split('\nrefill)\n')[1].split('\n    ;;\n')[0]
    assert mode.index('if ! monitor_runs; then') < mode.index('GREEN')
