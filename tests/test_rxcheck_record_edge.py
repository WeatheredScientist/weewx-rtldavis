"""DEC-0264 (S241): rxCheckPercent is cut at the record's own end.

WeeWX raises NEW_ARCHIVE_RECORD about 15 s after the record it closes
(archive_delay). The driver read its counters at that event, so each record's
figure covered the 60 s ending 15 s AFTER the record. A slot missed in those
15 s was booked one record early: that record showed a miss it did not have
(a false dip) and the next one hid a miss it did have. weewx-packages#23
reported the same shape in the Python port. Measured on our station over
12-23/24: 19 missed slots in 1,298 records, 4 false dips and 4 hidden misses.

The fix keeps each packet's arrival time until a record books it, and cuts at
the record's dateTime. These tests drive the real _update_stats /
_update_summaries / _reset_stats on a fake clock, the way
test_slot_count_denominator.py does.

Run:  python3 -m pytest tests/ (pytest only)
"""
import contextlib
import random
import types

import rtldavis
from rtldavis import RtldavisDriver
from conftest import make_driver

LOOP_TIME = 2.8125          # this station's transmitter, ID 4
T0 = 1_000_020.0            # a whole minute (1_000_020 = 16667 * 60)
DELAY = 16.0                # the archive event lands this long after the record's end


@contextlib.contextmanager
def _fake_clock():
    clock = [0.0]
    real = rtldavis.time
    rtldavis.time = types.SimpleNamespace(time=lambda: clock[0])
    try:
        yield clock
    finally:
        rtldavis.time = real


def _slots(first, n):
    """Arrival times of n consecutive slots from `first`."""
    return [first + k * LOOP_TIME for k in range(n)]


def _run(heard, records, delays=None, with_record_time=True, first_count=1):
    """Cold-start a driver, feed it the packets in `heard` (arrival times) and
    one archive event per entry of `records` (each record's dateTime).

    Returns {dateTime: (count, max_count)} for the records that produced a
    value. `with_record_time=False` calls _update_summaries the way the
    driver did before S241, so a test can show the old cut next to the new."""
    d = make_driver((4,))
    delays = delays or [DELAY] * len(records)
    events = sorted([(t, 0, None) for t in heard] +
                    [(rec + dly, 1, rec) for rec, dly in zip(records, delays)])
    out = {}
    count = first_count - 1
    with _fake_clock() as clock:
        for t, is_event, rec in events:
            clock[0] = t
            if not is_event:
                count += 1
                RtldavisDriver._update_stats(d, count, 0, 0, 0)
                continue
            if with_record_time:
                RtldavisDriver._update_summaries(d, rec)
            else:
                RtldavisDriver._update_summaries(d)
            if d.stats['pct_good_all'] is not None:
                out[rec] = (d.stats['count'][0], d.stats['max_count'][0])
            RtldavisDriver._reset_stats(d)
    return out


def _own(times, rec):
    """How many of `times` fall in the record ending at `rec`. A loop packet
    is filed by its arrival time rounded to the second."""
    return sum(1 for t in times if rec - 59.5 <= t < rec + 0.5)


RECORDS = [T0 + 60 * k for k in range(1, 9)]


def _missing(slots, when):
    """The slot nearest `when`, and the list without it."""
    gone = min(slots, key=lambda t: abs(t - when))
    return gone, [t for t in slots if t != gone]


# ── The two errors of weewx-packages#23 ────────────────────────────────────

def test_a_slot_missed_after_the_record_end_is_booked_to_the_next_record():
    """The slot is missed 5 s after record 4 ends and before its archive
    event. It is a miss of record 5."""
    slots = _slots(T0 + 1.0, 180)
    gone, heard = _missing(slots, RECORDS[3] + 5.0)
    assert RECORDS[3] + 0.5 <= gone < RECORDS[3] + DELAY

    out = _run(heard, RECORDS)
    assert out[RECORDS[3]][1] - out[RECORDS[3]][0] == 0, "false dip"
    assert out[RECORDS[4]][1] - out[RECORDS[4]][0] == 1, "hidden miss"

    # Control: the cut this driver used before S241 books it one record early.
    old = _run(heard, RECORDS, with_record_time=False)
    assert old[RECORDS[3]][1] - old[RECORDS[3]][0] == 1
    assert old[RECORDS[4]][1] - old[RECORDS[4]][0] == 0


