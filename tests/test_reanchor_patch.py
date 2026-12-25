"""DEC-0265 (S242): the re-anchor patch moves the schedule's clock and lets the gate follow
a schedule that moved.

This patch changes when the time gate drops a frame and which clock every schedule
time is read from, so its reach is checked like the other decoder patches (DEC-0216):

  1. STATIC: the patch touches only main.go and timegate/timegate.go; every line it
     removes from main.go is a read of the host's clock or the old gate test, and
     every line it adds is on an allow-list. It adds no `continue`, no hop and no
     timer. A positive control proves the audit rejects anything else. The
     Dockerfile's guard and this file assert the same counts.
  2. DYNAMIC (needs `go` and network once): the patch applies after the other five
     to the pinned source; the Go tests pass, including a replay of the decoder's
     own time stamps from 2026-12-06 and of moved frames through the real
     Demodulate and Parse; where librtlsdr headers exist the whole program builds.
"""
import os
import re
import shutil
import subprocess
import tempfile

from test_burstgate_patch import PATCH as BURSTGATE
from test_crcstats_patch import _pinned_tree, skip_or_fail, DUPGATE, PATCH as CRCSTATS
from test_devsel_patch import PATCH as DEVSEL
from test_timegate_patch import PATCH as TIMEGATE

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATCH = os.path.join(ROOT, "patch", "rtldavis-reanchor.patch")
GO = os.path.join(ROOT, "tests", "go")
DOCKERFILE = os.path.join(ROOT, "Dockerfile")

REMOVED_OK = [
    '                    curTime = time.Now().UnixNano()',
    '                curTime = time.Now().UnixNano()',
    '                crcT.Fail(ft, nextHopChan)',
    '            if line, ok := crcT.Report(time.Now().UnixNano()); ok {',
    '                    if timegate.Off(offset, int64(tolerance) * int64(time.Millisecond)) {',
]
ADDED_OK = [
    r'\s*gateCand\s+\[maxTr\]int64\s*(//.*)?$',
    r'\s*curTime = timegate\.Now\(\)\s*(//.*)?$',
    r'\s*gateCand\[i\] = 0$',
    r'\s*crcT\.Fail\(timegate\.FromWall\(ft\), nextHopChan\)$',
    r'\s*if line, ok := crcT\.Report\(timegate\.Now\(\)\); ok \{$',
    r'\s*verdict := timegate\.Judge\(offset, curTime, &gateCand\[ch\], '
    r'int64\(idLoopPeriods\[actChan\[ch\]\]\), int64\(tolerance\) \* int64\(time\.Millisecond\)\)$',
    r'\s*if verdict == timegate\.Drop \{$',
    r'\s*if verdict == timegate\.Reanchor \{$',
    r'\s*log\.Printf\("reanchor packet: %02X \(%\+\.1f ms\)", msg\.Data, '
    r'float64\(offset\) / float64\(time\.Millisecond\)\)$',
    r'\s*\}$',
]


def audit(patch_text):
    """Return a list of violations in a unified diff."""
    problems, current = [], None
    for line in patch_text.splitlines():
        if line.startswith("+++ "):
            current = line[4:].strip()
            if current not in ("b/main.go", "b/timegate/timegate.go"):
                problems.append("touches %s" % current)
            continue
        if line.startswith("--- ") or line.startswith("@@") or current != "b/main.go":
            continue
        if line.startswith("-"):
            if line[1:] not in REMOVED_OK:
                problems.append("removes: %r" % line[1:])
        elif line.startswith("+"):
            body = line[1:]
            if not body.strip() or body.strip().startswith("//"):
                continue
            if not any(re.fullmatch(p, body) for p in ADDED_OK):
                problems.append("adds to main.go: %r" % body)
    return problems


def _diff():
    """The patch from its first file header on (the message above it is prose)."""
    text = open(PATCH).read()
    return text[text.index("\n--- a/") + 1:]


