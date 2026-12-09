#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""ERR-0015: backfill the 2026-12-07 00:30 to 01:04 ET outage from a second receiver (#646).

Prod was off for a hardware power cycle. A second receiver (`weewx-v4lab`, same ISS) recorded
every minute, and 0.11 in of rain fell that prod never booked. This script puts those 35
records into prod's archive and InfluxDB. docs/DATA_ERRATA.md ERR-0015 has the evidence.

WHAT IS TAKEN (ROWS below: the second receiver's values, unmodified)
    only what the ISS transmits and what derives from it alone. Prod's two StdCalibrate floors
    (DEC-0080 radiation, DEC-0200 UV) are applied here, since that receiver does not have them.
LEFT NULL
    barometer, pressure, altimeter, inTemp, windGust10 (it never had them); ET, maxSolarRad,
    cloudbase (it runs with placeholder coordinates); rxCheckPercent (its reception, not prod's).
HOW
    through weewx's own add-record path, so each record folds into 12-07's daily summary. Not
    `weectl database rebuild-daily`: it would replace the day's highs and lows from live samples
    with minute-record ones.
ALSO
    InfluxDB carries dayRain_in, hourRain_in and rain24_in on every point. Points after the gap
    were written without its rain: each is raised to the sum that includes it, and only where the
    stored value equals the sum without it.

SAFE TO RE-RUN. Rows are inserted only where absent; a row or value that matches neither the
before nor the after state stops the run. `--revert --apply` removes the rows and puts the three
running totals back.

    python3 ops/err0015_backfill.py                    # dry run, reads only
    python3 ops/err0015_backfill.py --apply
    python3 ops/err0015_backfill.py --revert --apply

Runs on the maintainer's Mac and reaches marvin only through `marvinctl --tenant weewx exec`:
the archive part is this same file, piped into the weewx container's venv Python (`archive`
subcommand); InfluxDB goes through the influxdb container's own CLI. No token in argv or output.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import os
import sqlite3
import subprocess
import sys
import time
from zoneinfo import ZoneInfo

DB_PATH = '/opt/weewx-data/archive/weewx.sdb'
OUT_DIR = '/opt/weewx-data/corrections/err0015'
PYTHON = '/opt/weewx-venv/bin/python3'
TZ_NAME = 'America/New_York'
LOCAL_DAY = '2026-12-07'
TENANT = ['marvinctl', '--tenant', 'weewx', 'exec']
WEEWX = 'weewx-rtldavis-v2'
INFLUX = 'weewx-influxdb'
QC_FIELD = 'err0015_backfill_qc'   # float 1 on each inserted InfluxDB point (DEC-0032's shape)
SELF = os.path.abspath(__file__) if '__file__' in globals() else None

ROWS_CSV = """
dateTime,usUnits,interval,outTemp,outHumidity,windSpeed,windDir,windGust,windGustDir,rain,rainRate,radiation,UV,dewpoint,windchill,heatindex,humidex,appTemp,windrun,txBatteryStatus,consBatteryVoltage,hail,hailRate,heatingTemp,heatingVoltage,referenceVoltage,supplyVoltage
1796621400,1,1,56.440000000000012,93.0,2.1666666666666665,151.70257284833519,6.0000000000000009,199.600790513834,0.01,0.18645349190944854,1.757936,0.04,54.43969837055684,56.440000000000012,56.155000000000015,60.961337957592022,56.59453021819651,0.036111111111111108,0.0,,2567.0,3451.0,2505.0,,0.033333333333333333,
1796621460,1,1,56.5,93.1,2.6875,147.74208489772329,5.0,123.90118577075098,0.0,0.21818181811227277,1.757936,0.04,54.528669764951047,56.5,56.2257,61.069073843002329,56.389002330703029,0.044791666666666667,0.0,2805.0,,,,3109.0,,1.5
1796621520,1,1,56.5,93.1,1.7333333333333334,220.44744025821106,3.0000000000000004,226.63636363636363,0.0,0.21939393931975765,,0.04,54.528669764951047,56.5,56.2257,61.069073843002329,56.926454834869702,0.028888888888888891,0.0,,,3114.0,2481.0,,,
1796621580,1,1,56.55,93.1,3.1176470588235294,222.71960922483871,7.0,229.33992094861659,0.01,0.22924369742036307,1.757936,,54.578234902711913,56.55,56.280699999999996,61.145727904436015,56.212258404425995,0.051960784313725493,0.0,,2569.0,,,3107.0,,
1796621640,1,1,56.6,93.1,1.0,213.84738707010314,3.0000000000000004,209.06324110671937,0.01,0.2717671516531493,,,54.627799992723496,56.6,56.3357,61.222425555331157,57.470632565976352,0.016666666666666666,0.0,2678.0,,,2464.0,,,
1796621700,1,1,56.6,,1.7857142857142858,229.49034783434394,3.0000000000000004,234.74703557312253,0.01,0.32597207293456509,1.757936,,,56.6,,,,0.029761904761904764,0.0,,2554.0,3017.0,,,0.03,
1796621760,1,1,56.6,93.1,1.8125,205.53052009425818,4.0,190.13833992094862,0.02,0.39078317284724101,1.757936,0.04,54.627799992723496,56.6,56.3357,61.222425555331157,57.012976503476352,0.030208333333333334,0.0,2644.0,,,,3004.0,,
1796621820,1,1,56.625,93.2,0.53333333333333333,123.73981825953959,1.0,134.71541501976284,0.01,0.50617011149567359,1.757936,0.04,54.68207188578063,56.625,56.3679,61.276708568486711,57.775567459126094,0.0088888888888888889,0.0,,,2946.0,2621.0,,,1.48
1796621880,1,1,56.650000000000006,93.2,2.0714285714285716,134.77364580902355,3.0000000000000004,150.93675889328063,0.0,0.4309485255050981,,0.04,54.706857645534811,56.650000000000006,56.395400000000009,61.315099446570798,56.942014505475783,0.034523809523809526,0.0,,2562.0,,,3042.0,0.033333333333333333,
1796621940,1,1,56.733333333333327,93.2,2.2,127.47863858027088,8.0,130.66007905138341,0.0,0.3701800775239612,1.757936,0.04,54.789476759779554,56.733333333333327,56.487066666666657,61.443148101036542,56.979000267828312,0.036666666666666667,0.0,2539.0,,,2567.0,,,
1796622000,1,1,56.760000000000005,93.2,0.94444444444444442,155.58812562131561,2.0,211.76679841897234,0.01,0.33430718138902255,1.757936,0.04,54.815914848740306,56.760000000000005,56.516400000000004,61.4841493921965,57.721240267003566,0.015740740740740739,0.0,,2890.0,2975.0,,,,1.47
1796622060,1,1,56.79999999999999,93.3,0.9,75.467278328722784,2.0,91.458498023715421,0.0,0.33356962020668352,1.757936,,54.885056249647377,56.79999999999999,56.565099999999987,61.561696669149612,57.808165344640962,0.015000000000000001,0.0,2575.0,,,,2796.0,,
1796622120,1,1,56.86,,1.5625,190.21638486706232,4.0,165.80632411067194,0.0,0.32696202525835444,1.757936,0.04,,56.86,,,,0.026041666666666668,0.0,,3187.0,2902.0,2698.0,,,
1796622180,1,1,56.875,93.3,1.3125,182.56191287167906,3.0000000000000004,206.35968379446641,0.0,0.31259674155684014,1.757936,,54.959422976150819,56.875,56.647600000000004,61.677177144200797,57.674416185691172,0.021875,0.0,2832.0,,,,2486.0,,1.4566666666666668
1796622240,1,1,56.9,,1.0769230769230769,216.74727821587311,2.0,206.35968379446641,0.0,0.3068751994775869,,0.04,,56.9,,,,0.017948717948717947,0.0,,,3089.0,2776.0,,0.033333333333333333,
1796622300,1,1,56.9,93.3,0.625,126.89563482433252,1.0,263.13438735177863,0.0,0.25989021426415215,,0.04,54.984211861818352,56.9,56.6751,61.715692672726078,58.094542508622837,0.010416666666666666,0.0,,3204.0,,,2451.0,,
1796622360,1,1,56.95,,0.53846153846153844,152.04557534970508,1.0,129.30830039525694,0.0,0.22407170715846636,1.757936,,,56.95,,,,0.0089743589743589737,0.0,2840.0,,,2999.0,,0.036666666666666667,
1796622420,1,1,57.0,93.3,1.1875,205.92261604102359,2.0,203.65612648221344,0.0,0.24373349558099677,1.757936,0.04,55.08336728865396,57.0,56.7851,61.869865180848436,57.909281604189459,0.019791666666666666,0.0,,3111.0,3083.0,,,,
1796622480,1,1,57.05,93.3,0.73333333333333328,211.76679841897231,1.0,211.76679841897234,0.0,0.22301446332772451,1.757936,,55.132944932571171,57.05,56.8401,61.947017781640611,58.230926040949854,0.012222222222222221,0.0,3067.0,,,,2619.0,,1.4333333333333334
1796622540,1,1,57.066666666666663,93.3,1.4666666666666666,218.70071912336562,3.0000000000000004,206.35968379446641,0.01,0.21148210108832799,1.757936,0.04,55.149470803580542,57.066666666666663,56.858433333333331,61.972745159966522,57.839809812492533,0.024444444444444442,0.0,,,3170.0,2936.0,,0.033333333333333333,
1796622600,1,1,57.066666666666663,93.3,1.0625,212.76968725921256,2.0,223.93280632411069,0.0,0.17651376145104591,,0.04,55.149470803580542,57.066666666666663,56.858433333333331,61.972745159966522,58.067464366659195,0.017708333333333333,0.0,,3148.0,,,2745.0,,
1796622660,1,1,57.1,93.4,2.25,146.26557181061403,4.0,103.62450592885375,0.0,0.15318042811771251,1.757936,0.04,55.212017983043808,57.1,56.8998,62.040416160757289,57.451928675548331,0.0375,0.0,2891.0,,,2902.0,,,1.4233333333333333
1796622720,1,1,57.120000000000005,,1.411764705882353,185.94133403871138,7.0,192.84189723320159,0.0,0.10342147867132653,1.757936,0.04,,57.120000000000005,,,,0.023529411764705886,0.0,,3090.0,3118.0,,2679.0,0.03,
1796622780,1,1,57.2,,2.3076923076923075,182.51823743679921,5.0,200.95256916996047,0.0,0.076781933647119258,1.757936,,,57.2,,,,0.038461538461538457,0.0,2991.0,,,2821.0,,,
1796622840,1,1,57.20000000000001,93.4,0.6470588235294118,143.01909140378444,3.0000000000000004,123.90118577075098,0.0,0.075898542883583373,1.757936,0.04,55.311186009341824,57.20000000000001,57.009800000000013,62.195003275843604,58.486627961775497,0.010784313725490196,0.0,,3062.0,3282.0,,,,1.41
1796622900,1,1,57.20000000000001,,1.3846153846153846,192.30377409836294,2.0,86.051383399209485,0.0,0.058320395185580819,1.757936,0.04,,57.20000000000001,,,,0.023076923076923075,0.0,2906.0,,,,2668.0,0.03,
1796622960,1,1,57.25,93.3,3.7692307692307692,197.98685811912236,6.0000000000000009,214.47035573122528,0.01,0.078762886561538459,,,55.331255044904246,57.25,57.0601,62.256071970584671,56.784455500587988,0.062820512820512819,0.0,,,3106.0,2757.0,,,
1796623020,1,1,57.333333333333322,93.4,2.6,240.28107328468849,4.0,227.98814229249012,0.0,0.083408934682666663,,,55.443409760506462,57.333333333333322,57.156466666666653,62.401396748763546,57.562502944135495,0.043333333333333335,0.0,,3107.0,,,2781.0,,
1796623080,1,1,57.46,93.5,2.1875,220.73982332162294,6.0000000000000009,205.00790513833991,0.0,0.08079896906625,,0.04,55.598536430239122,57.46,57.300500000000007,62.614184312362767,57.971694207598617,0.036458333333333336,0.0,2967.0,,,2790.0,,0.033333333333333333,
1796623140,1,1,57.5,93.5,3.0909090909090908,220.68702535981441,6.0000000000000009,219.87747035573122,0.0,0.084648547294545448,1.757936,,55.638208587096528,57.5,57.344500000000004,62.676279473556917,57.515703768786068,0.051515151515151514,0.0,,3253.0,3297.0,,,,
1796623200,1,1,57.566666666666663,93.5,0.875,221.49139410163892,1.0,195.54545454545453,0.01,0.11158536581634146,1.757936,0.04,55.704328784639266,57.566666666666663,57.417833333333327,62.779835407477478,58.852012611435399,0.014583333333333334,0.0,2759.0,,,,2868.0,,1.3866666666666667
1796623260,1,1,57.633333333333333,93.6,1.5625,218.3050581135517,3.0000000000000004,210.41501976284584,0.0,0.12493902436225612,1.757936,,55.799958074703426,57.633333333333333,57.495866666666665,62.899996696640734,58.562591727060152,0.026041666666666668,0.0,,,3397.0,2528.0,,0.033333333333333333,
1796623320,1,1,57.70000000000001,93.6,0.52941176470588236,185.48230978450874,2.0,186.08300395256916,0.0,0.12619799135655668,1.757936,0.04,55.866086753906508,57.70000000000001,57.569200000000016,63.003753793244258,59.232767843969825,0.0088235294117647058,0.0,,2962.0,,,2864.0,,
1796623380,1,1,57.7,93.6,0.42857142857142855,211.99354699956521,1.0,206.35968379446641,0.0,0.12940766545191637,,,55.866086753906494,57.7,57.5692,63.003753793244258,59.28956807926393,0.0071428571428571426,0.0,2907.0,,3140.0,2774.0,,,
1796623440,1,1,57.775000000000006,93.6,3.125,201.99715478583408,6.0000000000000009,173.91699604743084,0.0,0.10768855498293438,1.757936,,55.940481424055136,57.775000000000006,57.651700000000005,63.120576786198171,57.870110990362548,0.052083333333333336,0.0,,2730.0,,,3021.0,,
"""

# archive column -> InfluxDB field, as prod's uploader names them
FIELDS = {
    'outTemp': 'outTemp_F', 'outHumidity': 'outHumidity', 'windSpeed': 'windSpeed_mph',
    'windDir': 'windDir', 'windGust': 'windGust_mph', 'windGustDir': 'windGustDir',
    'rain': 'rain_in', 'rainRate': 'rainRate_inch_per_hour', 'radiation': 'radiation_Wpm2',
    'UV': 'UV', 'dewpoint': 'dewpoint_F', 'windchill': 'windchill_F', 'heatindex': 'heatindex_F',
    'humidex': 'humidex_F', 'appTemp': 'appTemp_F', 'windrun': 'windrun_mile',
    'txBatteryStatus': 'txBatteryStatus', 'consBatteryVoltage': 'consBatteryVoltage_hertz',
    'hail': 'hail_hertz', 'hailRate': 'hailRate_hertz', 'heatingTemp': 'heatingTemp_hertz',
    'heatingVoltage': 'heatingVoltage_hertz', 'referenceVoltage': 'referenceVoltage_volt',
    'supplyVoltage': 'supplyVoltage_volt',
}
TOTALS = {'hourRain_in': 3600, 'rain24_in': 86400, 'dayRain_in': None}  # None = since local midnight


def calibrate(row: dict) -> dict:
    """Prod's [StdCalibrate] floors, as the live config spells them."""
    out = dict(row)
    if out.get('radiation') is not None and 1.75 < out['radiation'] < 1.77:
        out['radiation'] = 0.0
    if out.get('UV') is not None and 0.01 < out['UV'] < 0.05:
        out['UV'] = 0.0
    return out


def load_rows(text: str = ROWS_CSV) -> list[dict]:
    rows = []
    for r in csv.DictReader(io.StringIO(text.strip())):
        row: dict = {k: (None if v == '' else float(v)) for k, v in r.items()}
        for k in ('dateTime', 'usUnits', 'interval'):
            row[k] = int(row[k])
        rows.append(calibrate(row))
    return rows


def day_start(ts: int) -> int:
    """The local midnight whose (midnight, midnight + 1 day] holds ts."""
    d = dt.datetime.fromtimestamp(ts - 1, ZoneInfo(TZ_NAME))
    return int(d.replace(hour=0, minute=0, second=0, microsecond=0).timestamp())


def total(rain: dict, ts: int, span) -> float:
    # The uploader's dayRain resets AT midnight (weewx's startOfDay), unlike the archive's day,
    # which gives the midnight record to the day before (day_start).
    lo = day_start(ts + 1) if span is None else ts - span
    return sum(v for t, v in rain.items() if lo < t <= ts)


def same(a, b) -> bool:
    if a is None or b is None:
        return a is None and b is None
    return abs(a - b) < 1e-6


# ── archive (runs inside the weewx container) ────────────────────────────────

def row_state(db: sqlite3.Connection, rows: list[dict]) -> tuple[list[dict], list[dict]]:
    """(absent, present). A present row must equal ours in every column of the table."""
    cols = [r[1] for r in db.execute('PRAGMA table_info(archive)')]
    lack = set(rows[0]) - set(cols)
    if lack:
        sys.exit('ABORT: archive lacks columns %s' % sorted(lack))
    absent, present = [], []
    for row in rows:
        got = db.execute('SELECT * FROM archive WHERE dateTime=?', (row['dateTime'],)).fetchone()
        if got is None:
            absent.append(row)
            continue
        diff = [c for c, v in zip(cols, got) if not same(v, row.get(c))]
        if diff:
            sys.exit('ABORT: a different row already sits at %d (columns %s)' % (row['dateTime'], diff[:6]))
        present.append(row)
    stray = db.execute('SELECT COUNT(*) FROM archive WHERE dateTime>=? AND dateTime<=?',
                       (rows[0]['dateTime'], rows[-1]['dateTime'])).fetchone()[0] - len(present)
    if stray:
        sys.exit('ABORT: %d rows in the window are not ours' % stray)
    return absent, present


def backup(db: sqlite3.Connection, out_dir: str) -> None:
    os.makedirs(out_dir, mode=0o700, exist_ok=True)
    path = os.path.join(out_dir, 'weewx.sdb.pre-err0015')
    if os.path.exists(path):
        print('backup exists: %s' % path)
        return
    dst = sqlite3.connect(path + '.tmp')
    db.backup(dst)
    ok = dst.execute('PRAGMA integrity_check').fetchone()[0]
    dst.close()
    if ok != 'ok':
        sys.exit('ABORT: backup failed its integrity check: %s' % ok)
    os.chmod(path + '.tmp', 0o600)
    os.rename(path + '.tmp', path)
    print('backup written: %s' % path)


def day_tables(db: sqlite3.Connection) -> list[str]:
    return [r[0] for r in db.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'archive\\_day\\_%' ESCAPE '\\' "
        "AND name != 'archive_day__metadata' ORDER BY name")]


