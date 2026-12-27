"""DEC-0276 (S255): the container ends on a stop signal, because tini is process 1.

The proof is scripts/stop_image.sh on a built image, run by .github/workflows/image.yml. Here only
that the pieces stay in place.
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _read(*parts):
    with open(os.path.join(ROOT, *parts)) as f:
        return f.read()


def test_tini_is_process_1_and_is_installed_in_the_stage_that_ships():
    stage = _read('Dockerfile').split('AS minimal', 1)[1]
    entry = json.loads(re.search(r'^ENTRYPOINT (\[.*\])$', stage, re.M).group(1))
    assert entry == ['/usr/bin/tini', '-s', '--', '/entrypoint.sh']
    assert re.search(r'^    tini \\$', stage, re.M)


def test_weewxd_replaces_the_shell():
    """tini passes a signal to its own child only, so that child must be weewxd."""
    assert _read('entrypoint.sh').rstrip().endswith(
        'exec /opt/weewx-venv/bin/weewxd /opt/weewx-data/weewx.conf')


def test_ci_runs_the_stop_test_on_the_built_image():
    assert 'run: scripts/stop_image.sh weewx-rtldavis:ci' in _read('.github', 'workflows', 'image.yml')
    assert os.access(os.path.join(ROOT, 'scripts', 'stop_image.sh'), os.X_OK)
