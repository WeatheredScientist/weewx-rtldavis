"""DEC-0258: librtlsdr's `cb transfer status:` line ends the decoder.

When the dongle's sample stream dies, librtlsdr prints that line and the Go decoder stays alive and
silent. The driver must end it at once, so the loss is a counted decoder exit (DEC-0237) and not a
150 s stall filed as RF. These run a real child process (a shell stub) under the real ProcManager
and genLoopPackets.
"""
import shlex
import time

import pytest

import rtldavis
from test_hotswap_control import _loop_driver, _run

LOST = "cb transfer status: 5, canceling..."
HOP = "10:00:00.000000 Hop: {ChannelIdx:1 ChannelFreq:902419338 FreqError:0 Transmitter:0}"


def _stub(line):
    """A decoder that prints one line and then hangs, as Go does on a dead stream. It ends by
    itself after 8 s, past the 5 s the tests allow, so a regression fails instead of hanging."""
    return "/bin/sh -c %s" % shlex.quote("echo %s >&2; exec sleep 8" % shlex.quote(line))


@pytest.fixture
def mgr(monkeypatch):
    def _no_pidof(*_a, **_k):
        raise OSError("no pidof in tests")
    monkeypatch.setattr(rtldavis, "check_output", _no_pidof)
    m = rtldavis.ProcManager()
    yield m
    if m._process is not None:
        m.shutdown()


@pytest.fixture
def errors(monkeypatch):
    seen = []
    monkeypatch.setattr(rtldavis, "logerr", seen.append)
    return seen


def _driver(mgr):
    d = _loop_driver([time.time()], step=0, alive_passes=0, swap_on_pass=None)
    d._mgr = mgr
    return d


def test_the_line_is_a_counted_exit_within_seconds(mgr, errors, monkeypatch):
    monkeypatch.delenv("RTLDAVIS_EXIT_AFTER", raising=False)
    mgr.startup(_stub(LOST))
    began = time.monotonic()
    with pytest.raises(rtldavis.weewx.WeeWxIOError, match="is not running"):
        _run(_driver(mgr))
    assert time.monotonic() - began < 5
    assert rtldavis._decoder_exits == 1
    assert any("sample stream ended (USB, not RF)" in m and LOST in m for m in errors)


def test_the_third_loss_in_a_row_is_fatal(errors, monkeypatch, mgr):
    monkeypatch.delenv("RTLDAVIS_EXIT_AFTER", raising=False)
    for want in (rtldavis.weewx.WeeWxIOError, rtldavis.weewx.WeeWxIOError,
                 rtldavis.RtldavisDecoderFatal):
        mgr.startup(_stub(LOST))
        began = time.monotonic()
        with pytest.raises(want):
            _run(_driver(mgr))
        assert time.monotonic() - began < 5


def test_an_ordinary_line_does_not_end_the_decoder(mgr, errors):
    """Positive control for the match."""
    mgr.startup(_stub(HOP))
    d = _driver(mgr)
    d._tally_stderr_line(next(mgr.get_stderr())[0])
    assert mgr.running()
    assert rtldavis._decoder_exits == 0
    assert not errors


def test_an_old_decoders_line_does_not_end_the_new_one(mgr, errors):
    """A hot swap replaces the child under the same ProcManager."""
    mgr.startup(_stub(LOST))
    deadline = time.monotonic() + 5
    while mgr.stderr_queue.empty() and time.monotonic() < deadline:
        time.sleep(0.01)
    assert not mgr.stderr_queue.empty()      # the old line is waiting, unread
    mgr.shutdown()
    mgr.startup(_stub(HOP))
    line = next(mgr.get_stderr())[0]
    assert "Hop:" in line and rtldavis.STREAM_LOST_MARK not in line
    _driver(mgr)._tally_stderr_line(line)
    assert mgr.running()
    assert not errors
