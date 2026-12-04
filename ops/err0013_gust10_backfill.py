#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""ERR-0013 backfill: apply DEC-0251's Envoy correction to the stored windGust10 (#620).

Before v2.5.0 (prod 2026-12-02 23:03:03 ET) the driver stored message 9's gust raw, while every
published speed goes through the Envoy table. This script gives each affected archive row and
InfluxDB point the value the fixed driver would have stored, as far as the archive's own data
allows. Design, error bound and the rule: docs/ERR0013-GUST10-BACKFILL-DESIGN.md.

THE RULE (per archive row from 2026-10-28 16:30 UTC up to, not including, v2.5.0's start)
    raw    = the stored windGust10, an integer mph
    angle  = the direction of the strongest per-minute windGust in the 10 minutes up to and
             including this record (its windGustDir); else this record's windDir; else none
    target = round(calc_wind_speed_ec(raw, raw_angle(angle)))   (the driver's own function,
             imported, not copied); with no angle, the table's most common offset for that raw
Only `windGust10` changes in the archive: no other column derives from it. Its daily summary
(archive_day_windGust10) is rebuilt for the affected local days.

SAFE TO RE-RUN. Targets are computed from the ORIGINAL values, which the first apply saves
before any write (snapshot CSV); a re-run reads them back instead of re-deriving from rows it
has already changed, so a half-done run never adds the offset twice. Every write is keyed on
"the cell still holds the original", and a cell that holds neither the original nor the target
stops the run.

MODES
    default / --dry-run   read-only: counts, offset and error-bound histograms, a before/after
                          sample, the InfluxDB cross-check when reachable. Writes nothing.
    --apply               snapshot, then InfluxDB, then the archive (one transaction), then the
                          daily summaries, then a readback that decides PASS or FAIL.

RUNNING IT (prod is the live container; the archive is its bind mount, mode rw)
    dry run, no write, from the repo root:
      cat ops/err0013_gust10_backfill.py | marvinctl --tenant weewx exec weewx-rtldavis-v2 -- /opt/weewx-venv/bin/python3 - --dry-run
    apply (Class C: the owner runs it, or mints the token in chat):
      cat ops/err0013_gust10_backfill.py | marvinctl --tenant weewx exec weewx-rtldavis-v2 -- /opt/weewx-venv/bin/python3 - --apply
    The tenant key needs no password and no sudo: the process runs as t-weewx (996:986), the
    archive's owner. InfluxDB server, org, bucket and token come from the container's own
    weewx.conf and are never printed. `--no-influx` skips InfluxDB entirely (dry runs from
    `marvinctl exec-ro`, which has no network; pass `--db <host path>` there).

Never pass this script a secret on the command line; it reads none from argv.
"""
from __future__ import annotations

import argparse
import collections
import csv
import datetime as dt
import hashlib
import io
import os
import sqlite3
import subprocess
import sys
import urllib.error
import urllib.request
from typing import Optional

try:  # in the container the driver is the venv's `user` package; on a dev box, the repo root
    from user.rtldavis import calc_wind_speed_ec  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover - exercised by the unit tests
    from rtldavis import calc_wind_speed_ec

DB_PATH = '/opt/weewx-data/archive/weewx.sdb'
CONF_PATH = '/opt/weewx-data/weewx.conf'
OUT_DIR = '/opt/weewx-data/corrections/err0013'
WEECTL = '/opt/weewx-venv/bin/weectl'
TZ_NAME = 'America/New_York'

# The first archive record that carried windGust10 (DEC-0224): 2026-10-28 16:30:00 UTC.
START_TS = 1793205000
# v2.5.0 went live 2026-12-02 23:03:03 ET = 2026-12-03 04:03:03 UTC. The 23:03 record was never
# written (one missed record), so no row straddles the cut: every row before this is raw.
CUTOFF_TS = 1796270583
WINDOW_S = 540            # the record's own minute plus the 9 before it: ten records
ANGLE_SPREAD = 12         # raw-angle units either side, for the error bound (about 17 degrees)
MAX_RAW_MPH = 150
QC_FIELD = 'windGust10_ec_qc'   # sparse flag on corrected InfluxDB points, like rain_qc (DEC-0032); a FLOAT, as every
# existing *_qc is. A NEW name: InfluxDB types fields per shard, and windGust10_qc is a float in
# the sibling cleanup's shard but an integer in the shards my first attempt reached (422 each way)
FIELD = 'windGust10_mph'
SERIES = 'record,binding=archive'
BATCH = 500
SAMPLE = 6


class Fatal(SystemExit):
    def __init__(self, msg: str):
        super().__init__('FATAL: ' + msg)


# ── the rule (pure, unit-tested) ─────────────────────────────────────────────

def raw_angle(deg: float) -> int:
    """The ISS's raw direction byte for an archived degree value (driver's 'pro' formula,
    inverted), folded to the table's 0..128 half the way calc_wind_speed_ec folds it."""
    a = (deg - 9.0) * 253.0 / 342.0 + 1.0
    a = min(max(a, 0.0), 255.0)
    if a > 128:
        a = 256 - a
    return int(round(a))