def test_patch_touches_only_the_listed_files_and_adds_only_listed_lines():
    assert audit(_diff()) == []


def test_no_new_drop_no_hop_and_no_timer():
    """The one `continue` of the gate is DEC-0229's; this patch only changes the test
    in front of it. Accepting the confirming frame uses the accept path that exists."""
    added = [ln[1:] for ln in _diff().split("+++ b/main.go", 1)[1].splitlines()
             if ln.startswith("+")]
    assert sum("continue" in ln for ln in added) == 0
    assert sum("nextHop <-" in ln or "loopTimer" in ln or "HandleNextHopChannel" in ln
               or "chLastVisits" in ln or "chAlarmCnts" in ln or "initTransmitrs" in ln
               for ln in added) == 0


def test_audit_rejects_control_flow_and_other_files():
    """POSITIVE CONTROL: the checker must fail on what it guards."""
    bad = ("--- a/main.go\n+++ b/main.go\n@@ -1 +1 @@\n"
           "+                    if verdict == timegate.Reanchor { continue }\n")
    assert any("adds to main.go" in p for p in audit(bad))
    bad2 = ("--- a/main.go\n+++ b/main.go\n@@ -1 +1 @@\n"
            "-                        continue  // read next message\n")
    assert any("removes" in p for p in audit(bad2))
    bad3 = ("--- a/vendor/x/protocol.go\n+++ b/vendor/x/protocol.go\n@@ -1 +1 @@\n+x\n")
    assert any("touches" in p for p in audit(bad3))
    bad4 = ("--- a/main.go\n+++ b/main.go\n@@ -1 +1 @@\n"
            "+                        chLastVisits[ch] = curTime\n")
    assert any("adds to main.go" in p for p in audit(bad4))


def test_the_driver_recognizes_the_line_go_prints():
    """Go's format string and the driver's marker are two sides of one contract."""
    assert 'log.Printf("reanchor packet: %02X (%+.1f ms)"' in open(PATCH).read()
    assert '"reanchor packet:" in _line' in open(os.path.join(ROOT, "rtldavis.py")).read()


def test_the_decoders_clock_is_the_monotonic_one():
    """No Go test can step the host's clock, so the source is pinned: Now is the start
    time plus time.Since, which Go measures on the monotonic clock."""
    text = open(PATCH).read()
    assert "+var started = time.Now()" in text
    assert "+\treturn started.UnixNano() + int64(time.Since(started))" in text


def test_the_dockerfile_applies_it_last_and_guards_it():
    text = open(DOCKERFILE).read()
    assert "COPY patch/rtldavis-reanchor.patch /tmp/rtldavis-reanchor.patch" in text
    assert text.index("rtldavis-devsel.patch &&") < text.index("rtldavis-reanchor.patch &&") \
        < text.index("go install -buildvcs=false")
    for guard in ("""test "$(grep -c 'timegate\\.Now()' main.go)" = "3\"""",
                  """test "$(grep -c 'timegate\\.Judge(' main.go)" = "1\"""",
                  """test "$(grep -c 'time\\.Now()' main.go)" = "1\"""",
                  """test "$(grep -c 'timegate\\.Off(' main.go)" = "0\""""):
        assert guard in text, guard


# --- dynamic -------------------------------------------------------------------

def _patched(tmp):
    d = _pinned_tree(tmp)
    for p in (DUPGATE, CRCSTATS, BURSTGATE, TIMEGATE, DEVSEL, PATCH):
        r = subprocess.run(["patch", "-p1", "--batch", "--forward", "-i", p], cwd=d,
                           capture_output=True, text=True)
        assert r.returncode == 0, p + "\n" + r.stdout + r.stderr
    return d


