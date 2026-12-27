"""DEC-0267 and DEC-0269 (S246): the driver names the cause of a missed packet.

The rules are judged against synthetic packets in tests/test_missdiag_patch.py. Here
each rule, its edge and its place in the order are pinned, plus the log line.
"""
import re

import pytest

import rtldavis
from conftest import make_driver
from rtldavis import miss_cause, parse_miss_diag

LINE = ("20:34:45.005275 miss_diag: id=4 ch=38 noise=-38.8 floor=-38.7 usual=-11.0 slot=-38.1 "
        "burst=-36.6 at=9.2 len=0.0 short=419\n")


def cause(**changed):
    line = LINE
    for key, value in changed.items():
        line, n = re.subn(r"\b%s=\S+" % key, "%s=%s" % (key, value), line)
        assert n == 1
    return miss_cause(parse_miss_diag(line))


def test_the_line_is_read_whole():
    assert parse_miss_diag(LINE) == {
        'id': 4, 'ch': 38, 'noise': -38.8, 'floor': -38.7, 'usual': -11.0, 'slot': -38.1,
        'burst': -36.6, 'at': 9.2, 'len': 0.0, 'short': 419.0}


@pytest.mark.parametrize("line", [
    "", "miss_diag:", LINE.replace("usual=-11.0 ", ""), LINE.replace("-38.8", "x"),
    LINE.strip() + " more", "20:34:45.0 ID:4 packet missed (1), missed per freq: [0 1]"])
def test_a_foreign_or_broken_line_is_ignored(line):
    assert parse_miss_diag(line) is None


# noise is -38.8 and the usual level -11.0 throughout
@pytest.mark.parametrize("changed,name", [
    (dict(), "nothing heard"),
    (dict(burst=-34.9), "nothing heard"),
    (dict(burst=-34.7), "another device only"),
    (dict(burst=-11.0, len=5.7), "another device only"),
    (dict(slot=-11.0, burst=-10.5, len=6.7), "garbled"),
    (dict(slot=-11.0, burst=-10.5, len=7.6), "garbled"),
    (dict(slot=-11.0, burst=-10.5, len=8.1), "overlap"),
    (dict(slot=-11.0, burst=-8.0, len=6.7), "garbled"),
    (dict(slot=-11.0, burst=-7.9, len=6.7), "overlap"),
    (dict(slot=-20.9, burst=-20.5, len=6.7), "garbled"),
    (dict(slot=-21.0, burst=-20.5, len=6.7), "weak"),
    # DEC-0269: a station whose usual level is itself near the limit
    (dict(usual=-29.5, slot=-29.4, burst=-28.7, len=6.7), "weak"),
    (dict(usual=-26.0, slot=-26.0, burst=-25.5, len=6.7), "garbled"),
    # DEC-0269: interference longer than half a second lifts the noise itself
    (dict(noise=-11.6, slot=-8.7, burst=-7.7, len=0.5), "overlap"),
    (dict(noise=-32.7, slot=-32.7, burst=-32.0), "overlap"),
    (dict(noise=-32.8, slot=-32.7, burst=-32.0), "nothing heard"),
    # lost samples come before everything
    (dict(short=1343), "nothing heard"),
    (dict(short=1344), "samples lost"),
    (dict(short=807322, slot="-", burst="-", at="-", len="-"), "samples lost"),
    (dict(short=1344, noise=-11.6), "samples lost"),
    (dict(short=-5000), "nothing heard"),
    # Go could not measure it
    (dict(slot="-", burst="-", at="-", len="-"), "not measured"),
    (dict(noise="-"), "not measured"),
    (dict(floor="-"), "nothing heard"),
])
def test_each_rule_and_its_edge(changed, name):
    assert cause(**changed) == name


def test_one_info_line_per_miss_with_the_numbers(monkeypatch):
    info = []
    monkeypatch.setattr(rtldavis, "loginf", info.append)
    d = make_driver()
    d._stderr_sample_count = 20
    before = repr(d.stats)
    for line in ("20:34:45.0 ID:4 packet missed (1), missed per freq: [0 1]\n", LINE,
                 "20:34:46.0 chan_stats: id=4 usual/noise 38:-11.0/-38.7\n"):
        d._tally_stderr_line(line)
    assert info == ["Missed a packet: nothing heard (id=4 ch=38 noise=-38.8 floor=-38.7 usual=-11.0 "
                    "slot=-38.1 burst=-36.6 at=9.2 len=0.0 short=419)"]
    assert repr(d.stats) == before      # a log line only: no counter, no data field