def _ec(raw: int, angle: int) -> int:
    return int(round(calc_wind_speed_ec(raw, angle)))


def modal_offset(raw: int) -> int:
    """With no direction at all: the offset most angles give for this raw speed (ties go low)."""
    counts = collections.Counter(_ec(raw, a) - raw for a in range(0, 129))
    best = max(counts.values())
    return min(o for o, c in counts.items() if c == best)


def spread_at(raw: int, angle: Optional[int]) -> int:
    """The error bound for one row: how far apart the table's answers are across the angles the
    packet's own direction could plausibly have been (the chosen one +-ANGLE_SPREAD). With no
    angle, across every angle."""
    if angle is None:
        lo_a, hi_a = 0, 128
    else:
        lo_a, hi_a = max(0, angle - ANGLE_SPREAD), min(128, angle + ANGLE_SPREAD)
    vals = [_ec(raw, a) for a in range(lo_a, hi_a + 1)]
    return max(vals) - min(vals)


class Row:
    __slots__ = ('ts', 'g10', 'gust', 'gustdir', 'winddir')

    def __init__(self, ts, g10, gust, gustdir, winddir):
        self.ts, self.g10, self.gust, self.gustdir, self.winddir = ts, g10, gust, gustdir, winddir


class Plan:
    __slots__ = ('ts', 'raw', 'target', 'source', 'spread')

    def __init__(self, ts, raw, target, source, spread):
        self.ts, self.raw, self.target, self.source, self.spread = ts, raw, target, source, spread


def choose_angle(row: Row, window: list[Row]) -> tuple[Optional[int], str]:
    best = None
    for w in window:
        if w.gust is not None and w.gustdir is not None and (best is None or w.gust >= best.gust):
            best = w
    if best is not None:
        return raw_angle(best.gustdir), 'gustdir'
    if row.winddir is not None:
        return raw_angle(row.winddir), 'winddir'
    return None, 'modal'


def plan_row(row: Row, window: list[Row], raw: int) -> Plan:
    if not 0 <= raw <= MAX_RAW_MPH:
        raise Fatal('implausible gust %r at %d' % (raw, row.ts))
    angle, source = choose_angle(row, window)
    if angle is None:
        target = raw + modal_offset(raw) if raw >= 3 else raw
    else:
        target = _ec(raw, angle)
    return Plan(row.ts, raw, target, source, spread_at(raw, angle) if raw >= 3 else 0)


def build_plan(rows: list[Row], originals: Optional[dict[int, int]] = None) -> list[Plan]:
    """rows: ascending by ts, EVERY archive row in range (windows need the neighbors).
    originals: ts -> original raw mph from a snapshot, which beats the row's current value."""
    plans: list[Plan] = []
    lo = 0
    for i, row in enumerate(rows):
        if row.ts >= CUTOFF_TS:
            break
        if row.g10 is None:
            continue
        while rows[lo].ts < row.ts - WINDOW_S:
            lo += 1
        if originals is not None and row.ts in originals:
            raw = originals[row.ts]
        else:
            raw = int(round(row.g10))
            if abs(row.g10 - raw) > 1e-6:
                raise Fatal('windGust10 %r at %d is not a whole mph: not a raw ISS value' % (row.g10, row.ts))
        plans.append(plan_row(row, rows[lo:i + 1], raw))
    return plans


