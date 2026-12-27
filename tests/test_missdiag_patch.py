"""DEC-0267, DEC-0268 and DEC-0269 (S246): the miss-diagnostics patch measures, and
closes the time gate's hole.

The patch does two things of different kinds, so its reach is checked twice (DEC-0216):

  1. STATIC: it touches only main.go, timegate/timegate.go and the new missdiag/
     package; main.go loses one line, the gate's old question, and every line it gains
     is on an allow-list with no `continue`, hop or timer. A positive control proves the
     audit rejects anything else. The Dockerfile's guard asserts the same counts.
  2. DYNAMIC (needs `go` and network once): the patch applies after the other six; its
     Go tests pass, and so do the earlier gates' on the new tree, among them DEC-0265's
     real time stamps asked through the new rule; synthetic misses get the names in
     docs/MISS-CAUSE-DESIGN.md from the driver's own rules; and the WHOLE decoder runs
     against a stand-in for the dongle, with and without this patch.
"""
import collections
import os
import re
import shutil
import signal
import subprocess
import tempfile
import time

import pytest

from rtldavis import CHANNELPacket, DATAPacket, miss_cause, parse_miss_diag, parse_rx_stats
from test_burstgate_patch import PATCH as BURSTGATE
from test_crcstats_patch import _pinned_tree, skip_or_fail, DUPGATE, PATCH as CRCSTATS
from test_devsel_patch import PATCH as DEVSEL
from test_reanchor_patch import PATCH as REANCHOR
from test_timegate_patch import PATCH as TIMEGATE

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATCH = os.path.join(ROOT, "patch", "rtldavis-missdiag.patch")
GO = os.path.join(ROOT, "tests", "go")
SIX = (DUPGATE, CRCSTATS, BURSTGATE, TIMEGATE, DEVSEL, REANCHOR)

FILES_OK = ("b/main.go", "b/timegate/timegate.go", "b/missdiag/missdiag.go", "b/missdiag/health.go")
GATE_ARGS = (r"offset, curTime, &gateCand\[ch\], int64\(idLoopPeriods\[actChan\[ch\]\]\), "
             r"int64\(tolerance\) \* int64\(time\.Millisecond\)\)$")
