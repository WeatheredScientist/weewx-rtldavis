# weewx on Foundation during a marvin outage (the lifeboat runbook)

**Maintainer context: this describes the maintainer's own two hosts.** A user's install guide is
`docs/DEPLOY.md`.

**Status:** written S229 (2026-12-18) for `eaglehunt-ops#553`; design DEC-0256. **Nothing here has
run on either box yet.** The scripts pass their tests and `ops/lifeboat.sh check` (read-only) ran
clean; the rehearsal below is the first real run. Asked because marvin's NVMe needs a firmware
flash, which can mean hours to a day of marvin down.

**The idea in one paragraph.** When marvin is down, the prod stick (the RTL-SDR Blog v3) and its
antenna move to Foundation's front USB port, and the same image prod runs starts there in a
confined container, with a copy of prod's config and archive. It records to its own archive and
keeps every public upload going. When marvin is back, the stick returns, the records Foundation
captured are merged into marvin's archive, prod starts once, and InfluxDB is refilled from the
archive.

## What works and what does not while marvin is down

| Thing | During the outage |
|---|---|
| SQLite archive | Recorded on Foundation, under `/volume1/docker/weewx-lifeboat/run/weewx-data/archive/`, seeded with a copy of marvin's so day totals carry on |
| Public uploads (Weather Underground and the others in the config) | Posted from Foundation at prod's cadence, with prod's credentials |
| Barometer (WeatherLink fetch) | Works from Foundation (it needs only the internet) |
| Loop JSON file | Written on Foundation under `run/weewx-data/feed/`. **Nothing reads it there** |
| InfluxDB | **Dark.** The store is on marvin. The lifeboat's InfluxDB upload is switched off; the archive refills the store afterward |
| Dashboard | **Down.** Its static files, proxy, tunnel origin and InfluxDB all run on marvin, and the dashboard wants no read path from Foundation (its answer on `ops#553`, 2026-12-18). Weather Underground is the public fallback |
| HLF | Runs on marvin, so it is down with it. It reads marvin's archive, which holds the outage's records after the merge |
| Monitor and its mail alerts | **Dark.** `weewx_monitor.py` is a marvin host daemon. On Foundation the container's restart policy is the only recovery; nobody is paged. Read `bash ops/lifeboat.sh status` |
| Gaps in the record | The two stick moves (stop on one box to first record on the other), nothing else if all goes well |

## Measured facts this rests on (2026-12-18; re-run `bash ops/lifeboat.sh check vX.Y.Z` before the day)

- **Foundation** is amd64 (J3455), DSM 7.3.2, Container Manager installed (`/usr/local/bin/docker`),
  no container running, 9.3 TB free. Its newest weewx image is `v2.4.0`; the old prod directory is
  gone. Its front port is USB `1-3` and holds the V4L today.
- **The image:** Docker Hub's `:v2.6.0-amd64` is index `586d30c5…`, the same ID as marvin's
  `:marvin-live`. So `:vX.Y.Z-amd64` is byte-for-byte what prod runs, and its librtlsdr (v2.0.3,
  DEC-0238) is the one driving the v3 in prod since 2026-12-13. The same library drives the V4L,
  which is what makes the rehearsal possible.
- **Prod's shape** (`marvinctl inspect`): seven mounts (the data directory, the logs, and
  `influx.py`, `loop_json_writer.py`, `ogoxeUploader.py`, `sortedcontainers`, the empty
  `nas-lease`), about 70 to 80 MiB of memory, an 84 MB archive.
- **weewx fills the daily summaries itself** at start, from its `lastUpdate` mark
  (`StdArchive` calls `backfill_day_summary()`, weewx 5.6.0 `engine.py:734`). Rows appended after
  the archive's last record therefore need no `rebuild-daily`.
- **The nightly `weewx.sdb.bak`** on marvin is a SQLite Online Backup (03:15), so it is a
  consistent copy.

## The design (DEC-0256)

**Image.** `weatheredscientist/weewx-rtldavis:vX.Y.Z-amd64` from Docker Hub, where `vX.Y.Z` is what
prod runs on the day. `kit vX.Y.Z` pulls it ahead of time, so the outage does not depend on Hub. If
prod runs a release that is not on Hub yet (v2.7.0 right after its restart), publish it first
(`marvinctl push`, the usual release step) or run the lifeboat on the previous release: the archive
and the config are compatible across a minor version.