def save_day(db: sqlite3.Connection, sod: int, path: str) -> None:
    """The day's summary rows as they were, for --revert. The first run's copy is never replaced."""
    if os.path.exists(path):
        return
    rows = {t: db.execute('SELECT * FROM %s WHERE dateTime=?' % t, (sod,)).fetchone() for t in day_tables(db)}
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(rows, f)
    os.rename(path + '.tmp', path)


def add_records(path: str, rows: list[dict]) -> None:
    """weewx's own add-record path, so each record folds into the day's summary and the highs and
    lows from live samples stay. Rows and summaries commit together."""
    os.environ['TZ'] = TZ_NAME          # weewx cuts days at the process's local midnight
    time.tzset()
    import weedb  # type: ignore[import-not-found]
    import weewx.manager  # type: ignore[import-not-found]
    target = {'driver': 'weedb.sqlite', 'SQLITE_ROOT': os.path.dirname(os.path.abspath(path)),
              'database_name': os.path.basename(path), 'timeout': 30}
    with weewx.manager.DaySummaryManager.open(target) as mgr:
        with weedb.Transaction(mgr.connection) as cursor:
            # a write first takes the write lock, so weewxd cannot slip in between
            cursor.execute("UPDATE archive_day__metadata SET value=value WHERE name='lastUpdate'")
            before = mgr._read_metadata('lastUpdate', cursor)
            for row in rows:
                mgr._addSingleRecord(dict(row), cursor, log_success=False)
            # adding old records moves the marker back; weewxd's own value goes back
            mgr._write_metadata('lastUpdate', before, cursor)


