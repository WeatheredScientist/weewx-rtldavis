# Roadmap — weewx-rtldavis

**Status:** Direction (what next, in what order). For *why* see DECISIONS.md; for *how* see
ARCHITECTURE.md; for *what's on the bench right now* see `BOOT.md` (the single source of truth for
the current session + active thread).
**Last updated:** 2026-12-27 (S256, v2.10.0 in prod, DEC-0278; before it S255, row 15, DEC-0277; before it S251, row 13, DEC-0275, S247, row 9, DEC-0270 and DEC-0271, S244 — DEC-0266, the Heltec board as a second way in, and the plan reordered; before it S243, row 5, v2.9.0 in prod, S242, row 4, DEC-0265, and the full reconciliation, S241, row 3, DEC-0264, S240, row 2, DEC-0263, and S239, the ten-session plan). Last full reconciliation: S242, on
time; detail in the guardrail section. Next check: S252.
Earlier banner entries (S56 to S212, one per targeted or full pass) are in `docs/ROADMAP-ARCHIVE.md`, Blocks 1, 7, 8 and 9; the S231 guardrail entry is Block 10.

`BOOT.md` holds what's *in motion right now*; this holds the ordered, actively-sequenced plan
(P0–P3 only, per DEC-0058). BACKLOG.md holds unordered near-term ideas **and** long-term/
uncalendared direction — see its "Long-term direction" section for anything horizon-scale.

## Keeping this current (staleness guardrail)

This file went 20 sessions / 8 releases (S35 → S55c, v2.0.3 → v2.0.11) without being updated —
a user-asked audit found it, not anything structural. Two rules to not repeat that:

