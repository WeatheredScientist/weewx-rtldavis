"""DEC-0276 (S255): a new decoder starts on the hop schedule the driver hands it.

  1. STATIC: the patch touches only main.go and the new resume/ package; main.go loses three
     lines (each comes back with one more condition), and every line it gains is listed here.
     A positive control proves the audit rejects anything else.
  2. DYNAMIC (needs `go` and network once): the patch applies after the other seven, its Go
     tests pass, and the WHOLE decoder runs against a stand-in for the dongle
     (docs/RESTART-REFILL-DESIGN.md section 6, test 1). The silence before the start is not
     waited for: the stand-in's station is put where it would be after it.
"""
import os
import re
import shutil
import subprocess
import tempfile
import time

import pytest

from test_missdiag_patch import GO, PATCH as MISSDIAG, SIX, _build_with_stand_in, _go, _having, _patched

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATCH = os.path.join(ROOT, "patch", "rtldavis-resume.patch")
EIGHT = SIX + (MISSDIAG, PATCH)
FILES_OK = ("b/main.go", "b/resume/resume.go")

REMOVED_OK = [
    r"\s*if chAlarmCnts\[i\] > maxmissed \{$",
    r"\s*verdict := timegate\.JudgeSince\(.*, int64\(tolerance\) \* int64\(time\.Millisecond\)\)$",
]
ADDED_OK = [
    r'\s*"lheijst/rtldavis/resume"$',
    r"\s*chResumed\s+\[maxTr\]bool\s*//.*$",
    r"\s*startTime\s+= timegate\.Now\(\) //.*$",
    r'\s*if hint := os\.Getenv\("RTLDAVIS_RESUME"\); hint != "" && !testFreq \{$',
    r"\s*frames, err := resume\.Parse\(hint, actChan\[0:maxChan\], maxFreq\)$",
    r"\s*if err != nil \{$",
    r'\s*log\.Printf\("resume: .*$',
    r"\s*\} else \{$",
    r"\s*for i, f := range frames \{$",
    r"\s*chLastVisits\[i\] = startTime - f\.Age$",
    r"\s*chLastHops\[i\] = p\.HopToSeq\(f\.Channel\)$",
    r"\s*chResumed\[i\] = true$",
    r"\s*chResumed\[(i|ch)\] = false$",
    r"\s*if chResumed\[(i|ch)\] \{$",
    r"\s*initTransmitrs = false$",
    r"\s*curTime = timegate\.Now\(\)$",
    # the five lines that start every hop, as main.go has them twice already
    r"\s*HandleNextHopChannel\(\)$",
    r"\s*nextHopChan = chNextHops\[expectedChanPtr\]$",
    r"\s*nextHopTran = actChan\[expectedChanPtr\]$",
    r"\s*loopPeriod = time\.Duration\(chNextVisits\[expectedChanPtr\] - curTime \+ "
    r"int64\(62500 \* time\.Microsecond\) \+ int64\(\(receiveWindow \+ ex\) \* 1000000\)\)$",
    r"\s*loopTimer = time\.After\(loopPeriod\)$",
    r"\s*missT\.Hopped\(\)  // DEC-0267$",
    r"\s*nextHop <- p\.SetHop\(nextHopChan, nextHopTran\)$",
    r"\s*if chAlarmCnts\[i\] > maxmissed \|\| resume\.GiveUp\(chResumed\[i\], chAlarmCnts\[i\]\) \{$",
    r"\s*verdict := timegate\.JudgeSince\(.*, resume\.Tolerance\(chResumed\[ch\], "
    r"int64\(tolerance\) \* int64\(time\.Millisecond\)\)\)$",
    r"\s*\}$",
]


def audit(patch_text):
    """Return a list of violations in a unified diff."""
    problems, current = [], None
    for line in patch_text.splitlines():
        if line.startswith("+++ "):
            current = line[4:].strip()
            if current not in FILES_OK:
                problems.append("touches %s" % current)
            continue
        if line.startswith("--- ") or line.startswith("@@") or current != "b/main.go":
            continue
        body = line[1:]
        if line.startswith("-"):
            if not any(re.fullmatch(p, body) for p in REMOVED_OK):
                problems.append("removes: %r" % body)
        elif line.startswith("+") and body.strip() and not body.strip().startswith("//"):
            if not any(re.fullmatch(p, body) for p in ADDED_OK):
                problems.append("adds to main.go: %r" % body)
    return problems


def _diff():
    text = open(PATCH).read()
    return text[text.index("\n--- a/") + 1:]


def test_patch_touches_only_the_listed_files_and_adds_only_listed_lines():
    assert audit(_diff()) == []