def remove_records(db: sqlite3.Connection, rows: list[dict], saved: str) -> None:
    with open(saved, encoding='utf-8') as f:
        day = json.load(f)
    sod = day_start(rows[0]['dateTime'])
    db.execute('BEGIN IMMEDIATE')
    for row in rows:
        db.execute('DELETE FROM archive WHERE dateTime=?', (row['dateTime'],))
    for table, old in day.items():
        db.execute('DELETE FROM %s WHERE dateTime=?' % table, (sod,))
        if old is not None:
            db.execute('INSERT INTO %s VALUES (%s)' % (table, ','.join('?' * len(old))), old)
    db.execute('COMMIT')


def daily_ok(db: sqlite3.Connection, rows: list[dict]) -> bool:
    sod = day_start(rows[0]['dateTime'])
    ok = True
    for obs, col in (('rain', 'sum'), ('outTemp', 'count')):
        agg = 'SUM' if col == 'sum' else 'COUNT'
        want = db.execute('SELECT %s(%s) FROM archive WHERE dateTime>? AND dateTime<=?' % (agg, obs),
                          (sod, sod + 86400)).fetchone()[0]
        got = db.execute('SELECT %s FROM archive_day_%s WHERE dateTime=?' % (col, obs), (sod,)).fetchone()
        good = got is not None and same(got[0], want)
        print('daily summary %s %s %s: %r, archive %r %s' % (LOCAL_DAY, obs, col, got and got[0], want,
                                                          'OK' if good else 'MISMATCH'))
        ok &= good
    return ok


