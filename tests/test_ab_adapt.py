"""Offline tests for ops/ab_adapt.py: the port's and the Heltec board's logs as ab_frames frames.

A wrong reading here does not crash. It moves a coverage figure that the #514 answer and the
board's verdict rest on (docs/PI4-TESTBED-DESIGN.md §5, §11).

POSITIVE CONTROLS (DEC-0045, a passing test proves nothing if its assertion is wrong):

  * test_control_crc_accepts_real_frames_and_rejects_a_flipped_bit: the checksum that guards
    the board's byte order must pass frames this station really sent, and fail one bit off.
  * test_control_board_byte_order_guard_fires: the same capture with the "air" bytes in the
    first field must stop the run, or the guard has no teeth.
  * test_control_output_is_read_by_ab_frames: what the adapter prints must be a line
    ab_frames' own parser takes, with the time intact.

The line formats are quoted from the two projects' sources as read on 2026-12-25: the port's
`rtldavis_receiver.py` at v0.23.0 and the firmware's `davis_rx.cpp` and `rf_trace.cpp`. If
either project changes its format, these fixtures do not notice: the run's first capture does,
through the zero-frame and CRC exits.
"""

import datetime as dt

import pytest

import ab_adapt as aa
import ab_frames as ab

# Frames this station sent, from the decision texts (docs/DECISIONS.md).
REAL = ("E401BD56010ED10E", "E0019E310300E26A", "8401612C89000511")

PORT_FRAME_FMT = "frame %s from channel %d on %d Hz, error %+.0f Hz"   # v0.23.0, _accept()


def _payload(i):
    body = bytes([0xE4, i & 0xFF, (i >> 8) & 0xFF, 0x56, 0x01, 0x0E])
    return (body + aa.crc16(body).to_bytes(2, "big")).hex().upper()


def _port_line(stamp, msg, logger="user.rtldavis_receiver", level="DEBUG"):
    return "%s %s %s %s\n" % (stamp, logger, level, msg)


# ------------------------------------------------------------------------------- shared

def test_control_crc_accepts_real_frames_and_rejects_a_flipped_bit():
    for h in REAL:
        raw = bytes.fromhex(h)
        assert aa.crc16(raw) == 0
        assert aa.crc16(bytes([raw[0] ^ 0x01]) + raw[1:]) != 0
    assert aa.crc16(bytes.fromhex(_payload(7))) == 0


def test_control_output_is_read_by_ab_frames():
    t = ab._epoch(dt.datetime(2027, 1, 12, 20, 31, 4, 105000))
    side = ab.parse_lines([aa.data_line(t, REAL[0].lower())])
    assert side.frames == [ab.Frame(t, REAL[0])]
    # Just before midnight stays on its own day.
    t = ab._epoch(dt.datetime(2027, 1, 12, 23, 59, 59, 998000))
    assert ab.parse_lines([aa.data_line(t, REAL[1])]).frames[0].t == pytest.approx(t, abs=1e-6)


# ----------------------------------------------------------------------------- the port

def test_port_frames_take_the_log_time_and_upper_case_bytes():
    lines = [
        _port_line("2027-01-12 20:31:04,105", PORT_FRAME_FMT % (REAL[0].lower(), 5, 911415000, 120)),
        _port_line("2027-01-12 20:31:06,918", PORT_FRAME_FMT % (REAL[1].lower(), 5, 902355000, -80)),
        "a line with no log prefix\n",
        _port_line("2027-01-12 20:31:07,000", "expecting channel 5 in 2.81 s on 915000000 Hz"),
    ]
    port = aa.parse_port(lines)
    assert [f.hex for f in port.frames] == [REAL[0], REAL[1]]
    assert port.frames[1].t - port.frames[0].t == pytest.approx(2.813)
    assert ab._fmt(port.frames[0].t) == "2027-01-12 20:31:04.105"


