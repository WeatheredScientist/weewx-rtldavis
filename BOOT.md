# BOOT — weewx-rtldavis

**Always-load, tier 1; maintainer context (contributors: `README.md`, `CONTRIBUTING.md`).** Rewritten each session, never appended (STANDARD rule 1). Resolved items
are deleted; a conclusion survives as one line. Load with `CONSTANTS.md` + `MANIFEST.md` — nothing
else at start. Everything else is pulled by name from `MANIFEST.md`, on demand.

**What this repo is.** The driver + Docker build for a Davis 6263 / VP2+ ISS *passively intercepted*
at 915 MHz via an RTL-SDR Blog v3. A public, published WeeWX extension (Docker Hub + GitHub
releases), GPLv3. Its real contract is the **data it emits** (loop-JSON + InfluxDB line protocol),
not any one consumer. The dashboard is a **separate repo** — no dashboard changes here.

---

## ▶ Resume here (S234)

### ▶▶ FIRST (S235): delete the old InfluxDB token, then the Pi 4 test bed

S234 replaced weewx's InfluxDB write token (ops#543; #701, #702) and answered #673. DEC-0259's bad-wind rule is on `dev`, not released.
**Watch for a windy day** (job 1): its packet log rotates off marvin, so ask the owner to copy it soon after.

1. **After marvin's power-off test** (Tue 2026-12-22, 8:10 PM ET, ops#555): once the all-clear is posted, check that weewx
   came back. No deploy, restart or token step from 8:00 PM until then.
2. **ops#543, the last step:** weewx writes on `sha256-61568236`; the leaked `sha256-ef8e9af8` has been **off, not deleted**,
   since 12-22 5:41 PM ET. From 12-23, 5:45 PM ET: look for refused logins in the `weewx-influxdb` log, then the owner runs
   `bash ops/rotate_influx_token.sh --delete-old` (cannot be undone). Then a fresh lifeboat kit (the staged one holds the
   old token) and the row in ops `CONSTANTS.md` §5.
3. **Pi 4 test bed** (`docs/PI4-TESTBED-DESIGN.md`, proposed, #682): waits on the owner's answers to its §8;
   the arm64 image it needs is out.
   At acceptance: a DEC, retire the Zaphod design, close #586.
4. **Owner's:** delete the stray Docker Hub repo `weewx-rtldavisatest` (S231's typo; it holds only a v2.7.0 copy).
5. Owed on marvin: remove `builds-v4l-test/` and the two test images (`BACKLOG.md`). The Foundation cleanup waits
   for the owner's go (ops#482).

**Lifeboat (DEC-0256) is standby:** `kit` and the V4L `rehearse` ran live 12-20; `leave`, `return` and the merge
hop have never run live. Any real use takes a fresh kit. `docs/LIFEBOAT-RUNBOOK.md` is the order.
Prod rollback: `:v2.7.0-prod-pre-v2.8.0`, tag it `:marvin-live`, restart.

### What's settled (do not re-derive)

DEC-0229's time gate is unchanged (`-tolerance 0` in the live `cmd` is its off switch). **P0.8 phase 6 is
built out** (acceptance test left, job 6). **ROADMAP reconciled S231; next check S242.**

**DEC-0253:** a record or a
null watch read is not a session (`CLAUDE.md`).

**DEC-0229 in one line:** a CRC-valid noise frame re-anchored the hop clock (2 to 5 min loss); the
gate drops a frame over 100 ms off schedule. ERR-0012's on-schedule frames are out of its reach.
The crcstats line is lowercase, so `grep CRC` is a false zero. Gap check: `grep database` on the log,
keep the `Added record 2026-…` stamps, flag steps over 90 s. A past day's log is
`<tenant root>/logs/weewx.log.YYYY-MM-DD`; `marvinctl grep` takes one token and an absolute path.

**DEC-0234:** `loopjson` 1.2.0 in prod since 2026-11-12 22:42:25 ET (writer sha `8c2365d6…`).
Rollback: owner-run `git -C /srv/docker/weewx checkout 694938f -- loop_json_writer.py`, restart.
DEC-0242 shipped with it: `influx.py` `0.20+ws.3` (sha `c853eb82…`). Tag `influx-v0.20+ws.3` is the owner's go, from `main`:
`dev`'s copy changed in #699 and is `ws.4` at the next release. **Next DEC: DEC-0260. Next ERR: ERR-0016.**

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