def test_the_last_slot_before_the_record_end_is_booked_to_that_record():
    """No packet arrives between the missed slot and the record's end, so the
    miss sits after the record's last packet. It is still that record's."""
    slots = _slots(T0 + 1.0, 180)
    gone, heard = _missing(slots, RECORDS[3] - 1.0)
    last_heard = max(t for t in heard if t < RECORDS[3] + 0.5)
    assert last_heard < gone < RECORDS[3] + 0.5

    out = _run(heard, RECORDS)
    assert out[RECORDS[3]][1] - out[RECORDS[3]][0] == 1
    assert out[RECORDS[4]][1] - out[RECORDS[4]][0] == 0, "counted twice"


def test_a_run_of_misses_across_the_record_end_is_split_at_it():
    slots = _slots(T0 + 1.0, 180)
    gone = [t for t in slots if RECORDS[3] - 9.0 <= t < RECORDS[3] + 9.0]
    heard = [t for t in slots if t not in gone]
    out = _run(heard, RECORDS)
    for rec in (RECORDS[3], RECORDS[4]):
        assert out[rec][1] - out[rec][0] == _own(gone, rec), rec
        assert out[rec][0] == _own(heard, rec), rec
    assert _own(gone, RECORDS[3]) and _own(gone, RECORDS[4])


# ── The record's own minute, whatever the event's delay ────────────────────

def test_full_reception_reads_100_for_any_event_delay():
    rng = random.Random(241)
    slots = _slots(T0 + 0.7, 200)
    delays = [rng.uniform(14.5, 23.0) for _ in RECORDS]
    out = _run(slots, RECORDS, delays)
    assert len(out) == len(RECORDS) - 1      # the first boundary computes nothing
    for rec, (count, max_count) in out.items():
        assert count == max_count == _own(slots, rec), rec


def test_a_packet_under_half_a_second_after_the_end_is_in_the_record():
    """WeeWX files a loop packet by its arrival time rounded to the second, so
    the driver's cut is the record's end plus half a second."""
    for offset, in_record in ((0.4, True), (0.6, False)):
        first = RECORDS[3] + offset - 100 * LOOP_TIME
        slots = _slots(first, 200)
        out = _run(slots, RECORDS)
        edge_packet = RECORDS[3] + offset
        assert any(abs(t - edge_packet) < 1e-6 for t in slots)
        assert (out[RECORDS[3]][0] == _own(slots, RECORDS[3])) is True
        booked_here = sum(1 for t in slots if RECORDS[3] - 59.5 <= t <= edge_packet)
        assert (out[RECORDS[3]][0] == booked_here) is in_record, offset


def test_every_record_counts_its_own_minute_with_random_misses():
    """Property: with misses at random and the event delay moving, each
    record's count and misses are those of its own minute."""
    for seed in range(40):
        rng = random.Random(seed)
        records = [T0 + 60 * k for k in range(1, 40)]
        slots = _slots(T0 + rng.uniform(0.0, LOOP_TIME), 880)
        gone = [t for t in slots if rng.random() < 0.08]
        heard = [t for t in slots if t not in gone]
        delays = [rng.uniform(14.5, 23.0) for _ in records]
        out = _run(heard, records, delays)
        assert len(out) == len(records) - 1, seed
        for rec, (count, max_count) in out.items():
            assert count == _own(heard, rec), (seed, rec)
            assert max_count - count == _own(gone, rec), (seed, rec)


# ── What must not change ───────────────────────────────────────────────────

def test_a_dead_minute_writes_no_value_and_its_slots_are_not_lost():
    """As before S241: a record with no packet writes no rxCheckPercent, and
    its slots land on the record that hears the transmitter again."""
    slots = _slots(T0 + 1.0, 180)
    gone = [t for t in slots if RECORDS[2] - 20.0 <= t < RECORDS[4] + 20.0]
    heard = [t for t in slots if t not in gone]
    assert _own(heard, RECORDS[3]) == 0 and _own(heard, RECORDS[4]) == 0

    out = _run(heard, RECORDS)
    assert RECORDS[3] not in out and RECORDS[4] not in out
    # the record where reception stops counts its own missed slots
    assert out[RECORDS[2]][1] - out[RECORDS[2]][0] == _own(gone, RECORDS[2])
    # the record that hears it again carries the rest, each slot once
    scored = [r for r in RECORDS[1:] if r in out]
    booked = sum(out[r][1] - out[r][0] for r in scored)
    assert booked == sum(_own(gone, r) for r in RECORDS[1:])
    assert sum(out[r][0] for r in scored) == sum(_own(heard, r) for r in RECORDS[1:])


