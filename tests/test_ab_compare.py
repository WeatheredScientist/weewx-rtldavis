"""Offline tests for ops/ab_compare.py, the Pi test bed's readout (DEC-0260 §5, DEC-0261 §11).

The readout decides whether the Python port and the Heltec board pass their pre-registered bars.
Its arithmetic is fixed here before any data exists.

The fixtures shrink a "day" to one hour and the unscored start to five minutes (monkeypatched),
so eight days are about 10,000 frames. Everything else is the script's own.

POSITIVE CONTROLS (DEC-0045):

  * test_control_a_worse_port_moves_the_figure_and_fails: dropping frames on the port's days
    must move the mean difference by that much and fail the bar. If it stops doing so, the
    fixture is not reaching the arithmetic.
  * test_control_order_is_the_designs: the day order and the pairs are the design's, and the
    Pi's swap script uses the same order.
"""

import datetime as dt
import json

import pytest

import ab_adapt as aa
import ab_compare as ac
import ab_frames as ab
import pi_arm_swap

PERIOD = 2.8125
FIRST = ab._epoch(dt.datetime(2027, 1, 12))
HOUR = 3600.0


@pytest.fixture(autouse=True)
def short_days(monkeypatch):
    monkeypatch.setattr(ac, "DAY_S", HOUR)
    monkeypatch.setattr(ac, "SETTLE_S", 300)
    monkeypatch.setattr(ac, "VOID_S", 600.0)


def _payload(i):
    return "%016X" % (0xE000000000000000 + i * 7919)


def _stream(days, drop=lambda d, k: False, offset=0.0):
    """Frames for the given day indexes; drop(day, k) removes slot k of that day."""
    out = []
    per_day = int(HOUR / PERIOD)
    for d in days:
        for k in range(per_day):
            if not drop(d, k):
                out.append(ab.Frame(FIRST + d * HOUR + k * PERIOD + offset, _payload(d * 10000 + k)))
    return out


GO_DAYS = [i for i, a in enumerate(ac.ORDER) if a == "go"]
PORT_DAYS = [i for i, a in enumerate(ac.ORDER) if a == "port"]
ALL = list(range(8))


def _port(frames, **kw):
    return aa.PortLog(frames=frames, **kw)


def _run(go=None, port=None, board=None, prod=None, exclude=(), reboots=None):
    return ac.compare(prod if prod is not None else _stream(ALL),
                      go if go is not None else _stream(GO_DAYS, offset=0.2),
                      port if port is not None else _port(_stream(PORT_DAYS, offset=0.3)),
                      board, FIRST, list(exclude), reboots)


def test_control_order_is_the_designs():
    assert ac.ORDER == ("go", "port", "port", "go", "port", "go", "go", "port")
    assert ac.PAIRS == ((0, 1), (2, 3), (4, 5), (6, 7))
    assert all({ac.ORDER[a], ac.ORDER[b]} == {"go", "port"} for a, b in ac.PAIRS)
    assert pi_arm_swap.ORDER == ac.ORDER


def test_bars_are_the_designs(monkeypatch):
    monkeypatch.undo()
    assert ac.SETTLE_S == 1800 and ac.DAY_S == 86400.0
    assert ac.DIFF_BAR == -0.02 and ac.BETTER_BAR == 0.02
    assert ac.BOARD_COVERAGE_BAR == 0.90 and ac.DISAGREE_PER_10K_BAR == 1.0
    assert ac.DOUBLE_WINDOW_S == 2.0 and ac.RECOVERY_BAR_S == 600.0
    assert ac.GO_SPREAD_BAR == 0.04 and ac.PROD_GAP_S == 90.0 and ac.VOID_S == 3600.0


def test_equal_arms_pass_with_a_zero_difference():
    r = _run()
    assert r.verdicts == {"port": "PASS"}
    assert all(s.coverage == 1.0 for s in r.go + r.port if s)
    assert [s is not None for s in r.go] == [a == "go" for a in ac.ORDER]
    # The clock offset of each arm is measured per day and removed.
    assert r.port[1].offset == pytest.approx(0.3) and r.go[0].offset == pytest.approx(0.2)


def test_the_unscored_start_of_each_day_is_cut():
    r = _run()
    per_day = int(HOUR / PERIOD)
    assert r.go[0].prod == per_day - int(300 / PERIOD) - 1