REMOVED_OK = [r"\s*verdict := timegate\.Judge\(" + GATE_ARGS]
ADDED_OK = [
    r'\s*"lheijst/rtldavis/missdiag"$',
    r"const rxStatsEvery = 60 \* time\.Second$",
    r"const chanStatsEvery = 60 \* time\.Minute$",
    r"\s*chAccepted\s+\[maxTr\]int64\s*(//.*)?$",
    r"\s*missT\s+\*missdiag\.Tracker\s*(//.*)?$",
    r"\s*rxH\s+\*missdiag\.Health\s*(//.*)?$",
    r"\s*missT = missdiag\.New\(p\.Cfg\.SampleRate, p\.Cfg\.BufferLength, "
    r"32 \* p\.Cfg\.SymbolLength, ex, int64\(chanStatsEvery\)\)$",
    r"\s*rxH = missdiag\.NewHealth\(fs, timegate\.Now\(\)\)$",
    r"\s*go rxH\.Run\(rxStatsEvery, timegate\.Now, func\(line string\) \{ log\.Print\(line\) \}\)$",
    r"\s*log\.Print\(missT\.Miss\(actChan\[expectedChanPtr\], p\.SeqToHop\(nextHopChan\), "
    r"int64\(idLoopPeriods\[actChan\[expectedChanPtr\]\]\), chNextVisits\[expectedChanPtr\], curTime\)\)$",
    r"\s*missT\.Hopped\(\)\s*(//.*)?$",
    r"\s*missT\.Feed\(p\.Demodulator\.Filtered\[1:\]\)$",
    r"\s*rxH\.Block\(block, timegate\.Now\(\)\)$",
    r"\s*for _, line := range missT\.ChanStats\(timegate\.Now\(\)\) \{$",
    r"\s*log\.Print\(line\)$",
    r"\s*\}$",
    r"\s*chAccepted\[msgIdToChan\[int\(msg\.ID\)\]\] = curTime\s*(//.*)?$",
    r"\s*missT\.Accept\(int\(msg\.ID\), actHopChanIdx, burstPos\[i\], curTime\)\s*(//.*)?$",
    r"\s*verdict := timegate\.JudgeSince\(chAccepted\[ch\], " + GATE_ARGS,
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
    """The patch from its first file header on (the message above it is prose)."""
    text = open(PATCH).read()
    return text[text.index("\n--- a/") + 1:]


def test_patch_touches_only_the_listed_files_and_adds_only_listed_lines():
    assert audit(_diff()) == []


def test_audit_rejects_control_flow_and_other_files():
    """POSITIVE CONTROL: the checker must fail on what it guards."""
    head = "--- a/main.go\n+++ b/main.go\n@@ -1 +1 @@\n"
    for bad in ("+                    if missT.Noisy() { continue }\n",
                "+                    chLastVisits[ch] = curTime\n",
                "+                nextHop <- p.SetHop(0, 0)\n",
                "+            loopTimer = time.After(loopPeriod)\n",
                "-                        continue  // read next message\n",
                "-                    curTime = timegate.Now()\n"):
        assert audit(head + bad), bad
    assert audit("--- a/vendor/x/protocol.go\n+++ b/vendor/x/protocol.go\n@@ -1 +1 @@\n+x\n")


def test_the_dockerfile_applies_it_last_and_guards_it():
    text = open(os.path.join(ROOT, "Dockerfile")).read()
    assert "COPY patch/rtldavis-missdiag.patch /tmp/rtldavis-missdiag.patch" in text
    assert text.index("rtldavis-reanchor.patch &&") < text.index("rtldavis-missdiag.patch &&") \
        < text.index("go install -buildvcs=false")
    for what, count in (("missT", 9), ("rxH", 4), (r"timegate\.JudgeSince(", 1), (r"timegate\.Judge(", 0)):
        assert """test "$(grep -c '%s' main.go)" = "%d\"""" % (what, count) in text, what


# --- dynamic -------------------------------------------------------------------

def _patched(tmp, patches=SIX + (PATCH,)):
    os.makedirs(tmp, exist_ok=True)
    d = _pinned_tree(tmp)
    for p in patches:
        r = subprocess.run(["patch", "-p1", "--batch", "--forward", "-i", p], cwd=d,
                           capture_output=True, text=True)
        assert r.returncode == 0, p + "\n" + r.stdout + r.stderr
        if p == PATCH:      # GNU patch reports fuzz 2 for dupgate, and has since DEC-0135
            assert "fuzz" not in r.stdout and "offset" not in r.stdout, r.stdout
    return d


def _go(d, *args, **env):
    r = subprocess.run(["go"] + list(args), cwd=d, capture_output=True, text=True,
                       env=dict(os.environ, **env))
    assert r.returncode == 0, r.stdout + r.stderr
    return r.stdout


def test_the_calls_sit_where_they_only_observe():
    with tempfile.TemporaryDirectory() as tmp:
        main = open(os.path.join(_patched(tmp), "main.go")).read()
    lines = main.splitlines()
    assert sum("missT" in ln for ln in lines) == 9      # the Dockerfile guard asserts the same
    assert sum("rxH" in ln for ln in lines) == 4
    assert main.count("time.Now()") == 1                # DEC-0265's clock rule still holds
    order = [main.index(s) for s in (
        "packet missed (%d)", "missT.Miss(", "if chAlarmCnts[i] > maxmissed {", "HandleNextHopChannel()",
        "parsed := p.Parse(p.Demodulate(block))", "missT.Feed(", "rxH.Block(",
        "if burstG.Copy(burstPos[i]) {", "timegate.JudgeSince(", "if verdict == timegate.Drop {",
        "lastRecMsg = seen", "if msgIdToChan[int(msg.ID)] == 9 {",
        "chAccepted[msgIdToChan[int(msg.ID)]] = curTime", "missT.Accept(",
        "chLastVisits[msgIdToChan[int(msg.ID)]] = curTime")]
    assert order == sorted(order)
    # every hop outside -startfreq's test mode is announced on the line before it
    hops = [i for i, ln in enumerate(lines) if "nextHop <- p.SetHop(" in ln]
    told = [i for i in hops if "missT.Hopped()" in lines[i - 1]]
    assert len(hops) == 5 and len(told) == 3


def test_go_tests_pass_and_the_earlier_gates_are_unchanged():
    with tempfile.TemporaryDirectory() as tmp:
        d = _patched(tmp)
        for f in ("timegate_test.go", "reanchor_test.go", "toosoon_test.go"):
            shutil.copy(os.path.join(GO, f), os.path.join(d, "timegate"))
        shutil.copy(os.path.join(GO, "timegate_crcstat_test.go"), os.path.join(d, "crcstat"))
        for f in ("burst_replay_test.go", "burstgate_test.go", "timegate_replay_test.go",
                  "reanchor_replay_test.go"):
            shutil.copy(os.path.join(GO, f), os.path.join(d, "burstgate"))
        shutil.copy(os.path.join(GO, "missdiag_test.go"), os.path.join(d, "missdiag"))
        out = _go(d, "test", "-mod=vendor", "-count=1", "-v",
                  "./timegate", "./crcstat", "./burstgate", "./missdiag")
        for name in ("TestANoiseFrameJustAfterARealOneIsDropped",
                     "TestAScheduleThatMovedToJustAfterItsSlotIsStillFollowed",
                     "TestLaterFramesAreJudgedExactlyAsBefore",
                     "TestTheSlotIsFoundByCountingSamplesAcrossMissedSlots",
                     "TestHealthReportsAndResets",
                     "TestAStepOfTheClockCostsOneSlotNotFiftyOne",
                     "TestANoiseDecodeIsDroppedAndTheStationStaysOnSchedule"):
            assert "--- PASS: %s" % name in out, name
        assert subprocess.run(["gofmt", "-l", "timegate", "missdiag"], cwd=d, capture_output=True,
                              text=True).stdout.strip() == ""

        # DEC-0265's tests again, with its real time stamps, asked through the new rule.
        path = os.path.join(d, "timegate", "reanchor_test.go")
        src = open(path).read()
        src, n = re.subn(r"\bJudge\(offset, t,", "JudgeSince(last, offset, t,", src)
        src, m = re.subn(r"\bJudge\(Offset\((\w+), last, period\)", r"JudgeSince(last, Offset(\1, last, period)", src)
        # Each list holds one accepted frame decoded twice, 2 ms apart. main.go's burst gate
        # drops the copy first; asked alone, the new rule drops it too, so 3 and not 2.
        src, k = re.subn(r"if dropped != 2 \|\|", "if dropped != 3 ||", src)
        assert (n, m, k) == (1, 3, 2)
        open(path, "w").write(src)
        _go(d, "test", "-mod=vendor", "-count=1", "./timegate")


def test_synthetic_misses_get_the_right_names():
    """The table in docs/MISS-CAUSE-DESIGN.md section 4 is the floor, with the two cases
    DEC-0269 added. Go measures, the driver's own rules name."""
    with tempfile.TemporaryDirectory() as tmp:
        d = _patched(tmp)
        shutil.copy(os.path.join(GO, "missdiag_test.go"), os.path.join(d, "missdiag"))
        out = os.path.join(tmp, "miss.txt")
        _go(d, "test", "-mod=vendor", "-count=1", "-run", "TestScenarios", "./missdiag", MISS_OUT=out)
        named = collections.defaultdict(collections.Counter)
        for row in open(out).read().splitlines():
            scenario, line = row.split("|")
            if line in ("heard", "invalid"):
                named[scenario][line] += 1
            else:
                named[scenario][miss_cause(parse_miss_diag(line))] += 1

    def share(scenario, cause, at_least):
        c = named[scenario]
        missed = sum(c.values()) - c["heard"] - c["invalid"]
        assert missed >= 40, (scenario, c)
        assert c[cause] / missed >= at_least, (scenario, c)

    assert named["nothing sent"] == {"nothing heard": 400}
    assert named["interferer -10 dB"] == {"heard": 400}
    share("weak", "weak", 1.0)
    share("interferer -3 dB", "overlap", 169 / 182)
    share("interferer equal", "overlap", 330 / 350)
    share("interferer +10 dB", "overlap", 1.0)
    share("interferer, not sent", "overlap", 282 / 400)
    # DEC-0269: these were "nothing heard" and "garbled" under the rules as first accepted.
    share("long interferer equal", "overlap", 1.0)
    share("long interferer +10 dB", "overlap", 1.0)
    share("always near the limit", "weak", 1.0)


def test_whole_program_builds_where_librtlsdr_is_available():
    if shutil.which("pkg-config") is None or subprocess.run(
            ["pkg-config", "--exists", "librtlsdr"]).returncode != 0:
        skip_or_fail("librtlsdr development files not installed (the Docker build covers this)")
    with tempfile.TemporaryDirectory() as tmp:
        _go(_patched(tmp), "build", "-mod=vendor", "-o", os.devnull, ".")


# --- the whole decoder against a stand-in for the dongle ------------------------

def _build_with_stand_in(tmp, patches):
    """The real main.go, with only the dongle's wrapper replaced. rx_stats comes every
    2 s instead of every 60 so a test can see several."""
    d = _patched(tmp, patches)
    wrapper = os.path.join(d, "vendor", "github.com", "jpoirier", "gortlsdr")
    for f in os.listdir(wrapper):
        if f.endswith(".go"):
            os.remove(os.path.join(wrapper, f))
    shutil.copy(os.path.join(GO, "fakedongle.go"), wrapper)
    main = os.path.join(d, "main.go")
    src = open(main).read()
    open(main, "w").write(src.replace("rxStatsEvery = 60 * time.Second", "rxStatsEvery = 2 * time.Second"))
    exe = os.path.join(tmp, "decoder")
    _go(d, "build", "-mod=vendor", "-o", exe, ".")
    return exe


@pytest.fixture(scope="module")
def runs():
    """Seven 12-second runs at once. The station sends packet n at 1.4 + 2.8 (n-1) s."""
    with tempfile.TemporaryDirectory() as tmp:
        old = _build_with_stand_in(os.path.join(tmp, "old"), SIX)
        new = _build_with_stand_in(os.path.join(tmp, "new"), SIX + (PATCH,))
        after = {"FAKE_NOISE_AT": "2", "FAKE_NOISE_MS": "60"}
        plan = {"hole, old": (old, after), "hole, new": (new, after),
                "noise before, new": (new, {"FAKE_NOISE_AT": "2", "FAKE_NOISE_MS": "-60"}),
                "one not sent, old": (old, {"FAKE_SKIP": "3"}),
                "one not sent, new": (new, {"FAKE_SKIP": "3"}),
                "samples stop": (new, {"FAKE_DIE_S": "3"}),
                "paused": (new, {})}
        started = {name: subprocess.Popen([exe, "-tr", "16", "-tf", "EU"], text=True,
                                          stderr=subprocess.PIPE, env=dict(os.environ, **extra))
                   for name, (exe, extra) in plan.items()}
        try:
            time.sleep(5)
            started["paused"].send_signal(signal.SIGSTOP)
            time.sleep(2.5)
            started["paused"].send_signal(signal.SIGCONT)
            time.sleep(4.5)
        finally:
            for p in started.values():
                p.kill()
        yield {name: p.communicate()[1].splitlines() for name, p in started.items()}


def _packets(lines):
    """Payload and counters of each packet handed to the driver, without the time stamp."""
    return [ln.split(" ", 1)[1] for ln in lines if " msg.ID=" in ln]


def _having(lines, text):
    return [ln for ln in lines if text in ln]


def test_a_noise_frame_just_after_a_real_one_costs_nothing(runs):
    """DEC-0268, on the whole decoder. The old build is the positive control: it books the
    noise as a packet, hops ahead of the station and hears nothing more."""
    old, new = runs["hole, old"], runs["hole, new"]
    assert any(p.startswith("04AA31771955") for p in _packets(old))
    assert len(_having(old, "packet missed")) >= 2
    assert not any(p.startswith("5403") or p.startswith("5404") for p in _packets(old))

    assert not any(p.startswith("04AA") for p in _packets(new))
    assert _having(new, "packet missed") == []
    assert [p[:4] for p in _packets(new)][:3] == ["5402", "5403", "5404"]
    dropped = _having(new, "offschedule packet: 04AA31771955")
    assert len(dropped) == 1
    assert 50 < float(re.search(r"\(([+-][\d.]+) ms\)", dropped[0]).group(1)) < 95


def test_a_noise_frame_just_before_a_real_one_still_costs_one_packet_at_most(runs):
    lines = runs["noise before, new"]
    assert _having(lines, "packet missed") == []
    assert [p[:4] for p in _packets(lines)][:3] == ["04AA", "5403", "5404"]


def test_the_measurement_changes_nothing_that_is_accepted_or_hopped_on(runs):
    old, new = runs["one not sent, old"], runs["one not sent, new"]

    def path(lines):
        return [re.sub(r"^\S+ ", "", ln) for ln in lines
                if " msg.ID=" in ln or " Hop: " in ln or "packet missed" in ln]
    assert len(_packets(old)) == 2 and path(old) == path(new)


def test_a_packet_that_was_not_sent_is_named(runs):
    lines = runs["one not sent, new"]
    after_miss = lines[lines.index(_having(lines, "packet missed")[0]) + 1]
    d = parse_miss_diag(after_miss)
    assert (d["id"], d["ch"]) == (4, 4)
    assert miss_cause(d) == "nothing heard"


def test_rx_stats_goes_on_when_the_samples_stop(runs):
    lines = runs["samples stop"]
    stats = [parse_rx_stats(ln) for ln in _having(lines, "rx_stats:")]
    assert len(stats) >= 5 and None not in stats
    assert stats[0]["samples"] > 0.95 * stats[0]["expected"]
    assert [s["samples"] for s in stats[-3:]] == [0, 0, 0]
    assert stats[-1]["gap_ms"] > 6000 and stats[-1]["late_ms"] < 1000
    assert "rx_stats:" in lines[-1]         # the main loop prints nothing more


def test_a_paused_process_shows_as_a_late_report_and_lost_samples(runs):
    lines = runs["paused"]
    assert max(parse_rx_stats(ln)["late_ms"] for ln in _having(lines, "rx_stats:")) >= 1000
    missed = [parse_miss_diag(ln) for ln in _having(lines, "miss_diag:")]
    assert missed and miss_cause(missed[0]) == "samples lost"


def test_the_driver_takes_the_new_lines_for_nothing_else(runs):
    """A line of the new kinds must not look like a packet or a hop to the driver."""
    lines = [ln for name in runs for ln in runs[name]
             if "miss_diag:" in ln or "rx_stats:" in ln]
    lines.append("20:34:45.005275 chan_stats: id=4 usual/noise 0:-6.1/-34.0,38:-6.3/-")
    assert len(lines) > 10
    for ln in lines:
        assert not DATAPacket.IDENTIFIER.search(ln) and not CHANNELPacket.IDENTIFIER.search(ln)