def test_count_never_exceeds_max_count():
    for seed in range(40):
        rng = random.Random(1000 + seed)
        records = [T0 + 60 * k for k in range(1, 30)]
        slots = _slots(T0 + rng.uniform(0.0, LOOP_TIME), 660)
        # long outages as well as single misses
        heard = [t for t in slots if rng.random() > 0.05]
        a = rng.randrange(100, 500)
        heard = [t for t in heard if not slots[a] <= t < slots[a] + rng.uniform(5, 400)]
        out = _run(heard, records, [rng.uniform(14.5, 23.0) for _ in records])
        for rec, (count, max_count) in out.items():
            assert 0 < count <= max_count, (seed, rec, count, max_count)


def test_without_a_record_time_the_cut_is_the_event_as_before():
    """_update_summaries() with no argument keeps the old behavior, and so
    does a record with no dateTime."""
    slots = _slots(T0 + 1.0, 180)
    old = _run(slots, RECORDS, with_record_time=False)
    for rec, (count, max_count) in old.items():
        assert count == max_count
        assert count == sum(1 for t in slots if rec + DELAY - 60 < t <= rec + DELAY)


def test_new_archive_record_cuts_at_the_records_datetime():
    d = make_driver((4,))
    slots = _slots(T0 + 1.0, 60)
    gone, heard = _missing(slots, RECORDS[1] + 5.0)
    count = 0
    seen = {}
    events = sorted([(t, 0, 0.0) for t in heard] + [(r + DELAY, 1, r) for r in RECORDS[:2]])
    with _fake_clock() as clock:
        for t, is_event, rec in events:
            clock[0] = t
            if not is_event:
                count += 1
                RtldavisDriver._update_stats(d, count, 0, 0, 0)
                continue
            event = types.SimpleNamespace(record={'dateTime': int(rec), 'usUnits': 16})
            RtldavisDriver.new_archive_record(d, event)
            seen[rec] = event.record.get('rxCheckPercent')
    assert seen[RECORDS[0]] is None           # first boundary after a start
    assert seen[RECORDS[1]] == 100.0          # the miss is the next record's


def test_a_counter_reset_after_the_record_end_does_not_spoil_that_record():
    """A hot swap respawns the child a few seconds after record 3 ends. The
    record is counted from the packets before the swap; the record that sees
    the counter go backward is skipped, as before."""
    d = make_driver((4,))
    old = _slots(T0 + 1.0, 180)
    swap = RECORDS[2] + 6.0
    lines = [(t, k + 1) for k, t in enumerate(old) if t < swap]
    lines += [(t, k + 1) for k, t in enumerate(_slots(swap + 3.0, 120))]
    events = sorted([(t, 0, c) for t, c in lines] + [(r + DELAY, 1, r) for r in RECORDS[:6]])
    out = {}
    with _fake_clock() as clock:
        for t, is_event, x in events:
            clock[0] = t
            if not is_event:
                RtldavisDriver._update_stats(d, x, 0, 0, 0)
                continue
            RtldavisDriver._update_summaries(d, x)
            if d.stats['pct_good_all'] is not None:
                out[x] = (d.stats['count'][0], d.stats['max_count'][0])
            RtldavisDriver._reset_stats(d)
    before = [t for t, _ in lines if t < swap]
    assert out[RECORDS[2]] == (_own(before, RECORDS[2]),) * 2
    assert RECORDS[3] not in out
    assert out[RECORDS[5]][0] == out[RECORDS[5]][1]


def test_unbooked_packets_are_bounded_when_no_archive_event_comes():
    d = make_driver((4,))
    with _fake_clock() as clock:
        for k, t in enumerate(_slots(T0, rtldavis.RECENT_MAX + 50)):
            clock[0] = t
            RtldavisDriver._update_stats(d, k + 1, 0, 0, 0)
    assert len(d.stats['recent'][0]) == rtldavis.RECENT_MAX
    assert d.stats['recent'][0][-1][1] == rtldavis.RECENT_MAX + 50


def test_a_packet_that_arrives_late_past_the_end_is_not_a_miss():
    """Arrival times jitter by a few milliseconds. A packet due just before
    the cut that arrives just after it belongs to the next record, and its
    slot goes with it: the record it left must not book that slot as missed."""
    cut = RECORDS[3] + 0.5
    slots = _slots(cut - 0.01 - 100 * LOOP_TIME, 200)
    due = min(slots, key=lambda t: abs(t - cut))
    assert due < cut
    heard = [t + 0.02 if t == due else t for t in slots]
    out = _run(heard, RECORDS)
    for rec in (RECORDS[3], RECORDS[4]):
        assert out[rec][0] == out[rec][1] == _own(heard, rec), rec