def test_control_a_worse_port_moves_the_figure_and_fails():
    port = _port(_stream(PORT_DAYS, drop=lambda d, k: k % 20 == 0, offset=0.3))    # 5 % lost
    r = _run(port=port)
    assert r.verdicts["port"] == "FAIL"
    assert all(s.coverage == pytest.approx(0.95, abs=0.005) for s in r.port if s)
    line = next(ln for ln in r.lines if "mean of 4 pairs" in ln)
    assert "FAIL" in line and "-4.94 pts" in line
    # One point lost passes: the bar is two.
    ok = _port(_stream(PORT_DAYS, drop=lambda d, k: k % 100 == 0, offset=0.3))
    assert _run(port=ok).verdicts["port"] == "PASS"


def test_a_day_effect_shared_by_a_pair_cancels():
    # Day 3 (port) and day 4 (Go) both lose 10 %: the pair's difference is zero, but the Go
    # days now differ by 10 points, so the answer is inconclusive, not a pass.
    def drop(d, k):
        return d in (2, 3) and k % 10 == 0
    r = _run(go=_stream(GO_DAYS, drop=drop), port=_port(_stream(PORT_DAYS, drop=drop)))
    assert r.verdicts["port"].startswith("INCONCLUSIVE")
    assert "+0.00" in next(ln for ln in r.lines if "mean of 4 pairs" in ln)


def test_disagreement_double_and_fell_behind_each_fail():
    frames = _stream(PORT_DAYS)
    bad = [ab.Frame(f.t, "%016X" % 0xBAD) if i == 700 else f for i, f in enumerate(frames)]
    assert _run(port=_port(bad)).verdicts["port"] == "FAIL"
    twice = frames + [ab.Frame(frames[900].t + 1.2, frames[900].hex)]
    r = _run(port=_port(twice))
    assert r.verdicts["port"] == "FAIL"
    assert "FAIL" in next(ln for ln in r.lines if "same payload twice" in ln)
    scored = FIRST + 1 * HOUR + 1000
    assert _run(port=_port(frames, behind=[(scored, 3)])).verdicts["port"] == "FAIL"
    assert _run(port=_port(frames, starts=[scored])).verdicts["port"] == "FAIL"
    # The same events in the unscored start of a day, where the swap happens, are not counted.
    settle = FIRST + 1 * HOUR + 60
    assert _run(port=_port(frames, behind=[(settle, 3)], starts=[settle])).verdicts["port"] == "PASS"


def test_silence_is_timed_and_the_ten_minute_bar_applies():
    def gap(seconds):
        lo = 1000.0
        return _port(_stream(PORT_DAYS, drop=lambda d, k: d == 1 and lo <= k * PERIOD < lo + seconds))
    r = _run(port=gap(400))
    (a, b), = r.port[1].silences
    assert b - a == pytest.approx(400, abs=2 * PERIOD)
    assert "ok" in next(ln for ln in r.lines if "every silence" in ln)
    r = _run(port=gap(700))
    assert "FAIL" in next(ln for ln in r.lines if "every silence" in ln)
    assert r.verdicts["port"] == "FAIL"


def test_prod_silence_is_cut_from_both_sides_and_is_not_the_arms_silence():
    def quiet(d, k):  # prod and port both
        return d == 1 and 1000 <= k * PERIOD < 1300
    r = _run(prod=_stream(ALL, drop=quiet), port=_port(_stream(PORT_DAYS, drop=quiet)))
    assert not r.port[1].silences and r.port[1].coverage == 1.0
    assert r.verdicts["port"] == "PASS"
    # The arm kept decoding while prod was silent: those frames are cut, not left as extras.
    r = _run(prod=_stream(ALL, drop=quiet))
    assert r.port[1].arm == r.port[1].prod and r.port[1].coverage == 1.0
    # Prod silent for more than the void limit: the pair is run again.
    def long_quiet(d, k):
        return d == 1 and 1000 <= k * PERIOD < 1700
    r = _run(prod=_stream(ALL, drop=long_quiet))
    assert 1 in r.void and r.verdicts["port"].startswith("VOID")


def test_declared_exclusion_and_pi_reboot():
    lo = FIRST + 2 * HOUR + 1000
    port = _port(_stream(PORT_DAYS, drop=lambda d, k: d == 2 and 1000 <= k * PERIOD < 1900))
    assert _run(port=port).verdicts["port"] == "FAIL"
    r = _run(port=port, exclude=[(lo - 5, lo + 905)])
    assert r.verdicts["port"] == "PASS" and not r.port[2].silences
    r = _run(reboots=[FIRST + 5 * HOUR + 900])
    assert r.void == {5: ["the Pi rebooted"]} and r.verdicts["port"].startswith("VOID")


