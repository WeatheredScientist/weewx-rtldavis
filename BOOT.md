# BOOT — weewx-rtldavis

**Always-load, tier 1; maintainer context (contributors: `README.md`, `CONTRIBUTING.md`).** Rewritten each session, never appended (STANDARD rule 1). Resolved items
are deleted; a conclusion survives as one line. Load with `CONSTANTS.md` + `MANIFEST.md` — nothing
else at start. Everything else is pulled by name from `MANIFEST.md`, on demand.

**What this repo is.** The driver + Docker build for a Davis 6263 / VP2+ ISS *passively intercepted*
at 915 MHz via an RTL-SDR Blog v3. A public, published WeeWX extension (Docker Hub + GitHub
releases), GPLv3. Its real contract is the **data it emits** (loop-JSON + InfluxDB line protocol),
not any one consumer. The dashboard is a **separate repo** — no dashboard changes here.

---

## ▶ Resume here (S259)

### ▶▶ FIRST: the plan (DEC-0262, reordered by DEC-0266), `docs/ROADMAP.md` "The S239 plan"

**v2.10.0 is in prod since 12-27 2:27 PM ET** (S256, DEC-0278; one record lost, 2:27 PM). It carries: a restart keeps its records (DEC-0276/0277), miss
causes and the time gate's hole (DEC-0267 to DEC-0269), `influx.py` ws.5, the loop writer 1.2.1, `paho-mqtt`.
**The first of three judged restarts PASSED** (12-27 2:50 PM, packet logging off): first packet 1.8 s after the decoder's start, no record missing, 19 packets
replayed. It was dry, so the rain mark is hardly tested. **Two ordinary restarts are left:** judge each by `docs/RESTART-REFILL-DESIGN.md` §10.
**Published 12-27:** `main`, the GitHub release, Docker Hub `:v2.10.0`, `influx-v0.20+ws.5`, `loopjson-v1.2.1`. **`:latest` moved 12-28** (owner's yes),
after a clean first night.
**On `dev` for the next release:** no internal numbers in log lines, a US default config (S257), and a clock jump no longer counts as a stall (DEC-0280). Bump the driver and `loop_json_writer.py` then.
A new page in `docs/` gets a line in `docs/README.md` (DEC-0279).
**DEC-0266:** the Heltec board is a second way in, supported once its WeeWX half (§11 Part A) passes on any always-on computer.
Our misses are 56% on channels 38 and 40, not weak signal; the V4L missed the same. Our two extensions pass against a simulated Heltec board (DEC-0270; not Part A).
**Released 12-26, not in the image or prod:** `readingqc-v1.0.0` (S249) and `loopmqtt-v1.0.0` (S251, DEC-0275). The other two MQTT
extensions were not run: say nothing about them in public.
Packet logs: marvin's `weewx.log.2026-12-23` and `.2026-12-24` (kept to about 01-22), and 12-26 1:58 PM to 12-27 2:50 PM ET. Packet logging is off.

1. **The Pi 400 (`arthur`) is up and receiving** (12-30; v2.10.0 with the V4L, our first live radio on arm64). **The quick start did not pass** (55 min and our help; the bar is 30 min alone): the page is fixed, and a clean rerun is still owed.
   98% at its first spot; moved 12-30 to its lasting one: **80%, mostly weak signal**. 60 s records are on. **Next:** move the antenna until 15 min
   average 90%, then 24 h to settle and 72 h scored (`docs/PI4-TESTBED-DESIGN.md` §4); then the comparison, 9 days. Root there needs the owner's password. Drive: watch SMART 187 (167 on 12-30).
   **Two Heltec boards are ordered** (owner, 12-25; V4.3 **R2** and **R8**, 902-928 MHz), not delivered. The R2 comes first, likely as a backup receiver;
   then the R8 (the firmware refuses it today). Part A waits only for the R2. The dashboard rides it (ops#576): post there when it starts.
2. DEC-0264's live check on v2.9.0 passed 12-27: 1,445 records, none showed or hid a miss that was not its own. DEC-0265 has no live test; the watch is below.
   **From 01-03, DEC-0267's week on v2.10.0:** 90% of misses named other than "garbled", decoder CPU under 1.80% of a core (v2.9.0: 1.63%; about 11% more
   decoding work on the Mac). What channels 38 and 40 mean is fixed in advance (`docs/MISS-CAUSE-DESIGN.md` §6).
3. `:latest` moves only by `scripts/move_latest.sh`; the stray `weewx-rtldavisatest` repo is still gone (12-25).
4. The Foundation cleanup waits for the owner (ops#482).

**Lifeboat (DEC-0256) is standby:** the V4L `rehearse` ran live 12-20, and the kit was remade 12-23 for v2.8.0; `leave`, `return` and the merge
hop have never run live. Any real use takes a fresh kit. `docs/LIFEBOAT-RUNBOOK.md` is the order.
Prod rollback: `:v2.9.0-prod-pre-v2.10.0`, tag it `:marvin-live`, restart. The mounted files: owner-run `git -C /srv/docker/weewx checkout 72425a4 -- influx.py
loop_json_writer.py`, restart. Only the restart refill: an empty `frame_log =` in the live `[Rtldavis]`, restart.

### What's settled (do not re-derive)

DEC-0229's time gate runs with DEC-0265's change (`-tolerance 0` in the live `cmd` turns it off). `-maxmissed` stays 51: ten logged days had no run of 2 to 51 misses outside 12-06. On 12-06 marvin's time
service stepped its clock, very likely on a bad pool server; it has six sources since 12-25 (ops#581). **P0.8 phase 6 is built out** (acceptance test left, job 6). **ROADMAP reconciled S254,
next by S264.**

**DEC-0253:** a record or a
null watch read is not a session (`CLAUDE.md`).

**DEC-0229 in one line:** a CRC-valid noise frame re-anchored the hop clock (2 to 5 min loss); the
gate drops a frame over 100 ms off schedule. ERR-0012's on-schedule frames are out of its reach.
The crcstats line is lowercase, so `grep CRC` is a false zero. Gap check: `grep database` on the log,
keep the `Added record 2026-…` stamps, flag steps over 90 s. A past day's log is
`<tenant root>/logs/weewx.log.YYYY-MM-DD`; `marvinctl grep` takes one token and an absolute path.

In prod since 12-27: the loop writer 1.2.1 (sha `632e290c…`) and `influx.py` `0.20+ws.5` (sha `f2fdd2ef…`). **Next DEC: DEC-0281. Next ERR: ERR-0016.**

**V4L (S202):** a Blog V4L; only librtlsdr v2.0.3 drives it; ~98% since the antenna was raised (11-26).
Findings: `docs/RTLSDR-V4-AND-PINNING.md`.

CI fails, not skips, the Go gate tests (DEC-0230). DEC-0233: `docs/INTERFACES.md` is a
specification. **Maintainers: check a MANIFEST edit with ops' `checks/manifest-coverage-sweep.sh`
before landing it.**

Standing facts: images are multi-arch (DEC-0214/0215); SemVer per DEC-0222; the loop writer and
`influx.py` ship as extensions, prod mounts both; `t-weewx` (996:986) runs under `--cap-drop ALL`.
**Running code inside the prod container is a classifier-gated "production read"**; `exec-ro` on an
image is not. `marvinctl push` publishes a versioned tag (Class B, never `latest`). The v3's grant is
narrowed to its port: **tell marvin before moving its jack.** A relayed "yes" from a peer session
does not release a commit or merge: the owner answers in that session's own window (rule 7a).

### ▶▶ JOB LIST

00. **Owner first.** **Vue wind** (DEC-0255, default `vp2`): unverified on a Vue; a Vue owner's log and console
   readings would close it.
1. **#584 stays open** (`docs/DAVIS-PARITY-DESIGN.md`): we keep our own false-gust check; our 6313 recorded a false
   gust. cdavis289's emulated VP2 console (3.88) accepted our five stored gusts, but lets their false 58 and 117 mph
   through on two matching stored-gust reports. We sent four windy-night events on 12-24. We still owe the 6313's readings
   for those times, from the owner, who sees the draft first. The 6313 corrects wind speed, close to our table (§6): keep
   the table. DEC-0259's bad-wind rule is in prod, tested to 26 mph raw; the step limit stays until stronger wind is tested.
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
   · WU gold star · OWM/Windy rain in mm (ERR-0010) · `Go burst gate dropped a frame` (last 12-20) · `Go time gate moved the schedule` ·
   first `unhealthy` · RH fog trigger (`BACKLOG.md`) · `rejecting implausible`, `unknown message type`, loopjson `not finite`. ops#440
   cleanup at the end (`BACKLOG.md`). Carry-forwards: `BACKLOG.md`.
8. **Sensor box (ops#524 + ops#110): back burner** (owner, 12-13) until a station is in hand and a host has agreed;
   ops#110 stays a Jan to Feb 2027 design round. ops#465: the dashboard goes on `arthur` after its scored days (post there when they end).

## Current state (S259)

| Thing | State |
|---|---|
| Prod | marvin, `v2.10.0` since 2026-12-27 2:27 PM ET, weewx 5.6.0, gain 372, `debug_rtld = 1`. Writer 1.2.1, `influx.py` ws.5 |
| InfluxDB / monitor | `weewx-influxdb.service`; monitor sha `78341c1b…`, restarted 12-27, `REMEDY_MODE=none` |
| Reception | 99.9% mean at USB `5-1` |
| `main`/`dev` | `main` = v2.10.0 (`prod-baseline-20261227`, tag `v2.10.0`); `dev` = `main` plus S257 and docs |
| Docker Hub | `:latest` = `:v2.10.0` = `276cb350…` (12-28), its `-amd64` = prod (`c93379e3…`) |
| Trackers | repo: #514, #584, #673 (new user installing) · ops: #576, #524, #470, #465, #110 |

## Blockers

1 freeze mechanism (DEC-0068/0094): every gap since 11-25 has a known cause; the NAS-era long tail stays unexplained. 2 RF-dead root
cause (DEC-0081): a 150 s stall is samples or host stopping, not deafness (DEC-0267); DEC-0267's minute line will name the next one.
3 ERR-0005, 4 the 6-hourly email watch.

## Model tier

S239: Sonnet for routine work; a design call moves up (the plan's design sessions are rows 6 and 8).

## Gotchas — `docs/GOTCHAS.md`

§1 any tool's zero/green · §2 any PR, merge or handoff write · §3 NAS, marvin or campaign · §4
judging live, dead or shipped.

_Last updated: 2026-12-30 (S259)._
