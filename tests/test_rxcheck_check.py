"""Offline tests for ops/rxcheck_check.py, DEC-0264's live check.

The check passes prod on two zeros. A wrong slot rule, or a figure paired with
the wrong record, would give those zeros or take them away without an error.

POSITIVE CONTROLS (DEC-0045):

  * test_control_a_miss_booked_to_the_wrong_record_is_caught: the one deliberate
    break. If it ever passes with 0 and 0, the check has no teeth.
  * test_control_the_drivers_own_lines: the figure lines come from the real
    driver, not from a copy of its format in this file.
"""

import datetime as dt
import pathlib
import types

import pytest

import rtldavis
import rxcheck_check as rc
from rtldavis import RtldavisDriver
from conftest import make_driver

PERIOD = 2.8125                  # (41 + 4) / 16 s
OFFSET = 18000.0                 # the log is written in EST
LOCAL0 = dt.datetime(2026, 12, 23, 20, 0, 0)
T0 = LOCAL0.replace(tzinfo=dt.timezone.utc).timestamp() + OFFSET   # epoch
DELAY = 16.0
RECORDS = [T0 + 60 * k for k in range(1, 8)]
SLOTS = [T0 + 1.0 + k * PERIOD for k in range(155)]


def _local(epoch):
    return dt.datetime.fromtimestamp(epoch - OFFSET, dt.timezone.utc)


def _log(epoch, level, logger, text):
    t = _local(epoch)
    return "%s,%03d %s %s %s\n" % (t.strftime("%Y-%m-%d %H:%M:%S"), t.microsecond // 1000,
                                   logger, level, text)


def _frame(t):
    text = "data: %s E000000505009F3D %d 0 0 0" % (_local(t).strftime("%H:%M:%S.%f"), int(t))
    return (t, _log(t, "DEBUG", "user.rtldavis", text))


def _added(rec):
    stamp = _local(rec).strftime("%Y-%m-%d %H:%M:%S")
    return _log(rec + DELAY, "INFO", "weewx.manager",
                "Added record %s EST (%d) to database 'weewx.sdb'" % (stamp, rec))


def _record(rec, missed):
    """The lines of one archive event; missed=None writes no figure."""
    lines = [_log(rec + DELAY, "DEBUG", "user.rtldavis", "new_archive_record")]
    if missed is not None:
        lines.append(_log(rec + DELAY, "DEBUG", "user.rtldavis",
                          "ARCHIVE_STATS: total_max_count=%d total_count=%d total_missed=%d"
                          "  pctGood=%6.2f" % (21 + missed, 21, missed, 100.0)))
    lines.append(_added(rec))
    return (rec + DELAY, "".join(lines))


def _lines(events):
    return "".join(text for _, text in sorted(events)).splitlines(keepends=True)


def _score(heard, figures, extra=()):
    events = [_frame(t) for t in heard]
    events += [_record(rec, figures.get(rec, 0)) for rec in RECORDS]
    log = rc.parse_log(_lines(events + list(extra)))
    return {int((r.record.end - T0) / 60): r for r in rc.score(log, PERIOD)}


def _without(*times):
    gone = [min(SLOTS, key=lambda s: abs(s - t)) for t in times]
    return [s for s in SLOTS if s not in gone]


def test_a_miss_in_its_own_record_scores_zero_and_zero():
    rows = _score(_without(RECORDS[2] - 20), {RECORDS[2]: 1})
    assert rows[3].own == 1
    assert [r.diff for r in rows.values()] == [0] * len(rows)


def test_control_a_miss_booked_to_the_wrong_record_is_caught():
    """The slot is 5 s after record 3 ends; the driver books it to record 3."""
    rows = _score(_without(RECORDS[2] + 5), {RECORDS[2]: 1})
    assert rows[3].diff == 1       # shows a miss that is not its own
    assert rows[4].diff == -1      # hides its own
    assert sum(1 for r in rows.values() if r.diff) == 2


@pytest.mark.parametrize("offset, record", [(0.4, 3), (0.6, 4)])
def test_the_cut_is_half_a_second_after_the_record_end(offset, record):
    first = RECORDS[2] + offset - 60 * PERIOD
    slots = [first + k * PERIOD for k in range(120)]
    gone = slots[60]
    events = [_frame(t) for t in slots if t != gone]
    events += [_record(rec, 0) for rec in RECORDS[:5]]
    rows = rc.score(rc.parse_log(_lines(events)), PERIOD)
    assert [int((r.record.end - T0) / 60) for r in rows if r.own] == [record]


