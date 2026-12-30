"""Offline unit tests for the stall/drought self-classification (S73, relabeled S246).

S67-S73 spent seven sessions unable to tell outage classes apart after the fact. ws.5
wrote a STALL DIAGNOSIS line before the 150 s stall raise and a periodic DATA DROUGHT
line for a receiver that hops but decodes nothing. Its labels were wrong (DEC-0267): any
output before the silence was called RF, but a deaf decoder prints a hop every 149 s, so
a silence of 150 s means the samples or the process stopped. The label now comes from
Go's once-a-minute rx_stats line, through silence_label().

The helpers are pure, so these tests pin the logic without a live process.

Run:  python3 -m pytest tests/ (pytest only)
"""

import pytest

import rtldavis
from conftest import make_driver
from rtldavis import ProcManager, parse_rx_stats, silence_label  # noqa: E402

FULL = "20:35:01.1 rx_stats: samples=16128000 expected=16128412 gap_ms=4 late_ms=0 clip=0.00%\n"
NONE = "20:35:01.1 rx_stats: samples=0 expected=16128412 gap_ms=61003 late_ms=1 clip=0.00%\n"
SOME = "20:35:01.1 rx_stats: samples=8064000 expected=16128000 gap_ms=30002 late_ms=0 clip=0.00%"
LATE = "20:35:01.1 rx_stats: samples=16128000 expected=40000000 gap_ms=88000 late_ms=88200 clip=0.00%"


# ── the label ────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("line,age,words", [
    (FULL, 30, "deaf, no station heard"),
    (NONE, 30, "0% of the samples arrive: dongle or USB"),
    (SOME, 30, "50% of the samples arrive: dongle or USB"),
    (LATE, 30, "88.2 s late: decoder or host was stopped"),   # a pause also loses samples
    (FULL, 91, "91 s old: decoder or host stopped"),
])
def test_the_label_follows_rx_stats(line, age, words):
    assert words in silence_label(parse_rx_stats(line), age)


def test_a_decoder_without_the_line_is_not_given_a_cause():
    assert "built without it" in silence_label(None, 10 ** 9)


def test_no_label_says_rf_because_there_was_output():
    for line in (NONE, SOME, LATE):
        assert "RF" not in silence_label(parse_rx_stats(line), 10)


@pytest.mark.parametrize("line", [
    "", "rx_stats:", "rx_stats: samples=1 expected=2", FULL.replace("samples=", "samples=x"),
    "crc_stats: crc_fail=1 near=0 offsched=0 slots=-", FULL.strip() + " more"])
def test_a_foreign_or_broken_line_is_not_rx_stats(line):
    assert parse_rx_stats(line) is None


# ── STALL DIAGNOSIS ──────────────────────────────────────────────────────────

def test_counts_and_label_are_reported_verbatim():
    msg = ProcManager.stall_diagnosis(42, 7, "a label")
    assert "raw_stderr_lines=42" in msg and "hop_packets=7" in msg and msg.endswith("-> a label")


def test_diagnosis_never_alters_the_stall_string():
    """The monitor greps weewx.log for the literal 'rtldavis process stalled'
    (weewx_monitor.py main dispatch); the diagnosis line must not collide
    with or contain it, so counting stalls stays exact."""
    for rx, age in ((None, 0), (parse_rx_stats(FULL), 5), (parse_rx_stats(NONE), 5),
                    (parse_rx_stats(LATE), 5), (parse_rx_stats(FULL), 500)):
        for text in ("rtldavis process stalled", "rtldavis process is not running", "startup process"):
            assert text not in ProcManager.stall_diagnosis(1, 1, silence_label(rx, age))


class _Mgr:
    """A decoder that prints LINES once and is silent from then on."""
    def __init__(self, lines, clock, tail=()):
        self.lines, self.clock, self.tail = list(lines), clock, list(tail)

    def running(self):
        return True

    def get_stderr(self):
        for line in self.lines:
            yield [line]
        self.lines = []
        self.clock[0] += 10

    def drain_stderr(self, max_lines=50):
        return self.tail


def _stall(monkeypatch, lines, tail=()):
    clock, logged = [1000000], []
    monkeypatch.setattr(rtldavis.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(rtldavis, "logerr", logged.append)
    d = make_driver()
    d._stderr_sample_count, d._hotswap_path, d.tr_count = 0, None, 1
    d._mgr = _Mgr(lines, clock, tail)
    with pytest.raises(rtldavis.weewx.WeeWxIOError, match="stalled"):
        for _ in d.genLoopPackets():
            pass
    return [m for m in logged if m.startswith("STALL DIAGNOSIS")]


def test_a_stall_reads_the_age_of_the_last_report(monkeypatch):
    """The decoder printed a healthy report, then nothing for 150 s: it was stopped."""
    line, = _stall(monkeypatch, [FULL])
    assert "raw_stderr_lines=1" in line and "s old: decoder or host stopped" in line


def test_a_stall_reads_the_tail_before_it_names_the_cause(monkeypatch):
    """After a pause of the whole host the report that says so is still in the queue."""
    line, = _stall(monkeypatch, [FULL], tail=[LATE])
    assert "88.2 s late" in line


# ── DATA DROUGHT pacing ──────────────────────────────────────────────────────

def test_drought_not_due_while_data_is_fresh():
    assert not ProcManager.drought_due(now=1000, last_data_ts=800,
                                       last_logged_ts=0, threshold=300)


def test_drought_due_after_threshold():
    assert ProcManager.drought_due(now=1301, last_data_ts=1000,
                                   last_logged_ts=0, threshold=300)


def test_drought_log_is_paced_not_spammed():
    """Once logged, the next line waits a full threshold."""
    assert not ProcManager.drought_due(now=1400, last_data_ts=1000,
                                       last_logged_ts=1301, threshold=300)
    assert ProcManager.drought_due(now=1601, last_data_ts=1000,
                                   last_logged_ts=1301, threshold=300)


def test_default_threshold_is_five_minutes():
    """300s is deliberate: longer than the 150s stall watchdog (a mute child
    stalls first, so a drought line always means the child was hopping) and
    short enough to catch an episode within its first guard window."""
    assert ProcManager.DROUGHT_S == 300
