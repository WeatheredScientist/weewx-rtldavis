# Decisions in full: DEC-0200 to DEC-0299

**Maintainer's record, read on demand.** The complete decision texts. The one-row-per-decision index is
[DECISIONS.md](DECISIONS.md). A decision is never edited in place: a later one supersedes it.

New decisions are added at the end of this file. DEC-0300 starts a new one.

<!-- verbatim text starts below this line -->
## DEC-0200 — UV diode-floor correction: DEC-0080's exact-code zero, extended to two UV codes

**Status:** Accepted (config change, applied) · **Date:** 2026-09-27 (S141) · **extends** DEC-0080 ·
**applies** DEC-0070 · **answers** `eaglehunt-ops#343`

### Context

`eaglehunt-ops#343` (HLF DEC-0235's UV verification): dark-hour UV reached InfluxDB as 0.04, and
nothing in the estate corrected it. The dashboard only appeared to, because it rounds to one decimal
at display time. The owner's physics (ops `CONSTANTS.md` §1, "Diode dark floors"): the solar and UV
sensors are diodes with a base voltage at zero irradiance, so the dark reading is a fixed level.
**Zero it at the source; never subtract it**, since it is not an additive offset. The thread's
proposed line zeroed `uv_raw=2` (0.04) alone, by analogy with DEC-0080's single solar code. Ops
closed the thread and withdrew its ask 23 s after the owner (via HLF, 5:23:32 PM ET) put the fix on
weewx. The owner started this session for it.

### Measurement (read-only, prod archive, 2026-08-12 → 09-27)

The driver decodes UV as `uv_raw / 50.0` (`rtldavis.py`, message type 4), so a LOOP packet can
only carry multiples of 0.02. Across the 30,101 dark sensor rows (`radiation = 0`):

| archive UV | code | rows | share |
|---|---|---|---|
| 0.04 | `uv_raw 2` | 29,175 | 96.9% |
| 0.02 | `uv_raw 1` | 758 | 2.5% |
| 0.021–0.039 | minutes averaging codes 1 and 2 (~6 UV readings/min) | 167 | 0.6% |
| 0.08 | one pre-sunset row (09-21 18:36) | 1 | — |

- **Codes 0 and 3 never appear in dark sensor data.** The only dark 0.0 rows are ERR-0008's five
  WU-backfilled rows (`interval = 15`).
- **Code 1 comes in runs of minutes** (e.g. 09-26 21:58–22:03), with no temperature trend: 1.0–4.9%
  of the rows in each 5 °F bin from 45 to 80 °F. It is still one base voltage. It just sits near the
  1/2 quantization edge, so it can read as either code.
- **UV holds code 2 through twilight** until solar reaches ~35 W/m², then steps to 0.06 (09-26,
  07:15 → 07:20).
- **DEC-0080 re-verified clean.** All 10,990 non-null 00–04 h rows have radiation 0. `sr_raw 2`
  (3.516) shows only at 06–08 h and 17–20 h, i.e. real twilight. The solar floor really is one
  code; the UV floor is not.
- Davis spec sheet DS6490 (Rev. H): UV index resolution 0.1, accuracy ±5% of full scale (±0.8
  index), 150 mV per index. Codes 1–2 (≈3–6 mV) are finer than the sensor's own rated resolution.

### Decision (owner, S141)

Zero exactly codes 1 and 2. This follows DEC-0080's pre-registered rule for a second code showing
up in the dark: extend per-code, never a loose threshold:

    UV = UV if UV is None else (0 if 0.01 < UV < 0.05 else UV)

- **Two-code exact window.** The only representable LOOP values inside it are 0.02 and 0.04. 0 passes
  through unchanged, and 0.06 and above are untouched. It is still exact-code zeroing, never a
  subtraction. The one-code line (`0.03 < UV < 0.05`) was put to the owner and rejected: it leaves
  ~3% of dark minutes at 0.02 or a fraction of it.
- **Accepted cost.** A genuine twilight 0.02/0.04 reads 0, which is below the sensor's rated
  resolution.
- **Same layer, same three homes as DEC-0080.** (1) The live `weewx.conf` on marvin (the mount wins
  in prod, DEC-0046). (2) `weewx.conf.rx-baseline` at the tenant root (a campaign
  `restore_baseline` would otherwise wipe it; this is DEC-0080's lesson). (3) `weewx.conf.example`,
  the versioned public artifact, now pinned by `tests/test_diode_floor_corrections.py`, which
  evaluates both lines the way weewx 5.5's `StdCalibrate` does (`eval` with `{'math': math}`,
  `option_as_list(value)[0]`) over every code the driver can emit. It asserts UV zeroes exactly
  {1, 2} and radiation exactly {1}, and that neither expression contains a comma, which ConfigObj
  would split and truncate. Positive-controlled: the one-code window fails with `{2} == {1, 2}`, and a
  comma mutation fails 5 of 10.
- **History is not rewritten** (DEC-0080 precedent). Rows before the apply keep 0.02/0.04 on dark
  hours; the step change at the apply is accepted. HLF zeroes the dark code in its own verification
  records and scores UV skill on daylight only, so it needs nothing retroactive from weewx.
- **Scope.** LOOP packets only (weewx 5.5: with no directive, archive corrections are skipped for
  software-generated records), so one line reaches the archive, InfluxDB (`influx.py` coerces with
  `float()`), the loop JSON and every uploader, the same path DEC-0080 proved.

### Apply

Dry-run first, inside the prod container: the exact `sed` on a temp copy of the live conf. `diff`
showed only the two inserted lines; ConfigObj parse + `compile` passed for all three corrections;
the copy was deleted. Then, owner-approved (Class C, root route), at **2026-09-27 17:39:57 ET**:
`ssh marvin-sudo "runuser -u t-weewx -- sed -i -e '/^ *radiation = …/a\ …comment' -e '/^ *radiation
= …/a\ …UV line' <live weewx.conf> <tenant-root weewx.conf.rx-baseline>"`. Both files were
verified by redacted read (`marvinctl conf … StdCalibrate`), and mode `0600 t-weewx` was preserved.
`marvinctl --tenant weewx restart weewx.service` ran at 17:40:18. weewxd 5.5.0 was up and in the
main packet loop at 17:40:20 with no `StdCalibrate` or other startup errors, and loop UV was flowing
again (0.24 at 17:41:41). The first post-restart minute (17:41) archived UV/radiation as NULL
(partial interval before the ISS rotation resynced). Windy and WOW each returned one 429 on that
record, a restart-induced post-interval reset.

### Verification

**First dusk verified the same evening.** UV archived 0.08 through 18:27, then **0.0 from 18:29
onward** while solar was still ~16 W/m²; before the fix those minutes read 0.04. The one fractional
value, 0.0141 at 18:28, is the **transition minute**: 0.08 readings averaged with zeroed ones. Post-fix,
a LOOP value can only be 0 or ≥ 0.06, so an archive fraction in (0, 0.05) is always a minute that mixes
the two. That happens at the edge of every dusk and dawn and is expected, not a dark code.

**Full overnight verified (S144, 2026-09-28).** A read-only query of the prod archive (`mode=ro`,
via `marvinctl exec` with the venv interpreter) covered 2026-09-27 17:41 → 09-28 12:32 ET: 1,130
one-minute rows, 734 of them dark (`radiation = 0`). **733 read UV 0 and one is NULL. None falls in
(0, 0.05), none is an exact 0.02 or 0.04, and none reads ≥ 0.05.** Positive control: the same query
over the pre-fix night (09-26 17:41 → 09-27 07:30) flags all 747 of its dark rows (737 at 0.04, 8 at
0.02, 2 fractional). Dawn produced no in-window fraction at all. UV held 0 through the solar twilight
code (`sr_raw 2`, 07:01–07:18) up to ~14 W/m², mixed to 0.061 at 07:26, and read 0.08 from 07:27.
The lone NULL (22:59) comes from S143's DEC-0202 restart, not this line. weewxd reached its packet
loop at 22:56:51, but no LOOP packet reached it until after 22:58:00, so 22:57 and 22:58 have no rows
and 22:59 is the partial first record (`rxCheckPercent` NULL too, 54% at 23:00). Windy and WOW each
returned one 429 on it, as at 17:41. A UV-only NULL is routine anyway: 93 in the two weeks before.
HLF S349 confirmed the InfluxDB side the same evening (ops#343, closed), so DEC-0200 is verified end
to end. A future dark code is still extended per-code, never by widening the window.

---

## DEC-0201 — Config backups live in `weewx-data/conf-archive/` (0700); the live conf stays 0600

**Status:** Accepted (applied on marvin) · **Date:** 2026-09-27 (S142) · **applies** DEC-0012,
DEC-0047 · **relates** DEC-0147 · **corrects** `CONSTANTS.md`'s NAS-overlay rows (MARVIN-DEC-0134)
· **follow-up** `eaglehunt-ops#348`

### Context

In a `marvinctl ls` of `weewx-data`, S141 found that dated `weewx.conf` backups had built up beside
the live conf over five months of sessions. They are copies of a credential-bearing file (DEC-0047's
class). S142 re-checked two premises read-only before deciding what to do:

- **The NAS is out of the picture.** `CONSTANTS.md` still described `/volume1/docker/weewx-rtldavis/`
  as an NFS overlay of marvin's export. It no longer is. MARVIN-DEC-0134 retired the export on
  2026-09-05, and S142 measured the result: `nfs-server` is disabled and inactive on marvin, the path
  is gone from the NAS, the NAS has no NFS client mounts, and Container Manager and the
  `/volume1/docker` weather trees were removed (archived owner-only first).
- **On marvin, the 0750 tenant root does not limit who can read `weewx-data`.** dockerd resolves
  bind-mount sources as root, so a container that mounts `weewx-data` sees it from the mount point
  down, whatever the parent's mode. S142 inspected every container on marvin:
  - `weewx-rtldavis-v2` and `weewx-influxdb` run as t-weewx.
  - `hyperlocal-forecast-api` (995:985) mounts only `weewx-data/archive`.
  - The dashboard's `eh-proxy` (994:984, dashboard DEC-0307) mounts **all of `weewx-data`**
    read-only, to read two files (`loop-data.txt`, `current.json`). It reads as *other*: no userns
    remap, no added capabilities.

So file mode is the only boundary between another tenant's container and everything
credential-bearing in `weewx-data`. The prod image's weewx 5.5.0 also has a mechanism that breaks
that boundary on its own. `weecfg.save()` is what every conf-rewriting `weectl` command uses. It
renames the old conf to `weewx.conf.<YYYYMMDDHHMMSS>` (`weeutil.move_with_timestamp`), then writes the
new live conf with `shutil.copyfile`, which creates it at the process umask (0644).

### Decision (owner, S142)

1. **Backups of `weewx.conf`, and any other credential-bearing snapshot, live in
   `weewx-data/conf-archive/`** (dir 0700, files 0600, owned t-weewx). They never sit in the
   `weewx-data` top level. This was chosen over `chmod 0600` in place. Both protect equally today,
   but archiving takes the files out of the listing another tenant sees, and it survives a later mode
   slip on any single file.
2. **The archive goes inside `weewx-data`, not at the tenant root.** The tenant key reaches the tree
   only through the container's own mounts (`marvinctl exec` as 996), so a root-level folder would
   need the owner route. It would also add nothing. The one case it covers beyond a 0700 dir, a
   foreign container running as root, exposes the live conf anyway.
3. **The live conf stays 0600.** After any `weectl` run that rewrites it, `chmod 0600` the live conf
   and move the timestamped copy into `conf-archive/`. This is written into the `CONSTANTS.md`
   live-config table and `GOTCHAS.md` §3. It is a rule, not a mechanical guard. A mode check in
   `weewx_monitor.py` would be the mechanical version, and it is left for a later design discussion.
4. **Narrowing `eh-proxy`'s mount is outside weewx's lane.** It is filed as `eaglehunt-ops#348`
   for the dashboard and marvin. Single-file bind mounts don't work, because both files are written
   by atomic rename and a single-file mount pins the old inode. The workable shape is a feed
   subdirectory that the proxy mounts at the same `/weewx-data` target.
5. **Credential rotation is the owner's call, separate from this entry.** The specifics are in the
   gitignored local-infra doc (DEC-0012).

### Apply

At 2026-09-27 19:13:58 EDT, `marvinctl --tenant weewx exec weewx-rtldavis-v2 -- sh` ran as 996:986
with the script on stdin. It moved 27 `weewx.conf.*` backups and one pre-S13 zip into
`conf-archive/`. The script pinned the exact file list and aborted on any drift, leaving everything
unmoved. A dry run against a scratch tree covered five cases: the clean run, an unlisted file, a
missing file, a re-run, and a stray zip. The live conf wasn't touched, mtimes were kept, and
`weewx.service` wasn't restarted.

### Verification

- **Host-side `marvinctl ls`:** `conf-archive` is 0700 t-weewx, no `weewx.conf.*` or `.zip` is left
  in the top level, the live conf is 0600, and the loop feed was fresh at 19:14.
- **Names-only sweep of `weewx-data` for world-readable files:** only stock skin/util configs, code
  (including old driver and uploader copies in `bin/user/`), the loop feed, and archive DB backups
  remain. Credential-shaped literal assignments counted zero in all of them except two third-party
  extension-installer defaults, both placeholder-shaped.

---

## DEC-0202 — The loop feed moves into `weewx-data/feed/`; the old names become temporary relative symlinks

**Status:** Accepted (applied on marvin; `eaglehunt-ops#348` complete, 2026-09-27 23:26:57 ET) ·
**Date:** 2026-09-27 (S143) · **follows** DEC-0201 · **applies** DEC-0070, DEC-0080 (two copies of
one setting) · **relates** DEC-0093, MARVIN-DEC-0183 · `eaglehunt-ops#348` steps 1 and 4 of 4

### Context

DEC-0201 found that the dashboard's `eh-proxy` (994:984) bind-mounts all of `weewx-data` and reads
only two files from it: `loop-data.txt` and `current.json`. Narrowing the mount was filed as
`eaglehunt-ops#348`. A feed subdirectory is the only shape that works, because a single-file bind pins
the inode that `loop_json_writer.py`'s atomic rename replaces. S142's plan cut weewx's config change
and marvin's mount change over together in one window, since either one alone leaves the proxy
reading a dead file.

On 2026-09-27 the dashboard (S316) measured `server.js`: two fixed reads, nothing else under
`/weewx-data`, and no dashboard code change needed. It also offered a way out of the synchronized
window. weewx moves first and leaves relative symlinks at the old names. Under the old
whole-directory mount they resolve inside the proxy's container, so it keeps reading live data until
marvin flips the mount on its own schedule. marvin (S54) took that sequence and added two standing
rules for `feed/`.

### Decision

1. **weewx accepts the symlink transition.** It removes the one hard constraint in S142's plan, the
   synchronized two-repo window. The only stale window left is weewx's own restart.
2. **The new location is a live-config deviation, not a new code default.** `loop_json_writer.py`
   keeps its stock defaults (`/opt/weewx-data/loop-data.txt`, `/opt/weewx-data/current.json`),
   which is what a public install writes and what `INTERFACES.md` documents. This deployment adds a
   `[LoopJsonWriter]` section setting `path` and `current_path` under `feed/`.
3. **Both config copies carry the section:** the live `weewx.conf` and the tenant-root
   `weewx.conf.rx-baseline`. A campaign `restore_baseline` copies the baseline over the live conf.
   Without the section, that silently puts the writer back at the top level, which after marvin's
   flip is a file the proxy no longer sees (DEC-0080's shape).
4. **The symlinks go in after the restart, never before.** Until the running writer is on the new
   paths, its `os.replace()` onto `loop-data.txt` would replace a symlink with a regular file. Each
   swap is atomic (`ln -s` to a temporary name, then `mv -T` over the old file), so the proxy never
   sees either name missing.
5. **Standing rules for `feed/`, from marvin S54:**
   - Never delete or recreate the directory while `eh-proxy` runs. A directory bind pins the
     directory's inode, the single-file bug one level up. Files are only renamed into it.
   - It must exist before marvin flips the mount. Otherwise dockerd creates it root:root, and the
     writer (996:986) can't write there.
   - It stays 0755 and the two files stay `o+r`. That is the dashboard's one requirement: uid 994
     reads as *other*.

### Apply

All times ET, 2026-09-27.

- **Dry run** inside the prod container on a private `/tmp` copy of the live conf, parsed with the
  venv interpreter and ConfigObj with `interpolation=False`, as weewx opens it. Result: exactly one
  new top-level section, every other section identical, 5 lines added and 0 removed. The copy was
  removed. (The first two attempts failed harmlessly on the two `GOTCHAS.md` §3 traps: bare
  `python3` has no configobj, and default interpolation. The first had no cleanup trap and left the
  copy in the container's private `/tmp`; the second's trap removed it.)
- **22:54:57**, `weewx.conf.rx-baseline` at the tenant root, which is outside the container's
  mounts: owner-approved Class C root route, `ssh marvin-sudo 'runuser -u t-weewx -- sh -s' <
  script`. The file was backed up into `conf-archive/`, the section appended, 0600 t-weewx kept,
  +5/−0.
- **22:56:28**, as 996:986 via `marvinctl exec`: `feed/` created 0755, the live conf backed up into
  `conf-archive/` and appended, 0600 kept, +5/−0, re-parsed clean. Both scripts aborted on drift
  (an existing `feed/` or section).
- **22:56:50**, `marvinctl --tenant weewx restart weewx.service`. weewxd logged `LoopJsonWriter:
  writing to /opt/weewx-data/feed/loop-data.txt every packet and /opt/weewx-data/feed/current.json
  every 60 s` at 22:56:51. The first packet landed in `feed/` about 106 s after the restart.
- **22:58:37**, both top-level names swapped atomically: `loop-data.txt -> feed/loop-data.txt` and
  `current.json -> feed/current.json`. No `.tmp` or `.lnk` leftovers.

### Verification

- **Through `eh-proxy` on the LAN at 22:58:54:** `/loopdata` 200 with `dateTime` 1.4 s old;
  `/current` 200 (the first-packet snapshot). The baseline before the change was 200 at 0.8 s and
  200 at 9.9 s.
- **`weewx.log` since 22:56:** 0 ERROR, 0 CRITICAL, 0 tracebacks, against 101 INFO lines in the same
  window. The INFO count is the positive control. A first pass filtered on the syslog date shape and
  returned a false zero (`GOTCHAS.md` §1).
- **Modes:** `feed/` 0755 996:986; both files 0644 996:986; the live conf and the baseline 0600;
  both pre-edit copies 0600 in `conf-archive/`. `marvinctl conf` reads the section back from the
  baseline.

### Completion (`eaglehunt-ops#348`, the same night) and rollback

- **Step 2, marvin, 23:20:56 ET (MARVIN-DEC-0183):** `eh-proxy`'s mount flipped to
  `weewx-data/feed`. A gate ran first: both files read as 994:984 through a bind of `feed/`. The
  same gesture pinned `--user 994:984`, fixed the unit header and added the box pager.
- **Step 3, dashboard, 23:22:** PASS. `/loopdata` and `/current` returned 200 and fresh on prod
  and dev, and `/current` advanced 64 s between fetches, so renames are visible through the
  directory bind. No `ENOENT`.
- **Step 4, weewx, 23:26:57:** both symlinks removed as t-weewx via `marvinctl exec`. Each was
  checked to be exactly `feed/<name>` before its `rm`, and `feed/` was untouched. Through eh-proxy
  at 23:27:04, `/loopdata` returned 200 at 0.2 s old and `/current` 200 at 14.3 s. `weewx.log`
  showed 0 ERROR and 0 CRITICAL against 27 INFO lines.
- **Rollback now needs marvin too.** The narrowed proxy sees only `feed/`, so moving the writer
  back to the top level means restoring both conf copies from `conf-archive/`, restarting, and
  reverting marvin's mount in the same window.

---

## DEC-0203 — #394: the monitor surfaces the ISS battery flag, gated on healthy reception; co-rejection takes the frame's battery bit, and an impossible message type counts as proof

**Status:** Accepted (deployed 2026-09-28: the monitor at 13:21:52 ET, the driver in v2.0.17 at 13:32:39 ET, DEC-0204) · **Date:** 2026-09-28 (S144) ·
**extends** DEC-0054 · **refines** DEC-0054 §4 · **answers** #394

### Context

#394 (owner, 2026-09-20) asked for a practical signal that the ISS battery needs replacing, and
started from its own question: is `bat_iss` archived or surfaced anywhere yet?

- **Archived: yes.** The default sensor map sends `bat_iss` to `txBatteryStatus`, present on every
  archive row since 2026-05-19. weewx 5.5's accumulator keeps each minute's last value
  (`extractor = last`).
- **Shipped but never shown.** InfluxDB receives it (the live `[[Influx]]` section sets no
  `obs_to_upload`, so `most` applies), and WeatherCloud receives it as `bat01`. It is not in the
  loop JSON (a fixed field list), the monitor, or the dashboard.

### Measurement (read-only; prod archive and `weewx.log`, 2026-05-19 → 09-28)

- `txBatteryStatus` read 1 in exactly **10 of 184,717 rows**, all since 2026-08-30, and none in the
  3.5 months at Foundation. Each is a lone minute.
- **Every one sits at a freeze or reception-collapse onset.** Its `rxCheckPercent` was 2–19% against
  60–100% around it. Either the next two or more minutes are missing, or the record was written about
  4 minutes late (09-21's 21:10 record at 21:13:50, 09-24's 22:40 at 22:44:28: DEC-0088's freezes).
- What the log shows in each flagged minute:

| Evidence in the minute | Events |
|---|---|
| Bounds co-rejection (DEC-0054) | 6 |
| Impossible message type, no bounds failure | 3 |
| Temperature delta trip only (64.2 °C from 22.8 °C, inside the sensor spec) | 1 |

- **`unknown message type` fired 8 times across every rotated log marvin holds (08-29 → 09-28):**
  three of 0x0, two of 0xB, and one each of 0x1, 0xD and 0xF. Every one was a glitch, with a 39–111
  mph wind riding the frame. The 09-22 06:05 frame (type 0x1) slipped under the delta cap as an
  11 mph gust, which `dewpoint_service` flagged as the ERR-0004 signature. On 09-25 at 01:44, the
  delta check rejected a type-0x0 frame's 80.5 m/s wind but resynced the baseline to it, so the
  genuine 3.1 m/s reading at 01:48:32 was rejected too.
- **No flip was the battery.** A weak cell sets the bit on every packet, so it would show in minute
  after minute of healthy reception. None has: 0 of 184,717 minutes carry the flag with
  `rxCheckPercent` ≥ 50.
- Aside: `supplyVoltage` (the driver's `supercap_volt`, message type 2) is populated in about 26% of
  rows. It is bimodal (~2.84 V and ~1.03 V) and switches near 00–01 h and 07–08 h, which does not look
  like a discharge curve. It stays out of scope, as the issue asked.

### Decision (owner, S144)

The owner chose "monitor + driver fix". After the corrected tally (6 of 10 flips drop by the bounds
proof alone, 9 of 10 with a message-type proof), the owner also chose the wider proof. An earlier
"8 of 10" had counted delta trips as proof, which DEC-0054 does not.

1. **Monitor (`weewx_monitor.py`).** Each RF report block (6 h), it reads `txBatteryStatus` and
   `rxCheckPercent` from the archive, read-only. A minute counts only if its own reception is healthy
   (`BATTERY_HEALTHY_RX_PCT = 50`), and 5 healthy flagged minutes in a block
   (`BATTERY_LOW_MIN_MINUTES`) mean LOW.
   - The RF reception email gains one line: OK, watch, or LOW. Flagged minutes with collapsed
     reception are listed as set aside.
   - A LOW block sends a one-shot "ISS battery low" email. It re-arms only after a fully clear block,
     so a cell that flags by night and clears by day re-alerts about once a day.
   - The latch lives in memory, so a monitor restart re-arms it.
2. **Driver: a condemned frame loses its battery flags** (refines DEC-0054 §4). `FRAME_BATTERY_KEYS`
   are nulled along with `FRAME_WEATHER_KEYS`. §4's "diagnostics describe the link" holds for
   `pct_good` and `freqError`, which the receiver measures. It does not hold for a bit decoded from
   the corrupt frame itself. A clean frame's flag flows untouched, so a real weak battery still
   reaches the archive.
3. **Driver: a message type no Davis transmitter sends is proof** (extends DEC-0054's trigger).
   These are 0x0, 0x1, 0xB, 0xD and 0xF; every type the transmitters do send has its own branch,
   including the undecoded 0x3 and 0xC. The criterion is DEC-0054's own (a value the transmitter
   cannot emit), with zero parameters.
   - `parse_raw` marks the frame (`msg_type_impossible`, driver-internal, never in a packet), and
     `_data_to_packet` co-rejects it.
   - The log line names the proof: `frame failed message-type proof -- co-rejecting …`. The
     bounds-only text is unchanged.
   - Co-rejection also stops the corrupt wind from becoming the delta baseline (the 09-25 case).

**Not changed, and recorded:**
- Supercap and solar power are decoded from the frame too, and they still survive a co-rejection.
  No consumer reads them, and the owner's scope named the battery bit.
- The 09-11 flip (a delta trip, with no proof in the frame) still reaches the archive. The monitor's
  gate covers it.
- The monitor thresholds are constants, not env knobs.
- The driver banner stays `0.20+ws.5`, as it has through every driver change since S73.

### Tests

- `tests/test_sensor_qc.py`: `test_co_rejection_nulls_only_weather_fields` asserted that a
  condemned frame's battery flag survives. That assertion is inverted here, per the S40 lesson.
  - New tests: a clean frame's flag flows; a coverage guard ensures every `bat_*` sensor-map value
    is co-rejectable; `parse_raw` marks exactly 0/1/B/D/F.
  - Replays: 09-22 06:05 (the phantom gust and its flag are nulled) and 09-25 01:44 (no baseline
    poisoning), plus the QC-disabled path, which stays untouched.
  - Pre-fix run: `HEAD`'s driver with only the two new names shimmed in, so behavior alone was under
    test. 4 tests failed, each on its own assertion.
  - Mutation: dropping `bat_th_2` from `FRAME_BATTERY_KEYS` fails the coverage guard.
- `tests/test_battery_flag_monitor.py`:
  - The 10 real flag minutes never alert, and ten collapsed-reception flags in one block never alert
    either. Removing the healthy gate fails 5 tests.
  - It also covers the threshold boundary, the hysteresis sequence (breaking the latch fails it), a
    temp `.sdb` round-trip, and a missing DB or column returning None.

### Deploy

- **Monitor:** after the merge, `marvinctl --tenant weewx pull`, then `restart
  weewx-monitor.service` (self-service; see `CONSTANTS.md`'s deploy-layers table). Verify that the
  sha matches `dev`'s tip, the start time follows the file's mtime, and the `Remedy armed:` line
  appears. The next 6-hourly RF email should carry the `ISS battery:` line.
- **Driver:** the baked layer, so it needs a v2.0.17 image build and cutover (owner's go). The
  `vX.Y.Z` tag and GitHub release ride that promotion.
- **Both done the same session (S144):** the monitor at 13:21:52 ET, and the driver as v2.0.17 at
  13:32:39 ET. The as-run record is DEC-0204.

---

## DEC-0204 — v2.0.17: DEC-0203's driver half, built from the tenant-root checkout behind a build-context allowlist, verified against v2.0.16, and deployed

**Status:** Accepted (deployed 2026-09-28 13:32:39 ET) · **Date:** 2026-09-28 (S144) · **ships**
DEC-0203 · **follows** DEC-0138's verify-before-cutover shape · **applies** MARVIN-DEC-0109/0116 (the
floating `:marvin-live` tag)

### Context

DEC-0203's driver half is baked into the image (DEC-0031), so it needed a release. This was the
first build since the tenant root became a `dev` checkout (S129, DEC-0150). v2.0.15 and v2.0.16 were
built from separately extracted trees (DEC-0136, DEC-0138). marvin's `build` verb runs
`docker build -t <tag> -- <path>` with no filtering (heartofgold's `marvin-own`). The tenant root
holds `weewx-data/` (the archive, and conf backups with credentials), `influxdb/` and `logs/`
alongside the source, and the repo had no `.dockerignore`.

### Decision (owner's go at each prod step, S144)

1. **Build from the tenant root, behind a `.dockerignore` allowlist.** It excludes `*`, then
   re-admits only the Dockerfile's COPY sources. `tests/test_dockerignore.py` pins the list to the
   Dockerfile; dropping `wcloud.py` fails it. This went in PR #400, together with the Dockerfile's
   version comment, which had read v2.0.14 since v2.0.14.
2. **Release path:** `marvinctl pull` → `build /srv/docker/weewx -t …:v2.0.17` → verify the image
   with `exec-ro` → `tag …:v2.0.17 …:marvin-live` → `restart weewx.service`. There is no
   `set-image`: the unit runs the floating own-tag (`CONSTANTS.md` corrected this session).
3. **Tag `v2.0.17` on the built commit, `f255efb`** (`dev`). It is not pushed to Docker Hub; that
   stays `eaglehunt-ops#265`'s question.

### As-run (2026-09-28, ET)

- **The monitor half went first.** #399 merged at 13:21:05 (`1dd3026`). `marvinctl pull` took the
  tenant root from `c887aec` (S138) to it; none of the 20 changed files is bind-mounted. The monitor
  restarted at 13:21:52, after the file's 13:21:36 mtime. Its sha `8a07efd7…` matches `dev`, and the
  log shows `Remedy armed: no automatic remedy (REMEDY_MODE=none)`.
- **Build.** #400 merged at 13:27:23 (`f255efb`) and was pulled. BuildKit transferred a 217 kB
  context, so the allowlist held, and no step was cached; the build returned RC 0 and produced image
  `621710f7…`. `weectl`'s "Logging error" traces during the build are the container's missing
  `/dev/log`, which is benign.
- **Verified before the cutover, with `exec-ro` sha256 of every baked file against v2.0.16.** Only
  two files differ:
  - `rtldavis.py` went from `57bf0dc7…` to `090e5700…`, which is `dev`'s.
  - `/usr/local/bin/rtldavis` differs because S126's GPLv3 §5(a) notice (#327, merged after
    v2.0.16's build) shifts `main.go`'s line numbers. Both binaries embed `go1.26.0`, and upstream's
    `src.tgz` last changed 2026-01-03.
  - weewx is 5.5.0, and `rtldavis -h` lists `-dupwindow`.
  - The build log shows the notice hunk applied "with fuzz 2". It is harmless as a comment, but it
    is a drifting patch (`BOOT.md` follow-up).
- **Cutover.** `:marvin-live` was retagged to v2.0.17 (`check-image`: `621710f7…`), and
  `weewx.service` restarted at 13:32:38. The container was up at 13:32:39 on `621710f7…`, running
  `996:986`, with a running driver sha of `090e5700…`.
  - weewxd 5.5.0 booted clean: 61 INFO and 0 ERROR/CRITICAL/traceback before the first record. The
    banner reads `0.20+ws.5`, unchanged by design. The loop writer targets `feed/`.
  - The first record was 13:34:00, written at 13:34:15. 13:33 has no row (hop re-acquisition), and
    13:34 is the partial first record with `rxCheckPercent` NULL. The only errors since the restart
    are Windy's and WOW's 429 on that record, the known restart pattern.
  - 13:35 read 58% while reception ramped back up, and 13:36–13:38 read 100%. The monitor's
    13:36:55 window spanning the restart read 67%, still `[OK]` with 0 bad windows, so no
    alert fired.
  - It was the first `weewx.service` restart since `ops#351` folded weewx's systemd drop-ins at
    13:04 the same day, and it came up clean.
- **Rollback:** `marvinctl tag weatheredscientist/weewx-rtldavis:v2.0.16
  weatheredscientist/weewx-rtldavis:marvin-live`, then restart. `:v2.0.16` (`1a9daeb6…`) is still
  local.

### Not yet observed

- A live `frame failed message-type proof` line. That needs a glitch, and there were 8 in 31 days.
- The monitor's first `ISS battery:` line, due in the 18:00 ET RF report.

## DEC-0205 — S145 code audit: tiered parallel review, ten high findings filed and fixed on seven branches, DEC-0199 superseded in part, driver to ws.6

**Status:** Accepted (PRs #412–#418 squash-merged to `dev` 2026-09-29 on the owner's go; deploy is S146) ·
**Date:** 2026-09-29 (S145) · **supersedes in part** DEC-0199 · **extends** DEC-0137 (#402),
DEC-0039/DEC-0144 (#409) · **relates to** DEC-0014 (No-Rewrite), DEC-0027 (no formatter)

### Context

v2.0.17 had just shipped (DEC-0204). The owner asked for an audit of the whole tree for
inconsistencies, misattributions, and missed chances at clearer code, run with parallel agents tiered
by the work. No code had been reviewed end to end since the S24 review (`docs/CODE_REVIEW_S24.md`).

### Method

Six read-only reviewers, one per file set: `rtldavis.py` (diffed against the stock upstream tarball),
`weewx_monitor.py`, the other runtime modules (diffed against their upstream baselines), the ops and
build harness, `tests/`, and a Haiku cross-referencer for DEC, issue, version and host strings. Sonnet
for the five judgment reviews, Haiku for the mechanical one. The main thread (Fable 5.1) verified
every high finding directly before filing it, and redid the cross-referencer's two zero results by
hand: 29 issue numbers and 88 DEC ids all resolve (the two out-of-index ids are correctly prefixed
`OPS-DEC-0188` and "dashboard DEC-0266"). Fixes ran as seven agents in isolated worktrees, one branch
each, Opus for the driver numerics and Sonnet for the rest, each under a shared brief: smallest change,
test first, all four gates green before every commit, no push. The combined tree was merged on a
scratch branch and gated in both collection orders before any PR opened.

### Findings fixed (high)

| Issue | Finding | PR |
|---|---|---|
| #402 | slot-count denominator off by one at seeding; first record after any start or reset misread | #412 |
| #403 | FULL OUTAGE classifier and alert average read a list emptied every 300 s; phase-dependent | #413 |
| #404 | any unrecognized `REMEDY_MODE` ran the USB reset while logging "no automatic remedy" | #413 |
| #405 | OWM and Windy sent rain in centimeters where both APIs take millimeters (10× low) | #414 |
| #406 | `ws.N` unmoved since 2026-08-11 through five behavior changes; README table and influx figure stale | #412, docs PR |
| #407 | `soak_check.sh` default image `:v2.0.16` flagged healthy v2.0.17 prod | #417 |
| #408 | OgoXe `StdService.__init__` divergence absent from the 5(a) notice and inventory | docs PR |
| #409 | secret gate: several pattern classes had no planted control; identifier check silent when the list is absent | #415 |
| #410 | `test_reception_pct.py` asserted nothing; `test_input_staleness.py` asserted `or True` | #413 |
| #411 | suite passed only in alphabetical order; 25 of 30 shuffles failed | #416 |
| ops#358 | the gate test planted private-range addresses that also appear in the private estate repos (private issue) | #415 |

### Decisions

1. **A subagent's zero is a claim.** The cross-referencer's "0 issue citations" and "no missing DEC
   ids" were both false; hand grep found 29 and 2. Positive-control any zero, clean, or all-match
   result from delegated look-like work before relaying it (GOTCHAS §1).
2. **Controls per class.** Every pattern alternate and allow-list alternate in `check_secrets.sh`
   carries a planted control, and the claim is proven by mutation, not by a green run. This is the
   seventh time the gate was found blind (DEC-0039, DEC-0045, DEC-0076, DEC-0084, S142 and now).
3. **DEC-0199 superseded in part.** Its "no new state" did not hold; a rolling record is the state.
4. **Version honesty restored.** `DRIVER_VERSION` is `0.20+ws.6` on `dev`; README says so as pending,
   since the published images report ws.5. README rule 1 stands as written.
5. **Records ride the PRs.** This closeout (BOOT, CHANGELOG, this row) rides the docs PR, per
   OPS-DEC-0195.

### Not fixed here

The 29 medium and low items in `docs/CODE_REVIEW_S145.md`; the detector holes the mutation pass
exposed (quoted key names never scanned; `SECRET_KEY`/`private_key`/`access_key` missed; allow terms
applied per line); the OgoXe divergence's reason (not recorded anywhere; owner's call); an errata
decision for the rain history at OWM and Windy; the 27 per-file weewx stubs the conftest now makes
redundant.

### Deploy

#412 and #414 are baked: v2.0.18. #413 is the host daemon: `pull` then a deliberate restart, plus a
heartofgold CHANGELOG line. `EXPECT_DRIVER` in `soak_check.sh` moves to ws.6 at that deploy.

## DEC-0206 — v2.0.18: DEC-0205's driver and uploader fixes built from the tenant-root checkout, verified against v2.0.17, and deployed after the monitor's #413; #408 recorded as deliberate; the OWM and Windy rain history logged as ERR-0010

**Status:** Accepted (deployed 2026-09-29: the monitor at 09:31:16 ET, the image at 16:37:37 ET) ·
**Date:** 2026-09-29 (S146) · **ships** DEC-0205's baked and host halves · **follows** DEC-0204's
release shape · **applies** MARVIN-DEC-0109/0116 (the floating `:marvin-live` tag)

### Context

DEC-0205 fixed ten high findings on `dev` and left the deploy to S146: #412 (driver, ws.6) and #414
(uploaders) are baked into the image, #413 is the host monitor. The owner's go was taken at each prod
step, as in DEC-0204.

### Decision

1. **Same release path as DEC-0204:** `marvinctl pull` → `build /srv/docker/weewx -t …:v2.0.18` →
   verify with `exec-ro` → `tag …:v2.0.18 …:marvin-live` → `restart weewx.service`. The monitor half
   went first, as in S144.
2. **The canaries move at the deploy, not before.** PR #419 carried the Dockerfile stamp
   (v2.0.17 → v2.0.18) and `soak_check.sh`'s `EXPECT_DRIVER` (ws.5 → ws.6) plus its no-Dockerfile
   fallback image, and was the last thing merged before the pull (`ops#147` item 6: a bump made in
   anticipation reads a healthy station red).
3. **#408 is deliberate.** With `[[Wunderground]]` configured, as here, `StdWunderground.__init__`
   (weewx 5.5.0 `restx.py`) starts its own Wunderground-PWS and -RF threads and binds the same
   events, so calling it from `OgoxeUploader` would run a second set next to the real service and bind
   `new_archive_record` twice. The class builds the one `AmbientThread` it needs. Recorded in
   `CHANGES-FROM-UPSTREAM.md` and the file header. Derived from reading the code, not tested by
   running the alternative; the original author's reason is still unrecorded.
4. **#405 gets an errata entry, ERR-0010.** OWM's `rain_1h` was 10× low and Windy's `precip` the
   wrong window as well as the wrong unit, since 2026-05-21 (git date; the first live post is not
   established). The archive and InfluxDB were never affected; the third-party series cannot be
   corrected. Logged per ERR-0009's precedent of recording an unrecoverable gap.
5. **The ROADMAP tripwire ran (due S146):** four lines moved, a P0.7 opened for the audit, next
   check S156. See the file's own guardrail section.

### As-run (2026-09-29, ET)

- **Merge and pull.** #419 merged at 09:30:39 (`4fd9039`). `marvinctl pull` took the tenant root from
  `7d06cbf` (S144) to it, 31 files. The only bind-mounted file among them is `influx.py`, a comment
  change; the running container keeps its old inode until it is recreated.
- **Monitor.** On-disk sha `5cd09917…` = `dev`'s, mtime 09:31:07. Restarted 09:31:16 (`8a07efd7…`
  before). The log shows `Remedy armed: no automatic remedy (REMEDY_MODE=none)` and no
  `is not one of` line, so #404's validation accepted the live value. It ran clean for seven hours,
  and the 12:00 summary carried `ISS battery: OK`. Across the later cutover it logged two 19%
  windows (16:38, 16:39) and one `[LOW]` five-window average (52%, 16:41), with `bad windows: 0`
  and no alert.
- **Build.** `marvinctl build /srv/docker/weewx -t …:v2.0.18` ran 09:31:33 to 09:31:46, exit 0. The
  context was 169 kB (BuildKit sends the delta). Steps 1–17 were cached: the Go binary, the venv and
  `pressure_service.py` reused v2.0.17's layers. Every layer from `COPY owm.py` down re-executed, and
  the minimal stage's `apt-get` re-ran, so its system packages are whatever Ubuntu 26.04 served that
  morning. Image `7feeda50…`.
- **Verified before the cutover.** `exec-ro` sha256 of 224 baked files against `:v2.0.17`
  (`/opt/weewx-venv/…/user`, `/opt/weewx-data`, `/usr/local/{bin,lib}`, `/entrypoint.sh`,
  `/etc/modprobe.d`, plus `python3`, `rtl_biast`, `rtl_sdr`, libusb). Exactly four differ, each equal
  to `dev`@`4fd9039`'s file: `rtldavis.py` (`090e5700…` → `1cfd41f2…`), `owm.py` (`6d88f904…` →
  `60b8593d…`), `windy.py` (`b52c1dac…` → `96074cd2…`), and `influx.py` (`3ad0a5e5…` → `23f21235…`,
  comment only). The Go binary, the baked config, the entrypoint, python3 and libusb are identical.
  Five files whose names carry `%` or `@` (skin templates, a systemd template) were left out because
  `exec-ro` refuses those characters in an argument.
- **Cutover.** The build sat seven hours before the owner's go. Re-checked at 16:37:19: prod healthy,
  `dev` unchanged at `4fd9039`. `:marvin-live` retagged to `:v2.0.18` at 16:37:01 (`check-image`:
  `7feeda50…` for both). `weewx.service` restarted 16:37:37; the container was up at 16:37:38 as
  `996:986` on `7feeda50…`, banner `driver version is 0.20+ws.6`.
- **After.** In the first four minutes: 129 INFO lines, 0 WARNING, 0 ERROR/CRITICAL/traceback.
  `soak_check.sh`: 19 passed, 0 warnings, 0 failures, with the image read from the Dockerfile stamp
  and the `0.20+ws.6` canary green. The archive has no 16:38 or 16:39 row (a two-minute gap while
  the hop re-acquired), 16:40 is the partial first record with `rxCheckPercent` NULL, and **16:41
  reads 100.0**. The equivalent record after v2.0.17's cutover read 58% (S144). One observation
  each, so suggestive only; #402's cold-start test is the proof.
- **Rollback:** `marvinctl tag weatheredscientist/weewx-rtldavis:v2.0.17
  weatheredscientist/weewx-rtldavis:marvin-live`, then restart. `:v2.0.17` (`621710f7…`) is local.

### Not yet observed

- The OWM and Windy rain fix live: it needs rain, and 0 × 10 = 0 (ERR-0010).
- A `frame failed message-type proof` line (DEC-0203's driver half), which needs a glitch.
- Whether the dupgate patch still applies clean: the build reused the cached patch layer, so its log
  neither confirmed nor refuted S145's finding (offset 0, fuzz 0 on the laptop's tools).

## DEC-0207 — A weewx engine bump is proven by `ops/weewx_bump_check.sh` before it is built; PR #420 (5.5.0 → 5.5.2) is taken as v2.0.19 through `dev`, and Dependabot is retargeted to `dev`

**Status:** Accepted (S147; the pin is on a branch, not built or deployed) · **applies** DEC-0011 ·
**follows** DEC-0206.

### Context

PR #420's three checks were green, and that proved nothing about the new engine. CI's `tests` job
installs `pytest` alone, and the tests stub weewx (`tests/test_influx_lease_yield.py` even sets
`weewx.__version__ = "5.5.0"` on a fake module). There is no dev receiver (DEC-0011), so a weewx
bump has had no runtime proof of any kind. The PR also targeted `main`, which is v2.0.13 and trails
`dev` by six releases; merging it there would have put a pin on `main` that no release carries.

### What the 5.5.0 → 5.5.2 diff changes for us

Read in full (93 commits; 27 files under `src/`), then checked by running both versions:

- **`restx.py`, the one prod-visible change.** Our live `[[Wunderground]]` sets `rapidfire = True` and
  `archive_post = True`. In 5.5.0 the first thread's `setdefault('server_url', …)` won, so **both
  threads posted to the archive URL**, and setting `rtfreq` too raised `TypeError` from
  `AmbientThread`. In 5.5.2 each thread gets its own endpoint: the rapidfire thread posts to
  `rtupdate.wunderground.com`. Measured, not inferred, with a mock engine on each version.
  `OgoxeUploader` subclasses `StdWunderground` but never runs `StdWunderground.__init__`, so it is unaffected.
- **`engine.py`:** the driver loads with `importlib.import_module` instead of `__import__` plus
  `sys.modules`. Equivalent for `user.rtldavis`.
- **`TimeSpan` and `ValueTuple`** became `namedtuple` subclasses. No non-test code here uses either.
- **`weecfg`** (config save keeps mode and ownership; `extension uninstall` keeps in-use sections).
  The Dockerfile's `weectl station create` output differs from 5.5.0's only in the version stamp and
  in the quoting of commented-out skin lines, so the baked config is the same in effect.
- Everything else is `weectl`, packaging, Vantage and FineOffset fixes, none of which we use.

### Decision

1. **`ops/weewx_bump_check.sh` (+ `ops/weewx_bump_probe.py`) is the test strategy for an engine bump.**
   It builds a scratch venv at the version under test, generates a stock station, copies in the baked
   modules, and boots `weewxd` on the Simulator for 40 s against a closed local port with throwaway
   credentials. It asserts the Wunderground endpoints (not merely "no error"), both thread
   announcements, no unexpected ERROR line, a written loop feed and the driver's import path.
   **Control:** it passes on 5.5.2 and fails on 5.5.0 (the probe reports the archive-URL routing and
   the `TypeError`). It cannot prove the Go binary, real RF frames, the WeatherLink fetch, the
   key-bearing uploaders or the amd64 build; `soak_check.sh` at cutover covers the observable part.
2. **`requirements.txt` moves to `weewx==5.5.2` on `dev`, released as v2.0.19.** PR #420 is closed
   with a pointer once that lands.
3. **`.github/dependabot.yml` gains `target-branch: "dev"`**, so bumps stop opening against `main`.

### Watch after cutover

`Wunderground-RF` lines in `weewx.log` (its failures are silent by default: the rapidfire thread sets
`log_failure = False`), and the station still updating on wunderground.com. The rapidfire endpoint
takes the same station id and key, but that is the one behavior change a live signal has to confirm.

### Not proven

Whether WU's rapidfire endpoint accepts this station's posts. The 5.5.0 behavior (rapidfire on the
archive URL) was the status quo, and it may have been silently degrading to ordinary archive posts.

## DEC-0208 — v2.0.19: weewx 5.5.2 built from the tenant-root checkout and cut over 2026-10-02 00:18:38 ET; the rapidfire endpoint change confirmed live on wunderground.com

**Status:** Accepted (deployed 2026-10-02 00:18:38 ET) · **ships** DEC-0207's pin · **follows** DEC-0204's
release shape · **applies** MARVIN-DEC-0109/0116 (the floating `:marvin-live` tag)

### Context

DEC-0207 staged `weewx==5.5.2` on `dev` (#425, proved by `ops/weewx_bump_check.sh`) and left the build
for a release. The owner's go was taken at each step: the stamp PR's merge and the marvin build, then
the cutover.

### What happened

- **PR #429** moved the Dockerfile stamp v2.0.18 → v2.0.19 and `soak_check.sh`'s no-Dockerfile
  fallback image. `EXPECT_DRIVER` stays `0.20+ws.6`: no driver change. Merged as `fee78e3`.
- **Build:** `marvinctl pull`, then `marvinctl build /srv/docker/weewx -t …:v2.0.19`, exit 0. Image
  `e1828402…` (index digest).
- **Verified with `exec-ro` against v2.0.18:** the Go binary, `rtldavis.py`, `owm.py`, `windy.py` and
  `influx.py` are sha256-identical; `pip show weewx` reads 5.5.0 in v2.0.18 and 5.5.2 in v2.0.19.
- **Cutover:** `tag :v2.0.19 :marvin-live`, `restart weewx.service` at 00:18:38 ET. `weewxd` logged
  `Starting up weewx version 5.5.2`, both `Wunderground-PWS` and `Wunderground-RF` announced, the first
  post-restart archive record landed 00:19:00, and Influx, WU-PWS, PWSWeather, OWM, CWOP and Windy
  published it. No WARNING, ERROR or traceback. `soak_check.sh`: 19 passed, 0 warnings, 0 failures.
- **The one behavior change, confirmed externally.** `weewx.log` cannot show it (the rapidfire thread
  sets `log_failure = False`). The station's public wunderground.com page read CONNECTED with
  "2 seconds ago" at 00:20 ET, after the restart; only the rapidfire thread posts that often. WU accepts
  this station's posts on `rtupdate.wunderground.com`.

### Rollback

`marvinctl tag …:v2.0.18 …:marvin-live`, then `restart weewx.service`. `:v2.0.18` is local on marvin.

### Addendum (S149, 00:31 ET): `:v2.0.19` pushed to Docker Hub

`marvinctl --tenant weewx push weatheredscientist/weewx-rtldavis:v2.0.19` ran for the first time and
exited 0: weewx's manifest has carried `publish = weatheredscientist/weewx-rtldavis` since 2026-09-04
(MARVIN-DEC-0115), so `eaglehunt-ops#265`'s trigger had been armed all along. Hub's digest equals
prod's index digest (`sha256:e18284026b8f…`). `:latest` stays at v2.0.13, the owner's route.
`:v2.0.17` and `:v2.0.18` were not pushed: v2.0.19 supersedes them.

## DEC-0209 — WeatherLink's `bar_absolute` becomes weewx's `pressure`: the archive's station pressure is measured, and `altimeter` derives from it (`eaglehunt-ops#357`, option A)

**Status:** Accepted (deployed 2026-10-06 22:15:14 ET as v2.0.20; addendum below) · **resolves** `eaglehunt-ops#357` (weewx side)
· **supersedes in part** DEC-0091 (the null-key half) · **applies** DEC-0006 (no borrowed value) ·
**extends** DEC-0086 (the WeatherLink passthrough)

### Context

HLF's barometer verification frame (hlf#593, option 2) needs a *measured* station pressure from the
archive. The archive's `pressure` was not one: DEC-0091 left the key null, and weewx's
`prefer_hardware` then derived it by reversing WeatherLink's sea-level `barometer` through its own
reduction (found S146, `INTERFACES.md` §1 corrected then). S146 put two shapes on the tracker: (A)
feed `bar_absolute` in as weewx's own `pressure`, or (B) a new field. Both consumers answered: the
dashboard (2026-09-29) and HLF (S362, 2026-10-06) read neither `pressure_inHg` nor `altimeter_inHg`;
HLF needs the value in the archive, which under (B) would mean a new column. The owner chose (A).

### Decision

- `pressure_service.py` reads `bar_absolute` from the **same record** it takes `bar_sea_level` (or
  the legacy `bar`) from, and injects it as `pressure` when the packet's is `None`, the same shape as
  the `barometer` relay. A `bar_absolute` in some other record is another sensor's reading and is
  ignored (tested).
- `altimeter` is never injected. weewx 5.5.2's `prefer_hardware` computes only a key that is `None`
  (`wxservices.py:132`, read from the prod image), so the archive pass keeps the injected `pressure`
  and derives `altimeter` from a measurement instead of a reversed reduction.
- If the response lacks `bar_absolute`, nothing changes: `pressure` stays `None`, weewx derives as
  before, and the service logs one warning per run.
- The loop JSON is unchanged (neither key was ever in its contract). InfluxDB's `pressure_inHg` and
  `altimeter_inHg` already exist (`obs_to_upload = most`), so the change there is meaning, not schema.
- Consumer-visible at the v2.0.20 cutover and recorded as `DISC-0002` in `docs/DATA_ERRATA.md`:
  archive `pressure`/`altimeter`, Influx `pressure_inHg`/`altimeter_inHg`, and CWOP's posted
  barometer, which weewx sends from `altimeter` (`restx.py:1316`). The boundary timestamp and the
  measured level shift are written into DISC-0002 at the deploy.
- The file is baked (`CONSTANTS.md` deploy layers), so this rides a release: v2.0.20.

### Verification

Five new tests and the S82b injection test split in two (`tests/test_pressure_injection.py`); the
three gates green (601 passed, 17 skipped). The one-off probe of this station's `current` response
(the first step BOOT named for any build) was classifier-denied in-session as a production read and
run by the owner instead (2026-10-06, the venv interpreter; it printed key names and `bar_*` values
only). HTTP 200, four sensors; the barometer sensor's record (type 242, data structure 19) holds
exactly `bar_absolute`, `bar_offset`, `bar_sea_level`, `bar_trend`, `ts`, `tz_offset`, reading
`bar_absolute = 29.534`, `bar_sea_level = 30.127`, `bar_offset = 0`, in inHg. One record carries both
pressures, as the code assumes, and the console applies no user offset. The 0.59 inHg gap matches
the site's elevation.

### Rejected

(B), a new field: additive, but it leaves a derived value posing as a measured one under the name
`pressure` (the thing DEC-0091 set out to fix), and HLF would need an archive column for it anyway.
Deriving true station pressure from altitude in this repo: DEC-0091 already rejected it, and a
measured value is now available.

### Addendum (S150, the same night): deployed as v2.0.20

DEC-0204's shape, the owner's go for the whole sequence taken once in chat. PR #433 moved the
Dockerfile stamp and `soak_check.sh`'s fallback (`EXPECT_DRIVER` stays `0.20+ws.6`); `marvinctl
pull` → `build` from `dev`@`9a86c97`, image `f617c9ca…`. `exec-ro` sha256 of the Dockerfile's seven
baked modules against v2.0.19: only `pressure_service.py` differs, and its sha (`90f8d5b4…`) equals
`dev`'s file; `pip show weewx` reads 5.5.2. Cutover `tag :v2.0.20 :marvin-live` + `restart
weewx.service` at **22:15:14 EDT**; clean startup, zero WARNING/ERROR/CRITICAL lines since. The first
fetch at 22:17:19 logged `got pressure 30.127, station pressure 29.534`; the first archive record,
**22:18:00**, carries `pressure 29.534`, `altimeter 30.130` against the last derived row's 29.526 /
30.122 — a +0.008 inHg step, `barometer` 30.127 on both sides. DISC-0002 is filled with that
boundary. The archive read used `marvinctl exec` with a read-only sqlite probe (allowed this time;
the WeatherLink probe earlier in the session was not). Three archive minutes (22:15–22:17) lost to
the restart. Rollback: retag `:v2.0.19`, restart — and note that puts the columns back on the
derived path.

## DEC-0210 — The secret gate's allow-list judges each match, not the line (#421)

**Date:** 2026-10-07 (S151). **Status:** shipped (the PR for #421). Extends DEC-0039 and DEC-0045.

### Context

S145's mutation pass (#409) found four holes in the detectors themselves and left them for a
design pass: (1) allow terms applied per line, so a real literal beside an env lookup passed;
(2) quoted key names were never scanned (`"api_key": "<value>"`); (3) `SECRET_KEY`,
`private_key` and `access_key` were missed; (4) `os.getenv('X')` was a false positive.

### Decision

All four, in one change, controls first. Each hole got a planted payload and was shown LEAKED
(or FALSE POSITIVE) against the old gate before any detector edit: 15 BAD controls and 2 GOOD
controls red.

- Item 1: the allow-list splits in two. `allow_line` (the line's own key is `description`, or it
  is `self.x = x`) still excuses the whole line. `allow_match` (a placeholder, reference or prose
  VALUE) is tested per match: the scan loop cuts a flagged line into one segment per match (a
  match's start to the next one's; literal string surgery, no offsets, locale-independent) and
  every segment must carry its own term. A flagged line that yields no match stays flagged.
- Item 2: `_sep` lets a closing quote sit between key and separator. It is shared by `_assign`,
  `_apppw_assign` and `allow_value`, and `allow_prose` accepts the closing quote too.
- Item 3: `(secret|access|private)_?[Kk]ey` plus the uppercase spellings (the allow-list is
  case-sensitive, DEC-0045's reason).
- Item 4: `os\.getenv` as its own allow alternate.

### Consequences

- Quoted-key scanning made four tracked lines visible. Two files' fixtures
  (`ops/weewx_bump_probe.py`, `tests/test_pressure_injection.py`) now use `YOUR_*` values, and
  windy.py's `'PASSWORD': self.password` needed `PASSWORD` on the key list (the reason `PASS` is
  there, S68).
- Mutation run, fourteen of fifteen deletions of a new alternate or of the per-match logic go
  red. The survivor is the loop's fail-closed branch for a line that yields no match, which cannot
  occur while the detector and the splitter share one regex. It stays as a guard against a future
  edit to either.
- Not changed: a default literal inside a lookup (`os.getenv('X', '<literal>')`) is still excused
  as a runtime lookup. That is the existing `os.environ.get('K', '')` behaviour, now applied to
  getenv.

## DEC-0211 — `loop_json_writer.py` ships as a WeeWX extension from this repo (#440)

**Date:** 2026-10-10 (S153, Opus 5.5; owner: "go with all your recommendations"). **Status:**
accepted, shipped S155 (`loopjson-v1.0.0`, PR #447). Answers `weewx#440`, the dashboard's ask under its
DEC-0348. Applies DEC-0006 and DEC-0202; extends DEC-0093.

### Context

The dashboard is being generalized so other stations can adopt it (dash DEC-0348). Its live-data
contract is this repo's loop JSON (INTERFACES §1), written by `LoopJsonWriter`, a `StdService` that
works with any driver. The only way to get it today is to clone this repo and copy the file. #440
asks for a `weectl extension install` path, a README on the fields, units and cadence, a field map
kept as it is, and a version string in the output. Where it ships was left to this repo.

Checked before deciding (WeeWX 5.5.2 source, `weecfg/extension.py` and `weecfg/__init__.py`, plus
live HTTP headers and the dashboard's code):

- `weectl extension install <URL>` takes the archive type from the download's Content-Disposition
  filename and needs one root directory in the archive. GitHub release assets and tag archives both
  send the filename.
- A service named under `process_services` in `install.py` is appended to the end of that list,
  which is where this writer must run (ARCHITECTURE §1, S152). An extension installed later into
  the same list lands after it.
- At runtime `config_dict['WEEWX_ROOT']` is always absolute: a relative or missing value is resolved
  against the config file's directory.
- The dashboard's `/loopdata` route passes the file through with an object spread, so a new string
  key reaches the client untouched.

### Decision

1. **Ship from this repo, not a new one.** The repo-root `loop_json_writer.py` stays the only copy,
   since it is prod's mount source. `extensions/loopjson/` holds `install.py` and an adopter README.
   A CI workflow packs those two plus the root file into `weewx-loopjson-X.Y.Z.zip` (one root
   directory, `weewx-loopjson/`) and, on a pushed `loopjson-vX.Y.Z` tag, attaches it to a GitHub
   release created with `--latest=false`, so the image releases keep "Latest". Rejected: a separate
   `weewx-loopjson` repo. It needs either a second copy of the file or a change to prod's mount
   source on marvin, plus its own governance scaffold, for one consumer. It can still be split out
   later, with history, if outside adopters show up.
2. **`install.py`:** extension name `loopjson`; adds `user.loop_json_writer.LoopJsonWriter` to
   `process_services`; injects `[LoopJsonWriter]` with `path = feed/loop-data.txt`,
   `current_path = feed/current.json`, `current_interval = 60`, `ttl_default = 300`.
3. **Three code changes, each a no-op under prod's config:**
   - Relative `path` and `current_path` resolve against `WEEWX_ROOT`, and the defaults become
     `loop-data.txt` and `current.json`. In this image `WEEWX_ROOT` is `/opt/weewx-data`, so those
     are the same files as today's absolute defaults; prod sets absolute paths (CONSTANTS).
   - The writer creates its output directory at startup if it is missing. Today a missing
     directory is an ERROR on every packet.
   - `barometer_inHg`'s long TTL (2 × `[DavisPressure] fetch_interval`) applies only when a
     `[DavisPressure]` section exists; otherwise the field uses `ttl_default`. Without this, a station
     with no such section gets 7,200 s, which serves a dead barometer stale for two hours (DEC-0006).
4. **Version.** `__version__ = '1.0.0'` in the module, and every write to both files carries
   `"writer": "loop_json_writer/<version>"`. Semver against the contract: major for a key renamed,
   removed or given new units; minor for a new optional key; patch for a behavior fix. CI fails if
   the release tag, `__version__` and `install.py`'s version disagree. The key is additive, so it
   is not a break under INTERFACES' change discipline, and the consumer asked for it.
5. **Docs.** The field table stays in INTERFACES §1, the contract of record. The extension README
   covers install, the last-in-`process_services` rule, paths, and cadence (every packet vs
   `current_interval`, atomic rename, mount the directory), and links to §1 at the release tag: one
   table, nothing to drift. It also says the extension is not interchangeable with chaunceygardiner's
   weewx-loopdata, which writes a file of the same name (`loop-data.txt`) with a different key shape;
   this repo ran it until S47 (DEC-0005). INTERFACES §1's opening still calls the writer a
   `data_service` and says both files are written every packet; #441 fixed ARCHITECTURE but not
   this, so the same change corrects it.
6. **CI proof on every PR.** Install WeeWX 5.5.2 from PyPI, `weectl station create`, install the
   built zip, assert the writer is last in `process_services` and the stanza is present, then run
   `weewxd` with the Simulator driver for about 20 s and assert `feed/loop-data.txt` carries
   `dateTime` and `writer`. That measures the "works with any driver" claim instead of asserting it.

### Consequences

- Prod sees one change: the `writer` key in both files. The file is mounted, so the deploy is
  `marvinctl pull` plus a `weewx.service` restart (a brief `/loopdata` 503), with no image build and
  no v2.0.x bump.
- Two keys #440 listed are not writer keys and will not be documented as such: `dayRain_in` comes
  from the dashboard's InfluxDB snapshot (`eh-ui.js` `_distributeLiveSnapshot`) and `loopSpeed_mph`
  is a dashboard cache key. Said on #440, with an FYI that `eh-ui.js`'s comment claiming the writer
  emits no cloud base or wind chill is stale (it emits `cloudbase_foot` and `windchill_F`).
- The release tag and `gh release create` ride the PR that sets or bumps `__version__`, the same
  rule as image releases (CLAUDE.md closeout step 0), except that the workflow creates the release.
- The published image is unchanged: it still does not bake the writer, and docker-compose keeps
  mounting it.

## DEC-0212 — History is scanned with the whole current gate; "never leaked" in DEC-0076 and DEC-0084 is superseded (ops#404)

**Date:** 2026-10-12 (S154, Sonnet 5.5). **Status:** accepted, shipped. Supersedes the "never
leaked" statements in DEC-0076 and DEC-0084. Applies DEC-0012 and DEC-0045.

### Context

S153 ran the current `check_secrets.sh` over every unique blob in history and found an app password
for the monitor's mail account, held as a quoted literal in the monitor daemon for a short stretch
in May and public since. DEC-0076 and DEC-0084 had each recorded "never leaked" after a history
search, but each searched only the spelling it had just fixed. A search for one shape finds that
shape and says nothing about the rest, so both claims were false zeros (GOTCHAS §1).

The owner's account showed the leaked value was already dead: it was revoked in July 2026, when the
July app password replaced it (the May date is the commit's, not a creation date). The July one was
rotated anyway on 2026-10-11, because the same pass that found the
literal also printed it into a session transcript. The new value is on the host only, the old one
is revoked, and the monitor was restarted and sent its start mail with no auth errors.

### Decision

1. **The "never leaked" lines in DEC-0076 and DEC-0084 are superseded.** The corrected fact: those
   searches were spelling-specific, and history held one such value, since dead and since rotated.
   Nothing else in this DEC locates it.
2. **`scripts/scan_history.sh` runs the whole gate over every `(blob, path)` pair that
   `git rev-list --all --objects` reaches, and prints only the gate's own `SECRET-SCAN:` header
   lines** (a kind and a path, never a matched line). It requires the identifier list
   (`CHECK_SECRETS_REQUIRE_IDENTIFIERS=1`), so a worktree without the gitignored list fails loudly
   instead of skipping the check.
3. **`scripts/history_scan_known.txt` is the positive control.** History is immutable, so its
   findings never go away; the list holds each as `count<TAB>header`. A finding not in the list
   exits 1. A listed finding that is no longer reported, or whose count changed, exits 3 ("control
   dead"), because a gate that stops catching what it used to catch is the failure this exists to
   expose. The two identifier hits in `weewx.conf.example` are the control for the identifier
   check. Verified S154 by deleting a line (exit 1) and adding a phantom one (exit 3).
4. **Run it after any change to `check_secrets.sh`**, and treat a new header as a finding to triage
   before the change merges (CONVENTIONS, Secrets).
5. **Any redacting printer fingerprints every value-like token, whatever its length.** S153's
   triage printer redacted only tokens of six or more characters, and the credential's four-letter
   groups passed through. Short tokens are the dangerous ones, because app passwords and PINs are
   short. Fingerprint plus length is enough to compare two values without showing either.

### Consequences

- First full run, 1,731 blobs: 7 distinct headers, all triaged with the fingerprinting printer.
  Six are benign (the gate's own documented examples in `check_secrets.sh`, placeholders, all-letter
  prose, test fixtures); the seventh is the monitor daemon's two blobs. The run takes about 2.5
  minutes, so it is a manual step after a detector change, not a CI job.
- No history rewrite: GitHub keeps old commits reachable by SHA, and the value is dead.
- The private-range addresses planted by the gate's own test history are `eaglehunt-ops#358`, not
  this DEC.

## DEC-0213 — The public face is written for a new user; systemd recommended, Synology kept

**Date:** 2026-10-17 (S156, Opus 5.5). **Status:** accepted. Applies DEC-0012; extends DEC-0010.

### Context

The dashboard is preparing to go public, and its own public-release material (`how-it-works.md`
and the deck) points readers at this repo's README first. That README had grown to 634 lines,
mostly per-release notes, with about ten stale version references (`:latest` "still v2.0.13", a
"current version" of v2.0.16). Its quickstart ran `--privileged`, and it could not have worked:
it bind-mounted an empty host directory over `/opt/weewx-data`, which hides the `weewx.conf` the
image bakes there, so `weewxd` starts with no config. The monitor setup was Synology-only, though
prod has run on a Debian host under systemd since DEC-0118, unprivileged since #360.

### Decision

1. **README is for a new user.** What it is, what differs from stock (pointing to
   CHANGES-FROM-UPSTREAM), requirements, a six-step quickstart, uploads, the data contract, pressure,
   versions, troubleshooting, credits. Release history lives on the Releases page; service
   registration detail lives in `weewx.conf.example`.
2. **The quickstart seeds the config** by copying `/opt/weewx-data` out of a created, never-run
   container (`docker create` + `docker cp`), which also makes the files the invoking user's.
3. **Every user-facing run recipe is unprivileged**, in prod's shape: `--user`, `--cap-drop ALL`,
   `no-new-privileges`, `--device /dev/bus/usb`, `HOME=/tmp`, plus a udev rule giving the user's
   group the dongle (`0bda:2838`). `--privileged` is mentioned only as the Synology fallback.
4. **`docs/DEPLOY.md`: systemd recommended, Synology kept.** The Synology path (Task Scheduler, the
   limited monitor user, the sudo-scoped USB reset, logrotate) is preserved for anyone running a
   NAS, marked as how the station ran through August 2026, with non-root on DSM marked untested.
5. **`examples/systemd/`** holds the two units, cleaned from prod's: no host, tenant, slice, unit or
   network names, placeholders listed in each header. The monitor example starts in
   `REMEDY_MODE=none`. `docker-compose.yml` takes the same hardened shape and drops the per-file
   mounts, which on a fresh install would make Docker create directories where files belong.
6. **Scrub line.** User-facing text follows the dashboard's public-release rules (its Appendix A).
   The internal records (BOOT, CONSTANTS, DECISIONS, CHANGELOG, `ops/`) keep their machine names:
   the owner's call, since they have been public for months, are permanent in history, and carry
   no addresses. Fixed now: a home-directory path in `.claude/settings.json`, a county name in
   DEC-0021's body (history keeps it; no rewrite, per `eaglehunt-ops#358`), and the station's own
   ISS channel in `weewx.conf.example` (5 → 1, the factory default).

### Consequences

- The seed step and the non-root recipe follow prod's proven flags but were not run end to end on
  a fresh host this session (no Docker daemon on the laptop). The first adopter report, or a test
  on a spare host, confirms them.
- The Docker Hub overview syncs from README only on a push to `main` with the Hub secrets set.
- Out of scope, proposed separately: arm64 images and pinning the upstream `src.tgz`.

## DEC-0214 — Pin the image's upstream downloads; prove the build on amd64 and arm64 in CI (S156)

**Date:** 2026-10-17 (S156, Opus 5.5). **Status:** accepted. Amends DEC-0078's backlogged "CI
builds" (built and proved here, not published). Applies OPS-DEC-0117.

### Context

The adopter pass that rewrote the README (S156) found two image-level gaps. First, the Dockerfile
fetched `src.tgz` from `weewx-contrib/weewx-rtldavis` at `refs/heads/main` and installed
`david-lutz/weewx-influx2` from `archive/master.zip`, with no checksum on either: a public build got
whatever upstream held that day, and a replaced file would have slipped in silently. Second, Docker
Hub has carried amd64-only images since v2.0.1, while a Raspberry Pi is the most common RTL-SDR
host, and no one had built the image on arm64.

Measured 2026-10-17: the last commit touching `src.tgz` is `bfa9e3d` (2026-01-03), and the file at
that commit is byte-identical to today's `refs/heads/main` copy (sha256 `7c1a7de1…`), so v2.0.20 was
built from these bytes. The Go dependencies are vendored inside it, so `go install` does not touch
the network. `weewx-influx2`'s master has not moved since `f791f2e` (2021-02-11); its archive zip
hashed the same on two downloads (`33b819e7…`) and its contents match `master.zip` exactly (the
bytes differ only by the top directory's name).

### Decision

1. **Each download names one commit and its sha256**, as `ARG` defaults in the base stage, fetched
   with `curl -fsSL` and checked with `sha256sum -c` before use. Moving a pin is a deliberate change:
   a new commit and a new sha256 in the same PR. The dupgate assertion (DEC-0135) is unchanged.
2. **A raw file at a commit is a git blob**, so `src.tgz` cannot change under its pin. GitHub
   generates archive zips on request and does not promise their bytes; if it ever regenerates the
   influx2 zip, the check fails closed and the fix is to vendor the 22 KB zip.
3. **`tests/test_dockerfile_pins.py` guards the shape**: no branch-tracking URL, every GitHub fetch
   names a `_COMMIT` arg, every pin is a full commit id with a full sha256, every downloaded file is
   checked, and the dupgate assertion is present. Against `dev`'s unpinned Dockerfile, four of its
   five tests fail.
4. **`.github/workflows/image.yml` builds the image natively** on GitHub-hosted `ubuntu-24.04`
   (amd64) and `ubuntu-24.04-arm` (arm64), with no QEMU, then checks that the image reports the
   runner's architecture, that `rtldavis` links, that `weectl` is the `requirements.txt` version, and
   that the patched driver imports. It runs on every PR and push to `main`/`dev` (CI is free on a
   public repo) and weekly, because the base stage's apt packages still float. Never a self-hosted
   runner (OPS-DEC-0117).
5. **CI publishes nothing (the owner's call, S156).** Docker Hub stays built on marvin and pushed by
   `marvinctl`, so Hub's amd64 digest keeps equaling prod's, and no Hub credential enters a public
   repo's Actions. The owner wants ready-made arm64 images on Hub soon, because the goal is the
   widest possible reach. That publishing path is its own design; one shape that keeps the digest
   invariant is to push an arm64 image separately and join it with marvin's amd64 image into one
   multi-arch tag with `docker buildx imagetools create`.

### Consequences

- The next image built on marvin carries the pins. The bytes it fetches are the ones v2.0.20 used,
  so the pin alone changes no behavior.
- Until arm64 images are published, a Pi user builds from source; the README says so and CI proves
  that build.

## DEC-0215 — Ready-made arm64 images: CI → GHCR, joined into Docker Hub's multi-arch tag (S156)

**Date:** 2026-10-17 (S156, Opus 5.5). **Status:** accepted (the owner chose the shape, the tag
scheme and the backfill in chat). Amends DEC-0214 item 5 and the CONSTANTS Docker Hub check. Applies
OPS-DEC-0117 and OPS-DEC-0254.

### Context

DEC-0214 proved the image builds and runs on arm64 but published nothing. The owner wants
ready-made Pi images, because the point of this project is the widest possible reach. Three fixed
constraints: Hub's amd64 image must stay byte-identical to prod's (marvin builds it, `marvinctl
push` publishes it, a tag that exists remotely is refused, `:latest` moves only by the owner's
gesture); no self-hosted runner, ever; no metered service in a public path.

Measured 2026-10-17:
- Hub `:v2.0.20` is an OCI index holding one linux/amd64 manifest (`sha256:5dc8c3ae…`) and one
  BuildKit attestation manifest. Any multi-arch index has a new index digest, so "Hub index digest
  = prod's image ID" cannot hold on a multi-arch tag. The amd64 manifest inside it can.
- A Docker Hub personal access token has one permission level across every repository the account
  reaches; tokens scoped to one repository exist only for paid Team/Business organizations. This
  account has one repository, so a PAT means write on it, `:latest` included.
- `buildx imagetools create` copies each source's manifests to the target (`Resolver.Copy`),
  so a ghcr.io source and a docker.io target should join directly. The docs show only same-repo
  examples, so the first run is the proof; the fallback is pull, tag and push of the arm64 image to
  Hub, then a same-repo join.
- The repo has no Actions secrets, so `dockerhub-description.yml` has never run.
- `workflow_dispatch` works only for a workflow on the default branch, which here is `main`
  (production truth). So the backfill uses a tag trigger instead.

### Options weighed

1. **Actions pushes arm64 to Hub with a stored token.** The token is account-wide and can move
   `:latest`. A GitHub environment with a required reviewer narrows the window but leaves a
   long-lived write credential in a public repo's Actions. It still needs the join step, because
   only marvin has the amd64 half, so it saves nothing over option 3.
2. **The owner's arm64 Mac builds and pushes.** No CI credential, but no public build log, the
   laptop's Docker state decides the bytes, every smoke test is a Class C `docker run`, and the
   placement rule keeps long jobs off a sleeping Mac.
3. **Actions pushes arm64 to GHCR with the job's own `GITHUB_TOKEN`; the laptop joins it into
   Hub.** Chosen. The token is ephemeral and scoped to this repo's packages. The worst a compromised
   job can do is publish a bad GHCR image, and that reaches Hub only through the join's checks and a
   human go.

### Decision

1. **Tags on Docker Hub per release.** `:vX.Y.Z-amd64` is marvin's image, pushed with `marvinctl
   push` (it replaces pushing `:vX.Y.Z` from marvin). Its index digest equals prod's image ID, which
   is today's index-to-index check, unchanged. `:vX.Y.Z` is the joined multi-arch index: marvin's
   amd64 manifest and its attestation, plus CI's arm64 manifest. Its linux/amd64 entry is prod's
   amd64 manifest, checked at manifest level. `:latest` stays the owner's gesture after prod proof
   (`imagetools create -t …:latest …:vX.Y.Z` copies the multi-arch index).
2. **`.github/workflows/image-publish.yml`** runs on a pushed `vX.Y.Z` tag, a `backfill-vX.Y.Z` tag
   (it builds the tree of the existing tag `vX.Y.Z`), or `workflow_dispatch` once the file is on
   `main`. On GitHub-hosted `ubuntu-24.04-arm` it checks that the Dockerfile header names the
   version, builds the tagged tree with the `org.opencontainers.image.revision`/`.version`/`.source`
   labels, runs `scripts/smoke_image.sh` (shared with `image.yml`), and only then pushes
   `ghcr.io/weatheredscientist/weewx-rtldavis:vX.Y.Z-arm64`. It refuses to overwrite an existing
   tag. Permissions are `contents: read` and `packages: write`; there are no stored secrets, and both
   checkouts are pinned to a commit. It never runs on a pull request. A tree from before DEC-0214
   (unpinned) is built only if upstream's `main` `src.tgz` still hashes to DEC-0214's pin and
   weewx-influx2's `master` is still the pinned commit.
3. **`scripts/join_multiarch.sh vX.Y.Z`** runs on the laptop, which holds the Hub login. It is a dry
   run by default. It checks that Hub's `-amd64` is linux/amd64 only (with `--expect-amd64`, that
   its index digest equals prod's image ID), and that GHCR's `-arm64` is linux/arm64 only, labeled
   with `git rev-parse vX.Y.Z^{commit}`. It prints the index, and refuses to overwrite an existing
   `:vX.Y.Z` without `--replace`. With `--apply` (only after the owner's go in chat) it creates the
   index from digest-pinned sources, then re-reads Hub and confirms both manifest digests.
   `--amd64-only` makes `:vX.Y.Z` a carbon copy of `-amd64` (index digest = prod's) when a release
   has no arm64. `--seed-amd64` is for the backfill.
4. **First multi-arch tag: v2.0.20, backfilled.** Push a `backfill-v2.0.20` tag on a `dev` commit
   that carries the workflow; once GHCR holds `:v2.0.20-arm64`, run `join_multiarch.sh v2.0.20
   --seed-amd64 --replace --expect-amd64 sha256:f617c9ca…`. That carbon-copies `:v2.0.20` to
   `:v2.0.20-amd64` (same digest, prod's), then re-points `:v2.0.20` at the joined index. The amd64
   bytes don't change, and prod pulls nothing from Hub. Then the owner moves `:latest`, and the
   backfill tag is deleted. This is the one time a published tag is rewritten.
5. **One-time owner steps:** make the GHCR package public after its first push, if GitHub created
   it private (the laptop's join and any reader then pull it anonymously). Optional: Hub's
   immutable-tags setting for `^v[0-9]+\.[0-9]+\.[0-9]+(-amd64)?$` after the backfill, which keeps
   `latest` mutable.

### Consequences

- A Pi on a 64-bit OS (Pi 3, 4, 5) pulls the same tag as everyone else. 32-bit Raspberry Pi OS
  (armv7) is not covered.
- The two halves share a commit, the DEC-0214 pins and the Dockerfile, but they are separate builds
  at different times: the base image and apt packages float, so they are "same source, same
  recipe", not one build.
- The arm64 image is proved by CI's smoke test, not by a station: no one runs it on a live ISS
  here. The README says so.
- The release session gains two commands (`marvinctl tag` + `push` of `-amd64`, then the join) and
  waits about one CI run for the arm64 image.
- `dockerhub-description.yml` needs a Hub token this decision keeps out of GitHub. Replacing it with
  a laptop-run sync, or deleting it, is a separate follow-up.

## DEC-0216 — Count the decoder's CRC failures, change nothing it accepts (S157)

**Date:** 2026-10-18 (S157, Sonnet 5.5). **Status:** accepted; built on PR #461, not deployed. The
owner approved the design in chat and set two conditions: rigorous testing before it goes live, and
no false positives that kill good data packets.

### Context

ROADMAP P1.9 step 1 (#458). The Go decoder drops every CRC-failing frame silently, so the size of
the corrupted-second-decode problem (DEC-0033, DEC-0035) was unmeasured; only the CRC-valid
survivors were visible, as phantom readings. #459 (a content-agnostic burst gate) needs the numbers
to size its window, because a gate that is too wide swallows a real packet.

### Decision

1. **Count, don't decide.** `crcstat.Tracker` records each failure with the receiver's hop slot and
   whether it lies within 100 ms of an accepted frame (the accepted frame first, or the failure
   first). `main.go` drains the failures `Parse` records, feeds the tracker, and logs one summary a
   minute. No value from the tracker is read by any accept, drop or hop path.
2. **A separate package.** `package main` calls `flag.Parse()` and links librtlsdr at init, so it
   cannot be unit-tested. The tracker lives in `crcstat/`; the patch is a sibling of the dupgate
   patch and applies after it.
3. **The hook is in the vendored `protocol`.** `main.go` imports `github.com/lheijst/rtldavis/protocol`
   and builds against `vendor/`, so the top-level `protocol/` directory is dead code for this build.
   A first attempt patched it and the build failed to see the field.
4. **Safety is a checked property.** (a) A static audit: the patch removes exactly one line and every
   added line in existing files is on an allow-list; a positive control proves the audit rejects added
   control flow. (b) A differential run of the real `Parse` on valid, bit-flipped and duplicate frames:
   byte-identical messages patched and unpatched; a positive control (a tree whose CRC branch no
   longer drops) proves the comparison can fail. (c) The tracker against a brute-force oracle over
   3,000 random streams; four mutations of it were each caught.
5. **Driver.** The `crc_stats:` line is parsed strictly (a foreign or malformed line, or `near` greater
   than `crc_fail`, is ignored, never half-counted), summed per archive period, and logged at INFO.

### Not done

Nothing ran against a dongle: Docker was down locally and there is no simulator-backed container.
CI proves the image builds on amd64 and arm64. The live proof is a day of production counts after the
next release; compare `rxCheckPercent`, the duplicate and repeat counts, and loop-packet rate before
and after. Rollback is the previous image.

### Consequences

- The `near` count against the CRC-valid phantom rate gives #459 its window and its baseline.
- A wider rule that drops frames, #459, must pass the same differential test and add a case for a real
  packet inside the window.

## DEC-0217 — The monitor's defaults describe no host, and `usb_reset.sh` finds the dongle by USB id (S159)

**Date:** 2026-10-19 (S159, Opus 5.5). **Status:** accepted; the owner approved the design in chat,
including discovery in place of a port read from the environment. Built on a feature branch for
#453 (ROADMAP P0.8 phase 1). Changes no image and no running process: the monitor is a host daemon,
and prod's unit sets every value this changes.

### Context

`weewx_monitor.py`'s defaults described the original Synology deployment. A monitor started with
no environment got `REMEDY_MODE=usb_reset`, paths under `/volume1/docker/weewx-rtldavis`,
`DOCKER_BIN=/usr/local/bin/docker`, and the maintainer's container name `weewx-rtldavis-v2`.
`usb_reset.sh` then unbound USB port `1-3` as root, whatever device sat there. A new user who ran
the monitor without the example unit got all of it, including a root unbind of a port that may hold
another device. The issue proposed reading the reset port from the environment, and setting
`WEEWX_CONTAINER` on prod's unit first because prod relied on the old default.

Two findings changed that plan:

- **The prod ordering step is not needed.** `WEEWX_CONTAINER` and `DOCKER_BIN` feed only
  `build_recreate_cmd()`, the `docker inspect` behind the escalation email's recreate line.
  heartofgold's tenant rule is "never grant the docker group" (`TENANT-ACCESS.md`), so on marvin
  that inspect fails today and the email already says it could not build the command. Prod's unit
  sets `REMEDY_MODE=none` and `WEEWX_RTLDAVIS_DIR` explicitly. No default changed here reaches
  prod.
- **A port from the environment would widen a root grant.** `usb_reset.sh` runs under a NOPASSWD
  sudoers line scoped to its path with no arguments. Under sudo's default `env_reset` the value would
  never arrive; under `sudo -E` or an `env_keep` entry the monitor's user could unbind any USB device
  as root. The same holds for a command-line argument the grant does not pin.

### Decision

1. **`REMEDY_MODE` defaults to `none`.** Doing nothing is harmless on any host; a remedy armed by
   default acts on hosts nobody checked, and the USB reset never demonstrably fixed a stall across
   ~17 captured events (RESET_MAX_TRIES' comment, ERR-0005). The daemon's startup log says when
   the variable is unset and that `usb_reset` was the old default, so an existing Synology install
   can see why its resets stopped. `docs/DEPLOY.md` and `monitor.env.example` set it explicitly for
   Synology. This reverses S107's "keep usb_reset as the default so an existing install doesn't
   change silently": the log line is the mitigation, and a release note carries it.
2. **`WEEWX_RTLDAVIS_DIR` defaults to the script's own directory.** Prod (`/srv/docker/weewx`), the
   systemd example (`/srv/weewx`) and the Synology guide (`/volume1/docker/weewx-rtldavis`) all put
   `weewx_monitor.py` in the directory that holds `logs/` and `weewx-data/`, so none needs the
   variable. When the log or pidfile directory is missing, the daemon exits 2 with one line naming
   the variable, before opening anything (it used to die on the pidfile's `FileNotFoundError`).
   `--test-alert` imports skip the check.
3. **Every other default follows.** `USB_RESET_SCRIPT` and `USB_FORENSICS_SCRIPT` are
   `BASE_DIR/usb_reset.sh` and `BASE_DIR/usb_forensics.sh`; `DOCKER_BIN` is `$DOCKER_BIN`, else
   `which docker`, else `/usr/local/bin/docker` (Synology's docker is off the default PATH);
   `WEEWX_CONTAINER` is `weewx-rtldavis`, the README's name.
4. **`usb_reset.sh` finds the port.** It scans `/sys/bus/usb/devices` for device entries (not
   interfaces, not root hubs) whose `idVendor:idProduct` is an RTL2832U (`0bda:2838`, the RTL-SDR
   Blog v3, or `0bda:2832`). Exactly one match is reset. None, or more than one, is refused on
   stderr with exit 3 and nothing written to sysfs. With two dongles the admin sets `PORT` at the
   top of the root-owned script; a pinned port must be a bus port name and must still carry an
   RTL2832U id, or it is refused. `PORT` and `SYSFS` are assigned only inside the script, never read
   from `$1` or the environment. It prints `usb_reset: port=<p> id=<vid:pid>`, which `do_reset()`
   parses for its log line and email (there is no fixed port left for the monitor to read
   `idVendor` from).
5. **The forensics helper is told, not left to defaults.** `usb_reset.sh` passes the port and its
   own directory to `usb_forensics.sh` explicitly, since sudo drops the environment, and finds the
   helper beside itself. When the monitor runs the helper directly (the +verify capture) with no
   port, the helper runs the same id scan read-only and records `unknown` unless exactly one dongle
   matches; it no longer documents port `1-3` by default.

### Proof

`tests/test_monitor_defaults_453.py` (25 cases): defaults with every override unset; each override
still wins; the docker PATH lookup and fallback; the daemon's exit 2 on a missing directory, with no
traceback and nothing created; `do_reset()` parsing the discovered device; and `usb_reset.sh` run
for real against a fake sysfs tree — discovery on any port, a generic RTL2832U, interfaces and root
hubs skipped, refusal with nothing written for no dongle, two dongles, a pinned non-dongle and seven
malformed port names. The fake tree is substituted into a test copy of the script's own `SYSFS=` and
`PORT=` lines, because the real script reads neither from outside. Two mutations (falling back to
`1-3` when nothing matches; skipping the pinned port's id check) were each caught. The existing
reset tests in `tests/test_usb_forensics.py` moved to the same fake tree.

### Not done

Nothing ran on a Synology or against a real dongle: Foundation hosts no weewx workload since
DEC-0141. Prod is unaffected (it pins every value). An existing Synology install that relied on
the old default stops resetting after it upgrades the monitor until it sets
`REMEDY_MODE=usb_reset`; the startup line and the release notes say so.

### Consequences

- The escalation email on a systemd host still offers a `docker kill/rm/run` recreate line when
  docker is reachable, though the unit owns the container there. Out of scope here.
- #453's remaining audit text (CODE_REVIEW_S145 item 12's other `/volume1` defaults in `ops/`
  scripts) is maintainer tooling, not what a new user copies; left as is.

## DEC-0218 — A rain reading after a rejected one is judged first against the last accepted count (S160)

**Date:** 2026-10-21 (S160, Opus 5.5). **Status:** accepted; the owner chose option C of four on
#465 in chat. Built on a feature branch. The driver is baked (DEC-0031), so nothing reaches prod
until the next image release.

### Context

`_data_to_packet` resyncs `last_rain_count` to every clean frame's counter, even when
`rain_delta_tips()` rejects the delta. That is deliberate: a rejected step can never freeze the
baseline (DEC-0029's "rain-filter trick", DEC-0103's no-stall rule), and a rejected genuine storm
delta is lost for that one step only (DEC-0056). The cost had never been written down: a counter
that glitches **down** and comes back books the climb back as rain. 115 → 114 → 115 rejects the
114, then books 114 → 115 as 1 tip. A 16-tip dip books 16 tips (0.16 in), the cap. The recovery
step is plausible, on a clean frame, so nothing logs it. DEC-0054's co-rejection does not help: it
fires only when another field in the same frame fails its bounds, and here the counter byte is
the only thing wrong.

The observation came from the weewx-packages continuation of lheijst/weewx-rtldavis (created
2026-10-21, not endorsed by the original maintainers), whose maintainer noted on lheijst#22 that
their version "preserves the previous baseline after rejection". Cited for the idea, not taken
as a dependency.

### Options (#465)

- **A. Keep today's behavior.** Phantom of up to 16 tips per small downward glitch.
- **B. Equality confirmation (the continuation's).** A rejected value does not move the baseline.
  It becomes a candidate, adopted with 0 tips only when the next reading equals it. Fixes the
  dip, but after a genuine over-cap jump during heavy rain the counter keeps climbing, so no
  reading ever equals the candidate. Every reading is nulled until the rain slows below one tip
  per rain message, then the whole interval is booked as 0. Our cap of 16 (theirs is 60) makes
  that more reachable. Rejected.
- **C. Anchor first, old check second.** Chosen.
- **D. Log the signature and correct by hand.** Does not remove the phantom. Rejected, but C's log
  line gives the same visibility.

### Decision

1. The driver keeps `last_accepted_rain_count` (the anchor): the last counter whose delta was
   accepted, set on cold start and on every accepted reading, never on a rejected one and never
   on a co-rejected frame.
2. `rain_tips_with_anchor(anchor, last_count, new_count)`, a pure function beside
   `rain_delta_tips()`. When the anchor differs from `last_count` (the previous reading was
   rejected) and the new reading is plausible against the anchor, book that delta: the rejected
   reading was the glitch. Otherwise return `rain_delta_tips(last_count, new_count)`, the old
   check exactly.
3. `last_rain_count` still resyncs to every clean reading. Because step 2's fallback is the old
   check, C accepts every reading the old code accepted. It cannot stall and cannot null more. It
   changes only how many tips are booked, and only when the new reading agrees with the anchor.
4. Each time the anchor path books a reading, one INFO line:
   `rain: counter recovered to N after rejected M; booked K tips against last accepted A (DEC-0218)`.
   It does not contain `weewx_monitor.py`'s `RAIN_GLITCH_MARKER`, so it sends no email. It makes the
   recovery rate countable from logs, a number #465 asked for and nobody has.

### Evidence

Exhaustive over every (anchor, rejected reading, next reading) triple, 0–127 each, with today's
constants (cap 16, wraparound threshold −100):

| Scenario | Old | C |
|---|---|---|
| Glitch, then recovery: truth stays at the anchor, next reading = anchor + 0..16 (241,536 cases) | wrong in every case: phantom tips, or a valid reading nulled | correct in every case |
| Real storm jump over the cap (17–60 tips), then real progress | loses the jump | identical: 0 differences |
| Real counter reset to 0–2, then real progress | correct | differs in 408 cases, all with an anchor of 18 or less: undercounts |

The last row is the whole cost. It needs an ISS power cycle while the counter sits at 0–18 *and*
enough rain before the next rain message to climb back within 16 of the old count.

`tests/test_rain_anchor_465.py` (14 tests). Nine run named sequences through the real
`_data_to_packet`. Against the pre-fix driver, the four phantom cases fail with exactly the
predicted amounts: 1, 16, 7 and 5 tips (0.2, 3.2, 1.4 and 1.0 mm on the test's 0.2 mm bucket).
The two anchor-field tests fail because the field does not exist. The three regression guards
(storm jump, reset, repeated rejects) pass on both, as they should. The five exhaustive tests
assert the table above on the pure helper, including its case counts (241,536 and 408) so a loop
that silently ran nothing would fail. On the pre-fix driver they fail only at import. So a mutation
disabling the anchor path was run separately: 6 failures, all on assertions, and the file was
restored by sha.

### Not addressed

A reset from a count of 112 or above looks like a 127 → 0 wraparound, so both the old code and C
book 128 − count tips (1–16) of phantom rain. It needs a battery swap late in the counter's cycle,
so it's rare. Left as a footnote on #465.

### Consequences

- Ships with the next driver image release, not one of its own. It needs a version bump in the
  banner (ws.6 → ws.7) at that release.
- The continuation's maintainer could be told about B's heavy-rain stall. Not done here: it would
  be a comment in a third-party org's tracker, and it's the owner's call.

---

## DEC-0219 — `influx.py` ships as a WeeWX extension, and the image installs it from there (S165)

**Date:** 2026-10-25 (S165, Sonnet 5.5). **Status:** accepted; the owner approved the design in chat,
including dropping the upstream download from the Dockerfile. Built on a feature branch. Issue #474
(from dash#936, merged proposal `non-davis-platforms-s398.md` section A.2).

### Context

The uploader fixes (DEC-0007 and the items in `CHANGES-FROM-UPSTREAM.md`) reached only people who run
our image: the Dockerfile fetched upstream's zip and copied our `influx.py` over it. Upstream
`david-lutz/weewx-influx2` was last pushed 2021-02-22. As published it imports `distutils` (gone in
Python 3.12) and uses `ssl._create_unverified_context()` for every https URL. Our PR
(david-lutz/weewx-influx2#1) has had no maintainer response since 2026-07-13, and `matthewwall`'s
original is InfluxDB 1.x. An adopter outside the image either cannot start WeeWX on a current
Python or sends a token over unverified TLS.

### Decision

1. Release the patched file as an extension, on DEC-0211's pattern. The root `influx.py` is the only
   copy. `extensions/influx/install.py` and `README.md` are the only new source files.
2. Keep upstream's extension name `influx`, its `restful_services` class `user.influx.Influx` and its
   `[StdRESTful][[Influx]]` placeholder stanza. Installing our zip over upstream's replaces it in
   place (measured with WeeWX 5.5.2: upstream first, ours second, both exit 0, `weectl extension
   list` shows one `influx 0.20+ws.2`). An existing config needs no edit.
3. Version: `VERSION = "0.20+ws.N"` in `influx.py` and in `install.py`; the build script fails if
   they disagree with each other or with the tag. Tag prefix `influx-v`, so `influx-v0.20+ws.2`;
   release with `--latest=false` so "Latest" stays on the image releases. First release ships the
   file unchanged at ws.2, the bytes prod already mounts; bump N only when the code changes.
4. CI (`.github/workflows/influx.yml`): build the zip, install it into a fresh WeeWX 5.5.2 with the
   Simulator driver, check the service is registered and the stanza exists, import `user.influx` on
   Python 3.14, and construct the service from the installed config (asserts the version line and
   that the upload thread was created). weewxd is not run: it logs to syslog, which a runner does not
   keep, and the service needs nothing from a running engine to prove it loads.
5. Owner's call, beyond the issue's minimum: the Dockerfile stops downloading weewx-influx2. It lays
   the root `influx.py` and `extensions/influx/install.py` out as the zip does and runs
   `weectl extension install` on that directory, so the image and the release install the same
   thing from the same copy. The `INFLUX2_COMMIT` and `INFLUX2_SHA256` pins and the trailing
   `COPY influx.py` are gone. `.dockerignore` admits `extensions/influx/install.py`.

### Consequences

- Prod keeps mounting the root `influx.py` (CONSTANTS' deploy-layers table): the file is unchanged,
  so nothing is deployed. The Dockerfile change is baked-layer and rides the next image release;
  the installed bytes are the same file.
- The baked config stanza is unchanged in shape: the extension's config block matches upstream's,
  and the ExtensionInstaller `version` is the only difference.
- `image-publish.yml`'s legacy-tree check (trees from before DEC-0214) compared upstream's head with
  the Dockerfile's `INFLUX2_COMMIT`; that commit now lives in the workflow.
- `tests/test_dockerfile_pins.py` expected two pinned downloads; it now expects at least one.
- A release is a separate step: push `influx-v0.20+ws.2` after merge. Not done in this session.
- Not covered locally: a full image build. The image CI builds and smoke-tests it on the PR.


### Correction (S169, found by the v2.0.21 build gate)

Item 5 dropped the venv copy of `influx.py` along with the download, and the consequence list
missed what that does. WeeWX appends `weewx-data/bin` to `sys.path` last (`weeutil/startup.py`), so
the venv's own `user` package shadows the extension's install directory: in the v2.0.21 build
`python -m user.influx` failed with "No module named user.influx", and a container with no mount
would not have started weewxd (the baked config names `user.influx.Influx`). Prod was safe only
because its mount supplies the file. The Dockerfile now also `COPY`s the same root `influx.py` into
the venv `user` package (still one source file); `tests/test_dockerfile_pins.py` pins the line and
`scripts/smoke_image.sh` imports `user.influx`, which the image CI never did. Also measured: the
baked config's Influx placeholders are now `YOUR_INFLUX_ORG/BUCKET/TOKEN` (were `replace_me`), the
only difference in the baked config sha (`ee62b7a2…` to `f67762d9…`).

## DEC-0220 — The loop-JSON writer passes opt-in extra observations under weewx-influx2's names, never a per-packet delta, and reports its own cadence (S166)

**Date:** 2026-10-25 (S166, Opus 5.5). **Status:** accepted; the owner approved the design as
drafted, in chat. Steps 1 to 7 built S170 on one branch (PR #490, merge `12340a4`), step 5 as amended by DEC-0221. Step 8 (release, prod deploy) is open. Issue #473, from eaglehunt-weather-dashboard#936 (merged
proposal `docs/proposals/non-davis-platforms-s398.md`, section A.1).

### Context

`loop_json_writer.py` copies a fixed list of 13 observations (`_FIELDS`, lines 109-123) out of each
LOOP packet. Since DEC-0211 anyone running another driver can install it as an extension, and for
them the list is the limit: lightning, air quality, soil, leaf, indoor, extra temperature and
humidity, battery and signal never reach `loop-data.txt`. Worse, the commonest non-Davis paths have
no `radiation` at all. Both Ecowitt gateway drivers emit lux (`luminosity`, `illuminance`), weewx-sdr
emits `lux` or `light`, AcuRite Atlas raw lux. So the solar tile, ET's input and the sky
classifier's input are lost before any extra sensor is considered.

Facts this design rests on, each checked at source (dash's research marked two of them inferred):

1. The 13 existing output keys already follow weewx-influx2's naming rule, so it is one rule, not
   two. `influx.py` names a field `<obs>_<label>`, where label is the observation's US unit
   (`weewx.units.getStandardUnitType(US, obs)`) shortened by `UNIT_REDUCTIONS` (`influx.py:238`),
   and leaves it bare when the label reduces to `None` (compass degrees, UV index, percent, epoch)
   or the observation has no unit group. `rainRate` → `rainRate_inch_per_hour`, `cloudbase` →
   `cloudbase_foot`, `windDir` → `windDir`: all 13 match.
2. Per-packet deltas exist and the drivers mark them. weewx-contrib/weewx-gw1000's
   `calculate_lightning_count` (`lightning_strike_count` = change in `lightningcount` since the last
   period) and `calculate_rain` (`t_rain`, mapped to WeeWX `rain` by its default field map, and `p_rain`), and its installer writes `[Accumulator]`
   entries with `extractor = sum` for exactly those three. weewx-ecowitt_local_http writes the same
   three. weewx-sdr's `DEFAULT_DELTAS` are `rain` and `lightning_strike_count`, both already `sum` in
   WeeWX's own accumulator defaults, along with `ET` and `windrun` (`accum.py` `DEFAULTS_INI`,
   5.5.2). Our own driver's `rain` is a delta too; it is simply not in `_FIELDS`. So "the
   accumulator extractor is `sum`" identifies every delta found, with no driver-specific list.
3. The accumulator map is not ready when the writer is built. `weewx.accum.initialize(config_dict)`
   runs in `StdArchive.__init__`, an archive service, and WeeWX builds `process_services` before
   `archive_services` (`weewx.all_service_groups`). The writer runs in `process_services`, so at its
   `__init__` the map holds only WeeWX's defaults, not the site's `[Accumulator]` section.
4. Unit groups can come from the driver. `luminosity` is not in WeeWX's `obs_group_dict`; gw1000
   adds it (`group_illuminance`) at import. Battery and signal observations have no group at all.
   A name computed at runtime from the live registry therefore matches what `influx.py` computes in
   the same process; a static table would not.
5. The consumer passes the file through. eh-proxy's `/loopdata` parses it, checks `dateTime`
   (`age > 30` → 503) and returns `{...parsed, skyState, ongoingEvents}`. Nothing in the dashboard
   reads `writer`. New optional keys are invisible to it until a tile asks for one.
6. The research's driver repository name is off by a hyphen: the gateway driver is
   `weewx-contrib/weewx-gw1000` (file `bin/user/gw1000.py`), not `weewx-gw-1000`.

### Options

Delta handling (the open question on #473):

- A. Cache-forward like every other field. Repeats a delta on every write for up to 300 s: one
  strike becomes dozens. Rejected.
- B. TTL 0: emit a delta only on the write of the packet that carried it. Still wrong. The file is
  overwritten in place and read on the consumer's own clock, so a consumer reads one write twice
  (double count) or not at all (lost count). A delta needs exactly-once delivery, which this
  transport cannot give. Rejected.
- C. A running sum since the writer started. Invents a quantity that resets on every restart and
  matches nothing in the archive. Rejected.
- D. Exclude: refuse any configured observation whose accumulator extractor is `sum`, with a
  WARNING naming the cumulative counterpart to list instead (`lightningcount`, `dayRain`,
  `rain_total`; gw1000 registers `lightningcount` as `group_count`), which is a state and safe to cache. Chosen.

Key naming:

- A. Free-form names in the config (`luminosity = light_lux`). Lets loop and archive diverge, and
  the dashboard would need two registry entries. Rejected.
- B. weewx-influx2's default rule under US units, computed at runtime. Chosen. It names the archive
  field the same way only when the site's `[[Influx]]` keeps the defaults (`append_units_label` on,
  no per-input `name`); the contract states the rule, not the site's uploader config.

`loop_interval_s`:

- A. Leave cadence to the consumer. A consumer starting cold cannot know it, and the dashboard's 30 s
  gate fails every 60-300 s platform (proposal section B.2).
- B. Emit the measured median gap. Chosen, on the same minor bump, so the contract moves once.

### Decision

1. Config: `[LoopJsonWriter] extra_fields = luminosity, lightning_distance, pm2_5`, a plain list of
   WeeWX observation names, empty by default. A scalar list, not the `[[extra_fields]]` subsection
   #473 sketched: there is nothing per field to say except a TTL, which goes in an optional
   `[[ttl]]` subsection keyed by observation name (seconds; default `ttl_default`).
2. Names: `<obs>_<label>` by fact 1's rule, with the label from `weewx.units` at runtime and the
   reduction table copied from `influx.py` (the writer is a separate extension and cannot import
   it). Bare when the label reduces to `None` or the observation has no group.
3. Refusals, each one WARNING at startup or first packet, never an exception: a name whose
   extractor is `sum` (D above); a name whose key equals an existing output key (`outTemp` →
   already `outTemp_F`; ignored, INFO); a key in the reserved set (`dateTime`, `writer`,
   `barometer_fetch_epoch`, `loop_interval_s`). The `sum` check reads `config_dict['Accumulator']`
   first and falls back to `weewx.accum`'s defaults, because the map is not built yet (fact 3).
4. Values: same `to_US()` packet, same bounded cache and expiry WARNING as the 13 (DEC-0006),
   rounded nowhere. Group-less values pass as the driver set them.
5. `loop_interval_s`: the median of the last 32 gaps between `new_loop` calls on a monotonic clock
   (packet `dateTime` is whole seconds on rtldavis, `int(time.time() + 0.5)`, so its gaps alternate
   2 and 3 s), one decimal, omitted until 8 gaps exist. Always on.
6. Contract `loop_json_writer/1.1.0`: new optional keys only. With `extra_fields` empty, output
   differs from 1.0.0 only by `writer` and `loop_interval_s`. Release `loopjson-v1.1.0`;
   `install.py`'s version moves with `__version__` (CI checks the pair).
7. INTERFACES section 1 gains one table of sensor classes, not one row per field:

| Class | Example observations → keys (US, WeeWX 5.5.2 groups) | Kind |
|---|---|---|
| Light | `luminosity` → `luminosity_lux`, `illuminance` → `illuminance_lux` | state. Lux is not `radiation_Wpm2`; the writer converts nothing |
| Lightning | `lightning_distance` → `lightning_distance_mile`, `lightning_last_det_time` (bare, an epoch), `lightningcount` → `lightningcount_count` (cumulative) | state. `lightning_strike_count` is a delta, refused |
| Air quality | `pm2_5` → `pm2_5_microgram_per_meter_cubed`, `pm10_0` → `pm10_0_microgram_per_meter_cubed`, `co2` → `co2_ppm` | state |
| Soil and leaf | `soilMoist1` → `soilMoist1_centibar`, `soilTemp1` → `soilTemp1_F`, `leafWet1` → `leafWet1_count`, `leafTemp1` → `leafTemp1_F` | state |
| Extra and indoor T/H | `extraTemp1` → `extraTemp1_F`, `extraHumid1`, `inTemp` → `inTemp_F`, `inHumidity` | state |
| Battery and signal | driver-defined names, bare, driver-defined meaning | state |
| Piezo and second rain | `p_rain`, `t_rain`, `rain` refused; `p_rainRate` and cumulative totals pass | delta refused, totals state |

   Each key is computed, not listed; the table's examples are what 5.5.2 produces, and the doc
   says so.
8. The dashboard needs nothing to stay working. Using an extra key is dash's own registry change,
   one entry per key shared with the archive field. `loop_interval_s` is dash's to adopt in its
   liveness gate (proposal B.2).

### Tests that cannot pass vacuously (GOTCHAS section 1)

The unit tests stub `weewx`, so a green there says nothing about real unit groups or the real
accumulator (the S147 entry). Therefore:

1. A real-WeeWX test file, run in `loopjson.yml`'s job (which already installs `weewx==5.5.2`) with
   `REQUIRE_REAL_WEEWX=1`, under which a missing `weewx` fails instead of skipping. It asserts the
   rule reproduces all 13 existing keys from their observation names, and the class table's keys
   after registering `luminosity` the way gw1000 does.
2. Drift: the writer's reduction table equals `influx.py`'s, read with `ast` (no import). Positive
   control: one mutated entry turns it red.
3. Delta refusal with engine order: build the writer, then call `weewx.accum.initialize` with an
   `[Accumulator]` declaring `t_rain` `sum`, as `StdArchive` would. With `extra_fields = t_rain,
   lightning_strike_count, luminosity`, `luminosity_lux` must be present and both deltas absent, on
   the packet that carries them and on the next one that does not. The presence assertion is what
   stops an emit-nothing bug from passing.
4. Default compatibility: the same packet sequence through 1.0.0 (from git) and 1.1.0 with no
   extras gives equal dicts apart from `writer` and `loop_interval_s`.
5. `loop_interval_s` with an injected clock: absent below 8 gaps, the median after, and a
   stopped feed does not change the last value (no write happens to change it).
6. End to end: `prove_loopjson.sh` adds `extra_fields = inTemp, rain` to the Simulator station and
   asserts `inTemp_F` present and `rain_in` absent in the real feed.
7. Pre-fix proof: tests 1, 3, 5 and 6 run against 1.0.0 and fail on their assertions, not at
   import or on a signature (shim if needed).

### Implementation plan (each step its own commit on one branch, PR against `dev`)

1. Naming: `_extra_key(obs)` plus the copied reduction table; tests 1 (rule half) and 2.
2. Config parsing and refusals: `extra_fields`, `[[ttl]]`, reserved set, duplicate keys; offline
   tests with the stub.
3. Delta refusal resolved at first packet from `config_dict` plus defaults; test 3.
4. Cache path: extras ride the existing cache loop; test 4.
5. `loop_interval_s`; test 5.
6. Version 1.1.0 in the writer and `install.py`; `prove_loopjson.sh` extension (test 6); extension
   README.
7. Docs: INTERFACES section 1 (the class table, `loop_interval_s`, the delta rule), CHANGELOG,
   `weewx.conf.example` commented sample.
8. Release `loopjson-v1.1.0` and a tracker note to dash#936; prod deploy of the mounted writer is
   its own step (scp to the project root, restart, one feed read showing `loop_interval_s`).

### Consequences

- Prod changes only by one new key. Our station needs no extras today.
- A site whose `[[Influx]]` renames fields loses the shared name; documented, not prevented.
- Sibling DEC-0219 (#474) moves `influx.py` into an extension but keeps the root file, so test 2's
  path stands.
- Not addressed, and its own issue: our live loop has no `windGust_mph`. The rtldavis driver parses
  message 9's 10-minute gust and drops it (`rtldavis.py:2401-2412`). WeeWX's `windGust10`
  (extractor `last`) fits it. That is a baked driver change with its own semantics question (a
  10-minute maximum, not an instant gust), so it stays out of this writer change.

## DEC-0221 — `loop_interval_s` is the gap between writes of `loop-data.txt`, reported from the first gap and only inside [1, 3600] s (S168)

Date: 2026-10-26 (S168, Opus 5.5). Status: accepted; the owner approved it as drafted,
in chat. Built S170 with DEC-0220 (PR #490). Amends DEC-0220 decision item 5 and its implementation plan's steps 5 and 7. Everything
else in DEC-0220 stands. Prompted by dash's four contract asks on #473 (2026-10-26), after dash
merged its DEC-0404 (eaglehunt-weather-dashboard PR #1067): the `/loopdata` gate is now
`max(30, 3 × cadence)`, where the cadence comes from the feed's `loop_interval_s` when it is a finite
number in [1, 3600]. Failing that, the proxy uses the last such value it has seen, then the site fact
`data.loop_cadence_s`, then 2.5 s.

### Context

DEC-0220 item 5 emitted `loop_interval_s` only once 8 gaps existed. Dash measured the cost. On a 300 s
platform the key is missing for 40 minutes after every WeeWX restart. The proxy's memory covers that
only while the proxy itself keeps running, so after a host reboot the dashboard shows "station
offline" for those 40 minutes unless the site has set `data.loop_cadence_s`. Dash also asked that the
quantity be defined as the file's cadence, not the sensor's, and that the producer and the consumer
use the same range.

### Decisions, one per ask

1. Cold start: report from the first gap. Once two writes have happened, `loop_interval_s` is the
   median of the gaps that exist, up to the last 32. The 8-gap floor is dropped. Reasons:
   - A short early estimate is harmless. The consumer's gate never goes below 30 s, and the median
     corrects itself within three gaps. For example, if a driver's first poll comes 1 s after startup
     and the next ones come 300 s apart, the medians run 1, 150.5, 300.
   - A missing value costs the whole wait.
   - We also tell slow-platform adopters to set `data.loop_cadence_s` on a cold host: before the
     second write the key cannot exist, and at 300 s that wait is 5 minutes.
2. The quantity: seconds between consecutive successful writes of `loop-data.txt`.
   - The clock is monotonic and is read after `os.replace` succeeds, so a failed write neither counts
     nor resets anything.
   - The writer writes once per LOOP packet, so for a driver that emits bursts this is the burst
     cadence, not any one sensor's. AcuRite's two alternating field sets come out at 18 s; Tempest's
     3 s `rapid_wind` packets come out at 3 s beside its 60 s observations.
   - Liveness is about the file, so this is the right number. INTERFACES section 1 states it in those
     words.
3. INTERFACES section 1's liveness paragraph moves to "within `max(30, 3 × loop_interval_s)` s"
   and cites dash DEC-0404. It lands with the 1.1.0 build (DEC-0220 step 7), not now.
   - The paragraph also says what the consumer does when the key is absent: a 1.0.x writer, or before
     the second write. It falls back to the proxy's memory, then the site's `data.loop_cadence_s`,
     then 30 s.
   - For our own station the gate is unchanged: a 2.5 s cadence gives `max(30, 7.5)` = 30 s.
4. Range: omit outside [1, 3600], never clamp.
   - The value is rounded to one decimal first, and the range is checked on the rounded value, so the
     writer emits exactly what the consumer will accept.
   - A clamped value would state a cadence the station does not have. Omitting it lets the consumer
     fall back the way it already does for a missing key.
   - The edges really are edge cases. A median under 1 s would gate at 30 s anyway, and a loop slower
     than an hour is not a live feed.
   - One DEBUG line the first time the value leaves the range.

### Test changes (DEC-0220's tests section, test 5)

The test injects a clock. It asserts:
- the key is absent after one write and present after the second;
- the medians follow the sequence 1, 150.5, 300 for gaps of 1, 300, 300;
- the key is absent for a 0.94 s median (rounds to 0.9) and for a 3600.06 s median (rounds to 3600.1),
  and present at exactly 1.0 and at 3600.0;
- a failed write, simulated by making `os.replace` raise, adds no gap.

The presence assertions are what keep an emit-nothing bug from passing.

### Consequences

- No change to DEC-0220's contract version. `loop_json_writer/1.1.0` still brings `loop_interval_s`
  in as a new optional key.
- Dash needs nothing more. Its range check, its fallbacks and its 30 s floor already match this.


## DEC-0222 — Image tags follow SemVer against the data contract; the base OS is recorded, not versioned (S169)

Date: 2026-10-26 (S169, Sonnet 5.5). Status: accepted; the owner approved it as drafted, in chat. Docs only: no
code, Dockerfile or tag changes. Prompted by the owner's question after the v2.0.21 release: the
numbering had become hard to explain.

### Context

The image major number tracked the base OS and Python generation: v1 was Ubuntu 22 (`v1.0-ubuntu22`),
v2 began on Ubuntu 26, Python 3.14 and WeeWX 5.5 (`v2.0-ubuntu26`). Everything since has been a patch
number, v2.0.1 to v2.0.21, whatever it changed. That hides the things a consumer pins a tag for:
v2.0.20 changed what `pressure` means, and v2.0.21 changed the Go decoder and the rain logic, and
both read as a one-digit step. A future OS or Python move would also force a v3 with no change to
the data. The repo and Docker Hub names (`weewx-rtldavis`) cannot be changed without breaking every
link and pull command, and the `+ws` suffix on the driver and the uploader already marks the fork.

Four version numbers exist and move independently: the image tag, the driver (`0.20+ws.N`, upstream's
0.20 plus this project's patch level), the data contract (`loop_json_writer/<version>`, already
SemVer since DEC-0211) and the extension release tags (`loopjson-vX`, `influx-v0.20+ws.N`).

### Decision

1. **Keep both names.** No rename of the repo, the Hub repository or the driver. The project is
   "weewx-rtldavis, the WeatheredScientist fork"; a brand, if one is wanted, waits for a major
   boundary and a reason.
2. **The image tag is SemVer against what consumers read** (the loop-JSON contract, the InfluxDB
   line-protocol schema, the archive's column meanings, and the documented run and mount layout):
   - **major**: a breaking change to any of those;
   - **minor**: a consumer gains something (a new key, field or option) or the meaning of an existing
     value changes (v2.0.20's `pressure` would have been a minor);
   - **patch**: everything else, including driver and decoder fixes that leave the contract alone.
3. **The base OS, Python and WeeWX versions are recorded in each release's notes, and in the README,
   and no longer set the major.** The `-ubuntuNN` aliases (`v1.0-ubuntu22`, `v2.0-ubuntu26`) stay as
   history; new releases need none.
4. **v2.1.0 is the first release under this rule, whatever it carries**, so the switch is visible in
   the tag. Content decides after that. #473 (contract 1.1.0) is a minor on its own.
5. **The past is not renumbered.** No tag is moved, deleted or reissued. v2.0.1 to v2.0.21 mean what
   they meant; the README says so in one line.
6. **The other three numbers keep their rules**: the driver's `0.20+ws.N` rises with every driver
   behavior change; the contract is SemVer (DEC-0211); extensions release on their own tags. The
   README shows the four in one table.

### Alternatives considered

- **Keep major = OS.** Honest about the base image, but it turns an OS bump into a v3 that says
  nothing about the data, and leaves patch numbers carrying everything.
- **CalVer.** Dates say when, not what; consumers pin by contract, not by month.
- **Rename the fork.** Breaks the Hub repository and every pull command; the `ws` suffix already
  does the job.
- **An OCI label for the base image** (`org.opencontainers.image.base.name`). Cheap, but a Dockerfile
  change. Left for a later release; the notes carry the fact in the meantime.

### Consequences

- README "Versions" is rewritten (the table and the rule above). CONSTANTS and BOOT need no change.
- A release's notes gain one line naming the base OS, Python and WeeWX.
- The release checklist asks one question the old numbering never did: did a consumer-visible thing
  change? If yes, the tag is a minor or a major.

## DEC-0223 — The burst gate keys on sample-stream position: a frame inside one packet's airtime of the last accepted one is the same burst (S173)

Date: 2026-10-27 (S173, Opus 5.5). Status: accepted; the owner approved the design as proposed, in
chat. Build: `patch/rtldavis-burstgate.patch`, not deployed. ROADMAP P1.9 step 2 (#459), sized by
step 1's counters (#458, DEC-0216).

### Context

DEC-0033/0035: the demodulator sometimes decodes one RF burst twice. An identical second copy is
dropped by DEC-0135's duplicate filter; a corrupted one differs, so it passes that filter, and about
1 in 65,536 also passes CRC and reaches the driver as a plausible-looking wrong reading. #459
proposed a content-agnostic gate keyed on the receiver's hop slot, with a window of tens of
milliseconds.

**Baseline (#458, v2.0.21, 2026-10-26 18:20 to 2026-10-27 15:01 ET, 1,241 minutes).** 315,845 CRC
failures (4.24/s, spread over every channel: noise, about ten times the real packet rate). 32,988
within 100 ms of an accepted frame; noise coincidence alone predicts about 24,600 (23.4 packets/min
× 0.2 s × 4.24/s). The excess, about 9,700/day, is the corrupted-copy population; at 1 in 65,536 that
is roughly one CRC-valid phantom a week (an estimate, not a count). Identical copies: about 680/day
(DEC-0035 counted 730). Two reading notes on DEC-0216's lines: one minute in three logs 0 and the
next about 500, because Go's 60 s summary and the driver's archive period alias; and a failure in the
block after an accept is attributed to the post-hop slot.

**Mechanism, from the pinned source.** The demodulator works in 512-sample blocks (1.9 ms at
268,800 samples/s). `Search` finds the 16-symbol preamble at every sample offset where it quantizes
cleanly, about ten neighbors around the true start, and `Slice` decodes one candidate per offset
whose start lies at or before sample 512 of the buffer. When that run of offsets crosses the
boundary, the next block decodes the same burst again from the remaining offsets. In wall time the
copies are one block apart (the 2 ms of DEC-0035); in the sample stream they are 1 to 13 samples
apart. Offsets at the ends of the run sample near symbol edges and pick up bit errors, inside one
block too (LloydR's 262 µs pair). The straddle rate checks: 680 of about 33,700 packets a day is 2%,
about ten offsets in 512.

### Decision

1. **Key on sample-stream position.** Each frame's position is the block count times 512 plus its
   offset in the buffer (`burstgate.Pos`). It is the receiver's own count: the frame cannot corrupt
   it, and it is immune to pipe jitter and to retuning. The hop slot is rejected: the receiver hops
   right after an accept, so the copy decoded from the next block is attributed to the new slot.
2. **Window: one packet's airtime, preamble plus packet, 1,344 samples (5 ms).** A frame that starts
   while the accepted one is still on the air cannot be a separate transmission received cleanly.
   Copies sit 1 to 13 samples away; the next transmission from the same ISS is at least 2.5625 s
   (688,800 samples) away. The window is derived from the packet config at startup and logged.
3. **Across blocks, the first copy wins.** It has already been accepted and hopped on. A later frame
   inside the window is dropped without a hop and logged `burst copy: <hex> (+N smp)`.
4. **Inside one block, a conflict drops both.** `Parse` already removes byte-identical frames within
   a block, so two CRC-valid frames inside the window in one block are distinct, and search order
   says nothing about which is clean. Both are dropped and logged `burst conflict: <hex> (+N smp)`.
   Cost: about one missed packet a week, booked as a miss by the existing timer.
5. **DEC-0135's duplicate filter is unchanged and runs first,** so `duplicate frames this period`
   keeps its meaning. Its log line gains `(+N smp)`, and the driver reports the largest gap per
   period, so a day of identical copies (about 680) checks the window against real data.
6. **Only accepted frames move the reference,** the duplicate filter's no-ratchet rule.
7. **Code shape follows DEC-0216:** an own package (`burstgate/`), a sibling patch applied after
   crcstats, a static audit of every line the patch adds to or removes from `main.go`, the gate
   against tests, and a replay through the real `Demodulate`/`Parse`.
8. **Driver:** counts `burst copy:` and `burst conflict:` lines per archive period at INFO, logs each
   one's bytes (they are rare, and their contents show which copy was corrupt), and reports the
   largest duplicate gap.

### Alternatives considered

- **Hop-slot key (#459 as filed).** Misses the cross-block copy, the common case (item 1).
- **Wall-clock window (lheijst/rtldavis#2: 2 s, keyed on the frame's transmitter id).** The id is read
  from the possibly corrupted frame, an unconfigured id indexes past an 8-entry array, and a
  wall-clock window has to absorb pipe jitter (DEC-0035 saw 1.4 to 10 ms, one at 10 to 100 ms). Credit
  stays: it is the prior art for a content-agnostic gate.
- **Hold each frame one block and drop both on any conflict.** Removes the cross-block first-wins
  residue at the cost of a 2 ms hop delay and a larger change. Deferred.
- **Majority vote inside `dsp.Slice`** (the clean bytes come from the middle offsets). Better
  discrimination, more invasive. Deferred until the `burst copy` logs show first-wins keeping
  corrupt copies.

### Consequences

- The Python filters stay as the backstop (#459).
- A station with more than one transmitter could lose a real packet if two transmitters' packets
  start within 5 ms on the same tuned channel; such packets collide in the air anyway, and the loss is
  recovered next cycle. This station has one.
- #459's first done-criterion is restated: CRC-failing copies were already dropped, so the gate acts
  only on the rare CRC-valid differing copy. The live proof is the duplicate-gap distribution plus
  occasional `burst copy` lines; the decisive proof is the replay test.
- Image change: rides the next release (a patch under DEC-0222, or v2.1.0 if it travels with #481).

### Verification (S173, built, not deployed)

- **Replay through the real `Demodulate` and `Parse`** (`tests/go/burst_replay_test.go`): a
  synthetic burst at each of 512 start offsets decodes every time; 14 offsets (2.7%) decode from two
  consecutive blocks, against the live 2%, and the largest gap between the two positions is 8 samples
  (window 1,344). The gate, applied in main.go's order, keeps exactly one frame per burst at every
  offset; a second burst 2.5625 s later passes, also when its payload is unchanged; a planted
  CRC-valid corrupted copy in the next block is dropped, and with the window at 0 (positive control)
  it reaches the driver.
- **The gate's rules** (`tests/go/burstgate_test.go`): window edges, no-ratchet, conflicts, and
  position arithmetic across a block boundary. Nine mutations of `burstgate.go` were each caught.
- **Static audit** (`tests/test_burstgate_patch.py`): the patch touches only `main.go` and
  `burstgate/`, removes two lines (the loop header gains an index; the duplicate line gains the gap),
  adds only listed lines with exactly two new `continue`s and no hop or timer lines, and keeps the
  checks in the order the replay mirrors. Positive controls reject added control flow, a removed
  `continue` and a touched third file.
- **Driver** (`tests/test_burst_gate_counter.py`): strict parse, per-period summary and reset, the
  real line scan; five mutations caught (the first run let a loosened regex survive; two negative
  cases were added).
- The patched program builds against librtlsdr locally; the image build is CI's.
- **Not done:** nothing ran against a dongle. The live check after the next release is the
  `largest duplicate gap` line (expect single-digit samples) and `rxCheckPercent` unchanged.

## DEC-0224 — Message 9's 10-minute gust is `windGust10`, in m/s, with its unit group registered (S174)

Date: 2026-10-27 (S174, Sonnet 5.5). Status: accepted; the owner approved the design as proposed,
in chat, including the key name and the DEC number. Build: `rtldavis.py`, banner `0.20+ws.8`, not
deployed. Issue #481; dash's proposal is eaglehunt-weather-dashboard#936 section A.1.

### Context

The loop file's `windGust_mph` row is absent on this station: the driver decodes message type 9
(the ISS's 10-minute gust) and only logs it. The archive is unaffected, because WeeWX fills the
archive's `windGust` from the highest loop `windSpeed` of each record.

### Decision

1. **Key `windGust10`, never `windGust`.** The value is a 10-minute maximum, not an instant gust.
   `windGust` has extractor `noop` and feeds the wind max, so putting it there would mislabel it and
   corrupt the archive gust. `windGust10` has extractor `last` and no schema column.
2. **Unit.** The driver emits m/s (`gust_raw` mph times `MPH_TO_MPS`). WeeWX 5.3.1 gives `windGust10`
   no unit group, so `to_US()` would leave it unconverted and weewx-influx2 would name it bare. The
   driver registers `group_speed` for it next to the existing `frequency` registration. Checked
   against real WeeWX: a METRICWX packet with 5.81 m/s converts to 12.997 mph; the key becomes
   `windGust10_mph` by DEC-0220's naming rule.
3. **QC.** `wind_gust_10` gets bounds 0..89.4 m/s (the same spec as wind speed) and no delta, since
   a 10-minute maximum steps legitimately. It is in `FRAME_WEATHER_KEYS`, so a frame condemned by
   another field's bounds proof nulls it (DEC-0054).
4. **Scope kept out.** The `(0, 0)` "no sensor" frame stays silent. `gust_index_raw` has no WeeWX
   field and stays a debug log. The loop writer needs no code change.
5. **Surfacing.** Through DEC-0220's `extra_fields`: prod adds `windGust10` to `[LoopJsonWriter]
   extra_fields` in the mounted config (DEC-0046; a separate layer from the baked driver). No contract
   bump. The dashboard reading it is its own work.

### Consequences

- The archive record also carries `windGust10`, with no schema column. The database ignores it;
  restful services that read the record may gain `windGust10_mph` (InfluxDB included). That is
  checked before release, not assumed.
- Message 9 arrives less often than wind frames, so the loop file shows the value through the
  writer's cache and `ttl_default`, not on every packet.
- Baked driver change (DEC-0031): ships with the next image, which carries #459 too, so v2.1.0.

### Tests

`tests/test_windgust10_481.py`: message 9 decodes to m/s, the no-sensor frame is silent, the sensor
map carries `windGust10` and never `windGust`, the unit group is registered, an impossible gust is
nulled, the spec limit passes, and a condemned frame takes the gust with it. Before the change six
of eight failed on the missing key, not on a stub error.


---

## DEC-0225 — The install path for v2.2.0: the image seeds its own config, first-run station values come from the environment, and a host script plus a two-page quick start replace the six manual steps (S182)

Date: 2026-10-29 (S182, Fable 5.1 by the owner's call, research tier). Status: accepted as a
proposal; the owner approved writing the DEC and the docs in chat. Build: none yet. Each item below
is its own PR; ROADMAP P0.8 phase 6 tracks them. Research and comparison table:
`docs/INSTALL-RESEARCH.md`; the resulting user document: `docs/QUICKSTART.md`.

### Context

DEC-0213 rewrote the public face for a new user, and ops#427 proved its six-step quick start on a
disposable guest. Counted as a user types it, that path is twelve commands plus a hand edit of a
760-line `weewx.conf`, with three failures that are silent or confusing on a fresh host: an empty
USB bus (`not a device node`, #471), the DVB module re-claiming the dongle after a reboot when only
`rmmod` was run, and a crash loop when the config-seeding step was skipped. Four of the commands
exist only to work around the bind mount hiding the baked `weewx.conf`, and three run-line flags
(`HOME=/tmp`, `BIAS_TEE=0`, `TZ`) are image concerns leaked to the user; `BACKLOG.md` already lists
the `BIAS_TEE=1` default as a hazard.

Comparable projects do not ask for any of this. felddy's WeeWX image generates `weewx.conf` into
the mount on first run and documents compose only; the sdr-enthusiasts RTL-SDR images ship a host
script for the kernel-module work and document the blacklist in a reboot-proof shape; Debian's
`rtl-sdr` package installs the udev rule and blacklist itself; linuxserver images seed defaults into
an empty config mount and never overwrite. The hardware side is already right: the baked defaults
(US band, ISS channel 1, 0.01 in bucket) match a Davis transmitter's factory DIP setting, so a US
user with an untouched ISS has nothing to change under `[Rtldavis]`.

### Decision

1. **The entrypoint seeds the config when the mount holds no `weewx.conf`.** The Dockerfile bakes
   the pristine `/opt/weewx-data` a second time at `/opt/weewx-dist/`; on start, a missing
   `/opt/weewx-data/weewx.conf` is copied from there and one log line says so. An existing tree is
   never touched. The example unit's `ExecStartPre` config test becomes unnecessary and is dropped.
2. **First-run station values come from the environment, read once.** At seed time only:
   `WEEWX_LOCATION`, `WEEWX_LATITUDE`, `WEEWX_LONGITUDE`, `WEEWX_ALTITUDE` (`"120,foot"`) and
   `WEEWX_UNITS` through `weectl station reconfigure --no-prompt` (documented WeeWX 5.1 flags;
   unset values keep the defaults), and `RTLDAVIS_BAND` (`US`/`EU`/`NZ`), `RTLDAVIS_ISS_CHANNEL`
   and `RTLDAVIS_RAIN_BUCKET` by a guarded edit of `[Rtldavis]`. Afterward `weewx.conf` is the only
   truth; the applied values are logged, so DEC-0046's "which layer wins" has a one-line answer.
   `WEEWX_DRIVER=simulator` at seed time runs WeeWX's Simulator with the same uploaders, writer and
   log layout, so the stack can be tried before the radio arrives.
3. **`scripts/host-setup.sh`, attached to each release with its sha256 in the notes.** Documented
   as download, read, run; never `curl | sh`. Debian, Ubuntu and Raspberry Pi OS; anything else gets
   the two manual steps in `docs/DEPLOY.md`. Idempotent, with `--dry-run`. It checks `lsusb` for an
   RTL2832U and stops with a plain message if none; writes the blacklist in the reboot-proof shape
   (`blacklist` plus `install … /bin/false` for `dvb_usb_rtl28xxu`, `rtl2832`, `rtl2830`,
   `rtl2832_sdr`), unloads them and runs `update-initramfs -u` where present; writes the udev rule
   for the invoking user's primary group (or `--user weewx` for the systemd path) and asks for a
   re-plug; creates `weewx-data/` and `logs/` beside the compose file; offers Docker via Docker's own
   installer after a y/n; writes `TZ`, uid and gid into `.env`.
4. **Compose plus `.env` is the documented path.** `docker-compose.yml` keeps DEC-0213's hardened
   shape and reads every user value from `.env` (`.env.example` tracked). `docker run`, the systemd
   unit and Synology stay in `docs/DEPLOY.md`.
5. **The image answers "is it working" itself.** A one-line startup summary after the driver
   banner (band, channel, bucket, gain, config and log paths); a `HEALTHCHECK` on the age of the
   loop file or log, informational only (restart-on-unhealthy touches the freeze blocker,
   DEC-0068/0094, and is a separate DEC); and `docker compose run --rm weewx doctor`, which runs
   `rtl_test -t` briefly, checks the kernel driver and the device node's permissions for the current
   uid, prints band and channel from the config, and exits non-zero naming the matching
   troubleshooting row. The entrypoint dispatches on its first argument (`doctor`, `weectl …`,
   default `weewxd`).
6. **Image defaults stop leaking into the run line:** `ENV HOME=/tmp` in the Dockerfile (DEC-0147's
   reason applies to every non-root user); `BIAS_TEE` defaults to `0`, with a release note and a
   startup log line; an unset `TZ` is logged as UTC with the daily-rain consequence spelled out.
7. **Docs: `docs/QUICKSTART.md` is the install document**, under three pages and 900 words: what
   you need, four steps, no hardware yet, a five-row troubleshooting table, what next, and one
   paragraph for the non-Davis reader. README keeps the overview and the four-line summary (it is
   the Docker Hub overview) and links to it. `docs/DEPLOY.md` is the service and hardening document.
   Until items 1 to 6 ship, the quick start carries a header saying so and tags each dependent line.
8. **Versioning (DEC-0222):** items 1, 2, 5 and 6 add behavior and change no data contract; together
   they are the minor release v2.2.0, never a patch. Items 3, 4 and 7 are repo files and land first.
9. **Scope line for the non-Davis reader.** The image decodes Davis only. A non-Davis WeeWX user is
   served by the two extensions (loop JSON, InfluxDB 2) on any driver; a non-Davis radio user is
   sent to `weewx-sdr` with `rtl_433` in one sentence. Nothing here adds a second driver to the
   image; that would be its own decision.

### Alternatives considered

- **Keep `docker create` + `docker cp` seeding.** Proven, but four commands for a workaround no
  comparable image needs, and the step whose omission crash-loops.
- **A named Docker volume instead of a bind mount** (Docker copies image content into an empty named
  volume once). Hides `weewx.conf` and the archive from the user and breaks the documented mount
  layout, a major bump under DEC-0222. Rejected.
- **Env vars applied on every start** (the linuxserver `PUID`/`TZ` model, extended to station
  values). Two sources of truth for the same file, the drift DEC-0046 exists to prevent. Seed-time
  only.
- **`apt install rtl-sdr` plus `plugdev` instead of a host script.** Kept as the fallback the script
  prints on an unsupported distro; not primary, because the package's rule grants `plugdev` and the
  container user is not in it without `--group-add`, and because the script also does the dongle
  check, the folders, `.env` and Docker.
- **`curl | sh`.** Rejected on the usual grounds; the docs say download, read, run, with the release
  URL pinned and the sha256 in the notes.
- **A Raspberry Pi image, a Home Assistant add-on, a GHCR mirror.** Noted in
  `docs/INSTALL-RESEARCH.md` §3.I as later work; the add-on has the highest reach and is a separate
  repository.

### Consequences

- Target after items 3 and 4: four commands and no file edit before the first LOOP packet for a US
  station on factory DIP switches, down from twelve plus an edit.
- Acceptance: a stock 64-bit Raspberry Pi OS plus `docs/QUICKSTART.md`, timed, by someone who has
  not read the repository. ops#439's guest proves everything but RF; the first LOOP needs the
  owner's hardware or an adopter.
- `entrypoint.sh` grows from 17 lines to perhaps 60, in bash, commented; no rewrite (DEC-0014).
- Three questions stay the owner's: whether v2.2.0 ships items 1, 2, 5 and 6 together or 1 and 6
  first; whether `host-setup.sh` belongs in this repository (recommended: yes, under `scripts/`);
  and whether the `HEALTHCHECK` ever restarts (recommended: not in the first cut).

## DEC-0226 — Upstream-derived files carry the license upstream granted: GPL-3.0-only for influx and OgoXe, NOASSERTION for wcloud (S181)

Date: 2026-10-29 (S181, Sonnet 5.5). Status: accepted; the owner chose to draft both the retag and
the upstream request. Closes audit 28 of `docs/CODE_REVIEW_S145.md`. Not legal advice.

### Context

PR #501 (S178) put `SPDX-License-Identifier: GPL-3.0-or-later` on every file that lacked a tag,
including three files vendored from other projects. Audit 28 flagged those three: a downstream tag
cannot claim a permission the licensor did not give, and "or any later version" is a separate grant
that has to be stated.

### What upstream says (read from the live repos, 2026-10-29)

| File | Upstream | License evidence |
|---|---|---|
| `influx.py` | `david-lutz/weewx-influx2` from `matthewwall/weewx-influx` | Header: "Distributed under the terms of the GNU Public License (GPLv3)". The `license` file is the plain GPLv3 text; its two "any later version" hits are the standard appendix boilerplate, not a grant by the author. GitHub detects `GPL-3.0`. |
| `ogoxeUploader.py` | `smeisens/weewx-wundergroundlike`, derived from Tom Keffer's WeeWX 5.2 `restx.py` | A plain GPLv3 `LICENSE.txt`; the file points to it and says nothing about later versions. |
| `wcloud.py` | `matthewwall/weewx-wcloud` | No license file, no license wording in `wcloud.py`, `readme.txt` or `install.py`; GitHub detects none. Only "Copyright 2014 Matthew Wall" and a `$Id` line naming tkeffer. No license issue exists. |

### Decision

1. `influx.py` and `ogoxeUploader.py`: `GPL-3.0-only`. Each file's modification notice gets a dated
   line saying why. `extensions/influx/README.md`'s license paragraph, which said "GPL-3.0-or-later,
   the same as upstream", is corrected.
2. `wcloud.py`: `NOASSERTION`, with a header note. No license is granted that we can repeat, and
   guessing GPLv3 from the `$Id` line would be a guess. The code stays vendored and unmodified.
3. A polite request to the author to add a license is drafted in `docs/upstream/` (gitignored) and
   not posted without the owner's go.
4. Files this project wrote stay `GPL-3.0-or-later`. A derived file may be distributed under GPLv3,
   which this repo's `LICENSE` already is, so nothing here changes how the repo as a whole is licensed.

### Consequences

- The Hub image and the `influx` extension zip carry the same files with a changed comment only; no
  version moves and no behavior changes.
- If the wcloud author answers with GPLv3 (or later), the tag changes to match and the header note
  goes. If there is no answer, the file stays as is; removing the uploader is the owner's call
  and is not proposed.

## DEC-0227 — v2.2.0 builds DEC-0225's items A, B and G with configobj, validates before it writes, and absorbs v2.1.1 (S184)

Date: 2026-10-31 (S184, Sonnet 5.5). Status: accepted and shipped; the owner approved the build and
the deploy in chat. Applies DEC-0225 (the install path), DEC-0222 (SemVer) and DEC-0014 (no rewrite).

### Decision

1. **First-run seeding uses `configobj`, not `weectl station reconfigure`.** `seed_config.py` edits
   the copied starter file with `configobj`, which keeps every comment. `weectl` rewrites the whole
   file, leaves a timestamped backup beside it and resets the mode to 0644. The seeded file is 0600.
2. **Validate first, then write.** Latitude, longitude, altitude (`N,foot|meter`), band (US, EU, NZ),
   ISS channel (1 to 8) and rain bucket (0 or 1) are all checked before the first byte lands, and
   every error is reported at once. A bad value stops the start and leaves the mount empty, so the
   next start is a clean first run. An existing config makes the whole helper a no-op.
3. **The image ships its own starter tree** at `/opt/weewx-dist`, copied from the build, so the
   seed never depends on what an old mount hides. `HOME=/tmp` is an image default (DEC-0147's
   non-root rule), and `BIAS_TEE` defaults to 0, the safe state. Prod sets `BIAS_TEE` explicitly, so
   it is unaffected.
4. **The startup summary line lives in the driver** (`rtldavis: US band, ISS channel 5, rain bucket
   0, cmd ...`), one line from `__init__`, because the driver is the only place that knows the values
   it actually resolved. The entrypoint warns separately when `TZ` is unset.
5. **One release.** v2.1.1's baked changes (#506, #507, #509) ride in v2.2.0, banner `0.20+ws.9`, so
   there is no v2.1.1. Items C and D (the host script and compose) were already in the repository
   (PR #519). E (`doctor`, `HEALTHCHECK`) and F (the simulator profile) are later releases, and
   `docs/QUICKSTART.md` says so.

### Consequences

- Deployed to prod 2026-10-31 10:51:42 ET (image `0a790696…`, index digest equal to Hub's
  `:v2.2.0-amd64`). The first record after the restart was 10:54:00 ET, no errors. Rollback:
  `:v2.1.0-prod-pre-v2.2.0` on marvin, then `:v2.1.0-predeploy`.
- CI's image build and smoke step now prove the seed path (empty mount, second start, bad band).
- The acceptance test in DEC-0225 (a stock Pi OS and the quick start, timed, by someone who has not
  read the repo) is still open.
- Not checked here: other vendored files with an SPDX tag (`weewx.conf.example` is Keffer-derived).
  Audit 28 named three files, and these are the three.

## DEC-0228 — `doctor`, an informational `HEALTHCHECK` on `weewx.log`, and an entrypoint that dispatches its first argument (S185a)

Date: 2026-10-31 (S185a, Opus 5.5, a child session of S185). Status: accepted; the owner approved
the design in chat with the S185 coordinator. Builds DEC-0225 item 5 (proposal E in
`docs/INSTALL-RESEARCH.md`), except the startup summary line, which DEC-0227 already put in the
driver. Applies DEC-0014 (no rewrite) and DEC-0222 (a minor release, v2.3.0). Ships in the next
release; nothing here is deployed.

### Context

DEC-0225 promised three answers to "is it working": the summary line (built in v2.2.0), a
`doctor` command and a health check. `docs/QUICKSTART.md` was written ahead with both. Until now
the image had `CMD ["/entrypoint.sh"]` and no `ENTRYPOINT`, so any argument replaced the station
outright, which `scripts/smoke_image.sh` relies on (`docker run <image> uname -m`). Prod runs the
image under systemd with `--user 996:986 --cap-drop ALL` and no command argument.

### Decision

1. `ENTRYPOINT ["/entrypoint.sh"]` with `CMD ["weewxd"]`, and the entrypoint dispatches on its
   first argument (the felddy pattern): no argument or `weewxd` runs the existing start path,
   unchanged (seed, TZ warning, bias tee, `exec weewxd`); `doctor` execs `/opt/doctor.py` with the
   venv python; `weectl …` execs the venv's `weectl` with the rest of the arguments; anything else
   is `exec "$@"`. The passthrough keeps every existing `docker run <image> <command>` working,
   including the smoke script's, and `weewx_monitor.py`'s recreate line (built from the container's
   `Cmd`) still reproduces the station: `weewxd` for a new image, and `/entrypoint.sh` passes
   through to a second, argument-less run of the default path.
2. `HEALTHCHECK` on `/var/log/weewx/weewx.log` modified in the last 600 s (two archive
   intervals; weewxd logs every archive record), every 60 s, 10 s timeout, 300 s start period,
   3 retries. A missing log is unhealthy. The log, not `loop-data.txt`: the baked config installs no
   loop writer, so a fresh install has no feed file. The check is one `os.stat` in the venv python,
   which needs no capability and runs as the container's user. Informational only: Docker never
   acts on the status, and nothing in this repository restarts on it. Restarting a stale station is
   the cheapest stall remedy the project has never had in-container, but it touches the freeze
   blocker (DEC-0068/0094) and stays a later DEC (DEC-0225's open question 3, answered
   "informational first").
3. `doctor` is a Python script in the venv (`doctor.py`, COPY'd to `/opt/doctor.py`), not shell,
   so every probe takes its root (`/sys`, `/dev`) or its runner as an argument and
   `tests/test_doctor.py` drives each failure from a temporary tree and a fake `rtl_test`. It runs as
   the current uid and stops at the first failure.
4. The exit-code contract, each with a one-line verdict naming the row of the QUICKSTART
   troubleshooting table (a test keeps the names in the table):

   | Exit | Meaning | Row |
   |---|---|---|
   | 0 | dongle, driver, node and tuner fine; prints band, channel, bucket, gain and the config path (or "not seeded yet") | none |
   | 10 | no RTL2832U (`0bda:2838`/`2832`) in `/sys/bus/usb/devices`, or its `/dev/bus/usb/BBB/DDD` node is not in the container | `not a device node` |
   | 11 | interface 0's driver is a DVB/`rtl28` kernel driver | `usb_claim_interface error -6` |
   | 12 | the node is not readable and writable by the current uid (prints uid, owner, mode, the udev hint) | `Permission denied` |
   | 13 | `timeout 3 rtl_test -t` printed no `Found … tuner` line; a claim error is reported as another program holding the dongle | no `LOOP` after ten minutes |
   | 14 | `weewx.conf` exists but cannot be read or parsed | none (the verdict gives the `chown`) |

   `rtl_test -t` exits on its own for an R820T (`No E4000 tuner found, aborting`), so its exit code
   is ignored and the tuner line decides. sysfs is not namespaced, so a dongle on the host but no
   `--device` shows up as a missing node and gets exit 10 with the `--device` hint, not a
   permission error.

### Alternatives considered

- Keep `CMD ["/entrypoint.sh"]` and add the dispatch there. Any argument would still replace
  the entrypoint, so `docker run <image> doctor` would try to exec a binary called `doctor`.
- A dispatch that only knows `doctor`, `weectl` and `weewxd`, rejecting the rest. Breaks the
  smoke script and every operator habit of `docker run <image> <command>`.
- Health on `loop-data.txt`. Prod has it, a fresh install does not; the check would mark every
  new install unhealthy forever.
- A 300 s window (DEC-0225's first figure). One archive interval: a single late record (S144
  saw one land four minutes late during a freeze) would flap the status.
- `doctor` in bash. Shorter, but the probes could not be tested without a dongle.

### Consequences

- The default start path is byte-for-byte the previous `entrypoint.sh` below the new `case` block,
  and prod's unit passes no argument, so the station starts exactly as before. Prod gains a health
  status in `docker ps` on the next deploy, and a 60-second `os.stat` process; nothing acts on it.
- `scripts/smoke_image.sh` proves the dispatch on amd64 and arm64: `doctor` without a dongle exits
  10 and names the row, `uname -m` passes through, `weectl --version` dispatches, and the image
  carries a health check that names `weewx.log`.
- `doctor` cannot run beside a live station: the dongle has one owner, so it reports exit 13 with
  "another program holds it". The quick start says to stop the station first.
- Not decided here: restart-on-unhealthy, and whether `weewx_monitor.py` should read the health
  status.

## DEC-0229 — An arrival-time gate in the Go decoder: a CRC-valid frame more than 100 ms off the transmitter's schedule is noise and does not move the hop clock (S188)

Date: 2026-11-03 (S188, Fable 5.1). Status: accepted by the owner, built S189 (see "Build
notes"), deployed 2026-11-04 18:36:38 ET as v2.4.0 (S190). The owner asked for the draft after reading the S188 measurement on #536.
`patch/rtldavis-timegate.patch` after the burst gate (DEC-0223), a fourth incremental patch under
DEC-0014. Reopens ROADMAP P1.9 with a
fourth step; moves the P0 freeze lead (DEC-0203's "corrupt frame, then silence") from lead to
measured mechanism for the short gaps.

### Context

Upstream `main.go` accepts any frame that passes the CRC, is not a duplicate (DEC-0135) or a burst
copy (DEC-0223), and carries an active transmitter ID. Acceptance sets that transmitter's last-visit
time to the frame's arrival time, resets its missed counter, and hops at once. There is no
arrival-time check. The driver's bounds, delta and message-type proofs (DEC-0029, DEC-0054,
DEC-0203) run afterward in Python, and nothing flows back to the decoder. On a miss the decoder
assumes the packet was on schedule and advances one period (2.8125 s for ID 4). After 51
consecutive misses (`-maxmissed`, 143 s) it re-initializes: parks on one channel and waits up to 53
periods (149 s) for the station to come around.

So a noise decode that passes the CRC by chance (about 1 in 65,536 of some 250 failures a minute)
re-anchors the hop clock to a random phase. The decoder hops blind for 143 s, then parks for 0 to
149 s. Expected loss about 3.5 min, range 2.5 to 5.

S188 measured this from 30 days of prod logs (2026-10-04 to 11-02), no prod change:

- The driver logged 15 distinct garbage frames (7 wind-delta rejects, 3 wind-bounds rejects, 5
  message-type proofs). 12 were followed within seconds by a 2 to 5 min loss of the station:
  archive records missing, the driver's minute counters silent, `weewx_monitor` at 0/21 windows.
  The 3 that were not (36 mph, a rain counter 92 to 28, 20.6 mph) had their next frame arrive on
  schedule 3 to 20 s later: real transmissions with a bit error, not noise decodes. ERR-0012 (an
  accepted 30 mph frame) also lost nothing.
- 23 archive-gap events of one minute or more in the window: 6 restarts, 1 outage (10-22, 62 min),
  the 12 above (40 records missing), and 4 with no driver line at all (10 records missing),
  consistent with a noise decode whose payload passed the filters. Non-restart gaps cover about 60
  of 43,200 minutes, so 12 of 15 by coincidence is excluded.
- The 10-31 02:32:03 case is the cleanest: a message-type reject (0xB), then 4 min 14 s of silence.
- Timing precision: the S115 standalone capture (15 min, ID 4, before any patch) has 139
  consecutive accepted pairs spaced 2.81126 to 2.81346 s, standard deviation 0.95 ms, at log-call
  time. The decoder's receive window is 300 ms.
- Side finding: the crcstats slot label (DEC-0216) is the hop-sequence index, and the re-init branch
  never resets it, so the park interval is booked under the last blind-hop slot (slot 14 for 348
  failures at 10-31 02:36). Only program starts show as slot 0.

DEC-0083's freeze population (median 240 s, min 180 s) sits inside this mechanism's duration band.
That does not make every freeze this; the 10-22 outage and the longer DEC-0083 tail are not.

### Decision

1. In the decoder's frame loop, once a transmitter is synced (`initTransmitrs` false), compute
   `offset = arrival - chNextVisits[ch]`. If `|offset|` exceeds the tolerance, drop the frame: no
   re-anchor, no hop, no reset of the missed counter, not written to stdout, so the driver never
   sees it. Log `offschedule packet: <hex> (<offset> ms)` and count it in the `crc_stats` line as
   `offsched=N`, so the minute counters and the driver's summary line carry it for free.
2. Tolerance 100 ms, flag `-tolerance` (ms). A random-phase frame passes a 100 ms gate 7% of the
   time (200 of 2812 ms); the driver's payload filters stay as the second net for those. The gate
   is 100 sigma wide against the measured 0.95 ms spread and a third of the receive window, so a
   real frame that the decoder can hear at all is inside it.
3. Drop, rather than accept without anchoring: the station cannot transmit off schedule, so an
   off-schedule frame is not a transmission, whatever its payload says.
4. Init and re-init unchanged: the first accepted frame anchors, as today. The re-init branch also
   resets the crcstats slot label (the side finding), one line.
5. Lives in Go, beside the burst gate, because the schedule is the decoder's and the driver has no
   timestamps to work from. `tests/go/` gets a replay with a synthetic off-schedule frame.

### Alternatives considered

- Tighten the driver's payload filters: trades the few garbage frames that pass for rejecting real
  squall onsets, and does nothing for the station loss, which happens in the decoder before the
  driver sees the frame (the issue's own point).
- Accept the frame but do not let it move the hop clock: keeps a known-noise frame flowing to the
  driver for the payload filters to catch, for no gain; rejected by item 3.
- A `windGust10` cross-check in the driver: catches ERR-0012's class (on-schedule bit errors), which
  this gate cannot, and misses the station loss, which this gate fixes. Complementary, a separate
  item, not folded in here.
- Raise `-maxmissed` or shorten the re-init wait: shortens the loss without preventing it.

### Consequences

- About 40 archive records a month recovered, plus some of the 10 in the silent gaps; the
  corrupt-frame-then-silence shape should stop appearing. The driver's `rejecting implausible` and
  message-type lines should drop to the on-schedule bit-error cases only.
- No effect on acquisition or re-acquisition: the gate is inactive until synced.
- The Parse-side frequency-correction write happens before this gate and will still take a noise
  decode's `freqError` for that channel. Left as is; the correction list is averaged and the next
  real frame on that channel overwrites it. Noted, not fixed here.
- A fourth patch to carry against the pinned upstream tarball (DEC-0014's cost); the continuation
  (weewx-packages, now a Python receiver) has a different guard and would need its own version.

### Verification (planned)

- Build: `tests/go/` replay, the existing differential `Parse` probe unchanged.
- Prod, after a release: run the S188 correlation (archive-record gaps against driver rejections,
  to be committed as `ops/garbage_gap_corr.py`) over the following 30 days; expect zero
  garbage-then-gap events and the `offsched` counter to show a few a day. *(S189: under one a day
  is the right figure; see Build notes.)*

### Build notes (S189, Opus 5.5)

Built as decided, with these details the draft did not settle:

- **The offset folds to the nearest slot of the schedule through `chLastVisits[ch]`, not
  `arrival - chNextVisits[ch]`.** `chNextVisits` is recomputed for every transmitter at each hop as
  the first slot after `curTime`, so with two or more transmitters a frame can arrive just after
  another transmitter's hop rolled its slot a period ahead, and the draft's formula would read it a
  full period off and drop a real frame. On one transmitter the two agree: the pass rate stays 200
  of 2812 ms.
- **`-tolerance 0` turns the gate off,** a `cmd` edit in `weewx.conf` plus a restart, so a bad
  interaction on some install needs no image rollback.
- **`offsched=N` sits before `slots=`** in the `crc_stats` line. The driver's regex takes it as
  optional (a binary without the gate reads as 0), adds `off-schedule frames this period: N` to the
  summary, and logs each drop as `Go time gate dropped a frame:` with its bytes.
- **Expected `offsched` rate: under one a day, not "a few."** The 15 rejected frames and 4 silent
  gaps in S188's 30 days are about 0.6 a day, and undefined IDs are outside the gate.
- **Failure modes the gate adds, all ending in the re-init it exists to avoid, none worse than
  today's loss:** a wall-clock step over 100 ms on the host (arrival is `time.Now()`, so all real
  frames read off until 51 misses re-init; chrony slews, so this needs a manual clock set); a noise
  decode that anchors during init, where a real frame used to re-anchor and rescue it in the rare
  case the channels line up; a host so loaded that frames are handled over 100 ms late, which costs
  those frames only. A sample-position schedule (the burst gate's clock) would remove the first and
  third; it was not used because the 0.95 ms measurement is on the wall clock and the sample stream
  has not been measured across a dongle overrun.
- `tests/go/timegate_replay_test.go` replays through the real `Demodulate` and `Parse`, with the
  gate-off run as its positive control. Sample positions stand in for time there, so the replay
  proves the logic, not the prod spread.

### Deployment notes (S190, Opus 5.5)

v2.4.0, banner `0.20+ws.10`, image `82220200…` from `dev`@`694938f`, restarted 2026-11-04
18:36:38 ET; the first record after it was 18:39:00, 2 records lost to the hop re-acquire. What
proves the gate is armed on prod: the image ID, the binary's `-h` showing `-tolerance` default 100,
and a live `cmd` with no `-tolerance`. Two checks the S189 handoff named cannot pass at prod's
`debug_rtld = 1`: Go's `tolerance=100 ms` startup line is not logged, and the raw `crc_stats` line
never reaches the log. The summary line `off-schedule frames this period: N` does, but a binary
without the gate would also print 0 there, so it proves the driver, not the gate. A
`Go time gate dropped a frame` line is the proof of a drop. The last garbage event before the gate
went in: 11-04 12:53:00 ET, message type 0xF, 3 records.

First live drop: 11-05 05:06:39 ET, `2C74540E5A7A3009`, +725.6 ms, `off-schedule frames this
period: 1`. No archive record was lost and the driver logged no rejection. In the 27 hours to 11-05
22:01 ET that is the only drop, the only archive gap is the deploy's own, and the driver rejected
nothing. One drop is a first result, not the 30-day re-run.

## DEC-0230 — CI fails the Go gate tests instead of skipping them (S194)

Date: 2026-11-08 (S194, Opus 5.5). Status: accepted by the owner in chat ("Yes, build it"), built
S194. Closes #552, item 3 of the S192 cruft audit (`docs/CODE_REVIEW_S192.md`).

### Context

The four Go gates (DEC-0135 dup gate, DEC-0216 CRC counters, DEC-0223 burst gate, DEC-0229 time
gate) are tested by the seven files in `tests/go/`, which `tests/test_crcstats_patch.py`,
`test_burstgate_patch.py` and `test_timegate_patch.py` copy into the pinned, patched upstream tree
and run with `go test`. Their shared helper `_pinned_tree` skips when go or patch is missing or the
pinned source cannot be fetched; the three whole-program builds skip without librtlsdr headers.

#552 read CI's 24 skips as these tests never running in CI. They do run. CI's skips, counted:
4 tests that need a real weewx, 17 campaign tests (DEC-0096 stand-down) and the 3 librtlsdr
builds, 24 in all, matching CI run 42507297563 exactly; a missing go would add the 10 dynamic tests
and give 34 or more. The real gap is narrower: they run only because the GitHub runner image ships
go and patch. If a future image drops go, or the source fetch fails, all four gates' tests skip and
the check stays green, the false-zero shape `docs/GOTCHAS.md` §1 collects.

### Decision

- `skip_or_fail(reason)` in `tests/test_crcstats_patch.py`, used at all five skip sites: it skips
  locally and fails when `REQUIRE_GO_TESTS=1`.
- `ci.yml`'s tests job installs `librtlsdr-dev`, prints `go version`, sets `REQUIRE_GO_TESTS=1`,
  and runs `pytest -q -rs`, so every remaining skip prints with its reason.

Expected CI result: 21 skips (4 + 17), all named; the 3 whole-program builds now run.

### Alternatives

- A Dockerfile test stage running `go test` in the patched tree: rejected. The image workflow
  already compiles the patched decoder on every PR for both arches, the Python harness carries the
  static audits a Go-only stage would lose, and a test stage would slow every prod build on marvin.
- `actions/setup-go` with a pinned version: not needed for the failure this guards (absence), and
  the image builds with Debian's `golang` package, so a pin would test a different compiler anyway.

### Verification (S194, local)

Positive control: with go hidden from `PATH` and `REQUIRE_GO_TESTS=1`, the three files give
10 failed, 10 passed, each failure naming its cause ("go/patch not installed", "librtlsdr
development files not installed"). Without the flag: 10 passed, 10 skipped, as before. With go
present and the flag: 20 passed, 0 skipped.

## DEC-0231 — `CONSTANTS.md` holds current values; per-release history leaves the tier file (S194b)

**Status:** Accepted · **Date:** 2026-11-08 (S194b, Opus 5.5) · **Amends:** DEC-0063 (what the
`CONSTANTS.md` tier file holds) · **Follows:** DEC-0072, DEC-0105 · **Closes:** #550 (S192 cruft
audit, `docs/CODE_REVIEW_S192.md` item 1)

**Context.** `CONSTANTS.md` is loaded at every session start. The hub's `boot-cap-check.sh` read it
at 36,010 chars (~9,000 tok). OPS-DEC-0237 gives member repos STANDARD §1's ~1,000-token cap, and
the file failed even the hub's own 2,500. Nothing here caught it: `tier-sweep.sh` measures only
`BOOT.md` and `MANIFEST.md`, and no weewx DEC accepted a carry for this file. By section, Release /
rollback held 15,578 chars, Deploy layers 11,463 and Infra 4,751. Two rows, "Prod image" and "Docker
Hub", held about 9.3 KB between them: each release since v2.0.15 had prepended its digests, build
host, cutover and first-record times to the row, and the DEC bodies and `CHANGELOG.md` already held
that history.

**Decision.**

1. A row holds its current value and at most one "before it". A release closeout replaces the value;
   it does not prepend to it. This is the structural fix: like `STATUS.md` before DEC-0063, the file
   grew by ritual, a few hundred bytes per release.
2. Older text lives in the DEC bodies and `CHANGELOG-ARCHIVE.md`. The sections S194b rewrote (the
   header, Infra, Deploy layers with the live-config deviations, Release / rollback, Hardware / site)
   moved there verbatim, under `[S194b]`, headings demoted two levels and nothing else changed. A
   script checked that every non-blank line of the old file is in the new file or in that section.
3. Kept always-load on purpose: the deploy-layer table, the live-config deviations and the rollback
   chain. Each is a fact whose absence turns a change into a silent no-op in prod (DEC-0031,
   DEC-0046, DEC-0070), and an on-demand load would rely on a session recognizing in advance that it
   is doing a recreate or a config edit. Rows about retired NAS-era setup (SSH/SCP, the Docker
   binary, the compat path, missing tools, the NAS row itself) moved out whole. Every reference
   another file makes into `CONSTANTS.md` still resolves: the hardware timeline (`ARCHITECTURE.md`),
   the Release mechanics row, the Docker Hub row's index-digest rule (`join_multiarch.sh`) and the
   `BUILD-EXIT` marker (`ops/nas_build.py`).
4. The file stays self-sufficient for a public reader (DEC-0063's addendum): nothing in it points at
   the private ops repo as a prerequisite.

**Result.** 36,010 → 9,830 chars (~2,460 tok), under the hub's 2,500.

**Carry accepted.** ~2,500 tok against the 1,000-token member cap. Reaching 1,000 would mean moving
the deploy layers or the deviations out of the always-load tier, and those are what the file is for.
The owner chose this over splitting the deviations table into its own on-demand doc, which would
have landed near 8,500 chars (~2,100 tok), still twice the member cap, at the price of a new file
and a `MANIFEST.md` row while MANIFEST is itself past its carry (#554, left open). If the file
creeps back over 10,000 chars, that split is the next step; dropping the table is not.

**Not done.** `MANIFEST.md`'s own diet (#554) and a tier-sweep check that measures `CONSTANTS.md`
(a hub tool, not this repo's).

## DEC-0232 — The ISS's 10-minute gust gets a SQLite archive column, `windGust10` (S198b)

**Status:** Accepted · **Date:** 2026-11-10 (S198b, Opus 5.5, a child session of S198) ·
**Extends:** DEC-0224 · **Applies:** DEC-0031, DEC-0046, DEC-0222 · **Motivated by:** ERR-0012 ·
**Owner's calls (in chat):** new installs get the column through a schema ("Yes, via schema");
the InfluxDB backfill ships as a script the owner runs ("Yes, ship the script").

### Context

DEC-0224 put message 9's 10-minute gust on the loop packet as `windGust10` (m/s, `group_speed`
registered by the driver). It reaches the loop feed (`extra_fields`) and InfluxDB
(`windGust10_mph`, written since 2026-10-28 12:30 ET, because a point carries the in-memory archive
record), but no SQLite column: wview_extended has none, so the archive drops it. On 2026-11-10 S198
told weewx-packages/weewx-rtldavis#15 that comparing each gust with the ISS's own 10-minute gust
flags CRC-valid phantom gusts without discarding data (ERR-0012: 30 mph in a 2 mph breeze while
`windGust10` read 4). The owner asked for a durable archive copy now, so a later cross-check has a
backstop that does not depend on InfluxDB.

### Decision

1. **Schema.** One `REAL` column `windGust10` plus a scalar daily summary `archive_day_windGust10`,
   in the archive's unit system (`group_speed`; mph in a US archive). This is exactly what `weectl
   database add-column windGust10` creates (WeeWX 5.5.2, `DaySummaryManager._add_column`).
2. **Accumulation.** WeeWX's stock `last` extractor, unchanged: the record value is the newest
   10-minute gust in the interval, identical to InfluxDB's `windGust10_mph`, so a backfill is a
   straight copy and prod gets no new live-config deviation. `max` would differ only when two
   message-9 frames land in one interval. The day summary's `max` is the day's highest ISS gust.
3. **New installs.** `rtldavis.py` exports `schema` (wview_extended's lists plus the column) and the
   Dockerfile points the starter config's `[DataBindings]` `schema` at `user.rtldavis.schema`, with
   a build-time assertion. WeeWX reads it only when it creates a database, so no existing archive
   changes. Baked (DEC-0031): ships with the next image, a minor version under DEC-0222 (an added
   column). `weewx.conf.example` names it too.
4. **Prod.** No image and no config change: the running v2.4.0 driver already emits and registers
   the value. The archive file is its own layer; the column goes in with `add-column` through
   `docker exec` as `t-weewx`, then a restart (a running `weewxd` caches its column list at open).
   Owner-run plan: `docs/WINDGUST10-MIGRATION.md` (back up with the existing dump unit, dry run,
   add, restart, verify with `ops/windgust10_check.sql`, optional backfill, `rebuild-daily`).
5. **Backfill.** `ops/backfill_windgust10.py` reads `windGust10_mph` through a read-only Flux
   endpoint and writes SQL that sets only NULL cells at existing rows, requires `usUnits = 1`, and
   runs in one transaction under `.bail on`. It never opens the database itself. The SQLite →
   InfluxDB backfills (`ops/backfill_influx.py`, `backfill_container.py`) map the column to
   `windGust10_mph`, so a future gap repair carries it.
6. **The cross-check stays separate.** Storing the sensor's value does not depend on how a phantom
   is later flagged (read time, a QC field, or the driver); nothing here decides that.

### Consumers (read only, S198b)

- Dashboard (eaglehunt-weather-dashboard DEC-0442's SQLite adapter, design accepted): it lists
  columns with `PRAGMA table_info(archive)` and `eh-fields.js` maps `windGust10_mph` to obs
  `windGust10`, so the column becomes directly answerable. Its proposal §3.2 plans to derive the
  field as a rolling `MAX(windGust)` when no column exists; that derivation would re-admit
  ERR-0012's phantom. To raise through ops once this lands; nothing posted.
- HLF names its 16 columns: unaffected. InfluxDB: unchanged.

### Consequences

- The archive is not yet one of INTERFACES.md's two surfaces; the S197 audit proposes it as the
  third, and this column joins that table when it is written. Additive, so no break.
- Rows before the migration are NULL unless backfilled; a minute without message 9 is NULL, never 0.
- **`user.rtldavis.schema` must stay importable** while any install's config names it: WeeWX
  resolves the schema name each time it opens the database, so removing it would stop those
  installs from starting.
- A non-Davis driver that never emits `windGust10` gets an always-NULL column on a new install of
  this image; a WeeWX install that is not this image is untouched.

### Tests

`tests/test_windgust10_archive.py`: the schema is wview_extended plus the column and its day
summary; the Dockerfile edit and assertion come before the pristine copy `seed_config.py` uses; the
backfill parses the proxy's CSV, refuses NaN, out-of-range and duplicate values, fills only NULL
cells, inserts no row, sets nothing in a metric archive and commits nothing without the column;
the check SQL runs read-only. Against real WeeWX 5.5.2 (a CI step with its own venv,
`REQUIRE_REAL_WEEWX=1`): the image's schema and `add-column` on wview_extended give the same
columns and tables, a US record stores mph with NULL kept NULL, the day row's max and count follow,
and the stock extractor is `last`. Positive control: dropping the day-summary entry from `schema`
fails both the stand-in test and the real-WeeWX test.

## DEC-0233 — `docs/INTERFACES.md` becomes a specification: three surfaces, one contract version, one owner (S199)

**Status:** Accepted (parts 1 to 4 and 8 written S199; parts 5 to 7 are the next `loopjson` minor) ·
**Date:** 2026-11-11 (S199, Opus 5.5) · **Answers:** ROADMAP P3 · **Built from:**
`docs/INTERFACES-AUDIT-S197.md` · **Applies:** PRINCIPLES §1, DEC-0010, DEC-0014, DEC-0222 ·
**Extends:** DEC-0053, DEC-0211, DEC-0220, DEC-0221, DEC-0232 · **Owner's call (in chat):** "Approve,
start PR" on the audit's eight-part proposal.

### Context

The S197 audit asked whether `docs/INTERFACES.md` was enough for a different producer (a non-Davis
WeeWX station, later CumulusMX) to feed the same consumers. It was not: the file recorded this
station's history rather than specifying a contract. Section 2 had no field table (19 of the
bucket's 36 fields were written and documented nowhere, 7 of them driver diagnostics under borrowed
column names); section 1's table had no required or optional column, listed two keys the station
never emits, and left unstated the meanings consumers depend on; the SQLite archive, the only
surface `hyperlocal-forecast` reads, was disowned; the unit rule was wrong for a metric adopter; and
nothing carried a contract version independent of the writer's name.

### Decision

1. **Three surfaces.** The SQLite archive is §3, scoped to what a consumer may rely on: the columns
   consumers read (HLF's 16 plus `windGust10`), `archive_day_rain`, per-row `usUnits` and
   `interval`, every row kept, `journal_mode = DELETE`, no correction flag.
2. **Specification apart from history.** §0 to §5 hold rules and tables. This station's provenance
   and dated corrections move verbatim to Appendix A of the same file (nine old passages plus the
   old header and the dashboard read-path note), with a note that the appendix explains and does
   not bind. Moved, never deleted; the old §1 and §2 headings are kept so the extension READMEs'
   anchors still resolve.
3. **A row per field.** Loop keys carry required or optional, unit, sensor class and meaning; only
   `dateTime` is required. InfluxDB fields fall into three tiers: 17 contract fields (read by a
   consumer today), 12 written-optional standard observations, and the 7 diagnostics, listed as
   outside the contract with what each actually holds.
4. **The implied rules, stated.** A §0 table for every surface (whole-second UTC `dateTime`, omit
   rather than null or zero, finite numbers, one station per bucket and archive, a fixed archive
   interval with 60 s the only tested value) and a meanings table (sea-level `barometer`, `rain` and
   `ET` as per-record increments, `dayRain` from local midnight, calm air, `windGust` vs
   `windGust10`, `radiation` in W/m² and never lux). §1 adds strict JSON, fixed US keys, the bounded
   cache and the loop file's calm-air behavior (`windDir` cached until its TTL, then omitted); §2
   says InfluxDB's suffixes follow the database's unit system unless an adopter pins one.
5. **A contract version independent of the writer** (next `loopjson` minor). The contract is 1.1
   today, the version `writer`'s semver has tracked since DEC-0211; a dedicated optional loop key
   makes it 1.2. InfluxDB and SQLite are versioned by this document, with DEC-0222's image tags
   marking when a change shipped here.
6. **The writer omits non-finite values** (same release). Until then §1 says the 1.1.x writer can
   still write a bare `NaN`.
7. **A JSON Schema, sample fixtures and a small checker** for a loop file and a list of bucket field
   names, with a test tying the writer's output to the schema (same release).
8. **One owner.** INTERFACES.md is the contract's only statement; consumers link to it, and where
   one disagrees, this file wins.

**Not decided:** CumulusMX code, a station tag, renaming the 7 diagnostic fields (a break no
consumer asks for), moving QC out of the driver (#475 stays parked).

### Corrections to the audit, found while writing

- **`ET` is a per-record increment, not a since-midnight total.** The audit's finding 4 grouped it
  with `dayRain`; WeeWX accumulates `ET` with `sum`, the writer refuses it as a delta (DEC-0220), and
  the dashboard sums `ET_in` per day like `rain_in` (its `DATA-MODEL.md`). The meanings table says
  so.
- **The loop file does not omit `windDir` the moment air is calm.** The driver reports none, but the
  writer serves the cached direction until its 300 s TTL lapses (the #74 expiry path); finding 4's
  "omitted" is the archive and InfluxDB behavior. §1 states both.

### Consequences

- Docs only: nothing baked, mounted or emitted changes, and no consumer has to act.
- `loopjson` 1.2.0 (parts 5 to 7) is the next step, then one ops issue for the cross-repo drift the
  audit lists (the dashboard's stale notes on `windchill_F`, `cloudbase_foot`, `windGust_mph`, calm
  air and the barometer cadence; HLF's unchecked `usUnits`).
- A producer that is not WeeWX can now read what it must emit, but has no checker until part 7.

---

## DEC-0234 — `loopjson` 1.2.0: a contract-version key, finite-only output, a schema and a checker (S201b)

**Status:** Accepted by the owner, 2026-11-12 ("Approve both"; Q1 `contract`, Q2 bool→0/1, Q3 SQLite
checker mode later, Q4 the running monitor left alone). Merged as PR #577 (`5da8171`); released
`loopjson-v1.2.0`; in prod since 2026-11-12 22:42:25 ET (S201), both feed files checked OK · **Date:** 2026-11-12 (S201b,
Opus 5.5) · **Builds:** DEC-0233 parts 5 to 7 · **Applies:** DEC-0006, DEC-0211, DEC-0220,
DEC-0221, DEC-0222, PRINCIPLES §1, §2, §6 · **Design:** `docs/LOOPJSON-1.2-DESIGN.md` (the full
reasoning, alternatives, test table, rollout and rollback).

### Context

DEC-0233 made `docs/INTERFACES.md` a specification and queued three parts for the next `loopjson`
minor: a contract version independent of the writer's name, a writer that cannot emit NaN, and
something machine-checkable. Measured while designing:
- The 1.1.0 writer writes Python's lax JSON: bare `NaN`, `true`, `"dateTime": null`. A numpy
  integer in an extra raises `TypeError` and freezes the feed.
- Python's own parser accepts `NaN` and silently keeps the last of two duplicate keys, so a
  schema alone cannot enforce "finite".
- The only feed consumer, the dashboard, answers 503 to any parse failure. Its proxy passes
  unknown keys through, then sets four names of its own on top.

### Decision

1. **`"contract": "MAJOR.MINOR"`**, a string (a number fails at 1.10), two parts (the contract
   text has no patch level), at the top level of every write of both files. It is optional for
   consumers and mandatory for a producer that claims 1.2 or later. Consumer rules:
   - absent: read the file as 1.1;
   - same major: read it, and test keys by presence, not by version;
   - another major: refuse, never guess;
   - malformed: the file is invalid.

   `writer` keeps naming the implementation. The module carries `__version__` and `CONTRACT`
   apart, tied by tests.
2. **§0 gains a forward-compatibility rule:** unknown keys, fields and columns are ignored. **§1
   reserves nine names:** `contract`, `writer`, `dateTime`, `loop_interval_s`,
   `barometer_fetch_epoch`, and the reference proxy's `skyState`, `ongoingEvents`,
   `loop_cadence_s`, `stale_after_s`. The writer refuses an extra that maps to any of them.
3. **Finite-only output.** A non-finite value, or a type the contract cannot carry, is treated as
   absent, exactly like `None`: it is omitted, never written as `null`, and the cache is left
   untouched. Each such key gets one WARNING per run. Conversions:
   - `bool` becomes 0 or 1;
   - numpy-like scalars are converted through `__index__` or `__float__`;
   - a string is kept only for an extra.

   A `dateTime` that is not a finite number skips that packet's writes, with an ERROR. A finite
   fraction is truncated. Each packet is serialized once with `allow_nan=False`, and the same
   string goes to both files. If the guard fires, nothing is written for that packet.
4. **`contract/`:**
   - `loop-json.v1.schema.json`: draft 2020-12, one file per major, types only (no QC ranges),
     extras matched by `^[A-Za-z][A-Za-z0-9_]{0,63}$` as number or string, `additionalProperties:
     false`.
   - `check_contract.py`: one file, stdlib only, Python 3.8 or later. It embeds the schema
     (tested equal to the file) with a small validator that raises on unknown keywords. It adds a
     strict parse (NaN and Infinity tokens, overflow, duplicate keys, BOM, trailing data), the
     major check and an optional `--max-age`. Subcommands: `loop` (a file, stdin or a URL) and
     `influx-fields` (§2's catalog: unit-system mixing, non-contract spellings, diagnostics).
     Findings carry stable codes; exit codes are 0, 1 or 2.
   - Fixtures with `expected.json`, as a conformance suite consumers can run through their own
     parser.
5. **Tests tie it together, pytest only:**
   - adversarial writer output must validate;
   - writer keys match the schema, the schema matches INTERFACES §1, and `CONTRACT` matches the
     header and the schema;
   - the checker agrees with `jsonschema` (a CI-only test dependency, `REQUIRE_JSONSCHEMA=1`);
   - the influx catalog matches §2 and real WeeWX;
   - the 1.0.0 golden test passes with only `contract` added;
   - positive controls.

   `prove_loopjson.sh` runs the checker on real Simulator output. `loopjson.yml` runs the checker
   under Python 3.9 and attaches it and the schema as release assets.
6. **Versions:** contract 1.1 to 1.2 and `loopjson` 1.1.0 to 1.2.0, both minors. No image change.
   **Prod:** read the tenant checkout's HEAD and diff the mounted files, then `marvinctl pull`
   and `restart weewx.service`. Verify by the sha, the start time after the mtime, the
   `1.2.0 (contract 1.2)` startup line, and the checker run on the raw file from `marvinctl cat`
   (not the proxy). **Rollback:** restore the one file (owner-run `git checkout 694938f --
   loop_json_writer.py`, or a revert PR, then pull), then restart.

**Rejected:**
- `contract_version`, `schema_version` and a `$schema` URL as the key;
- a numeric version;
- `null` for absent;
- evicting the cache on NaN;
- a wall-clock fallback for `dateTime`;
- range checks in the schema (#475);
- a checker that depends on `jsonschema`, and a second hand-maintained copy of the rules.

**Not decided here:** an SQLite mode for the checker, wiring the checker into `doctor`, and
CumulusMX.

### Open questions (owner)

- Q1: the key name, `contract` (recommended) or `contract_version`.
- Q2: `bool` to 0/1 (recommended) or treated as absent.
- Q3: an SQLite checker mode, later (recommended) or now.
- Q4: on the pull, leave the monitor's changed bytes unloaded until its next start (recommended;
  the change is comments and messages only, #567) or restart it with verification.

### Consequences

- The dashboard needs no change. Its proxy passes `contract` through, and nothing it reads
  changes for this station. The S197 drift issue is drafted for ops, unposted.
- A non-WeeWX producer gets a schema, a checker and fixtures, which is what DEC-0233 said it
  lacked.

## DEC-0235 — The Blog V4 needs no image change; prod gets real device pinning first (S201a)

**Status:** Accepted (owner, in chat via the S201 session: "Approve both"); A to C built S201a, D is the owner's own step · **Date:**
2026-11-12 (S201a, Opus 5.5) · **Answers:** eaglehunt-ops#440 (weewx's two asks), BACKLOG "Second
dongle" item 3 · **Findings:** `docs/RTLSDR-V4-AND-PINNING.md` · **Applies:** DEC-0014 (incremental:
one patch, no rewrite), DEC-0222 (a minor image release), DEC-0225/0228 (`.env` first-run values,
`doctor`) · **Touches marvin:** asks only, via ops (MARVIN-DEC-0064, -0106).

### Context

ops#440 asked, before the Blog V4 goes anywhere near prod: does the image's librtlsdr support it, and
how is prod's dongle pinned, given that prod "picks its dongle by index". BOOT carried the lead that
the V4 needs librtlsdr newer than bookworm's 0.6.0.

### Findings (measured unless marked)

1. The image builds osmocom librtlsdr `v2.0.2-2-gae0dd6d` from `src.tgz` (a clean git clone of
   `steve-m/librtlsdr`). It carries the V4 commits `1261fbb` and `138cd05`. Prod's decoder and
   `rtl_biast` load that library (`ldd` in `:marvin-live`). At 915 MHz a V4 takes the R828D air-in
   path. The bias tee is GPIO 0, as on the v3. Neither osmocom v2.0.3 nor the rtlsdrblog fork V1.4.0
   adds anything a 915 MHz receiver needs.
2. The Go decoder (`lheijst/rtldavis` master, byte-identical to ours) resolves `-d` and then calls
   `rtlsdr.Open(0)`. `-d` is silently ignored.
3. The entrypoint's `rtl_biast`, `doctor`'s probe and `rtl_eeprom` all default to index 0. The `rtl_*`
   tools resolve a numeric string as an index before a serial; the decoder does the opposite.
4. libusb 1.0.29 prepends each discovered device, so index 0 is the last device scanned, not the
   lowest bus. Inferred: a V4 on marvin's `7-1.x` would likely be index 0 ahead of prod's `5-1`.
5. Prod's container gets the whole USB bus, and marvin's udev rule grants `t-weewx` every
   `0bda:2838`. A V4 anywhere on marvin is visible to and openable by prod.
6. Prod's v3 has the factory-default serial, reported to be the same on most sticks. A serial pin
   alone cannot separate two default sticks.

### Decision

1. **No librtlsdr change for the V4.** The v3 path stays byte-identical.
2. **`patch/rtldavis-devsel.patch`** (baked; Dockerfile-gated like the other four; Go tests):
   - Open the resolved index.
   - A serial matching more than one dongle is fatal.
   - An out-of-range index is fatal and lists what is present.
   - Log `using dongle i of n: manufacturer product SN serial` on every start.
   - With more than one dongle and no `-d`, warn but keep opening index 0, for back-compatibility.
   - Record it in CHANGES-FROM-UPSTREAM.md; offer it upstream on the owner's go.
3. **`RTLSDR_DEVICE`** (`.env`, read every start like `BIAS_TEE`):
   - `entrypoint.sh` passes it to `rtl_biast -d`.
   - The driver appends `-d` when `cmd` has none, and refuses to start when the two disagree.
   - Unset means today's behavior.
4. **`doctor`:**
   - List every RTL2832U from sysfs (port, strings, serial, model: V4 / V4L / v3-or-generic).
   - Probe the selected dongle, not the first.
   - Exit 15 on ambiguity.
   - Warn on duplicate or all-digit serials, and on a V4 whose strings were rewritten.
5. **A unique serial for the V4:**
   - Burned off-host by the owner (Mac, Homebrew librtlsdr 2.0.3, only the V4 plugged in,
     `rtl_eeprom -s` only).
   - It must contain a letter.
   - It is recorded in the local-infra doc and the heartofgold inventory, never on GitHub.
   - Prod's v3 EEPROM is left alone (optional later, owner's call).
6. **marvin asks, raised on ops#440:**
   - Narrow the udev grant to prod's stick.
   - Consider passing prod one resolved node instead of the bus.
   - Key `exec_devices` on serial or port.
   - Where the V4 lives stays marvin's call.
7. **Order:**
   - 2 to 4 ship in a minor image.
   - Prod runs it with `RTLSDR_DEVICE` set (a heartofgold unit edit) and the log shows the v3.
   - Then step 5, then marvin's items.
   - Only then is the V4 plugged into marvin.

### Alternatives considered

- **Container isolation alone** (one node passed): marvin's to build. It does not help a Pi user
  with two sticks, and today's `-d` still lies. Kept as the second wall, not the only one.
- **A `[Rtldavis] device` key**: the bias-tee call runs before weewxd and would have to parse
  `weewx.conf`. The env var reaches both callers.
- **Burn the v3 now**: it means a prod stop, an EEPROM write to the only receiver, and a replug, for
  little gain while the V4 is the only other stick and the ambiguity check makes a collision loud.
- **Move to the rtlsdrblog fork**: nothing it adds matters at 915 MHz, and it lacks osmocom's newer
  PLL code.

### Consequences

- One baked patch, `entrypoint.sh`, `rtldavis.py` and `doctor.py` change, which means a minor image
  release and a prod deploy before the V4 is used on marvin. The December A/B depends on it.
- Separate and not decided here: osmocom `65f0658` (a USB-error hang fix in v2.0.3) is a candidate
  lead for the freeze blocker. It needs its own pin-bump DEC and a v3 soak.

## DEC-0236 — The NAS second-receiver run is pre-registered: frame-level agreement with prod, one arm, seven days (S203)

**Status:** Accepted (owner, in chat S203: "Yes, frame-level" and "Stands as written"); the run has
not started · **Date:** 2026-11-15 (S203, Opus 5.5) · **Answers:** eaglehunt-ops#440 (the
pre-registration owed before the measured run; heartofgold's proposed bar) · **Readout:**
`ops/ab_frames.py` + `tests/test_ab_frames.py`, merged before the run · **Applies:** DEC-0060 (the
scoped debug logger), DEC-0045 (positive controls), DEC-0069/0097 (truncated records, why the
per-minute metric is secondary) · **Follows:** DEC-0235 and the S202 V4L finding · **Touches prod:**
one live-config edit and two restarts (start and end of the run), owner's go given here.

### Context

The owner's second stick is an RTL-SDR Blog V4L. It decodes the Davis ISS on the NAS (Foundation)
only with osmocom librtlsdr v2.0.3, from the test tag `v2.4.0-v4l-test` (`b599bf27…`); prod's v3 runs
v2.0.2+2. A shakedown has run since 2026-11-14, at a 300 s archive interval and the seeded default
gain, with one antenna move and a 1 h 51 min pause for AcuRite listens. heartofgold proposed a bar
(one week, zero stalls, average loss within 5 points of prod). Prod's per-minute `rxCheckPercent`
averages 99.9 % since DEC-0229, so a 5-point bar would pass a receiver 5 points worse than prod.

### What the run answers, and what it cannot

- **Answers:** whether the NAS stream can serve as a **reference receiver**: a second, independent
  record of the same ISS, good enough to test against (the Python port in #514, later decoder
  comparisons), or to keep as a permanent second receiver if the owner ever decides that.
- **Cannot answer:** whether the V4L is better or worse than the v3. Stick, librtlsdr version,
  antenna (a telescopic dipole in the basement against prod's 915 MHz whip), position and host all
  differ at once. The write-up says so, and no V4L-vs-v3 claim is made from it.
- **Not evidence for** the librtlsdr v2.0.3 pin bump on prod (BOOT decision 0b). That needs its own
  DEC and a v3 soak. "v2.0.3 ran eight days on the V4L" is supporting context at most.

### Metric

Every decoded data frame is logged by the driver at `debug_rtld = 2` as
`data: HH:MM:SS.µs <8 bytes> …`, the Go decoder's own timestamp. `ops/ab_frames.py` pairs the two
streams:

1. **Clock offset:** median of (NAS minus prod) over identical-byte frames within ±5 s. Reported;
   it is also the NTP check.
2. **Pairing:** after removing the offset, each prod frame takes an unused NAS frame within ±1 s,
   identical bytes first, else the nearest. The ISS sends every 2.8125 s (channel 5), so a slot holds
   at most one frame per side.
3. **Outcomes:** PAIRED (same bytes), DISAGREE (the NAS decoded different bytes in that slot),
   PROD-ONLY; unused NAS frames are NAS-ONLY.
4. **Primary:** coverage = PAIRED / prod frames. **Reported:** the reverse (PAIRED / NAS frames),
   the disagreement rate per 10,000 paired slots with every case listed, and per-day figures.
5. **Secondary, reported only:** per-minute `rxCheckPercent` on both sides (60 s records).

### Bars (all must hold for a PASS)

| Condition | Bar |
|---|---|
| Coverage, NAS of prod | ≥ 0.90 |
| Disagreement | ≤ 1 per 10,000 paired slots |
| NAS stalls (`rtldavis process stalled`) | 0 |
| NAS restarts (the driver's `rtldavis: … band, ISS channel` start line) | 0 |
| NAS container peak memory | < 200 MB (cap 256 MB) |
| Clock offset estimated from | ≥ 100 identical-byte pairs |

The script prints FAIL when memory is not supplied: an unread condition is not a pass.

### Arms, window, duration

- **One arm: gain 372**, prod's. No decision depends on the best gain for a basement dipole, and each
  further arm costs days (DEC-0059's arithmetic). Auto gain is not run.
- **Window:** a 24 h burn-in from the NAS start, not scored; then **seven full days, 00:00 to 00:00
  ET**. The readout runs once, after the window. No early stop on good numbers.
- The run sits between DST changes, so both hosts' local clocks are one zone throughout.

### Setup

**NAS** (owner-run lines, heartofgold relays; nothing below is weewx's to run on Foundation):

1. `docker kill weewx-v4ltest` ends the shakedown. Its container and data stay as evidence until the
   end, like the earlier trial's.
2. A fresh data directory, `/volume1/docker/weewx-v4lab`, with a `logs/` subdirectory.
3. Seed only, no start: the same confined `docker run --rm` flags and env as the shakedown,
   image `v2.4.0-v4l-test`, command `/opt/weewx-venv/bin/python3 /opt/seed_config.py`.
4. Edit the seeded `weewx.conf`: `[StdArchive] archive_interval = 60`; `[Rtldavis] cmd =
   /usr/local/bin/rtldavis -gain 372 -v -fc 0 -ppm 0` (prod's); `debug_rtld = 2`; under
   `[Logging][[loggers]]` a `[[[user.rtldavis]]]` with `level = DEBUG`, `handlers = rotate,`,
   `propagate = 0` (DEC-0060: `debug_rtld` alone logs nothing).
5. Start `weewx-v4lab` with the shakedown's confinement flags **plus `-v
   /volume1/docker/weewx-v4lab/logs:/var/log/weewx`**. The seeded config logs to
   `/var/log/weewx/weewx.log`, which is outside the data mount: without this mount the log lives in
   the container layer and is lost with it.
6. Confirm the start line reads `… rain bucket 0, cmd /usr/local/bin/rtldavis -gain 372 …` and that
   `data:` lines appear in `logs/weewx.log`. Record the antenna's leg length and position; DSM's NTP
   on.

**Prod** (marvin): the same two logging edits in the live `weewx.conf` (`debug_rtld` 1 → 2, the
`[[[user.rtldavis]]]` logger), during the burn-in, then `marvinctl restart weewx.service` and a check
that `data:` lines appear. About a minute's gap; about 31,000 frames a day, a few MB of log. Reverted
the same way after the window. The live conf is secret-bearing: edit it in place, never copy it off
the box.

**Mechanism (S216):** setup step 4 and prod's two edits (and their revert) are made by
`ops/dec0236_logging.py` (`nas`, `prod-on`, `prod-off`), a line-level editor that leaves every
other line byte-for-byte and prints only the keys it touches. On the NAS it runs under the
image's Python in a throwaway confined container, fetched from a pinned commit.

**Started (S216):** NAS `weewx-v4lab` 2026-12-04 00:46:26 ET (`ops/dec0236_nas_start.sh` at
`ef727be`, logging editor at `5d2fcd3`); prod's edits live with the 00:49:53 ET restart. Applying
the window rule as written: the burn-in ends 12-05 00:46, so the scored window is **12-06 00:00 to
12-13 00:00 ET**, readout 12-13. No other term changes.

**Amendment (S216, owner's menu choice, written before any sweep data): the NAS gain is picked by a
sweep inside the burn-in.** At gain 372 the V4L decoded ~18% of frames (3 to 5 a minute, flat over
15 min) against prod's ~92% (21 to 22 a minute of a possible ~23.4), with the same ~250 CRC
failures a minute on both, so the misses are real packets. The shakedown had run at automatic gain
(the seed's bare `cmd`); 372 was pinned to match prod, but this run judges the NAS stream as a
reference receiver, so the NAS arm may use its own best gain. **Rule:** arms 0 (automatic), 207, 297,
372, 445; three rounds (forward, reverse, forward); each block runs the bare decoder 360 s and
scores frames from 150 s on; per arm the median of three; highest median wins, any arm within 5% of
it ties, and a tie goes to the gain nearest 372. The winner is used whatever its rate. Mechanism:
`ops/dec0236_gain_sweep.sh` (detached, one owner command), which then restarts `weewx-v4lab` at
the winner. The restart resets the 24 h burn-in; it lands before 12-05 00:00, so the window stays
**12-06 00:00 to 12-13 00:00 ET**. Prod's arm is unchanged (gain 372). The readout also reports
the sweep's scores. Nothing else changes.

**Sweep result (S216):** 01:46 to 03:19 ET 12-04. Scored frames per 210 s, rounds 1/2/3: gain 0
60/64/57, 207 0/0/0, 297 5/0/0, 372 15/16/15, 445 36/36/34; medians 60, 0, 0, 15, 36. **Automatic
gain won outright** (445 is outside the 5% band). 207 and 297 mostly never locked on (no packet in
two 149 s init windows). `weewx-v4lab` restarted at gain 0 at 03:19:14 ET; its first ten minutes
logged 16–18 frames a minute against prod's 21–22. Burn-in ends 12-05 03:19; window unchanged.

**Readout (2026-12-13): PASS.** Window 12-06 00:00 to 12-13 00:00 ET, `ops/ab_frames.py` blob
`f1325c92`. Coverage 0.9120 (195,046 of 213,864), disagreement 0.15 per 10,000 (3 frames), 0 stalls,
0 restarts, peak 119 MB, 203,829 offset pairs at 0.000 s. Reported: reverse coverage 0.9998, mean
`rxCheckPercent` prod 99.94 / NAS 91.18. Daily coverage 0.962, 0.936, 0.940, 0.915, 0.893, 0.859, 0.880
(12-06 to 12-12): the last three days were each under the bar; cause not investigated. Excluded, 0.8 h:
12-06 06:12-06:21, 12-07 00:29-01:05, 12-11 11:31-11:35. No void condition (owner confirmed the antenna
was not moved and nothing else listened). Memory was read by weewx from the NAS cgroup file. Full
table: ops#440.

### What voids or ends the run

- **Void, restart the clock:** any AcuRite or other listen on the V4L, any antenna move, any human
  kill or restart of `weewx-v4lab`, a NAS reboot, a prod outage over 1 h.
- **Ends early as a FAIL:** a NAS stall loop over 30 min (a single stall already fails the bar).
- **Excluded from both sides** (declared by rule, not chosen after the readout): each prod archive
  step over 90 s, from the earlier record to the later one, read from prod's `Added record` lines.

### Consequences

- **PASS:** the NAS stream is a reference receiver at this antenna and position. Its uses (#514's test
  bed, keeping it) are separate decisions.
- **FAIL:** the figures are reported on ops#440. A changed setup (antenna above ground, another gain)
  is a new DEC and a new run, not a re-read of this one.
- **Either way:** heartofgold's finish conditions stand: librtlsdr v2.0.3 reaches a real release only
  through decision 0b's soak, and the NAS is restored unless the owner decides to keep a receiver
  there. Prod's logging edits are reverted after the window.

### Alternatives considered

- **heartofgold's bar** (loss within 5 points): too weak against a metric near 100 %; kept as the
  secondary figure.
- **Counts only, prod untouched:** per-minute counts cannot see a disagreement, which is the defect
  class (ERR-0012) a reference receiver most needs to expose.
- **Two gain arms (372, auto):** doubles the run for a question nothing depends on.
- **Both sticks on one antenna through a splitter:** the only way to judge the V4L itself; a
  different experiment, not this one.

## DEC-0237 — A decoder that cannot run exits the container: the driver escalates after three consecutive decoder exits, default on (S204)

**Status:** Accepted (design; owner in chat S204: "Yes, draft DEC-0237"); built S206 (`ad94db6`), baked on `dev` · **Date:**
2026-11-15 (S204, Opus 5.5) · **Answers:** #579 · **Ships in:** the next minor image (baked driver
layer, DEC-0031), alongside DEC-0235 and DEC-0232 · **Leaves alone:** the healthcheck and the host
monitor (the freeze blocker's decision, DEC-0068/0094), DEC-0081's stall handling · **Touches prod:**
nothing until that image is released.

### Context

#579 (S201a, read from source) found that a lost RTL-SDR never exits the container:

1. The Go decoder ignores `ReadAsync`'s return and blocks forever on an `io.Pipe` nobody writes, so a
   lost device hangs it instead of ending it.
2. After 150 s of silence the driver raises `WeeWxIOError("rtldavis process stalled")`.
3. weewxd 5.5.2 catches `WeeWxIOError`, sleeps `retry_wait` (60 s) and rebuilds the engine in-process,
   forever unless `-x` is passed. The new decoder cannot open a stick that re-enumerated under a new
   device node (inferred: Docker creates device nodes and device-cgroup rules at container start), so
   it `log.Fatal`s, the driver raises `rtldavis process is not running`, and the loop repeats.
4. The healthcheck stays green: the retry loop keeps writing `weewx.log`.

So `Restart=always` (prod's unit), compose's `restart: unless-stopped` (the shipped
`docker-compose.yml`) and the systemd example never act.

**Measured S204, with positive controls** (each day's `Added record` count read 2756 to 2880, so
every grep read a full log):

- Prod logged zero `WeeWxIOError` and zero `STALL` lines from 2026-11-04 to 11-15 (v2.4.0's run).
  This is a correctness fix, not a fix for a loss seen in prod.
- The 2026-10-22 62 min outage, the one long outage DEC-0229 left unexplained, logged two stall raises
  (10:38:15 and 11:06:11) whose diagnoses read `child emitting -- RF class`, and no `rtldavis exited`
  line. It is not #579's shape. The freeze link #579 raised stays a hypothesis with no supporting log.

Read from upstream source (weewx v5.5.2, `src/weewxd.py` and `src/weewx/__init__.py`):

- `WeeWxIOError` subclasses `IOError`, which is `OSError` in Python 3.
- weewxd retries `WeeWxIOError` after `retry_wait`, database errors after 60 or 120 s, and any other
  `OSError` after 10 s; with `-x` the first two exit instead.
- Any other `Exception` is logged as `Caught unrecoverable exception` with a traceback and re-raised,
  so weewxd exits non-zero. That is the lever this decision uses.

### Decision

1. **The driver counts consecutive decoder exits**: each raise of `rtldavis process is not running`
   (the `while self._mgr.running()` loop ending). Stall raises are **not** counted, and neither are
   the `RESTART RTLDAVIS PROGRAM` freqOffset raises.
2. **Any received packet resets the count** (the point where `time_last_received` advances, hop or
   data).
3. **The count lives at module level**, beside `_SPAWNED_CHILDREN`: weewxd builds a fresh driver on
   every retry, so an instance attribute would reset each cycle (the S73 lesson).
4. **At N consecutive exits the driver raises `RtldavisDecoderFatal`**, a plain `Exception`
   subclass (never `OSError` or `WeeWxIOError`, which weewxd retries), after one `logerr` line naming
   the count and saying it exits so the supervisor can restart the container with fresh device nodes.
   weewxd logs it as unrecoverable and exits non-zero; the container exits; the supervisor recreates
   it.
5. **N is set by `RTLDAVIS_EXIT_AFTER`, default 3; `0` turns it off** (the old loop-forever
   behavior). Read once at driver start; a non-integer or negative value is a `ValueError` at start,
   like `RTLSDR_DEVICE`'s checks.

**Why decoder exits only.** DEC-0081 measured the common stall as RF-dead episodes (median 240 s,
some 11 min): the decoder alive and emitting, nothing decoding. A container restart does nothing for
those, and 10-22 shows one lasting an hour. A lost dongle looks different: one stall from the hung
decoder, then every retry's decoder fails to open the stick and exits. Counting exits separates the
two without a timer.

**Why default on.** Every documented install path restarts on exit (`docker-compose.yml`'s
`restart: unless-stopped`, `examples/systemd/weewx-rtldavis.service`, prod's `Restart=always`), so
each recovers about 150 s + 3 × ~65 s ≈ 6 min after a loss. A user with no restart policy gets a
stopped container instead of a silent endless loop: no worse for data, easier to see. Three
consecutive exits with no packet between them means the decoder cannot run; the in-process retry has
not recovered by then and, with the device node gone, cannot.

**Release note (SemVer minor, DEC-0222):** a behavior change for every user, stated in the release
and in `docs/QUICKSTART.md`'s troubleshooting table, with the off switch.

### Optional follow-up, not part of this decision

A sixth Go patch: exit when `ReadAsync` returns. It turns the first event from a 150 s stall into a
counted exit (recovery about 2.5 min sooner) and is the root fix for #579's item 1, so it could be
offered upstream. It needs its own small DEC and the Go gate tests (DEC-0230); nothing here waits on
it.

### Accepted costs

- **A config that makes the decoder exit at once** (a bad `cmd` flag, a wrong `RTLSDR_DEVICE`) now
  becomes a supervisor restart every few minutes instead of an in-process loop. Both are broken
  stations; the restart loop is the more visible one.
- **A stick missing at container start** gives the same slow restart loop until it is plugged in.
- **Each restart re-runs the decoder's init** (up to `INIT_GRACE_S`, 240 s) and drops weewxd's
  in-memory state (accumulators, the QC reseed); both already happen on every prod restart.

### Test plan

- **Unit (pytest):** the count increments only on the not-running raise; a stall raise neither
  increments nor resets; a received packet resets; at N it raises `RtldavisDecoderFatal`, which is not
  an `OSError`; `RTLDAVIS_EXIT_AFTER` parsing (default 3, `0` off, bad values refused); the count
  survives a fresh driver instance. Mutation-check the boundary (N−1 does not raise).
- **Container (before release, off prod):** the built image with `rtldavis` replaced by a stub that
  exits 1 at once, under `--restart no`: the container must exit non-zero after three cycles (about
  3 × 65 s) with the fatal line in the log. With `RTLDAVIS_EXIT_AFTER=0` it must still be running at
  five minutes.
- **Prod, after release:** nothing to provoke. Watch item: a `RtldavisDecoderFatal` line, which
  should be accompanied by a container restart in the unit's journal.

### Alternatives considered

- **`weewxd -x` behind an image setting (#579 option A):** database errors would exit too, turning a
  SQLite lock past `[[SQLite]] timeout` into a container restart, and it gives no way to tell a lost
  stick from an RF-dead stall.
- **A stall watchdog in the host monitor (option B):** helps only hosts that run the monitor (a Pi on
  plain compose gets nothing), adds machinery, and DEC-0074's remedy was retired once for cause.
- **Count stalls as well:** would restart the container during long RF-dead episodes such as 10-22's,
  where a restart cannot help.
- **Exit on the first decoder exit:** a single transient (a USB hiccup the in-process retry clears)
  would cost a full container restart; three consecutive exits is cheap insurance.
- **Opt-in (default off):** leaves every existing install with the silent loop, which no user wants.

## DEC-0238 — librtlsdr moves to osmocom v2.0.3, after a seven-day soak of the library alone on prod's v3 (S204)

**Status:** Accepted (design; owner in chat S204: "draft it"); soak not started · **Date:**
2026-11-15 (S204, Opus 5.5) · **Answers:** `BOOT.md` decision 0b; the follow-up in
`docs/RTLSDR-V4-AND-PINNING.md` (osmocom `65f0658`) and its V4L addendum (ops#440) · **Applies:**
DEC-0214 (one commit, one sha256), DEC-0011 (prod is sacred), DEC-0045 (positive controls) · **Orders
against:** DEC-0236 (prod's image does not change inside that run's window) · **Touches prod:** one
image swap and, at most, one rollback, each on the owner's go.

### Context

The image builds librtlsdr from the copy bundled in `src.tgz`: osmocom `v2.0.2-2-gae0dd6d`
(S201a, measured). The owner's NAS stick, an RTL-SDR Blog V4L, does not work on it ("PLL not locked",
a stall loop); osmocom v2.0.3 supports it, and the V4L decodes on the S202 test tags
(`v2.4.0-v4l-test`, `b599bf27…`, amd64). v2.0.3 also carries `65f0658`, "Fix application hang on USB
transfer errors".

### What v2.0.3 changes (read S204 from osmocom's compare `ae0dd6d...797f814`)

Nine commits; 13 files, of which four carry code.

| Commit | Change | On prod's v3 (R820T, product "Blog V3") |
|---|---|---|
| `0204c9c` V4L support | `rtlsdr_open` prints "RTL-SDR Blog V4 Lite Detected" for the V4L; `r82xx_set_pll` gives it the R828-family VCO power reference; `r82xx_set_freq` gets a V4L input-switch branch and an HF tracking-filter bypass (also added to the V4 branch) | **None.** Every change is gated on an exact `strcmp` with "Blog V4L" or "Blog V4", or on `CHIP_R828D`. The v3 never matches. The HF bypass applies only below 28.8 MHz |
| `65f0658` USB-hang fix | On `LIBUSB_TRANSFER_ERROR` / `NO_DEVICE` the callback still sets `dev_lost` but no longer calls `rtlsdr_cancel_async` from inside itself; the async loop moves to canceling and `rtlsdr_read_async` returns −1 | **The only change on the v3's path, and only on a USB transfer error.** The Go decoder ignores `ReadAsync`'s return either way (#579 item 1), so it still goes silent and the driver's 150 s stall raise still kills it. What changes is that the library can no longer deadlock in the callback |
| `5e4d386`, `84195f1` | CMake version range; include path relative to the project | Build only |
| four `debian:` commits, `797f814` | Packaging and the version number | None |

**What it fixes for prod: nothing observed.** Prod logged no stall raise from 2026-11-04 to 11-15
(DEC-0237's greps). The bump is for the published image: a current Blog product that does not work
with it, an upstream correctness fix, and a pin kept current.

### Decision

1. **The Dockerfile replaces `src.tgz`'s bundled librtlsdr with osmocom v2.0.3**: a second pinned
   download, the archive of commit `797f8143266d983c56d8f35d2d442527529dd8a5`, sha256
   `79ec37cf720277f1f69e167b776ad40d7c5ed6b6f643e265bbd74b5aca5578f8` (both as on branch
   `s202-v4l-test`), unpacked over `/tmp/src/librtlsdr` before the existing cmake build. The build
   asserts `librtlsdr.so.2.0.3` exists and contains "Blog V4L". `CHANGES-FROM-UPSTREAM.md` and the
   Dockerfile's credits name the new source.
2. **Before any release carries it, the library alone is soaked on prod**: `v2.4.0-v4l-test` (v2.4.0's
   tree with only librtlsdr swapped) runs as `:marvin-live` for seven full days, 00:00 to 00:00 ET,
   after a 24 h settle that is not scored.
3. **After a PASS, the next minor image carries the bump** with DEC-0235, DEC-0232 and DEC-0237. That
   image is proven as usual (DEC-0204); the soak only removes librtlsdr from the list of suspects.
4. **Branch `s202-v4l-test` is pushed** before the swap: the source of an image prod runs is on
   GitHub. It stays a record branch, never merged (its rtl_433 build is test-only).

### Soak

**Before the swap (agent):** `marvinctl exec-ro` confirms `/usr/local/lib/librtlsdr.so.2.0.3` in the
local `v2.4.0-v4l-test` image and its digest `b599bf27…`. The baseline is v2.4.0's seven full days
before the swap, read by the same greps.

**Swap (owner's go):** `marvinctl tag …:v2.4.0-v4l-test …:marvin-live`, `restart weewx.service`. Then
check the start log: "Found Rafael Micro R820T tuner", no "V4 Lite" line, no `PLL not locked`, and
the decoder's `dongle:` line naming the v3.

**PASS needs all of:**

| Condition | Bar | Baseline (v2.4.0) |
|---|---|---|
| Archive gaps over 90 s (the `Added record` step rule, DEC-0229), the swap itself excluded | 0 | 0, 11-05 to 11-13 |
| Stall raises (`rtldavis process stalled`) | 0 | 0, 11-04 to 11-15 |
| `rtldavis exited` | 0 | 0 |
| `PLL not locked` | 0 | — |
| Mean per-minute `rxCheckPercent` | ≥ 99.5 | 99.9 |

Every zero count gets a positive control from the same file (a full day's `Added` count), DEC-0045.
**Reported, not scored:** `Go time gate dropped a frame` and `Go burst gate dropped a frame` counts,
peak container memory (owner-read), the `crcstats` lines.

**FAIL or any doubt:** roll back (`marvinctl tag …:v2.4.0 …:marvin-live`, restart), report, and the
bump waits for a new DEC. A failure attributable to something outside the image (an RF-dead episode
with the decoder emitting, a host event) is reported as such and does not by itself fail the soak;
the readout says which rows it touched.

**Ordering with DEC-0236.** Prod's image must not change inside that run's burn-in or window, or its
reference side changes mid-run. The soak runs entirely before DEC-0236's burn-in starts, or after its
window ends. DEC-0236 has no start date yet; if one is set first, the soak waits.

### Consequences

- Pi and other arm64 users get v2.0.3 without an arm64 soak on a live radio. That gap is already open
  (`docs/ROADMAP.md`, phase 6's first arm64 run); the diff's v3 path is architecture-neutral C.
- Hub's `v2.4.0-v4l-test` becomes evidence for a prod run and stays until the next minor image is in
  prod, then joins the S202 test-tag cleanup in `BACKLOG.md`.
- The image's apt `rtl-sdr` (2.0.2, no V4L) stays in both stages, unused in the run path. Removing it
  is the cleanup S201a already named, not part of this.

### Alternatives considered

- **Bump inside the next minor image, no separate soak:** four changes in one release; a regression
  could not be attributed, and librtlsdr is the one change with no test that runs the real radio.
- **Stay on v2.0.2+2:** the image keeps failing on a current Blog product, measured; the published
  tool exists for people who buy these sticks.
- **The rtlsdrblog fork (V1.4.0):** fork-only PLL tweaks aimed above 1.5 GHz, and it lacks osmocom's
  newer PLL code (S201a); osmocom is the canonical upstream the image already tracks.
- **Fetch by `git` at the commit instead of an archive:** the commit hash is a stronger content
  address, but `git` is not in the build stage. A GitHub archive is not guaranteed byte-stable; if
  it is ever regenerated, the sha256 check stops the build, loudly. Revisit then.
- **Soak on the NAS V4L instead:** a different stick, tuner branch, antenna and host; it says nothing
  about the v3's path, which is what prod runs.

### Amendment (2026-11-25, S212): the scored window moves to 11-27 00:00 to 12-04 00:00 ET

The swap was 11-23 7:58:14 AM ET, and the window first recorded was 11-25 to 12-02. The owner asked
for about 11-28 to 12-03 and chose 11-27 to 12-04 (owner's menu choice): seven full days, as before,
bars unchanged. 11-25 and 11-26 stay clear for a possible heartofgold alarm install on marvin
(ops#487).

Data had been seen when it moved: 11-24 (unscored) and 11-25 to 7:57 AM ET, both meeting every bar.
So that the move cannot drop a failure, 11-24 to 11-26 are read by the same bars and reported
separately in the readout, and **any fault in them must be explained before a PASS.** A fault the
image may have caused there counts as "any doubt". The image stays unchanged, with no
`marvinctl pull`, until the window ends; DEC-0236 and the next minor image follow it.

### Amendment (2026-11-27, S213): closed early as PASS on 4.4 clean days

The owner paused the soak at about 4:45 PM ET 11-27 ("we are pausing the soak b/c it is gating all of
our work", ops#440), then chose in chat to close it now as PASS rather than resume later (owner's menu
choice). This is a shortened soak, not a seven-day one: the evidence is 11-23 7:58 AM to 11-27 4:45
PM ET, about 4.4 days of prod's v3 on librtlsdr v2.0.3 (`v2.4.0-v4l-test`).

| Day (ET) | Records | Gaps > 90 s | Stalls / exits / PLL | Time-gate drops | Mean `rxCheckPercent` |
|---|---|---|---|---|---|
| 11-23 from the swap | 1,437 of the day | 1 (the swap restart, 7:57, 240 s) | 0 / 0 / 0 | 4 | not read |
| 11-24 | 1,440 | 0 | 0 / 0 / 0 | 2 | 99.96 |
| 11-25 | 1,440 | 0 | 0 / 0 / 0 | 2 | 99.93 |
| 11-26 | 1,440 | 0 | 0 / 0 / 0 | 0 | 99.96 |
| 11-27 to 4:40 PM | 1,021 | 0 | 0 / 0 / 0 | 0 | 99.94 |

Every ERROR in the period is an uploader or the WeatherLink barometer fetch failing outbound (the 106 on
11-23 cluster at 10:40 AM and 4:09 PM, an internet outage). None comes from the receiver. Two short
dashboard deploys (11-27 1:36 to 1:42 PM, 4:47 PM) touched nothing of weewx's.

What it does not show: a USB fault or a dongle reset on v2.0.3 (none happened; the NAS USB fault test
stays proposed), or anything rarer than about once a week. The pre-soak rate of decoder exits and
stalls on v2.4.0 was already zero for weeks, so seven days would have added little power.

Consequences: the soak image stays in prod as `:marvin-live` (rollback `:v2.4.0` unchanged). The pin
branch `s212-librtlsdr-pin` gets its PR, and the next minor image, DEC-0242's rollout, DEC-0236's V4L
run and then confirm-on-reject (DEC-0248) are no longer gated on the soak.

## DEC-0239 — Tier-file caps are gated in this repo's CI (S205)

**Status:** Accepted (owner in chat S205: "let's knock out ops457 for good") · **Date:** 2026-11-16
(S205, Opus 5.5) · **Answers:** eaglehunt-ops#457 · **Applies:** STANDARD §1 (caps), rule 9 (index
classes, not instances), DEC-0045 (positive controls).

### Context

eaglehunt-ops' `checks/tier-sweep.sh` measures `BOOT.md` and `MANIFEST.md` on the pushed `dev` and
files one inbox issue per repo when a cap is crossed. MANIFEST crossed three times: #554 (diet at
S195), ops#457 at 1006 tok, trimmed at S204 to 3938 characters (984 tok), 16 tok under the line. Every
crossing was a doc-only regrowth at a session close: a new runbook, design or module named by
instance. Nothing in this repo measured the file before the merge, so the only signal was the
after-the-fact filing.

### Decision

1. `tests/test_tier_caps.py` runs in pytest (so in CI on every PR and push): `BOOT.md` ≤ 10,000
   characters, `MANIFEST.md` ≤ 4,000. Characters are code points (Python `len` on decoded text, equal
   to `wc -m` under a UTF-8 locale) and the comparison is on characters, as the sweep's
   `chars -le CHAR_CAP` is. Comparing floored tokens would pass a 4,001-character file the sweep
   files on (positive-controlled: 4,000 passes, 4,001 fails; a 500-character overrun fails).
2. MANIFEST trimmed to 3518 characters (879 tok): the reviews row absorbs `*RESEARCH*`; runbooks and
   migrations become `docs/*RUNBOOK*`, `docs/*-MIGRATION.md`; the contract and image rows drop files
   already covered by `scripts/*` or `contract/`; the never-loaded table is shortened. Coverage sweep
   green in fixture mode; an empty MANIFEST positive control reports 58 holes.

### Alternatives

- **Trim only:** what S195 and S204 did; it holds until the next instance row.
- **A pre-commit hook:** skippable and absent in worktrees and fresh clones; CI is not.
- **Fetch the caps from eaglehunt-ops at test time:** a private repo must never be a prerequisite of
  this public one's CI (MANIFEST's never-loaded table).

### Consequences

A close that grows a tier file past its cap is a red PR, fixed in the same PR by rule 9 or
`ARCHIVE/`. If STANDARD's caps change, this test changes with them; the sweep keeps catching any
drift between the two.

## DEC-0240 — The starter weewx.conf ships every uploader off (S207a)

**Status:** Accepted (owner in chat S207a, the recommended option) · **Date:** 2026-11-18 (S207a,
Opus 5.5) · **Answers:** #587 · **Amends:** DEC-0225 (what the seed writes) · **Ships in:** the next
minor image.

### Context

`seed_config.py` copies `weewx.conf.example` into an empty mount and the entrypoint starts `weewxd`
in the same step (DEC-0225, DEC-0228), so a new user never gets to edit the starter first. #587
found eight sections with `enable = true` and `YOUR_*` placeholders. Reading weewx 5.5.2's
`weewx.restx.get_site_dict` showed three more: a section with no `enable` key is on, and the only
placeholder it skips is the literal `replace_me`. Run against the starter with real weewx 5.5.2,
`get_site_dict` returned a site dict for eleven sections: AWEKAS, CWOP, PWSweather, WOW, WOW-BE,
Wunderground, OWM, Windy, WeatherCloud, Influx, OgoxeUploader. CWOP would open APRS-IS under the
callsign `YOUR_STATION_ID` and send the seeded coordinates; the rest fail each interval and fill a
fresh log with errors that read as a broken install. QUICKSTART already told users to "enable"
each upload.

### Decision

1. Every uploader section in the starter has `enable = false`; OWM, Windy and WeatherCloud gain the
   line. Placeholders stay `YOUR_*`. A comment at the top of `[StdRESTful]` says how to turn one on
   and why each section keeps its `enable` line. OgoXe's trailing comment now says `true` to turn it
   on.
2. `seed_config.py` prints `every uploader starts off; turn one on in [StdRESTful]` after seeding.
3. QUICKSTART's "What next" spells out the steps: register, `enable = true`, replace the `YOUR_`
   values, restart.
4. `tests/test_starter_uploaders_off.py`: every `restful_services` entry maps to a section that is
   off (StationRegistry: `register_this_station` false), checked on the starter and on a seeded
   copy; every `[StdRESTful]` section is off even if unlisted; a new service with no mapped section
   fails. Positive controls: the old starter fails, and a starter with one `enable` line removed
   fails. Real weewx 5.5.2 (scratch venv): 11 sections would run before, 0 after.

### Alternatives

- **A warning at every start** for an enabled section still holding a `YOUR_` value: a new
  per-start step for a state the user creates on purpose, whose uploader already logs the failure.
- **A `doctor` check:** doctor diagnoses the radio; uploads are out of its scope.
- **Switch the placeholders to `replace_me`:** weewx would skip only the required keys it is given,
  sections stay on, and QUICKSTART's wording stays false.

### Consequences

A new install's first start posts nowhere. Existing installs, prod included, keep their own
config (seeding never overwrites). User-visible only to new installs, so it rides the next minor
image (DEC-0222).

## DEC-0241 — The RX campaign apparatus is kept, stood down, and labeled (S207c)

**Status:** Accepted (owner in chat S207c, "defer, record it") · **Date:** 2026-11-18 (S207c) ·
**Answers:** #553 · **Relates:** DEC-0014 (No-Rewrite), DEC-0096, DEC-0117, DEC-0118.

### Context

#553 found the campaign apparatus contradicting itself: `rx_experiment.sh` carried a RETIRED banner
while a unit still launched it, its header claimed campaign B was loaded and that production always
uses the default `RX_BASE`, and the unit file had no reference-copy label. Re-verified on `dev`
`7d054b8`: all still true. Read-only on marvin (`marvinctl --tenant weewx`): the timer is
`disabled`, the service `inactive (static)`, the script and unit files present under
`/srv/docker/weewx/ops`; no campaign state beyond an old `rx_experiment.state` and baseline conf.

### Decision

Keep the apparatus for now and make every header truthful (script, unit, timer). Retirement needs
its own DEC under DEC-0014 and is tied to BOOT's hot-swap/gain-campaign decision (DEC-0117), which
reuses this script converted. Not decided today: what that campaign looks like.

### Alternative considered

Retire now: delete the script, unit, timer and the 66-test file. Rejected for today because it
ends the hot-swap option, and because the references are wider than the files: `weewx_monitor.py`
(campaign inhibit), `ops/tenant_mounts.py`, `ops/freeze_baseline.py`, `ops/campaign_analyze.py`,
`docs/CAMPAIGN-B-RUNBOOK.md` and five other test files name it, while heartofgold's
`host/install-weewx-privdrop.sh`, `host/tests/unit-privilege-lint-test.sh` and
`host/etc/marvin/heartbeat.conf` name the unit.

### Migration plan if retired later

1. File a heartofgold request: remove both unit files from `host/etc/systemd/system/`, drop the unit
   from the privdrop installer, lint test and heartbeat note, remove the deployed unit.
2. Then here: delete the script, unit, timer and `test_rx_experiment.py`; strip the monitor's
   campaign inhibit and the other references; move the runbook to `ARCHIVE/`; new DEC.

### Consequences

17 tests keep skipping while `SCHEDULE=` is empty, by design (DEC-0096), not by neglect.

## DEC-0242 — The NAS-LEASE courtesy yield is removed; `lease_dir` stays accepted and ignored (S207d)

**Status:** Accepted (owner in chat S207d: "Remove, key ignored") · **Date:** 2026-11-18 (S207d,
Opus 5.5) · **Answers:** #558 (S192a cruft audit, item 9) · **Retires:** DEC-0108's
`ops/nas_build.py`, DEC-0111's yield · **Applies:** DEC-0014 (No-Rewrite Rule: cause, alternative,
migration), DEC-0031/0046 (deploy layers), DEC-0045 (positive controls).

### Context

DEC-0111 gave `influx.py` an opt-in `lease_dir`: while another tenant's NAS-LEASE lease was held,
`post_interval` rose to 1800 s. Its one purpose was to protect NAS-hosted InfluxDB writes from a
concurrent heavy NAS job. DEC-0141 moved InfluxDB to marvin; since then weewx has no NAS I/O to
yield, and `/nas-lease` on marvin is an empty local directory (MARVIN-DEC-0063), so the code is a
permanent no-op. It still ships in the public `extensions/influx` release (`0.20+ws.2`) and in
prod's mounted `influx.py`. `ops/nas_build.py`, the holder side, carries a RETIRED banner since
DEC-0118. 26 tests pinned both (14 + 12).

Verified S207d on `dev`@`7d054b8` and on marvin (read-only): prod's mounted `influx.py` has `dev`'s
sha (`1c5fa931…`); the container bind-mounts the empty `/srv/docker/weewx/nas-lease` at
`/nas-lease`; the live `weewx.conf` and `weewx.conf.rx-baseline` both set
`[[Influx]] lease_dir = /nas-lease`.

**The finding that shaped the change:** `Influx.__init__` builds its thread with
`InfluxThread(queue, **site_dict)`, and `get_site_dict` passes every `[[Influx]]` key through. Deleting
the `lease_dir` parameter alone would make any config that still sets the key raise `TypeError` at
startup and stop weewxd. Prod's tenant root is a `dev` checkout and is the mount source, so a later
`marvinctl pull` plus restart would ship the new file whether or not the config was edited first.

### Decision

1. Remove the yield: `TENANT`, `LEASE_YIELD_POST_INTERVAL_S`, `_foreign_lease_active`, the
   `skip_this_post` override, the `lease_dir` thread parameter, and the now-unused `json` and
   `datetime` imports.
2. `Influx.__init__` pops `lease_dir` from the site dict and, if it was set, logs one INFO line
   (`lease_dir is no longer used and is ignored; remove it from [[Influx]]`). The key stays accepted
   and ignored permanently: one `pop`, and no adopter's config can break on it.
3. Delete `ops/nas_build.py`, `tests/test_nas_build.py`, `tests/test_influx_lease_yield.py` (git
   history keeps the method). New `tests/test_influx_lease_dir_ignored.py` (5 tests): a config with
   the key starts and logs one line, one without logs nothing, the thread itself still rejects the key
   (so the pop is load-bearing), the yield is gone. Positive control: `pop` → `get` fails 2 of 5.
4. The extension becomes `0.20+ws.3` (a patch on the `+ws.N` counter: no schema change, no consumer
   sees a difference). Release note: the yield is removed; `lease_dir` is ignored with a log line.

### Alternatives

- **Keep it, documented as on purpose for other adopters:** none are known, the lease protocol is
  this estate's own, and the code costs 26 tests and a misleading README bullet.
- **Remove and tolerate the key for one release only:** the later removal would crash any adopter
  config still setting it, for one saved line.
- **Remove with no tolerance, edit prod's config first:** depends on rollout order across two layers
  and owner gestures; any `pull` + restart in the wrong order stops prod.

### Migration (both layers)

- **Extension release:** after merge, tag `influx-v0.20+ws.3`; `.github/workflows/influx.yml`
  publishes the zip. The image bakes `influx.py` too (it ships with the next image; the mount wins in
  prod, CONSTANTS' deploy layers).
- **Prod's mounted `influx.py`:** nothing now (prod waits on DEC-0238's soak). It ships at the first
  `marvinctl pull` + `restart weewx.service` after the soak. Verify: sha = `dev`'s, the log shows
  `service version is 0.20+ws.3` and the `lease_dir ... ignored` line, uploads continue.
- **Prod's config:** then, owner-run, delete `lease_dir` from `[[Influx]]` in both the live
  `weewx.conf` and `weewx.conf.rx-baseline` (DEC-0080's two-copies hazard), restart; the ignored line
  is gone. Any order of these steps is safe: the old code with the key removed or the mount gone fails
  open, the new code ignores the key.
- **heartofgold (optional, theirs):** drop the `/nas-lease` bind mount from the weewx unit and
  remove the empty `nas-lease/` directory; a heartofgold CHANGELOG line then.

### Consequences

`influx.py` is about 50 lines shorter and holds no estate-specific protocol. CONSTANTS' `lease_dir`
row records the key as ignored until the config edit lands, then goes.

## DEC-0243 — The loopjson extension states WeeWX 5.0 and later, and CI proves every 5.x minor (S208)

**Status:** Accepted (owner in chat S208: "Yes, open the PR") · **Date:** 2026-11-20 (S208,
Fable 5.2) · **Answers:** the dashboard's Ask on ops#465 (the install-package investigation) ·
**Applies:** DEC-0211 item 6 (the CI proof), DEC-0045 (measure, do not assert).

### Context

`extensions/loopjson/README.md` said the extension works with any WeeWX driver and named no WeeWX
version. CI proved one combination: WeeWX 5.5.2 on Python 3.14 with the Simulator. An adopter of the
dashboard attaches to whatever stock WeeWX 5 their distribution carries, so the dashboard side asked
which versions the extension supports.

Measured S208, locally on macOS, with `scripts/prove_loopjson.sh` (`weectl station create`,
`weectl extension install` of the released 1.2.0 zip, a 20 s Simulator run, both files checked
against contract 1.2):

| Python | WeeWX versions, all passing |
|---|---|
| 3.12 | 5.0.0, 5.1.0, 5.2.0, 5.3.1, 5.4.0, 5.5.2 |
| 3.14 | 5.0.0, 5.1.0, 5.2.0, 5.3.0, 5.3.1, 5.4.0 |

### Decision

1. The README states the floor: WeeWX 5.0 or later, and names the versions CI runs.
2. A second job in `.github/workflows/loopjson.yml`, `weewx-range`, runs the build and the proof
   script on the first release of each older 5.x minor (5.0.0, 5.1.0, 5.2.0, 5.3.0, 5.4.0), Python
   3.14, `fail-fast: false`. The existing job keeps 5.5.2, the naming-rule tests, the Python 3.8
   checker run and the release step, and keeps its name.
3. No claim is made for WeeWX 4, for a Python older than 3.12, or for a driver other than the
   Simulator and Rtldavis. `extensions/influx` gets no range statement: it has had no such run.

### Alternatives

- **Turn the existing job into a matrix:** it renames the job, and the release step would run once
  per row on a tag.
- **State the range from the local run alone:** an assertion again the day a change lands.
- **Lowest and highest only:** five rows cost nothing on a public repository's runners, and a
  regression in a middle minor would otherwise go unseen.

### Consequences

Neither job is a required check (those are `secret-scan`, `lint`, `tests`), so a red row shows on
the PR without blocking it; read it before merging. A new WeeWX minor means moving the first job to
it and adding the old one here. The writer is unchanged and stays 1.2.0; the README line reaches
adopters of the zip at the next `loopjson` release.

## DEC-0244 — The image's starter runs the loop writer and DewpointCacher, the influx extension idles on replace_me, and the mount's bin/user imports (S209)

**Status:** Accepted (owner in chat S209: "Yes, write DEC-0244") · **Date:** 2026-11-20 (S209,
Opus 5.5) · **Answers:** #596, #597 · **Amends:** DEC-0240 (corrects its source file: the image
seeds `weectl`'s output, not `weewx.conf.example`; `replace_me` is now the method for `[[Influx]]`)
and DEC-0225 (what the seed writes) · **Ships in:** the next minor image (DEC-0222).

### Context

S208 measured the released `v2.4.0` image (`/opt/weewx-dist/weewx.conf`, read-only exec). The
starter a new install gets is written by `weectl station create` at build time, plus the upstream
rtldavis and this repo's influx extension installs and a few `sed` edits. `weewx.conf.example` is
never copied, so DEC-0240 fixed a file no image user receives.

- #596: the stock uploaders were already `enable = false`, and OWM, Windy, WeatherCloud and OgoXe
  are not in `restful_services`. `[[Influx]]` has `YOUR_INFLUX_*` values and no `enable` line, and
  WeeWX 5.5.2's `get_site_dict` reads a missing `enable` as on, so it ran and failed every interval.
- #597: `process_services` is the stock four. None of this repo's services runs: no loop feed, no
  wind filtering. The README and QUICKSTART call the feed half of the data contract.
- The `user` package: the image makes `user` a package in the venv so the patched driver beats the
  mount's stock copy (DEC-0031). That package hides the mount's `bin/user`, where
  `weectl extension install` puts a module, so an extension installed there is listed in
  `weewx.conf` and then fails to import (measured for `influx.py` at S169, `docs/GOTCHAS.md`).

### Decision

1. **Mount fallback.** The venv's `user/__init__.py` is now `user_init.py`, which appends
   `/opt/weewx-data/bin/user` to the package's `__path__` when that directory exists. The baked
   modules are found first, so the driver, services and uploaders keep winning (DEC-0031 holds); a
   module the image does not bake is found in the mount. One fix for every extension, not one COPY
   per file.
2. **Loop writer, on by default.** The build installs the `loopjson` extension the way it installs
   the influx one: `[LoopJsonWriter]` with the extension's defaults (`feed/loop-data.txt`,
   `feed/current.json`, relative to the data mount) and the writer last in `process_services`.
   `loop_json_writer.py` is also copied into the venv. It writes local files only.
3. **DewpointCacher, on.** Inserted after `StdWXCalculate`, before the writer. It needs no config
   and carries the wind and rxCheck filters the reference deployment relies on. The build asserts
   the final `process_services` line exactly, and fails otherwise.
4. **DavisPressureFetcher, off.** Baked as before but not in the starter: without WeatherLink
   credentials it logs an error at every start, which reads like a broken install. QUICKSTART says
   how to add it.
5. **`[[Influx]]` idles on `replace_me`.** `extensions/influx/install.py` writes `org`, `bucket` and
   `token` as `replace_me`; `influx.py` passes those three to `get_site_dict`, which skips the
   service while any is the literal `replace_me`. Not `enable = false`: `weectl` merges only keys a
   section lacks, so an `enable` line in the installer would land in a working config that has none
   and silently switch it off on a reinstall. With `replace_me`, a set value is never touched.
   This rides `0.20+ws.3`, which is not yet tagged; `VERSION` does not change.
6. **Checks on the file the image seeds.** `scripts/smoke_image.sh` (CI, every PR) seeds an empty
   directory and asserts with WeeWX's own `get_site_dict` that no `[StdRESTful]` section would post,
   that `process_services` ends with DewpointCacher and the writer, that a module dropped into the
   mount's `bin/user` imports while `user.rtldavis` still resolves to the venv, and that the
   Simulator run writes `feed/loop-data.txt` with no Influx errors. `tests/test_starter_services.py`
   pins the inputs offline (Dockerfile lines, installer keys, the package fallback with
   positive controls).
   `scripts/check_secrets.sh` allows `replace_me` as a whole-word placeholder value; holes 62 and 63
   in `scripts/test_check_secrets.sh` prove a run-on or prefixed literal is still caught.
7. **Text corrected.** `seed_config.py`'s message, QUICKSTART's "What next", the influx extension's
   README, the Dockerfile's HEALTHCHECK comment, and `tests/test_starter_uploaders_off.py`'s
   docstring, which now says it guards `weewx.conf.example` as the reference users copy from.

### Alternatives

- **Bake `weewx.conf.example` as the starter instead:** it is a full reference with every uploader
  and prod-shaped sections; a new install would carry config it never uses, and two sources for one
  starter is the drift #596 found.
- **A COPY into the venv per extension:** fixes today's two modules, and the next extension a user
  installs fails the same way.
- **Remove the venv `user` package and bake into `bin/user`:** an existing mount (prod included)
  keeps its own `bin/user`, so an upgrade would run the stock driver. DEC-0031 exists to stop that.
- **The loop writer behind a first-run variable:** the feed is half the contract and needs no
  credentials; off by default would leave the gap #597 found.
- **`enable = false` in the influx installer:** the reinstall hazard in item 5.

### Consequences

A new install writes the live feed from its first start and filters wind; nothing posts until
configured. Existing installs, prod included, keep their own `weewx.conf` (seeding never
overwrites), so nothing changes for them. Prod's mounts of `loop_json_writer.py`, `influx.py` and
`ogoxeUploader.py` cover the venv paths and still win. Its mount `bin/user` gains importability
only for names the venv lacks, and prod's config lists none it could not already import. User-visible to new
installs: a SemVer minor, ridden by the next minor image with DEC-0232/0235/0237/0240/0238. A Pi on
an SD card writes `feed/` on every loop packet; remove the writer from `process_services` to stop.

## DEC-0245 — #584: the driver nulls an ISS 10-minute gust that received wind cannot support (S211)

**Status:** Accepted design, not built (owner's menu choice in chat S211: "B: driver cross-check";
re-measure after a 25 mph wind event) · **Date:** 2026-11-21 (S211, Sonnet 5.5) · **Answers:** #584
· **Extends:** DEC-0224 (bounds only on `wind_gust_10`), DEC-0029 · **Ships in:** the next minor
image (DEC-0222) once built. Design and measurement: `docs/WINDGUST-PLAUSIBILITY-DESIGN.md`.

### Decision

Add option B of the design: the driver keeps a rolling maximum of **accepted** `wind_speed` over
11 minutes and, on a Type 9 frame whose `wind_gust_10` exceeds that maximum by more than
`max(10 mph, 50% of the gust)` with at least about 90% reception coverage, sets `wind_gust_10` to
None (honest null, DEC-0006) and logs a `rejecting implausible` line. It fails open: no judgment
until the window holds about 10 minutes of samples, and a low-coverage window passes the value. It
nulls `wind_gust_10` only; it is not frame-level proof (DEC-0054 stays as is). Config
`qc_wind_gust_10_margin`; `sensor_qc = false` turns it off with the rest. Baked driver change, so a
banner bump on the next minor image.

### Why

#584 is a bad ISS reading (Type 9 echoed 58 mph for ten minutes) while every received sample read
about 0; `windGust10` had bounds checks only. Measured on 24 days of the live archive, B's largest
real difference between `windGust10` and the rolling received maximum is +2 mph against #584's
about +58.

### Not decided

Option C (nulling our received gust when it beats `windGust10`, ERR-0012's class) is not chosen: it
reverses the owner's S187 call, and its margin is thinner (+26 for ERR-0012 against +8 for the next
case). The owner may revisit it.

### Conditions before the build

Re-run the design's §6 readout after the first wind event over 25 mph (the 24-day window tops out at
14 mph, so a squall's false-positive rate is unmeasured), and set the margin from it. Tests replay
#584's sequence and the 10-31 minute as positive controls, with a mutation check on the margin.

### Alternatives

Document only (A); B plus C; a dashboard-only guard (already covers ERR-0012's class, DEC-0427,
nothing for the feed, InfluxDB or other consumers).

---

## DEC-0246 — The estate versioning rule is adopted as DEC-0222 plus two additions (S211)

Date: 2026-11-23 (S211, Sonnet 5.5). Status: accepted; the owner accepted the estate rule on 2026-11-23, and this records weewx's adoption of it. Docs only.

### Decision

1. **DEC-0222 stands unchanged**: image tags are SemVer against what consumers read (the loop-JSON contract, the InfluxDB schema, the archive's column meanings, the documented run and mount layout). The estate rule (major: a consumer must act or something they rely on breaks; minor: a consumer gains something or a value's meaning changes; patch: everything else; the highest bump in a release wins; when unsure between minor and patch, minor) says the same.
2. **Added: a major release needs the owner's explicit yes to that number.** Patch and minor ride the owner's ordinary release approval. A 1.0.0-style promise ("strangers may rely on this; later breaks cost a major") is the owner's declaration, never reached by counting. This repo is already past 1.0, so the rule bites at the next major.
3. **Added: every release carries a one-line reason for its number**, in the release notes or the CHANGELOG entry.
4. **Unchanged from DEC-0222**: the driver (`0.20+ws.N`), the data contract (SemVer, DEC-0211) and the extension tags number separately, and a contract change sets the image's number only through its effect on the image's consumers. No past tag is renumbered; a published number is never reused.

### Why

The owner accepted one rule for the estate's releasing repos (ops#476); DEC-0222 already matched it, so this adds only the two missing gates. This repo is public, so the rule is stated here in full and needs no pointer elsewhere to be read.

## DEC-0247 — A failed thermistor decode is no reading, and message 9's gust is published only from the wind channel (S211)

Date: 2026-11-24 (S211, side session of an outside review, Sonnet 5.5). Status: accepted; the owner chose C2, C5 and C6 from the triage in chat. Driver only, no prod change; ships with the next minor image. Prod runs a digital outside sensor and an ISS that carries its own wind, so neither value change reaches it.

### Context

An unverified outside review of the public repo was triaged and reproduced (`BOOT.md` S211 notes). Three code findings were confirmed and built; the rest (burst-gate carry-over, rain cap vs elapsed time, the wall-clock time gate) were not.

### Decision

1. **C6, thermistor.** `calculate_thermistor_temp` returns None when the decode fails (raw 0 divides by zero; a 10-bit raw over 1001 takes the log of a negative resistance). It returned `DEFAULT_SOIL_TEMP` (24 C), and the analog outside-temperature path published that as `temperature` (`outTemp`), `temp_1` or `temp_2`, inside the QC bounds so nothing rejected it. The #221 guard (2026-08-19, `CHANGES-FROM-UPSTREAM.md` row 21) chose "log and degrade" to stop a crash; no DEC chose 24 C, and this amends that row: the no-crash property stays, the invented value goes. Rule, from DEC-0233 §0: omit rather than null or zero, and a published temperature is never a default. Every caller was traced:
   - Analog outside temperature (message 8): a None is skipped, so no key.
   - Soil temperature (message F, subtype 1): a None is skipped.
   - Soil moisture, which is compensated by that temperature (`lookup_potential`, factor 0.009): **no reading** when the thermistor is present but failed, rather than a moisture corrected for a guessed 24 C. A soil sensor with no thermistor (`pkt[3] == 0xFF`) is unchanged: the compensation temperature stays at the 24 C reference, as before, since there is no failure to hide.
   - Leaf temperature (subtype 2): a None is skipped.
   - Leaf wetness: **kept**. Its factor is 0.0, so the temperature drops out of the arithmetic; the 24 C reference stands in for the unused argument, and a failed thermistor costs only the temperature.
2. **C5, message 9.** `wind_gust_10` is set only when `data['channel'] == self.channels['wind_channel']`, the gate message 1's wind already has (#222). With the ISS carrying the wind (prod, `anemometer = 0`) nothing changes. With a separate anemometer the ISS's own message 9 is no longer published, and no other channel's can be. This is orthogonal to DEC-0245 (#584): that check runs on `wind_gust_10` after parsing and is neither built nor pre-empted here.
3. **C2, process sweep (a fix, not a choice).** `startup()` and `shutdown()` guard `os.kill` per PID (`OSError`), so a PID that exits between `pidof` and the kill no longer skips the rest or, in `shutdown()`, the owned child's kill, wait and reap.

### Emitted values by user type

- Digital outside sensor, ISS-only wind (prod and almost every user): no change.
- Analog outside sensor (older ISS), on a frame whose thermistor fails to decode: no `outTemp` instead of 24 C.
- Leaf/Soil station, failed thermistor: no soil or leaf temperature; no soil moisture (soil only); leaf wetness unchanged.
- ISS plus a separate anemometer transmitter: no `windGust10` from the ISS's message 9.

### Why

A weather value that is not a measurement must not reach a consumer looking like one. The tests (`tests/test_dec0247_c2_c5_c6.py`, `tests/test_crash_guards.py`) fail on the old driver and pass on this one.

## DEC-0248 — The rain cap stays at 16 with DEC-0056's evidence corrected; confirm-on-reject is the direction (S211)

Date: 2026-11-24 (S211, Opus 5.5). Status: accepted (owner's menu choice: "A now, then C"). **Amends DEC-0056.** No code and no emitted value changes. Design and measurements: `docs/RAIN-CAP-DESIGN.md`.

### Context

An outside review (finding C3) showed that the cap ignores elapsed time: counts 20, 40, 41 book 1 tip, and a reset from 112 to 0 books 16. Both reproduce.

### Decision

1. **`MAX_PLAUSIBLE_TIPS` stays 16.** DEC-0056's claim that 16 is safe at every gap length the station has shown is withdrawn. Over 2026-05-19 to 11-24 (266,201 records, 23.64 in) the wettest minute held 10 tips (DEC-0056: 7), two minutes 19 (12), three 26 (16) and four 34 (23), and 25 archive gaps over 90 s had rain within 15 minutes. The claim is now: a loss needs a storm like 08-05's to meet a live gap of about two minutes or more, which is rare, logged at ERROR, emailed, and repairable from the console.
2. DEC-0056's tripwire and revisit trigger stand: a rejection on a wet day reopens this.
3. **The direction is confirm-on-reject with an elapsed-time check** (design §6), not the time-aware cap, which raises what one corrupt reading can book from 0.16 to 0.30 in. It ships in its own minor after the post-soak image, so its effect on rain can be judged alone. The build, and the catch-up cap with its `[StdQC]` consequence, need the owner's yes.

### Why

No rain loss is shown: 31 days of logs hold no counter rejection. That is weak, since little of that time had heavy rain and the summer logs are gone, so the cap's safety cannot be claimed from it either way. Confirmation uses what a real counter move has and a random corruption almost never has: it persists.

---

## DEC-0249 — Confirm-on-reject is built, with a catch-up cap of 45 tips and `[StdQC]` rain at 0.6 in (S212)

Date: 2026-11-25 (S212 side session, Opus 5.5). Status: accepted (owner's menu choice: "45 tips (Recommended)"), built on a held branch, merged to `dev` in S218 after the post-soak image (v2.5.0). **Executes DEC-0248; amends DEC-0056 and DEC-0218.** Design, model, rollout and release note: `docs/RAIN-CAP-DESIGN.md` §6 to §8.

### Decision

1. **The rules are §6's, unchanged.** A is the last accepted count, P the reading rejected just before n. If n is accepted against P and not against A, book `(n - A) mod 128` when P and n are at least 2 s apart, the total is at most `elapsed_s / 4 + 1` since A, at most 45, and P is not 0. If any fails, book what was booked before. No reading is accepted or rejected differently.
2. **`rain_catch_up_tips()` is a pure function** beside `rain_tips_with_anchor()`, which is untouched; the driver supplies the two intervals. Times are `time.monotonic()`, stored beside `last_rain_count` and `last_accepted_rain_count`, set and cleared with them. A co-rejected frame (DEC-0054) sets none of the four.
3. **The catch-up cap is 45.** 45 plus the wettest minute on record (10) is 0.55 in, inside a 0.6 in `[StdQC]` limit that still refuses a 64-tip flip with a 0.01 in bucket. One corrupt reading alone still books at most 16.
4. **`[StdQC]` rain goes 0.3 to 0.6 in `weewx.conf.example` only.** The image's starter is `weectl station create`'s output, whose limit is stock WeeWX 5.5.2's `rain = 0, 10, inch`; nothing in the repo set 0.3 there (DEC-0244), so it is left. Prod's live conf and `weewx.conf.rx-baseline` are owner-run at rollout (§7).
5. **One INFO line per catch-up** with A, P, n, the total and the elapsed time. It does not contain the monitor's marker, so it sends no email. The ERROR line and email on P stay. The email's text changes (owner: "C3 session fixes it"): it sends the reader to `weewx.log` for the DEC-0249 and DEC-0218 lines before any hand correction, so a booked catch-up is not added twice. It can go out before the next reading and beside an older image, so it never says which happened. Marker, matching, cooldown and state are unchanged.
6. **Its own minor**, after the post-soak image: emitted rain values change (DEC-0222, DEC-0246).

### Evidence

`tests/test_rain_catch_up_dec0249.py`. Against the functions as built, every figure in §6's table reproduces at 20, 30 and 45: 1,818,624 triples, 0 verdicts changed; 45,339 bookings changed at 45; 10,668 of 10,752 real 17-to-45-tip jumps exact, none before, and the 84 misses are the ones that land on 0; 241,536 glitch-then-true-count cases all right; 0 reset phantoms with the zero rule, 29 without. On the old driver 23 of the 39 tests fail, the loss sequences by exactly the tips lost (`20, 40, 41` books 1, not 21). Each of the four conditions, dropped or moved by one, is caught, as are a wall clock, an anchor time that never moves or moves on a reject, and a catch-up tried on a recovered reading.

### Who sees a change

- **Any station with a rain-counter gap of 17 to 45 tips:** that rain is booked, in the minute it was confirmed. Before, it was lost. Everyone else: nothing.
- **Adopters who copied `weewx.conf.example`:** `[StdQC]` stays 0.3 until they edit it. A catch-up of 31 to 45 is then nulled, as it was before. One of 30 or less that takes its minute over 0.3 nulls that minute's `rain`, other tips included: the reason to edit.
- **Seeded installs:** stock's 10 in, no edit needed.
- **0.2 mm bucket with the 0.6 limit:** a 64-tip flip is 0.50 in and no longer stops at `[StdQC]`. The driver's filter still rejects it.

### Not addressed

Two corrupt readings that agree; a reset first heard off 0; the reset phantom from 112 to 127 (option D); tips that fall during a restart. Times are processing times, since frames carry no arrival stamp (§6).

## DEC-0250 — The RX campaign apparatus is retired; the driver's hot-swap stays (S213)

**Status:** Accepted (owner's menu choice, S213) · **Date:** 2026-11-26 (S213) · **Answers:** #553 ·
**Supersedes:** DEC-0241 · **Applies:** DEC-0014 (No-Rewrite).

### Context

DEC-0241 kept the apparatus because a gain campaign might reuse the script with the hot-swap. Gain
has been settled at 372 since DEC-0125, no campaign has run since DEC-0096, and the next radio
experiments (DEC-0236's run, then #586) use a second receiver, not prod restarts. On marvin (read
S213 with `marvinctl --tenant weewx`) the deployed unit is disabled and its `ExecStart` target,
`/srv/docker/weewx/rx_experiment.sh`, does not exist, so the unit could not run if started.

### Decision

Move verbatim to `ARCHIVE/rx-campaign/`: `ops/rx_experiment.sh`, `ops/weewx-rx-experiment.service`,
`ops/weewx-rx-experiment.timer`, `tests/test_rx_experiment.py` and `docs/CAMPAIGN-B-RUNBOOK.md`.
`tests/test_smtp_tls_verification.py` loses the script's starttls test and its positive control;
the monitor's checks stay. Kept: the driver's hot-swap (DEC-0117, off unless configured, useful
on a dev receiver), `weewx_monitor.py`'s `campaign.inhibit` (a generic deliberate-restart
inhibit), and `ops/freeze_baseline.py` and `ops/campaign_analyze.py`, which read old logs.

### Alternatives considered

- Retire the hot-swap too: changes the baked driver for no consumer gain, and #586 can use it.
- Keep (DEC-0241): leaves 17 permanent skips and a reference unit for a script that is gone.

### Migration and order

DEC-0241 planned heartofgold first. This repo moves first because nothing here reaches marvin
until a `marvinctl pull`, and none is allowed before the soak ends (DEC-0238, 12-04). Then:

1. heartofgold (ops issue): remove both unit files from `host/etc/systemd/system/`, the deployed
   unit and timer, and the entries in `install-weewx-privdrop.sh`, the privilege-lint test and
   `heartbeat.conf`. The root-owned `monitor.env` symlink kept for this script can go with them.
2. Here, after step 1: drop `weewx-rx-experiment.service` from `ops/tenant_mounts.py`'s `OWN_UNITS`.
3. Owner, any time after the soak: delete `weewx.conf.rx-baseline` and `rx_experiment.state` from the
   tenant root, and `CONSTANTS.md`'s "+ baseline" notes go (the two-copies hazard, DEC-0080, ends).

### Consequences

The test count drops by 68 (66 + 2); the 17 permanent skips are gone. Rollback is `git mv` back.

## DEC-0251 — Message 9's 10-minute gust goes through the Envoy speed correction (S214)

**Status:** Accepted (owner's menu choice, S214: fold into v2.5.0); built S214 · **Date:** 2026-11-30
(S214, Opus 5.5) · **Answers:** #620 (dashboard S470) · **Ships in:** v2.5.0 (baked driver layer,
DEC-0031) · **Applies:** DEC-0224 (`windGust10`), DEC-0247 (the wind-channel gate) · **Records:**
ERR-0013 · **Touches prod:** nothing until v2.5.0 is released.

### Context

Every wind speed the driver publishes goes through `calc_wind_speed_ec(raw_mph, raw_angle)`, the
Envoy's correction table. Message 9's gust did not: `data['wind_gust_10'] = gust_raw * MPH_TO_MPS`.
The table adds +1 mph at almost every angle from raw 6 to 19 mph and 2 to 5 mph at some angles above
that, so the archive's per-minute `windGust` sat about 1 mph above the ISS's own 10-minute maximum,
which a true 10-minute maximum cannot do. The dashboard measured it over 1,440 rows (24 h to
2026-11-26 11:38 ET): exact agreement 14 % as stored, 79 % with +1 above raw 7, and a mean excess of
about +1.0 mph in every bin from raw 6 to 20. An offset at the table's boundary, not a ratio.

### Decision

1. The gust is stored as `round(calc_wind_speed_ec(gust_raw, pkt[2])) * MPH_TO_MPS`, the same form
   as message 1's `wind_speed_ec`.
2. The angle is `pkt[2]`, the packet's current raw direction (every Davis packet carries it). The
   gust has no angle of its own; between raw 7 and 19 the table is +1 at almost every angle, so the
   input matters only above that.
3. The DEC-0247 channel gate and the (0, 0) no-sensor frame are unchanged.
4. Archived and InfluxDB values from 2026-10-28 (DEC-0224) to v2.5.0's prod start stay raw for now
   (ERR-0013). Whether to backfill is a separate decision after the release: the archive has only a
   1-minute vector-mean `windDir`, not the packet's raw angle, so a backfill would be exact below raw
   20 mph and approximate above it, and InfluxDB would need the same pass.

### Consequences

- One raw value, one corrected value: the gust and the speed agree for the same raw bytes (tested
  across a speed × angle grid).
- `windGust10` reads about 1 mph higher from v2.5.0 on, a step in the series that ERR-0013 dates.
- #584's design (DEC-0245, check B: `windGust10` against received wind) loses a 1 mph systematic bias
  between its two inputs; its readout should use post-release data or add the table to older rows.

### Alternatives considered

- **A flat +1 mph above raw 6:** matches the dashboard's bins but drops the angle dependence above
  raw 19, where the table is +2 to +5 at some angles.
- **Fix it in the dashboard:** the dashboard is Davis-agnostic (dash DEC-0435), and the archive,
  InfluxDB and every other reader would still carry the raw value.
- **Correct with the last message-1 angle:** state across packets for no gain; `pkt[2]` is the same
  quantity from the same packet.

## DEC-0252 — Backfill message 9's Envoy correction into stored `windGust10` (S217)

**Status:** Accepted (owner's go, S217); built S217 (#637); applied 2026-12-04 at 12:03 PM ET, 10,669 rows changed in both stores, PASS, both stores read back independently · **Date:** 2026-12-04 (S217) · **Answers:** #620 · **Applies:** DEC-0251, DEC-0224, DEC-0232, DEC-0032, DEC-0025 · **Records:** ERR-0013 · **Touches prod:** the archive and InfluxDB on marvin, no restart, no image change (DEC-0236's window is untouched).

### Context

DEC-0251 left the stored values raw and made the backfill a separate decision. The archive holds 33,788 `windGust10` rows from 2026-10-28 12:30 to 2026-12-02 22:08 ET (the last before v2.5.0's start), whole-mph, US units; InfluxDB holds the same values as `windGust10_mph`. DEC-0251 said a rule on the value alone is exact below raw 20 mph. That holds only where the angle does not matter: raw 7 to 19 mph is +1 at about 87% of angles and +2 to +4 near the table's south corner.

### Decision

1. Each row's target is `round(calc_wind_speed_ec(raw, raw_angle(angle)))`, using the driver's function imported in the container, never a copy; a three-probe self-check refuses a stand-in. The angle is the `windGustDir` of the strongest per-minute `windGust` among the record and the nine before it (the ten minutes the ISS maximum covers); else the record's `windDir`; else, with no direction at all (272 calm rows), raw plus the table's most common offset for that raw.
2. The rule was chosen by measurement, not argument. Against the largest `windGust` in each window (windGust is already corrected), over 13,015 rows with a window gust of 5 mph or more, equal / below / above: raw 24/72/4%, flat +1 from raw 6 66/18/16%, table at `windDir` 57/27/16%, **table at the gust's direction 70/18/12%**. Post-v2.5.0 rows, the real thing, score 57/26/16% (228 rows).
3. Error bound: the table's spread over the chosen angle plus or minus 12 raw-angle units (about 17 degrees) is 0 for 79% of rows, 1 mph for 19%, 2 mph for 1.6%, 3 mph for one row.
4. Only `windGust10` changes in the archive (no column derives from it); `archive_day_windGust10` is rebuilt for 2026-10-28 to 2026-12-02, with weectl given `TZ=America/New_York`. InfluxDB gets the same field at the same series key and timestamp, plus a sparse float `windGust10_ec_qc = 1` on changed points (DEC-0032's `rain_qc` shape). It is a new name because InfluxDB types a field per shard and an earlier attempt's integer `windGust10_qc` collided with the float one.
5. Snapshot before any write: an integrity-checked SQLite online backup and a CSV of every affected row's original and target, under `weewx-data/corrections/err0013/`, never overwritten. Targets always derive from the saved originals, so the script is safe to re-run, and `--revert` restores them. InfluxDB is written before the archive. Archive cells match their original within 1e-6 (7,531 stored cells carry unit-conversion residue); a cell holding neither original nor target rolls back the whole transaction.
6. Validate before the run that counts: the whole apply, re-run, revert and re-apply were rehearsed on an SQLite backup of the live archive with the real weectl (all PASS). That rehearsal found the time-zone fault in item 4 before prod did.

### Consequences

- `windGust10` is continuous across the v2.5.0 boundary within the stated bound; #584's readout can use the whole history.
- A corrected value is an estimate of what v2.5.0 would have stored, not the ISS's raw packet; the raw values live in the snapshot CSV and ERR-0013.
- The loop feed (immutable) and external uploaders are untouched; no uploader sent `windGust10`.
- Four apply attempts failed before the fifth passed (InfluxDB 404 read, two field-type 422s, float residue in the archive match). None moved the archive. The lesson, kept in the design note: rehearse a prod data write on a copy of the real data first.
- Not read back: the `windGust10_ec_qc` flag, and whether the second attempt left integer `windGust10_qc = 1` points in InfluxDB (the dashboard proxy serves canonical fields only).

### Alternatives considered

- **Flat +1 from raw 6:** 66% agreement against 70%, and wrong by up to 3 mph at the south corner.
- **The table at the record's `windDir`:** the vector mean of a minute; 57%, worse than flat.
- **Leave it, date the step (ERR-0013 as written):** cheap, but every `windGust10` chart and the #584 readout carry a 1 mph step for five weeks.
- **Rewrite from message-1 data:** no raw message 9 was archived; nothing to rewrite from.

---

## DEC-0253 — When no session is owed: records, null watch reads and the session number (ops#510)

**Status:** Accepted (owner's yes, 2026-12-08) · **Date:** 2026-12-08 (S222) · **Amends:** DEC-0052, DEC-0112 · **Adopts:** OPS-DEC-0275, OPS-DEC-0276

### Context

HLF measured that most of its sessions only recorded facts, and ops counted 48% of weewx's `S<n>` commits over 30 days as docs-only (an upper bound: design documents count). `CLOSEOUT-TEMPLATE.md` §When no session is owed offers each repo three rules (ops#510).

### Decision

Adopt all three as written, with OPS-DEC-0276: `dev` is PR-protected, so after a merge a record is an issue comment and the `BOOT.md` line rides the next PR. The rules' text is in `CLAUDE.md` §Session ritual. A watch with no issue logs its dated line in `BACKLOG.md`.

### Consequences

- Fewer numbered sessions and fewer closeout PRs. `BOOT.md` can trail a recorded fact until the next PR; the issue comment is the record meanwhile.
- Unchanged: the green gate, pause-before-commit, the second read, the append-only decision log and BOOT's cap.

### Alternatives considered

- **Decline:** keeps one pointer that never trails, at the cost of a session and a PR for each recorded fact.

---

## DEC-0254 — Message 9's gust is corrected at its own direction (S228)

**Status:** Accepted (owner's yes in chat, S228); built S228, not released · **Date:** 2026-12-15 (S228, Fable 5.2) · **Answers:** #668 · **Amends:** DEC-0251 item 2 (the angle) · **Applies:** DEC-0224, DEC-0247 · **Ships in:** the next image (baked driver layer, DEC-0031) · **Touches prod:** nothing until then.

### Context

DEC-0251 corrected the gust with `pkt[2]`, the vane's direction in the packet that delivered it, because message 9 was believed to carry no direction for the gust. The ISS repeats a gust for up to ten minutes, so its corrected value moved with the vane (#668).

Message 9 does carry it: `pkt[5]`'s low nibble. Source: the `debug_rtld = 2` `data:` lines in prod's log, 2026-12-04 to 12-13 (298,080 frames).

- Of 268 gusts of raw 7 mph or more whose received frame pins one sector, the nibble equals that frame's raw direction >> 4 in 258 and is within two sectors in all 268.
- It never changed within a held gust (0 of 633, raw 5 and up).
- kobuki's VPTools `AnemometerTX` sketch documents the field, rounded as `(dir + 8) >> 4`; these frames fit a plain `>> 4`. dekay's protocol wiki says message 9 has no direction, which these frames contradict.

The high nibble is the gust's age in 20-packet periods, 56.25 s for this transmitter ID, not in minutes. #668's proposed lookup by minute would have searched the wrong frames at high ages.

### Decision

1. The angle is the middle of the gust's own sector: `round(calc_wind_speed_ec(gust_raw, (pkt[5] & 0xF) * 16 + 8))`.
2. The DEC-0247 channel gate and the (0, 0) no-sensor frame are unchanged. The `W10=` debug line gains `gust_sector_raw`.

### Why

Replayed on the same frames. "Exact" is agreement with the correction of the received frame that carried the gust, for gusts that have one.

| Angle | Raw 7 to 9 | 10 to 13 | 14 and up | State needed |
|---|---|---|---|---|
| Current vane (DEC-0251) | 73% | 79% | 93% | no |
| #668's fallback, the matched frame held out | 74% | 79% | 97% | yes |
| **The gust's own sector** | 85% | 94% | 97% | no |
| Strongest received wind in 11 minutes | 91% | 98% | 100% | yes |

Held gusts of raw 3 and up that changed value: 303 of 1,248 before, 0 after.

### Is the table the right one?

The question was whether the Envoy table belongs to a Vantage Vue. Most likely it is the VP2 one. Davis's VP2 console manual ships with large cups and tells Vue owners to choose OTHER; wxforum users report that LARGE applies a correction by direction and speed and OTHER none. A table that varies with direction fits LARGE. Not proven: the Envoy's cup setting when kobuki extracted the table (weewx-meteostick PR 5, 2016) is not recorded, and wxforum topic 21967 could not be read in full (bot check). An older Davis table for three directions, in a VPTools fork, does not match this one. The table reproduces a Davis receiver's display, not the true wind. The sector itself was measured on this station's VP2 and does not depend on the answer; on a Vue it is unverified.

### Consequences

- A held gust keeps one value. A 10-minute maximum of `windGust10` is no longer picked from several corrections.
- In sectors 7 and 8 (raw 112 to 143, about 160 to 200 degrees) the table is steep: the middle can read up to 4 mph high at raw 20 and 5 at raw 30. Elsewhere the error is 2 mph or less up to raw 30.
- Values stored from v2.5.0's start (2026-12-02) until the release carry the old angle. No backfill is decided.
- DEC-0245 stays unbuilt and unchanged. Its design measured a largest difference of +2 mph, per minute and mostly on uncorrected gusts; per message on these frames it is +7 before this change and +6 after. Re-measure before fixing the margin.

### Alternatives considered

- **Hold the first angle while the gust is unchanged:** stops the wobble, but holds an arbitrary angle (72%, 77%, 94%).
- **Strongest received wind in 11 minutes:** slightly more exact, at the cost of state across packets and a restart case, for 1 mph.
- **#668's lookup by age, with the sector as the fallback:** exact for the 229 of 330 frames at raw 14 and up that have a match; the same state cost. It stays available if southerly strong wind ever matters.

## DEC-0255 — A Vantage Vue gets raw wind through `anemometer_type` (S228)

**Status:** Accepted (owner's "yes, build it" in chat, S228); built S228, not released · **Date:** 2026-12-15 (S228, Fable 5.2 design, Sonnet 5.5 build) · **Applies:** DEC-0251, DEC-0254 · **Ships in:** the next image (baked driver layer, DEC-0031) · **Touches prod:** nothing; the default is today's behavior.

### Context

`parse_raw` applied `calc_wind_speed_ec` (the Envoy table) and the Vantage Pro direction formula to every ISS and computed `wind_dir_vue` without using it. The README lists the Vue as supported. On a Vue that adds about 0.9 to 1.6 mph to speeds of 7 to 30 mph (up to 5) and misplaces direction by up to 7 degrees.

### Evidence

- Speed (strong): Davis Serial Protocol v2.6.1, EEPROM 195, cup size 3 = "other (no speed correction applied by console)"; the VP2 console manual says OTHER for a Vue. Meteobridge's release notes agree; nathanmsmith/rtldavis (tested on a Vue) and carluccio.de use the raw byte.
- Direction (good, not proven): the Pro formula maps 1..254 to 9..351 degrees to skip a potentiometer's dead band; the Vue has a magnetic encoder. dekay and Luc: `raw * 1.40625 + 0.3`; kobuki: 9 bits, within 0.4 degrees of it; nathanmsmith: `raw * 360 / 255`, within 1.1 degrees. No source pairs raw Vue frames with a console reading.
- A Vue cannot be detected from the stream: prod's VP2 sends the "Vue only" message types 2 and 7 (507 and 488 on 2026-12-07).

### Decision

1. `[Rtldavis] anemometer_type = vp2 | vue`, default `vp2`; env `RTLDAVIS_ANEMOMETER` seeds it on a first start. Anything else stops the start. `vue` with a nonzero `anemometer_channel` logs an error (that channel is a transmitter kit, a Pro anemometer).
2. `vue`: `wind_speed` and `wind_gust_10` are the raw mph; `wind_dir` is `raw * 1.40625 + 0.3` (8 bits, not kobuki's 9: bit 1 of byte 4 is not settled).
3. Unchanged for both: the calm gate (raw speed 2 or less with direction 0), QC bounds and delta, the channel gates.

### Consequences and risks

Switching steps the history: about 1 mph lower above 6 mph, direction up to 7 degrees different, no backfill. A Vue owner who never sets it keeps today's values (README and QUICKSTART say so). Raw direction 0 on a Vue (north, or no reading) is unresolved; above 2 mph it reports 0.3 degrees. Nothing here was checked against a Vue console: one Vue owner's hour of `debug_rtld = 2` plus console readings at several directions would close it.

## DEC-0256 — A marvin outage is bridged by a lifeboat on Foundation (S229)

**Status:** Accepted (owner's answers in chat, S229: approve the design, keep the kit staged, post as prod does); built S229, not run on either box · **Date:** 2026-12-18 (S229, Fable 5.2) · **Answers:** `eaglehunt-ops#553` (weewx's ask) · **Applies:** DEC-0008, DEC-0012, DEC-0115, DEC-0237, DEC-0238 · **Waits on:** ops' `OPS-DEC-0188` amendment and heartofgold's stick-move step · **Touches prod:** nothing until the owner runs `ops/lifeboat.sh leave`.

### Context

marvin's NVMe needs a firmware flash (heartofgold): hours of marvin down, up to a day if it has to be rebuilt. Since 2026-09-05 Foundation holds nothing weewx uses (`OPS-DEC-0188`). The owner settled on `ops#553` that Foundation's hardware and its Container Manager can run the stack and that, for a planned outage, the prod v3 and its antenna move to Foundation's front USB port (`1-3`). Not asked: the dashboard, InfluxDB or other tenants on Foundation.

### Measured (2026-12-18)

- Foundation: amd64, DSM 7.3.2, Container Manager present, no container running, newest weewx image `v2.4.0`, port `1-3` holds the V4L.
- Docker Hub `:v2.6.0-amd64` is index `586d30c5…`, equal to marvin's `:marvin-live`.
- Prod: seven mounts, 70 to 80 MiB of memory, an 84 MB archive, InfluxDB and the dashboard's proxy both on marvin.
- weewx 5.6.0 backfills the daily summaries at start from `lastUpdate` (`engine.py:734`). marvin's nightly `weewx.sdb.bak` is a SQLite Online Backup.

### Decision

1. **Image:** `:vX.Y.Z-amd64` from Docker Hub, the release prod runs, pulled ahead of time.
2. **Kit:** the live config, an archive copy and the four mounted files go from marvin to Foundation as one stream through the owner's Mac (one privileged hop out of marvin, the admin alias into Foundation), never to disk on the Mac, a share, or git. While prod runs, the archive copy is the nightly dump, so prod's live database is not opened. The kit stays staged on Foundation, root-only, between outages.
3. **Container:** `MARVIN-DEC-0229`'s confined shape (`--user 0 --cap-drop ALL`, `no-new-privileges`, one device node, capped json-file log, `docker kill`) with a 512m memory cap and two departures: the default bridge network, and `--restart unless-stopped`.
4. **Config:** two line-level edits on Foundation's copy only: gain 372 to 496, `[[Influx]] enable` to false.
5. **Way back:** insert into marvin's archive only the rows newer than its last record; start prod once; refill InfluxDB with `ops/backfill_container.py` over the merged window.
6. **Owner steps:** `ops/lifeboat.sh`, one command per step, at most one privilege prompt each.
7. **Rehearsal:** the same container shape against the V4L with `--network none`.

### Why

- **The stick is the interlock.** One receiver means the two boxes can never both record, so the merge never has to reconcile overlapping rows. The strictly-newer rule turns that into a check: an older row marvin lacks stops the merge (exit 3) instead of being inserted under summaries that would then be stale.
- **Seeding with marvin's archive** keeps day totals (rain since midnight, highs and lows) right in the loop file and the uploads. An empty archive would restart them at the lifeboat's first record.
- **InfluxDB off, not left failing:** the store is unreachable for the whole window, and the archive is its source of truth afterward (DEC-0141's rule).
- **Bridge network:** the owner chose to keep the public feeds at prod's cadence. `--network none` would also stop the barometer fetch.
- **A standing kit** makes an unplanned outage recoverable without a restore step first. Foundation already holds the same config in marvin's nightly backups.

### Rejected

- **A row-level reconcile of both archives** (insert whatever is missing, then `rebuild-daily`): more machinery for a case the interlock rules out.
- **Copying the whole archive back over marvin's:** it loses anything marvin recorded after the seed, which is exactly the unplanned case.
- **The `marvin-data` share as transport:** it would park a credential-bearing file on a share whose root-squash behavior is not measured.
- **The V4L as the lifeboat's radio:** the owner's call on `ops#553`; the prod stick and antenna move.
- **A dashboard read path on Foundation:** not asked, and the dashboard repo's call.

### Consequences and risks

Nobody is paged during the window: the monitor is a marvin daemon. Unverified until the real outage: the v3 at 496 on Foundation, live uploads from the bridge, Docker's restart across a re-enumerated stick, and the first real merge plus refill. The runbook lists them.

---

## DEC-0257 — The windGust10 support check is built, with a gap limit and no 25 mph gate (S231)

**Status:** Accepted (owner's yes in chat, S231: "Build it"); built S231 (#687), not released · **Date:** 2026-12-21 (S231, Opus 5.6) · **Answers:** #584 · **Amends:** DEC-0245 (its build conditions) · **Applies:** DEC-0006, DEC-0135, DEC-0254 · **Ships in:** the next minor image

### Decision

DEC-0245's rule and margin stand: null `wind_gust_10` when it beats the strongest accepted wind of the last 11 minutes by more than `max(10 mph, 50% of the gust)`. Three conditions change:

1. **The 25 mph trigger is dropped.** 2026-11-26 reached 26 mph. Those gusts were stored uncorrected; giving each of 25 mph or more the largest correction the table allows bounds the real difference at 8 mph, against a threshold of at least 12.5.
2. **New: no judgment while the window holds a reception gap over 15 s.** On 2026-07-04 the wind rose from 3 to 24 mph within one minute; losing that minute still leaves 91% coverage, enough to null a real gust.
3. **Repeats suppressed by DEC-0135 count as received wind.** They are 27% of our frames; without them 9,514 of 9,742 gusts fall under the coverage limit and are never judged.

### Evidence

298,080 prod frames (12-04 to 12-13) replayed through the shipped code: 9,689 gusts judged, 0 rejected, largest difference +4 mph. The same windows given a false 58 mph gust: all rejected. Both of #584's reports (58 and 117 mph) are nulled. 17 of the 22 new tests fail on the old driver.

### Consequences and risks

- A received spike of 44 mph or less from calm passes the 20 m/s step limit and so supports its own gust.
- Real gusts above 26 mph are unmeasured. An adopter reports that Davis's console applies its own rule before it accepts a Type 9 gust; if that rule becomes known, weigh it against this margin.

---

## DEC-0258 — No Go patch for a dead sample stream; the driver acts on librtlsdr's own line (S231)

**Status:** Accepted (owner, with the S231 closeout); built S232, in prod with v2.8.0 since 2026-12-21 · **Date:** 2026-12-21 (S231, Opus 5.6) · **Answers:** DEC-0237's optional follow-up (#579) · **Design:** `docs/DECODER-EXIT-DESIGN.md`

### Decision

Do not patch the decoder to exit when `ReadAsync` returns. Instead, with the next driver edit, when the current child's stderr carries `cb transfer status:`, the driver logs it as an error and ends the child, so the loss becomes a counted decoder exit under DEC-0237. The Dockerfile checks that the built library still holds that string.

### Why

- Both options cut recovery from a lost dongle by about 3.5 minutes (computed). The driver change needs no sixth carried patch.
- Today a dead USB stream is logged as `RF class`; this names the real cause.
- In a harness (the real decoder, a stub librtlsdr) neither option counted an RF-dead episode (DEC-0081) as an exit.

### Consequences and risks

It depends on librtlsdr's wording. A `ReadAsync` that returns without the line still waits for the 150 s timer. Nobody has unplugged a real dongle. Revisit the Go patch if upstream asks for it, or if a log shows that silent return.

---

## DEC-0259 — A wind reading is dropped only when the station's own stored gust contradicts it; a lone spike is flagged, not dropped (S233)

**Status:** Accepted (owner's "Agree" in chat, 2026-12-22); built S233, in prod with v2.9.0 since 2026-12-25 · **Date:** 2026-12-22 (S233, Opus 5.6) · **Prompted by:** #584, ERR-0012, ERR-0014 · **Adds to:** DEC-0257 (unchanged) · **Applies:** DEC-0006 · **Leaves alone:** DEC-0029's wind step limit · **Design:** `docs/DAVIS-PARITY-DESIGN.md` §3.3

### Decision

The owner's guidance: be wary of excluding transient gusts. When in doubt, keep the gust.

1. **Drop on contradiction.** A received wind reading that rises sharply (8 mph or more, with the last accepted reading under 40% of it, no packets just missed, and not already covered by a stored gust from the last two minutes) is held until the station's next message 9. If that stored gust is lower than the reading, the reading is dropped. Otherwise it is published. After two minutes without a message 9 it is published.
2. **Flag, never drop, on shape.** A published reading of 8 mph or more whose neighbors on both sides are under 40% of it is marked with a log line. No new field in the data contract until someone needs one.
3. **A held reading confirmed after its minute ends goes into the next record.** The archive record is never held open.
4. **The 20 m/s wind step limit (DEC-0029) stays** until this rule has been tested in stronger wind.

### Evidence

298,080 prod packets (2026-12-04 to 12-13), and a prototype outside the driver:

- The stored gust was never below a sample received in the 500 s before it: 8,093 comparisons.
- No real reading was dropped. 65 were held, on 25 occasions, half for 31 s or less.
- False samples of 12 to 117 mph that the stored gust did not share: at least 96% dropped at every size, one packet or two in a row.
- One of the strongest real gusts (20 mph; the peak was 21) was one packet long, so shape alone is not proof.

### Rejected

- **Dropping a lone spike on its shape:** "8 mph above both neighbors" deletes that real gust.
- **Holding the archive record open** for a late confirmation: it delays every other reading.
- **Replacing the step limit now:** it is the only thing stopping large false readings that the station confirms.

### Consequences and risks

- The 12-03 false gust (ERR-0014) would still be published, with a flag: the station confirmed it.
- The 40% was chosen after seeing the data. Nearly all the strong gusts came from one day and peaked at 21 mph. Test on new packets from a windier day before prod.
- A damaged low stored gust could drop a real reading. None seen.

---

## DEC-0260 — The Raspberry Pi test bed runs in stages: the Davis station, then a 433 MHz station, then the whole stack on one Pi (S236)

**Status:** Accepted (owner's yes in chat, 2026-12-23); nothing built · **Date:** 2026-12-23 (S236, Opus 5.6) · **Prompted by:** #586, #514, the owner's goals for the test bed · **Retires:** the proposed design in `docs/ZAPHOD-DEV-RECEIVER-DESIGN.md` · **Applies:** DEC-0011, DEC-0012, DEC-0225, DEC-0236 (its method) · **Design:** `docs/PI4-TESTBED-DESIGN.md`

### Decision

1. **One Raspberry Pi 400 and the one V4L stick, in turns.** Stage 1 receives the Davis station with our image. Stage 2 receives a bought 433 MHz station. Stage 3 is the owner's long-term goal, reception, database and dashboard on one Pi, and gets its own design.
2. **Stage 2 uses stock WeeWX, `rtl_433` and our two extensions, not our image.** A wired BME680 adds pressure. Only the decoder and the driver differ from the Davis path.
3. **The #514 port comparison keeps its pre-registered method and runs after stage 2.**
4. **Prod is protected by what the Pi does not hold:** no production credential, no uploads, nothing reachable from the internet. Each station has its own database.

### Why

- Each stage changes one thing: first the computer and stick against a known signal, then the station.
- The dashboard needs only the SQLite database and the loop file, so a non-Davis station is the real test of that contract.
- One stick cannot receive 915 and 433 MHz at once.

### Rejected

- **Extending our image to other stations:** the repo would become a general WeeWX distribution. Stock WeeWX already does that job.
- **A homemade 433 MHz transmitter for the BME680:** more parts and soldering, and it does not test a vendor's signal.
- **The port comparison straight after stage 1:** less antenna work, but it holds the stick for at least nine days ahead of the owner's own goals.
- **The Windows PC (the Zaphod design):** most of it solves USB and firewall problems that a Linux board does not have.

### Consequences and risks

- The owner runs the quick start, so it is a rehearsal; ROADMAP phase 6's outside tester is still owed.
- The `rtl_433` driver fork has not been run here, and the BME680 service has to be written.
- The station model waits for the research in `docs/STATION-LANDSCAPE-RESEARCH.md`.

## DEC-0261 — A Heltec V4 radio board is tested beside our stick and decoder, with pass marks fixed before it is bought (S238)

**Status:** Accepted (owner's yes in chat, 2026-12-25); nothing bought or built · **Date:** 2026-12-25 (S238, Opus 5.6) · **Prompted by:** the weewx-user thread [Alternate Davis / Ecowitt gateway that can sniff RF very affordably](https://groups.google.com/g/weewx-user/c/ivUbWMLXmiQ) · **Adds to:** DEC-0260 · **Applies:** DEC-0011, DEC-0234, DEC-0236 (its method) · **Design:** `docs/PI4-TESTBED-DESIGN.md` §11

### Decision

1. **Test Universal Weather Node on a Heltec WiFi LoRa 32 V4** as a new user would run it: supplied antenna, default radio settings, no soldering.
2. **Two parts.** The WeeWX half runs on the Pi after stage 1: stock WeeWX 5, its driver, our loop-JSON and InfluxDB extensions. The radio half runs through the #514 port comparison's eight days and is scored frame by frame against prod.
3. **The pass marks and what each result means are fixed now,** in §11. The stick stays the stack's receiver; a pass makes the board a documented alternative, and nothing more without a new decision.

### Why

- It does the radio half of our job for about $30, refills gaps after a WeeWX outage, and WeeWX users are adopting it. Whether it receives as well as a stick beside it has not been measured.
- Our stack is a stick plugged into a Pi or another low-cost, always-on computer (owner, 2026-12-25). WeeWX needs that computer either way, so the board can only replace the stick. The fair comparison is board against stick, in the same room and hours, on setup work as well as reception.
- It is a second source for the data contract and can be tried before the 433 MHz station.
- Sharing the port comparison's days means prod's frame logging goes on and off once for both.

### Rejected

- **Its own scored week right after stage 1:** an earlier answer, but two more prod restarts and a second round of frame logging.
- **Scoring on reception percentages:** the board and our driver count misses differently.
- **Tuning the board first** (better antenna, frequency tracking on): it would no longer show what a new user gets.
- **Judging it from its documents and users' reports:** the longest measured US run we found is about 10 hours.

### Consequences and risks

- The radio answer waits for the port comparison, which waits for stage 2.
- An adapter and a capture script have to be written and merged before the run.
- The firmware changes almost daily, so a result holds for the one version tested.
- The two receivers use different antennas. That is part of the question, but it means a miss does not say which part fell short.

## DEC-0262 — The next ten sessions: take in the community's reception findings, release DEC-0259, add MQTT, and run the port comparison before the 433 MHz stage (S239)

**Status:** Accepted (owner's "Approve and push" in chat, 2026-12-25); nothing built · **Date:** 2026-12-25 (S239, Fable 5.2) · **Prompted by:** the owner's ask for a ten-session plan weighted toward what other projects have shipped recently · **Changes:** DEC-0260 (when the port comparison runs), DEC-0261 (when its radio half runs, by following the comparison) · **Applies:** DEC-0011, DEC-0014, DEC-0229, DEC-0234, DEC-0259 · **Plan:** `docs/ROADMAP.md` "The S239 plan"

### Decision

1. **The #514 port comparison runs right after stage 1 of the Pi test bed, before the 433 MHz stage.** Its method, bars and schedule (`docs/PI4-TESTBED-DESIGN.md` §5) are unchanged. The Heltec board's radio half still shares its eight days.
2. **The next ten sessions, in order** (`docs/ROADMAP.md` holds the table and its status): this plan; the port comparison's tooling; reception counting at record edges and logging on the hop path; schedule-gate upgrades; release v2.9.0; miss-cause diagnostics, design then build; an MQTT output with Home Assistant discovery; the stage 1 readout; the port comparison readout and the answer on co-maintaining.
3. **The order is the commitment, not the session numbers.** A session that needs the Pi swaps with one that does not when the Pi is not ready.
4. **Every item taken from another project is measured on our own packets before it is built,** and credited by name and issue number when it ships.

### Why

- **The Python port is where the other users are going.** Two people who compared it with the Go receiver on their own stations have moved to it. We said on #514 we would test it from early December; it had no start date and sat behind a purchase.
- **The comparison needs only what stage 1 leaves in place:** the Pi, the stick and the antenna on 915 MHz. Stage 2 needs a bought station and an antenna change. Stage 1 takes 4 days unattended and the comparison 9, so the calendar limits them, not the number of sessions.
- **Open reports on the port carry ideas we have not tried** (weewx-packages#21 to #25, all by jbonzey): a schedule gate that moves when two off-schedule frames agree and recovers in about 30 s; reception counted by frame time; per-packet logging that costs frames; and a diagnostics add-on (`jbonzey/weewx-rxprobe`) that says whether a missed packet was weak, absent or a collision. Our two oldest open questions, the long freezes and the RF-dead episodes, are that last question.
- **We have no MQTT output.** Universal Weather Node and `amaroq74/rtldavis-mqtt` (new 2026-12-21) both publish to Home Assistant, the second largest group in `docs/STATION-LANDSCAPE-RESEARCH.md`.
- **DEC-0259 passed its windy-night replay and is still only on `dev`.**

### Not verified yet

- Whether the record-edge miscount (weewx-packages#23) applies to our driver. Ours has counted ISS slots since #317, which is their #22; the edge case has not been checked.
- Whether per-packet logging costs us frames (weewx-packages#24). Our decoder logs through a pipe to the driver, not from the radio thread of one process. Prod ran with packet logging on from 2026-12-23 7:52 PM to 12-24 5:33 PM ET, which gives a before and after.

### Rejected

- **Keep the comparison after stage 2:** the 12-23 answer. It ties a two-month-old promise to a purchase.
- **Run the comparison on marvin now, without the Pi:** a second receiver beside prod was DEC-0260's retired alternative, and the Pi and V4L result is what the thread does not have yet.
- **Move to the port before measuring it:** the No-Rewrite Rule (DEC-0014), and the port has no schedule gate or bad-wind rule yet.
- **Refilling records after a restart in these ten sessions:** it changes how the decoder is started, so it gets a design of its own first. It is first after this plan.

### Consequences and risks

- The owner's 30 minutes to set up the Pi 400 starts a 13-day clock. Until then the sessions that need no Pi go first.
- The saved windy-night packets on marvin are kept for 30 days, to about 2027-01-22: the two sessions that replay them go early.
- Stage 2, the 433 MHz station, moves later by about 9 days.
- v2.9.0, its `:latest` move and every post upstream still need the owner's go, each time.

## DEC-0263 — The port and board comparison is computed by one script, written and tested before the run (S240)

**Status:** Accepted (owner's "Approve and push" in chat, 2026-12-25); built S240, not yet run on real hardware · **Date:** 2026-12-25 (S240, Fable 5.2) · **Adds to:** DEC-0260 §5, DEC-0261 §11 · **Applies:** DEC-0236 (its pairing method, unchanged), DEC-0008, DEC-0045 · **Design:** `docs/PI4-TESTBED-DESIGN.md` §5 "Tooling"

### Decision

1. **`ops/ab_compare.py` is the only readout** for the #514 port comparison and the Heltec board's radio half. It pairs each arm's frames with prod's through `ops/ab_frames.py`, per day, and prints both verdicts.
2. **`ops/ab_adapt.py` reads the two foreign logs** into the frames `ab_frames` pairs: the port's `frame … from channel` lines at their log time, and the board's saved radio trace.
3. **`ops/pi_arm_swap.py` swaps the arms** on the Pi at midnight ET and after a boot, stopping one before starting the other, and records each run. **`ops/heltec_capture.py` saves the board's lines** every 15 minutes with the Pi's clock.
4. **Where the design's bars left a reading open, the code fixes it now:** silence is over 60 s without a frame while prod decoded 10 or more, and recovery is the longest silence; restarts are counted in scored time only; prod gaps come from prod's frames; a day is void on a Pi reboot or more than an hour of prod silence or lost capture.

### Why

- The design fixed the bars but not the arithmetic. Left until after the run, each open reading would be chosen with the data in view.
- DEC-0236's own readout, `ab_frames.py`, judges one receiver against prod with that run's bars. This comparison has two arms that alternate, a third that runs throughout, and bars on differences between days.
- The board's firmware moved its packet log to another address the day before this was written, and it changes almost daily. The adapter checks each accepted frame's CRC, so a changed byte order stops the readout instead of producing a low coverage figure.

### Rejected

- **Extending `ab_frames.py`:** its method and bars are DEC-0236's record. The new script imports it and changes nothing in it.
- **Reading sync losses from each receiver's own log lines:** the three receivers word them differently, and the board's lines are not the port's. Silence measured on the frames is the same test for all three; the port's own lost-transmitter lines are still counted and reported.
- **Prod gaps from prod's archive records:** the prod extract holds only frame lines, so the readout would need a second file and a second clock.

### Consequences and risks

- The formats were read from the two projects' sources on 2026-12-25, not from a run. The first real capture and the first port log are the test; both tools exit 2 on no frames.
- The board's clock is anchored through a header that counts whole seconds. The median over neighboring saves brings the error well under the 1 s pairing window; a board that restarts often would have fewer saves to take a median over.
- The board's admin password sits in a root-only file on the Pi. It is the owner's to create and is never in the repo.
- The port arm needs a file log and a disabled systemd unit, two departures from its own install guide, to be stated in the results.

## DEC-0264 — rxCheckPercent is cut at the record's own end; packet logging costs our decoder nothing (S241)

**Status:** Accepted (owner's "Approve and push" in chat, 2026-12-25); built S241, in prod with v2.9.0 since 2026-12-25 · **Date:** 2026-12-25 (S241, Fable 5.2) · **Adds to:** DEC-0137 to DEC-0139 (#317, the slot count), #402 · **Read by:** DEC-0110's wind guard · **Idea from:** jbonzey's reports [weewx-packages#22](https://github.com/weewx-packages/weewx-rtldavis/issues/22), [#23](https://github.com/weewx-packages/weewx-rtldavis/issues/23) and [#24](https://github.com/weewx-packages/weewx-rtldavis/issues/24) on the Python port · **Plan:** DEC-0262 row 3

### Decision

1. **The driver cuts each record's reception count at the record's `dateTime`**, not at the archive event. The cut is `dateTime` + 0.5 s, because a loop packet's time is its arrival rounded to the second and WeeWX files it by that.
2. **Slots missed after a record's last packet and before its end are that record's**, and the next record does not count them again.
3. **Nothing else about the figure changes.** A minute with no packet still writes no value, and its slots still land on the record that hears the transmitter again. A counter reset still skips one record. The first record after a start still writes none. `_update_summaries()` called with no record time cuts at the event, as before.
4. **Packet logging gets no change and no warning in our docs.** It costs our decoder nothing measurable.
5. **The port arm of the #514 comparison logs its frames to a local file, and the results post says that this may cost it frames** (`docs/PI4-TESTBED-DESIGN.md` §5 "Tooling").

### What was measured

**Record edges (#23).** The window is the packet log of 12-23 7:53 PM to 12-24 5:33 PM ET: 27,724 frames and 19 missed slots, so 99.93% of 27,743. The driver logged its own figure for 1,298 records in it.

| | Records | A miss the record did not have | A miss the record hid | Misses booked |
|---|---|---|---|---|
| The driver as shipped (its own log lines) | 1,298 | 4 | 4 | 19 of 19 |
| The same frames replayed through the shipped code | 1,297 | 4 | 4 | 19 of 19 |
| Replayed through this change | 1,297 | 0 | 0 | 19 of 19 |

- The totals were always right. The error is which record a miss lands in.
- The archive event came 14.5 to 22.9 s after the record's end, median 16.3 s. The shipped count therefore covered the 60 s ending about 16 s after the record. A miss in those 16 s was booked one record early: 4 of 19, against an expected share of 16/60.
- With the change, every record's frame count equals the frames in its own minute. As shipped, 421 of 1,297 differed by one frame; that did no harm on its own, because the slot moved with the frame.
- **Who reads the per-record figure.** The wind guard of DEC-0110 compares a record's `rxCheckPercent` with that record's own gust. A collapse in a record's first 16 s was booked to the record before it. The monitor's six-hour summary adds records up and was never affected.

**The expected count (#22).** Does not apply. The port takes the expected count from wall-clock time between archive events; this driver has counted slots between packets since S120 (#317).

**Logging (#24).** The reporter's port lost 45 to 150 packets a day with debug logging on and about 5 with it off. Ours, from the monitor's six-hour summaries over 33 days, of about 30,700 slots a day:

| Packet logging | Days | Dropped a day, median | Range |
|---|---|---|---|
| On, 12-05 to 12-12 (logs of 28 to 29 MB a day) | 8 | 14 | 11 to 68 |
| Off, 11-22 to 12-03 and 12-14 to 12-22 | 21 | 14 | 8 to 34 |

- 56 of 12-06's 68 fell in one hour, 6 to 7 AM: one event, not a spread of single misses.
- The reason is structural. The port retunes in the Python thread that writes the log, so a slow log write delays the hop. Our Go decoder hops in its own process. The driver's two reader threads only move its lines into a queue, and the logging happens in WeeWX's main thread after that.

### Alternatives considered

- **jbonzey's fix for the port:** keep the time of every received frame and every missed slot, and count both inside the record's time. It is the same idea. Ours keeps #317's slot arithmetic and adds only the cut, so the tests of #317 and #402 pass unchanged.
- **Write 0% for a minute with no packet.** Truer minute by minute, but it turns an absent value into a zero in the data contract and changes the monitor's gap count and its alerts. Not done here. It is a separate decision for the owner.
- **Leave it,** since the totals are right. Rejected: the guard read the wrong 16 s, and the per-record figure is the one users look at.

### Limits

- In prod with v2.9.0 since 2026-12-25 (S243). Check still owed: one day of packet logging, then the same record-by-record comparison, expecting 0 and 0.
- Arrival times are when the driver reads the line, not when the radio heard it. A packet read late while the main thread is busy can land one record late; its slot moves with it.
- With `archive_delay` under about 3 s, a packet due just before the record's end can arrive after the event, and its slot is booked as missed. The next record stays at or under 100%. Our delay is 15 s.
- The logging comparison is not a randomized test. The days differ in weather.
- Tests: 16 in `tests/test_rxcheck_record_edge.py`. Eleven deliberate breaks of the change were each caught by a test.

---

## DEC-0265 — The schedule gate follows a schedule that moved, and keeps its clock off the host's (S242)

**Status:** Accepted (owner's "Approve and push" in chat, 2026-12-25); built S242, in prod with v2.9.0 since 2026-12-25 · **Date:** 2026-12-25 (S242, Fable 5.2) · **Changes:** DEC-0229 (the time gate) · **Idea from:** jbonzey's report on the Python port, [weewx-packages#21](https://github.com/weewx-packages/weewx-rtldavis/issues/21) · **Plan:** DEC-0262, row 4

### Decision

A sixth decoder patch, `patch/rtldavis-reanchor.patch`, applied after the other five.

1. **The decoder keeps its schedule on its own clock, `timegate.Now()`:** the host's clock at the decoder's start plus the time run since, measured on the monotonic clock. A step of the host's clock no longer reaches the schedule. The log's time stamps are unchanged.
2. **Two off-schedule frames that agree move the schedule.** One off-schedule frame is dropped, as before, and remembered. If the next off-schedule frame of that transmitter sits a whole number of loop periods (1 to 3) after it, within the gate's tolerance, the frame is accepted, which anchors the schedule to it. Go logs `reanchor packet: <hex> (<offset> ms)` and the driver logs `Go time gate moved the schedule:`. A frame on schedule clears the memory. Two decodes of one burst confirm nothing.
3. **`-maxmissed` stays 51 and `-tolerance` stays 100 ms.**
4. **Nothing else from #21 is taken:** no half-gain on the anchor, no wider late window, no unchecked first frames, no message-type check in the decoder.

### What was measured

**The gate's drops, 31 days of prod logs (2026-11-25 to 12-25).** 13 lone frames of noise, the nearest two 20 minutes apart, none followed by a gap: the gate doing its job, 0.4 a day. And one episode, 2026-12-06, 6:11 to 6:28 AM ET, in which it dropped real frames:

| Time (ET) | What the log shows |
|---|---|
| 6:11:49 | A real frame arrives 449 ms early. Every later frame keeps the new timing. The gate drops 51 real frames in a row |
| 6:14:11 | 52 misses: the decoder re-syncs, and hears the station again at 6:16:04 |
| 6:16:25 | One frame dropped at +441 ms, then only misses. A second re-sync at 6:18:48, station back at 6:20:55 |
| 6:26:38 | 27 real frames dropped as their offset climbs from +103 to +354 ms |
| 6:27:54 | Timing jumps back 424 ms; reception resumes |

- From 6:10 to 6:30 the transmitter sent 427 frames. Prod accepted 212. The V4L on the NAS, with its own clock, decoded 414, and its frames stayed within 43 ms of one fixed schedule. So the station never moved.
- The two hosts' time stamps for the same frames moved against each other by up to 0.9 s in those 17 minutes. A late stamp could be slow processing; a stamp 449 ms early, held for minutes, cannot. So the prod host's clock was set back and forward. heartofgold read the host's journal the same day (ops#581): its time service, `systemd-timesyncd`, was following a single pool server, timed out on it at 6:27:52 and changed servers, and its next line is stamped a second earlier. That service sets the clock in one jump when it is off by 0.4 s or more and corrects it gradually below that, which is the pattern above: three jumps just over 0.4 s and one gradual 354 ms climb. That the server's bad replies caused the earlier two jumps and the climb is inferred; the service logs adjustments only at debug level. It can happen again until the host has several time sources.
- This is the monitor's 12-06 outlier in DEC-0264: 56 of that day's 68 dropped packets.

**Replayed on the decoder's own time stamps** (`tests/go/reanchor_test.go`):

| Spell | Dropped as shipped | With the re-anchor rule |
|---|---|---|
| 6:11:49, the 449 ms step | 51 frames, then a re-sync | 1 frame, no re-sync |
| 6:26:38, the climb to +354 ms | 27 frames | 2 frames |
| The 13 lone noise frames | each dropped | each dropped, the station on schedule |

The clock change is not in that table, because a recorded log cannot show what the monotonic clock read. If the 449 ms was a step of the host's clock, the first spell costs nothing at all with it.

**`-maxmissed`.** In the ten days with packet logging (12-05 to 12-12, 12-23, 12-24) there were 137 single misses and no run of 2 to 51 misses outside 12-06. A lower limit would have gained nothing on any other day, and it makes a real fade cost a re-sync of up to 149 s. Unchanged.

### Why both changes

- The clock change removes one cause completely and costs four changed lines. It matters more on a Pi, which has no battery clock: its time is set after boot, often after the decoder has started.
- The re-anchor rule covers every other cause, known or not: a gradual correction by the time service (it moves the monotonic clock too, so the 354 ms climb needs this rule), a decoder started on a noise frame, a station that was power-cycled.
- The gate's purpose is kept. One frame of noise is still dropped. Two frames of noise agreeing within 100 ms, whole periods apart, inside 8.4 s, at 0.4 noise frames a day, is not a realistic event.

### Alternatives considered

- **The port's rule as written** (#21): the same two-frame agreement, plus a half-gain filter on the anchor, an early window of 150 ms and a late one of 300 ms, three unchecked frames after a sync, a message-type check, and 10 missed frames before a re-sync. Our accepted frames sit within 0.95 ms of the schedule (DEC-0229), so a filter and a wider window have nothing to fix here, and the driver already rejects impossible message types.
- **Only the clock change.** Rejected: it does not help with a drift, and the cause on 12-06 is not proven to be a step.
- **Only the re-anchor rule.** Rejected: a schedule that moves later by more than about 0.36 s is not heard at all (see Limits), and a step of the clock is exactly that case half the time.
- **Time from the sample count instead of a clock.** Immune to both the clock and slow processing, but the hop timer runs on a clock, so the two would have to be reconciled at every hop. A larger change to upstream's loop, against DEC-0014.

### Limits

- In prod with v2.9.0 since 2026-12-25 (S243). Watch: `Go time gate moved the schedule`.
- **A schedule that moves later by more than about 0.36 s:** the decoder hops away 362 ms after the expected time, so those frames are never decoded and the rule has nothing to see. That is the 6:16:25 case. The clock change covers it when the cause is a step; otherwise the 51-miss re-sync is the backstop, as before.
- **Another station with the same transmitter ID,** heard on the same channel one slot ahead, is on a schedule of its own. DEC-0229 dropped its frames for good. Now the decoder can move to it if our own station misses a slot between two of its frames. With the gate off, or upstream, it is accepted at once. None is known here.
- No test can step a host's clock, so the clock change is pinned in source (`time.Since`) and by the Dockerfile's guard, not by behavior.
- Tests: 9 in `tests/test_reanchor_patch.py` (every line the patch adds to or removes from `main.go` is on an allow-list), 8 Go tests in `tests/go/reanchor_test.go`, 3 through the real demodulator in `tests/go/reanchor_replay_test.go`, 1 driver test. Eleven deliberate breaks of the rule were each caught.

## DEC-0266 — The Heltec board is a second way in, not a rival to the stick (S244)

**Status:** Accepted (owner's "Write DEC-0266" in chat, 2026-12-25); nothing bought or built · **Date:** 2026-12-25 (S244, Opus 5.6) · **Prompted by:** the owner: "instead of fighting it, why not work with it? [...] I see the heltec as just another way to receive and feed the stack" · **Changes:** DEC-0261 (what the board test is for, when its WeeWX half runs, what its radio result decides), DEC-0262 (the order of the sessions left) · **Applies:** PRINCIPLES §1, DEC-0011, DEC-0014, DEC-0234 · **Design:** `docs/PI4-TESTBED-DESIGN.md` §11

### Decision

1. **The offer is everything after the receiver:** a checked archive, the live feed (loop JSON, optional InfluxDB) and the dashboard, for any receiver WeeWX can read. The stick with our image and the Heltec board with its own WeeWX driver (`user.uwn`) are the first two ways in.
2. **The board becomes a supported receiver when the WeeWX half of §11 passes.** Its pass marks do not change. "Supported" covers our extensions and the feed behind the board's driver. The firmware and its driver stay their developer's: we link to them, and neither bundle nor fork them.
3. **The radio half still runs, with its pass marks unchanged, but it no longer decides whether the board is listed.** Until its readout the README marks the board experimental. A pass removes that word; a fail keeps it, with the measured numbers beside it.
4. **The WeeWX half no longer waits for stage 1 or for the Pi.** It needs the board and an always-on computer on the same network, no USB radio. The Pi stays the first choice. If the board arrives before the Pi is built, another always-on computer will do, never inside prod's WeeWX, and with that host's owner agreeing first.
5. **Our two extensions are run against a simulated board, without waiting for a real one:** stock WeeWX and their driver at a pinned version, fed by a stand-in we write from their published API. It finds our bugs early; it does not replace the 72 h run.
6. **The portable checks (weewx-rtldavis#475) move into the current plan,** design first. They must check archive records as well as live packets, because with this board WeeWX stores the records the board made.
7. **The stick stays the default and prod does not change.** The order of the sessions left is in `docs/ROADMAP.md`.

### Why

- **The board is not the same kind of swap as V3 for V4L.** Those two sticks feed one decoder. The board replaces the stick, the decoder and the driver, and joins at WeeWX. So our decoder's gate and the driver's checks do not reach its readings; only what sits after the driver can.
- **DEC-0261 asked which receiver wins.** The board already has a dashboard, uploads, Home Assistant and a WeeWX driver, and it runs without a computer. Competing as a receiver gains nothing. Its archive, checks and dashboard are where we add something, and PRINCIPLES §1 already says the contract is the data, not the radio.
- **It removes the hardest part of our install** for a new user: no USB radio, no kernel driver, no Docker image of ours.
- **It reaches past Davis.** The same board receives Ecowitt and Ambient sensors at 915 MHz (one kind at a time: Davis mode is exclusive). That is the dashboard's target too.
- **The queue was ours, not the board's.** Its WeeWX half waited for a Pi with a stick only because the two tests shared a computer.

### What the board gives and lacks

From its documents and source at firmware 4.1.17 (commit `1baf9e2`, read 2026-12-25, not run):

| | Stick and our image | Heltec board and its driver |
|---|---|---|
| WeeWX stopped for a while | those records are lost | refilled: up to 7 days from RAM, 14 with flash storage switched on |
| Live wind | about every 2.8 s here | once per measurement cycle: 30 s by default, 10 s at the least |
| Rain check | ours | its own: a jump is held until the next counter packet confirms it |
| Wind check | ours (DEC-0245, DEC-0257, DEC-0259) | none found. A wind-spike guard is in the source, switched off, and only the wired anemometer uses it |
| Station's own stored gust | decoded and used | decoded, not sent to WeeWX |
| Davis wind-speed correction | applied | not applied |
| Our `rxCheckPercent` | yes | no |

A false gust is therefore more likely to reach the archive through the board: it takes the highest sample as the gust. That is why decision 6 is part of this one.

### Not decided

- **A live feed of raw packets from the board.** With one, our driver could decode the board's packets and apply its own checks, which would make the board a swap like V3 for V4L. Today the raw lines are only a log to download with the admin password. Asking the developer is a post upstream, on the owner's go, and worth it only after the WeeWX half has run.
- Whether the board ever becomes the default receiver.
- Whether our image should accept drivers other than Rtldavis and the simulator. The board's path uses stock WeeWX and does not need it.

### Rejected

- **Keep DEC-0261's order and framing:** the board's WeeWX half would wait on a Pi and a stick it does not use, and a pass would earn one README line.
- **List the board now, from its documents:** nobody here has run it, and our extensions have never met its driver.
- **Drop the radio comparison:** users will ask how it receives beside a stick. The tooling is written and it costs prod no extra restart.
- **Bundle or fork the firmware:** it changes almost daily and has an active developer.
- **Feed our driver from the downloaded packet log:** it is polled, needs the board's admin password, and has moved address once already.

### Consequences and risks

- The board joins the public launch as a second way in once its WeeWX half passes. The radio readout does not hold the launch up. What does is unchanged: the first arm64 run on a live radio, and the dashboard going public.
- The miss-cause diagnostics move back one session; the MQTT output moves back further.
- If the WeeWX half runs on a different computer from stage 1, their setup times are reported but not compared.
- The project now depends for one path on firmware and a driver it does not control. A result holds for the versions tested, and the README names them.
- **Needs the owner:** buying the board, and installing it. Its flashing, Wi-Fi and admin password steps are unchanged (`docs/PI4-TESTBED-DESIGN.md` §9).

## DEC-0267 — The decoder measures why a packet was missed; the driver names the cause (S245)

**Status:** Accepted (owner's "Approve and push" in chat, 2026-12-25); not built · **Date:** 2026-12-25 (S245, Opus 5.6) · **Idea from:** jbonzey's [weewx-rxprobe](https://github.com/jbonzey/weewx-rxprobe) · **Corrects:** DEC-0081 (what a 150 s stall means), DEC-0237 (the 10-22 outage) · **Plan:** DEC-0262, rows 7 and 8 · **Design:** `docs/MISS-CAUSE-DESIGN.md`

### Decision

1. **A seventh decoder patch, measurement only.** It takes the power of the filtered samples in steps of 0.48 ms and prints three lines: one per missed packet, one a minute on the health of the sample stream, one an hour with each channel's signal and noise. Nothing it computes affects what is accepted, dropped or hopped on.
2. **The driver names the cause** of each miss: nothing heard, weak, overlap, garbled, another device only, or samples lost. It logs one INFO line per miss.
3. **The minute line comes from its own goroutine,** so it keeps printing when the samples stop. It tells a deaf receiver from a dead dongle and from a stopped host.
4. **The driver stops labeling every stall with output `RF class`.**
5. **No data contract changes:** loop JSON, InfluxDB and the archive stay as they are.

### What was measured

- **Our misses are not weak signal.** 124 misses in 241,935 hops over nine logged days; 70 are on channels 38 and 40 (921.49 and 922.49 MHz), 1 on channel 39 between them. Every channel sits near 18 to 19 dB; decoding starts to fail near 3 dB.
- **They are not our receiver.** The V4L, on another computer, missed 92 of prod's 105 at the same moment, against about 9 by chance, and 63 of 63 on those two channels.
- **A deaf receiver cannot cause a 150 s stall** for transmitter IDs 1 to 5 on the US band: it prints a hop every 149.07 s. Of the seven stall lines kept from August to October, five show the samples or the host stopping, and two cannot be told.
- **The 10-22 outage was marvin being down.** ERR-0011 said so; `BOOT.md`, the ROADMAP and DEC-0237 called it RF.
- **The prototype separates the causes** on synthetic frames, for about 6% more decoding work.

### Consequences and risks

- It will not raise our reception, which loses 0.05%. It answers a new user's first question, and it explains the next long silence.
- Under a strong burst it cannot tell whether our packet was also sent.
- The thresholds come from synthetic signals and will move once real misses are seen. The decoder prints numbers, so they can move without a new patch.
- One more patch to carry against upstream.
- What channels 38 and 40 will mean is fixed in the design before the build (§6). Neither answer changes prod.

### Rejected

rxprobe itself (it needs the Python port's receiver), the driver alone (it never sees a missed packet), saving raw samples by default (about 0.5 MB a miss), and building nothing. Reasons in the design, §7.

## DEC-0268 — The time gate drops a frame that comes too soon after a real one (S245)

**Status:** Accepted (owner's "Approve and push" in chat, 2026-12-25); not built · **Date:** 2026-12-25 (S245, Opus 5.6) · **Changes:** DEC-0229 (the time gate) · **Design:** `docs/MISS-CAUSE-DESIGN.md` §5

### Decision

Once synced, the decoder drops a frame that arrives less than half a loop period after the last accepted frame of the same transmitter. It counts and logs it like any off-schedule frame. `-tolerance 0` turns this off with the rest of the gate.

### Why

- The gate measures to the nearest slot. For 100 ms after a real frame, that is the slot just used, so a noise frame passes. The decoder has already hopped, books it on the next channel, and stays one hop ahead of the station for 51 misses and a re-sync: 3 to 4 minutes.
- Reproduced on the real decoder with a stand-in dongle: a noise frame 60 ms after a real one costs a re-sync; 60 ms before costs nothing; with the fix, the first case costs nothing.
- Prod shows it on 12-14, 1:58:39 PM ET (3 records). The 11-20 gap has the same shape, but its log does not prove the timing.
- No real frame is at risk: none of 272,294 accepted frames in ten logged days came that soon.

### Alternatives considered

- **A tighter tolerance** (DEC-0229's open idea): shrinks the hole and does not close it.
- **Leave it:** about 3 records every month or two. The fix is a few lines and ships with DEC-0267's patch.

## DEC-0269 — Two more rules for naming a miss: a raised noise is an overlap, and a faint station is weak (S246)

**Status:** Accepted (owner's "Fix both" in chat, 2026-12-25); built S246 with DEC-0267 and DEC-0268, for the next release · **Date:** 2026-12-25 (S246, Opus 5.6) · **Changes:** DEC-0267 (its table of causes) · **Design:** `docs/MISS-CAUSE-DESIGN.md` §3, §4

### Decision

1. **Noise 6 dB or more over the channel's usual noise is an "overlap".** `miss_diag` gets one more field, `floor`: that channel's usual noise, the median of its last 15 visits.
2. **A slot less than 12 dB over the noise is "weak",** also when that is this station's usual level.

Both numbers are starting values in the driver. Changing them needs no new decoder.

### Why

- Building the synthetic test found two cases DEC-0267's rules name wrongly.
- Interference longer than half a second fills the time the noise is measured in, so it raises the noise it is compared with. The rules said "nothing heard" 400 times of 400: they blamed the station for another device. With rule 1, all 200 misses at each of two interferer strengths are "overlap".
- A station always near the decoding limit is never far below its own usual level, so its misses were "garbled". That is the new user with a poor antenna, the person DEC-0267 is for. With rule 2, 53 of 53 are "weak".

### Built as designed, with these choices

- The time-gate fix keeps its own memory of the last accepted frame, because the gate's existing one also moves on a miss. A dropped frame still becomes the candidate for DEC-0265's re-anchor rule.
- "Samples lost" needs 1,344 samples missing since the last accepted frame (5 ms, one packet). The timing itself wanders by 1 to 2 ms.
- A slot outside the kept samples prints `-`, and the driver says "not measured" instead of guessing.
- With no `rx_stats` line, the stall label says so: the decoder was stopped, or was built without it.
- The clipping count reads every seventh byte. Reading all of them doubled the cost.

### Not proven

- **CPU.** On the Mac the patch adds 0.32 µs to 2.8 µs a block, about 11% of the decoding work; the prototype said 6%. The mark is under 10% of the decoder's CPU in prod, which also includes reading the stick. It is measured after the release.
- **Real interference.** The test's interferer is invented. The 90% mark in prod decides.

### Alternatives considered

- **Build DEC-0267's table as written:** both cases get a wrong or empty name, and the first misleads.
- **Measure the noise over a longer time:** a longer interferer would still raise it, and the decoder would keep more samples.

## DEC-0270 — The simulated Heltec board: a pinned driver fetched by the test, in a CI job that is not required (S247)

**Status:** Accepted (S247, choices inside the scope of DEC-0266) · **Date:** 2026-12-25 (S247, Opus 5.6) · **Applies:** DEC-0266 (link the firmware, do not bundle it) · **Results:** `docs/PI4-TESTBED-DESIGN.md` §11

### Decision

1. **The driver is fetched when the test runs,** from UWN's repository at one commit, and each file is checked against a SHA-256 written in the test. No copy is kept here. A new version is a deliberate edit: read it, then change the commit and the checksums.
2. **The WeeWX half runs in its own workflow, `simulated-board.yml`, which is not a required check.** In the main `tests` job it is skipped, because there `WEEWX_TEST_PYTHON` is not set. In its own job a skip is a failure (`REQUIRE_SIMULATED_BOARD=1`).
3. **WeeWX is not modified.** A small launcher replaces the clock with one the test moves, so six hours take seconds.
4. **`influx.py` skips a point with no fields** and does not send it.

### Why

- The driver's license (MIT) would allow a copy, but a copy goes stale and reads as ours to maintain.
- A required check that needs another project's repository would block our merges when that repository is down or moved.
- InfluxDB refuses a point with no fields, and WeeWX tried each one three times.

### Not decided

What the uploader does when InfluxDB does not answer (#727). Three tries and a drop is WeeWX's own default, and changing it for archive records changes how every user's uploader behaves. The test holds the wanted behavior as an expected failure.

### Alternatives considered

- **Copy the driver into `tests/`:** works offline, goes stale silently.
- **A fake driver of ours that emits the board's packets:** would not test the real driver's refill, which is the part no run had shown.
- **Real time, no moved clock:** a 2 h outage would take 2 h.

## DEC-0271 — The InfluxDB uploader waits for InfluxDB instead of dropping archive records (S247)

**Status:** Accepted (owner's "Fix it here" in chat, 2026-12-25, to the question whether to retry archive records until InfluxDB answers); built S247, for the next `influx.py` release · **Date:** 2026-12-25 (S247, Opus 5.6) · **Answers:** what DEC-0270 left undecided (#727)

### Decision

1. **An archive record that gets no answer is tried again until InfluxDB answers or WeeWX stops.** "No answer" is no connection, a timeout, 502, 503 or 504.
2. **A point InfluxDB refuses is still dropped after `max_tries`, and so is one answered with 500.** 401, 403, 404 and 429 are unchanged.
3. **Loop packets keep their three tries.** One queued behind a held record waits with it.
4. **When WeeWX stops, a held record is let go,** so the thread ends inside the 20 s WeeWX allows.
5. **One log line when it starts to hold and one when InfluxDB answers.**

### Why

- After an outage WeeWX queues all refilled records at once, and InfluxDB may still be starting. In the simulation 3 of 23 were lost in 32 s, and nothing uploads them later.
- **500 is not on the list, though #727 said "5xx".** InfluxDB 2's write handler (read in 2.0.9 and 2.7.12) answers 500 for any write error it does not recognize as a partial write, which can be about the point itself. Holding such a point would stop every upload behind it.

### What it does not cover

- Records still queued when WeeWX stops or the computer goes down. They are in SQLite, not in InfluxDB. `ops/backfill_influx.py` can write them. Catching up from SQLite at start would close this; it is larger and needs a token that can read.
- A user's own low `max_backlog`: WeeWX trims the queue's oldest entries, held or not. Our default is 1,000,000.
- With `binding = loop`, a long outage queues every packet in memory. That already happened, because three tries take longer than packets do to arrive.

### Alternatives considered

- **Raise the default `max_tries`:** also holds a refused point, and loop packets.
- **A new option to turn it on:** the old behavior loses data, and nobody would want it.

## DEC-0272 — Bad-reading checks for any driver ship as a third extension, and a station's own records follow the live packets (S248)

**Status:** Accepted (owner's "Approve" by option menu in chat, 2026-12-25); not built, S249 builds it · **Date:** 2026-12-25 (S248, Opus 5.6) · **Prompted by:** #475, DEC-0266 item 6 · **Applies:** DEC-0006, DEC-0029, DEC-0054, DEC-0103, DEC-0259 · **Design:** `docs/PORTABLE-QC-DESIGN.md`

### Decision

1. **A WeeWX service, `user.reading_qc.ReadingQC`, ships as the extension `readingqc`,** beside `loopjson` and `influx`. It is not in our image and not in prod.
2. **In:** limits for the fields stock `[StdQC]` lacks (`windGust`, `UV`, `radiation`), a step limit, a rain limit that grows with time, and agreement between a station's record and the live packets of its period. **Out:** gust lower than speed, a dropped rain counter, and everything that needs a Davis frame.
3. **The step rule compares with the last accepted reading, and with the refused one until the next readings settle it.** For temperature, humidity and UV, the same number repeated within 120 s settles nothing.
4. **A record the station made loses a field if a reading refused in its own period proved false.** Wind and rain only if the record is at least as large as the refused value. Records WeeWX made from live packets are left alone. A refilled record gets limits only, and is never compared with a live value.
5. **A refused value is null,** and so are the values that depend on it. No `_qc` flag; the data contract does not change.
6. **It runs after `StdQC` and before `StdWXCalculate`.** The installer puts it there; the service checks at start.
7. **Behind `user.rtldavis` with `sensor_qc` on, it does nothing.**

### Evidence

- Simulated board, stock WeeWX 5.6.0: false gusts of 116 and 298 mph, a false temperature and 0.8 in of false rain all reached the archive. A scratch prototype refused each one and touched nothing else, in 5.0.0 and 5.6.0.
- 11 logged days reshaped as a board would send them, one false reading at a time: our driver's step rule published 61 of 138 false temperatures and 21 of 21 false humidities at a 10 s cycle, because the board repeats its last value. The new rule published 1 and 1. No real reading was refused.
- WeeWX puts an extension's service last. There, the loop file still showed 116 mph.

### What it does not cover

- False gusts under the 45 mph step, which is all four of ours (28 to 39 mph).
- A false gust within the limits in a refilled record, or in a record's last cycle before it is decided.
- Any station but Davis is known only from source, documents and issues.

### Alternatives considered

- **The driver's `SensorQC` unchanged:** publishes repeated false readings.
- **`data_services`:** simple to install, but before calibration, unit conversion and `[StdQC]`.
- **Let WeeWX refill a refused field from the live packets:** dew point is worked out before the refill and would stay empty.
- **A lower wind limit:** drops real squalls, against DEC-0259's guidance.

## DEC-0273 — `readingqc` 1.0.0 is built as designed, with eight choices the design left open (S249)

**Status:** Accepted (S249, choices inside the scope of DEC-0272); built, not released · **Date:** 2026-12-26 (S249, Fable 5.2) · **Prompted by:** #475, DEC-0272 · **Applies:** DEC-0272 · **Results:** `docs/PORTABLE-QC-DESIGN.md` §13

### Decision

1. **The service is `extensions/readingqc/reading_qc.py`, version 1.0.0,** with an installer that moves it to its place in `process_services`, a build script, an install proof and a workflow. It lives under `extensions/`, not at the repository root: the image's build never sees it.
2. **Wind chill and apparent temperature go with refused wind.** The design listed them only with temperature and humidity. A station's own wind chill from a false wind would otherwise be published.
3. **A live value outside `[[Limits]]` counts as false for the record of its period.** The design named only step refusals that proved false. An averaged field of that record is removed; a gust or rain only if the record holds it.
4. **Only a refused reading above the accepted one is compared with a record's gust.** A false low wind cannot raise a record's highest value, so it does not cost the record its wind.
5. **Times are compared without their sign.** A clock that steps back more than 300 s starts a field again; a smaller step changes nothing. The rain check allows a backward step no time at all.
6. **A deleted setting gives its default back; `off` turns it off.** A field the user adds to `[[MaxStep]]` waits 120 s on a repeated number. Only wind is exempt.
7. **A record is "refilled" when no live packet fell inside its period.** Only such a record gets the "gust far above its mean wind" log line.
8. **The stand-in board repeats its slow sensors and takes false readings** (`tests/uwn_sim/board.py`): temperature every 10.25 s, humidity, solar and UV every 51.25 s. `Run` and the outage scenario moved to `tests/uwn_sim/run.py`, shared by both test files.

### Evidence

- `tests/test_reading_qc.py`: 84 tests of the rules on the stand-in WeeWX.
- `tests/test_reading_qc_weewx.py`, real WeeWX 5.0.0 and 5.6.0: a live 116 mph gust, a refilled 298 mph gust, a temperature 12.8 °C high for 30 s and 20 mm of rain in one packet are absent from the loop file, the InfluxDB loop and archive points and the database. Nothing else changed in 363 packets and 24 records. A refilled 116 mph gust is kept and logged, as designed.
- Six clean hours with a 2 h stop and a 40 min network cut: 74 records, every loop file and every point identical with the service and without. Nothing refused.
- Install before and after `loopjson`, reinstall over a broken order, uninstall: the order is right each time, and the user's `[StdQC]` line and edited `[ReadingQC]` values survive.
- The 11 logged days (12-04 to 12-13, 12-23/24) through the real code: no real reading refused. 238,558 wind, 59,520 temperature, 12,194 humidity, 11,907 UV and 59,610 rain readings as sent; none as a board would send them at 10 s or 30 s. The first three counts equal S248's.
- After refused rain the board's `rainRate` is removed and WeeWX works out its own from the rain that passed: 0.2 in/h where the board said 0.21.

### What it does not cover

- The same limits as DEC-0272: false readings under the step, two different false numbers in a row, the first reading after a start.
- No board and no station but our Davis has been seen. The CI job that runs real WeeWX fetches the board's driver from a third party, so it is not a required check.
- `tests/test_simulated_board.py::test_chosen_inputs_never_send_an_empty_point` failed once in about ten runs: the newest loop point was still queued when WeeWX stopped. `Run.stop` now waits for it.

### Alternatives considered

- **Keep the module at the repository root, like `loop_json_writer.py`:** that file is there because the image copies it. This one is not in the image.
- **Leave wind chill alone, as the design text says:** simpler, and wrong for a station that sends its own.
- **Deleted setting means off:** a user who trims the section would lose a check without a word.

## DEC-0274 — The MQTT output is a fourth extension that sends the loop file, and can never stop WeeWX (S250)

**Status:** Accepted (owner's "Build our own" by option menu in chat, 2026-12-26); not built, S251 builds it · **Date:** 2026-12-26 (S250, Opus 5.6) · **Prompted by:** DEC-0262, plan row 12 · **Applies:** DEC-0006, DEC-0053, DEC-0220, DEC-0234, DEC-0244, OPS-DEC-0254 · **Design:** `docs/MQTT-OUTPUT-DESIGN.md`

### Decision

1. **A WeeWX service ships as the extension `loopmqtt`,** beside `loopjson`, `influx` and `readingqc`. It is not in our image and not in prod.
2. **It reads the loop file and sends it unchanged,** at most every 10 s by default. The file already carries the units, strict JSON and age limits; `loopjson` does not change.
3. **The day's rain goes on its own topic,** added up from the archive after each record, because stock WeeWX puts no day total in loop packets.
4. **A value missing from the file is "unknown" in Home Assistant;** no messages for 5 minutes, or no connection, is "unavailable". The broker keeps only the online/offline status, never a value.
5. **No MQTT fault may reach WeeWX:** `paho-mqtt`'s own thread owns the network and reconnects for ever; without a library, a broker or a valid setting the service logs one line and does nothing.
6. **The image's next release gains `paho-mqtt`,** so that a user can add this or another MQTT extension.
7. **The data contract stays 1.2;** MQTT is one more way to receive §1's JSON.
8. **Nothing is said in public about the other extensions until our own test has run them,** and each post needs the owner's go.

### Evidence (source read on 2026-12-26, nothing run)

- Home Assistant 2026.12, `mqtt/sensor.py` `_update_state`: any message on the topic restarts `expire_after`, before the template is read. The text `None` sets a value to unknown.
- MQTTPublish 1.3.0: the JSON template falls back to the old state; `_handle_record` raises `weewx.StopNow` when its thread has died after two restarts, which happens when the broker stays away. WeeWX 5.6.0's `weewxd` treats that as unrecoverable and exits. The 2.0 candidate lets `paho-mqtt` reconnect, but still stops WeeWX if its thread fails for another reason.
- weewx-home-assistant 1.3.5: skips a missing value and sets no expiry.
- WeeWX 5.6.0: `dayRain` is added for uploads of archive records (`restx.py`), not to loop packets.

### What it does not cover

- Nobody has asked for MQTT, and we run no broker or Home Assistant: it will be tested by machine, not lived with.
- Battery and reception are not in the loop file, so they are not sent.

### Alternatives considered

- **A tested settings page for MQTTPublish:** no code to maintain. It needs several settings that must all be right, one of which keeps the station from stopping; its Home Assistant part is beta and 2.0 changes its settings.
- **Drop MQTT:** open to revisit if the build's tests show the other extensions behave better than their source reads.
- **One topic per value, or a separate program beside WeeWX:** in the design, §10.

## DEC-0275 — `loopmqtt` 1.0.0 is built as designed, with seven choices the design left open (S251)

**Status:** Accepted (S251, choices inside the scope of DEC-0274); built, not released · **Date:** 2026-12-26 (S251, Opus 5.6) · **Prompted by:** DEC-0274, plan row 13 · **Applies:** DEC-0274 · **Results:** `docs/MQTT-OUTPUT-DESIGN.md` §11

### Decision

1. **`loopmqtt` makes its own TLS settings** and gives them to `paho-mqtt`, because version 1.6 cannot make them on a current Python.
2. **Python's strict check of a certificate's form is off** (`VERIFY_X509_STRICT`, on by default since Python 3.13). It refuses many certificates made at home. The signature, the host name and the dates are always checked, and no setting skips that.
3. **The day's rain is repeated with the next two loop messages** after each new description. Home Assistant hears nothing on a topic until its entity exists.
4. **A record older than the day's expiry is not sent.** Records a station refills after an outage would otherwise be shown as today's rain.
5. **The client's name at the broker is fixed, `loopmqtt-<station_id>`.** Two stations with one id push each other off the broker; the log then says so once and names the setting.
6. **If `paho-mqtt`'s own thread ends, it is started again** at the next packet and logged once. Stopping WeeWX waits for it at most 5 s.
7. **`paho-mqtt` is pinned to 2.2.0 in the image,** like WeeWX, and the image's smoke test checks it.

### Evidence

- 97 tests of the rules; 30 deliberate faults, all caught.
- Real WeeWX 5.0.0 (`paho-mqtt` 1.6.1) and 5.6.0 (2.2.0) with a real Mosquitto: 18 tests each. 74 of 74 records archived with the broker down at start and gone for 40 minutes. A frozen network delays a stop by less than 10 s. A wrong password, an unknown authority and a wrong host name each cost one log line.
- Home Assistant 2026.10.4's MQTT code: 5 tests, on what both WeeWX versions sent.

### What it does not cover

- **The design's test 4, running the other two extensions, was not done.** DEC-0274 item 8 stands: nothing about them in public.
- Home Assistant 2026.12 (`docs/MQTT-OUTPUT-DESIGN.md` §11), and any real broker or Home Assistant that somebody lives with.

### Alternatives considered

- **Ask for `paho-mqtt` 2 only:** simpler, but shuts out systems whose package is 1.6.
- **Keep Python's strict check:** the user would see a refusal for a certificate every other program in the house accepts, and might turn TLS off.
- **Retain the day's rain at the broker:** it would reach Home Assistant at once, and so would yesterday's.

## DEC-0276 — After a restart the decoder resumes the hop schedule, the driver replays the frames WeeWX had not archived, and the container obeys a stop (S254)

**Status:** Accepted (owner's yes, 2026-12-27); built in S255, with the changes in DEC-0277 · **Date:** 2026-12-26 (S254, Opus 5.6) · **Prompted by:** DEC-0262 ("first after this plan"), moved ahead of the Pi rows · **Applies:** DEC-0229, DEC-0249, DEC-0265 · **Leaves alone:** DEC-0008 · **Design:** `docs/RESTART-REFILL-DESIGN.md`

### Decision

1. **The driver tells a new decoder where the station is in its hop sequence** (`RTLDAVIS_RESUME`: transmitter, channel, age of the last frame), and the decoder starts there instead of parking. Limits: a frame under an hour old for every transmitter, 350 ms for the first frame, back to the park after eight missed slots.
2. **The driver keeps ten minutes of raw frames in a file** in the archive directory. At start it uses the ones WeeWX has archived to warm its checks, and sends the rest as loop packets with their own times.
3. **Rain that fell in a gap of up to an hour is counted** with the first live reading, under the existing limits.
4. **`tini` becomes process 1 in the image,** so that a stop signal ends WeeWX.
5. **On by default,** with `[Rtldavis] frame_log` to switch the file off. For the next release.

### Evidence

- Prod logs, 11-26 to 12-26: 18 restarts, 75 records lost: 15 in 11 ordinary restarts, 25 in 6 host reboots, 35 in one outage. Modeled with the change: 0, 13 and 31.
- First packet 27 to 137 s after the decoder's start in the seven restarts with packet logging.
- The channel predicted from the last frame was right in all of about 25,000 pairs at each gap from 10 s to 2 h, and across the three real restarts that could be checked. Largest timing error at one hour 218 ms; the decoder listens to 362 ms.
- WeeWX 5.6.0's source: `ArchivePeriods` files packets by their own time; `genStartupRecords` is given the database's last time.
- All six reboots log "Terminating" and a new engine at most 21 ms later: `weewxd` signals itself, and process 1 of a container does not receive that.

### What it does not cover

- Minutes when nothing was listening: a second receiver's job.
- Nothing here has been run. The savings are a model.

### Alternatives considered

- **Resume only; the decoder in its own container; refill from a cloud service; write the unfinished minute at the stop; do nothing:** in the design, §8.

## DEC-0277 — DEC-0276 is built, and during a replay the driver closes each archive record itself (S255)

**Status:** Accepted (S255, inside the scope of DEC-0276); built, not released · **Date:** 2026-12-27 (S255, Opus 5.6) · **Prompted by:** DEC-0276, plan row 15 · **Amends:** DEC-0276 · **Results:** `docs/RESTART-REFILL-DESIGN.md` §9

### Decision

1. **During a replay the driver ends WeeWX's packet loop (`BreakLoop`) as soon as a packet of the next record is in.** The design left the filing to WeeWX, which works in 5.6.0. WeeWX 5.0.0 holds two records open and loses the older one when a third begins.
2. **A packet leaves the driver's queue before it is handed over.** WeeWX drops the driver's generator at the end of a record; a packet still in it, after a late wind reading, used to be lost.
3. **`rxCheckPercent` is absent from replayed records** and from the one that holds the first live frame. The design named only the first record after a start.
4. **The file holds 10 to 20 minutes,** trimmed by rename once in ten minutes.
5. **The decoder gives up per transmitter,** after eight missed slots of that one.
6. **A reading held by the bad-wind rule (DEC-0259) when the driver was stopped goes out with the last frame's time** if the gap is over two minutes, so it stays in its own minute.
7. **An error in the replay costs one log line,** and the start goes on as before.
8. **The driver loads on WeeWX 5.0.0 again:** it has not since DEC-0232, because 5.0.0 keeps its schemas outside the `weewx` package.
9. **`tini` runs with `-s`,** so that it does not complain when Docker's own init runs in front of it.

### Evidence

- 479 cuts of 8 logged days, gaps of 3 s to 58 min: every record at a cut and the rain total match a driver that was never stopped.
- Real WeeWX 5.0.0 and 5.6.0: 18 kills in 51 minutes, twelve in the first 15 s of a minute. No record missing or doubled, and the loop file passes the contract checker. With `frame_log` off, the same kill loses a record.
- The whole decoder on a fake dongle, 16 runs: resume after 3 s to 1 h, two transmitters, stale and wrong hints.
- One fault was found by the logged days: a start right on the minute lost a record on WeeWX 5.0.0. Fixed, with a test.

### What it does not cover

- **Nothing ran on the real stick.** The first packet within 10 s, the timing across a real restart and a stop with a real decoder are for prod (DEC-0276's three restarts).
- The stop test runs in CI only (`scripts/stop_image.sh`).
- Replayed packets have no `freqError` and no barometer. With `no_catchup = True` nothing is replayed.

### Alternatives considered

- **Leave WeeWX 5.0.0 as it is:** the image has 5.6.0, but the driver is also installed without the image, and the same rule costs 5.6.0 nothing.
- **Hand WeeWX finished records from `genStartupRecords`:** the driver would have to repeat WeeWX's own averaging and unit handling.

## DEC-0278 — The next release is v2.10.0, packet logging stays on through its deploy, and rain another driver recorded is not counted again (S256)

**Status:** Accepted (S256; the deploy on the owner's yes in chat). In prod since 2026-12-27 2:27 PM ET; the first judged restart passed at 2:50 PM · **Date:** 2026-12-27 (S256, Opus 5.6) · **Prompted by:** plan row 16 waits for the Pi, so the release came first · **Amends:** DEC-0276 · **Applies:** DEC-0222, DEC-0246, DEC-0031

### Decision

1. **The number is v2.10.0.** Minor under DEC-0222: a consumer gains minutes and rain that a restart used to lose, and there is a new option, `frame_log`. Not a major: no key, unit, field, column or mount changes, and the contract stays 1.2. `loop-data.txt` can step back for a fraction of a second after a restart, which `docs/INTERFACES.md` §0 states; a reader that polls the file sees nothing wrong.
2. **`influx.py` becomes `0.20+ws.5` and `loop_json_writer.py` 1.2.1** in the same PR, because prod mounts both from the tenant checkout: the release's `marvinctl pull` puts them live at the same restart.
3. **The driver takes no rain baseline from the frame file when the database has records newer than the file's last frame.** Then another driver, or this one without its file, was running since and has counted the rain.
4. **Packet logging stays on until the release is in, and is turned off after it.** That restart is needed anyway. After the deploy it is the first ordinary restart on the new version, so it costs no record if DEC-0276 holds, and it judges DEC-0276. Turned off before the deploy it would cost one more lossy restart.
5. **`ops/restart_release.sh` accepts packet logging in the state it finds it,** reads enough of the log for it, and checks both mounted files' start lines.

### Evidence

- Reproduced in `tests/test_restart_refill.py`: a driver with the file, one without it for 10 minutes, then one with it again booked 11 tips where 1 was new. With the fix, right at 90 s, 10 and 50 minutes.
- Read on marvin (2026-12-27): `influx.py` and `loop_json_writer.py` are single-file mounts from the tenant root, still the v2.9.0 versions. The archive directory is mounted read-write and owned by the container's user, so `frame_log` needs no config edit.
- With packet logging on, 800 log lines are about four minutes; the release script waits up to four and looked for the start banner in the last 800.
- Decoder CPU on v2.9.0: 1,184 s in 72,550 s, 1.63% of one core. Without this number DEC-0267's 10% mark could not have been judged after the deploy.

### What it does not cover

- Rain that the other driver recorded inside the same minute as the file's last frame can still be counted twice: at most one minute's rain.
- When this was written, nothing of DEC-0267, DEC-0268, DEC-0276 or DEC-0277 had run on the real stick. Since then: `docs/RESTART-REFILL-DESIGN.md` §10.

### Alternatives considered

- **Logging off first, then the deploy:** simpler to think about, one more restart that loses one to three records, and no test in return.
- **Logging on for all three judged restarts:** the archive, the frame file and the driver's `replay:` and `resume:` lines are enough to judge them, and logging writes 29 MB a day.
- **Only a warning in the rollback steps:** users change image tags too, and would not read ours.

## DEC-0279 — The internal records stay in this public repo, with an index by reader; the two files GitHub could not show are split (S258)

**Status:** Accepted (S258, owner's yes in chat to the six-part proposal) · **Date:** 2026-12-29 (S258, Opus 5.6) · **Prompted by:** the last open part of the S112 public-maturity audit (Session C in `BACKLOG.md`) · **Applies:** DEC-0012, DEC-0213 · **Amends:** DEC-0030 (the full texts are three files, not one)

### Decision

1. **The records stay here.** `BOOT.md`, `CONSTANTS.md`, `MANIFEST.md`, the decisions, the errata and the rest do not move to the private ops repo.
2. **`docs/README.md` sorts every page by reader:** using it, contributing, maintainer's records. The README links it. A new page in `docs/` gets a line there.
3. **The full decisions are split by hundreds** (`docs/DECISIONS-0001-0099.md`, `-0100-0199`, `-0200-0299`; DEC-0300 starts a new file), and the changelog archive in two (`docs/CHANGELOG-ARCHIVE-S100-ON.md`, `-TO-S99`). The old paths hold a short pointer. History that names the old files is not rewritten.
4. **The tier labels keep their names and lose the model names in their descriptions.** The wiki, on but empty, goes off; the homepage link points to Docker Hub.

### Evidence

- The records have been public for months and are permanent in history. A search of all 388 tracked files for the private identifier list found none, with a positive control.
- Shipped code, tests and scripts cite 155 different decision and error numbers in 1,087 places. Moving the texts would leave outside readers with numbers that lead nowhere.
- GitHub showed `DECISIONS-FULL.md` (1.07 MB) and `CHANGELOG-ARCHIVE.md` (679 KB) without formatting, while `DECISIONS.md` (294 KB) was fine. The new files are 270 to 392 KB.
- The split is by byte slices: the parts put back together had the original's sha256. Two changes since: six links in the changelog archive, re-pointed because the file moved into `docs/`, and the blank line at the end of two of the decision files, which the commit check removes.

### Alternatives considered

- **Move the records to the private repo:** little privacy gained, since history keeps them, and it breaks the citations and the ops checks that read `BOOT.md` and `MANIFEST.md` here.
- **Move `BOOT.md`, `CONSTANTS.md` and `MANIFEST.md` into a subfolder:** the ops checks look for them at the top level.
- **Move `BACKLOG.md`:** 161 mentions in 20 files to update, for one line less in the file list.