def test_audit_rejects_other_changes():
    """POSITIVE CONTROL: the checker must fail on what it guards."""
    head = "--- a/main.go\n+++ b/main.go\n@@ -1 +1 @@\n"
    for bad in ("+                    if chResumed[ch] { continue }\n",
                "+                    chLastVisits[ch] = curTime\n",
                "+                tolerance = 350\n",
                "-                    initTransmitrs = true\n"):
        assert audit(head + bad), bad
    assert audit("--- a/timegate/timegate.go\n+++ b/timegate/timegate.go\n@@ -1 +1 @@\n+x\n")


def test_the_dockerfile_applies_it_last_and_guards_it():
    text = open(os.path.join(ROOT, "Dockerfile")).read()
    assert "COPY patch/rtldavis-resume.patch /tmp/rtldavis-resume.patch" in text
    assert text.index("rtldavis-missdiag.patch &&") < text.index("rtldavis-resume.patch &&") \
        < text.index("go install -buildvcs=false")
    with tempfile.TemporaryDirectory() as tmp:
        main = open(os.path.join(_patched(tmp, EIGHT), "main.go")).read().splitlines()
    for what, count in (("chResumed", 8), ("RTLDAVIS_RESUME", 3), (r"resume\.Tolerance(", 1),
                        (r"resume\.GiveUp(", 1)):
        assert sum(what.replace("\\", "") in ln for ln in main) == count, what
        assert """test "$(grep -c '%s' main.go)" = "%d\"""" % (what, count) in text, what


def test_go_tests_pass():
    with tempfile.TemporaryDirectory() as tmp:
        d = _patched(tmp, EIGHT)
        shutil.copy(os.path.join(GO, "resume_test.go"), os.path.join(d, "resume"))
        out = _go(d, "test", "-mod=vendor", "-count=1", "-v", "./resume")
        assert out.count("--- PASS") == 4
        assert subprocess.run(["gofmt", "-l", "resume"], cwd=d, capture_output=True,
                              text=True).stdout.strip() == ""


# --- the whole decoder against a stand-in for the dongle ------------------------

PATTERN = [0, 2, 4, 1, 3]       # EU: the channels in the order the station visits them


def _after(silence_ms, tx=4, off_ms=0, place=2, suffix=""):
    """The stand-in's settings for a station last heard SILENCE_MS before the start, at PLACE
    in the pattern, and now OFF_MS off its schedule; and the hint a driver would give."""
    period = 2562.5 + 62.5 * tx
    n = 1
    while -silence_ms + n * period + off_ms < 500:       # the first packet the decoder can catch
        n += 1
    first = -silence_ms + n * period + off_ms
    return ({"FAKE_FIRST_MS" + suffix: str(first), "FAKE_FIRST_POS" + suffix: str((place + n) % 5)},
            "%d:%d:%d" % (tx, PATTERN[place], silence_ms), first)


@pytest.fixture(scope="module")
def runs():
    """Sixteen runs at once. Each gives its first packet's due time and the decoder's log."""
    plan = {}

    def add(name, env, hint=None, first=None, seconds=8, tr="16"):
        env = dict(env, **({"RTLDAVIS_RESUME": hint} if hint is not None else {}))
        plan[name] = (env, first, seconds, tr)

    for silence in (3000, 60000, 600000, 3599000):
        add("%d ms" % silence, *_after(silence))
    for off in (218, -218, 340):
        add("off %d" % off, *_after(3599000, off_ms=off))
    env, hint, first = _after(60000)
    add("no hint", env, None, first, 22)
    add("wrong channel", env, "4:%d:60000" % PATTERN[3], first, 43)
    env, hint, first = _after(3600000)
    add("too old", env, hint, first, 22)
    add("nonsense", env, "4:x", first, 6)
    env, hint, first = _after(60000, off_ms=-1300)
    add("half a slot early", env, hint, first, 12)
    env, hint, first = _after(60000, off_ms=1300)
    add("half a slot late", env, hint, first, 43)
    a, b = _after(1200000), _after(1201000, tx=0, place=4, suffix="2")
    two = dict(a[0], FAKE_ID2="0", **b[0])
    add("two", two, a[1] + "," + b[1], max(a[2], b[2]), 12, "17")
    add("two, one hint", two, a[1], None, 12, "17")
    add("two, one wrong", two, a[1] + ",0:%d:1201000" % PATTERN[0], None, 43, "17")

    with tempfile.TemporaryDirectory() as tmp:
        exe = _build_with_stand_in(tmp, EIGHT)
        clean = {k: v for k, v in os.environ.items() if k != "RTLDAVIS_RESUME"}
        logs, started = {}, {}
        for name, (env, _, _, tr) in plan.items():
            logs[name] = open(os.path.join(tmp, name + ".log"), "w+")
            started[name] = (time.time(), subprocess.Popen(
                [exe, "-tr", tr, "-tf", "EU"], stderr=logs[name], env=dict(clean, **env)))
        try:
            for name in sorted(plan, key=lambda n: plan[n][2]):
                t0, process = started[name]
                time.sleep(max(0, t0 + plan[name][2] - time.time()))
                process.kill()
                process.wait()
        finally:
            for _, process in started.values():
                process.kill()
        out = {}
        for name, f in logs.items():
            f.seek(0)
            out[name] = (plan[name][1], f.read().splitlines())
            f.close()
        yield out