def test_every_schedule_time_comes_from_the_decoders_clock():
    """After the patch main.go reads the host's clock once, to seed rand; the gate asks
    Judge, after the burst gate and before anything is booked; a re-init clears the
    candidate. The Dockerfile guard asserts the same counts."""
    with tempfile.TemporaryDirectory() as tmp:
        main = open(os.path.join(_patched(tmp), "main.go")).read()
        assert main.count("time.Now()") == 1 and "rand.Seed(time.Now().UnixNano())" in main
        assert main.count("timegate.Now()") == 3
        assert main.count("timegate.Judge(") == 1 and main.count("timegate.Off(") == 0
        assert main.count("timegate.FromWall(") == 1
        assert main.count("curTime = ") == 2          # both are timegate.Now()
        assert main.count("curTime = timegate.Now()") == 2
        order = [main.index(s) for s in (
            "if burstG.Copy(burstPos[i]) {",
            "; !initTransmitrs && ch != 9 {",
            "verdict := timegate.Judge(",
            "if verdict == timegate.Drop {",
            "crcT.OffSched()",
            "continue  // read next message\n                    }\n"
            "                    if verdict == timegate.Reanchor {",
            "lastRecMsg = seen",
            "crcT.Accept(curTime)",
            "chAlarmCnts[msgIdToChan[int(msg.ID)]] = 0",
            "chLastVisits[msgIdToChan[int(msg.ID)]] = curTime",
        )]
        assert order == sorted(order)
        reinit = main.index("chLastVisits[i] = 0")
        assert reinit < main.index("gateCand[i] = 0") < main.index("totInit++")
        assert main.count("burstG") == 8 and main.count("crcT") == 5   # untouched


def test_patch_applies_after_the_others_and_the_go_tests_pass():
    with tempfile.TemporaryDirectory() as tmp:
        d = _patched(tmp)
        for f in ("timegate_test.go", "reanchor_test.go"):
            shutil.copy(os.path.join(GO, f), os.path.join(d, "timegate"))
        shutil.copy(os.path.join(GO, "timegate_crcstat_test.go"), os.path.join(d, "crcstat"))
        for f in ("burst_replay_test.go", "burstgate_test.go", "timegate_replay_test.go",
                  "reanchor_replay_test.go"):
            shutil.copy(os.path.join(GO, f), os.path.join(d, "burstgate"))
        r = subprocess.run(["go", "test", "-mod=vendor", "-count=1", "-v",
                            "./timegate", "./crcstat", "./burstgate"], cwd=d,
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
        for name in ("TestAStepOfTheClockCostsOneSlotNotFiftyOne",
                     "TestADriftOfTheClockCostsTwoSlotsNotTwentySeven",
                     "TestALoneNoiseFrameIsStillDropped",
                     "TestJudge",
                     "TestTheDecodersClockNeverRunsBackwardAndStartsOnTheHostsClock",
                     "TestAScheduleThatMovesIsFollowedFromItsSecondFrame",
                     "TestANoiseDecodeIsStillDroppedWhenTwoOffScheduleFramesCanReanchor",
                     "TestTwoNoiseDecodesThatDisagreeAreBothDropped",
                     # the gate's own tests from DEC-0229 still pass on the patched tree
                     "TestANoiseDecodeIsDroppedAndTheStationStaysOnSchedule",
                     "TestOffSchedIsReportedAndResets"):
            assert "--- PASS: %s" % name in r.stdout, name
        gofmt = subprocess.run(["gofmt", "-l", "timegate"], cwd=d, capture_output=True, text=True)
        assert gofmt.stdout.strip() == "", gofmt.stdout


def test_whole_program_builds_where_librtlsdr_is_available():
    if shutil.which("pkg-config") is None or subprocess.run(
            ["pkg-config", "--exists", "librtlsdr"]).returncode != 0:
        skip_or_fail("librtlsdr development files not installed (the Docker build covers this)")
    with tempfile.TemporaryDirectory() as tmp:
        d = _patched(tmp)
        r = subprocess.run(["go", "build", "-mod=vendor", "-o", os.devnull, "."], cwd=d,
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