def archive_main(args) -> int:
    rows = load_rows()
    db = sqlite3.connect(args.db, timeout=30, isolation_level=None)
    if args.what == 'rain':
        # prod's own rain, without the backfilled minutes, for InfluxDB's running totals
        first, last = rows[0]['dateTime'], rows[-1]['dateTime']
        ours = {r['dateTime'] for r in rows}
        got = db.execute('SELECT dateTime, rain FROM archive WHERE dateTime>? AND dateTime<=? AND rain>0',
                         (first - 2 * 86400, last + 86400)).fetchall()
        print(json.dumps([[t, v] for t, v in got if t not in ours]))
        return 0
    integ = db.execute('PRAGMA integrity_check').fetchone()[0]
    print('archive integrity_check: %s' % integ)
    if integ != 'ok':
        sys.exit('ABORT: archive is not healthy')
    absent, present = row_state(db, rows)
    rain = sum(r['rain'] or 0 for r in rows)
    print('archive: %d rows (%.2f in rain); absent %d, already there %d' % (
        len(rows), rain, len(absent), len(present)))
    if absent and present:
        sys.exit('ABORT: only part of the window is there; this script writes all rows or none')
    todo = present if args.revert else absent
    if not args.apply:
        print('dry run: archive unchanged; would %s %d rows' % ('remove' if args.revert else 'insert', len(todo)))
        return 0
    saved = os.path.join(args.out_dir, 'day-rows-before.json')
    if todo:
        backup(db, args.out_dir)
        if args.revert:
            remove_records(db, todo, saved)
        else:
            save_day(db, day_start(rows[0]['dateTime']), saved)
            add_records(args.db, todo)
        print('archive: %s %d rows' % ('removed' if args.revert else 'inserted', len(todo)))
    absent, present = row_state(db, rows)
    ok = daily_ok(db, rows) and len(present if not args.revert else absent) == len(rows)
    print('archive RESULT: %s' % ('PASS' if ok else 'FAIL'))
    return 0 if ok else 1


