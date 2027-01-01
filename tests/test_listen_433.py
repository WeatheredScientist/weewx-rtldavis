# SPDX-License-Identifier: GPL-3.0-or-later
"""ops/listen_433.sh takes the only dongle away from WeeWX: it must always give it back."""
import os
import signal
import subprocess
import time
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / 'ops' / 'listen_433.sh'

FAKE_DOCKER = r'''#!/usr/bin/env bash
echo "$*" >> "$CALLS"
case "$1" in
  image) exit "${NO_IMAGE:-0}" ;;
  inspect) echo "${RUNNING:-true}" ;;
  start) exit "${START_RC:-0}" ;;
  run)
    for a in "$@"; do case "$a" in json:/data/*) out="$LISTEN_DIR/${a#json:/data/}" ;; esac; done
    echo "RTL-SDR Blog V4 Lite Detected"
    echo "Auto Level: Estimated noise level is -16.6 dB, adjusting minimum detection level to -13.6 dB"
    echo "Auto Level: Estimated noise level is -25.3 dB, adjusting minimum detection level to -22.3 dB"
    [ -z "${TIMED:-}" ] || echo "Auto Level: Current noise level -27.0 dB, estimated noise -28.1 dB"
    echo '{"model": "Acurite-5n1", "id": 7, "snr": 9.0}' > "$out"
    echo '{"model": "Acurite-5n1", "id": 7, "snr": 11.0}' >> "$out"
    echo '{"model": "Acurite-' >> "$out"
    [ -z "${HANG:-}" ] || exec sleep 30
    exit "${RUN_RC:-0}" ;;
esac
'''


@pytest.fixture
def pi(tmp_path):
    fake = tmp_path / 'bin' / 'docker'
    fake.parent.mkdir()
    fake.write_text(FAKE_DOCKER)
    fake.chmod(0o755)
    env = dict(os.environ, PATH='%s:%s' % (fake.parent, os.environ['PATH']),
               CALLS=str(tmp_path / 'calls'), LISTEN_DIR=str(tmp_path / 'out'))

    def calls():
        p = tmp_path / 'calls'
        return [c.split()[0] for c in p.read_text().splitlines()] if p.exists() else []
    return env, calls


def _run(env, *args, **extra):
    return subprocess.run(['bash', str(SCRIPT), *args], env=dict(env, **extra),
                          capture_output=True, text=True, timeout=20)


def test_a_listen_stops_the_station_reports_and_starts_it_again(pi):
    env, calls = pi
    r = _run(env, '5', '38.6')
    assert r.returncode == 0, r.stderr
    assert calls() == ['image', 'inspect', 'kill', 'run', 'rm', 'start']
    run = [c for c in Path(env['CALLS']).read_text().splitlines() if c.startswith('run')][0]
    assert '-T 300' in run and '-g 38.6' in run and '--network none' in run
    assert 'V4 Lite found' in r.stdout
    assert 'noise: -25.3 dB' in r.stdout
    assert 'messages: 2 from 1 sensors' in r.stdout       # the torn third line is skipped
    assert 'snr 10.0 dB' in r.stdout


def test_the_timed_noise_lines_win_over_the_start_up_ones(pi):
    env, _ = pi
    assert 'noise: -28.1 dB (median of 1)' in _run(env, TIMED='1').stdout


def test_a_failed_listen_still_starts_the_station(pi):
    env, calls = pi
    r = _run(env, RUN_RC='3')
    assert r.returncode == 3
    assert calls()[-1] == 'start'


@pytest.mark.parametrize('sig', [signal.SIGTERM, signal.SIGHUP])
def test_an_interrupted_listen_starts_the_station_at_once(pi, sig):
    env, calls = pi
    p = subprocess.Popen(['bash', str(SCRIPT)], env=dict(env, HANG='1'),
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    deadline = time.monotonic() + 10
    while 'run' not in calls() and time.monotonic() < deadline:
        time.sleep(0.05)
    p.send_signal(sig)
    assert p.wait(timeout=10) == 130
    assert calls()[-2:] == ['rm', 'start']


def test_a_station_that_does_not_start_is_loud(pi):
    env, _ = pi
    r = _run(env, START_RC='1')
    assert r.returncode == 1
    assert 'docker start weewx-rtldavis' in r.stderr


@pytest.mark.parametrize('args,extra', [
    (['0'], {}), (['61'], {}), (['abc'], {}), (['5', 'max'], {}),
    ([], {'NO_IMAGE': '1'}), ([], {'RUNNING': 'false'}),
])
def test_nothing_is_stopped_when_the_listen_cannot_start(pi, args, extra):
    env, calls = pi
    r = _run(env, *args, **extra)
    assert r.returncode == 1 and 'ABORT' in r.stderr
    assert 'kill' not in calls()