def _at(line):
    h, m, s = line.split(" ", 1)[0].split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def _since_start(lines, text):
    """Seconds from the decoder's first line to its first line holding TEXT, or None."""
    found = _having(lines, text)
    return (_at(found[0]) - _at(lines[0])) % 86400 if found else None


def _payloads(lines, tx=4):
    return [ln.split(" ")[1][:4] for ln in lines if " msg.ID=%d" % tx in ln]


@pytest.mark.parametrize("name", ["3000 ms", "60000 ms", "600000 ms", "3599000 ms",
                                  "off 218", "off -218", "off 340"])
def test_the_first_packet_the_station_sends_is_heard(runs, name):
    first, lines = runs[name]
    assert _payloads(lines)[:2] == ["5401", "5402"], lines
    assert _since_start(lines, "msg.ID=4") == pytest.approx(first / 1000.0, abs=0.25)
    assert _having(lines, "packet missed") == [] and _having(lines, "SEEN") == []
    off = float(re.search(r"heard ([+-][\d.]+) ms off after 0 missed",
                          _having(lines, "resume: ID:4 heard")[0]).group(1))
    want = float(name.split()[1]) if name.startswith("off") else 0
    assert off == pytest.approx(want, abs=30)


def test_without_a_hint_it_waits_as_before(runs):
    """Also the control for the tests above: the same station, up to five slots later."""
    first, lines = runs["no hint"]
    assert _having(lines, "resume:") == [] and _having(lines, "TRANSMITTER 4 SEEN")
    assert "5401" not in _payloads(lines) and _payloads(lines)


@pytest.mark.parametrize("name,why", [("too old", "last frame 3600 s ago"), ("nonsense", "cannot read")])
def test_a_hint_it_cannot_use_changes_nothing(runs, name, why):
    lines = runs[name][1]
    assert [ln.split(" ", 1)[1] for ln in _having(lines, "resume:")] == [
        "resume: not used: " + (("transmitter 4: " + why) if name == "too old" else 'cannot read "4:x"')]
    if name == "too old":
        assert _having(lines, "TRANSMITTER 4 SEEN")


@pytest.mark.parametrize("name", ["wrong channel", "half a slot late"])
def test_a_wrong_schedule_costs_less_than_25_seconds(runs, name):
    lines = runs[name][1]
    assert 20 < _since_start(lines, "resume: ID:4 not heard, back to the init") < 25
    assert _since_start(lines, "msg.ID=4") < 25 + 6 * 2.8125
    assert len(_having(lines, "packet missed")) == 8


def test_a_station_that_is_early_is_put_right_by_the_time_gate(runs):
    """The decoder is on the channel already, so the packet is heard but refused; the next one
    confirms it (DEC-0265). That costs one packet and no wait."""
    lines = runs["half a slot early"][1]
    assert _having(lines, "offschedule packet: 5401") and _having(lines, "reanchor packet: 5402")
    assert _payloads(lines)[:2] == ["5402", "5403"]


def test_two_transmitters_are_both_heard_at_once(runs):
    first, lines = runs["two"]
    assert _payloads(lines, 4)[:2] == ["5401", "5402"] and _payloads(lines, 0)[:2] == ["5001", "5002"]
    assert _having(lines, "SEEN") == []


def test_two_transmitters_need_two_hints(runs):
    lines = runs["two, one hint"][1]
    assert _having(lines, "resume: not used: no frame of transmitter 0")
    assert _having(lines, "SEEN")


def test_one_wrong_hint_of_two_falls_back_too(runs):
    lines = runs["two, one wrong"][1]
    assert _payloads(lines, 4)[0] == "5401"
    assert _since_start(lines, "resume: ID:0 not heard, back to the init") < 25
    assert _having(lines, "ALL TRANSMITTERS SEEN") and _payloads(lines, 0)
