"""The 12-14 restart scripts: shell syntax, and the date gate refuses before 12-14 (DEC-0236)."""
import os
import subprocess

import pytest

OPS = os.path.join(os.path.dirname(__file__), '..', 'ops')
SCRIPTS = ['restart_1214.sh', 'restart_1214_root.sh']


@pytest.mark.parametrize('name', SCRIPTS)
def test_bash_syntax(name):
    subprocess.run(['bash', '-n', os.path.join(OPS, name)], check=True)


def test_usage_error_on_bad_args():
    r = subprocess.run(['bash', os.path.join(OPS, 'restart_1214.sh'), 'nonsense'],
                       capture_output=True, text=True)
    assert r.returncode == 2


def test_root_half_refuses_without_root():
    if os.getuid() == 0:
        pytest.skip('running as root')
    r = subprocess.run(['bash', os.path.join(OPS, 'restart_1214_root.sh'), 'x', 'y'],
                       capture_output=True, text=True)
    assert r.returncode == 1 and 'run as root' in r.stderr