# ── helpers ──────────────────────────────────────────────────────────────────

def _zone():
    from zoneinfo import ZoneInfo     # the station's own zone, named, not the process's TZ
    return ZoneInfo(TZ_NAME)


def et(ts: int) -> str:
    return dt.datetime.fromtimestamp(ts, _zone()).strftime('%Y-%m-%d %H:%M %Z')


def local_day(ts: int) -> dt.date:
    return dt.datetime.fromtimestamp(ts, _zone()).date()


def day_start(d: dt.date) -> int:
    return int(dt.datetime(d.year, d.month, d.day, tzinfo=_zone()).timestamp())


def fmt_num(v: float) -> str:
    return repr(float(v))


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def hist(values) -> str:
    c = collections.Counter(values)
    return ', '.join('%s: %d' % (k, c[k]) for k in sorted(c))


# ── archive I/O ──────────────────────────────────────────────────────────────

def open_db(path: str, rw: bool) -> sqlite3.Connection:
    uri = 'file:%s?mode=%s' % (path, 'rw' if rw else 'ro')
    db = sqlite3.connect(uri, uri=True, timeout=30)
    db.execute('PRAGMA busy_timeout = 30000')
    return db


def read_rows(db: sqlite3.Connection) -> list[Row]:
    cols = {r[1] for r in db.execute('PRAGMA table_info(archive)')}
    need = {'dateTime', 'usUnits', 'windGust10', 'windGust', 'windGustDir', 'windDir'}
    if not need <= cols:
        raise Fatal('archive lacks columns %s' % sorted(need - cols))
    bad = db.execute('SELECT COUNT(*) FROM archive WHERE dateTime >= ? AND dateTime < ? '
                     'AND windGust10 IS NOT NULL AND usUnits != 1', (START_TS, CUTOFF_TS)).fetchone()[0]
    if bad:
        raise Fatal('%d rows are not US units; the corrected values are mph' % bad)
    # context rows start 10 minutes early so the first window is whole
    q = ('SELECT dateTime, windGust10, windGust, windGustDir, windDir FROM archive '
         'WHERE dateTime >= ? AND dateTime < ? ORDER BY dateTime')
    return [Row(*r) for r in db.execute(q, (START_TS - WINDOW_S, CUTOFF_TS + 60))]


# ── snapshot (apply only) ────────────────────────────────────────────────────

def write_new(path: str, text: str) -> None:
    """Atomic, never overwrites: the first run's snapshot is the only truth about 'original'."""
    if os.path.exists(path):
        raise Fatal('refusing to overwrite %s' % path)
    tmp = path + '.tmp'
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.rename(tmp, path)


def load_originals(path: str) -> dict[int, int]:
    out: dict[int, int] = {}
    with open(path, encoding='utf-8') as f:
        for r in csv.DictReader(f):
            out[int(r['dateTime'])] = int(r['windGust10_original'])
    return out


def _csv_triples(path: str) -> list[tuple[int, int, int]]:
    with open(path, encoding='utf-8') as f:
        return [(int(r['dateTime']), int(r['windGust10_original']), int(r['windGust10_target']))
                for r in csv.DictReader(f)]


