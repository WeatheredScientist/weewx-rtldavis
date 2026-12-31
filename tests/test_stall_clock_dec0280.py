"""DEC-0280 (S259): setting the host's clock is not radio silence.

A Raspberry Pi has no battery-backed clock. It starts with the time of its last shutdown and
jumps forward when a time server answers. On 2026-12-30 the test Pi jumped 3 min 30 s while
packets were arriving; the driver took it for 150 s of silence, and weewxd waited 60 s and
started again. The driver's waits are now measured on the monotonic clock, which nobody sets.
"""
import queue

import pytest

import rtldavis as R


class Host:
    """The two clocks. `pass_time` moves both; `set_clock` moves only the wall clock."""

    def __init__(self):
        self.wall, self.mono = 1_800_000_000.0, 20.0        # 20 s after a boot

    def pass_time(self, seconds):
        self.wall += seconds
        self.mono += seconds

    def set_clock(self, seconds):
        self.wall += seconds


@pytest.fixture
def host(monkeypatch):
    h = Host()
    monkeypatch.setattr(R.time, 'time', lambda: h.wall)
    monkeypatch.setattr(R.time, 'monotonic', lambda: h.mono)
    return h


@pytest.fixture
def logged(monkeypatch):
    lines = []
    monkeypatch.setattr(R, 'loginf', lines.append)
    monkeypatch.setattr(R, 'logerr', lines.append)
    return lines


class Mgr:
    """A decoder whose passes are scripted: (seconds, clock step, does a packet arrive)."""

    def __init__(self, host, passes):
        self.host, self.passes = host, list(passes)

    def running(self):
        return bool(self.passes)

    def get_stderr(self):
        seconds, step, self.heard = self.passes.pop(0)
        self.host.pass_time(seconds)
        self.host.set_clock(step)
        return iter([[]]) if self.heard else iter(())

    def drain_stderr(self, max_lines=50):
        return []


def run(monkeypatch, host, passes):
    """Run the real loop to its end and return the text of the error that ended it. A hop packet
    is enough to mark the decoder alive."""
    d = R.RtldavisDriver.__new__(R.RtldavisDriver)
    d._mgr, d.tr_count, d.stats = Mgr(host, passes), 1, {'activeTrIds': [1]}
    d._stderr_sample_count, d._hotswap_path = 0, None
    monkeypatch.setattr(R.RtldavisDriver, '_cache_pending_freq_fields', lambda self, data: None)
    monkeypatch.setattr(R.PacketFactory, 'create', lambda _self, lines: (
        [{'dateTime': int(host.wall), 'usUnits': 16}] if d._mgr.heard else []))
    with pytest.raises(R.weewx.WeeWxIOError) as end:
        for _ in d.genLoopPackets():
            pass
    return str(end.value)


def test_the_pi_gets_its_time_while_packets_arrive(monkeypatch, host, logged):
    """2026-12-30: heard, then a step of 210 s, then heard again."""
    passes = [(10, 0, True), (10, 210, False), (10, 0, True), (10, 0, True)]
    assert 'stalled' not in run(monkeypatch, host, passes)
    assert not [line for line in logged if 'STALL' in line or 'DROUGHT' in line]


def test_the_clock_is_set_before_the_first_packet(monkeypatch, host, logged):
    """A longer time without power: the step alone is past the 240 s of a start."""
    passes = [(10, 86400, False), (10, 0, False), (10, 0, True)]
    assert 'stalled' not in run(monkeypatch, host, passes)
    assert not [line for line in logged if 'STALL' in line or 'DROUGHT' in line]


def test_real_silence_still_stalls_when_the_clock_goes_back(monkeypatch, host, logged):
    """On the wall clock an hour's step back hid the silence for more than an hour."""
    passes = [(10, 0, True), (10, -3600, False)] + [(10, 0, False)] * 20
    assert 'stalled' in run(monkeypatch, host, passes)
    assert host.mono - 30 <= R.STALL_TIMEOUT_S + 20         # last packet at 30 s


def test_real_silence_stalls_on_time_with_no_step(monkeypatch, host, logged):
    """Positive control: the same silence without a step ends the same way."""
    passes = [(10, 0, True)] + [(10, 0, False)] * 21
    assert 'stalled' in run(monkeypatch, host, passes)


def test_one_read_of_the_decoder_keeps_its_ten_seconds(host):
    """A step back made one read wait for the decoder until the old time came round again, and
    the loop checks for silence only between reads."""
    waits = []

    class Quiet:
        def get(self, block, timeout):
            waits.append(timeout)
            host.pass_time(4)
            if len(waits) == 1:
                host.set_clock(-3600)
            raise queue.Empty

    mgr = R.ProcManager.__new__(R.ProcManager)
    mgr.stderr_queue, mgr.running = Quiet(), lambda: len(waits) < 20
    list(mgr.get_stderr())
    assert waits == [10, 6, 2]


def test_the_age_of_the_decoders_own_report_ignores_a_step(monkeypatch, host):
    d = R.RtldavisDriver.__new__(R.RtldavisDriver)
    monkeypatch.setattr(R, 'parse_rx_stats', lambda line: {
        'late_ms': 0, 'samples': 100, 'expected': 100})
    d._note_rx_stats('rx_stats')
    host.pass_time(5)
    host.set_clock(86400)
    assert d._silence_label(R.time.monotonic()) == 'samples arrive in full: deaf, no station heard'
    host.pass_time(200)
    host.set_clock(-86400)
    assert d._silence_label(R.time.monotonic()).startswith('last rx_stats line is 205 s old')
