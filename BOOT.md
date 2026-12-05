# BOOT — weewx-rtldavis

**Always-load, tier 1; maintainer context (contributors: `README.md`, `CONTRIBUTING.md`).** Rewritten each session, never appended (STANDARD rule 1). Resolved items
are deleted; a conclusion survives as one line. Load with `CONSTANTS.md` + `MANIFEST.md` — nothing
else at start. Everything else is pulled by name from `MANIFEST.md`, on demand.

**What this repo is.** The driver + Docker build for a Davis 6263 / VP2+ ISS *passively intercepted*
at 915 MHz via an RTL-SDR Blog v3. A public, published WeeWX extension (Docker Hub + GitHub
releases), GPLv3. Its real contract is the **data it emits** (loop-JSON + InfluxDB line protocol),
not any one consumer. The dashboard is a **separate repo** — no dashboard changes here.

---

## ▶ Resume here (S220)

### What's settled (do not re-derive)

**v2.5.0 in prod since 2026-12-02 11:03:03 PM ET** (S215; image `099c1dbe…`, banner `0.20+ws.11`,
driver sha `dc49b5f7…`, librtlsdr v2.0.3). Rollback: `:v2.4.0-v4l-test-prod-pre-v2.5.0`
(`b599bf27…`), then `:v2.4.0` (`82220200…`): `marvinctl tag <it> …:marvin-live`, restart. DEC-0229's
time gate is unchanged (`-tolerance 0` in the live `cmd` is its off switch). **P0.8 phase 6 is built
out**; only its acceptance test is left. ROADMAP reconciled S212; **next check S222.**
**P1.9 closed S219:** DEC-0229's 30-day re-run held: 1 gap outside restarts (3 records, the 11-20
miss) against S188's 16 (50); 19 gate drops, none followed by a gap.

**S217 landed (on `dev`):** `:latest` = `:v2.5.0` (`5b884cfa…`); `lease_dir` deleted from the live
conf and rx-baseline copy (backups in `conf-archive/`, `20261204-095920`; live at the next restart);
DEC-0252 / ERR-0013 `windGust10` backfill and ERR-0014 (the 12-03 28 mph sample nulled) applied,
originals in `weewx-data/corrections/`. dash#1488 / PR #1490 guards the 10-minute gust line; its 12-03
`eh_rollup` row healed to 9 mph (S220).

**DEC-0229 in one line:** a CRC-valid noise frame re-anchored the hop clock (2 to 5 min loss); the
gate drops a frame over 100 ms off schedule. ERR-0012's on-schedule frames are out of its reach.
The crcstats line is lowercase, so `grep CRC` is a false zero. Gap check: `grep database` on the log,
keep the `Added record 2026-…` stamps, flag steps over 90 s. A past day's log is
`<tenant root>/logs/weewx.log.YYYY-MM-DD`; `marvinctl grep` takes one token and an absolute path.

**DEC-0234:** `loopjson` 1.2.0 in prod since 2026-11-12 22:42:25 ET (writer sha `8c2365d6…`).
Rollback: owner-run `git -C /srv/docker/weewx checkout 694938f -- loop_json_writer.py`, restart.
DEC-0242 shipped with it: `influx.py` `0.20+ws.3` (sha `c853eb82…`). Tag `influx-v0.20+ws.3` (the
workflow publishes the zip) is the owner's go. **Next DEC: DEC-0253. Next ERR: ERR-0015.**