def snapshot_archive(db: sqlite3.Connection, out_dir: str, plans: list[Plan]) -> dict[int, int]:
    os.makedirs(out_dir, mode=0o700, exist_ok=True)
    db_copy = os.path.join(out_dir, 'weewx.sdb.pre-err0013')
    csv_path = os.path.join(out_dir, 'archive_windgust10_original.csv')
    if os.path.exists(csv_path):
        print('snapshot: keeping the one from an earlier run: %s' % csv_path)
        originals = load_originals(csv_path)
    else:
        if os.path.exists(db_copy):
            raise Fatal('%s exists without its CSV: look before going on' % db_copy)
        tmp = db_copy + '.tmp'
        dst = sqlite3.connect(tmp)
        db.backup(dst)                      # SQLite's online backup API: consistent while weewxd writes
        ok = dst.execute('PRAGMA integrity_check').fetchone()[0]
        dst.close()
        if ok != 'ok':
            os.unlink(tmp)
            raise Fatal('backup copy failed its integrity check: %s' % ok)
        os.chmod(tmp, 0o600)
        os.rename(tmp, db_copy)
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator='\n')
        w.writerow(['dateTime', 'windGust10_original', 'windGust10_target'])
        for p in plans:
            w.writerow([p.ts, p.raw, p.target])
        write_new(csv_path, buf.getvalue())      # written LAST: its presence means the copy is whole
        originals = {p.ts: p.raw for p in plans}
    print('snapshot: %s  sha256 %s' % (db_copy, sha256_file(db_copy)[:16] + '...'))
    print('snapshot: %s  sha256 %s' % (csv_path, sha256_file(csv_path)[:16] + '...'))
    return originals


# ── InfluxDB ─────────────────────────────────────────────────────────────────

class Influx:
    def __init__(self, conf_path: str):
        import configobj
        c = configobj.ConfigObj(conf_path)
        s = c['StdRESTful']['Influx']
        self.url = s['server_url'].rstrip('/')
        self.org, self.bucket, self._token = s['org'], s['bucket'], s['token']

    def _req(self, path: str, data: bytes, ctype: str, accept: str = '', timeout: int = 120) -> bytes:
        h = {'Authorization': 'Token ' + self._token, 'Content-Type': ctype}
        if accept:
            h['Accept'] = accept
        req = urllib.request.Request(self.url + path, data=data, method='POST', headers=h)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            try:
                why = e.read().decode('utf-8', 'replace').strip()[:200]   # InfluxDB's reason, never the token
            except Exception:
                why = ''
            raise Fatal('InfluxDB %s answered %d %s' % (path.split('?')[0], e.code, why))
        except urllib.error.URLError as e:
            raise Fatal('InfluxDB unreachable: %s' % type(e.reason).__name__)

    def read_gust10(self) -> tuple[dict[int, float], set[str]]:
        """ts -> value for the whole pre-cutoff range, and the tag-column names seen (the series
        key must be exactly record,binding=archive or a write would fork a parallel series)."""
        flux = ('from(bucket: "%s") |> range(start: %d, stop: %d) '
                '|> filter(fn: (r) => r._measurement == "record" and r.binding == "archive" '
                'and r._field == "%s")' % (self.bucket, START_TS, CUTOFF_TS, FIELD))
        body = self._req('/api/v2/query?org=' + self.org, flux.encode(), 'application/vnd.flux',
                         'application/csv').decode('utf-8')
        out: dict[int, float] = {}
        tags: set[str] = set()
        header = None
        skip = {'', 'result', 'table', '_start', '_stop', '_time', '_value', '_field', '_measurement'}
        for row in csv.reader(io.StringIO(body)):
            if not row or not any(c.strip() for c in row):
                header = None
                continue
            if row[0].startswith('#'):
                continue
            if header is None:
                header = row
                tags |= {c for c in header if c not in skip}
                continue
            cells = dict(zip(header, row))
            t = dt.datetime.fromisoformat(cells['_time'].replace('Z', '+00:00'))
            out[int(t.timestamp())] = float(cells['_value'])
        return out, tags

    def write(self, lines: list[str]) -> None:
        for i in range(0, len(lines), BATCH):
            self._req('/api/v2/write?org=%s&bucket=%s&precision=ns' % (self.org, self.bucket),
                      '\n'.join(lines[i:i + BATCH]).encode(), 'text/plain; charset=utf-8')


def influx_lines(plans: list[Plan]) -> list[str]:
    """Same series key and timestamp: InfluxDB merges the fields into the existing point, so the
    other fields stay and windGust10_mph is overwritten. Only changed points are written."""
    return ['%s %s=%s,%s=1 %d' % (SERIES, FIELD, fmt_num(p.target), QC_FIELD, p.ts * 10**9)
            for p in plans if p.target != p.raw]


# ── report ───────────────────────────────────────────────────────────────────

