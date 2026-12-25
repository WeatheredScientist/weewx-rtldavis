# Backlog — weewx-rtldavis

Unordered near-term ideas and durable findings not yet scheduled, **plus long-term/uncalendared
direction** (its own section below, moved here from ROADMAP.md's old P4 + "Longer horizon" at
DEC-0058, S56 — keeps ROADMAP.md down to the actively-sequenced P0–P3 plan). Scheduled work lives
in ROADMAP.md; in-flight work in `BOOT.md`. Carried forward from the pre-governance NAS
`BACKLOG.md`; the open items from the retired root `cleanup_backlog.md` were folded in here (S27,
S23 tail). **The "Open threads" and "Needs a check" sections below moved here verbatim from the
retired `docs/STATUS.md` at S60 (DEC-0063; that file no longer exists)** — they were never in-flight work, and `BOOT.md` is
capped for what is.

## Open threads — none of these block anything (moved from STATUS.md, S60)

- **Monitor alert on the new rejection signature (S33 follow-up #1)** — extend `weewx_monitor.py`'s
  rain-glitch email to SensorQC rejections; needs its own pattern + a rate cap so a flapping sensor
  can't spam. Only worth doing once we see the real rejection rate.
  **S231 (2026-12-21):** the rate is now visible: in `weewx.log` 11-21 to 12-21 ET, one glitch
  event (2 `wind_speed` lines, 12-20 8:00 PM ET). The monitor matches only the rain line.
- **`DewpointCacher` × `SensorQC` interaction (S36, undecided).** The cacher carries `outTemp`/
  `outHumidity`/`radiation`/`UV` forward for up to 300 s, so a value SensorQC *rejects* gets refilled
  with the last good reading (~40 s old) rather than left null. The bad value never propagates either
  way — so this did **not** block v2.0.4 — but a rejected reading is currently indistinguishable from an
  absent one in the data (the rejection is still logged loudly). Decide whether that's right.
  **S231 (2026-12-21):** still so in code (`CACHED_FIELDS` = outTemp, outHumidity, radiation, UV;
  wind is not cached). No rejection of those four in the 11-21 to 12-21 logs.
- **Unported from the dashboard:** its `.claude/agents/` routing definitions (its DEC-0093).

**Resolved, kept as one-liners so nobody re-opens them** (STANDARD rule 1 — the full reasoning is in
the DEC, do not re-derive it):

- ✅ **Errata → dashboard contract**: the dashboard reads `rain_qc` (seen 2026-12-21, its `eh-charts.js`).
- ✅ **rainRate** — ISS-side condensation artifact, hardware inspected and clean. DEC-0042, bounded
  by DEC-0049. A third event on the next calm, saturated, cooling night is a free test; the sharp
  prediction is that **the tip counter still will not advance**.
- ✅ **Cross-sensor coupling filter** — parked, deliberately not built. Its premise failed on our own
  data; **the mechanism is the open question, not the threshold**. DEC-0044.
- ✅ **Gain 372 interim** — absorbed into the designed RX experiment; do not tune gain or
  `receiveWindow` by feel. DEC-0017 → DEC-0048 → DEC-0059.
- ✅ **`loopdata.py` + `ops/reception_service.py` removed** (S47) — both vestigial, files renamed
  aside on the NAS in case of rollback (neither file exists in the repo any more). DEC-0005, CHANGELOG `[S47]`.

## Standing watches — read-only, none of these block anything (moved from BOOT.md, S67)

They live here rather than in `BOOT.md` because a watch is not in-flight work: it fires or it
doesn't, and until it fires there is nothing to do. Check them when something looks odd, or when a
trigger below is plainly satisfied.

- **Co-rejection grep** (DEC-0054): **first fired 2026-10-10 (found S159).** `frame failed
  message-type proof` at 2026-10-10 19:58, 10-13 10:39 and 10-18 06:43 ET, each co-rejecting one
  frame's wind fields, plus two `frame failed bounds proof` lines, in marvin's logs from 10-06 to
  10-19. The check working as designed; nothing to do unless the rate climbs. Was 0 hits through
  2026-08-12 (S76), positive-controlled — the identical pipeline returned 2308 for a token known to
  be present. Single-token pattern
  `co-rejecting` — *multi-word `nasctl grep` patterns silently match nothing*; positive-control any
  zero before believing it, every time.
  **S231 (2026-12-21):** message-type proof lines 12-14 1:58 PM and 12-17 1:30 AM ET; none other 11-21 to 12-21.
  Rate not climbing.
- **Uploader rate limits (S159, not ours to fix)** — from 2026-10-06 to 10-19: WOW answered `Too
  frequent observations` every 15 minutes for 6 hours after the 2026-10-14 21:22 ET restart
  (21:25-03:45), plus about one a day otherwise; Windy answers `429 Too Many Requests` about twice a
  day. Records are simply not published; check after the next restart whether WOW repeats the
  6-hour pattern before considering a `post_interval` change.
  **S231 (2026-12-21):** WOW 429s ran 32 to 43 a day 12-07 to 12-10 and 12-14, 17 on 12-21 (the ones
  sampled are every 15 minutes), mostly no restart nearby; none in the 4 h after the 12-21 12:24 PM
  restart. Windy stays at 1 to 5 a day.
- **Humidity-spike watch** — unfired. **Method and arithmetic are in DEC-0044 — do not re-derive.**
  **S231 (2026-12-21):** no humidity rejection in the 11-21 to 12-21 logs. The archive method was not re-run.
- **RH ceiling, fog trigger (ops#513, owner decision 2026-12-09)** — unfired. The ISS humidity caps
  at about 94.5% in rain (raw packets, and the console's 7-day graph tops out at 94%); the
  receiving side is cleared (no driver, filter or archive gap). No sensor swap: the station is under
  warranty and the reading may be in spec. **Fires on** a nearby ASOS (KMQS, KLOM or KPTW)
  reporting `FG` with visibility at or under 1/4 mi for an hour or more while the station stays at
  or below about 94% and flat (spec is ±2%, so true 100% should read 98% or higher). **Then:** that
  is the warranty case. Keep the console's humidity-curve and daily-high screenshots plus the
  METARs for those hours, and the console's rain dropouts ("--" while other sensors report) as a
  second symptom. HLF's DEC-0270 §1 scoping stays in force. The owner catches it by eye unless HLF
  adds its optional read-only flag.
- **DEC-0049 phantom-rainRate** — unfired, and **already instrumented**: `soak_check.sh` computes
  `rainRate>0 while rain=0` every run, so this watch needs no manual check. The next calm,
  saturated, cooling night is still the free test.
  **S231 (2026-12-21):** 0 phantom rows in 20,139 archive records (14 days).
- **First frost** — the signed decode's negative branch gets its first live air test.
  **S231 (2026-12-21):** frost has passed (30-day minimum 24.9 °F), but the negative branch needs a reading
  below 0 °F (DEC-0055), so it is still untested live.
- **DEC-0056 revisit trigger** — a rain-rejection email on a genuinely *wet* day.
  **S231 (2026-12-21):** no rain rejection in the 11-21 to 12-21 logs.
- **Upstream replies** — four open threads (lheijst #22/#23, issue #15, david-lutz#1).
  `docs/UPSTREAM-THREADS.md` holds the state and the etiquette.
  **S231 (2026-12-21):** nothing newer on lheijst/weewx-rtldavis #15, #22, #23, lheijst/rtldavis #2, #7 or
  david-lutz#1 than `docs/UPSTREAM-THREADS.md` holds.
- **Post-DEC-0135 reception baseline (new S116) — first multi-day read taken, S126.** After the
  fix deploys, read `rxCheckPercent` over several days with no apparatus and no pre-registration.
  **~99% closes the RF question permanently.** **Materially lower (say < 95%) is a real signal** —
  and the first one a campaign could actually resolve, because the ~27% of background pseudo-loss
  that swamped every previous sweep is gone. **This watch is also how blocker 2 becomes measurable:**
  an RF-dead episode currently hides inside that background; against a flat ~99% baseline it stands
  out sharply. Do not read a *pre*-fix figure against a post-fix one — the metric steps ~26 points at
  the deploy (`docs/DATA_ERRATA.md` DISC-0001).
  **S126 read (2026-09-06): every fully-post-v2.0.16 6-hour `RECEPTION SUMMARY` window from
  2026-09-03 18:00 through 2026-09-06 06:00 (ten windows, ~2.5 days) reads `Mean reception: 100%`,
  `Packets dropped (est, lower bound)` 1-12 out of ~7680 per window (0.01-0.16%).** This clears the
  ~99% bar comfortably — the RF question reads closed, not just "not yet reopened." **Blocker 2 is
  still unfired, not resolved**: zero `rtldavis process stalled` lines across `weewx.log` for the
  same window (09-03 through today) — no RF-dead episode has occurred to measure, which is within
  normal variance for an intermittent phenomenon (the pre-fix base rate was ~21 episodes over ~30
  days, roughly one every 1.4 days, clustered) rather than evidence the episodes have stopped. Watch
  continues; re-read after a longer stretch, or immediately if a stall line appears — the flat
  baseline this session measured is exactly what would make the next one stand out.
  **S231 (2026-12-21):** all 34 six-hour summaries 12-13 to 12-21 read 100% mean. No `process stalled`
  line 11-21 to 12-21; the 12-07 31-minute episode is the known marvin NVMe drop (#646).
- **Dependabot** may open a deps PR — review it, never auto-merge.
  **S231 (2026-12-21):** no open deps PR.
- ✅ Retired S231: the **RF-dead pause/resume rate** (DEC-0250 retired the campaign that paused) and the
  **NAS-LEASE correlation** (weewx left the NAS, DEC-0118/0141; the yield is removed, DEC-0242).

✅ **Dropouts watch is CLOSED (DEC-0067)**, replaced by the process-freeze blocker. **Never re-open
it on a `WINDOW: 0/21` reading**: that metric cannot tell a freeze from deafness, which was the whole
problem. The rule is a >150 s gap **with** `rtldavis process stalled` = RF; silent = freeze.

Freeze rate and hours: ROADMAP's P0 freeze row (`ops/freeze_baseline.py`, `ops/stall_baseline.py`).

✅ Closed, do not re-run: **#74 calm-windDir** (S59) · **campaign-A abort near-miss** (S62, DEC-0065
— the abort was correct, DEC-0061's budget holds).

## Needs a check / housekeeping (moved from STATUS.md, S60)

- **AcuRite listen with `rtl_433` (S202, ops#440, owner's ask, in progress with heartofgold):** the
  neighbor's AcuRite station (a 433 MHz sensor, decoded by `rtl_433`, not our Davis decoder) from
  the NAS with the V4L, in 15-minute listens that write JSON, attributed by comparing readings with
  the station's Weather Underground page. **First listens (11-14, 9:10:53 to 11:02:19 AM ET) decoded
  nothing: not hearable from the basement; retry only from a better position.** One stick, so each listen kills `weewx-v4ltest` and
  restarts it (gaps reported on the issue; none during the pre-registered run). Image:
  `v2.4.0-v4l-rtl433-test`. Range is the open question; the V4L's dipole is set for 433 MHz for a
  listen and back to about 8 cm per arm for 915 MHz. Both Hub test tags stay until the
  owner removes them.
  **S231 (2026-12-21):** the NAS radio test is finished (ops#440, 12-15) and the V4L is free (ops#482).
  marvin's leftovers (`builds-v4l-test/` and the two local test images) were removed 12-23 with
  `ops/cleanup_v4l_test_marvin.sh`; the source is the tag `record/s202-v4l-test`.

- **Carry forward, none due (moved verbatim from `BOOT.md` job 6, S199, to keep BOOT under its cap):**
  S126's job-8 items, the lheijst/rtldavis#7 watch, ops#306's residual,
   the local-infra marvin entry, the reset-from-112-or-above phantom, whether to tell the
   `weewx-packages` maintainer about DEC-0218 option B, `git worktree prune` in heartofgold, CI mypy
   pinned `2.3.0` while the pre-commit rev lags, `WEEWX_CONTAINER` unset for the monitor since S159
   (a one-line heartofgold unit edit if the escalation email ever matters), the stale
   `weewx-data/wxcheck.py` on marvin (unused since #570).
  **S231 (2026-12-21):** heartofgold has one worktree, so that prune is done; the pre-commit mypy rev
  (v1.11.1) still lags CI's 2.3.0; `WEEWX_CONTAINER` is still unset; `weewx-data/wxcheck.py` is still there.

- **⚠️ Off-site backup is a MIRROR, not versioned — now UNBLOCKED, not yet designed (S105).**
  ops#209 established that the DS918+ runs Cloud Sync rather than Hyper Backup, so deletions and
  corruption **propagate off-site**. Two irreplaceable artifacts have no versioned copy anywhere:
  the live station config (only the `.example` template is tracked — deliberately, DEC-0012, since
  this repo is public) and the archive database (the whole record since 2026-05-01). The eight
  `.bak-*` archive copies do **not** cover this: they sit in the same directory on the same volume,
  and they were made to protect against a bad `UPDATE` — which they do — not against volume loss or
  a propagated delete. Not hypothetical for this repo: four retrospective archive corrections have
  been run, so writes to that DB are routine. **The migration this was deferred behind happened
  S105 (DEC-0118)** — weewx now runs on `marvin`, and the design should target that destination
  host. Note marvin already runs **restic** for its own tenants (`MARVIN-DEC-0020`), and a
  `weewx-db-dump.service`/`.timer` (SQLite `.backup` API, 03:15 daily) shipped S105 as the
  incident-driven fix for the *torn-copy* risk in that backup — but that timer's job is
  consistency, not versioning/off-site-ness, and hasn't been evaluated against this line's actual
  ask. Worth checking whether marvin's existing restic repo already closes this gap for free (it
  backs up `/srv`, which now includes weewx's tenant tree) before designing anything new — possibly
  a one-session close now that the blocker is gone, not a fresh design exercise.
  **S231 (2026-12-21):** the Cloud Sync and DS918+ wording is NAS-era. The live question is whether
  marvin's restic keeps versions of the tenant's config and archive (see also ops#482).
- **Docker Hub README auto-sync:** add repo secrets `DOCKERHUB_USERNAME` + `DOCKERHUB_TOKEN` to
  activate `.github/workflows/dockerhub-description.yml` (green no-op until then). Owner action.
  **S231 (2026-12-21):** still no repo secrets, so the workflow is still a green no-op.
- **Snow / freezing / no heating tape** — parked, owner's future thread. 2026 = learning year.
- **Security follow-ups are tracked in the gitignored local-infra doc, not here.** This repo is
  public; operational security state does not belong in it.
- ✅ **No real credential has ever been committed to any of the three repos.** S40 scanned all 333
  blobs for commented credentials (zero); S41 scanned every live config value against the full
  history of all refs in all three repos (zero). One scare — a password apparently in
  `weewx.conf.example` since S16 — was the example's own placeholder. False positive, caught by
  re-checking evidence that looked internally weird (DEC-0047).

## Open ideas

- **The frequency correction reads the wrong part of the packet (S245, upstream's code).** `Parse` uses the preamble's index in the
  2,048-sample buffer to read the 1,024-sample one, so it averages the last 7 bits and the tone after the packet. It also corrects only
  part of the error. Harmless here at 18 to 19 dB; in a synthetic test a 3 kHz error costs a weak station about 2 dB. Measure on
  the V4L or a weak station before changing it, then offer it upstream (`docs/MISS-CAUSE-DESIGN.md` §8).

- **Public-maturity push (S112 audit) — three planned sessions, owner-requested.** Goal: as the fork
  approaches true maturity, make it maximally accessible — clean code/comments, accurate docs,
  proper git accoutrement, minimal and clear public surface. Four parallel S112 audit reviews
  (doc drift, PII/secrets, comment quality, newcomer experience) produced the findings; the PII
  finding shipped immediately as DEC-0127. The rest, staged (full detail in the S112 transcript;
  jobs 3–5 in `BOOT.md`):
  - **Session A — mechanical version/doc sync (Sonnet):** README + Docker Hub banner stuck at
    v2.0.12/ws.4/weewx 5.4 vs live v2.0.14/ws.5/5.5.0; `influx.py` ws.1→ws.2 refs (done S145); no GitHub
    release tag past v2.0.11 while README/SECURITY point at Releases as version truth; CHANGELOG
    has no per-release notes a puller can find; `weewx.conf.example` version stamp + superseded
    `fetch_interval=3600` (adopted: 300); ARCHITECTURE false "last updated" stamp, removed-LNA and
    NAS-path content; broken `usb_forensics.sh` install command (missing `ops/`); README docker-run
    vs docker-compose mount mismatch; CONTRIBUTING describes CI behavior ci.yml doesn't have and a
    `for f in tests/...` loop that silently skips 8 files (pytest should lead); `BIAS_TEE=1`
    default (DC to the antenna!) documented only in a changelog blockquote — needs Quick Start
    prominence.
  - **Session B — code-facing clarity (Opus):** strip internal IDs from RUNTIME-EMITTED strings
    only (monitor alert emails cite ops#233/DEC-0021/DEC-0056 to strangers; driver/monitor log
    lines similar) — comments KEEP their DEC/ERR trailing citations (public, resolvable, and the
    audit judged the prose unusually good; add a notation glossary paragraph to CONTRIBUTING
    instead). Driver docstrings still show upstream defaults (`/home/pi/...`, EU) that produce a
    broken config if copied; three test docstrings cite stale line numbers (cite symbols);
    `test_input_staleness.py:195` has an `... or True` unfailable assertion; `ops/` scripts need a
    one-line internal-vs-user banner each; `Dockerfile:127` claims v2.0.4.
  - **Session C — public-surface reorg (owner + Opus/Fable, needs DECs):** 8 of 14 root docs are
    internal governance, alphabetically ahead of README on GitHub; docs/ has no user-vs-maintainer
    index; `DECISIONS-FULL.md` (544KB) exceeds GitHub's render limit; PR titles are `S###:`-styled
    and issue labels publicly describe model economics (`tier:frontier` = "Fable/Opus"); zero
    topics/homepage/templates on the repo; open #274 is an internal cross-repo memo. Includes the
    privacy-first question of whether the governance corpus (BOOT/BACKLOG/DECISIONS narrating prod
    topology and known weaknesses) belongs in the private ops repo with pointers here.
  **S231 (2026-12-21):** partly done since (the `or True` assertion, the `Dockerfile` version claim,
  repo topics). Still there: `/home/pi` and EU defaults in `rtldavis.py`'s docstrings, internal IDs
  in monitor alert emails, no issue templates.

- Windows/macOS FHSS investigation (Docker Desktop USB passthrough findings for the README).
- ESP32 secondary sensor node — lightning (AS3935), pressure (BMP390), air quality (SEN55);
  solar-powered (parts shopping list done).
- Blitzortung lightning integration (System Blue — the detection-network route; longer term).
- **InfluxDB points carry no station identity (DEC-0053 Finding 2) — do NOT "just add the tag."**
  `influx.py` supports `tags = station=...`; the live config sets none, so every point in an
  infinite-retention bucket is anonymous. Adding a tag **forks the series key** (INTERFACES §2), which
  splits historical continuity and needs dashboard coordination. Harmless with one producer; revisit as
  a coordinated interface change if a second producer ever satisfies the contract (PRINCIPLES §1).
- **SQLite archive carries no correction flag (DEC-0053 Finding 3).** InfluxDB corrected points carry
  `rain_qc`/`rainRate_qc`/`backfill`; the archive carries nothing, so a corrected row is
  indistinguishable from a never-corrected one — the derived store is better provenanced than the
  system of record. Only `DATA_ERRATA.md` records it. Not urgent; a schema change isn't justified yet.
- Credential hygiene follow-ups — tracked in the gitignored local-infra doc, not here (this repo is public). Secrets belong in `monitor.env` as env vars, never inline (DEC-0012, DEC-0047).
- Verify OWM (OpenWeatherMap) measurements propagate into their API over time — a post-integration
  sanity check that the uploader's values actually land.
## Durable RF findings (from 2026-06-01 tuning sweeps) — ⚠️ **DEMOTED S116 (DEC-0135): read the caveat first**

**Every percentage in this section was a repeat fraction, not link quality** (DEC-0134: real RF loss is 0.3%). The findings are demoted from *settled negative* to *untested*, not deleted, and are not worth re-running (~6 pts total headroom against DEC-0059's 2.0-pt bar). The body moved verbatim to `CHANGELOG-ARCHIVE.md` ("BACKLOG.md resolved and demoted blocks, rehomed S193"). Durable one-liners kept here:
- Per-ID loop period is `(41 + id) / 16` s; this ISS is packet id 4 = DIP ID 5 = 2.8125 s (verified S119, #313).
- Site has a reproducible reception notch at hours 07 (deepening to 07–09 during a campaign) and 19 (S58); dew, solar noise and wind are falsified as causes; leading untested hypothesis is a 915 MHz ISM neighbour on a human schedule.
- `-ex N` ≡ `receiveWindow 300 + N` (one axis, S56/DEC-0059); `-maxmissed 15` caused repeated 0/24 windows, do not use.
- "Absent from the log" is not "absent from the program": a suppressed emitter and a missing one look identical (`docs/GOTCHAS.md` §1).

## Long-term direction (moved from ROADMAP.md's P4 + "Longer horizon", DEC-0058, S56)

Uncalendared or aspirational — direction, not scheduled work. Nothing here needs attention now;
pull an item into ROADMAP.md's P0–P3 when it's actually about to be worked.

- **Credential hygiene follow-ups** — tracked in the gitignored local-infra doc, not here (this repo
  is public). Secrets belong in `monitor.env` as env vars, never inline (DEC-0012, DEC-0047). (Also
  listed under "Open ideas" above — same item, not duplicated content.)
- **Multi-source adaptability** (PRINCIPLES §1): keep the driver re-pointable so non-Davis WeeWX and
  eventually CumulusMX can rely on the same data contract. Record a DEC before any code depends on it.
- **Generic project-template harvest** (separate buildout): once the Governance Standard is proven
  here and propagated once, harvest it into a versioned GitHub *template repository* for all future
  projects (ASSESSMENT.md §5). Copy-not-link; tracked as its own effort, not part of this repo's
  release path.
- **Winter 2027 sky-state instrumentation** ([ops#110](https://github.com/WeatheredScientist/eaglehunt-ops/issues/110),
  opened S56): IR sky sensor alongside the lightning detector, targeted for the Jan–Feb 2027 winter
  build. Cross-repo with the dashboard (`repo:dashboard, repo:weewx, tier:frontier`). Planning
  horizon only — not scheduled.