# ── InfluxDB and orchestration (runs on the Mac) ─────────────────────────────

def run(argv, stdin=None) -> str:
    p = subprocess.run(argv, input=stdin, capture_output=True, text=True)
    if p.returncode != 0:
        sys.exit('ABORT: %s exited %d\n%s%s' % (' '.join(argv[:8]), p.returncode, p.stdout, p.stderr))
    return p.stdout


def iso(ts: int) -> str:
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def parse_points(text: str) -> dict[int, dict[str, float]]:
    """`influx query --raw` CSV -> {epoch: {field: value}}. Only record,binding=archive."""
    points: dict[int, dict[str, float]] = {}
    header = None
    for row in csv.reader(io.StringIO(text)):
        if not row or not any(c.strip() for c in row):
            header = None
            continue
        if row[0].startswith('#'):
            continue
        if header is None:
            header = row
            continue
        c = dict(zip(header, row))
        if c.get('binding') != 'archive':
            sys.exit('ABORT: a non-archive series in the window: %r' % c)
        ts = int(dt.datetime.fromisoformat(c['_time'].replace('Z', '+00:00')).timestamp())
        points.setdefault(ts, {})[c['_field']] = float(c['_value'])
    return points


def query(start: int, stop: int, fields=()) -> dict[int, dict[str, float]]:
    flux = ('from(bucket: "weewx") |> range(start: %s, stop: %s) '
            '|> filter(fn: (r) => r._measurement == "record")' % (iso(start), iso(stop)))
    if fields:
        flux += ' |> filter(fn: (r) => %s)' % ' or '.join('r._field == "%s"' % f for f in fields)
    return parse_points(run(TENANT + [INFLUX, '--', 'influx', 'query', '--raw', '-'], stdin=flux + '\n'))


