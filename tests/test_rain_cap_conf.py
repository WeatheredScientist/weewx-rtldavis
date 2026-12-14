"""ops/rain_cap_conf.py edits only the [StdQC] [[MinMax]] rain line and reverts cleanly."""
import difflib
import os
import shutil
import stat
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'ops'))
import rain_cap_conf as R  # noqa: E402

EXAMPLE = os.path.join(os.path.dirname(__file__), '..', 'weewx.conf.example')


@pytest.fixture
def conf(tmp_path):
    """The example conf with prod's old limit (0.3), mode 0600."""
    p = tmp_path / 'weewx.conf'
    shutil.copy(EXAMPLE, p)
    os.chmod(p, 0o600)
    text = p.read_text().replace('rain = 0, 0.6, inch', 'rain = 0, 0.3, inch')
    p.write_text(text)
    return p


def _run(mode, path):
    return R.main(['rain_cap_conf.py', mode, str(path)])


def test_apply_changes_only_the_rain_line(conf):
    before = conf.read_text().split('\n')
    assert _run('apply', conf) == 0
    after = conf.read_text().split('\n')
    diff = [d for d in difflib.unified_diff(before, after, lineterm='', n=0)
            if d[:1] in '+-' and d[:3] not in ('+++', '---')]
    assert diff == ['-        rain = 0, 0.3, inch', '+        rain = 0, 0.6, inch']


def test_apply_is_idempotent_and_revert_restores_bytes(conf):
    original = conf.read_bytes()
    assert _run('apply', conf) == 0
    assert _run('apply', conf) == 0
    assert conf.read_bytes() != original
    assert _run('revert', conf) == 0
    assert _run('revert', conf) == 0
    assert conf.read_bytes() == original


def test_mode_and_inode_survive(conf):
    ino = os.stat(conf).st_ino
    _run('apply', conf)
    st = os.stat(conf)
    assert st.st_ino == ino
    assert stat.S_IMODE(st.st_mode) == 0o600


def test_check_writes_nothing_and_prints_only_the_value(conf, capsys):
    original = conf.read_bytes()
    assert _run('check', conf) == 0
    assert conf.read_bytes() == original
    assert capsys.readouterr().out.strip() == 'rain limit now: 0.3'


def test_a_rain_line_in_another_section_is_ignored(tmp_path):
    p = tmp_path / 'weewx.conf'
    p.write_text('[Other]\n    [[MinMax]]\n        rain = 0, 0.3, inch\n[StdQC]\n    [[MinMax]]\n'
                 '        rainRate = 0, 16, inch_per_hour\n')
    assert _run('apply', p) == 2   # none under [StdQC] [[MinMax]]
    assert '0.3' in p.read_text()


def test_two_rain_lines_abort_with_nothing_written(tmp_path):
    p = tmp_path / 'weewx.conf'
    body = '[StdQC]\n    [[MinMax]]\n        rain = 0, 0.3, inch\n        rain = 0, 0.3, inch\n'
    p.write_text(body)
    assert _run('apply', p) == 2
    assert p.read_text() == body


def test_an_unexpected_value_is_left_alone(tmp_path):
    p = tmp_path / 'weewx.conf'
    body = '[StdQC]\n    [[MinMax]]\n        rain = 0, 1.0, inch\n'
    p.write_text(body)
    assert _run('apply', p) == 2
    assert p.read_text() == body


def test_no_trailing_newline_is_kept(tmp_path):
    p = tmp_path / 'weewx.conf'
    p.write_text('[StdQC]\n    [[MinMax]]\n        rain = 0, 0.3, inch')
    assert _run('apply', p) == 0
    assert p.read_text() == '[StdQC]\n    [[MinMax]]\n        rain = 0, 0.6, inch'


def test_usage_on_bad_args(capsys):
    assert R.main(['rain_cap_conf.py']) == 2
    assert R.main(['rain_cap_conf.py', 'bogus', 'x']) == 2
