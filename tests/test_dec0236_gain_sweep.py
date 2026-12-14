"""DEC-0236 amendment (S216): the gain sweep's scoring and pick, run on synthetic data.

The script's two awk programs are cut out of `ops/dec0236_gain_sweep.sh` and run here as they
are, so the tests exercise the shipped text, not a copy. Needs only `awk` and `bash` (the NAS
runs gawk; macOS and CI run their own awk, which also checks the programs stay portable).
"""
import os
import re
import subprocess

SCRIPT = os.path.join(os.path.dirname(__file__), '..', 'ops', 'dec0236_gain_sweep.sh')
TEXT = open(SCRIPT).read()


def _awk_programs():
    # the two single-quoted awk programs: the scorer and the picker
    return re.findall(r"awk (?:-F'\\t' |-v t0=\"\$t0\" -v settle=\"\$SETTLE\" )'(.*?)'", TEXT, re.S)


SCORE, PICK = _awk_programs()


def score(lines, t0, settle=150):
    r = subprocess.run(['awk', '-v', 't0=' + t0, '-v', 'settle=%d' % settle, SCORE],
                       input='\n'.join(lines) + '\n', capture_output=True, text=True, check=True)
    return tuple(int(x) for x in r.stdout.split())


def pick(rows):
    tsv = ''.join('%d\t%d\t00:00:00\t0\t%d\n' % row for row in rows)
    r = subprocess.run(['awk', '-F', '\t', PICK], input=tsv, capture_output=True, text=True,
                       check=True)
    return int(r.stdout.strip())


def frame(t, hexs='5400C4FF7100FB6B'):
    return '%s %s 2 0 0 0 0 msg.ID=4' % (t, hexs)


def test_two_programs_found():
    assert 'sod(' in SCORE and 'median' in PICK


def test_score_counts_frames_and_the_settled_ones():
    lines = ['01:00:05.000001 TRANSMITTER 4 SEEN',
             frame('01:00:10.000000'),                 # before the settle
             frame('01:02:30.000000'),                 # exactly 150 s: scored
             frame('01:05:59.999999'),
             '01:03:00.000000 duplicate packet: 5400C4FF7100FB6B',
             '01:03:01.000000 crc_stats: crc_fail=250 near=1',
             frame('01:04:00.000000', '5400C4FF7100FB6'),   # 15 hex: not a frame
             frame('01:04:00.00000')]                       # 5-digit fraction: not a frame
    assert score(lines, '01:00:00') == (3, 2)


def test_score_handles_midnight():
    assert score([frame('23:59:00.000000'), frame('00:03:00.000000')], '23:58:00') == (2, 1)


def test_pick_highest_median():
    rows = [(r, g, s) for r in (1, 2, 3) for g, s in ((0, 300), (207, 200), (297, 100),
                                                         (372, 50), (445, 40))]
    assert pick(rows) == 0


def test_pick_median_ignores_one_bad_block():
    # 207's one great block (a fluke) must not beat 0's steadier median
    rows = [(1, 0, 250), (2, 0, 240), (3, 0, 260),
            (1, 207, 900), (2, 207, 100), (3, 207, 120),
            (1, 372, 10), (2, 372, 10), (3, 372, 10)]
    assert pick(rows) == 0


def test_pick_tie_within_five_percent_goes_nearest_372():
    rows = [(r, g, s) for r in (1, 2, 3) for g, s in ((0, 200), (297, 192), (445, 191))]
    assert pick(rows) == 445        # 191 >= 0.95*200; |445-372| = 73 < |297-372| = 75


def test_pick_outside_five_percent_is_not_a_tie():
    rows = [(r, g, s) for r in (1, 2, 3) for g, s in ((0, 200), (372, 189))]
    assert pick(rows) == 0