def line(ts: int, fields: dict) -> str:
    return 'record,binding=archive %s %d' % (
        ','.join('%s=%r' % (k, float(v)) for k, v in sorted(fields.items())), ts)


def new_points(rows: list[dict], rain: dict) -> dict[int, dict]:
    """The InfluxDB point for each backfilled row, running totals included."""
    full = dict(rain)
    full.update({r['dateTime']: r['rain'] or 0.0 for r in rows})
    out = {}
    for r in rows:
        f = {name: r[col] for col, name in FIELDS.items() if r.get(col) is not None}
        f.update({k: total(full, r['dateTime'], span) for k, span in TOTALS.items()})
        f[QC_FIELD] = 1.0
        out[r['dateTime']] = f
    return out


def total_changes(rows: list[dict], rain: dict, stored: dict, revert: bool) -> dict[int, dict]:
    """{epoch: {total field: value to write}} for the points after the gap."""
    full = dict(rain)
    full.update({r['dateTime']: r['rain'] or 0.0 for r in rows})
    changes: dict[int, dict] = {}
    for ts, fields in sorted(stored.items()):
        for name, span in TOTALS.items():
            without, with_gap = total(rain, ts, span), total(full, ts, span)
            if same(without, with_gap) or name not in fields:
                continue
            src, want = (with_gap, without) if revert else (without, with_gap)
            if same(fields[name], want):
                continue
            if not same(fields[name], src):
                sys.exit('ABORT: %s %s = %r, expected %.4f or %.4f' % (iso(ts), name, fields[name], src, want))
            changes.setdefault(ts, {})[name] = want
    return changes


