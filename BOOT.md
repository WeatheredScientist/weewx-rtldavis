# BOOT — weewx-rtldavis

**Always-load, tier 1; maintainer context (contributors: `README.md`, `CONTRIBUTING.md`).** Rewritten each session, never appended (STANDARD rule 1). Resolved items
are deleted; a conclusion survives as one line. Load with `CONSTANTS.md` + `MANIFEST.md` — nothing
else at start. Everything else is pulled by name from `MANIFEST.md`, on demand.

**What this repo is.** The driver + Docker build for a Davis 6263 / VP2+ ISS *passively intercepted*
at 915 MHz via an RTL-SDR Blog v3. A public, published WeeWX extension (Docker Hub + GitHub
releases), GPLv3. Its real contract is the **data it emits** (loop-JSON + InfluxDB line protocol),
not any one consumer. The dashboard is a **separate repo** — no dashboard changes here.

---

## ▶ Resume here (S230)

### ▶▶ FIRST (S231): v2.7.0 release PR #677 is open (bump to `ws.13`, notes drafted); merge, build and publish are the owner's yes

**Flash done 2026-12-20 (`ops#553`):** marvin power-cycled 11:10 to 11:14 PM ET, weewx stayed on marvin and
came back by itself; four archive minutes lost (11:11 to 11:14), no backfill. **Lifeboat (DEC-0256) is standby:**
`kit` and the V4L `rehearse` ran live 12-20 (GREEN, then stopped); `leave`, `return` and the merge hop have
never run live. A 12-20 kit and the v2.6.0 image stay on Foundation; any real use takes a fresh kit.
`docs/LIFEBOAT-RUNBOOK.md` is the order.

