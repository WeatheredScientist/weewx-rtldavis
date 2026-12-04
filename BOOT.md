# BOOT — weewx-rtldavis

**Always-load, tier 1; maintainer context (contributors: `README.md`, `CONTRIBUTING.md`).** Rewritten each session, never appended (STANDARD rule 1). Resolved items
are deleted; a conclusion survives as one line. Load with `CONSTANTS.md` + `MANIFEST.md` — nothing
else at start. Everything else is pulled by name from `MANIFEST.md`, on demand.

**What this repo is.** The driver + Docker build for a Davis 6263 / VP2+ ISS *passively intercepted*
at 915 MHz via an RTL-SDR Blog v3. A public, published WeeWX extension (Docker Hub + GitHub
releases), GPLv3. Its real contract is the **data it emits** (loop-JSON + InfluxDB line protocol),
not any one consumer. The dashboard is a **separate repo** — no dashboard changes here.

---

## ▶ Resume here (S217)

### What's settled (do not re-derive)

**v2.5.0 in prod since 2026-12-02 11:03:03 PM ET** (S215; image `099c1dbe…`, banner `0.20+ws.11`,
driver sha `dc49b5f7…`, librtlsdr v2.0.3): DEC-0235 (`RTLSDR_DEVICE`, `doctor` listing), DEC-0232's
starter schema, DEC-0237 (`RtldavisDecoderFatal` after `RTLDAVIS_EXIT_AFTER` = 3 decoder exits),
DEC-0240/0244 (starter conf), DEC-0247, DEC-0251 (#620: message 9's gust Envoy-corrected; ERR-0013
dates the ~1 mph step) and DEC-0238's pin. The start log read `dongle: using 0 of 1` (the v3), one
missed record (23:03). Rollback: `:v2.4.0-v4l-test-prod-pre-v2.5.0` (`b599bf27…`, v2.4.0 on
librtlsdr v2.0.3), then `:v2.4.0` (`82220200…`): `marvinctl tag <it> …:marvin-live`, restart.
DEC-0229's time gate is unchanged (`-tolerance 0` in the live `cmd` is its off switch). **P0.8 phase
6 is built out**; only its acceptance test is left. ROADMAP reconciled S212; **next check S222.**

**DEC-0229 in one line:** a CRC-valid noise frame re-anchored the hop clock (2 to 5 min loss); the
gate drops a frame over 100 ms off schedule. ERR-0012's on-schedule frames are out of its reach.
**One gap it missed (S210b):** 11-20 02:23 to 02:27 ET, evidence for #536. The crcstats line is
lowercase, so `grep CRC` is a false zero. Gap check: `grep database` on the log, keep the `Added record
2026-…` stamps, flag steps over 90 s. A past day's log is `<tenant root>/logs/weewx.log.YYYY-MM-DD`;
`marvinctl grep` takes one token and an absolute path.

**DEC-0234:** `loopjson` 1.2.0 **in prod since 2026-11-12 22:42:25 ET** (writer sha `8c2365d6…`).
Rollback: owner-run `git -C /srv/docker/weewx checkout 694938f -- loop_json_writer.py`, restart.
**DEC-0242 shipped with the same restart:** `influx.py` `0.20+ws.3` (sha `c853eb82…`) logged
`service version is 0.20+ws.3` and the one `lease_dir … ignored` line. Owner: delete `lease_dir` from
the live conf and its rx-baseline copy; heartofgold may drop `/nas-lease`. Tag
`influx-v0.20+ws.3` (the workflow publishes the zip) is the owner's go. **Next DEC: DEC-0252.**