- **When a DEC lands that ships, closes, or reprioritizes a line item here, update that line in
  the same session** — the same discipline CLAUDE.md already requires for DECISIONS.md ("same
  session, not deferred"). Don't wait for a docs-diet pass or an audit to notice.
- **Next scheduled reconciliation check: by S264** (~10 sessions out). If the session counter is
  at or past S264 and this line still says S264, that itself is the signal it's overdue — run the
  same pass as S56, S66, S76, S86, S96, S106, S116, S126, S136, S146, S156, S172, S183, S192, S202, S212, S222, S231, S242 and S254 did (diff every
  open/pending item here against DECISIONS.md, CHANGELOG.md and `BOOT.md`).
- Last full reconciliation: **S254, 2026-12-26** — two sessions late (due by S252; S252 and S253 ran beside S251 and left it to S254).
  Every open or partial line was read against DEC-0266 to DEC-0275, `CHANGELOG.md` S242 to S253, `BOOT.md`, the
  release tags and the issue states. **Three lines moved:** the plan (the restart design goes ahead of the rows that wait for
  the Pi), P3's `influx.py` line and P3's `loopjson` line (each has a fix on `dev` that waits for its next release). P3 gains a line for `readingqc` and
  `loopmqtt`. Classed, no other line: DEC-0266 to DEC-0270 (the plan's rows 6 to 9). Still open and verified: phase 2's first
  arm64 run against a live radio and phase 6's acceptance test (both wait for the Pi), and both P0 rows.
- Earlier full reconciliations (S56 to S242) are in `docs/ROADMAP-ARCHIVE.md`, Blocks 2, 7, 8, 10 and 11,
  verbatim, S210c's targeted pass with them. The pattern they record: a status carried past the DEC that changed it, found by diffing
  every open line against `DECISIONS.md`, `CHANGELOG.md` and `BOOT.md`.
- Earlier: full pass **S56, 2026-07-28**; targeted DEC-0057 passes at **S63** and **S66**.

## The vision

**Own your weather data and let others own theirs.** An RTL-SDR passively intercepts the same
915 MHz Davis broadcast the console hears, so the readings become locally owned and re-pointable —
the "escape the WeatherLink lock" tool. The durable deliverable is not "a Davis driver" but a
**stable, documented data contract** (loop-JSON + InfluxDB schema, INTERFACES.md) that non-Davis
WeeWX, other sinks, and eventually CumulusMX can satisfy (PRINCIPLES §1). Published free under GPLv3
so the community can use and extend it.

## Priority vocabulary (shared across the Eagle Hunt family)

`P0` critical path / do first · `P1` important soon · `P2` later / measured · `P3` modularity ·
`P4` housekeeping / community. Horizon mapping: **short-term = P0–P1**, **medium-term = P2–P3**.
**This file stops at P3 (DEC-0058)** — P4 and anything uncalendared/aspirational lives in
BACKLOG.md's "Long-term direction" section instead, so the active plan doesn't get buried under
long-horizon items. ✅ = done; annotations mark items *found stale during an audit* rather than
deleting the history.

## Guardrails

Full operating rules live in CONVENTIONS / CLAUDE.md. The ones that bite most often: this repo is
**PUBLIC** (secret-scan gate, DEC-0012), **prod is sacred** (one dongle/receiver, deploy-to-dev-first,
DEC-0011), **hot-swap what you iterate / bake what you trust** (DEC-0004), discuss design before
coding, and the **No-Rewrite Rule** (DEC-0014).

---

# NOW — The S239 plan: S239 to S257 (DEC-0262, reordered by DEC-0266 and at S254)

Agreed 2026-12-25 as ten sessions; DEC-0266 (S244) added four and S254 two. The order is the commitment, not the numbers: a session that needs the Pi swaps with
one that does not. Ideas from other projects are measured on our own packets first, and credited.

| # | Session | Work | Needs the owner |
|---|---|---|---|
| 1 | S239 | ✅ This plan (DEC-0262); the port comparison moved ahead of stage 2 | — |
| 2 | S240 | ✅ Port-comparison tooling (DEC-0263): `ops/ab_adapt.py`, `ops/ab_compare.py`, `ops/pi_arm_swap.py`, `ops/heltec_capture.py`, 48 tests. Not yet used on a real port log, board or Pi | — |
| 3 | S241 | ✅ Reception at record edges and logging cost (DEC-0264): 8 of 1,298 records misfiled a miss, fixed in the driver for the next release; logging costs our decoder nothing, no change | — |
| 4 | S242 | ✅ Schedule gate (DEC-0265): on 12-06 a moved host clock made the gate drop 51 real frames in a row; a sixth patch keeps the schedule on a monotonic clock and re-anchors when two off-schedule frames agree (1 and 2 frames lost in replay, not 51 and 27). `-maxmissed` unchanged. For the next release. The roadmap check, done | — |
| 5 | S243 | ✅ v2.9.0 in prod 12-25: DEC-0259, DEC-0264 and DEC-0265 | — |
| 6 | S244 | ✅ The Heltec board as a second way in (DEC-0266): supported once its WeeWX half passes; this plan reordered | — |
| 7 | S245 | ✅ Miss-cause diagnostics, designed (DEC-0267, `docs/MISS-CAUSE-DESIGN.md`). Our misses are not weak signal and not our receiver. A hole in the time gate found and reproduced (DEC-0268) | — |
| 8 | S246 | ✅ Built DEC-0267 and DEC-0268 as a seventh decoder patch and a driver change, for the next release. Two rules added (DEC-0269): long interference is an "overlap", a station near the limit is "weak". Prod still has to show 90% of misses named and under 10% more CPU | — |
| 9 | S247 | ✅ Our two extensions against a simulated Heltec board (DEC-0270, results in `docs/PI4-TESTBED-DESIGN.md` §11): no record missing or doubled in the database, units right, absent fields absent. Two uploader bugs fixed for its next release (#727, DEC-0271: points were dropped while InfluxDB was down). Not Part A | — |
| 10 | S248 | ✅ Portable checks (#475), designed (DEC-0272, `docs/PORTABLE-QC-DESIGN.md`): a third extension, `readingqc`. The board repeats its last temperature, so our driver's step rule would pass a false one; the new rule does not | — |
| 11 | S249 | ✅ Built as the extension `readingqc` 1.0.0 (DEC-0273, results in `docs/PORTABLE-QC-DESIGN.md` §13): the design's four false readings no longer reach the loop file, InfluxDB or the database in real WeeWX 5.0.0 and 5.6.0; the 11 logged days lose no real reading. Released 12-26 as `readingqc-v1.0.0` | — |
| 12 | S250 | ✅ MQTT output with Home Assistant discovery, designed (DEC-0274, `docs/MQTT-OUTPUT-DESIGN.md`): an opt-in fourth extension, `loopmqtt`, that sends the loop file and the day's rain. By their source, the two that exist keep showing a dead sensor's last value, and one stops WeeWX when the broker is down; the build tests that first | — |
| 13 | S251 | ✅ Built as the extension `loopmqtt` 1.0.0 (DEC-0275, results in `docs/MQTT-OUTPUT-DESIGN.md` §11): a broker that is down costs WeeWX nothing, and Home Assistant's own code shows a dead sensor as "unknown". `paho-mqtt` is in the image's next release. The other two extensions were not run. Released 12-26 as `loopmqtt-v1.0.0` | — |
| 14 | S254 | ✅ Records a restart loses, designed (DEC-0276, `docs/RESTART-REFILL-DESIGN.md`): 18 restarts in 31 days lost 75 records, and rain in the gap is never counted. Resume the hop schedule, replay the last frames, obey a stop. The roadmap check, done | — |
| 15 | S255 | ✅ Built DEC-0276 for the next release (DEC-0277, results in `docs/RESTART-REFILL-DESIGN.md` §9): real WeeWX killed 18 times in 51 minutes lost no record, and 479 cuts of logged days kept every record and the rain total. Prod still has to show it over three ordinary restarts, and the real stick has not been tried | — |
| — | S256 | ✅ v2.10.0 in prod 12-27: rows 8, 13 and 15, the two `influx.py` fixes and the loop writer's (DEC-0278). The first of three judged restarts passed. Published 12-27; `:latest` moved 12-28 after a clean night | — |
| 16 | after the Pi | Pi stage 1 readout, phase 6's acceptance test, the arm64 claim; start the port comparison | the Pi 400 set up |
| 17 | the one after | Port comparison and Heltec readout, posted on #514; the answer on co-maintaining | approve the post |

**S252 and S253 ran beside S251** and are not rows of the plan: the cleanup of what outside users see, and DEC-0264's live check.
Neither are S257 (text users see) and S258 (public docs by reader, DEC-0279).

**The board's WeeWX run (§11 Part A) has no row of its own:** 72 h plus a 2 h stop, from the day a board is in hand, on
the Pi or another always-on computer. The owner buys the board.

**The calendar, not the session count, limits rows 16 and 17:** stage 1 runs 4 days unattended and the
comparison 9, from the day the Pi is set up. The saved windy-night packets on marvin last to about
2027-01-22, so rows 3 and 4 go early.

**First after this plan:** P0.8's announcement. The restart design was first here; it moved up to rows 14 and 15 because it needs no Pi.

---

# SHORT TERM (P0–P1) — foundational work, all ✅ DONE

Nothing below is the current focus — everything in this section has shipped. Current focus (watches,
open threads) lives in `BOOT.md`, not here.

## P0 — Governance bootstrap (S16–S20) — ✅ DONE
Prod-truth reconcile + `prod-baseline-20260704`, nine-file governance, CI/pre-commit + secret gate,
independent session numbering. See CHANGELOG-ARCHIVE `[S16]`–`[S20]`, DEC-0010…0017, DEC-0023.

## P0.5 — Governance alignment across the family (S23–S56) — ✅ DONE
Brought this repo's *form* into line with the sibling repos and external best practice, keeping
content isolated (ASSESSMENT.md §2): `docs/ASSESSMENT.md` cross-repo audit + Governance Standard v1,
GPLv3 `LICENSE`, `AGENTS.md` cross-agent entrypoint, ROADMAP restructured to shared P-tiers,
STATUS.md promoted to single source of truth for the session number, `cleanup_backlog.md` folded
into BACKLOG (S27), docs diet (DEC-0030, S35 — the family-wide pattern: dash DEC-0081 → hyperlocal
DEC-0095 → here), remote URL casing + stale-branch cleanup (S56). See CHANGELOG-ARCHIVE `[S23]` and
ASSESSMENT.md for detail — not re-narrated here.
- [x] ~~**Keep-a-Changelog headings + DECISIONS entry-skeleton convergence** (proposed S25, never
      picked up).~~ **RETIRED S98** — original rationale unrecoverable, no family-wide adoption to
      converge toward, and DEC-0109 judges it would fragment this repo's dense narrative style
      rather than help. See DEC-0109.
- [x] ~~**Session-context tiering migration — DEC-0063, decided S59, execute S60.**~~ **DONE S60**
      (this row said so in its own body while staying unchecked — caught by the S66 full pass). The third
      generation of the docs-diet idea (dash DEC-0081 → hyperlocal DEC-0095 → DEC-0030 here →
      ops `STANDARD.md`): `BOOT.md`/`CONSTANTS.md`/`MANIFEST.md`/`ARCHIVE/` replace the DEC-0030
      Tier-1 set. Adopted on measurement against ops#130's own recommendation to defer — Tier-1
      accretes **~1.1K tokens per session close**, so leanness here is a moment, not a trajectory.
      Both siblings already migrated. **Executed S60** — see CHANGELOG `[S60]`.

## P0.6 — Code-quality review + fixes (S24–S25, M-A S28) — ✅ DONE
Ranked findings in `docs/CODE_REVIEW_S24.md`; all fixes landed with regression tests — H1/H2/M3/U3
(S24), U1/U2 owm rebase, U4 TLS, M4 dead code, nits + SPDX headers (S25), M-A/L-B monitor
incremental read (S28). See CHANGELOG-ARCHIVE `[S24]`, `[S25]`, `[S28]`. Driver fixes shipped in
v2.0.3 (S30/S32).

## P0.7 — Code audit + fixes (S145–S146) — ✅ DONE: every finding closed (S181)
Whole-tree audit at `7d06cbf` (DEC-0205): six read-only reviewers, 39 findings, every high one
re-verified by the main thread before filing. The ten high items (#402–#411, `eaglehunt-ops#358`)
are fixed (PRs #412–#418) and **shipped**: the monitor's fixes (#413) went live with a restart on
2026-09-29 09:31 ET, and the driver and uploader fixes (#412, #414) as the v2.0.18 image at
16:37 ET (DEC-0206). The medium/low items in `docs/CODE_REVIEW_S145.md` are now scheduled by P0.8:
phases 1–3 fixed 10, 11, 12, 15, 17, 19, 20, 32, 35, 36 and 38 (S158–S163, shipped by v2.0.21 or
the mounted `influx.py`), and the rest were phase 5 (S172), done S178–S181. The secret gate's four detector holes (#421)
are closed (S151, DEC-0210). Same shape as P0.6 above
(`docs/CODE_REVIEW_S24.md`).

## P0.8 — Public readiness (S156–) — 🔶 OPEN, ordered by what a new user hits first
Follows DEC-0213 (the README, `docs/DEPLOY.md` and `examples/` rewritten for a new user, PR #449).
The announcement waits for phases 1 and 2 and for the dashboard going public. It offers two ways in, the stick and,
once its WeeWX half has passed, the Heltec board (DEC-0266); the board's radio readout does not hold it up. Phases run in order;
items inside a phase don't depend on each other. Phases 1, 3, 4 and 5 are collapsed to one line each at
S210c; their full text, with every PR and issue number, is `docs/ROADMAP-ARCHIVE.md` Block 3.

- [x] **Phase 1 — what a new user copies** (#451 to #455, S158/S159). Quickstart proven on a fresh Linux
      host: container half S162 (arm64), host steps 10-23 in marvin's disposable guest (ops#427), the
      three systemd-unit checks S187 (2026-11-02, ops#439, `marvin-vm --usb-host`).
- [~] **Phase 2 — the image, one release at a time.** v2.0.21 (S169) through v2.10.0; **v2.10.0 is in
      prod since 2026-12-27 2:27 PM ET** (S256, DEC-0278).
      Before it: v2.9.0 (12-25, S243: DEC-0259, DEC-0264, DEC-0265), v2.8.0 (12-21, S232: DEC-0257, DEC-0258, the arm64 librtlsdr fix #686), v2.7.0 (12-21, S230: DEC-0254, DEC-0255), v2.6.0 (12-13,
      DEC-0249 and weewx 5.6.0) and v2.5.0 (12-02, DEC-0235, DEC-0237, DEC-0238's librtlsdr v2.0.3,
      which drives a Blog V4L). `:latest` = `:v2.10.0` since 2026-12-28. **Left:** the first arm64 run against a live radio (README says
      smoke-tested until then). Each release carries a one-line reason for its number; a major needs
      the owner's explicit yes (DEC-0246). Per-release detail: archive Blocks 3 and 9.
- [x] **Phase 3 — tests that cannot fail, then the bugs they hide** (#456, S159, PR #464; audit 32's
      240 s init grace rode v2.0.21, audit 20 fixed in the mounted `influx.py`).
- [x] **Phase 4 — upstream, in the owner's voice** (S180/S181: weewx-contrib#2, weewx-packages#6, a
      comment on lheijst/rtldavis#2, the weewx-influx2#1 reply). Nothing left but watching for
      answers: `BOOT.md` job 4 and `docs/UPSTREAM-THREADS.md`. `weewx-packages/weewx-rtldavis` is the
      live continuation; the lheijst repos have been quiet since 2023.
- [x] **Phase 5 — cleanup, no user-visible change** (audit 13 to 14, 18, 21 to 28, 30 to 31, 37, 39;
      S178 to S181; DEC-0226 settled the license tags). Nothing left.

- [~] **Phase 6 — the install path (DEC-0225, S182; built DEC-0227, S184, and DEC-0228, S185).**
      Twelve commands plus a hand edit become four commands and no edit. **Shipped S184 as v2.2.0
      (in prod 2026-10-31 10:51 ET):** `docs/QUICKSTART.md`, `scripts/host-setup.sh`, compose plus
      `.env` (PR #519), and the image half (PR #520): the entrypoint seeds the config into an empty
      mount, first-run env vars read once, startup summary line, `HOME=/tmp` and `BIAS_TEE=0` as
      image defaults; the README quick start is the short one (PR #521). **Shipped S185 as v2.3.0
      (in prod 2026-11-01 11:31 ET):** proposal E, `doctor`, an informational `HEALTHCHECK` on
      `weewx.log` and an entrypoint that dispatches its first argument (PR #527, DEC-0228), and
      proposal F, `WEEWX_DRIVER=simulator` at seed time (PR #526); release prep PR #528. **Left:**
      the acceptance test (a stock 64-bit Pi OS plus the quick start, timed, by someone who has not
      read the repo; the owner rehearses it first on the Pi test bed, DEC-0260). Research: `docs/INSTALL-RESEARCH.md`.
      **S210c:** DEC-0240 and DEC-0244 later corrected the starter conf the entrypoint seeds (every
      uploader off; the writer and DewpointCacher on); they shipped in v2.5.0 (phase 2).
Errors in the Go decoder itself are their own track, P1.9 below; its image changes ride phase 2's
release or the one after.

## P1 — Data integrity & Sensor-QC hardening (S18–S55c) — ✅ DONE; its follow-on bad-wind rule is in prod with v2.9.0 (DEC-0259)
One continuous arc, not several separate efforts: RF/decode corruption that passes CRC has produced
impossible values (rain, wind, humidity, temperature) since S18, and each release below closed one
corruption class. Full decision trail in DEC-0021/0022/0024/0026/0029/0033/0037/0042/0044/0049/
0054/0055/0056 and CHANGELOG-ARCHIVE `[S18]`–`[S52]` / CHANGELOG `[S55]`–`[S55c]` — not re-narrated
here.

- **False-rain fix → v2.0.3** (S18–S32): DEC-0021 root cause (wraparound handler), StdQC tightening
  + driver spike filter + email alert; reception-metric Layer A (S22/S27) rebased on
  `rxCheckPercent` (S31, DEC-0024); honest-null dewpoint + clobber fix. Wild-glitch gate consciously
  waived on live evidence (DEC-0026).
- **Sensor-QC decode filter → v2.0.4** (S33–S34): DEC-0029, decode-layer `SensorQC` bounds filter +
  DewpointCacher timeout-null, closing DEC-0022.
- **Reception-metric over-count fixed → v2.0.8** (S43): both layers of DEC-0024 closed (monitor
  counts unique record epochs; driver stops publishing dataless freqError packets).
- **Frame-level co-rejection → v2.0.9** (S52): DEC-0054 — a bounds failure now nulls every field of
  its frame instead of just the failing one, closing the frame-co-rejection mechanism of ERR-0004
  (issues #74/#76). **Correction (S98):** this closed the case where ANOTHER field in the same
  frame also fails bounds — not the whole class. ERR-0006 (2026-08-20) proved an isolated
  single-field wind corruption, with nothing else in the frame to co-reject on, recurs
  independently; DEC-0110 closes that residual gap via an orthogonal signal (reception quality),
  not a tighter bounds/delta check.
- **Signed temp decode → v2.0.10** (S55): DEC-0055, fixes negative-temperature encoding and the
  `0xFF8` flag-nibble leak.
- **Cap-16 tuning → v2.0.11** (S55c): DEC-0056, decided on an evidence pass (R1/R2); monitor
  tripwire verified live end-to-end. **Corrected S211 (DEC-0248):** the claim that 16 is "safe at every gap
  length" is withdrawn (188 days of data: 10 tips in one minute, 19 in two); the cap stays 16.
- **Battery-flag co-rejection → v2.0.17** (S144): DEC-0203/DEC-0204 — a co-rejected frame now takes
  its battery-low bit with it, and a message type no Davis transmitter sends (0x0, 0x1, 0xB, 0xD,
  0xF) condemns a frame outright. Corrupt frames at reception collapses had produced one-minute
  false ISS low-battery readings and, occasionally, a phantom gust. The monitor now reports the ISS
  battery flag in each 6-hourly reception summary and emails once when it persists across healthy
  reception; four reports have read `OK -- flag clear`. Not yet seen live: a `frame failed
  message-type proof` line (it needs a glitch; 8 in 31 days, none since the cutover).
- **Rain recovery phantom → v2.0.21** (S160, shipped S169): DEC-0218 — a counter that dipped and
  came back (115 → 114 → 115) booked the climb back as up to 16 tips on a clean frame, unlogged; a
  reading after a rejected one is now judged against the last accepted count first. Exhaustive
  over every counter triple; the always-resync stays, so no stall is possible.

**Still open — ordinary watches, not a new arc.** Current status (co-rejecting grep, humidity-spike
signature DEC-0044, first-frost test of the signed-decode negative branch, DEC-0056's
rain-rejection revisit trigger) lives in **`BACKLOG.md` §Standing watches** — moved there from
`BOOT.md` at S67 (DEC-0072), since a watch that has not fired is not in-flight work. Not duplicated
here, and not evidence this P1 item is still "in progress." **In prod with v2.9.0 (12-25):** DEC-0259, a wind
reading the station's own stored gust contradicts is dropped (#698, #699); it passed its replay on a
windier night (S237). **In prod with v2.8.0 (12-21):**
DEC-0245 as amended by DEC-0257 (the driver nulls an ISS 10-minute gust that received wind cannot support, #584). **In prod with v2.7.0 (12-21):** DEC-0254, `windGust10` corrected at the gust's own direction (#668), and DEC-0255, the opt-in Vue wind setting. **In prod with v2.6.0 (12-13):** DEC-0249, confirm-on-reject with a catch-up cap of 45 (`docs/RAIN-CAP-DESIGN.md` §7 is
the rollout). **In prod with v2.5.0:** DEC-0247 and DEC-0251. **`#74` calm-windDir left this list at
S59**, closed on five consecutive clean days with a positive control.

**Blocker discipline (DEC-0011):** no drop-in dev receiver — RF-dependent verification is calendar-
bound and done via reversible live hot-swap with an instant rollback path.

## P1.8 — Foundation decoupling: InfluxDB host move (ops#260 step 3, OPS-DEC-0188) — ✅ CLOSED (S126), weewx's slice
The `influxdb` container moved from Foundation to marvin (S124, DEC-0141, DEC-0142; runbook
`docs/INFLUXDB-MIGRATION.md`); weewx's Foundation-dark drill ran clean S125; the last open items (the
tar deletion, ops#260 step 4) closed S126. Checklist, times and the S125 details: archive Block 4.

---

# MEDIUM TERM (P2–P3) — after v2.0.11

## P1.9 — Fix corruption at the decoder (Go), not only downstream (S156–) — ✅ CLOSED (S219): steps 1–4 done; DEC-0229's 30-day re-run held (1 gap outside restarts, 3 records, against S188's 16 and 50). S242: DEC-0265 changes the gate, in prod with v2.9.0
P1 closed every corruption class with filters in the Python driver; the source is in the Go decoder
and is still there. What the Go side has shown, and where each stands:

- **Repeat packets booked as misses** (DEC-0134): fixed by our `-dupwindow` time gate
  (`patch/rtldavis-dupgate.patch`, DEC-0135, v2.0.15), offered as lheijst/rtldavis#7. Done.
- **One burst decoded twice, the second copy sometimes corrupted** (DEC-0033, DEC-0035): the clean
  copy is dropped as a duplicate; a corrupted one differs, so it passes the filter, and about 1 in
  65,536 also passes CRC and arrives as a valid-looking frame. Cause found at S173 (DEC-0223): a
  burst whose matching preamble offsets cross a 512-sample block boundary is sliced in both blocks.
  Gate in prod since v2.1.0 (S176); the first watch was clean (S178). Done.
- **CRC failures were dropped silently** (`protocol.go` ~L218): counted since v2.0.21 (#458,
  DEC-0216). Baseline: about 9,700 near-burst failures a day beyond chance, so roughly one
  CRC-valid phantom a week. Done.
- **Which upstream version the bundled source is** (`BACKLOG.md`, open since S21): #450 pins it;
  S178 diffed it against `lheijst/rtldavis` master: every Go source file is byte-identical. Done.
- **The gate dropped real frames when the host's clock moved** (DEC-0265, S242): 2026-12-06, 51 real
  frames in a row after a 449 ms step, two re-syncs, 27 more; prod accepted 212 of 427 frames in
  20 minutes, the V4L on the NAS 414. A sixth patch, `patch/rtldavis-reanchor.patch`: schedule times
  from a monotonic clock, and a second off-schedule frame whole periods after the first re-anchors.
  Replayed: 1 and 2 frames lost. In prod with v2.9.0 (12-25).
- **A noise decode re-anchors the hop clock** (DEC-0229, S188): upstream hops on any CRC-valid
  frame from an active ID with no arrival-time check, so a chance CRC pass at a random moment costs
  51 blind hops and a re-init, 2 to 5 min with no station. Measured: 12 of 15 driver-rejected
  garbage frames in 30 days were followed by exactly that loss (40 archive records, #536). Built
  S189, in prod since S190 (v2.4.0). **Corrected S192:** this said "not released".

Steps, in order:

- [x] #458 **Measure.** *(built S157, DEC-0216, PR #461; in prod with v2.0.21 since 2026-10-26;
      baseline recorded and closed S173)* Count CRC failures per hop slot and how many fall within
      ~100 ms of an accepted frame; surface it through the driver's counter line. The upstream diff
      moved to `BACKLOG.md`.
- [x] #459 **Fix.** *(designed and built S173, DEC-0223; in prod with v2.1.0 since 2026-10-28
      15:40 ET, S176; the first watch was clean, S178)* A content-agnostic burst gate in Go keyed on the frame's position in the sample
      stream, not the hop slot (the receiver has retuned before the next block's copy arrives).
      Window: one packet's airtime, 1,344 samples. Credits LloydR's lheijst/rtldavis#2. The Python
      filters stay as the backstop. Live check: the driver's `largest duplicate gap` line.
- [x] **Offer upstream** *(S180, 2026-10-29, owner's go: the mechanism posted as a comment on
      lheijst/rtldavis#2, pointing at `patch/rtldavis-burstgate.patch`; no PR, the repo is quiet
      since 2023 and the continuation has its own gate)*.
- [x] #536 **Time gate.** *(**30-day re-run S219, closed:** 11-04 18:36 to 12-04 18:36 ET by
      `ops/garbage_gap_corr.py`, the S188 script: outside the five restarts and deploys, 1 gap and 3
      records missing, against S188's 16 and 50; no silent gap, against 4; the gate dropped 19 frames,
      none followed by a gap, and passed 1 (11-20, 83.6 mph), 5% against the 7% a 100 ms window
      admits; the post-soak burst of drops subsided to the 0.4 a day base rate by 11-25. A tighter
      tolerance would save about one 3-record gap a month: its own DEC, not planned.)* *(measured and designed S188; DEC-0229 accepted and built S189; in prod
      since 2026-11-04 18:36:38 ET as v2.4.0, S190; fifteen live drops to 11-25 07:57 ET (three to
      11-14, four 11-18 to 11-21, eight 11-23 to 11-25, read S212), none followed by a gap (seven of them in the 48 h after the
      11-23 soak swap, against eight in the 18.6 days before it, with CRC failures per minute unchanged:
      unexplained, watch it through the soak); **one gap it missed, 11-20 02:23 to 02:27 ET, after a CRC-valid 83.6 mph frame it passed
      (S210b)**; the other gaps 11-17 to 11-25 are the 11-21 restart and receiver move and the 11-23 soak
      swap; the soak image carries the same gate; closes on the 30-day re-run; CI fails, not skips,
      the Go gate tests since DEC-0230)* Once
      synced, drop a CRC-valid frame more than 100 ms off the expected slot before it can re-anchor
      the hop clock, hop, or reach the driver; log it and count it as `offsched=N` in the minute
      line; reset the crcstats slot label on re-init. `patch/rtldavis-timegate.patch` after the
      burst gate, a `tests/go/` replay, then a release and a 30-day re-run of the S188 correlation.
      Does not touch on-schedule bit-error frames (ERR-0012's class; a `windGust10` cross-check is
      the separate candidate for those; its archive backstop, the `windGust10` column, is DEC-0232).

Not here on purpose: the RF-dead episodes (`BOOT.md` blocker 2, DEC-0081), where the Go child goes
silent and recovers with time. Nothing has shown a decoder bug behind them yet; if #458's counters
or a capture do, it gets a step here.


## P2 — RF optimization, done honestly (PRINCIPLES §3) — **✅ CLOSED (S116, DEC-0134/DEC-0135; DEPLOYED S117, DEC-0136): there was never an RF problem to optimize**

> **Read this header before any figure below it.** The section originally closed at S113
> (DEC-0128) on "the gain axis is exhausted." That verdict survives; its *evidence* does not.
> DEC-0134 found that the ~25% shortfall every campaign was chasing was the Go demodulator
> discarding the transmitter's re-sent packets and booking each as a miss — real RF loss **0.3%**.
> **Every ~73–75% figure in this section is a repeat fraction, not link quality**, and every
> "axis is flat" result was measured with an instrument insensitive to the differences it was
> looking for. DEC-0135 therefore demotes campaigns A–D from *settled negative* to **untested**:
> a flat result from an insensitive instrument is not evidence of flatness. They are still not
> re-run — see the closing note under Campaign D for the headroom arithmetic that settles it.
DEC-0048 (S41) deferred this into one designed experiment; the apparatus (`ops/rx_experiment.sh` +
`tests/test_rx_experiment.py`) was deployed and ran campaigns A to D. **Nothing here is open except the
two P0 rows at the end of this section; the apparatus was retired by DEC-0250 (S213).** Every closed item below is one line; the full text of each, with
every figure and S-number, is `docs/ROADMAP-ARCHIVE.md` Block 5 (verbatim).

- [x] **Phase 0: `FreqError` telemetry exists** (S57, DEC-0060); rebuilding for it was moot.
- [x] **Campaign A (LNA in) ended early 2026-08-02** (ERR-0005's 105-minute outage); its arm ranking
      was unsealed by DEC-0069, spread 0.94 pts, no arm near adoption. Settles DEC-0017.
- [x] **v2.0.12 deployed 2026-08-10** (S70); `:latest` moved at GATE 2 (S73).
- [x] **Campaign B (LNA removed) closed S101: gain 496 adopted at Foundation (DEC-0115)**; campaign C
      re-measured at marvin's position and **496 does not clear DEC-0059's 2.0-pt bar there: gain holds
      at 372 (DEC-0125, S111)**. The campaign scheduler's recovery fixes (DEC-0082, 0087, 0089, 0090)
      are in the archive.
- [x] **Campaign D (marvin gain pilot) closed S113 (DEC-0128): the gain curve is flat** (328 to 496 one
      plateau; 207 is the one real loss). With the receive window and siting also flat, DEC-0134 then
      found the "missing ~25%" was the Go demodulator booking the ISS's repeat packets as misses (real
      loss 0.3%); the fix deployed as v2.0.15 (DEC-0136, 27.2% of transmissions are repeats).
      DEC-0135: A to D are **untested**, not settled, and not worth re-running (about 6 pts of headroom
      against a 2.0-pt bar); re-baseline by observation instead. Two more `rxCheckPercent` artifacts
      closed: #317 (v2.0.16, DEC-0138) and #402 (v2.0.18).
- [x] **Escalating watchdog live** (DEC-0065); S67's lesson (DEC-0074): cite process evidence, never a
      checksum or `/proc/<pid>` mtime.
- [x] **The two 08-02 outages explained** (DEC-0067): the driver's 150 s watchdog separates RF loss
      (it fires) from a process freeze (silent).
- [x] **USB resets never work: CLOSED S73 (DEC-0081)** — the stalls are RF-dead episodes; resets are
      theater for that class. DEC-0120 made the remedy configurable (`REMEDY_MODE`); v2.0.13/ws.5 shipped
      the child reaping and `episodes.log`. The episode root cause stays open (`BOOT.md` blocker 2).
- [x] **Campaign metric made freeze-aware** (DEC-0069, `ops/campaign_analyze.py`): ±0.03 pts against a
      2.0-pt bar.
- [x] **`receiveWindow` = 300, the upstream default** (S116, three confirmations); the sweep was
      dissolved by DEC-0059.
- [x] **Apparatus retired (DEC-0250, S213, #553; supersedes DEC-0241):** `rx_experiment.sh`, its unit
  and timer, `tests/test_rx_experiment.py` and the campaign B runbook moved to `ARCHIVE/rx-campaign/`.
  The driver's hot-swap (DEC-0117) stays; heartofgold removes the deployed unit (ops issue).

- [ ] **P0 — why does the weewx process freeze? (DEC-0067, DEC-0068)** Open; the mechanism is
      unproven. **Rate: 1.31/day, 40 events over 30.5 d (DEC-0088; ~1.51/day excluding an incident day,
      DEC-0198, which reconfirms it), median ~240 s (DEC-0083)**, re-runnable with
      `ops/freeze_baseline.py` (drop `interval != 1` rows first or the S37 backfill adds 28 phantom
      freezes). **By hour:** the nightly maintenance window tested negative (9/40 vs 7.2, P=0.29,
      DEC-0094); the evening 18:00–21:00 window is significant (12 vs 5.0, P=0.0027), corroborating
      DEC-0068's coffee-radar correlation; RF-dead episodes keep a different clock, 00:00–04:00
      (DEC-0097), and are not this item. Overnight iowait read 11.80x a clean daytime baseline
      (DEC-0102): the confound named, not confirmed. Ruled out: a NAS-wide stall, the S37 stdout wedge,
      CPU-quota throttling, `pressure_service`. DEC-0118's marvin-migration incident reproduced the
      discriminator only under a bad USB controller (environmental, not a code regression).
      **Leads:** every corrupt-frame battery flip in S144's sample (DEC-0203), and a CRC-valid 83.6 m/s
      frame on 2026-10-30 (S187), was the last line before a silence of about 3 to 4 minutes.
      **Short gaps (2 to 5 min) are a mechanism, not a lead (S188, DEC-0229):** upstream re-anchors the
      hop clock to any accepted frame, so a noise decode costs 51 blind hops plus a re-init park; 12 of
      the 15 garbage frames the driver rejected in 30 days were followed by one, and weewxd resumed by
      itself. The fix is P1.9 step 4, in prod since 2026-11-04 (v2.4.0); one short gap since has that
      shape (11-20 02:23 ET, P1.9 #536). The 10-22
      62 min outage was marvin itself down (ERR-0011; S245 corrects S204's "RF-class"). 12-14 1:58 PM ET is one more of that
      shape: a hole in the gate (DEC-0268). **Not explained:** DEC-0083's long tail, from the NAS. **Inferred,
      not measured (S201):** #579's shape (a vanished dongle never exits the container; **decided S204,
      DEC-0237: the driver exits after three consecutive decoder exits, in prod with v2.5.0**) or the osmocom librtlsdr USB hang fixed in v2.0.3 (`65f0658`; DEC-0238's pin, in prod with v2.5.0). Campaign B's metric gate is closed (DEC-0069). Full trail, S-numbers and tool notes:
      archive Block 5.
- [ ] **P0 — the `database is locked` defect** — **BOUNDED at S66 (DEC-0070); no further work planned.**
      Open because the defect is capped, not eliminated. Cause: `journal_mode=delete` (a reader's SHARED
      lock blocks the writer) plus weedb's 5 s SQLite timeout; six seconds of reader cost a CRITICAL,
      weewx's hardcoded 120 s wait and a restart, 5–10 min. **`timeout = 30` in the live `weewx.conf` is
      the fix, not an interim**: outages capped at about 30 s. **⛔ WAL was tried and rolled back — do
      not retry it (DEC-0071):** a Docker `:ro` bind makes the files read-only and SQLite creates
      `weewx.sdb-wal` mode 0555, so HLF froze on a stale snapshot within minutes and the rollback cost a
      ~6 min crash loop. `journal_mode = DELETE` is pinned by a `[[[pragmas]]]` subsection. If it recurs
      despite the cap, a reader held the lock over 30 s: a different problem, bound the uploader-thread
      joins then. Archive-DB readers (DEC-0070): `hyperlocal-forecast-api`, `eh-proxy` (read-only
      parent dir), weewx itself, the monitor (read-only, 6-hourly) and `weectl`. Full text: archive
      Block 5.

## P3 — Modularity toward multi-source (PRINCIPLES §1)
- [x] Harden INTERFACES.md as the stable contract — **done S199 (DEC-0233)**: `docs/INTERFACES.md`
      is a specification (loop JSON, InfluxDB, SQLite archive; contract 1.2 since DEC-0234). The last
      remainder, the cross-repo drift issue (ops#488), closed 2026-11-30. Full text: archive Block 9.
- [x] `loopjson` 1.2.0, DEC-0233 parts 5 to 7 — **shipped S201 (DEC-0234)**: the `contract` key
      (1.2), finite-only output, and `contract/` (JSON Schema, fixtures, `check_contract.py`) tied to
      the writer by tests; release `loopjson-v1.2.0`, in prod since 2026-11-12 22:42 ET.
      **S208 (DEC-0243):** the extension states its floor, WeeWX 5.0 or later; CI's `weewx-range` job
      proves every 5.x minor. **S209 (DEC-0244):** the image's starter conf runs the writer (since v2.5.0).
      **1.2.1, in prod with v2.10.0 (12-27):** a stop that arrives during the file write is no longer ignored (PR 731).
- [x] One ops issue for the cross-repo drift `docs/INTERFACES-AUDIT-S197.md` lists — **filed as
      ops#488 (2026-11-26), closed 2026-11-30.** CumulusMX stays out until someone wants it.
- [x] Ship `loop_json_writer.py` as an installable WeeWX extension (`weewx#440`, the dashboard's
      DEC-0348 ask) — **designed S153, shipped S155 (DEC-0211)**: release `loopjson-v1.0.0` of this
      repo, proved on a clean WeeWX 5.5.2; prod writes `writer: loop_json_writer/1.0.0`. The
      adopter README is `extensions/loopjson/README.md`, linked from the main README since S156.
- [x] Ship `influx.py` as an installable WeeWX extension (#474, dash#936 section A.2) — **shipped
      S165 (DEC-0219)**: release `influx-v0.20+ws.2`, proved in CI on WeeWX 5.5.2 with the
      Simulator; the image installs it from this repo since v2.0.21. Upstream had not moved since
      2021 (`distutils`, TLS verification off). **S207d (DEC-0242, #558):** `0.20+ws.3` drops the dead
      NAS-LEASE yield; `lease_dir` stays accepted and ignored with one INFO line. In prod since
      2026-12-02 (S215, with v2.5.0's restart); released as `influx-v0.20+ws.4` on 2026-12-25 (S243), `ws.3` never tagged. **S209
      (DEC-0244):** the extension's installer idles `[[Influx]]` on `replace_me`. **`0.20+ws.5`, in prod with v2.10.0 (12-27):** an
      empty point is skipped, and an archive record waits while InfluxDB is down (#727, DEC-0271).
- [x] Opt-in extra fields and `loop_interval_s` in the loop-JSON feed (#473) — **designed S166/S168
      (DEC-0220, DEC-0221), built S170, shipped S171**: release `loopjson-v1.1.0`, in prod since
      2026-10-27 09:16 ET. Prod has set `extra_fields = windGust10` since 2026-10-28 15:40 ET
      (DEC-0224). The image's contract label was settled by DEC-0222 (SemVer against the data
      contract) and v2.1.0 (S176).
- [x] Two more extensions for any WeeWX station, neither in the image or prod: `readingqc` 1.0.0, checks on bad readings (#475,
      DEC-0272, DEC-0273), and `loopmqtt` 1.0.0, MQTT with Home Assistant discovery (DEC-0274, DEC-0275). Both released 12-26.
- [x] Remove the vestigial `loopdata.py` mount + `[LoopData]` section (DEC-0005) — done S47.

---

**P4 and long-term/uncalendared direction moved to BACKLOG.md's "Long-term direction" section
(DEC-0058, S56)** — credential hygiene follow-ups, multi-source adaptability, the governance
template harvest, and the winter-2027 sky-state instrumentation (ops#110) all live there now,
not here.
