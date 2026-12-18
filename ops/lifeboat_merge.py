#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Move archive records between the prod archive and a lifeboat copy (docs/LIFEBOAT-RUNBOOK.md).

WHY THIS EXISTS

During an outage of the prod host the station runs on a second box, seeded with a copy of the
prod archive. Afterward the records it captured have to reach the prod archive with no duplicate
and no hole. `dateTime` is the archive's primary key, and this adds a second rule on top of it:
only rows NEWER than the prod archive's last record are merged. That makes a re-run a no-op, and
it leaves the daily summaries to WeeWX itself, which fills them from its `lastUpdate` mark at the
next start (`StdArchive` calls `backfill_day_summary()`); nothing here touches a summary table.

USAGE (standard library only; runs with the image's Python)

    lifeboat_merge.py export SRC DST              # a consistent copy of SRC (SQLite backup API)
    lifeboat_merge.py merge LIVE LIFEBOAT [--dry-run] [--window FILE]

`export` opens SRC normally, so a hot journal left by a killed writer is rolled back first, then
checks integrity and writes DST. `merge` inserts LIFEBOAT's rows newer than LIVE's last record
into LIVE, in one transaction. `--window FILE` writes "first last" (epoch seconds of the merged
rows) for the InfluxDB backfill that follows; it is written only when rows were merged.

Exit 0 = done (or nothing to do). Exit 2 = the two archives do not match in shape (columns or unit
system), or a file is not an archive: nothing written. Exit 3 = LIFEBOAT holds rows OLDER than
LIVE's last record that LIVE lacks: nothing written, because merging them would leave the daily
summaries stale (see the runbook's "If the merge refuses").
"""
import argparse
import sqlite3
import sys
import time

GAP_S = 90      # a step between consecutive records longer than this is reported as a gap


class ShapeError(Exception):
    pass


def _stamp(ts):
    return '%s (%d)' % (time.strftime('%Y-%m-%d %H:%M:%S %Z', time.localtime(ts)), ts)


def _columns(conn, schema):
    rows = conn.execute('PRAGMA %s.table_info(archive)' % schema).fetchall()
    if not rows:
        raise ShapeError('no archive table in the %s database' % schema)
    return [r[1] for r in rows]


def _units(conn, schema):
    return {r[0] for r in conn.execute('SELECT DISTINCT usUnits FROM %s.archive' % schema)}


def _last_update(conn):
    """The daily summaries' lastUpdate mark, or None when the table is absent or empty."""
    try:
        row = conn.execute("SELECT value FROM archive_day__metadata WHERE name='lastUpdate'").fetchone()
    except sqlite3.OperationalError:
        return None
    try:
        return int(float(row[0])) if row else None
    except (TypeError, ValueError):
        return None


def export(src, dst):
    conn = sqlite3.connect(src, timeout=30)
    try:
        verdict = conn.execute('PRAGMA integrity_check').fetchone()[0]
        if verdict != 'ok':
            raise ShapeError('integrity_check on the source says: %s' % verdict)
        n, first, last = conn.execute('SELECT COUNT(*), MIN(dateTime), MAX(dateTime) FROM archive').fetchone()
        out = sqlite3.connect(dst)
        try:
            conn.backup(out)
        finally:
            out.close()
    finally:
        conn.close()
    print('exported %d records' % n)
    if n:
        print('first record: %s' % _stamp(first))
        print('last record:  %s' % _stamp(last))
    return 0


def merge(live, lifeboat, dry_run=False, window=None):
    # uri=True so the lifeboat copy can be attached read-only.
    conn = sqlite3.connect('file:%s' % live, timeout=30, uri=True)
    try:
        conn.execute('ATTACH DATABASE ? AS lb', ('file:%s?mode=ro' % lifeboat,))
        cols = _columns(conn, 'main')
        lb_cols = _columns(conn, 'lb')
        if set(cols) != set(lb_cols):
            only_live = sorted(set(cols) - set(lb_cols))
            only_lb = sorted(set(lb_cols) - set(cols))
            raise ShapeError('the archives have different columns (only live: %s; only lifeboat: %s)'
                             % (only_live or 'none', only_lb or 'none'))
        live_max = conn.execute('SELECT MAX(dateTime) FROM main.archive').fetchone()[0]
        if live_max is None:
            raise ShapeError('the live archive is empty: this merges into a seeded archive only')
        n, first, last = conn.execute(
            'SELECT COUNT(*), MIN(dateTime), MAX(dateTime) FROM lb.archive WHERE dateTime > ?',
            (live_max,)).fetchone()
        older = conn.execute(
            'SELECT COUNT(*) FROM lb.archive WHERE dateTime <= ? '
            'AND dateTime NOT IN (SELECT dateTime FROM main.archive)', (live_max,)).fetchone()[0]
        print('live archive last record: %s' % _stamp(live_max))
        print('rows to merge: %d' % n)
        if older:
            print('lifeboat_merge: the lifeboat holds %d rows older than the live archive\'s last record '
                  'that the live archive lacks; nothing written' % older)
            return 3
        if n == 0:
            print('nothing to merge')
            return 0
        if _units(conn, 'main') != _units(conn, 'lb'):
            raise ShapeError('the archives use different unit systems (usUnits)')
        mark = _last_update(conn)
        if mark is not None and mark > live_max:
            raise ShapeError('the daily summaries are marked past the last record (lastUpdate %d)' % mark)
        print('first: %s' % _stamp(first))
        print('last:  %s' % _stamp(last))
        print('gap before the first merged row: %d s' % (first - live_max))
        stamps = [r[0] for r in conn.execute(
            'SELECT dateTime FROM lb.archive WHERE dateTime > ? ORDER BY dateTime', (live_max,))]
        gaps = [(a, b) for a, b in zip(stamps, stamps[1:]) if b - a > GAP_S]
        print('gaps over %d s inside the merged rows: %d' % (GAP_S, len(gaps)))
        for a, b in gaps[:20]:
            print('  %s -> %s (%d s)' % (_stamp(a), _stamp(b), b - a))
        if dry_run:
            print('dry run: nothing written')
            return 0
        col_list = ', '.join('"%s"' % c for c in cols)
        with conn:
            conn.execute('INSERT INTO main.archive (%s) SELECT %s FROM lb.archive WHERE dateTime > ?'
                         % (col_list, col_list), (live_max,))
        now_max = conn.execute('SELECT MAX(dateTime) FROM main.archive').fetchone()[0]
        print('merged %d rows; live archive last record now: %s' % (n, _stamp(now_max)))
        if window:
            with open(window, 'w') as f:
                f.write('%d %d\n' % (first, last))
        return 0
    finally:
        conn.close()


def main(argv=None):
    p = argparse.ArgumentParser(description='Lifeboat archive export and merge')
    sub = p.add_subparsers(dest='mode', required=True)
    e = sub.add_parser('export')
    e.add_argument('src')
    e.add_argument('dst')
    m = sub.add_parser('merge')
    m.add_argument('live')
    m.add_argument('lifeboat')
    m.add_argument('--dry-run', action='store_true')
    m.add_argument('--window')
    args = p.parse_args(argv)
    try:
        if args.mode == 'export':
            return export(args.src, args.dst)
        return merge(args.live, args.lifeboat, args.dry_run, args.window)
    except (ShapeError, sqlite3.DatabaseError) as err:
        print('lifeboat_merge: %s; nothing written' % err)
        return 2


if __name__ == '__main__':
    sys.exit(main())