### ▶▶ JOB LIST

00. **Owner first.** **Vue wind** (DEC-0255, default `vp2`): unverified on a Vue; a Vue owner's log and console
   readings would close it.
1. **#584 stays open** (`docs/DAVIS-PARITY-DESIGN.md`): we keep our own false-gust check; our 6313 recorded a false
   gust. Waiting on cdavis289 (firmware emulator) for a packet format: show the owner any extract first. The
   6313 corrects wind speed, close to our table (§6): keep the table. DEC-0259's bad-wind rule is on `dev`:
   **before any release, replay it on a windier day's packets** (the ten saved days peak at 21 mph). Real gusts above 26 mph are untested.
2. **`s202-v4l-test`** retired to tag `record/s202-v4l-test` (S227). Cherry-pick its rtl_433 change if the
   433 MHz work starts.
3. **DEC-0258** has never met a real unplugged dongle; its log line is `sample stream ended (USB, not RF)`.
4. **Upstream:** `docs/UPSTREAM-THREADS.md` refreshed S217 (#639); owner replies and the devsel
   patch on the owner's go.
5. The owner's shell sets `CHECK_SECRETS_REQUIRE_IDENTIFIERS=1`: a worktree needs
   `scripts/.identifiers` copied in.
6. **Phase 6's acceptance test** and the first arm64 run against a live radio. The NAS USB fault test
   stays proposed (`docs/RTLSDR-V4-AND-PINNING.md`).
7. **Watch only:** first `RtldavisDecoderFatal` (should pair with a unit restart) · `no bar_absolute`
   · WU gold star · OWM/Windy rain in mm (ERR-0010) · `Go burst gate dropped a frame` (last 12-20) ·
   first `unhealthy` · RH fog trigger (`BACKLOG.md`) · `rejecting implausible`, `unknown message type`, loopjson `not finite`. ops#440
   cleanup at the end (`BACKLOG.md`). Carry-forwards: `BACKLOG.md`.
8. **Sensor box (ops#524 + ops#110): back burner** (owner, 12-13) until a station is in hand and a host has agreed;
   ops#110 stays a Jan to Feb 2027 design round. ops#465 B5 waits on the owner's free time.

## Current state (S234)

| Thing | State |
|---|---|
| Prod | marvin, `v2.8.0` since 2026-12-21 8:54 PM ET, weewx 5.6.0, gain 372, `debug_rtld = 1`. Writer 1.2.0 since 2026-11-12; `influx.py` ws.3 |
| InfluxDB / monitor | `weewx-influxdb.service`; monitor sha `2f8a1eda…` (S193's message-only edit live at next restart), `REMEDY_MODE=none` |
| Reception | 99.9% mean at USB `5-1` |
| `main`/`dev` | `main` = v2.8.0 (`prod-baseline-20261221b`, tag `v2.8.0`); `dev` = `main` plus DEC-0259 (`rtldavis.py`, `influx.py`), the token tool and docs |
| Docker Hub | `:latest` = `:v2.8.0` = `9bc4ef14…` (12-21); `-amd64` = prod (`eaaa5e4a…`) |
| Trackers | repo: #475 parked, #380, #514, #584, #586, #673 (new user installing) · ops: #543, #524, #470, #465, #110 |

## Blockers

Unchanged from S145 except blocker 1: 1 freeze mechanism (DEC-0068/0094): short gaps measured
(DEC-0229); the 10-22 62 min outage was RF-class stalls, not #579's shape (S204); the long tail stays
unexplained, 2 RF-dead root cause (DEC-0081), 3 ERR-0005, 4 the 6-hourly email watch.

## Model tier

S235: Sonnet for the token deletion; a design call moves up.

## Gotchas — `docs/GOTCHAS.md`

§1 any tool's zero/green · §2 any PR, merge or handoff write · §3 NAS, marvin or campaign · §4
judging live, dead or shipped.

_Last updated: 2026-12-22 (S234)._