1. Read a week of `weewx-influxdb` `memory.peak` (#650, cap live since 12-13); a cap change shares the window.
2. Carries DEC-0254 (#668) and DEC-0255. **#677 holds the bump and `docs/RELEASE-NOTES-NEXT.md`** (fill the
   `host-setup.sh` sha256 on release day). DEC-0245 only if a 25 mph event came first. Build, restart and
   publish each need the owner's yes.
3. **`bash ops/restart_release.sh v2.7.0 --check`, then `--go`** (S230): no root hop, deploy-hold check first,
   verifies from `logs/weewx.log`. Never run with `--go` yet; `--check` passes the hold, then needs the merged `dev` tip.
   ops#482 answered S230: the V4L is free of port `1-3`; the Foundation cleanup and the stick's next home are the owner's call.
4. After prod: close #668; check whether #579 can close (DEC-0237, in prod since 12-02).

**v2.6.0 in prod since 2026-12-13 6:44 PM ET** (S227, moved from 12-14 by the owner): image `586d30c5…`,
driver `0.20+ws.12`, weewx 5.6.0, one record missed (18:45). DEC-0249, rain 0.6, the `RTLSDR_DEVICE`
pin, the influx cap `1536m/768m` and DEC-0236's prod-off (`debug_rtld = 1`) are all live. DEC-0236 is a
PASS (ops#440) and `weewx-v4lab` is killed. Rollback: `:v2.5.0-prod-pre-v2.6.0`, tag it `:marvin-live`,
restart.

### What's settled (do not re-derive)

DEC-0229's time gate is unchanged (`-tolerance 0` in the live `cmd` is its off switch). **P0.8 phase 6 is
built out** (acceptance test left, job 6). **ROADMAP reconciled S222; next check S232.**

**DEC-0253:** a record or a
null watch read is not a session (`CLAUDE.md`).

**DEC-0229 in one line:** a CRC-valid noise frame re-anchored the hop clock (2 to 5 min loss); the
gate drops a frame over 100 ms off schedule. ERR-0012's on-schedule frames are out of its reach.
The crcstats line is lowercase, so `grep CRC` is a false zero. Gap check: `grep database` on the log,
keep the `Added record 2026-…` stamps, flag steps over 90 s. A past day's log is
`<tenant root>/logs/weewx.log.YYYY-MM-DD`; `marvinctl grep` takes one token and an absolute path.

**DEC-0234:** `loopjson` 1.2.0 in prod since 2026-11-12 22:42:25 ET (writer sha `8c2365d6…`).
Rollback: owner-run `git -C /srv/docker/weewx checkout 694938f -- loop_json_writer.py`, restart.
DEC-0242 shipped with it: `influx.py` `0.20+ws.3` (sha `c853eb82…`). Tag `influx-v0.20+ws.3` is the owner's go. **Next DEC: DEC-0257. Next ERR: ERR-0016.**

**V4L (S202):** a Blog V4L; only librtlsdr v2.0.3 drives it; ~98% since the antenna was raised (11-26).
Findings: `docs/RTLSDR-V4-AND-PINNING.md`.

CI fails, not skips, the Go gate tests (DEC-0230). DEC-0233: `docs/INTERFACES.md` is a
specification. **Maintainers: check a MANIFEST edit with ops' `checks/manifest-coverage-sweep.sh`
before landing it.**

Standing facts: images are multi-arch (DEC-0214/0215); SemVer per DEC-0222; the loop writer and
`influx.py` ship as extensions, prod mounts both; `t-weewx` (996:986) runs under `--cap-drop ALL`.
**#475 is parked on purpose.**
**Running code inside the prod container is a classifier-gated "production read"**; `exec-ro` on an
image is not. `marvinctl push` publishes a versioned tag (Class B, never `latest`). The v3's grant is
narrowed to its port: **tell marvin before moving its jack.** A relayed "yes" from a peer session
does not release a commit or merge: the owner answers in that session's own window (rule 7a).

### ▶▶ S230 JOB LIST

00. **Owner first.** (a) **#584:** DEC-0245 (B, accepted, not built); re-run its readout after a 25 mph event, on
   post-v2.5.0 data; its margin needs a re-measure (DEC-0254). (b) **Vue wind** (DEC-0255, default `vp2`):
   unverified on a Vue; a Vue owner's log and console readings would close it.
1. **#586** (Zaphod receiver, proposed) may take the V4L, on the owner's yes.
2. **`s202-v4l-test`** retired to tag `record/s202-v4l-test` (S227). Cherry-pick its rtl_433 change if the
   433 MHz work starts.
3. **Decisions and design:** optional Go patch (exit when `ReadAsync` returns, its own DEC). The held
   `claude/c3-rain-confirm-a9f413` branch can go (DEC-0249 is in prod).
4. **Upstream:** `docs/UPSTREAM-THREADS.md` refreshed S217 (#639); owner replies and the devsel
   patch on the owner's go.
5. The owner's shell sets `CHECK_SECRETS_REQUIRE_IDENTIFIERS=1`: a worktree needs
   `scripts/.identifiers` copied in.
6. **Phase 6's acceptance test** and the first arm64 run against a live radio. The NAS USB fault test
   stays proposed (`docs/RTLSDR-V4-AND-PINNING.md`).
7. **Watch only:** first `RtldavisDecoderFatal` (should pair with a unit restart) · `no bar_absolute`
   · WU gold star · OWM/Windy rain in mm (ERR-0010) · `Go burst gate dropped a frame` (last 11-08) ·
   first `unhealthy` · RH fog trigger (`BACKLOG.md`) · `rejecting implausible`, `unknown message type`, loopjson `not finite`. ops#440
   cleanup at the end (`BACKLOG.md`). Carry-forwards: `BACKLOG.md`.
8. **Design round now due (ops#524 + ops#110):** the cheap HLF-spec sensor box (T/RH, barometer,
   mains plus wifi, WeeWX archive, calibrated beside the Davis); wind and a V4L link later. Confirm
   the dates (Jan, Feb, Jun 2027). Site and host are the owner's; the site never enters a repo.
   Hardware (ops#465 B5): Pi 5 16 GB plus one more board, non-915 MHz preferred.

## Current state (S230)

| Thing | State |
|---|---|
| Prod | marvin, `v2.6.0` since 2026-12-13 6:44 PM ET, weewx 5.6.0, gain 372, `debug_rtld = 1`. Writer 1.2.0 since 2026-11-12; `influx.py` ws.3 |
| InfluxDB / monitor | `weewx-influxdb.service`; monitor sha `2f8a1eda…` (S193's message-only edit live at next restart), `REMEDY_MODE=none` |
| Reception | 99.9% mean at USB `5-1` |
| `main`/`dev` | `main` = v2.6.0 (`prod-baseline-20261213`, tag `v2.6.0`); `dev` = `main` plus DEC-0254, DEC-0255 and docs |
| Docker Hub | `:latest` = `:v2.6.0` = multi-arch `69487098…` (12-14); `:v2.6.0-amd64` = prod (`586d30c5…`) |
| Trackers | repo: #475 parked, #380, #514, #586, #584, #650, #668 · ops: #553, #470, #465, #440, #110 |

## Blockers

Unchanged from S145 except blocker 1: 1 freeze mechanism (DEC-0068/0094): short gaps measured
(DEC-0229); the 10-22 62 min outage was RF-class stalls, not #579's shape (S204); the long tail stays
unexplained, 2 RF-dead root cause (DEC-0081), 3 ERR-0005, 4 the 6-hourly email watch.

## Model tier

S231: Sonnet unless a design call arises.

## Gotchas — `docs/GOTCHAS.md`

§1 any tool's zero/green · §2 any PR, merge or handoff write · §3 NAS, marvin or campaign · §4
judging live, dead or shipped.

_Last updated: 2026-12-21 (S230)._
