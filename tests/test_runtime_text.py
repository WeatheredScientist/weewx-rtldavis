# SPDX-License-Identifier: GPL-3.0-or-later
"""What a user sees: no internal IDs in logged text, and a default config that fits a US station.

Decision, erratum, issue and session numbers belong in comments and docstrings, where a reader can
look them up. In a log line they mean nothing to the person reading it.
"""

import ast
import pathlib
import re

import pytest

import rtldavis

ROOT = pathlib.Path(__file__).resolve().parent.parent
INTERNAL_ID = re.compile(r'\b(?:DEC|ERR|DISC)-\d+|\bops#\d+|(?<![\w&])#\d{2,4}\b')
SHIPPED = sorted(p for pattern in ('*.py', 'extensions/*/*.py') for p in ROOT.glob(pattern))


def _internal_ids(source):
    """(line, text) for each string with an internal ID, leaving out strings that are only
    statements: docstrings, and blocks of prose used as comments."""
    tree = ast.parse(source)
    prose = {id(n.value) for n in ast.walk(tree) if isinstance(n, ast.Expr)}
    return [(n.lineno, m.group()) for n in ast.walk(tree)
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in prose
            for m in INTERNAL_ID.finditer(n.value)]


def test_the_scan_sees_an_id_in_a_log_line_and_not_in_a_comment():
    source = ('def f():\n    """DEC-0001"""\n    # DEC-0002\n'
              '    log("rain (DEC-0003)")\n    log(f"{x} (#74)")\n    log("a "\n        "b, ops#12")\n')
    assert _internal_ids(source) == [(4, 'DEC-0003'), (6, 'ops#12'), (5, '#74')]


def test_the_scan_covers_the_modules_that_log():
    names = {p.name for p in SHIPPED}
    assert {'rtldavis.py', 'dewpoint_service.py', 'loop_json_writer.py', 'pressure_service.py',
            'seed_config.py', 'influx.py', 'weewx_monitor.py', 'reading_qc.py',
            'loop_mqtt.py'} <= names


@pytest.mark.parametrize('path', SHIPPED, ids=lambda p: str(p.relative_to(ROOT)))
def test_no_internal_id_in_runtime_text(path):
    assert _internal_ids(path.read_text(encoding='utf-8')) == []


def _settings(text):
    """The `key = value` lines of the [Rtldavis] section, comments dropped."""
    section = re.search(r'^\[Rtldavis\]$(.*?)(?=^\[|\Z)', text, re.M | re.S).group(1)
    pairs = (line.split('#')[0].partition('=') for line in section.splitlines())
    return {k.strip(): v.strip() for k, eq, v in pairs if eq}


def test_the_default_config_agrees_with_the_example():
    """weectl writes default_stanza into a new weewx.conf. Upstream's named a Raspberry Pi path
    and the EU band, on which a US station receives nothing."""
    stanza = _settings(rtldavis.RtldavisConfigurationEditor().default_stanza)
    example = _settings((ROOT / 'weewx.conf.example').read_text(encoding='utf-8'))
    assert stanza['cmd'] == '/usr/local/bin/rtldavis' == example['cmd'].split()[0]
    for key in ('transceiver_frequency', 'rain_bucket_type', 'iss_channel'):
        assert stanza[key] == example[key], key
    assert (stanza['transceiver_frequency'], stanza['rain_bucket_type']) == ('US', '0')


def test_a_config_without_the_band_keeps_its_meaning():
    """An EU station that relies on the built-in values must not change band on an update."""
    assert rtldavis.RtldavisDriver.DEFAULT_FREQUENCY == 'EU'
    assert rtldavis.RtldavisDriver.DEFAULT_RAIN_BUCKET_TYPE == 1
