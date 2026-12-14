#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""ERR-0014: null the 2026-12-03 08:37 ET bad gust sample in the archive and InfluxDB.

One ~28 mph wind sample at 08:37 ET (a calm minute) entered `windGust` and the minute's
wind means, and the ISS's own 10-minute gust (`windGust10`) carried it from 08:39 to 08:46.
docs/DATA_ERRATA.md ERR-0014 has the evidence. This script applies the correction:

  archive, row 08:37 (1796305020): windSpeed, windDir, windGust, windGustDir and the in-row
      derived appTemp, windrun, ET -> NULL (ERR-0006's set; windchill stays: wind under
      3 mph, so it equals outTemp either way).
  archive, rows 08:39..08:46: windGust10 -> NULL.
  daily summaries for the station day 2026-12-03 rebuilt.
  InfluxDB `record,binding=archive`, the same points: each point is read, deleted and
      rewritten without those fields, plus sparse `windGust_qc`/`windSpeed_qc` (08:37) or
      `windGust10_qc` (08:39..08:46) = 1 (DEC-0032).

Runs on the maintainer's Mac and reaches marvin only through `marvinctl --tenant weewx exec`
(the tenant's own containers, as the users they already run as; no root, no token in
argv or output). The archive part runs in the weewx container's venv Python, the InfluxDB
part through the influxdb container's CLI (its operator config). Every write is guarded by
the bad value itself, so a re-run changes nothing and says so. Without --apply it only
reads and prints the plan.

    python3 ops/err0014_correct.py            # dry run
    python3 ops/err0014_correct.py --apply