def report_plan(plans: list[Plan]) -> None:
    changed = [p for p in plans if p.target != p.raw]
    print('rows with windGust10 before v2.5.0 (%s to %s): %d' % (
        et(plans[0].ts), et(plans[-1].ts), len(plans)))
    print('  raw 3+ mph: %d   raw 20+ mph: %d   largest raw: %d' % (
        sum(1 for p in plans if p.raw >= 3), sum(1 for p in plans if p.raw >= 20),
        max(p.raw for p in plans)))
    print('  would change: %d   unchanged: %d' % (len(changed), len(plans) - len(changed)))
    print('  offset applied (mph: rows): %s' % hist(p.target - p.raw for p in plans))
    print('  angle source: %s' % hist(p.source for p in plans))
    print('  error bound, spread of the table over +-%d raw-angle units (mph: rows): %s' % (
        ANGLE_SPREAD, hist(p.spread for p in plans)))
    print('  rows where the angle could change the answer (spread > 0): %d' % sum(
        1 for p in plans if p.spread > 0))
    days = sorted({local_day(p.ts) for p in plans})
    print('  local days to rebuild in archive_day_windGust10: %s to %s (%d)' % (days[0], days[-1], len(days)))
    print('before / after sample (ET, raw -> target, angle source, spread):')
    shown: set[int] = set()
    picks: list[Plan] = changed[:SAMPLE]
    for off in sorted({p.target - p.raw for p in changed}):
        picks.append(next(p for p in changed if p.target - p.raw == off))
    picks += sorted(changed, key=lambda p: -p.raw)[:3]
    for p in picks:
        if p.ts in shown:
            continue
        shown.add(p.ts)
        print('  %s  %3d -> %3d  %-8s spread %d' % (et(p.ts), p.raw, p.target, p.source, p.spread))


def check_influx(inf: Influx, plans: list[Plan], originals: Optional[dict[int, int]]) -> dict[int, float]:
    vals, tags = inf.read_gust10()
    if tags - {'binding'}:
        raise Fatal('InfluxDB points carry tags %s besides binding: a write at record,binding=archive '
                    'would fork the series' % sorted(tags - {'binding'}))
    by_ts = {p.ts: p for p in plans}
    same = diff = missing = 0
    done = 0
    for ts, p in by_ts.items():
        if ts not in vals:
            missing += 1
        elif vals[ts] == p.raw:
            same += 1
        elif vals[ts] == p.target:
            done += 1
        else:
            diff += 1
    extra = sum(1 for ts in vals if ts not in by_ts)
    print('InfluxDB %s %s..%s: %d points' % (FIELD, et(START_TS), et(CUTOFF_TS), len(vals)))
    print('  at archive timestamps: equal to the original %d, already the target %d, '
          'differ from both %d, absent %d; points with no archive row %d' % (same, done, diff, missing, extra))
    if diff:
        raise Fatal('%d InfluxDB values differ from both the archive original and the target' % diff)
    return vals


def _near(a: Optional[float], b: float) -> bool:
    return a is not None and abs(a - b) < 1e-6


