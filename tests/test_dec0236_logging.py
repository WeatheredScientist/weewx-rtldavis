"""DEC-0236: ops/dec0236_logging.py edits only its target lines, and its revert restores the file.

The fixture is the repo's `weewx.conf.example` (prod's layout: [Rtldavis] with debug_rtld 1 and an
inline comment, [StdArchive], [Logging] with a rotate handler and [[loggers]]). Every other line
must come out byte-for-byte unchanged, since prod's real config holds credentials and is edited
in place.
"""
import difflib
import os
import shutil
import stat
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'ops'))
import dec0236_logging as D  # noqa: E402

EXAMPLE = os.path.join(os.path.dirname(__file__), '..', 'weewx.conf.example')


@pytest.fixture
def conf(tmp_path):
    p = tmp_path / 'weewx.conf'
    shutil.copy(EXAMPLE, p)
    os.chmod(p, 0o600)
    return p


def _run(mode, path):
    return D.main(['dec0236_logging.py', mode, str(path)])


def _diff(a, b):
    return [ln for ln in difflib.unified_diff(a.splitlines(), b.splitlines(), lineterm='', n=0)
            if ln[:1] in '+-' and not ln.startswith(('+++', '---'))]


def test_prod_on_changes_only_debug_and_adds_the_logger(conf):
    before = conf.read_text()
    assert _run('prod-on', conf) == 0
    d = _diff(before, conf.read_text())
    assert d == ['-    debug_rtld = 1    # rtldavis logging: 1=inf; 2=(1)+data+chan; 3=(2)+pkt',
                 '+    debug_rtld = 2    # rtldavis logging: 1=inf; 2=(1)+data+chan; 3=(2)+pkt',
                 '+        [[[user.rtldavis]]]',
                 '+            level = DEBUG',
                 '+            handlers = rotate,',
                 '+            propagate = 0']


def test_logger_lands_directly_under_loggers(conf):
    _run('prod-on', conf)
    lines = conf.read_text().splitlines()
    i = lines.index('    [[loggers]]')
    assert lines[i + 1:i + 5] == D.LOGGER


def test_prod_off_restores_the_file_exactly(conf):
    before = conf.read_text()
    _run('prod-on', conf)
    assert _run('prod-off', conf) == 0
    assert conf.read_text() == before


def test_modes_are_idempotent(conf):
    _run('prod-on', conf)
    once = conf.read_text()
    _run('prod-on', conf)
    assert conf.read_text() == once
    _run('prod-off', conf)
    off = conf.read_text()
    _run('prod-off', conf)
    assert conf.read_text() == off


def test_nas_sets_interval_gain_debug_and_logger(conf):
    # make the example look like the image's seed: 300 s, a bare cmd
    t = conf.read_text().replace('    archive_interval = 60', '    archive_interval = 300')
    t = t.replace('    cmd = /usr/local/bin/rtldavis -gain 0 -v -fc 0 -ppm 0', '    cmd = /usr/local/bin/rtldavis')
    conf.write_text(t)
    assert _run('nas', conf) == 0
    d = _diff(t, conf.read_text())
    assert '+    archive_interval = 60' in d
    assert '+    cmd = /usr/local/bin/rtldavis -gain 372 -v -fc 0 -ppm 0' in d
    assert '+    debug_rtld = 2    # rtldavis logging: 1=inf; 2=(1)+data+chan; 3=(2)+pkt' in d
    assert '+        [[[user.rtldavis]]]' in d
    assert len([x for x in d if x.startswith('-')]) == 3


def test_edit_keeps_the_files_mode(conf):
    _run('prod-on', conf)
    assert stat.S_IMODE(os.stat(conf).st_mode) == 0o600


def test_wrong_shape_writes_nothing(conf, capsys):
    t = conf.read_text().replace('    [[loggers]]', '    [[loggerz]]')
    conf.write_text(t)
    assert _run('prod-on', conf) == 2
    assert conf.read_text() == t
    assert 'nothing written' in capsys.readouterr().out


def test_duplicate_key_writes_nothing(conf):
    t = conf.read_text().replace('    debug_rtld = 1', '    debug_rtld = 1\n    debug_rtld = 3', 1)
    conf.write_text(t)
    assert _run('prod-on', conf) == 2
    assert conf.read_text() == t


def test_output_names_only_touched_keys(conf, capsys):
    _run('prod-on', conf)
    out = capsys.readouterr().out
    assert 'debug_rtld: 1 -> 2' in out
    # nothing from other sections reaches the transcript
    assert 'api_key' not in out and 'server_url' not in out and 'YOUR_' not in out


def test_check_reads_without_writing(conf, capsys):
    before = conf.read_text()
    assert _run('check', conf) == 0
    assert conf.read_text() == before
    out = capsys.readouterr().out
    assert 'debug_rtld = 1' in out and 'logger user.rtldavis: absent' in out


def test_nas_takes_a_gain(conf):
    assert D.main(['dec0236_logging.py', 'nas', str(conf), '0']) == 0
    assert '    cmd = /usr/local/bin/rtldavis -gain 0 -v -fc 0 -ppm 0' in conf.read_text().splitlines()
    assert D.main(['dec0236_logging.py', 'nas', str(conf), '445']) == 0
    assert '    cmd = /usr/local/bin/rtldavis -gain 445 -v -fc 0 -ppm 0' in conf.read_text().splitlines()


@pytest.mark.parametrize('bad', ['371', 'x', '-1', '500'])
def test_nas_refuses_a_gain_off_the_table(conf, bad):
    before = conf.read_text()
    assert D.main(['dec0236_logging.py', 'nas', str(conf), bad]) == 2
    assert conf.read_text() == before


def test_only_nas_takes_a_gain(conf):
    before = conf.read_text()
    assert D.main(['dec0236_logging.py', 'prod-on', str(conf), '372']) == 2
    assert conf.read_text() == before