def archive_cmd(what: str, apply: bool, revert: bool) -> str:
    argv = TENANT + [WEEWX, '--', PYTHON, '-', 'archive', what]
    argv += (['--apply'] if apply else []) + (['--revert'] if revert else [])
    assert SELF is not None
    with open(SELF, encoding='utf-8') as f:
        return run(argv, stdin=f.read())


def influx_main(apply: bool, revert: bool, rain: dict) -> None:
    rows = load_rows()
    first, last = rows[0]['dateTime'], rows[-1]['dateTime']
    want = new_points(rows, rain)
    have = query(first, last + 1)
    for ts, f in have.items():
        if ts not in want or set(f) != set(want[ts]) or not all(same(f[k], want[ts][k]) for k in f):
            sys.exit('ABORT: InfluxDB already holds a different point at %s' % iso(ts))
    after = query(last + 1, last + 86400 + 1, tuple(TOTALS))
    changes = total_changes(rows, rain, after, revert)
    count = {k: sum(1 for c in changes.values() if k in c) for k in TOTALS}
    todo = len(have) if revert else len(want) - len(have)
    print('influx: points in the gap %d of %d; to %s %d; later points whose running totals change %d %s' % (
        len(have), len(want), 'delete' if revert else 'write', todo, len(changes), count))
    if not apply:
        print('dry run: InfluxDB unchanged')
        return
    saved = OUT_DIR + '/influx-totals-before.csv'
    if after and not revert:
        keep = 'epoch,field,value\n' + ''.join('%d,%s,%r\n' % (t, k, v) for t in sorted(after)
                                               for k, v in sorted(after[t].items()))
        run(TENANT + [WEEWX, '--', 'mkdir', '-p', OUT_DIR])
        if subprocess.run(TENANT + [WEEWX, '--', 'test', '-e', saved]).returncode != 0:
            run(TENANT + [WEEWX, '--', 'tee', saved], stdin=keep)
            print('influx: totals as they were saved to %s' % saved)
    lines = [line(t, f) for t, f in sorted(changes.items())]
    if revert and have:
        run(TENANT + [INFLUX, '--', 'sh', '-s'], stdin=(
            "set -e\ninflux delete --bucket weewx --start %s --stop %s "
            "--predicate '_measurement=\"record\" AND binding=\"archive\"'\n" % (iso(first), iso(last + 1))))
    elif not revert:
        lines += [line(t, f) for t, f in sorted(want.items()) if t not in have]
    for i in range(0, len(lines), 500):
        run(TENANT + [INFLUX, '--', 'influx', 'write', '--bucket', 'weewx', '--precision', 's'],
            stdin='\n'.join(lines[i:i + 500]) + '\n')
    have = query(first, last + 1)
    left = total_changes(rows, rain, query(last + 1, last + 86400 + 1, tuple(TOTALS)), revert)
    ok = len(have) == (0 if revert else len(want)) and not left
    print('influx readback: %d points in the gap, %d totals still to change: %s' % (
        len(have), len(left), 'PASS' if ok else 'FAIL'))
    if not ok:
        sys.exit(1)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[0])
    ap.add_argument('mode', nargs='?', choices=['archive'], help='internal: the in-container half')
    ap.add_argument('what', nargs='?', choices=['rows', 'rain'], default='rows')
    ap.add_argument('--apply', action='store_true', help='write; the default is a read-only dry run')
    ap.add_argument('--revert', action='store_true', help='with --apply: undo')
    ap.add_argument('--db', default=DB_PATH)
    ap.add_argument('--out-dir', default=OUT_DIR)
    args = ap.parse_args(argv)
    if args.mode == 'archive':
        return archive_main(args)
    rain = {t: v for t, v in json.loads(archive_cmd('rain', False, False))}
    print('== influxdb ==')           # first: if it fails, nothing in the archive has moved
    influx_main(args.apply, args.revert, rain)
    print('== archive ==')
    print(archive_cmd('rows', args.apply, args.revert), end='')
    print('DONE (%s)' % ('applied' if args.apply else 'dry run'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
