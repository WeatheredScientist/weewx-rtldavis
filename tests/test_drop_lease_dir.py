"""DEC-0242 owner step (S217): ops/drop_lease_dir.sh removes `lease_dir` from a config, in place.

The shipped script runs here against fixture configs (fake values only), so the tests exercise
the text the owner sends to marvin. Needs only `sh` and `awk`.
"""
import os
import subprocess

SCRIPT = os.path.join(os.path.dirname(__file__), '..', 'ops', 'drop_lease_dir.sh')

INFLUX = """[StdRESTful]
    [[Influx]]
        enable = true
        org = x
        lease_dir = /nas-lease
        token = YOUR_TOKEN
    [[Other]]
        enable = false
"""


def _setup(tmp_path, text, name='fixture.conf'):
    data = tmp_path / 'weewx-data'
    (data / 'conf-archive').mkdir(parents=True)
    f = data / name
    f.write_text(text)
    f.chmod(0o600)
    return f


def _run(*files):
    return subprocess.run(['sh', SCRIPT, *map(str, files)], capture_output=True, text=True)


def test_removes_exactly_the_one_line_and_keeps_mode_inode_and_backup(tmp_path):
    f = _setup(tmp_path, INFLUX)
    inode = f.stat().st_ino
    r = _run(f)
    assert r.returncode == 0, r.stdout
    assert f.read_text() == INFLUX.replace('        lease_dir = /nas-lease\n', '')
    assert f.stat().st_ino == inode and (f.stat().st_mode & 0o777) == 0o600
    backups = list((tmp_path / 'weewx-data' / 'conf-archive').glob('fixture.conf.*.pre-lease-dir'))
    assert len(backups) == 1 and backups[0].read_text() == INFLUX
    assert (backups[0].stat().st_mode & 0o777) == 0o600
    assert 'YOUR_TOKEN' not in r.stdout          # no value ever printed
    assert 'enable org token' in r.stdout              # key names are
    assert 'lease_dir lines=0' in r.stdout


def test_rerun_is_a_no_op(tmp_path):
    f = _setup(tmp_path, INFLUX)
    assert _run(f).returncode == 0
    once = f.read_text()
    r = _run(f)
    assert r.returncode == 0 and 'already absent' in r.stdout
    assert f.read_text() == once
    assert len(list((tmp_path / 'weewx-data' / 'conf-archive').iterdir())) == 1   # no second backup


def test_two_files_one_run(tmp_path):
    a = _setup(tmp_path, INFLUX)
    b = tmp_path / 'weewx.conf.rx-baseline'
    b.write_text(INFLUX)
    b.chmod(0o600)
    r = _run(a, b)
    assert r.returncode == 0, r.stdout
    assert 'lease_dir' not in a.read_text() and 'lease_dir' not in b.read_text()


def test_a_match_outside_influx_aborts_and_writes_nothing(tmp_path):
    text = INFLUX.replace('        lease_dir = /nas-lease\n', '') + '    [[Other]]\n        lease_dir = /x\n'
    f = _setup(tmp_path, text)
    r = _run(f)
    assert r.returncode == 1 and 'ABORT' in r.stdout
    assert f.read_text() == text
    assert not list((tmp_path / 'weewx-data' / 'conf-archive').iterdir())


def test_two_matches_abort(tmp_path):
    text = INFLUX.replace('        token', '        lease_dir = /again\n        token')
    f = _setup(tmp_path, text)
    r = _run(f)
    assert r.returncode == 1 and f.read_text() == text


def test_missing_file_fails_and_a_later_file_still_runs(tmp_path):
    f = _setup(tmp_path, INFLUX)
    r = _run(tmp_path / 'nope.conf', f)
    assert r.returncode == 1 and 'MISSING' in r.stdout
    assert 'lease_dir' not in f.read_text()