**DEC-0236 is RUNNING (S216).** NAS `weewx-v4lab` (V4L, `:v2.4.0-v4l-test`, **gain 0 = automatic**,
60 s, `--restart no`, `/volume1/docker/weewx-v4lab`) last started **2026-12-04 03:19:14 ET**; prod's
`debug_rtld = 2` + `[[[user.rtldavis]]]` logger since the **00:49:53 ET** restart
(`ops/dec0236_logging.py prod-on`). Both log ` data:` frames. At gain 372 the V4L caught ~18% of
frames vs prod's ~92%, so `ops/dec0236_gain_sweep.sh` swept 0/207/297/372/445 by a pre-registered
rule; **automatic gain won** (16–18 frames a minute vs prod's 21–22, ~79%); scores in
`/volume1/docker/weewx-v4lab/sweep/scores.tsv`. Burn-in ends 12-05 03:19; **scored window stays 12-06
00:00 → 12-13 00:00 ET**; one `ops/ab_frames.py` readout after it (pre-registered on ops#440; it
judges a reference receiver, never the V4L against the v3). **Void if:** antenna move, NAS reboot, any
listen on the V4L, prod outage over 1 h, a kill/restart of `weewx-v4lab`. **No prod image swap or
restart before 12-14.** Revert on 12-14: the same marvin-sudo line with `prod-off` (Class C), then
`marvinctl restart weewx.service`. **V4L (S202):** a Blog V4L; only librtlsdr v2.0.3 drives it.
Test tags `v2.4.0-v4l-test` and `v2.4.0-v4l-rtl433-test`; `s202-v4l-test` is a record, never merged (job 2).
Findings: `docs/RTLSDR-V4-AND-PINNING.md`. V4L ~98% since the antenna was raised (11-26).

CI fails, not skips, the Go gate tests (DEC-0230). DEC-0233: `docs/INTERFACES.md` is a
specification. **Maintainers: check a MANIFEST edit with ops' `checks/manifest-coverage-sweep.sh`
before landing it.** DEC-0239: pytest fails a PR over the BOOT/MANIFEST caps.

Standing facts: images are multi-arch (DEC-0214/0215); SemVer per DEC-0222; the loop writer and
`influx.py` ship as extensions, prod mounts both; `t-weewx` (996:986) runs under `--cap-drop ALL`.
**#475 is parked on purpose.** Tests are pytest-only (#502). `doctor` exits 13 on marvin, correctly.
**Running code inside the prod container is a classifier-gated "production read"**; `exec-ro` on an
image is not. `marvinctl push` publishes a versioned tag (Class B, never `latest`). The v3's grant is
narrowed to its port: **tell marvin before moving its jack.** A relayed "yes" from a peer session
does not release a commit or merge: the owner answers in that session's own window (rule 7a).

### ▶▶ S220 JOB LIST

00. **Owner first.** (a) `RTLSDR_DEVICE` = the v3's serial in prod's unit: a restart, so **at
   12-14's prod-off restart** (the start log's `dongle:` line names it). (b) A NAS reboot voids DEC-0236; after one,
   re-read the V4L's USB node. (c) **#584:** DEC-0245 (B, accepted, not built); re-run its readout
   after a 25 mph event, on post-v2.5.0 data; `windGust10` is now continuous across the boundary.
   (d) **#625** (weewx 5.6.0): reviewed and merged to `dev` in S217; it reaches prod only with the
   first image built after 12-13 (a prod image swap is blocked until then).