**DEC-0236 is RUNNING (S216).** NAS `weewx-v4lab` started **2026-12-04 00:46:26 ET** (V4L,
`:v2.4.0-v4l-test`, gain 372, 60 s, `--restart no`, `/volume1/docker/weewx-v4lab`, set up by
`ops/dec0236_nas_start.sh` at `ef727be`); prod's `debug_rtld = 2` + `[[[user.rtldavis]]]` logger
since the **00:49:53 ET** restart (`ops/dec0236_logging.py prod-on`). Both log ` data:` frames.
**Amended S216:** at gain 372 the V4L caught ~18% of frames vs prod's ~92%, so
`ops/dec0236_gain_sweep.sh` (detached, ~95 min) picks the NAS gain by a pre-registered rule (arms
0/207/297/372/445, median of three, ties to 372) and restarts `weewx-v4lab` at the winner;
results in `/volume1/docker/weewx-v4lab/sweep.log` and `sweep/scores.tsv`. The restart resets the
burn-in; **scored window stays 12-06 00:00 → 12-13 00:00 ET**; one `ops/ab_frames.py`
readout after it (pre-registered on ops#440; it judges a reference receiver, never the V4L against
the v3). **Void if:** antenna move, NAS reboot, any listen on the V4L, prod outage over 1 h, a
kill/restart of `weewx-v4lab`. **No prod image swap or restart until 12-13.** Revert after: the same
marvin-sudo line with `prod-off` (Class C), then `marvinctl restart weewx.service`. **V4L (S202):** the NAS stick is a Blog V4L; only librtlsdr v2.0.3 drives
it. Test tags `v2.4.0-v4l-test` and `v2.4.0-v4l-rtl433-test`; source branch **`s202-v4l-test`
pushed S204 as a record, never merged.** Findings: `docs/RTLSDR-V4-AND-PINNING.md`.
`weewx-v4ltest` is killed, kept (not removed). **V4L ~98%** since the antenna was raised away from the electronics (11-26 afternoon); 2 AM backup dip now ~1 pt. Keep it there for DEC-0236.

CI fails, not skips, the Go gate tests (DEC-0230). DEC-0233: `docs/INTERFACES.md` is a
specification. **Maintainers: check a MANIFEST edit with ops' `checks/manifest-coverage-sweep.sh` before landing
it** (`MANIFEST_COVERAGE_FIXTURE_DIR` reads the local branch; not a contributor step).
DEC-0239: pytest fails a PR over the BOOT/MANIFEST caps (`tests/test_tier_caps.py`).

Standing facts: images are multi-arch (DEC-0214/0215); SemVer per DEC-0222; the loop writer and
`influx.py` ship as extensions, prod mounts both; `t-weewx` (996:986) runs under `--cap-drop ALL`.
**#475 is parked on purpose.** Tests are pytest-only (#502). `doctor` exits 13 on marvin, correctly.
**Running code inside the prod container is a classifier-gated "production read"**; `exec-ro` on an
image is not. `marvinctl push` publishes a versioned tag (Class B, never `latest`). The v3's grant is
narrowed to its port: **tell marvin before moving its jack.**

### ▶▶ S217 JOB LIST