def test_slots_across_a_restart_are_not_missed_slots():
    heard = [t for t in SLOTS if not RECORDS[2] + 5 <= t < RECORDS[2] + 35]
    start = (RECORDS[2] + 20,
             _log(RECORDS[2] + 20, "INFO", "user.rtldavis",
                  "rtldavis: US band, ISS channel 5, rain bucket 0, cmd x"))
    rows = _score(heard, {}, extra=[start])
    assert all(r.own == 0 and r.diff == 0 for r in rows.values())
    assert 4 not in rows          # record 4's window is not inside one stream

    # Control: without the restart line the same gap is 11 missed slots.
    assert sum(r.own for r in _score(heard, {}).values()) >= 10


def test_a_silent_record_passes_its_slots_to_the_next_one():
    heard = [t for t in SLOTS if not RECORDS[1] - 2 <= t < RECORDS[2] + 2]
    events = [_frame(t) for t in heard]
    lost = len(SLOTS) - len(heard)
    before = sum(1 for t in SLOTS if RECORDS[1] - 2 <= t < RECORDS[1] + 0.5)
    after = lost - before - sum(1 for t in SLOTS if RECORDS[1] + 0.5 <= t < RECORDS[2] + 0.5)
    figures = {RECORDS[0]: 0, RECORDS[1]: before, RECORDS[2]: None, RECORDS[3]: lost - before}
    events += [_record(rec, figures.get(rec, 0)) for rec in RECORDS]
    rows = {int((r.record.end - T0) / 60): r
            for r in rc.score(rc.parse_log(_lines(events)), PERIOD)}
    assert 3 not in rows          # record 3 is silent: no value, no score
    assert (rows[4].own, rows[4].carried) == (after, lost - before - after)
    assert rows[4].carried >= 20
    assert all(r.diff == 0 for r in rows.values())


def test_a_record_without_a_figure_does_not_take_the_one_before_it():
    events = [_frame(t) for t in SLOTS]
    events += [(RECORDS[0] + DELAY, _record(RECORDS[0], 0)[1])]
    events += [(RECORDS[1] + DELAY,
                _log(RECORDS[1], "DEBUG", "user.rtldavis",
                     "ARCHIVE_STATS: total_max_count=21 total_count=20 total_missed=1  x")
                + _record(RECORDS[1], None)[1])]
    log = rc.parse_log(_lines(events))
    assert [r.missed for r in log.records] == [0, None]


def test_control_the_drivers_own_lines(monkeypatch):
    """Frames into the real driver; its debug lines into the check. The new cut
    gives 0 and 0, and the cut before DEC-0264 does not."""
    out = {}
    for with_record_time in (True, False):
        heard = _without(RECORDS[2] + 5)
        d = make_driver((4,))
        lines = []
        clock = [0.0]
        monkeypatch.setattr(rtldavis, "time", types.SimpleNamespace(time=lambda: clock[0]))
        monkeypatch.setattr(rtldavis, "logdbg",
                            lambda msg: lines.append(_log(clock[0], "DEBUG", "user.rtldavis", msg)))
        monkeypatch.setattr(rtldavis, "loginf", lambda msg: None)
        count = 0
        events = sorted([(t, 0, None) for t in heard] + [(r + DELAY, 1, r) for r in RECORDS])
        for t, is_event, rec in events:
            clock[0] = t
            if not is_event:
                count += 1
                lines.append(_frame(t)[1])
                RtldavisDriver._update_stats(d, count, 0, 0, 0)
                continue
            lines.append(_log(t, "DEBUG", "user.rtldavis", "new_archive_record"))
            if with_record_time:
                RtldavisDriver._update_summaries(d, rec)
            else:
                RtldavisDriver._update_summaries(d)
            RtldavisDriver._reset_stats(d)
            lines.append(_added(rec))
        rows = rc.score(rc.parse_log(lines), PERIOD)
        assert len(rows) >= 5
        out[with_record_time] = sorted(r.diff for r in rows if r.diff)
    assert out == {True: [], False: [-1, 1]}


def test_the_period_is_the_drivers():
    assert rc.period_for(rc.STATION_ID) == make_driver((4,)).stats['loop_times'][4] == PERIOD


@pytest.mark.parametrize("figures, code", [({}, 0), ({RECORDS[2]: 1}, 1)])
def test_exit_code(tmp_path: pathlib.Path, figures, code, capsys):
    events = [_frame(t) for t in SLOTS] + [_record(r, figures.get(r, 0)) for r in RECORDS]
    path = tmp_path / "weewx.log"
    path.write_text("".join(_lines(events)))
    assert rc.main([str(path)]) == code
    assert "records hiding a miss: 0" in capsys.readouterr().out


def test_exit_code_when_there_is_nothing_to_score(tmp_path: pathlib.Path):
    path = tmp_path / "weewx.log"
    path.write_text("".join(_lines([_frame(t) for t in SLOTS])))
    assert rc.main([str(path)]) == 2
