# ERR-0013 backfill: design (S217, #620)

Status: **applied 2026-12-04 about noon ET, RESULT: PASS** (fifth run; the four before it stopped
with the archive untouched, below). 10,669 of 33,788 rows changed in the archive and InfluxDB;
`archive_day_windGust10` rebuilt for 36 days. Confirmed outside the script: archive 33,788 of
33,788 at target, integrity ok, 38 day rows all on Eastern midnights and equal to the archive max;
InfluxDB read back in full through the dashboard proxy, 10,669 of 10,669 changed points at target.
The script is `ops/err0013_gust10_backfill.py`; its tests are `tests/test_err0013_backfill.py`.
DEC-0236's window (no restart, no image swap, no receiver touch until 2026-12-13) is unaffected:
the run restarts nothing and does not touch the receiver.

## What is wrong

DEC-0251 fixed the driver in v2.5.0 (prod 2026-12-02 23:03:03 ET). Every archive row and InfluxDB
point of `windGust10` from 2026-10-28 12:30 ET to 2026-12-02 22:08 ET (the last row before the
restart) holds the ISS's raw gust, where the fixed driver stores `round(calc_wind_speed_ec(raw,
angle))`. Measured on the live archive (read-only, 2026-12-04): **33,788 rows**, raw 3+ mph in
20,441, raw 20+ mph in 182, largest raw 25. All `usUnits = 1`, all whole-mph values.

## Where the data lives

- Archive: `weewx.sdb` on marvin, bind-mounted rw into `weewx-rtldavis-v2` as `/opt/weewx-data`,
  owner `t-weewx` (996:986), `journal_mode = delete`. Not the NAS: the NAS holds nothing weewx uses.
- InfluxDB: `weewx-influxdb.service` on marvin, bucket `weewx`, series `record,binding=archive`,
  field `windGust10_mph`. Server, org and token are in the container's own `weewx.conf`, read by the
  script and never printed. `marvinctl exec-ro` has no network, so only the live container reaches it.

## The rule

Per archive row before the cutoff (`dateTime < 2026-12-03 04:03:03 UTC`; the 23:03 record was never
written, so no row straddles it):

    raw    = windGust10 as stored (integer mph)
    angle  = windGustDir of the strongest per-minute windGust among this record and the nine before
             it, else this record's windDir, else none
    target = round(calc_wind_speed_ec(raw, raw_angle(angle)))
             with no angle: raw + the table's most common offset for that raw (0 below raw 6)

`calc_wind_speed_ec` is imported from the driver in the container, so the table cannot drift from
the one DEC-0251 shipped; a three-probe self-check refuses a stand-in. `raw_angle` inverts the
driver's `wind_dir_pro` formula and folds to the table's 0..128 half the way the table does.

Why an angle at all: the table is not flat. Raw 7 to 19 mph is +1 at about 87% of angles but +2 to
+4 near the table's south corner (raw angle 112 to 120, about 160 to 170 degrees), and raw 20 and
up spreads wider. DEC-0251 said "exact below raw 20" for a rule on the value alone; it is exact
only where the angle does not matter. The archive has no packet angle, so the best available is
the direction of the strongest gust sample in the ten minutes the ISS maximum covers: the ISS's
10-minute maximum came from that window, and `windGustDir` is the direction of the sample that set
the minute's `windGust`. The driver itself used `pkt[2]`, the direction at the moment message 9
arrived, which this approximates.

Rows with no direction anywhere in the window (272 of 33,788, calm minutes) take the modal offset.

### Which rule: measured, not argued

The archive's per-minute `windGust` is Envoy-corrected, so a true corrected 10-minute maximum should
equal the largest `windGust` in its ten minutes, never sit below it. Agreement over the 13,015 rows
whose window holds a `windGust` of 5 or more (share of rows equal / below / above that maximum):

| Rule | equal | below | above |
|---|---|---|---|
| raw, as stored | 24% | 72% | 4% |
| flat +1 from raw 6 | 66% | 18% | 16% |
| table at the record's own `windDir` | 57% | 27% | 16% |
| **table at the strongest gust's `windGustDir` (chosen)** | **70%** | **18%** | **12%** |
| post-v2.5.0 rows, the real thing (228 rows, small sample) | 57% | 26% | 16% |

The chosen rule is the best of the four and no worse than what the fixed driver measures on itself;
the residual disagreement is the ISS sampling differently from message 1, not rule error.

## Error bound

Per row the script computes the spread of the table's answer over the chosen angle plus or minus 12
raw-angle units (about 17 degrees), the plausible gap between the gust sample's direction and
`pkt[2]`. On the live data: spread 0 for 26,865 rows (79%, exact under that uncertainty), 1 mph for
6,389 (19%), 2 mph for 533 (1.6%), 3 mph for 1 row. So **a corrected value is within 1 mph of what
v2.5.0 would have stored for 98% of rows, within 2 mph for all but one.** The offsets applied: 0 on
23,119 rows (raw under 6, or an angle where the table is 0), +1 on 10,286, +2 on 382, +3 on 1.
10,669 rows change.

## Columns and stores touched

- Archive: `windGust10` only. No other column derives from it (checked: it is no input to
  `windrun`, `appTemp`, `windchill`, `ET`), so none needs a follow-up, unlike ERR-0004's wind
  correction. `archive_day_windGust10` is rebuilt for 2026-10-28 to 2026-12-02 (36 local days)
  with `weectl database rebuild-daily windGust10 --from --to`: that one type only, local dates, never
  today, safe while weewxd runs.
- InfluxDB: `windGust10_mph` at the same series key and nanosecond timestamp (a write merges into
  the existing point, leaving every other field), plus a sparse float field `windGust10_ec_qc = 1` (float, as every existing `*_qc`: an integer write is refused 422) on
  changed points only, like `rain_qc` (DEC-0032). Only changed points are written.
- Loop feed and external uploaders: untouched (the feed is immutable; no uploader sends `windGust10`).
- The #584 readout (DEC-0245's check B) can use the whole history after this, not only post-v2.5.0.

## Snapshot first (the nas-data-correction-ops lesson)

Before any write, the first apply saves, under `/opt/weewx-data/corrections/err0013/` (mode 0700,
files 0600, never overwritten):

1. `weewx.sdb.pre-err0013`: SQLite's online backup of the whole archive (about 78 MB; 750 GB free),
   integrity-checked.
2. `archive_windgust10_original.csv`: every affected `dateTime`, its original, its target. Written
   last, so its presence means the copy is whole.

That CSV is also what makes a re-run safe (below) and what `--revert` reads. InfluxDB's before-state
is the same CSV: the script refuses to start if InfluxDB differs from the archive original anywhere.

## Order of a run, and why

1. Read-only checks: archive integrity, US units, whole-mph values, InfluxDB tag set exactly
   `{binding}` (else a write would fork the series), InfluxDB equals the archive original (or the
   target, on a re-run) at every timestamp. Any surprise stops the run with nothing written.
2. Snapshot.
3. InfluxDB writes (batches of 500). Before the archive on purpose: if InfluxDB fails, the archive
   has not moved and the stores still agree.
4. Archive: one `BEGIN IMMEDIATE` transaction, each cell `UPDATE ... WHERE dateTime = ? AND windGust10
   = <original>`; a cell holding the target is accepted (earlier run), a cell holding anything else
   rolls the whole transaction back.
5. `rebuild-daily windGust10` for the affected local days.
6. Readback: every archive row at its target; every day's summary max equals the archive max;
   InfluxDB at the target. Prints PASS or FAIL and exits accordingly.

**Safe to re-run** at any point: targets always derive from the saved originals, never from a
current value, so an interrupted run completes and a finished run is a no-op.

## What the owner runs

Dry run (read-only, no password; also performs the InfluxDB cross-check the apply depends on):

    cat ops/err0013_gust10_backfill.py | marvinctl --tenant weewx exec weewx-rtldavis-v2 -- /opt/weewx-venv/bin/python3 - --dry-run

Apply (one command, no sudo, no password; the process runs as `t-weewx` inside the live container):

    cat ops/err0013_gust10_backfill.py | marvinctl --tenant weewx exec weewx-rtldavis-v2 -- /opt/weewx-venv/bin/python3 - --apply

Revert, if ever wanted: the same line with `--apply --revert` (originals back in both stores; the
`windGust10_ec_qc` flag stays as a record that the point was touched). Last resort: stop
`weewx.service`, copy `weewx.sdb.pre-err0013` over the archive as `t-weewx`, start it; every record
since the snapshot is lost from the archive (InfluxDB keeps them).

Paths and binaries were checked read-only (`marvinctl stat/ls`, `exec-ro`): archive and
`weewx-data` owned by `t-weewx`, `weectl` at `/opt/weewx-venv/bin/weectl`, the `windGust10` day
table present (38 rows then), free space ample, `weewx-data` writable by the container (rw mount).
Not testable read-only and so unproven until the apply: the live `weectl rebuild-daily windGust10`
and InfluxDB write permission of the conf token (`ops/backfill_container.py` writes with the same
conf token, the DEC-0155 precedent, but this session could not reach InfluxDB). A failure at either leaves the stores consistent and the run
re-runnable.

## First apply attempt (2026-12-04): stopped at InfluxDB's read check, nothing written

The dry-run section, snapshot and archive were never reached: InfluxDB answered the script's Flux
query 404. The conf token is the weewx writer's, and InfluxDB answers 404 (not 403) to a query a
token has no read permission for, so the likeliest cause is a write-only token. The script now
prints InfluxDB's reason with the status, and takes `--influx-write-only`: skip the InfluxDB read
check and readback, write anyway (the writer's own token and series key `record,binding=archive`).
The archive original stands in for the equality check; a readback of InfluxDB then needs a read
token (the dashboard proxy path), outside this script.

Second attempt (`--apply --influx-write-only`): the snapshot was written (kept on re-run), then
InfluxDB refused the first batch, 422 field type conflict: `windGust10_qc` already exists as a float
(the sibling cleanup's flag) and the script sent an integer. Fixed to a float.

Third attempt: refused again, now float against an existing integer. InfluxDB types a field per shard
and the first attempt's integer `windGust10_qc` had landed in the older shards while the sibling's
float sits in the newest: no single type fits every shard. The flag is now `windGust10_ec_qc`
(float), a name nothing has written. The stray integer `windGust10_qc = 1` on the points that first
attempt wrote is harmless and marks corrected points all the same. The archive had not
been touched, since InfluxDB is written first; a partial InfluxDB write is harmless because the
run is idempotent.

Fourth attempt: InfluxDB took all 10,669 points; the archive step stopped at its first row and
rolled back. 7,531 stored `windGust10` cells are not exact integers (up to 3.6e-15 off, unit
conversion residue, e.g. `3.0000000000000004`), and the UPDATE matched the original exactly. Every
archive comparison now allows 1e-6.

## Validated before the fifth run (2026-12-04, measured, not inferred)

- Live archive, read-only: all 33,788 rows still at the CSV original, none at the target, none
  other; every cell within 1e-6 of an integer.
- InfluxDB, read back in full through the dashboard proxy (DEC-0440 `agg: none`): of 33,786 points
  at the CSV's timestamps, 33,786 hold the target, all 10,669 changed points included; the other 2
  CSV rows (unchanged values) were never in InfluxDB; no point in the range lacks a CSV row.
- The live container runs as `996:986` (the snapshot files are owned by it), with
  `/var/log/weewx` a rw bind that user owns, and `TZ` set (unit: `America/New_York`; the live day
  rows sit on Eastern midnights).
- Rehearsal of the whole apply on an SQLite backup of the live archive inside `exec-ro`, with the
  real `weectl`, InfluxDB stubbed: apply PASS, re-run PASS (0 cells set), `--revert` PASS (all
  33,788 back to the original), re-apply PASS. Other columns, rows outside the range and every
  other day table unchanged; `archive_day_windGust10` keeps its 38 rows.
- The rehearsal found one more fault: in a container with no `TZ`, `weectl rebuild-daily` cut days
  at UTC midnight and added 36 stray day rows. The script now runs weectl with
  `TZ=America/New_York`, refuses to start if the day table is not cut on Eastern midnights, and its
  readback fails on any day row off one.

## The 2026-12-03 spike is not part of this

A sibling session cleared it separately (its own ERR entry and script, with backups and qc flags,
2026-12-04 9:31 AM ET). This script carries no code for it. Its rows (the 08:37 record's gust and
the `windGust10` for 08:39 to 08:46) are all after the cutoff, and the backfill reads only rows
before it and skips NULL cells, so the eight nulled `windGust10` values stay NULL.