1. **DEC-0236's run is live** (above): touch neither receiver; one status poll per session at most
   (frame counts by `nasctl grep data:` / `marvinctl grep data:`; **`nasctl grep` prefixes line
   numbers**, so strip `^[0-9]*:` before matching the date, or it reads a false zero). **12-13:**
   readout with the NAS peak memory, once marvin is back from HoG's UPS plug-pull that day. **Mon
   12-14:** prod-off + restart (ops#440, S220; also loads the `lease_dir` conf and the
   unit's `RTLSDR_DEVICE`), then kill `weewx-v4lab`. HoG's schedule inside the window: marvin reboot
   12-05 (no weewx deploys, pulls or restarts on marvin that day), Eddie update 12-07 (~45 s gap),
   marvin reboot 12-12; none voids DEC-0236 unless prod is out over 1 h. **Then #586** (Zaphod receiver, proposed)
   takes the V4L the day after the window ends, on the owner's yes.
2. **`s202-v4l-test` retires to a tag** (owner, S220). It is one Dockerfile commit (`3834fb2`):
   librtlsdr v2.0.3 (on `dev` since #623, in prod) plus rtl_433 25.12 (branch-only). It stays while
   it is the source of images in use: the NAS arm's `v2.4.0-v4l-test` and the first rollback
   `:v2.4.0-v4l-test-prod-pre-v2.5.0`. **When both** DEC-0236 is over (`weewx-v4lab` killed) **and**
   the first image built after 12-13 is in prod (v2.5.0 becomes the first rollback): annotated tag
   `record/s202-v4l-test` on `3834fb2`, delete the branch on origin and locally, drop that image from
   CONSTANTS' rollback chain. The rtl_433 change, if the 433 MHz work starts, is cherry-picked into
   a normal PR.
3. **Decisions and design:** ops#488 (dash fixing, hlf#724); ops#449 closes when the sweep reads
   `dev`; optional Go patch (exit when `ReadAsync` returns, its own DEC). **DEC-0249 (C3) is on
   `dev` since S218**: its own minor image after 12-13, with prod's live `[StdQC]` rain 0.3 → 0.6
   owner-run at the same restart (`docs/RAIN-CAP-DESIGN.md` §7). The held branch and its worktree
   can go once that PR merges.
4. **Upstream:** `docs/UPSTREAM-THREADS.md` refreshed S217 (#639); owner replies and the devsel
   patch on the owner's go.
5. The owner's shell sets `CHECK_SECRETS_REQUIRE_IDENTIFIERS=1`: a worktree needs
   `scripts/.identifiers` copied in.
6. **Phase 6's acceptance test** and the first arm64 run against a live radio. The NAS USB fault test
   stays proposed (`docs/RTLSDR-V4-AND-PINNING.md`).
7. **Watch only:** first `RtldavisDecoderFatal` (should pair with a unit restart) · `no bar_absolute`
   · WU gold star · OWM/Windy rain in mm (ERR-0010) · `Go burst gate dropped a frame` (last 11-08) ·
   first `unhealthy` · `rejecting implausible`, `unknown message type`, loopjson `not finite`. ops#440
   cleanup at the end (`BACKLOG.md`). Carry-forwards: `BACKLOG.md`.

## Current state (S220)

| Thing | State |
|---|---|
| Prod | marvin, `v2.5.0` since 2026-12-02 11:03 PM ET, weewx 5.5.2, gain 372, `debug_rtld = 2` for DEC-0236 since 12-04 00:49 ET. Writer 1.2.0 since 2026-11-12; `influx.py` ws.3 since the same restart; stored `windGust10` backfilled 12-04 (DEC-0252) |
| InfluxDB / monitor | `weewx-influxdb.service`; monitor sha `2f8a1eda…` (S193's message-only edit live at next restart), `REMEDY_MODE=none` |
| Reception | 99.9% mean at USB `5-1` |
| `main`/`dev` | `main` = v2.5.0 (`0282509`, `prod-baseline-20261202`, tag `v2.5.0`); `dev` = `main` plus S216 to S219 docs, scripts, ERR/DEC rows, weewx 5.6.0 and DEC-0249 |
| Docker Hub | `:latest` = `:v2.5.0` = multi-arch `5b884cfa…` (since 12-04); `:v2.5.0-amd64` = prod (`099c1dbe…`); plus the two V4L test tags |
| Trackers | repo: #625 (merged to `dev`, not in prod), #475 parked, #380, #514, #586, #584 · ops: #500, #498, #465, #440, #449, #488, #110 |

## Blockers

Unchanged from S145 except blocker 1: 1 freeze mechanism (DEC-0068/0094): short gaps measured
(DEC-0229); the 10-22 62 min outage was RF-class stalls, not #579's shape (S204); the long tail stays
unexplained, 2 RF-dead root cause (DEC-0081), 3 ERR-0005, 4 the 6-hourly email watch.

## Model tier

S220: Opus 5.5 (tracker answers only, no bare `/model`). S221: Sonnet unless a design call arises.

## Gotchas — `docs/GOTCHAS.md`

§1 any tool's zero/green · §2 any PR, merge or handoff write · §3 NAS, marvin or campaign · §4
judging live, dead or shipped.

_Last updated: 2026-12-05 (S220)._