**The kit.** One stream from marvin to Foundation carries the live `weewx.conf`, an archive copy
and the four mounted files. It runs marvin (root) to `ssh` to Foundation without landing on the
Mac's disk, a share, or git. On Foundation it lives root-only (`kit/` is `0700`, the config
`0600`). **The kit stays staged between outages (owner's call, S229)**, so the lifeboat can also
start after an unplanned failure; Foundation already holds the same config inside marvin's nightly
backups, so this adds no new place for the credentials. Refresh it after any config change that
matters, and after a release.

**The container.** `MARVIN-DEC-0229`'s confined shape, with two named departures:

| Flag | Value | Note |
|---|---|---|
| `--user 0 --cap-drop ALL --security-opt no-new-privileges` | as DEC-0229 | root in the container, no capabilities; DSM has no `t-weewx` |
| `--device` | **one node**, resolved from port `1-3` at each start | never `/dev/bus/usb` |
| `-e RTLSDR_DEVICE` | the serial read from that port's sysfs entry | the script also refuses unless exactly one RTL2832U is plugged into Foundation |
| `-e BIAS_TEE=0` | as prod | the LNA stays out |
| `--memory 512m` | DEC-0229 started at 256m for a decoder-only run | prod uses 70 to 80 MiB with every uploader |
| `--log-driver json-file`, 10m x 3 | as DEC-0229 | DSM's own `db` driver cannot be capped |
| network | **default bridge** (departure) | the uploads and the barometer fetch need the internet. No port is published |
| `--restart unless-stopped` | (departure; DEC-0229's runs used `no`) | the driver exits on a lost decoder and expects a restart (DEC-0237) |
| stop | `docker kill`, never `docker stop` | DEC-0008 |

**Config edits, on Foundation's copy only** (`ops/lifeboat_conf.py`, two lines, everything else
byte-for-byte): the tuner gain goes from marvin's 372 to **496**, the v3's value at Foundation's
antenna position before the move to marvin (DEC-0115); and `[[Influx]] enable` goes to `false`.
Marvin's own config is never edited, and nothing changed on Foundation travels back.

**Data directory.** `/volume1/docker/weewx-lifeboat/`: `kit/` (standing), `run/` (the real
lifeboat's data; while it exists, it holds records not yet retired), `rehearsal/`, `ops/`, and
`returned-<stamp>/` after each outage.

**The way back.** `ops/lifeboat_merge.py` inserts into marvin's archive only the lifeboat's rows
**newer than marvin's last record**. `dateTime` is the primary key, so a duplicate cannot exist,
and the strictly-newer rule makes a re-run a no-op and lets weewx fill the daily summaries itself
at the next start. InfluxDB is then refilled for the merged window with the existing
`ops/backfill_container.py`; a point rewritten with the same time and tags replaces itself, so that
step cannot duplicate either. The uploads were already posted from Foundation, and weewx does not
re-post archive rows it did not generate.

## Before the day (do these once the PR is merged; the owner is home through 12-24)

1. `ops#553`'s other two asks are done: ops amended `OPS-DEC-0188`; heartofgold wrote the
   stick-move step (its `docs/runbooks/RB-weewx-lifeboat-stick-move.md`) and keeps Container
   Manager installed (answered 2026-12-18). **heartofgold reviews the two root scripts for marvin
   against the merged commit before their first live use**, and `kit` is the first of them: its
   first review (2026-12-18) asked for fixes, which are in; wait for its re-check on `ops#553`
   before step 3.
2. Read-only check:

   ```bash
   bash ops/lifeboat.sh check v2.6.0
   ```

3. Make the standing kit and pull the image (one Secretive touch, then one password). Prod keeps
   running; its live database is not opened (the archive copy is the nightly dump):

   ```bash
   bash ops/lifeboat.sh kit v2.6.0
   ```

4. Rehearse (next section).

## Rehearsal (does not touch prod)

The rehearsal runs the lifeboat's exact container shape on Foundation against **whatever stick is
on the front port, today the V4L**, with `--network none`. It holds prod's uploader credentials,
so staying offline is what keeps it from double-posting; a test pins that flag.

```bash
bash ops/lifeboat.sh rehearse v2.6.0
```

```bash
bash ops/lifeboat.sh status
```

```bash
bash ops/lifeboat.sh rehearse-stop
```

**It proves:** the pull and the digest; the kit transfer and its root-only install; that prod's
config loads on Foundation with the real mounts; the device resolve and the one-node grant; decode
and archive records (`GREEN` needs a `dongle:` line and two records within 5 minutes); the loop
file; and, in a separate one-shot container, that Foundation's bridge network can open an outbound
TLS connection (a handshake only, no data sent).

**Expected noise:** every uploader and the barometer fetch fail in the rehearsal's log, because it
has no network. Pressure is missing from its records for the same reason.

**The merge** is rehearsed without writing: after a real `stop` there is an export to dry-run
(`return --dry-run`), and the rule itself is covered by `tests/test_lifeboat.py`. Rehearsal records
come from another stick and antenna and are **never merged**: the rehearsal has no export step.

## The day: marvin goes down (planned)

heartofgold's order for the NVMe flash (`ops#553`): `leave`, stick move, lifeboat up, the flash, a
cold power-down, power on, the flash readback, stick back, `return`.

1. **Leave marvin.** Stops the monitor and then prod, keeps both from starting at marvin's next
   boot, and makes a final kit from the stopped archive (one Secretive touch). The monitor goes
   too because `weewx-monitor.service` carries `Wants=weewx.service`: left enabled, it starts
   prod at every boot (heartofgold removes that line after the flash, its `BACKLOG.md` E42). The
   kit step refuses unless prod is really stopped, so the final kit is never the nightly copy. No
   deploy hold is set for the flash (its
   preflight refuses while one is), so no flag is needed. If a hold is on for another reason,
   `--past-hold` is the owner's yes to go past it:

   ```bash
   bash ops/lifeboat.sh leave
   ```

   Expect a page from marvin's `marvin-prod-freshness` check (20 minutes without a new record) if
   marvin stays up that long after this step. The monitor is off, so it sends no mail.

   **If `leave` fails partway,** it prints the state: the monitor is off and prod is stopped or
   about to be, and nothing restarts it. Fix what it names and run `leave` again, or call the day
   off (below).

   **Calling the day off after `leave`,** when the lifeboat recorded nothing (the stick never
   left marvin, or is back on port `5-1`): there is nothing to merge, so `return` and `stop` have
   no part in it. Start prod, then the monitor:

   ```bash
   marvinctl --tenant weewx enable --now weewx.service
   ```

   ```bash
   marvinctl --tenant weewx enable --now weewx-monitor.service
   ```

   If the lifeboat did record, take the normal way back instead.

2. **Move the v3 and its antenna** to Foundation's front port (`1-3`), per heartofgold's
   `RB-weewx-lifeboat-stick-move.md`. The V4L comes out of Foundation entirely: the script refuses to start with two
   RTL2832U sticks plugged in. Tell marvin before its jack is touched (the v3's grant is narrowed to
   its port).
3. **Start the lifeboat** (one password). It installs the final kit, seeds `run/`, applies the two
   config edits, and reads back:

   ```bash
   bash ops/lifeboat.sh start v2.6.0
   ```

4. Check on it whenever (read-only, no password):

   ```bash
   bash ops/lifeboat.sh status
   ```

**If the lifeboat stops decoding** (the stick re-enumerated, a NAS reboot): run `start` again. It
re-resolves the device node, recreates the container, and reuses `run/` as it is, so no record is
lost.

## The way back

1. marvin is up and healthy (heartofgold's call). `weewx.service` and `weewx-monitor.service`
   are still disabled, so prod has not started.
2. **Stop the lifeboat** and export its archive (one password):

   ```bash
   bash ops/lifeboat.sh stop
   ```

3. **Move the v3 and its antenna back** to marvin's port (`5-1`).
4. **Return** (one Secretive touch). It checks that the lifeboat is stopped and its export is
   newer than the lifeboat's last write, merges, checks the stick is on marvin, enables and starts
   prod once, verifies from `logs/weewx.log`, enables the monitor, and refills InfluxDB:

   ```bash
   bash ops/lifeboat.sh return
   ```

   To look before writing, run
   `bash ops/lifeboat.sh return --dry-run` first: it prints the row count, the gap, and stops.
5. Read the first hour of prod's log for anything new. The dashboard's `eh_rollup` needs no step:
   its nightly task (05:15 UTC) re-aggregates the trailing 35 days and overwrites, so the run after
   the refill rebuilds the outage's days (dashboard's answer on `ops#553`). A nightly run that lands
   mid-refill leaves partial days until the next night. To check or heal at once, the dashboard
   repo's `scripts/verify_rollup.py`.
6. **Retire** Foundation's run directory once the merge is verified (one password). The archive
   and logs move to `returned-<stamp>/`; the standing kit stays:

   ```bash
   bash ops/lifeboat.sh done
   ```

**If the flash goes badly** and marvin is not coming back today: after `stop`, simply `start`
again. The lifeboat resumes on its own archive. If marvin is rebuilt from its backup, its archive
ends at the last nightly dump; the merge still works, because the lifeboat's archive holds
everything after that point (its seed came from marvin).

### If the merge refuses

Every refusal ends in an `ABORT:` line and leaves prod and its monitor stopped. Do not start them
by hand: a prod that records before the merge makes the merge refuse the lifeboat's rows as older.
The lifeboat's records stay on Foundation (`run/` and the export) until `done`.

- **"is not stopped":** the merge wants `weewx.service` and `weewx-monitor.service` both
  `inactive` or `failed`, with no prod container, before the dry run, just before the write, and
  after it. A unit in a restart loop does not count as stopped. Disable both (monitor first, as
  under "An unplanned outage") and run `return` again.
- **"started DURING the merge":** the rows are in, but prod may have written beside them. Stop
  both units, roll the merge back (below), and run `return` again.
- **Exit 3, "rows older than the live archive's last record":** marvin recorded after the
  lifeboat's seed was taken *and* the lifeboat holds rows from inside that span. It should not
  happen in the planned flow (the final kit is taken after prod stops). Nothing was written. Do
  not force it: bring it to a session, because merging those rows needs a `weectl database
  rebuild-daily` for the affected days.
- **Exit 2, different columns or units:** the two archives were written by images with different
  schemas. Nothing was written.
- **Exit 2, "integrity_check" or "not seeded from this archive":** one of the two files is
  damaged, or the lifeboat's first record is not in marvin's archive. Nothing was written. Bring
  it to a session.
- **A failed write:** the merge runs in one transaction that also holds its checks; a failure
  rolls it back, the archive is as it was, and no refill window is left behind.
- **Rollback of a merge:** the script leaves `archive/weewx.sdb.bak-lifeboat-<stamp>` beside the
  archive, taken just before it wrote. With prod and its monitor stopped, first look for
  `archive/weewx.sdb-journal` or `archive/weewx.sdb-wal`: **if either exists, restore nothing and
  bring it to a session**, because a copy laid beside a hot journal can corrupt the restored
  file. With neither there, copy the backup over `weewx.sdb` as `t-weewx` (an owner step).

### If the InfluxDB refill fails

`return` ends in `RED`, never `GREEN`: `ops/backfill_container.py` exits nonzero when a write
fails or when it finds no record in the window. Prod is up and the archive is merged; only
InfluxDB lacks the window. Nothing needs undoing, because the refill is idempotent. Fix what the
output names, then (`refill` also ends `RED` if the monitor is not running):

```bash
bash ops/lifeboat.sh refill
```

If prod itself did not verify, `return` stops before the monitor is enabled and says so; once prod
is healthy, enable the monitor (`marvinctl --tenant weewx enable --now weewx-monitor.service`) and
run `refill`.

## An unplanned outage

The same commands minus `leave`: move the stick, `start vX.Y.Z` with the standing kit. The seed is
then as old as the last `kit`, so the day's totals (rain since midnight) start from the lifeboat's
first record, and marvin's records from after the kit up to the failure exist only on marvin. The
merge afterward is unchanged. Nothing was disabled, so prod and its monitor start on their own
when marvin boots, and prod loops without a stick; stop both before the stick goes back and before
`return`, the monitor first:

```bash
marvinctl --tenant weewx disable --now weewx-monitor.service
```

```bash
marvinctl --tenant weewx disable --now weewx.service
```

## Unverified until the real outage

1. **The v3 on Foundation at gain 496.** That was its setting there until 2026-08-28; the
   antenna's exact position now is whatever the stick-move step gives.
2. **Live uploads from Foundation's bridge network.** The rehearsal proves only an outbound TLS
   handshake.
3. **The restart policy across a re-enumerated stick.** The container holds one device node; if
   the node number changes, Docker's own restart cannot succeed and `start` must be re-run. How
   Docker behaves when the node is gone is not measured.
4. **The real merge and the InfluxDB refill.** Both tools are tested or already used in prod, but
   never together on a real outage window.
5. **`marvinctl disable` / `enable --now` on `weewx.service`** as the stop and the single start.
   Both are tenant verbs; `restart` is the one prod has used.
6. **The stream through `ssh nas-admin`** (tar in, cat out). Foundation has blocked `scp` before;
   plain `ssh` with a pipe is the form that has worked.

## Scripts

| File | Runs on | Does |
|---|---|---|
| `ops/lifeboat.sh` | the Mac | every owner step, one command each; `check` and `status` are read-only |
| `ops/lifeboat_nas.sh` | Foundation, root | stage, start, rehearse, stop, done |
| `ops/lifeboat_marvin_root.sh` | marvin, root | the kit (to stdout) and the merge |
| `ops/lifeboat_conf.py` | in a throwaway container | the two config edits on Foundation's copy |
| `ops/lifeboat_merge.py` | in a throwaway container | archive export and the strictly-newer merge |