def readback(db: sqlite3.Connection, plans: list[Plan], inf: Optional[Influx]) -> bool:
    ok = True
    now = dict(db.execute('SELECT dateTime, windGust10 FROM archive WHERE dateTime >= ? AND dateTime < ? '
                          'AND windGust10 IS NOT NULL', (START_TS, CUTOFF_TS)))
    at_target = sum(1 for p in plans if _near(now.get(p.ts), p.target))
    stuck = [p for p in plans if not _near(now.get(p.ts), p.target)]
    print('readback archive: %d of %d rows hold the target; %d do not' % (at_target, len(plans), len(stuck)))
    ok &= not stuck
    # the daily summary against the archive, per local day
    bad_days = 0
    days = sorted({local_day(p.ts) for p in plans})
    for d in days:
        lo = day_start(d)
        hi = day_start(d + dt.timedelta(days=1))
        want = db.execute('SELECT MAX(windGust10) FROM archive WHERE dateTime > ? AND dateTime <= ?',
                          (lo, hi)).fetchone()[0]
        got = db.execute('SELECT max FROM archive_day_windGust10 WHERE dateTime = ?', (lo,)).fetchone()
        if (want is None) != (got is None) or (want is not None and abs(got[0] - want) > 1e-9):
            bad_days += 1
            print('  day %s: archive max %r, daily summary %r' % (d, want, None if got is None else got[0]))
    print('readback daily summary: %d of %d days match the archive max' % (len(days) - bad_days, len(days)))
    ok &= bad_days == 0
    # every day row in the span must sit on a local midnight: a rebuild in the wrong zone adds rows
    span = (day_start(days[0]), day_start(days[-1] + dt.timedelta(days=1)))
    rows_in = [t for (t,) in db.execute('SELECT dateTime FROM archive_day_windGust10 WHERE dateTime >= ? '
                                        'AND dateTime < ?', span)]
    want_starts = {day_start(d) for d in days}
    stray = [t for t in rows_in if t not in want_starts]
    print('readback day rows: %d in the span, %d off a local midnight' % (len(rows_in), len(stray)))
    ok &= not stray
    if inf is not None:
        vals, _ = inf.read_gust10()
        bad = [p for p in plans if vals.get(p.ts) != float(p.target) and p.ts in vals]
        print('readback InfluxDB: %d points present at the target, %d wrong' % (
            sum(1 for p in plans if vals.get(p.ts) == float(p.target)), len(bad)))
        ok &= not bad
    return ok


# ── main ─────────────────────────────────────────────────────────────────────