def test_port_events_are_counted_and_are_not_frames():
    lines = [
        _port_line("2027-01-12 00:00:09,000", "Using RTL-SDR dongle 0: RTLSDRBlog Blog V4L", level="INFO"),
        _port_line("2027-01-12 03:00:00,000", "Lost transmitter on channel 5, synchronizing again", level="INFO"),
        _port_line("2027-01-12 04:00:00,000", "Processing fell behind; 3 sample blocks lost", level="WARNING"),
        _port_line("2027-01-12 05:00:00,000", "RTL-SDR error: boom. Reconnecting.", level="ERROR"),
        _port_line("2027-01-12 06:00:00,000", "ignoring second decode of a burst: " + REAL[0].lower()),
    ]
    port = aa.parse_port(lines)
    assert not port.frames
    assert len(port.starts) == len(port.lost) == len(port.errors) == 1
    assert port.behind == [(ab._epoch(dt.datetime(2027, 1, 12, 4)), 3)]


def test_port_overlapping_files_do_not_double_count():
    line = _port_line("2027-01-12 20:31:04,105", PORT_FRAME_FMT % (REAL[0].lower(), 5, 911415000, 0))
    assert len(aa.parse_port([line, line]).frames) == 1


def test_port_cli_writes_lines_ab_frames_reads(tmp_path, capsys):
    log = tmp_path / "weewx.log"
    log.write_text("".join(
        _port_line("2027-01-12 20:%02d:%02d,500" % (i // 60, i % 60),
                   PORT_FRAME_FMT % (_payload(i).lower(), 5, 911415000, 0)) for i in range(0, 300, 3)))
    assert aa.main(["port", str(log)]) == 0
    out = capsys.readouterr().out.splitlines()
    assert len(out) == 100
    assert len(ab.parse_lines(out).frames) == 100
    assert aa.main(["port", str(tmp_path / "weewx.log")]) == 0
    empty = tmp_path / "empty.log"
    empty.write_text("nothing here\n")
    assert aa.main(["port", str(empty)]) == 2


# ---------------------------------------------------------------------------- the board

BOOT_UTC = dt.datetime(2027, 1, 13, 1, 0, 0, tzinfo=dt.timezone.utc).timestamp()   # 8 PM ET


def _packet(up, i, cls="ok", swap=False):
    """One packet line, as davis_rx.cpp and rf_trace.cpp build it."""
    good = " ".join(_payload(i)[k:k + 2] for k in range(0, 16, 2)) + " FF FF"
    air = "07 80 4B 6A 80 70 8B 70 FF FF"
    first, second = (air, good) if swap else (good, air)
    ms = int(round(up * 1000))
    return ("%9d.%03d 20:31:04 Davis   DV %d.%03d ch12 911.4150 MHz -33.0k -54 dBm %s id5 temp"
            " | %s | air %s | wind 3 mph 270 deg | 41.4 F | dt +0.0 ms | locked\n"
            % ((ms + 40) // 1000, (ms + 40) % 1000, ms // 1000, ms % 1000, cls, first, second))


def _capture(fetch_up, packets, boot=BOOT_UTC, firmware="4.1.17", pi_skew=0.0, header=True):
    """A saved capture fetched when the board's uptime was `fetch_up` seconds."""
    now = boot + fetch_up + pi_skew
    lines = []
    if header:
        lines.append("# capture: pi_before=%.3f pi_after=%.3f path=/api/rf/trace bytes=1\n"
                     % (now - 0.05, now + 0.05))
    lines += ["# Universal Weather Node - radio trace (diagnostic file)\n",
              "# Firmware:        %s\n" % firmware,
              "# Uptime:          %d s\n" % int(fetch_up),
              "#\n# Lines: uptime s [local time] phase RSSI result protocol ...\n"]
    return lines + packets


def test_board_keeps_ok_lines_as_the_first_eight_bytes_at_clock_time():
    cap = _capture(1000.4, [_packet(900.0, 1), _packet(902.8, 2, cls="CRC-FAIL"),
                            _packet(905.6, 3, cls="other-id"), _packet(908.4, 4)])
    board = aa.parse_board([("a", cap)])
    assert [f.hex for f in board.frames] == [_payload(1), _payload(4)]
    assert board.classes == {"ok": 2, "CRC-FAIL": 1, "other-id": 1}
    # 8 PM ET plus 900 s of uptime, as a local wall clock; within the header's one second.
    want = ab._epoch(dt.datetime(2027, 1, 12, 20, 15, 0))
    assert abs(board.frames[0].t - want) < 1.0
    assert board.frames[1].t - board.frames[0].t == pytest.approx(8.4)
    assert board.firmware == {"4.1.17"}


def test_board_overlap_between_saves_is_kept_once_and_anchors_agree():
    pk = [_packet(100 + 2.8 * i, i) for i in range(600)]
    # Fetched at uptimes whose dropped fractions differ: .05, .50 and .95 s.
    caps = [("c%d" % k, _capture(up, pk[:n]))
            for k, (up, n) in enumerate(((900.05, 280), (1800.5, 440), (2700.95, 600)))]
    board = aa.parse_board(caps)
    assert len(board.frames) == 600 and not board.gaps and not board.restarts
    steps = [b.t - a.t for a, b in zip(board.frames, board.frames[1:])]
    # One boot, one clock: the header's dropped fraction must not show up between files.
    assert max(abs(s - 2.8) for s in steps) < 0.35


def test_board_restart_is_seen_and_times_follow_the_new_boot():
    first = _capture(5000.0, [_packet(4900.0, 1)])
    second = _capture(300.0, [_packet(250.0, 2)], boot=BOOT_UTC + 5600)
    board = aa.parse_board([("b", second), ("a", first)])          # any order
    assert len(board.restarts) == 1
    assert [f.hex for f in board.frames] == [_payload(1), _payload(2)]
    assert board.frames[1].t - board.frames[0].t == pytest.approx(5600 + 250 - 4900, abs=1.0)
    assert len(board.gaps) == 1                                    # nothing covers the reboot


def test_board_capture_gap_is_reported():
    a = _capture(4000.0, [_packet(3000.0 + 2.8 * i, i) for i in range(300)])
    b = _capture(9000.0, [_packet(8000.0 + 2.8 * i, 1000 + i) for i in range(300)])
    board = aa.parse_board([("a", a), ("b", b)])
    assert len(board.gaps) == 1
    lo, hi = board.gaps[0]
    assert hi - lo == pytest.approx(8000.0 - 4000.0, abs=2.0)
    # Adjacent saves that overlap leave no gap.
    c = _capture(4900.0, [_packet(3900.0 + 2.8 * i, 5000 + i) for i in range(300)])
    assert not aa.parse_board([("a", a), ("c", c)]).gaps


def test_control_board_byte_order_guard_fires():
    good = _capture(1000.0, [_packet(900.0 + 2.8 * i, i) for i in range(30)])
    assert len(aa.parse_board([("a", good)]).frames) == 30
    swapped = _capture(1000.0, [_packet(900.0 + 2.8 * i, i, swap=True) for i in range(30)])
    with pytest.raises(aa.FormatError, match="CRC"):
        aa.parse_board([("a", swapped)])


def test_board_one_bad_frame_in_many_is_dropped_not_fatal():
    pk = [_packet(900.0 + 2.8 * i, i) for i in range(200)] + [_packet(1500.0, 999, swap=True)]
    board = aa.parse_board([("a", _capture(2000.0, pk))])
    assert len(board.frames) == 200 and board.crc_bad == 1


def test_board_file_without_our_header_or_its_uptime_is_refused():
    with pytest.raises(aa.FormatError, match="capture"):
        aa.parse_board([("a", _capture(1000.0, [_packet(900.0, 1)], header=False))])
    no_uptime = [ln for ln in _capture(1000.0, [_packet(900.0, 1)]) if "Uptime" not in ln]
    with pytest.raises(aa.FormatError, match="Uptime"):
        aa.parse_board([("a", no_uptime)])


def test_board_cli(tmp_path, capsys):
    f = tmp_path / "uwn-1.txt"
    f.write_text("".join(_capture(1000.0, [_packet(900.0 + 2.8 * i, i) for i in range(20)])))
    assert aa.main(["heltec", str(f)]) == 0
    out = capsys.readouterr()
    assert len(ab.parse_lines(out.out.splitlines()).frames) == 20
    assert "firmware 4.1.17" in out.err
    bad = tmp_path / "bad.txt"
    bad.write_text("not a capture\n")
    assert aa.main(["heltec", str(bad)]) == 2