"""
import argparse
import csv
import datetime
import io
import subprocess
import sys

TENANT = ['marvinctl', '--tenant', 'weewx', 'exec']
WEEWX = 'weewx-rtldavis-v2'
INFLUX = 'weewx-influxdb'

SPIKE = 1796305020                                   # 2026-12-03 08:37:00 EST
HELD = [SPIKE + 60 * k for k in range(2, 10)]        # 08:39 .. 08:46
LOCAL_DAY = '2026-12-03'
BAD = (27.5, 28.5)                                   # the bad value, mph, as stored

ARCHIVE_NULL = ['windSpeed', 'windDir', 'windGust', 'windGustDir', 'appTemp', 'windrun', 'ET']
INFLUX_DROP_SPIKE = ['windSpeed_mph', 'windDir', 'windGust_mph', 'windGustDir', 'appTemp_F',
                     'windrun_mile', 'ET_in']
INFLUX_QC_SPIKE = ['windGust_qc', 'windSpeed_qc']
INFLUX_DROP_HELD = ['windGust10_mph']
INFLUX_QC_HELD = ['windGust10_qc']

# Runs inside the weewx container (python3 reading stdin). The @NAME@ tokens are substituted.
ARCHIVE_SNIPPET = r'''
import os, sqlite3, sys
APPLY = @APPLY@
DB = '/opt/weewx-data/archive/weewx.sdb'
BAK = '/opt/weewx-data/archive/weewx.sdb.bak-err0014-20261204'
SPIKE = @SPIKE@
HELD = @HELD@
NULLS = @NULLS@
LO, HI = @BAD@
con = sqlite3.connect(DB, timeout=30, isolation_level=None)
cols = {r[1] for r in con.execute('PRAGMA table_info(archive)')}
missing = [c for c in NULLS + ['windGust10', 'usUnits'] if c not in cols]
if missing:
    sys.exit('ABORT: archive lacks columns %s' % missing)
def show():
    r = con.execute('SELECT usUnits, %s FROM archive WHERE dateTime=?' % ','.join(NULLS), (SPIKE,)).fetchone()
    print('archive 08:37  usUnits,%s = %s' % (','.join(NULLS), r))
    print('archive 08:39..08:46 windGust10 = %s' % [con.execute(
        'SELECT windGust10 FROM archive WHERE dateTime=?', (t,)).fetchone()[0] for t in HELD])
row = con.execute('SELECT usUnits, windGust FROM archive WHERE dateTime=?', (SPIKE,)).fetchone()
if row is None or row[0] != 1:
    sys.exit('ABORT: spike row missing or not US units: %r' % (row,))
held = [con.execute('SELECT windGust10 FROM archive WHERE dateTime=?', (t,)).fetchone() for t in HELD]
if any(h is None for h in held):
    sys.exit('ABORT: a held row is missing')
show()
spike_todo = row[1] is not None
if spike_todo and not (LO < row[1] < HI):
    sys.exit('ABORT: spike row windGust %r is not the bad value' % row[1])
held_todo = [t for t, h in zip(HELD, held) if h[0] is not None]
bad = [(t, h[0]) for t, h in zip(HELD, held) if h[0] is not None and not (LO < h[0] < HI)]
if bad:
    sys.exit('ABORT: held rows not at the bad value: %r' % bad)
print('plan: spike row %s, held rows to null %d of %d' % (
    'to null' if spike_todo else 'already null', len(held_todo), len(HELD)))
if not APPLY:
    print('dry run: archive unchanged')
    sys.exit(0)
if not spike_todo and not held_todo:
    print('archive: already corrected, nothing to do')
    sys.exit(0)
if not os.path.exists(BAK):
    dst = sqlite3.connect(BAK)
    con.backup(dst)
    dst.close()
    print('backup written: %s (%d bytes)' % (BAK, os.path.getsize(BAK)))
else:
    print('backup exists: %s' % BAK)
con.execute('BEGIN IMMEDIATE')
n1 = con.execute('UPDATE archive SET %s WHERE dateTime=? AND windGust > ? AND windGust < ?'
                 % ', '.join('%s=NULL' % c for c in NULLS), (SPIKE, LO, HI)).rowcount
n2 = 0
for t in held_todo:
    n2 += con.execute('UPDATE archive SET windGust10=NULL WHERE dateTime=? AND windGust10 > ? '
                      'AND windGust10 < ?', (t, LO, HI)).rowcount
if n1 != int(spike_todo) or n2 != len(held_todo):
    con.execute('ROLLBACK')
    sys.exit('ABORT: rowcounts %d/%d, expected %d/%d; rolled back'
             % (n1, n2, int(spike_todo), len(held_todo)))
con.execute('COMMIT')
print('archive: committed, spike rows %d, held rows %d' % (n1, n2))
show()
'''


def run(argv, stdin=None, check=True):
    p = subprocess.run(argv, input=stdin, capture_output=True, text=True)
    if check and p.returncode != 0:
        sys.exit('ABORT: %s exited %d\n%s%s' % (' '.join(argv[:8]), p.returncode, p.stdout, p.stderr))
    return p


def iso(epoch):
    return datetime.datetime.fromtimestamp(epoch, datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def archive(apply):
    snippet = ARCHIVE_SNIPPET
    for k, v in (('APPLY', apply), ('SPIKE', SPIKE), ('HELD', HELD), ('NULLS', ARCHIVE_NULL),
                 ('BAD', BAD)):
        snippet = snippet.replace('@%s@' % k, repr(v))
    p = run(TENANT + [WEEWX, '--', '/opt/weewx-venv/bin/python3', '-'], stdin=snippet)
    print(p.stdout, end='')
    if apply and 'committed' in p.stdout:
        p = run(TENANT + [WEEWX, '--', '/opt/weewx-venv/bin/weectl', 'database', 'rebuild-daily',
                          '--config=/opt/weewx-data/weewx.conf', '--date=' + LOCAL_DAY, '-y'])
        tail = [s for s in p.stdout.splitlines() if s.strip()][-3:]
        print('rebuild-daily %s:\n  %s' % (LOCAL_DAY, '\n  '.join(tail)))


def read_points():
    """({epoch: {field: (datatype, value)}}, raw CSV) for every `record` point in the window.
    Aborts on any series but binding=archive, so the rewrite reproduces the only series there."""
    flux = ('from(bucket: "weewx") |> range(start: %s, stop: %s) '
            '|> filter(fn: (r) => r._measurement == "record")\n') % (iso(SPIKE), iso(HELD[-1] + 1))
    text = run(TENANT + [INFLUX, '--', 'influx', 'query', '--raw', '-'], stdin=flux).stdout
    points, header, dtypes = {}, None, None
    known = {'', 'result', 'table', '_start', '_stop', '_time', '_value', '_field',
             '_measurement', 'binding'}
    for row in csv.reader(io.StringIO(text)):
        if not row or not any(c.strip() for c in row):
            header = None
            continue
        if row[0] == '#datatype':
            dtypes = row
            continue
        if row[0].startswith('#'):
            continue
        if header is None:
            header = row
            if set(header) - known:
                sys.exit('ABORT: unexpected tag columns %s' % sorted(set(header) - known))
            continue
        c = dict(zip(header, row))
        if c.get('binding') != 'archive':
            sys.exit('ABORT: a non-archive series in the window: %r' % c)
        dt = dict(zip(header, dtypes))['_value']
        epoch = int(datetime.datetime.fromisoformat(c['_time'].replace('Z', '+00:00')).timestamp())
        points.setdefault(epoch, {})[c['_field']] = (dt, c['_value'])
    return points, text


def fmt(dt, v):
    if dt == 'double':
        return repr(float(v))
    if dt == 'long':
        return '%di' % int(v)
    if dt == 'unsignedLong':
        return '%du' % int(v)
    if dt == 'boolean':
        return v
    if dt == 'string':
        return '"%s"' % v.replace('\\', '\\\\').replace('"', '\\"')
    sys.exit('ABORT: unknown datatype %r' % dt)


def line(epoch, fields):
    return 'record,binding=archive %s %d' % (
        ','.join('%s=%s' % (k, fmt(*fields[k])) for k in sorted(fields)), epoch)


def influx(apply):
    points, raw = read_points()
    plan = []
    for epoch, drop, qc, key in [(SPIKE, INFLUX_DROP_SPIKE, INFLUX_QC_SPIKE, 'windGust_mph')] + \
            [(t, INFLUX_DROP_HELD, INFLUX_QC_HELD, 'windGust10_mph') for t in HELD]:
        f = points.get(epoch)
        if not f:
            sys.exit('ABORT: no InfluxDB point at %s' % iso(epoch))
        if all(q in f for q in qc) and not any(d in f for d in drop):
            print('influx %s: already corrected (%d fields)' % (iso(epoch), len(f)))
            continue
        if key not in f or not (BAD[0] < float(f[key][1]) < BAD[1]):
            sys.exit('ABORT: %s %s = %r, not the bad value' % (iso(epoch), key, f.get(key)))
        new = {k: v for k, v in f.items() if k not in drop}
        new.update({q: ('double', '1') for q in qc})  # float, as every existing *_qc
        plan.append((epoch, f, new))
        print('influx %s: %d fields -> %d (drop %s, add %s)' % (
            iso(epoch), len(f), len(new), [d for d in drop if d in f], qc))
    if not apply:
        print('dry run: InfluxDB unchanged')
        return
    if not plan:
        print('influx: already corrected, nothing to do')
        return
    before = '/opt/weewx-data/archive/err0014-influx-before.csv'
    run(TENANT + [WEEWX, '--', 'tee', before], stdin=raw)
    print('influx: pre-correction points saved to %s' % before)
    write = TENANT + [INFLUX, '--', 'influx', 'write', '--bucket', 'weewx', '--precision', 's']
    for epoch, old, new in plan:
        # The predicate holds quotes and spaces, which `marvinctl exec` argv refuses: send the
        # command to the container's sh on stdin. `set -e` makes a failed delete fail the call.
        run(TENANT + [INFLUX, '--', 'sh', '-s'], stdin=(
            "set -e\ninflux delete --bucket weewx --start %s --stop %s "
            "--predicate '_measurement=\"record\" AND binding=\"archive\"'\n"
            % (iso(epoch), iso(epoch + 1))))
        p = run(write, stdin=line(epoch, new) + '\n', check=False)
        if p.returncode != 0:
            run(write, stdin=line(epoch, old) + '\n')
            sys.exit('ABORT: rewrite at %s failed, original restored\n%s' % (iso(epoch), p.stderr))
    after, _ = read_points()
    for epoch, old, new in plan:
        got = after.get(epoch, {})
        same = set(got) == set(new) and all(got[k][1] == new[k][1] or
                                            float(got[k][1]) == float(new[k][1]) for k in new
                                            if new[k][0] in ('double', 'long', 'unsignedLong'))
        print('influx %s: readback %d fields %s' % (iso(epoch), len(got), 'OK' if same else 'MISMATCH'))
        if not same:
            sys.exit('ABORT: readback mismatch at %s: missing %s extra %s' % (
                iso(epoch), sorted(set(new) - set(got)), sorted(set(got) - set(new))))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--apply', action='store_true', help='write; without it, read and print the plan')
    a = ap.parse_args()
    print('== archive ==')
    archive(a.apply)
    print('== influxdb ==')
    influx(a.apply)
    print('DONE (%s)' % ('applied' if a.apply else 'dry run'))


if __name__ == '__main__':
    main()