def self_check() -> None:
    """The imported function must be the Envoy table, not a stand-in."""
    probes = [((2, 0), 2), ((10, 64), 11), ((20, 20), 21)]
    for (raw, ang), want in probes:
        if _ec(raw, ang) != want:
            raise Fatal('calc_wind_speed_ec(%d, %d) gave %d, expected %d' % (raw, ang, _ec(raw, ang), want))


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--apply', action='store_true', help='write; the default is a read-only dry run')
    ap.add_argument('--dry-run', action='store_true', help='the default; accepted for clarity')
    ap.add_argument('--db', default=DB_PATH)
    ap.add_argument('--conf', default=CONF_PATH)
    ap.add_argument('--out-dir', default=OUT_DIR)
    ap.add_argument('--no-influx', action='store_true')
    ap.add_argument('--influx-write-only', action='store_true',
                    help='the conf token may write but not read (InfluxDB answers 404 to its queries): '
                         'skip the InfluxDB read check and readback, write anyway')
    ap.add_argument('--revert', action='store_true',
                    help='with --apply: put the originals from the snapshot CSV back in both stores')
    args = ap.parse_args(argv)
    if args.apply and args.dry_run:
        raise Fatal('--apply and --dry-run together')
    if args.revert and not args.apply:
        raise Fatal('--revert is a write: add --apply')
    if args.apply and args.no_influx:
        raise Fatal('--apply needs InfluxDB: both stores are corrected in the same run (DEC-0032)')
    self_check()
    print('mode: %s' % ('APPLY' if args.apply else 'dry run (no write)'))

    ro = open_db(args.db, rw=False)
    integ = ro.execute('PRAGMA integrity_check').fetchone()[0]
    print('archive integrity_check: %s' % integ)
    if integ != 'ok':
        raise Fatal('archive is not healthy')
    csv_path = os.path.join(args.out_dir, 'archive_windgust10_original.csv')
    originals = load_originals(csv_path) if os.path.exists(csv_path) else None
    if originals:
        print('an earlier run left %s: its originals are the truth' % csv_path)
    rows = read_rows(ro)
    if args.revert:
        if not originals:
            raise Fatal('--revert needs the snapshot CSV from an apply run')
        by_ts = {r.ts: r for r in rows}
        # the same pipeline, with original and target swapped; the snapshot is already there
        plans = [Plan(ts, int(t), o, 'revert', 0) for ts, o, t in _csv_triples(csv_path) if ts in by_ts]
    else:
        plans = build_plan(rows, originals)
    if not plans:
        raise Fatal('no windGust10 rows in range: wrong database?')
    report_plan(plans)
    # the day table must already be cut at the station's midnights, or the rebuild's zone is not its
    off = [t for (t,) in ro.execute('SELECT dateTime FROM archive_day_windGust10')
           if day_start(local_day(t)) != t]
    print('archive_day_windGust10: %d rows off a %s midnight' % (len(off), TZ_NAME))
    if off:
        raise Fatal('the day table is not cut at %s midnights: stop' % TZ_NAME)

    inf = None
    if not args.no_influx:
        inf = Influx(args.conf)
        if args.influx_write_only:
            print('InfluxDB: read check and readback skipped (--influx-write-only); the archive original '
                  'stands in for it, and the series key record,binding=archive is the writer\'s own')
        else:
            check_influx(inf, plans, originals)
    else:
        print('InfluxDB: skipped (--no-influx)')

    if not args.apply:
        print('DRY RUN: nothing written. Free space beside the snapshot: %d MB (it needs about 80)' % (
            _free_mb(args.out_dir)))
        return 0

    # 1. snapshot, before any write
    if not args.revert:
        ro.close()
        ro = open_db(args.db, rw=False)
        originals = snapshot_archive(ro, args.out_dir, plans)
        plans = build_plan(rows, originals)

    # 2. InfluxDB first: if it fails nothing in the archive has moved yet
    assert inf is not None
    lines = influx_lines(plans)
    inf.write(lines)
    print('InfluxDB: wrote %d points (%s, %s=1)' % (len(lines), FIELD, QC_FIELD))

    # 3. the archive: one transaction, every cell keyed on its original
    db = open_db(args.db, rw=True)
    db.isolation_level = None
    db.execute('BEGIN IMMEDIATE')
    try:
        n = 0
        for p in plans:
            if p.target == p.raw:
                continue
            cur = db.execute('UPDATE archive SET windGust10 = ? WHERE dateTime = ? AND usUnits = 1 '
                             'AND ABS(windGust10 - ?) < 1e-6', (float(p.target), p.ts, float(p.raw)))
            if cur.rowcount == 1:
                n += 1
                continue
            have = db.execute('SELECT windGust10 FROM archive WHERE dateTime = ?', (p.ts,)).fetchone()
            if have is not None and abs(have[0] - float(p.target)) < 1e-6:
                continue                      # an earlier run already set it
            raise Fatal('row %d holds %r, neither the original %d nor the target %d' % (
                p.ts, None if have is None else have[0], p.raw, p.target))
        db.execute('COMMIT')
    except BaseException:
        db.execute('ROLLBACK')
        raise
    db.close()
    print('archive: set %d cells (the rest were already at the target or needed no change)' % n)

    # 4. the daily summaries, this one observation type only, local dates, never today
    days = sorted({local_day(p.ts) for p in plans})
    cmd = [WEECTL, 'database', 'rebuild-daily', 'windGust10', '--config=' + args.conf,
           '--from=%s' % days[0], '--to=%s' % days[-1], '-y']
    # weectl cuts days at the process's local midnight: name the station's zone, never inherit it
    # (a rehearsal in a container with no TZ wrote a second set of day rows at UTC midnight)
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800, env=dict(os.environ, TZ=TZ_NAME))
    tail = [ln for ln in (r.stdout + r.stderr).splitlines() if ln.strip()
            and 'Logging error' not in ln and '/dev/log' not in ln][-3:]
    print('rebuild-daily %s to %s: exit %d  %s' % (days[0], days[-1], r.returncode, ' | '.join(tail)[:300]))
    if r.returncode != 0:
        raise Fatal('rebuild-daily failed; the archive and InfluxDB are already corrected: re-run to retry it')

    # 5. readback decides
    ro = open_db(args.db, rw=False)
    good = readback(ro, plans, None if args.influx_write_only else inf)
    print('RESULT: %s' % ('PASS' if good else 'FAIL'))
    return 0 if good else 1


def _free_mb(path: str) -> int:
    import shutil
    while path and not os.path.isdir(path):
        path = os.path.dirname(path)
    return shutil.disk_usage(path or '/').free // (1 << 20)


if __name__ == '__main__':
    sys.exit(main())