def test_packets_from_before_a_new_baseline_are_dropped_with_the_old_one():
    """The child respawns late in record 4, so that record's event sees the
    counter go backward and clears the baseline. Some of the new child's
    packets land between the record's end and that event. Then silence until
    record 5 is over. The next packet is the new baseline; the ones before it
    must not come back as record 5's last packet, where they would read as a
    second reset and cost one more record."""
    d = make_driver((4,))
    old = [(t, k + 1) for k, t in enumerate(_slots(T0 + 1.0, 120)) if t < RECORDS[3] - 30.0]
    early = [(t, k + 1) for k, t in enumerate(_slots(RECORDS[3] - 8.0, 8))]
    assert early[0][0] < RECORDS[3] + 0.5 < early[-1][0] < RECORDS[3] + DELAY
    late_times = _slots(RECORDS[4] + 4.0, 60)
    late = [(t, k + 9) for k, t in enumerate(late_times)]
    events = sorted([(t, 0, c) for t, c in old + early + late] +
                    [(r + DELAY, 1, r) for r in RECORDS[:7]])
    out = {}
    with _fake_clock() as clock:
        for t, is_event, x in events:
            clock[0] = t
            if not is_event:
                RtldavisDriver._update_stats(d, x, 0, 0, 0)
                continue
            RtldavisDriver._update_summaries(d, x)
            if d.stats['pct_good_all'] is not None:
                out[x] = (d.stats['count'][0], d.stats['max_count'][0])
            RtldavisDriver._reset_stats(d)
    assert RECORDS[3] not in out and RECORDS[4] not in out
    # record 6 is counted from the first packet after the silence. That
    # packet is the baseline, so it is not itself counted (#402).
    assert out[RECORDS[5]] == (_own(late_times, RECORDS[5]) - 1,) * 2
    assert out[RECORDS[6]] == (_own(late_times, RECORDS[6]),) * 2


def _drive(lines, records, delays=None):
    """Like _run, for (arrival time, Go's counter) lines that a test numbers
    itself, as a respawned child restarts its counter."""
    d = make_driver((4,))
    delays = delays or [DELAY] * len(records)
    events = sorted([(t, 0, c) for t, c in lines] +
                    [(r + dly, 1, r) for r, dly in zip(records, delays)])
    out = {}
    with _fake_clock() as clock:
        for t, is_event, x in events:
            clock[0] = t
            if not is_event:
                RtldavisDriver._update_stats(d, x, 0, 0, 0)
                continue
            RtldavisDriver._update_summaries(d, x)
            if d.stats['pct_good_all'] is not None:
                out[x] = (d.stats['count'][0], d.stats['max_count'][0])
            RtldavisDriver._reset_stats(d)
    return out


def test_missed_slots_booked_before_a_reset_are_not_taken_off_after_it():
    """Record 3 ends in silence and books those slots. The child respawns in
    record 4. A miss in record 5, the first one counted from the new
    baseline, must still show: the slots record 3 booked belong to the old
    baseline and come off nothing."""
    old = [(t, k + 1) for k, t in enumerate(_slots(T0 + 1.0, 120)) if t < RECORDS[2] - 10.0]
    new_times = _slots(RECORDS[3] - 20.0, 80)
    gone = min(new_times, key=lambda t: abs(t - (RECORDS[4] - 20.0)))
    new = [(t, k + 1) for k, t in enumerate(t for t in new_times if t != gone)]
    out = _drive(old + new, RECORDS[:7])
    assert out[RECORDS[2]][1] - out[RECORDS[2]][0] == 3       # the silent 10 s
    assert RECORDS[3] not in out                              # sees the reset
    assert out[RECORDS[4]][1] - out[RECORDS[4]][0] == 1
    assert out[RECORDS[5]][1] - out[RECORDS[5]][0] == 0


def test_a_slot_booked_as_missed_that_then_arrives_cannot_push_past_100():
    """With a short archive_delay the event can come before a packet that was
    due just inside the record, and the driver has already booked its slot as
    missed. When the packet turns up, the next record must not take off a
    slot it never had: count stays at or under max_count."""
    cut = RECORDS[3] + 0.5
    slots = _slots(cut - 0.01 - 100 * LOOP_TIME, 200)
    due = min(slots, key=lambda t: abs(t - cut))
    heard = [t + 0.6 if t == due else t for t in slots]       # stamped after the event
    delays = [0.55] * len(RECORDS)
    out = _run(heard, RECORDS, delays)
    assert out[RECORDS[3]][1] - out[RECORDS[3]][0] == 1       # booked too early
    assert out[RECORDS[4]][0] == out[RECORDS[4]][1]