00. **Owner first.** (a) `RTLSDR_DEVICE` = the v3's serial in prod's unit (owner-run unit edit; the
   start log's `dongle:` line names it). (b) The `lease_dir` deletions above. (c) `:latest` →
   `:v2.5.0` (DEC-0078, the owner's move). (d) A NAS reboot voids DEC-0236; after one, re-read the V4L's USB node.
   (e) **#584:** DEC-0245 (B, accepted, not built); re-run its readout after a 25 mph event first,
   on post-v2.5.0 data (DEC-0251 removed a 1 mph bias between its inputs).
0. **Release done (S215):** `:v2.5.0` multi-arch (`5b884cfa…`), tags `v2.5.0` + `prod-baseline-20261202`
   on `main` (`0282509`), GitHub release with its three assets. Only `:latest` (00c) is left.
1. **#620's backfill** (ERR-0013): the archive and InfluxDB `windGust10` from 10-28 to 12-02 23:03 ET;
   exact below raw 20 mph, approximate above (no raw angle archived). A DEC if done. #620 closes
   with a comment now that the fix is in prod.
2. **DEC-0236's run is live** (above). **First: confirm the sweep finished** (`SWEEP DONE` in
   `sweep.log`), the winner, the restart time, and ` data:` lines at the new gain; if the sweep
   was posted on ops#440 already, just check it. Then touch neither receiver; one status poll per session at most
   (frame counts by `nasctl grep data:` / `marvinctl grep data:`). On/after 12-13: readout with the
   NAS peak memory, then prod-off + restart, then kill `weewx-v4lab`. **Then #586** (Zaphod receiver, proposed)
   takes the V4L the day after the window ends, on the owner's yes.
3. **Decisions and design:** ops#488 (dash fixing, hlf#724); ops#449 closes when the sweep reads
   `dev`; optional Go patch (exit when `ReadAsync` returns, its own DEC). C3: confirm-on-reject on
   held `claude/c3-rain-confirm-a9f413` (`454f638`, DEC-0249, cap 45), its own minor now that
   v2.5.0 is out. #625 (weewx 5.6.0, dependabot) is unreviewed.
4. **Gate results since 11-21 10:55 ET**; due now (2026-12-04): re-run `ops/garbage_gap_corr.py` over 30
   days (#536 open until then).
5. **Upstream:** lheijst/rtldavis#2, weewx-influx2#1, matthewwall/weewx-wcloud#6, #514; the devsel
   patch on the owner's go. Keep `docs/UPSTREAM-THREADS.md` current.
6. The owner's shell sets `CHECK_SECRETS_REQUIRE_IDENTIFIERS=1`: a worktree needs
   `scripts/.identifiers` copied in.
7. **Phase 6's acceptance test** and the first arm64 run against a live radio. The NAS USB fault test
   stays proposed (`docs/RTLSDR-V4-AND-PINNING.md`).
8. **Watch only:** first `RtldavisDecoderFatal` (should pair with a unit restart) · `no bar_absolute`
   · WU gold star · OWM/Windy rain in mm (ERR-0010) · `Go burst gate dropped a frame` (last 11-08) ·
   first `unhealthy` · `rejecting implausible`, `unknown message type`, loopjson `not finite`. ops#440
   cleanup at the end (`BACKLOG.md`). Carry-forwards: `BACKLOG.md`.

## Current state (S217)

| Thing | State |
|---|---|
| Prod | marvin, `v2.5.0` since 2026-12-02 11:03 PM ET, weewx 5.5.2, gain 372, `debug_rtld = 2` for DEC-0236 since 12-04 00:49 ET. Writer 1.2.0 since 2026-11-12 22:42 ET; `influx.py` ws.3 since the same restart |
| InfluxDB / monitor | `weewx-influxdb.service`; monitor sha `2f8a1eda…` (S193's message-only edit live at next restart), `REMEDY_MODE=none` |
| Reception | 99.9% mean at USB `5-1`; the v2.5.0 restart cost one record (12-02 23:03) |
| `main`/`dev` | `main` = v2.5.0 (`0282509`, `prod-baseline-20261202`, tag `v2.5.0`); `dev` = `main` plus docs |
| Docker Hub | `:v2.5.0-amd64` = prod (`099c1dbe…`); `:v2.5.0` = multi-arch `5b884cfa…`; `:latest` = `:v2.4.0` until the owner moves it; plus the two V4L test tags |
| Trackers | repo: #620 (backfill), #579 (DEC-0237, now in prod), #625, #536, #475 parked, #380, #514, #586, #584 · ops: #500 (one script, one credential), #498, #465, #440, #449, #488, #110 |

## Blockers

Unchanged from S145 except blocker 1: 1 freeze mechanism (DEC-0068/0094): short gaps measured
(DEC-0229); the 10-22 62 min outage was RF-class stalls, not #579's shape (S204); the long tail stays
unexplained, 2 RF-dead root cause (DEC-0081), 3 ERR-0005, 4 the 6-hourly email watch.

## Model tier

S214–S216: Opus 5.5 (no bare `/model`). S217: Sonnet unless #620's backfill becomes a design call.

## Gotchas — `docs/GOTCHAS.md`

§1 any tool's zero/green · §2 any PR, merge or handoff write · §3 NAS, marvin or campaign · §4
judging live, dead or shipped.

_Last updated: 2026-12-04 (S216)._