def _board(frames, **kw):
    return aa.BoardLog(frames=frames, firmware={"4.1.17"}, **kw)


def test_board_passes_and_better_needs_two_points():
    r = _run(board=_board(_stream(ALL, offset=0.5)))
    assert r.verdicts["board"] == "PASS"
    assert all(s.coverage == 1.0 for s in r.board)
    # Go loses 3 % on its days, evenly; the board loses nothing: better.
    go = _stream(GO_DAYS, drop=lambda d, k: k % 33 == 0)
    r = _run(go=go, board=_board(_stream(ALL)))
    assert r.verdicts["board"].startswith("PASS, and better")


def test_board_bars_each_fail():
    weak = _board(_stream(ALL, drop=lambda d, k: k % 8 == 0))            # 12.5 % lost
    r = _run(board=weak)
    assert r.verdicts["board"] == "FAIL"
    assert "FAIL" in next(ln for ln in r.lines if "all eight days" in ln)
    assert "FAIL" in next(ln for ln in r.lines if "board minus Go" in ln)
    restart = _board(_stream(ALL), restarts=[FIRST + 3 * HOUR + 1200])
    assert _run(board=restart).verdicts["board"] == "FAIL"
    assert _run(board=restart).verdicts["port"] == "PASS"


def test_board_capture_gap_is_cut_from_every_arm_and_a_long_one_voids_the_day():
    lo = FIRST + 4 * HOUR + 1000
    def lost(d, k):
        return d == 4 and 1000 <= k * PERIOD < 1300
    r = _run(board=_board(_stream(ALL, drop=lost), gaps=[(lo, lo + 300)]))
    assert r.verdicts == {"port": "PASS", "board": "PASS"}
    assert r.board[4].coverage == 1.0 and r.port[4].prod == r.board[4].prod
    r = _run(board=_board(_stream(ALL), gaps=[(lo, lo + 700)]))
    assert r.void == {4: ["over an hour of board capture lost"]}


def test_worst_five_minutes_is_reported():
    port = _port(_stream(PORT_DAYS, drop=lambda d, k: d == 7 and 1800 <= k * PERIOD < 1950))
    r = _run(port=port)
    assert r.port[7].worst_bin == pytest.approx(0.5, abs=0.03)
    assert r.port[1].worst_bin == 1.0


def _write(path, frames):
    path.write_text("\n".join(aa.data_line(f.t, f.hex) for f in frames) + "\n")
    return str(path)


def test_main_end_to_end_and_bad_input(tmp_path, capsys):
    prod = _write(tmp_path / "prod.txt", _stream(ALL))
    go = _write(tmp_path / "go.txt", _stream(GO_DAYS))
    port_log = tmp_path / "port.log"
    port_log.write_text("".join(
        "%s user.rtldavis_receiver DEBUG frame %s from channel 5 on 911415000 Hz, error +0 Hz\n"
        % (dt.datetime.fromtimestamp(f.t, dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S,%f")[:-3],
           f.hex.lower()) for f in _stream(PORT_DAYS)))
    swap = tmp_path / "swap.jsonl"
    swap.write_text(json.dumps({"local": "2027-01-12 00:00:05", "running": "go", "boot_id": "a",
                                "procs": [{"name": "weewxd", "pid": 1, "cpu_s": 360.0,
                                           "elapsed_s": 3600.0, "hwm_kb": 51200}]}) + "\n")
    args = ["--prod", prod, "--go", go, "--port", str(port_log), "--first-day", "2027-01-12",
            "--swap-log", str(swap)]
    assert ac.main(args) == 0
    out = capsys.readouterr().out
    assert "verdict port   PASS" in out and "10.0% of one core" in out and "50.0 MB" in out
    assert ac.main(args[:-2] + ["--exclude", "nonsense"]) == 2
    assert ac.main(["--prod", prod, "--go", go, "--port", str(port_log),
                    "--first-day", "2028-01-12"]) == 2
    assert "no frames on the prod side" in capsys.readouterr().err


def test_swap_log_reboot_is_seen(tmp_path):
    p = tmp_path / "swap.jsonl"
    p.write_text("\n".join(json.dumps({"local": t, "running": "go", "boot_id": b, "procs": []})
                           for t, b in (("2027-01-12 00:00:05", "a"), ("2027-01-13 00:00:05", "a"),
                                        ("2027-01-13 14:02:30", "b"))) + "\n")
    reboots, _ = ac.read_swap_log(str(p))
    assert reboots == [ab._epoch(dt.datetime(2027, 1, 13, 14, 2, 30))]
