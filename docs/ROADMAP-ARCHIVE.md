# Roadmap Archive — weewx-rtldavis

**Append-only archive · read on demand.** Text moved here **verbatim** from `docs/ROADMAP.md` at S210c
(the ROADMAP diet: CLAUDE.md closeout step 3, STANDARD rule 1). Nothing is rewritten; each block names
the ROADMAP lines it came from as they stood at S209 (`4ba6fe2`). Section headings inside a block are the
original ones, so they nest under this file's `##` blocks only loosely. The live plan is `docs/ROADMAP.md`.
Future diets append new blocks below the last one, newest last.

---

## Block 1 (S210c) — Banner history: the 'Prior:' entries S56–S192

_From `docs/ROADMAP.md` lines 8–152._

Prior: 2026-11-08 (S192 — **scheduled full reconciliation, on time**: six lines moved,
detail in the guardrail section.)
Prior: 2026-11-04 (S190 — targeted update per DEC-0057, not the full reconciliation; DEC-0229
deployed as v2.4.0, P1.9 step 4 awaits its 30-day re-run. Tripwire still S192.)
Prior: 2026-11-03 (S189 — targeted: DEC-0229 accepted and built.)
Prior: 2026-11-03 (S188 — targeted update per DEC-0057, not a full pass: P1.9 reopened
with a fourth step (DEC-0229, the arrival-time gate, proposed), and the P0 freeze line gained the
S188 measurement that turns DEC-0203's lead into a mechanism for the short gaps. Tripwire still S192.)
Prior: 2026-11-02 (S187 — targeted update per DEC-0057, not a full pass: P0.8 phase 1
closed (ops#439's three systemd checks passed), and the P0 freeze line gained a third
corrupt-frame-then-silence instance and #536. Tripwire still S192.)
Prior: 2026-11-01 (S186 — targeted fix of two P0.8 lines S184/S185 left behind, not a
full pass: phase 2 still listed v2.1.1 and moving `:latest` off `:v2.0.20` (v2.1.1's changes shipped
as v2.2.0, and `:latest` is `:v2.3.0`), and phase 1 still said ops#439 was waiting on marvin (it
now waits on the owner's flash drive). Tripwire still S192.)
Prior: 2026-11-01 (S185 — targeted line update per DEC-0057, not a full pass: P0.8
phase 6's proposals E and F shipped as v2.3.0 (DEC-0228); only the acceptance test is left there.
Tripwire still S192.)
Prior: 2026-10-30 (S183 — **scheduled full reconciliation, one session late**: the
tripwire said S182, and S181/S182 each touched only their own lines. Seven lines moved, detail in
the guardrail section. Next check: S192.)
Prior: 2026-10-29 (S181 — targeted line update per DEC-0057, not a full pass: P0.8 phase 4
closed, the weewx-influx2#1 reply posted; tripwire still S182.)
Prior: 2026-10-27 (S172 — **scheduled full reconciliation, six sessions late**: the
tripwire said S166 and nothing fired it, because S166–S171 each updated only their own line. Eight
lines moved, detail in the guardrail section. Next check: S182.)
Prior: 2026-10-17 (S156 — **scheduled full reconciliation, tripwire fired exactly on
time**: three lines moved, detail in the guardrail section. Next check: S166.)
Prior: 2026-09-29 (S146 — **scheduled full reconciliation, tripwire fired exactly on
time**: every open P0–P3 item read against `BOOT.md`/`DECISIONS.md`/`CHANGELOG.md` fresh, plus
DEC-0196 through DEC-0205 classed one by one. **Four lines moved.** (1) The P0 freeze item gained
S144's lead (corrupt CRC-valid frames sit at outage onsets), marked a lead; the rate and the
unproven mechanism are unchanged. (2) P1's arc gained v2.0.17's corruption class (DEC-0203: a
battery flag and an impossible message type now condemn a frame). (3) P2's slot-count paragraph
gained #402, a third `rxCheckPercent` artifact (the first record after any start or reset), fixed
in ws.6 and shipped as v2.0.18. (4) A new P0.7 records the S145 code audit (DEC-0205): ten high
findings fixed and shipped, 29 medium/low items open in `docs/CODE_REVIEW_S145.md`. P3's
INTERFACES line gained DEC-0200 and DEC-0202, both of which edited that file after S136, and now
names ops#357's open `bar_absolute` ask. Classed as tooling or incident response, no line:
DEC-0196, DEC-0197, DEC-0199, DEC-0201. DEC-0198 was already here (S138). Everything else diffed
clean: P2's header and campaign rows, the DB-lock row, closed P1.8. Next check: S156.)
Prior: 2026-09-14 (S138 — targeted line update per DEC-0057, not a full pass: the P0
freeze-rate line's confound question is settled — DEC-0198's quiet-window re-read (`weewx.service`
continuous since 09-07 23:42, zero restarts) found current rolling windows at 0 freezes/0.0th pct,
and S131's 4.03/day "at record max" traced to that session's own 09-07 incident cluster; excluding
it, the rate holds at ~1.51/day, confirming DEC-0088's 1.31/day. The line stays at DEC-0088's
1.31/day, now reconfirmed rather than merely unrefuted. `BOOT.md` job 1 and the confound half of
blocker 1 retired; the freeze *mechanism* itself (DEC-0068/DEC-0094) is untouched by this and
stays open, no line here. Nothing else touched.)
Prior: 2026-09-09 (S136 — **scheduled full reconciliation, tripwire fired exactly on
time**: read every open P0–P3 item against `BOOT.md`/`DECISIONS.md`/`CHANGELOG.md` fresh this
session rather than trusting the last pass. **Nothing stale found.** The P0 freeze-rate line
stays at DEC-0088's 1.31/day on purpose: S131 read 4.03/day "at record max," but that reading is
explicitly unconfirmed (confounded by that session's own restarts, plus S134/S135 each adding
one more) and still awaits a quiet-window re-read (`BOOT.md` job 1) — carrying an unconfirmed
number here would repeat the exact provisional-as-settled mistake this guardrail exists to catch,
so it stays in `BOOT.md`'s job list until DEC-settled. The P0 DB-lock row is unchanged, no new
work queued. P3's INTERFACES.md line is current through DEC-0093 — re-verified via `git log`,
same one post-DEC-0093 edit (S124's InfluxDB-move wording) S126 already found and correctly
excluded as infra terminology, not producer-contract progress; nothing has touched the file
since. This session's own DEC-0196 (`ops/backfill_container.py` fixed to run self-service
against marvin) and the `MANIFEST.md` rule-9 trim (`eaglehunt-ops#306`) both touch no P0–P3
line, same category call as DEC-0119/DEC-0143/DEC-0144: incident-response and tooling-hygiene
work belongs in `BOOT.md`/`CHANGELOG.md`, not the sequenced plan. Next check: S146.)
Prior: 2026-09-06 (S126 — **scheduled full reconciliation, tripwire fired on time**:
P1.8 closes out fully on weewx's side — the owner's tar deletion (12:36 ET, S125) and ops#260 step
4's Foundation retirement (weewx's slice, MARVIN-DEC-0134/0135, S125) were the only items still
open; both landed S125 but sat unmarked here. Header and last checkbox updated. Everything else —
P2's freeze/DB-lock rows, P3's INTERFACES line — diffed clean against DECISIONS.md/CHANGELOG.md/
BOOT.md, nothing else stale found. Next check: S136.)
Prior: 2026-09-05 (S125 — targeted line update per DEC-0057, not a full pass; tripwire
now S126, due next session. P1.8's stage 3 mostly closes out: backfill, `SuccessExitStatus=2`,
backup timer, and the Foundation-dark drill all landed S125; only the owner's tar deletion and
ops/dashboard's own doc rows remain. DEC-0143/DEC-0144 are process/tooling decisions, not P0–P3
roadmap items, matching DEC-0140's precedent — no line touched by either.)
Prior: 2026-09-04 (S124 — targeted line update per DEC-0057, not a full pass; tripwire
still S126. DEC-0141 opens the InfluxDB Foundation→marvin move — the first roadmap line the
Foundation decoupling (ops#260 / OPS-DEC-0188) has had here: S105/S106 classed DEC-0118/0119 as
incident response, and that was right for them, but this is planned work with a runbook, so it gets
a P1.8 line below rather than living only in `BOOT.md`.)
Prior: 2026-09-03 (S117 — targeted line update per DEC-0057, not a full pass; tripwire
now S126. DEC-0136 deployed DEC-0135's fix and confirmed it on production data, so P2's "re-baseline
by observation" plan moved from *proposed* to *live*; three corrections landed with it — the
monitor's thresholds do **not** go stale, "~99%" and the slot arithmetic answer different questions
though they agree, and "decoded" includes repeats.)
Prior: 2026-09-02 (S116 — **scheduled full reconciliation, tripwire fired on time**, the heaviest
pass since S66: P2's entire evidence base demoted and the `receiveWindow` item closed as
false-premise. **Recorded only in the guardrail section at the time, never promoted into this
banner — corrected at S117**, the same omission S92/S89 made and S96 caught.)
Prior: 2026-09-02 (S115 — targeted line update per DEC-0057, not a full pass; tripwire
still due S116.)
Prior: 2026-08-31 (S111 — targeted line update per DEC-0057, not a full pass; tripwire
still S116: DEC-0125 decided Campaign C's verdict (496 does not clear the bar at marvin's position,
372 holds) — closed the Campaign B item's marvin-remeasurement thread, which DEC-0124 had left open
last session. Nothing else touched.)
Prior: 2026-08-29 (S106 — **scheduled full reconciliation, tripwire fired on time**: every
open item diffed against DECISIONS.md/CHANGELOG.md/BOOT.md; nothing stale found. DEC-0119 — today's
ops#183 Influx outage, the `backfill_influx.py` fix, and the `weewx_monitor.py` alerter finding —
touches no P0–P3 line, the same call S105 made about DEC-0118's migration: it's incident response and
`BOOT.md`/`CONSTANTS.md` territory, not the sequenced plan. Next check: S116.)
Prior: 2026-08-29 (S105 — targeted line update per DEC-0057, not a full pass; tripwire
still S106: the P0 freeze item gained DEC-0118's incidental corroboration from the marvin migration
incident. Nothing else touched — the migration itself isn't a P0-P3 line, it's `BOOT.md`/
`CONSTANTS.md` territory.)
Prior: 2026-08-23 (S101 — targeted line update per DEC-0057, not a full pass; tripwire
still S106: the Campaign B item closed — DEC-0115 adopted gain 496, deployed at the same v2.0.14
event as DEC-0114's NAS-LEASE lock. Nothing else touched.)
Prior: 2026-08-20 (S97 — targeted line update, not a full pass: P3's INTERFACES.md line
corrected again — it claimed DEC-0053's station-identity finding (Finding 2) was already documented
in INTERFACES.md; it wasn't, until this session actually wrote it in, along with a Finding 3
pointer. See the guardrail section for detail.)
Prior: 2026-08-20 (S96 — **scheduled full reconciliation, tripwire fired on time**:
three stale items fixed — this banner itself (two targeted passes never promoted out of the
guardrail's shadow log), the Campaign A arm-winner **seal**, which DEC-0069 broke as a side effect
30 sessions ago while this file still asserted it held, and P3's INTERFACES citation list, three
DECs out of date. See the guardrail section for detail).
Prior: 2026-08-19 (S92 — targeted line update, not a full pass: the P0 freeze item gained
DEC-0102's 11.80x overnight iowait number. **Recorded only in the guardrail section at the time,
never promoted here — corrected at S96.**)
Prior: 2026-08-18 (S89 — targeted line update, not a full pass: the P0 freeze item gained
DEC-0097's RF-dead/freeze clock discriminator and DEC-0098's live probe. **Same omission as S92,
corrected at S96.**)
Prior: 2026-08-17 (S86 — **scheduled full reconciliation, tripwire fired on time**: the
freeze item (P0, line below) gained DEC-0094's evening-window finding, missing since S85; everything
else diffed clean against DECISIONS.md/CHANGELOG.md/BOOT.md — see the guardrail section for detail).
Prior: 2026-08-14 (S82b — targeted line update, not a full pass: the campaign-B entry's
"lockfile is post-campaign work" corrected — the S82 audit shipped it pre-square with four more
state-machine fixes, DEC-0090).
Prior: 2026-08-14 (S81 — targeted line update, not a full pass: Campaign B square dates
corrected again for the DEC-0089 recovery shift, 08-14→08-22 to 08-15→08-23, DEC-0089's resume-bug
fix noted inline).
Prior: 2026-08-13 (S80 — targeted line update, not a full pass: the P0 freeze-rate
figures corrected per DEC-0088, 1.49/1.48/day → 1.31/day).
Prior: 2026-08-13 (S79 — Campaign B square dates corrected again for the DEC-0087
recovery shift, 08-13→08-21 to 08-14→08-22, plus the new pause/resume mechanism noted inline).
Prior: 2026-08-12 (S76 — **scheduled full reconciliation, tripwire fired on time**:
freeze rate replaced with the measured DEC-0083 figures, USB-reset checkbox ticked to match a body
that had said CLOSED since S73). Prior: 2026-08-12 (S75 — Campaign B square dates corrected for the
DEC-0082 recovery shift, 08-12→08-20 to 08-13→08-21). Prior: 2026-08-11 (S73, two passes — GATE 2 outcomes into the
campaign-B/v2.0.12 rows, then the **USB-reset P0 row CLOSED by DEC-0081** same day: stall class
re-diagnosed as RF-dead episodes, remedies shipped in v2.0.13/ws.5). Prior structural change: 2026-07-28 (S56 — split: P4 + "Longer horizon" moved out to BACKLOG.md's new
"Long-term direction" section, per DEC-0058 — this file is now P0–P3 only, the actively sequenced
plan, so it doesn't get cluttered by uncalendared/aspirational items. Earlier same-session pass:
folded the old P1 + P1.5 sections into one continuous data-integrity arc covering v2.0.3–v2.0.11;
collapsed P0.5's mostly-done checklist to a pointer; added the staleness guardrail below.)

---

## Block 2 (S210c) — Guardrail section: 'Prior full reconciliation' entries S56–S192

_From `docs/ROADMAP.md` lines 187–367._

- Prior full reconciliation: **S192, 2026-11-08** — **on time** (due S192; S184 to S191 each updated
  only their own lines, as the banner shows). **Six lines were behind and are fixed.** P0.8 phase
  2 still said prod runs v2.3.0 and `:latest` = `:v2.3.0` (v2.4.0 has been in prod since 2026-11-04
  18:36:38 ET and `:latest` = `:v2.4.0` since 2026-11-06 01:52 ET). P0.8 phase 4 pointed at
  `BOOT.md` job 2 for the upstream watch, which is now job 1. P1.9's step-4 bullet still said
  "Built S189, not released" (in prod S190). The #536 item stopped at the first live drop; the
  second (11-07 09:04:56 ET, +1036.2 ms, no gap) and the clear window since are now on it. The P0
  freeze row's "Fix is P1.9 step 4" now says it is in prod. P3's INTERFACES line lacked S187's
  InfluxDB-surface paragraph on `windGust10_mph` (`git log -- docs/INTERFACES.md`, `fdac04b`).
  Classed, no line: DEC-0227 and DEC-0228 (already phase 6's), DEC-0229 (already P1.9's); no DEC
  after DEC-0229 exists. PRs #535 (ERR-0012 in `DATA_ERRATA.md`), #540 (`UPSTREAM-THREADS.md`),
  #546 (the Hub record) and #548 (the monitor restart) are docs or tooling, no line. Not added:
  #475 (parked), #514 and the second-dongle A/B (`BOOT.md` job 7, `BACKLOG.md`, ops#440; owner
  decision, any decoder swap needs a DEC). Verified current: the P0 freeze and DB-lock rows
  (`BOOT.md`'s blockers unchanged since S145), P0.7, P1's arc, P1.8, P2's header, phases 1, 3, 5, 6.
- Prior full reconciliation: **S183, 2026-10-30** — **one session late** (due S182; S181 and S182
  each updated only their own lines). **Seven lines were behind and are fixed.** P0.7's header
  still said 29 items open: every audit item is now closed (`docs/CODE_REVIEW_S145.md`'s status
  line says "Nothing open"; 16 was fixed by DEC-0213's README rewrite, so phase 5's "may be moot,
  unverified" is resolved). P1.9 said the burst gate was "built, not deployed" (v2.1.0 shipped it
  10-28) and that nobody had diffed the bundled Go source (S178 did: byte-identical to
  `lheijst/rtldavis` master); all its steps are done, so the section is now watch-only. P0.8 phase
  2 named only v2.0.21 (v2.1.0 shipped S176; v2.1.1 carries the baked-layer changes from S180).
  P3's #473 line still called the v2.1.0 labeling question open (it shipped; DEC-0222's policy
  decided it), and P3's INTERFACES line lacked DEC-0224's `windGust10` row (`git log --
  docs/INTERFACES.md`, S174). Classed, no line: DEC-0222 (release numbering policy, noted on
  phase 2), DEC-0223 (already P1.9's), DEC-0225 (already phase 6's), DEC-0226 (already phase 5's).
  Not added: #475 (portable QC, parked by owner call, still no DEC), #514 (an unanswered request
  to test and maintain someone else's Python port; owner decision, `BOOT.md` job 9) and the V4
  dongle plan (`BACKLOG.md`, eaglehunt-ops#440). Verified current: the P0 freeze and DB-lock rows
  (`BOOT.md` blockers unchanged since S145), P1's arc, P1.8, P2's header, phases 1, 3, 4, 5, 6.
- Prior full reconciliation: **S172, 2026-10-27** — **six sessions late** (due S166; `BOOT.md`
  carried it as a job from S170). **Eight lines were behind and are fixed.** P0.8 phase 1's
  quickstart item still waited on ops#427, closed 10-27 with the host steps proven in a disposable
  guest (the one finding, #471, fixed as docs); only the three unit checks remain, and they need a
  new ops ask. Phase 2 still listed the build and release as left; v2.0.21 shipped S169. P0.7
  still said "29 medium/low open" with no record of the eleven P0.8 fixed; it now points at the
  phases, and four audit items (13, 14, 16, 18) turned out to sit in no phase, now named in phase
  5 (`docs/CODE_REVIEW_S145.md`'s own status line was also behind and is fixed). P1.9's #458 step
  still said "ships in the next release": it shipped in v2.0.21, and its bullets now say CRC
  failures are counted. P1's arc lacked DEC-0218 (the rain recovery phantom, v2.0.21). P3 lacked
  DEC-0219 (the `influx.py` extension, released, #474 closed), the #473 line was unchecked after
  S171's release and deploy, and the INTERFACES line lacked DEC-0220/0221 (`git log --
  docs/INTERFACES.md`: the class table and the cadence-aware liveness paragraph, S170).
  Classed, no line: DEC-0212 (history scan, classed at S156 too), DEC-0213 (already P0.8's
  premise), DEC-0214, DEC-0215, DEC-0217 (already on P0.8's lines), DEC-0216 (already on P1.9's),
  DEC-0222 (release numbering policy; the v2.1.0 call is `BOOT.md` job 1). Not added, no DEC
  yet: #475 (portable QC, parked by owner call; a P3 candidate if it is ever designed) and #481
  (`windGust10`, no key name yet). Verified current: the P0 freeze and DB-lock rows (`BOOT.md`'s
  blockers unchanged since S145), P1.8, P2's header, phases 3 and 4, P1.9's #459 step.
- Prior full reconciliation: **S156, 2026-10-17** — tripwire fired exactly on time. **Three lines
  were behind and are fixed.** P3's extension item shipped at S155 (DEC-0211) but was still
  unchecked; P3's INTERFACES line lacked DEC-0211's `writer` row; P0.7 still called #421 open
  (closed S151, DEC-0210). Classed, no line: DEC-0206 and DEC-0208 (releases of items already
  here), DEC-0207 (engine-bump tooling), DEC-0209 (already on P3's line), DEC-0212 (history scan),
  DEC-0213 (adopter docs). Verified current: the P0 freeze row (`BOOT.md` blocker 1 unchanged),
  the DB-lock row, P1, P1.8, P2's header.
- Prior full reconciliation: **S146, 2026-09-29** — tripwire fired exactly on time. **Four lines
  were behind and are fixed; nothing else stale.** The pass also classed every DEC since S136
  (DEC-0196 to DEC-0205) instead of trusting the banner. Moved: the P0 freeze item (S144's lead,
  labeled a lead: the reverse rate is unmeasured, so neither the 1.31/day figure nor "mechanism
  unproven" changes); P1's arc (v2.0.17, DEC-0203 — P1 had stopped at v2.0.11); P2's
  slot-count paragraph (#402, the third `rxCheckPercent` artifact, fixed in ws.6 / v2.0.18); a
  new P0.7 for the S145 audit, since it is the same shape as P0.6 and its 29 open items are a
  queue. P3's INTERFACES line was two DECs behind: `git log -- docs/INTERFACES.md` shows DEC-0200
  (dark-floor note) and DEC-0202 (configurable feed paths) landed there after S136, and both are
  contract, not infra terminology. Verified current, no change: P2's header and campaign rows,
  the DB-lock row, `receiveWindow` (closed), P1.8 (closed). Tooling or incident response, no
  line, by the same call DEC-0119/DEC-0143/DEC-0144 got: DEC-0196 (backfill tool), DEC-0197
  (dispatch ring), DEC-0199 (FULL OUTAGE alert class), DEC-0201 (conf-archive).
- Prior full reconciliation: **S136, 2026-09-09** — tripwire fired exactly on time. **Nothing stale
  found.** The P0 freeze line deliberately still reads DEC-0088's 1.31/day: S131's 4.03/day
  "record max" reading remains unconfirmed (restart-confounded, watched in `BOOT.md` job 1, not
  DEC-settled), and this guardrail's whole point is to not carry a provisional number as if
  settled. P0 DB-lock row unchanged. P3's INTERFACES.md line re-verified via `git log` — current
  through DEC-0093, the one later edit (S124) already correctly excluded by S126's own pass as
  infra terminology, nothing since. This session's own DEC-0196 and the MANIFEST.md trim
  (`eaglehunt-ops#306`) are tooling/incident-response, not P0–P3 lines, same call as DEC-0119/
  DEC-0143/DEC-0144.
- Prior full reconciliation: **S126, 2026-09-06** — tripwire fired on time. **One stale item found and
  fixed, nothing else stale.** P1.8's last open checkbox (Stage 3 remaining) had already landed S125
  — the owner's tar deletion and ops#260 step 4's Foundation retirement (weewx's slice) — but sat
  unmarked; checkbox and section header (🔶 IN PROGRESS → ✅ CLOSED) both updated. Everything else
  diffed clean: P2's freeze-rate row (DEC-0088's 1.31/day, unchanged since DEC-0094) and DB-lock row
  (DEC-0070/0071, unchanged) are current; P3's INTERFACES.md line is current through DEC-0093 — the
  one INTERFACES.md edit since (S124's `weather-net` wording drop) is infra terminology from the host
  move, not producer-contract progress, so it doesn't belong on this line. DEC-0143/DEC-0144/DEC-0140
  confirmed process/tooling, no P0–P3 line touched, matching prior sessions' own calls.
- Prior full reconciliation: **S116, 2026-09-02** — tripwire fired on time, and this was the
  heaviest pass since S66. **Two findings.** (1) **P2's entire evidence base was demoted**: DEC-0134
  showed the ~25% the campaigns chased was a demodulator accounting artifact, so every ~73–75%
  figure in that section is a repeat fraction and every "axis is flat" verdict was measured with an
  insensitive instrument. DEC-0135 rewrote P2's header accordingly and withdrew DEC-0134's own
  "negative results remain valid as don't-re-sweep evidence" as too strong — campaigns A–D are
  **untested**, though still not worth re-running (headroom arithmetic under Campaign D). This is
  the first pass where the correction was to *evidence quality* rather than to a status. (2) The
  `receiveWindow` item had been open since S56 on a **false premise** — "cannot be read from logs"
  was an inference from one verbosity level, and three separate pieces of evidence (S114, S115,
  S116) each closed it independently without anyone noticing. Both findings share a shape worth
  naming: a claim that was true-as-observed got carried as true-in-general.
- Prior: **S106, 2026-08-29** — tripwire fired on time. **Nothing stale found** —
  the four open P0-P3 items (freeze root cause, DB-lock bound, `receiveWindow` confirmation,
  INTERFACES.md hardening) all diffed clean against `DECISIONS.md`/`CHANGELOG.md`/`BOOT.md`; none
  gained a new DEC since S105's last targeted pass. This session's own DEC-0119 (ops#183's Influx
  outage, the `backfill_influx.py` fix, the `weewx_monitor.py` alerter finding) touches none of
  them — same category as DEC-0118's migration, incident response rather than a P0-P3 line. First
  reconciliation pass to find zero staleness; every prior one (S66, S76, S86, S96) found at least
  one stale item, so a clean pass isn't yet enough of a pattern to loosen the ~10-session cadence.
- Prior: 2026-08-20 (S98 — two targeted line updates per DEC-0057, not a full pass; tripwire still
  S106): P0.5's Keep-a-Changelog/DECISIONS-skeleton follow-on struck through as retired (DEC-0109
  — unrecoverable rationale, no family-wide adoption to converge toward). P1's S52 bullet
  corrected: it claimed DEC-0054 "closed" ERR-0004, which overclaimed — DEC-0054 only closed the
  co-occurring-bounds-failure mechanism, and ERR-0006 proved the isolated-single-field-corruption
  mechanism recurs independently (DEC-0110 closes that residual gap via reception quality, not
  tighter bounds). Both found while doing the session's own work, not a scheduled audit.
- Prior: 2026-08-20 (S97 — targeted line update per DEC-0057, not a full pass; tripwire still
  S106): P3's INTERFACES.md line corrected. It had claimed DEC-0053's station-identity finding
  (Finding 2) was already documented in `INTERFACES.md` — checked directly against the file rather
  than taken on the line's own word, and it wasn't: only Finding 1 (the bounded cache) had actually
  made it in. `INTERFACES.md` §2 now carries Finding 2 (the series-key fork trap) and, as a bonus
  while touching the same paragraph, a one-line pointer for Finding 3 (SQLite's own missing
  correction flag, which stays in `DATA_ERRATA.md` on purpose). No other line moved; this was found
  while doing the P3 discovery pass itself, not by a scheduled audit.
- Last full reconciliation: **S96, 2026-08-20** — tripwire fired on time. **Three stale items found
  and fixed**, and the most interesting one is a failure mode this guardrail did not anticipate:
  **the top-of-file "Last updated" banner had itself gone stale.** S89 and S92 both ran targeted
  passes and recorded them *in this section* without promoting them into the top block, so the
  banner still read S86 while the content was current through S92 — the freshness signal aged while
  the file did not. A reader checking staleness the cheap way (read the banner) would have been
  told the file was three sessions more out of date than it was. **Rule going forward: a targeted
  pass writes BOTH places, or it is not done.** Second: P2's Campaign A block asserted *"Arm winner
  stays sealed until after B"* — DEC-0069 (S66) unsealed it as a side effect of validating
  `campaign_analyze.py` and published the per-arm ranking in the same breath, so the claim had been
  false for 30 sessions. Third: P3's INTERFACES item cited only DEC-0032/0053 as partial progress,
  missing DEC-0086, DEC-0091 and DEC-0093, all of which landed in that file since (verified against
  `git log -- docs/INTERFACES.md`, not inferred). Everything else diffed clean — 15 items checked
  (6 open, 9 done reverse-checked); the P0 freeze row is current through DEC-0102, the DB-lock and
  receiveWindow rows are unchanged and correct, and this session's own DEC-0107 (NAS-LEASE
  pre-flight) and issue #224 (dewpoint unit systems) touch no line here yet — the first because
  weewx has not adopted, the second because it is a bug fix inside a P1 arc already marked done.
- Prior full reconciliation: **S86, 2026-08-17** — tripwire fired on time. One stale item found and
  fixed: the freeze P0 item (line below) still stopped at DEC-0088's S80 rate correction and never
  picked up **DEC-0094 (S85)** — the hour-of-day split that refutes the nightly-maintenance-window
  hypothesis (9/40 freezes vs 7.2 expected, P=0.29) but finds the **evening 18:00–21:00 window
  significant instead** (12 vs 5.0, P=0.0027) — directly relevant to "why does weewx freeze" and
  missing from it for one session. Everything else verified current: Campaign B block already
  carried DEC-0094's tenant-window split, DEC-0087/0089/0090 pause/resume and lock fixes, and the
  08-15→08-23T00:05 schedule; the DB-lock, receiveWindow and P3 rows are unchanged and correct.
- Prior: 2026-08-19 (S92 — targeted line update per DEC-0057, not a full pass; tripwire is still
  S96): the P0 freeze item gained DEC-0102's overnight probe result — 11.80x iowait vs. a clean
  daytime baseline, the first hard number on the confound DEC-0092/0097 already flagged, but
  confounded itself by a concurrent ops#169 coffee-radar event and a mixed (not confirmatory)
  stall-timestamp cross-check. Root cause stays open. No other line moved.
- Prior: 2026-08-18 (S89 — targeted line update per DEC-0057, not a full pass; tripwire is still
  S96): the P0 freeze item gained DEC-0097's discriminator (RF-dead episodes cluster 00:00–04:00,
  **zero** stall-bearing events in the evening freeze window — the two phenomena keep different
  clocks, so the overnight dip must not be folded into the freeze item) and DEC-0098's live
  mechanism probe. No other line moved: DEC-0097 changed no code and closed a `BOOT.md` watch, not
  a ROADMAP item.
- Prior: 2026-08-14 (S83 — targeted line update, not a full pass: the campaign-B gate row still
  carried DEC-0083's 1.49/day after DEC-0088 corrected it to 1.31/day at S80, and the freeze row
  gained DEC-0092's hour-of-day hypothesis).
- Prior full reconciliation: **S76, 2026-08-12** — the tripwire fired on schedule and the pass ran.
  Two stale items fixed: the freeze row carried "~2-4 min, roughly once a day" for ~13 sessions
  and is now the measured 1.49/day, median 240 s (DEC-0083); and the **USB-reset P0 row was still
  an unticked checkbox while its own body had said "✅ CLOSED at S73" since S73** — the identical
  shape S66 caught on the tiering row, which is the second time this specific failure has appeared,
  so *check the box in the same edit that writes CLOSED into the body*. Verified current, no change
  needed: campaign B (launched/armed, S75 schedule shift already recorded), the DB-lock row
  (bounded, DEC-0070), `receiveWindow` (narrowed, still open), the P0.5 changelog-convergence
  follow-on, and P3.
- Prior full reconciliation: **S66, 2026-08-06** — all 8 open items diffed. Four were stale and
  fixed: the tiering migration was still unchecked *while its own body said "Executed S60"*; the
  v2.0.12 row had read "BUILDING 2026-08-02" for four sessions when that build no longer exists;
  campaign B's gates were listed as open after DEC-0069/0070/0071 cleared them; and the DB-lock row
  still said "flip WAL once ops#141 lands" **after DEC-0071 had abandoned WAL** — a same-session
  DEC-0057 update that was missed the day before, and exactly what this pass exists to catch. Also
  corrected: the P2 heading still announced "CAMPAIGN A RUNNING", and the archive-DB reader list
  still named the dashboard.
- Earlier: full pass **S56, 2026-07-28**. Targeted DEC-0057 passes at **S63** (DEC-0067) and
  **S66** (DEC-0069).

---

## Block 3 (S210c) — P0.8 phases 1–5 as they stood at S202

_From `docs/ROADMAP.md` lines 447–516._

- [x] **Phase 1 — what a new user copies.** Docs and config, except #451, which edits the baked
      `pressure_service.py` and so ships with phase 2's v2.0.21. S158 did #451, #452, #454, #455;
      S159 did #453 (PR #463).
  - [x] #451 `pressure_service.py` crashes WeeWX on the example's placeholder `station_id` (audit 19).
  - [x] #452 `weewx.conf.example`: this station's gain, dead `[LoopData]`, orphan sections, missing
        `[LoopJsonWriter]` (audit 17).
  - [x] #453 Monitor defaults assume Synology (`REMEDY_MODE=usb_reset`, `/volume1`, the USB port).
        DEC-0217: defaults describe no host, `usb_reset.sh` finds the dongle by USB id; the prod
        ordering step proved unneeded (S159, PR #463).
  - [x] #454 `CHANGES-FROM-UPSTREAM.md` lags the code (audit 10).
  - [x] #455 Retired NAS wording in adopter-facing files; patched uploaders unlinted (audit 11, 12).
  - [x] Prove the quickstart on a fresh Linux host (BOOT job 2): config seeding and non-root writes
        need no dongle. **Container half proven S162 on arm64** (this Mac's Docker, `:v2.0.20`
        `--platform linux/arm64`, uid 501, `--cap-drop ALL`: seed copy, `archive/weewx.sdb` and
        `weewx.log` written, banner `0.20+ws.6`; found #468, two stray backups in the seed).
        **Host steps proven 10-23** in marvin's disposable Debian 13 guest (ops#427, closed 10-27);
        its one finding, `--device /dev/bus/usb` failing on an empty USB bus, is fixed as docs
        (#471, PR #489). Left: `docs/DEPLOY.md`'s three systemd-unit checks, which need a guest
        with a virtual USB device: asked as eaglehunt-ops#439 (S180, 10-29). **All three passed
        S187 (2026-11-02)** in a guest with a real USB stick passed through (`marvin-vm create
        --usb-host`, MARVIN-DEC-0219): the unit starts unprivileged, the container opens the bus
        node, `usb_reset.sh` refuses non-RTL ids and resets by id. ops#439 closed. The run's doc
        gap (DEPLOY.md pointed at retired Quick start steps; no seeding step under systemd) was
        fixed in PR #534.
- [~] **Phase 2 — the image, one release (v2.0.21). Released S169**: in prod since 2026-10-26
      18:16 ET, multi-arch `:v2.0.21` on Hub, tag and GitHub release on `a7bf7ec`, `main` =
      `prod-baseline-20261026`. Since then v2.1.0 (S176, DEC-0222's first SemVer minor: the burst
      gate and `windGust10`), v2.2.0 (S184, which also carried S180's baked `rest_site.py` and
      driver QC changes, once planned as a v2.1.1), v2.3.0 (S185) and v2.4.0 (S190, DEC-0229's time
      gate) shipped; prod runs v2.4.0 since 2026-11-04 18:36:38 ET, and `:latest` = `:v2.4.0` since
      2026-11-06 01:52 ET. **Corrected S192:** this line said prod ran v2.3.0 and `:latest` = `:v2.3.0`. Left: the first arm64 run against a live
      radio (README says smoke-tested until then). **Owed (S202):** the next minor image, carrying
      DEC-0235's device-pinning patch (`RTLSDR_DEVICE`, `doctor`'s listing) and DEC-0232's baked
      archive column; both are on `dev` and not in prod. **V4L (S202, ops#440):** the owner's NAS
      stick is a Blog V4L, which the image's librtlsdr (osmocom v2.0.2+2) does not support; v2.0.3
      does, and the V4L decodes on it in two amd64 test tags on Hub (`v2.4.0-v4l-test`,
      `v2.4.0-v4l-rtl433-test`, not for prod). **S204, DEC-0238:** the bump is decided; the first tag
      soaks on prod's v3 for seven days (outside DEC-0236's window), then the next minor image
      carries v2.0.3. The NAS measured run is pre-registered (DEC-0236,
      S203); it judges a reference receiver and is not evidence for that bump. History: merged
      S156: #450 (both downloads pinned;
      CI builds and smoke-tests amd64 and arm64, DEC-0214) and #460 (CI publishes arm64 to GHCR
      and joins it into Docker Hub's multi-arch tag, DEC-0215; `:latest` and `:v2.0.20` multi-arch
      since 2026-10-17 18:41 ET). S163 prepped on a branch: audit 15 and #468 fixed in the
      Dockerfile, banner bumped to `ws.7`. S160's #465 (DEC-0218, rain recovery) and #458's CRC
      counter (DEC-0216) rode along.
- [x] **Phase 3 — tests that cannot fail, then the bugs they hide.** #456: audit 29 and 33–39 first
      (each fix proved by a mutation turning it red), then audit 32 (the US init time against the
      150 s watchdog, check real logs first) and audit 20 (lease JSON kills the Influx thread).
      **Done S159 (PR #464):** 35, 36, 38 fixed (29, 33, 34 had shipped at S145; 37's boilerplate and
      39's untested modules left for phase 5). Audit 32 was real (153 s worst case for ID 8): every
      start now gets the 240 s init grace, rides v2.0.21. Audit 20 fixed in the mounted `influx.py`.
- [x] **Phase 4 — upstream, in the owner's voice; nothing posted without a go.** *(S180, 10-29,
      posted on the owner's go: weewx-contrib#2 — a one-maintainer packaging repo bundling the 2023
      sources, told of #22/#23/rtldavis#7 and of the continuation; weewx-packages#6 — the string
      version compare, the one of the four driver fixes (14, 12, 2, 3, 4) the continuation does not
      already carry, so the lheijst four-fixes issue was dropped; and the DEC-0223 mechanism as a
      comment on lheijst/rtldavis#2. S181, same day: the david-lutz/weewx-influx2#1 reply — CodeRabbit's
      two valid points (`influx.py:501` logged per record; `verify_ssl` undocumented) fixed in
      commit `0c5d394` on the fork branch, then replied. Nothing left but watching for answers,
      `BOOT.md` job 4 (**corrected S202:** this said job 1; S192 had corrected it from job 2).)*
      `weewx-packages/weewx-rtldavis` is the live continuation (created 2026-10-21, absorbed
      lheijst#22, #23 and lheijst/rtldavis#7 with credit); the lheijst repos have been quiet since
      2023 and keep only the record.
- [x] **Phase 5 — cleanup, no user-visible change.** *(S178 did 13, 14, 18, 25, 26, 27, 31 and the boilerplate half of 37, PRs #501/#502; S179 did 21, 22 and 37's helpers, PRs #504/#505; S180 did 23, 24, 30 and 39 in four parallel sessions, PRs #506–#509 — #507's `rest_site.py` and #509's driver changes are baked and ship with v2.1.1. S181 closed 28: DEC-0226 retagged `influx.py` and `ogoxeUploader.py` to `GPL-3.0-only` and `wcloud.py` to `NOASSERTION`. Nothing left.)* Audit 21–28 and 30–31: duplication in the
      monitor, `ops/` and the OWM/Windy pair, SPDX gaps, CI pinning. Audit 28 (the
      `-or-later` tags on three uploaders) was a license read, closed by DEC-0226. Also 37 and 39, left
      by phase 3, and (placed S172, they were in no phase) 13, 14, 16, 18: `ops/*.service` copies
      lagging heartofgold's units, a stale `sortedcontainers` comment, README monitor wording vs
      code, driver comments that misstate the code. 16 was fixed by DEC-0213's README rewrite.

---

## Block 4 (S210c) — P1.8 — Foundation decoupling, closed S126

_From `docs/ROADMAP.md` lines 580–604._

## P1.8 — Foundation decoupling: InfluxDB host move (ops#260 step 3, OPS-DEC-0188) — ✅ CLOSED (S126), weewx's slice

The last weather workload on Foundation is this repo's `influxdb` container; HLF and the
dashboard cut over 2026-09-04. weewx's slice of the Foundation-dark drill (ops#260 item E) ran
and closed clean S125 — Foundation dark 11:26 AM–12:24 PM ET, three rounds of §5.6 probes, zero
NAS dependency observed, zero stall through the restore.

- [x] **Design + runbook (S124, DEC-0141):** `docs/INFLUXDB-MIGRATION.md` (measured state, three
      stages, cutover table, rollback) + `ops/weewx-influxdb.service`. Stopped-server raw tree copy
      of the v2.7.12 store (16.4 MB); container/unit inside the weewx manifest globs; consumers
      change one URL each.
- [x] **Stage 0–1 (S124, same night):** marvin installed the unit + pulled the image (MARVIN-DEC-0121);
      dark-parallel from a live snapshot passed 22:07 ET.
- [x] **Stage 2 cutover (S124, 22:13–22:43 ET, DEC-0142):** Foundation stopped 22:13:35, marvin
      store live 22:35:02, weewx publishing 22:43:16.
- [x] **Stage 3, weewx's share (S125):** backfill done (28 records, not 29 — ERR-0007);
      `SuccessExitStatus=2` confirmed live; `weewx-influxdb-backup` pre-dump timer installed +
      armed (first fire 2026-09-06 03:15 EDT); `BACKLOG.md`'s NAS-LEASE item closed as moot (PR
      #336); weewx's section of the ops#260 drill run and posted.
- [x] **Stage 3, remaining — CLOSED (S126):** owner deleted the two token-bearing tars from the
      marvin-data share (12:36 ET, S125); Foundation's stopped instance retired at ops#260 step 4 —
      marvin's NFS export removed (MARVIN-DEC-0134) and the owner deleted the `marvin-weewx-mount`
      DSM boot task, both confirmed S125. **Remaining ops/dashboard doc rows**
      (`NAS-RUNTIME.md`, `CONSTANTS.md` §5, dashboard `MARVIN-MIGRATION.md`) are those repos' own
      trackers, not a weewx line — this item closes on weewx's own scope.

---

## Block 5 (S210c) — P2 — RF optimization, every item under the header

_From `docs/ROADMAP.md` lines 673–1085._

DEC-0048 (S41) deferred this into one designed experiment; the apparatus (`ops/rx_experiment.sh` +
`tests/test_rx_experiment.py`, S56/DEC-0059) is now deployed and executing. The seven
pre-governance sweep scripts are deleted; two of them were silently broken.
- [x] **Phase 0: `FreqError` telemetry CONFIRMED TO EXIST** (S57) — found within 13s of a restart
      once a logger-level gotcha was fixed (DEC-0060). `ppm`/`fc` measurement-by-value is a
      deliberately deferred follow-up, not done this campaign (arms run unmeasured `0`/`0`).
- [x] **Campaign A — LNA in circuit — ENDED EARLY 2026-08-02, 12 of 32 blocks.** Ran clean
      07-30 00:05 → 08-02 00:05 (12/12 swaps healthy, zero aborts), then aborted on the B→D swap
      when the receiver went silent for reasons unrelated to the arm — a 105-minute total RF
      outage (**ERR-0005**). The abort was **correct**: `health_ok()` waits for an archive record
      and none existed in the window (last 00:04:20, next 01:24:24), so DEC-0061's budget
      arithmetic is upheld, not implicated. STOP sentinel left in place deliberately; A is not
      resuming. Its surviving value is what DEC-0064 always said it was — the LNA-in
      characterization (922 samples, mean 72.4) and the multi-day drift error bar. **The arm-winner
      seal is BROKEN and has been since S66** — DEC-0069 unsealed it as a side effect of validating
      `campaign_analyze.py` (the recomputed ranking A 74.81 / C 74.37 / D 74.17 / B 73.87, spread
      0.94 pts, no arm near adoption) and says so on the record: *"it was a side effect, not a
      decision."* What survives is the calendar condition, not the secrecy: the formal A-vs-B
      comparison still waits for B's close, and must be read on the same per-minute metric.
      Settles DEC-0017 (**absorbed**). Tracked at
      [ops#114](https://github.com/WeatheredScientist/eaglehunt-ops/issues/114).
- [x] **v2.0.12 release — DEPLOYED to prod 2026-08-10 (S70); Hub push PENDING.** Promoted via
      PR #151 (`main` = `7b6fd42`), built **natively on the NAS** (`9db5c1ddaac3` — the arm64
      laptop can no longer cross-build linux/amd64, DEC-0078), deployed with `-e BIAS_TEE=0` and
      verified in the **running system** per DEC-0046: ws.4 banner in the live log, bias-tee-off
      startup line, DEC-0062 redaction line, soak identity canaries green (16 pass / 1 warn / 0
      fail). `EXPECT_*` bumped in the same deploy, honoring its own header rule. **Hub push landed at S70
      close** — config digest verified identical to the NAS build (`9db5c1…`); layers rode the
      save→load→push path near-uncompressed (~283 MB vs ~120 MB typical), content-identical,
      compression tightening rides the CI-build follow-up (DEC-0078). ✅ **`:latest` moved to
      v2.0.12 at GATE 2 (S73)** — config digest `9db5c1…` verified identical across both tags
      (manifest digests differ by push-path compression only). Nothing remains on this item.
- [x] **Campaign B — LNA physically removed — CLOSED (S101, 2026-08-23): gain 496 adopted (DEC-0115).**
      Self-terminated on schedule (`BASELINE`, 2026-08-23T00:05). Clean 32/32-block final square
      (2026-08-15 → 08-23): gain 496 beats 372 by +2.00 points, exactly clearing DEC-0059's bar;
      extraction axis a wash. Deployed to prod at the same ~08-23 v2.0.14 event (DEC-0114). A
      narrower follow-up sweep near 496 considered and declined for now — see DEC-0115. Nothing
      remains on this item **as a Foundation result** — ⤷ **the answer was re-measured at marvin's
      RF position — campaign C ran clean 2026-08-30T21:24 → 2026-08-31T11:00 ET (S107 DEC-0121
      design; S108 DEC-0122 shifted the launch from the pre-registered 08-31 to tonight; DEC-0123
      fixed a mid-campaign scheduler gap), and the verdict is now DECIDED (DEC-0125, S111): **496
      does not clear DEC-0059's 2.0-pt adoption bar at marvin's position** — real per-minute,
      freeze-aware readout (`campaign_analyze.py`'s own logic, pulled via ops#235's newly-fixed
      `marvinctl exec-ro` stdin path) gives A (372) 72.82% vs B (496) 73.98%, **+1.16 pts**, smaller
      than the coarse 5-min proxy's +1.87 lean and still under the bar either way. Gain holds at
      372 — no config change — and this is a standalone finding that Foundation's DEC-0115 answer
      doesn't transfer to marvin's closer, fewer-walls position, not a reversal of DEC-0115 itself.
      This item is now CLOSED as a marvin result too; a longer multi-day campaign remains an open
      idea in `BACKLOG.md` if the question is worth resolving further, not a follow-up owed here.**
      Two reasons this was not a re-litigation of a closed item: the host move put the receiver at a
      measurably closer, fewer-walls position, and prod was running **372, not the adopted 496** at
      the time this re-measurement was queued — the 08-29 migration incident set it without a
      controlled comparison and the aborted campaign's exit trap codified it (owner's call: hold 372
      until measured — now measured, and holding on the evidence rather than the accident). Early
      prior: marvin @372 already measured 73.88%, within ~0.95 pts of Foundation @496, so 496
      repeating its +2.00 here was never assumed, and the campaign confirmed that caution. DEC-0066's
      hold released on its own terms: the gates were closed on measurement (DEC-0069/0070), A's
      figures confirmed clean (DEC-0077), and the "instrument trusted" condition met. The first
      launch night (08-09) was scrubbed at 00:58 on a dead VPN — the runbook's postpone-24h
      contingency, prod untouched. Deployed 08-10 morning: campaign A archived (`.campaignA`),
      B's script sha-verified from the merged tip, container swapped, `install` clean. **Pilot
      08-11T00:35–04:20 (first honest no-LNA measurement), square 08-12 → 08-20T00:05**; GATE 2
      pilot readout Tuesday daytime. Read only via `ops/campaign_analyze.py --campaign B`
      (DEC-0069); A's anchor is arm A **74.81%** on the same tool.
      **GATE 2 PASSED (S73, 2026-08-11): arms {372, 496} confirmed; square running 08-12 →
      08-20T00:05.** The pilot itself aborted at 02:11 after two of five arms — P496 75.56 %
      (n=33) ≥ P449 72.65 % (n=15), so the curve is not peaking below 449 and the high arm
      stands; the low arms fed no decision the square doesn't answer itself. The abort cause was
      **not reception**: a zombie-stall (see the USB-reset row below) dragged the monitor's
      30-min aggregate to 39 % while per-minute archive reception stayed ~72 %. **DEC-0080's
      radiation correction applied same day, to the live conf AND `weewx.conf.rx-baseline`** (a
      live-only apply would be wiped by `restore_baseline` — hazard caught at apply). The 08:55
      re-arm then exposed a second `health_ok` budget bug — 180 s never modeled RF acquisition
      (~127 s measured this boot vs ~0 s on P449's) and aborted a healthy, publishing driver by
      seconds; `HEALTH_TRIES` 36 → 60 with the four-term arithmetic pinned in tests (S57's
      regression class, one term deeper). Known cosmetic: `rx_experiment_data.log`
      rows tagged P449 between 01:23 and 08:55 include the stall + baseline morning —
      `campaign_analyze.py` is unaffected (it reads swap-time blocks, not harvest tags). Minor
      apparatus defect found: tick and guard raced each other's restarts at 02:05 (no lock);
      converged safely via the sticky STOP. *The lock shipped S82 (DEC-0090), ahead of the
      square, alongside four more state-machine fixes from the same audit — not post-campaign
      after all.*
      *Explain the outages* — substantially met at DEC-0067: the recurring class is **process
      freezes, not RF loss**, bounded and pre-dating the LNA removal, while ERR-0005 is a
      **single incident**. **Bound re-measured S76 (DEC-0083): 1.49/day, median 240 s** over
      30.3 d — the long-carried "~1/day, ~3.5 min" understated both by ~40 %. **Corrected to
      1.31/day by DEC-0088 (S80)**; this row was missed by that session's targeted pass and is
      fixed here at S83 — the same carried-stale-figure shape the guardrail above has now caught
      **S85 (DEC-0094) splits it by hour and the result is a NEGATIVE: the nightly maintenance
      window holds 9 of 40 freezes vs 7.2 expected (P=0.29) — it explains nothing. The evening
      18:00–21:00 does carry signal (12 vs 5.0, P=0.0027), corroborating DEC-0068 rather than
      this row. Mechanism still unproven, so the gate's verdict is unchanged.**
      **S138 (DEC-0198) re-reads clean after a genuinely quiet window (`weewx.service` up since
      09-07 23:42, zero restarts): current rolling windows 0 freezes/0.0th pct; excluding the
      09-07 incident day (S131's own confound while porting this script, DEC-0152), the rate
      holds ~1.51/day, confirming DEC-0088. Mechanism still unproven — unchanged by this entry.**
      three times. **S83 (DEC-0092) adds a testable hypothesis, not a new number:** split the
      freeze timestamps by hour-of-day against the sibling tenant's nightly 00:10→~04:30
      maintenance window, which no prior analysis controlled for because nobody knew it ran. *Watchdog* — done (S63). *Metric freeze-aware* — **done
      (DEC-0069)**, and the gate turned out to be mostly a **resolution** problem: the old 5-minute
      aggregate let one frozen minute wreck four good ones (~0.8 pts), while per-minute
      `rxCheckPercent` puts the real correction at **±0.03 pts against a 2.0-pt bar**. *DB lock* —
      **bounded (DEC-0070)**, outages ~30 s not ~10 min, and **WAL was tried and abandoned
      (DEC-0071)**, so there is nothing further to wait for. **Nothing remains to build before B
      launches.**
      **First honest no-LNA telemetry already accruing** — ~14 h at gain 372 gave mean 72.6% with
      no hour-07 notch, against campaign A's pooled 72.4%. Treat that as suggestive only: A's
      figure pools all four arms including gain 207, so it is biased low, and the clean comparison
      is B's 372 anchor against A's — which is exactly why 372 is in both campaigns.
      **S75 (2026-08-12): a third same-day RF-dead episode (18:05, 08-11) left the square stalled
      on H overnight, missing the 00:05 A-arm swap entirely — the sticky STOP blocked every tick
      through the whole window, unattended. DEC-0082 recovered it by shifting the entire remaining
      schedule +24h (preserving the balanced-Latin-square design rather than accepting a
      permanently lost block); deployed and STOP cleared same session. Square now runs
      **08-13 → 08-21T00:05**, not the originally-planned 08-12 → 08-20T00:05 above.
      **S79 (2026-08-13): the same failure shape recurred** — arm A's block 1 swapped in cleanly at
      00:05:02 but aborted 1h50m later (01:55:02) on a lagging 30-min-mean trip, four minutes after
      the underlying 11-min RF-dead episode had already self-recovered; STOP then sat unattended
      for 7.5+ hours. DEC-0082's same recovery applied again: square now runs **08-14 →
      08-22T00:05**, not the 08-13 → 08-21T00:05 above (PR #171). This time also produced a
      structural fix rather than only a one-off recovery: **DEC-0087** changes the guard so an
      RF-dead reception dip PAUSES (no config/container touched) and auto-resumes on the monitor's
      own RECOVERY signal, escalating to the unchanged sticky abort only past a 120-min ceiling
      with no recovery — scoped to RF-dead only, schedule slots staying fixed either way (PR #173).
      Intended to make this class of unattended-multi-hour-halt rare going forward; whether it
      actually does is itself now trackable (see BACKLOG's standing watches for the pause/resume
      incident count once it starts accumulating data).
      **S81 (2026-08-14): DEC-0087's first live firing exposed a bug in itself.** A PAUSE tripped
      correctly at 19:40:05 on three short reception dips, but `recovered_since()` only checked
      for a `RECEPTION RECOVERY` log line — an ALERT→RECOVERY *edge* — and reception recovered
      gradually without ever re-triggering a fresh ALERT, so no RECOVERY line ever fired despite
      ~2h of healthy `[OK]` readings. The pause rode the full 120-min ceiling into a needless
      ABORT, and the resulting STOP again sat unattended overnight, straight through arm A's
      `00:05` swap. **DEC-0089** fixes it: `recovered_since()` also checks the monitor's ordinary
      periodic `[OK]`/`[LOW]` line (a level signal, not an edge) as an additive fallback. Square
      shifted +24h a third time: now runs **08-15 → 08-23T00:05**, not the 08-14 → 08-22T00:05
      above (PR #177). Two sessions running with one novel blind-spot bug each in just-shipped
      campaign automation (DEC-0088, DEC-0089) — a dedicated state-machine audit is scoped for
      the next session (`BOOT.md`), not just another reactive fix.
- [x] **Campaign D — marvin gain pilot — CLOSED (S113, DEC-0128): the curve is flat; the gain
      axis is exhausted at marvin.** Pre-registered S111 (DEC-0126) as the shortlisting step
      DEC-0125 showed had never been run at this site. Ran exactly as designed — six 45-min
      gain-only blocks HIGH→LOW, 2026-08-31 21:01 → 09-01 01:30 ET, no aborts, self-terminated and
      restored prod at 01:30:39. **P496 74.65 · P449 73.79 · P402 74.98 · P372 74.97 · P328 73.29 ·
      P207 68.17.** Gain 328–496 is one plateau — 1.70 pts of spread against a ~1.61-pt per-arm SE,
      best delta **+0.01**, nothing near the 2.0-pt bar. **A shortlisting pilot that shortlists
      nothing: no candidate remains worth a confirmatory square, so the multi-day follow-up
      `BACKLOG.md` held open under campaign C is withdrawn, not deferred.** 207 is the one real
      result (−6.80, t=−3.75) and agrees with the physics — campaign A's near-parity for 207 was
      **LNA-in**, and DEC-0017's "207 optimal" is a with-preamp finding. Gain holds at 372, no
      config change; `SCHEDULE=` stood down (DEC-0096). **What closes this section:** like-for-like
      full-diurnal campaigns, LNA out both — 372: Foundation 72.83 vs marvin 72.82; 496: 74.83 vs
      73.98. DEC-0118 moved the receiver measurably closer with fewer walls and reception did not
      move. With `-ex` already a wash (+0.45/−0.06), that is **three axes — gain, receive window,
      siting — all flat at ~73–75%**, so the missing ~25% is not SNR-limited and not reachable by
      tuning. The open question is no longer *which setting* but *where the ceiling is*; candidates
      are in `BACKLOG.md`, cheapest-first, and none is another CLI sweep. **S115 (DEC-0133):** the
      ceiling is **frequency-independent** (the channels-46–48 RFI cluster is explained and worth
      ~2 pts) and the bulk of the loss is **periodic at ~7.75 s wall-clock, not hop-locked** —
      `BACKLOG.md` item 8 is the designed capture that names the oscillating part. **RESOLVED
      the same session (DEC-0134):** the capture ran; the "ceiling" is the Go demodulator's
      byte-only duplicate filter discarding the ISS's genuine repeat packets and booking each as
      a miss — real RF loss 0.3%. There is no RF ceiling. Fix (a time-gated duplicate check,
      Go rebuild) is S116's lead item; every ~73% baseline in this section is the ISS's repeat
      fraction, not link quality.
      **S116 reconciliation (DEC-0135) — the fix is built, and the campaigns are NOT re-run.**
      The time-gate landed with the repeat suppressed one layer up; validation is pre-registered
      against the S115 capture and needs no deploy. Two corrections to what is written above.
      **(a)** DEC-0134's "their *negative* results … remain valid as don't-re-sweep evidence" is
      **too strong** and is withdrawn: campaign B's own run-to-run scatter (sd 8.47 at 496,
      sd 4.67 at 372) exceeded the entire real signal, so A–D are **untested**, not settled.
      **(b)** They are nonetheless not worth re-running. Total remaining headroom is **~6 pts worst
      case** — 0.3% real loss, ~2 pts of channels-46–48 RFI (DEC-0133), ~4 pts of RF-dead runs ≥10
      (blocker 2) — against DEC-0059's **2.0-pt adoption bar**, and both named mechanisms are
      already identified and **not gain-responsive**. A re-sweep would re-measure axes we have
      independent reason to believe are flat, for a prize that mostly is not on them.
      **Instead: re-baseline by observation** — run the fix several days and read the honest number.
      Free, no apparatus, no pre-registration, no prod disruption. ~99% closes the question;
      materially lower is a new signal a campaign could, for the first time, actually resolve.
      **The real prize is diagnostic:** an RF-dead episode is currently buried in ~27% of background
      pseudo-loss, so against a flat ~99% baseline **blocker 2 becomes measurable for the first
      time** — which is worth more than any gain setting this section ever tested.
      **S117 reconciliation (DEC-0136) — DEPLOYED, and confirmed on production data.** `v2.0.15`
      cut over 2026-09-03 07:17:53 EDT (16m09s outage). Validation met every pre-registered
      number (`missed` **81 → 0**, `repeat` 0 → 79, `duplicate` 89 → 6), and prod's own INFO frame
      counters confirm it independently: duplicate frames/period **6.23 → 0.57** with repeat frames
      at **5.81**, population conserved — **27.2% of transmissions are repeats**, against
      DEC-0134's ~27%. The "re-baseline by observation" plan above is now **live and is S118's
      job 1**. Three corrections to what is written above and elsewhere in this file.
      **(a)** The monitor's thresholds do **NOT** go stale, contrary to the standing assumption:
      measured 73.2% before vs 75.5% after, because its `len(set(epochs))` metric already counts
      hop packets and saturates. Only `rxCheckPercent` consumers need re-keying.
      **(b)** "~99%" is `rxCheckPercent`'s answer over `hops = accepted + missed`, which is
      self-referential; over the steady-state window excluding **128 s** of cold-start acquisition
      the slot arithmetic also gives **~100%**, so the two agree — but they are different questions
      and should not be quoted interchangeably.
      **(c)** A `repeat` falls through to the normal path and emits a `msg.ID=` line, so "decoded"
      **includes** repeats: 274 accepted, **195 unique**.
      **S122 reconciliation (DEC-0137→0138→0139) — a second, independent `rxCheckPercent`
      artifact found and closed: the metric's denominator, not its repeat-dedup.** `#317`:
      `max_count = period // 2.8125` floored a full minute to 21 slots instead of ~21.33, making
      `count <= max_count` fail by construction and reading 101–105% on fully-received minutes
      (197/360 records, 55%, over 100% in the 12:00–18:00 pre-fix window). Fixed by denominating
      on the ISS's own inter-arrival clock (`round((last − prev) / loop_time)`), shipped as
      `v2.0.16` (31 s cutover, DEC-0138), confirmed on the first fully-post-cutover window
      (0/360 over 100%, DEC-0139) — `#317` closed. `docs/DATA_ERRATA.md`'s `DISC-0001` carries
      this as a second boundary. `v2.0.16` promoted to `main` the same session (`prod-baseline-
      20260904`); Docker Hub push still pending (`ops#265`).
      **S146 (DEC-0205/DEC-0206) — a third artifact, closed: #402.** The slot baseline sat one
      packet off at seeding, so the first record after every start or reset misread (22 packets
      over 21 slots read 104.8%, a short period 133%, the record after a skipped boundary about
      half). The S145 audit found it by reading; the tests had seeded the baseline directly
      instead of driving a cold start. Fixed in `0.20+ws.6`, live as v2.0.18 since 2026-09-29
      16:37 ET. The first real record after that restart read 100%, where the equivalent record
      after v2.0.17's read 58%: one observation each, so suggestive only; the cold-start test is
      the proof.
- [x] ~~**Deploy the escalating watchdog (DEC-0065) to the NAS**~~ — **DONE** and genuinely live; it
      handled every stall on 2026-08-06 within seconds. ⚠️ **But the evidence originally cited here
      was the wrong kind, and S67 corrected it (DEC-0074).** "Matches the repo tip byte-for-byte,
      with zero resets or escalations since" proves the FILE, never the PROCESS — and "zero resets"
      can mean nothing was listening just as easily as nothing needed doing. That exact reasoning,
      applied to a *different* script, produced a whole decision entry on a false premise at S67.
      Liveness now has its own assertion in `ops/soak_check.sh`. **Cite process evidence, not a
      checksum** — but **not `/proc/<pid>` mtime**, which is access time and was measured reporting
      17 s for a 2.88-day-old process (S68b, #147). Use a startup log line after the file mtime,
      `/proc/<pid>/stat` field 22 vs `/proc/uptime`, and new-pid-with-old-pid-gone.
- [x] ~~**P0 — explain the two unexplained 08-02 outages**~~ — **substantially answered by DEC-0067
      (S63).** They were two different phenomena filed under one name. The driver's own 150 s
      watchdog is the discriminator and had been reporting correctly all along: it fires only when
      the main thread is executing, so a >150 s output gap **with** `rtldavis process stalled` is
      RF loss and a **silent** one is a process freeze. ERR-0005 fired it 21 times → genuine RF
      outage, and **0 detections on every other day measured** → a single incident, not a pattern.
      The 13:47 dropout fired nothing → **the receiver was fine and the process was frozen.**
      **Still open, tracked below: why it freezes.** ERR-0005's own root cause also remains
      unestablished, but it no longer gates campaign B on its own.
- [x] **P0 — why do the USB resets fire but never work? (DEC-0074, DEC-0075)** — ✅ **CLOSED S73**
      (checkbox corrected S76: the body below has said CLOSED since S73 while the box stayed
      unticked — the exact shape S66's pass caught on the tiering row). 3/3 failed on
      2026-08-06 (`RESET ineffective`, bad windows 8 → 10 → 15), 9/9 on 08-02. The watchdog works and
      is reporting that **the remedy does not**. *This line was missing until S68* — DEC-0074 raised
      the defect at S67 and no ROADMAP item was opened for it, so the repo's sequenced plan did not
      carry its own top blocker. **Apparatus LIVE since 2026-08-09 (DEC-0075)** — deployed from
      merged tip `ad7e5a4` and verified; `ops/usb_forensics.sh` brackets every reset with host and
      in-container USB state plus `rtldavis`'s open handles, so the next stall answers the question
      instead of repeating it. ✅ **CLOSED at S73 (DEC-0081) — the deep-read ran same-day and
      re-diagnosed the class.** The differential (3 capture sets, full night timeline,
      cross-repo load correlation; three read-only subagents + main-thread synthesis) found:
      the device never re-enumerates (DEC-0075's stale-devnum prediction was a
      measurement-design error — unbind/rebind doesn't re-enumerate), the driver's watchdog
      and respawns **work** (my earlier "no respawn" reading was log-blindness — re-inits log
      `startup process`, not `Starting up weewx`), and the stalls are **RF-dead episodes**:
      serially-silent children across multiple gain configs, recovery time-correlated, never
      action-correlated. Resets are theater for this class (~17 attempts, 0 fixes, 1 suspected
      harm — ERR-0005's recreate-fix now reads as episode-end coincidence, vindicating
      DEC-0065). ⤷ **S107 (DEC-0120) acts on that conclusion rather than only recording it:** the
      reset is no longer the assumed remedy. `REMEDY_MODE` selects one — `usb_reset` stays the
      default for existing Synology installs (this is a published extension, and the zero-efficacy
      record is *our* hardware), `restart_unit` is marvin's, `none` is detect-and-escalate. The
      Foundation body is deliberately not ported to marvin, where a hardcoded Synology bus path
      would no-op or reset another tenant's device. **Not deployed** — see `BOOT.md`.
      **Shipped same day (v2.0.13/ws.5 + monitor, before the square's first
      block):** resets demoted to one hedge (`RESET_MAX_TRIES=1`), child reaping (the one real
      process bug — kill-without-wait stacked three zombies under one weewxd), `STALL
      DIAGNOSIS` + `DATA DROUGHT` self-classification at the source, and the `episodes.log`
      ledger (the LNA-verdict datum). **What remains open is the episode root cause**
      (interference vs no-LNA margin vs site — episodes predate the LNA removal), a
      post-campaign characterization question riding the A×B readout. Minor: the deployed
      copy's `started=` field is unreliable until PR #146 is merged and that one file re-installed
      (#147) — the decisive signatures are unaffected. ✅ **Blocker 5 CLOSED (DEC-0077):** reset gaps
      do not contaminate campaign A. 11 resets (not nine), all 08-02; the archive went normal → 105
      absent rows → NULL → normal, already excluded because DEC-0069 drops the record either side of
      *any* gap without consulting the class. No present-but-low rows — the only real exposure.
      Campaign A's figures stand.
- [ ] **P0 — why does the weewx process freeze? (DEC-0067, DEC-0068)** **Rate and duration are
      measured, not eyeballed, as of S76 (DEC-0083): 1.49/day, median 240 s, min 180 s, max 840 s**
      — 45 silent off-slot archive gaps over 30.3 d, against the "~2-4 min, roughly once a day"
      this line carried for ~13 sessions. **Now a re-runnable tool, not a one-off (DEC-0085,
      S77): `ops/freeze_baseline.py` reproduces these figures (1.48/day) and adds the
      rolling-window placement the original one-off never did — unremarkable across 24h–72h
      (36.6–78.3rd pct), moving independently of the same-day record-max stall reading.
      **Corrected again S80 (DEC-0088): the tool's swap detection was schedule-only and missed ad
      hoc restarts (abort recovery, pause escalation) as a source of expected downtime, counting
      7 of them as freezes. True rate 1.31/day, 40 events over 30.5 d, not 1.49/1.48 — all four
      rolling windows read unremarkable.** **S85 (DEC-0094) split the rate by hour-of-day — a real
      lead, not a rate correction: the sibling tenant's nightly maintenance window tested NEGATIVE
      (9/40 freezes vs 7.2 expected, P=0.29), but the evening 18:00–21:00 window is significant
      (12 vs 5.0, P=0.0027), corroborating coffee-radar's own ~19:00 correlation (DEC-0068) across
      10 distinct dates. Mechanism still unproven — DEC-0068 measured the main thread `S`, never
      `D`, so "correlates with" is not yet "is blocked by" — next step is a mechanism probe during
      an evening window, not more timestamp counting.** **S89 (2026-08-18, DEC-0097/0098): the probe
      exists and is running** (`ops/proc_probe_nas.sh`, NAS-resident, ends 08-19 05:00) — it measures
      **cumulative** per-thread `iowait_sum`/`block_max`/schedstat rather than instantaneous state,
      because "`S`, never `D`" is a sampling-coverage artifact: `block_max` shows a **4041 ms** block
      in a 4 h span with no evening in it, so blocking demonstrably happens. **DEC-0097 also
      separates the two phenomena by clock** — RF-dead episodes cluster **00:00–04:00**
      (stall-bearing 7/9 vs 1.50, P=0.00009) with **zero** in this evening freeze window, so the
      overnight "reception dip" is *not* this item and must not be folded into it. **S92
      (2026-08-19, DEC-0102): the probe ran its full window and found its first hard number** —
      overnight (00:00–05:00) iowait is **11.80x** a clean daytime baseline (5.82x D-state-hit
      ratio), the strongest signal in the whole dataset, directly measuring the confound DEC-0092
      already named (sibling-tenant maintenance) and DEC-0097 flagged as undischarged. A
      minute-level cross-check against that night's actual RF-dead stall timestamps was mixed, not
      confirmatory (the single highest-iowait hour has zero stalls) — **root cause stays open**;
      DEC-0102 has the full record, including a concurrent ops#169 coffee-radar event that may or
      may not overlap this specific measurement. *When
      recomputing, drop `interval != 1` rows first: the
      S37 backfill wrote `interval=15` rows that read as 28 phantom 900 s freezes and inflate the
      rate ~60 %.* Individual events seen 07-30 08:04 (**LNA in**), 08-02 13:46, 08-03 02:59,
      08-03 23:23 (262 s, S64), and two more caught S65 (08-04 17:48 and 19:13 EDT). All threads stop together and nothing is logged;
      `weewxd`'s own main thread reads `S`, never `D`, across every capture so far — leans against
      the original "blocked on the bind-mounted log volume" hypothesis. **DEC-0068 (S65): this NAS
      also runs coffee-radar, and it was confirmed running (via `nasctl inspect`, not a name match —
      its scheduled job never sets `--name`) during one freeze, with loadavg spiking to 12.39 against
      a 0.3–0.7 baseline — a real contributor, not a full explanation.** The other S65 freeze, same
      night, had neither coffee-radar nor elevated load. n=1 correlated out of 3 captured freezes;
      not a settled base rate. `ops/freeze_watch.sh` (S65, now committed — no longer a scratchpad
      rebuild every session) is the tool for any further capture. **S105 (2026-08-28/29, DEC-0118):
      independent corroboration on entirely different hardware, found by accident during the marvin
      migration, not a targeted probe.** A live incident during cutover reproduced DEC-0067's exact
      discriminator (150s-raise + ~60s-respawn) and it fired *only* under a bad USB controller —
      zero occurrences across the following hour of healthy operation on the same box. Supports
      "environmental/hardware-triggered" over a weewx-code regression, but doesn't identify the
      NAS's own trigger (marvin's mechanism — a chipset USB controller — has no NAS equivalent to
      point at; the NAS has no comparable second controller to swap). Not a new probe result, an
      incidental one. **Root cause is not fully explained, but campaign B does not need it to be** — and as of **DEC-0069 (S66) the metric gate
      is CLOSED**, leaving the line below as B's sole remaining gate. DEC-0069 also bounds how much
      these freezes were ever worth to the campaign: **±0.03 points** on a pooled arm mean against a
      2.0-point adoption bar, once the metric is read at the resolution it is actually stored at.
      Ruled out already: NAS-wide stall, the S37 stdout wedge,
      CPU-quota throttling, `pressure_service`. Upstream hit this and worked around it without
      diagnosing it (`get_stderr()`'s 10 s cap).
      **S144 (DEC-0203) adds a lead, not a finding:** every corrupt-frame battery flip in the
      sample was the last thing logged before a ~4-minute silence (09-21 21:09:35, its record
      landing at 21:13:50; 09-24's 22:40 record landing at 22:44:28, both DEC-0088 freezes). The
      reverse rate, how many freezes a corrupt frame precedes, is unmeasured, so neither the
      1.31/day rate nor "mechanism unproven" moves. Measure it when the next working freeze lands
      (`BOOT.md`).
      **S187 adds a third instance, still a lead:** 2026-10-30 13:10:13 ET, a CRC-valid 83.6 m/s
      wind frame (rejected by the DEC-0029 delta) was the last line before a silent 2 min 49 s gap;
      the 13:11 record landed at 13:13:02, and the 13:10 and 13:12 records are missing. The log can't
      separate a frozen weewxd from a decoder that lost the station: the 150 s watchdog resets on
      hop packets and `DATA DROUGHT` needs 300 s. The CRC failure rate stayed normal (998 over the
      ~3 minutes). **#536** proposes measuring frame arrival against the expected slot, which would
      also show whether an off-slot garbage frame moves the hop timing.
      **S188 measured it (DEC-0229): for the short gaps this is a mechanism, not a lead.** Upstream
      `main.go` re-anchors the hop clock to any accepted frame and hops at once, with no arrival-time
      check; a noise decode at a random moment costs 51 blind hops (143 s) plus a re-init park of up
      to 149 s. Over 30 days of prod logs, 12 of the 15 garbage frames the driver rejected were
      followed within seconds by a 2 to 5 min station loss (40 archive records); 4 more gaps of the
      same shape had no driver line. weewxd was not frozen in any of them: it resumed by itself when
      the decoder re-acquired. DEC-0083's median of 240 s sits inside the 150 to 290 s this predicts.
      Not explained by it: the 10-22 62 min outage and DEC-0083's long tail. Fix is P1.9 step 4,
      in prod since 2026-11-04 (v2.4.0; **updated S192**). **S201 (inferred, not measured):** the
      long tail may be #579's shape (a vanished dongle never exits the container; weewxd retries
      forever) or the osmocom librtlsdr USB hang fixed upstream in osmocom v2.0.3 (`65f0658`).
      **S204, DEC-0237:** #579 is decided (the driver exits after three consecutive decoder exits,
      next minor image). The 10-22 outage was not #579's shape: two RF-class stalls, no decoder exit.
- [x] ~~**P0 — make the campaign metric freeze-aware**~~ — **CLOSED by DEC-0069 (S66).** Two parts,
      and the larger one was a *resolution* problem, not a freeze problem: `harvest()` read the
      monitor's **5-minute** `RECEPTION:` aggregate, where one frozen minute drags a whole bucket
      (measured 16 % / 27 % against ~72 %) — that is where the ~0.8-point estimate came from. The
      same measurement is stored **per minute** in the archive DB as `rxCheckPercent`, where a freeze
      damages one record. Exclusion is **structural** (drop the record either side of any gap, plus
      NULL, plus non-physical `rx > 100`), never magnitude-based — a threshold would discard genuine
      deep fades and bias every arm upward. Net effect on a pooled arm mean: **±0.03 points** against
      a 2.0-point bar. New tool `ops/campaign_analyze.py` (+14 tests); `ops/rx_experiment.sh`
      deliberately untouched. Campaign A recomputed: spread **0.94 pts**, no arm near adoption.
- [ ] **P0 — the `database is locked` defect** — **BOUNDED at S66 (DEC-0070); no further work
      planned.** Stays open because the defect is capped rather than eliminated, not because
      anything is queued — WAL was the remaining idea and DEC-0071 abandoned it. Root
      cause is a pair of untouched defaults: `journal_mode=delete` (a reader's SHARED lock blocks the
      writer) plus weedb's **5 s** SQLite timeout (`weedb/sqlite.py:136`), so six seconds of reader
      cost a CRITICAL + weewx's hardcoded 120 s wait + restart ≈ **5–10 min**. **Shipped `timeout = 30`
      in the live `weewx.conf`** — outages now capped at ~30 s, verified in the running system.
      **⛔ WAL WAS TRIED AND ROLLED BACK — do not retry it (DEC-0071, S66).** HLF shipped the
      directory mount (ops#141); WAL went live 06:56 EDT on 08-06 and HLF **froze on a stale
      snapshot within minutes**. Two blockers, both missed by DEC-0070: a Docker `:ro` bind makes the
      **files** read-only (DEC-0070's test chmod'd only the *directory*, so it never reproduced the
      condition — structurally blind, DEC-0035 again), and SQLite creates `weewx.sdb-wal` mode
      **0555**, so even a read-write mount leaves a non-root reader unable to write it. Rolling back
      cost a **~6 min crash loop**. `journal_mode = DELETE` is now pinned by a `[[[pragmas]]]`
      subsection so an accidental flip cannot recur. **`timeout = 30` is the fix, not an interim** —
      it delivers most of WAL's practical benefit at none of this risk. Remaining detail below
      **pre-dates the LNA removal**
      (08-01 15:08, 08-02 19:45; earlier S59) — and **independent of the freezes above**. DEC-0067
      decomposed the 10-min outage: ~106 s of hung uploader threads + **120 s of weewx's own
      hardcoded wait** + ~5 min restart, so the thread hang is only ~18 % of it — the identical
      lock on 08-01 cost 4 min because the threads exited in 0.26 s. **Lead fix: the archive DB is
      not in WAL mode**, the standard cause of exactly this contention — *tried, see above*. If this
      ever recurs **despite** the 30 s cap, that means a reader held the lock >30 s and is a
      different problem; bound the uploader-thread joins then. **Archive DB readers (corrected S66,
      DEC-0070 — this row previously named "the dashboard"):** scanning every container that mounts a
      weewx path finds only `hyperlocal-forecast-api`, `eh-proxy` (parent dir, read-only), and weewx
      itself. Plus the NAS monitor (read-only, 6-hourly) and `weectl`.
- [x] ~~24 h **receiveWindow sweep**; reconcile image tag ↔ Dockerfile~~ — **dissolved by DEC-0059.**
      `-ex N` ≡ `receiveWindow 300+N` (upstream sums them), so the window is a mounted-config knob,
      no rebuild, and it is simply the second factor of the campaigns above. The `rw*` image tags
      were redundant, not merely misnamed.
- [x] ~~Confirm the running binary's `receiveWindow` (ARCHITECTURE §6)~~ — **CLOSED (S116):
      `receiveWindow = 300`, the upstream default, unpatched.** The premise above was wrong: the
      deployed binary *does* emit a startup settings line. S56 concluded otherwise from its absence
      in `weewx.log` and container stdout at normal verbosity, but the driver gates it behind
      `debug_rtld`. **Three independent confirmations, none of them a rebuild:** S114's debug window
      logged `user.rtldavis DEBUG info: … ex=0 receiveWindow=300 actChan=[4]` (DEC-0130); S115's
      standalone capture printed the same banner from the deployed binary directly; and S116 read
      the deployed source itself (`main.go:129`, `receiveWindow = 300`) while building DEC-0135's
      patch. The Dockerfile's in-build `grep -R receiveWindow` echo is a standing fourth check.
      *Lesson, and it is this file's own recurring one: "cannot be read from logs" was an inference
      from one verbosity level, carried as a fact for 60 sessions.*
- [x] ~~Investigate rebuilding `rtldavis` from newer Go source for `FreqError`/`ChannelIdx`
      telemetry~~ — **moot.** S57 confirmed the *currently deployed* binary already emits it; no
      rebuild needed for this purpose.


---

## Block 6 (S210c) — P3 — the INTERFACES.md progress bullet

_From `docs/ROADMAP.md` lines 1087–1121._

- [ ] Harden INTERFACES.md as the stable contract; document it well enough for a non-Davis WeeWX or
      CumulusMX producer to satisfy it. (Partial progress, and more than this line used to claim:
      DEC-0032's `rain_qc` flag, DEC-0086's `barometer_inHg` WeatherLink-passthrough provenance,
      DEC-0091's `barometer_fetch_epoch` + the driver's null pressure/altimeter keys, and DEC-0093's
      `current.json` cadence decoupling are all documented there, as are (found behind at S146, by
      `git log -- docs/INTERFACES.md`) DEC-0200's UV dark-floor note and DEC-0202's rule that the
      feed paths are configurable and a consumer must bind their directory, not the files.
      **Corrected S146:** this line and INTERFACES.md said the archive's pressure/altimeter columns
      "go NULL" (DEC-0091); they are weewx-derived from the sea-level value and populated in 99.5%
      of rows, found when HLF read the bucket. The doc now says so.
      **Built S150 (DEC-0209):** `eaglehunt-ops#357`'s ask for WeatherLink's `bar_absolute` as a
      measured station pressure is option (A) — it becomes weewx's own `pressure`, `altimeter`
      derives from it; ships with v2.0.20, boundary in `DATA_ERRATA.md` DISC-0002. **S155
      (DEC-0211)** added the `writer` version row to §1 and fixed its stale `data_service` opening.
      **S170 (DEC-0220/DEC-0221)** added the opt-in `extra_fields` class table and the
      cadence-aware liveness rule, `max(30, 3 × loop_interval_s)` s (dash DEC-0404). **S174
      (DEC-0224)** added the `windGust10` → `windGust10_mph` row (the ISS's 10-minute gust; not
      `windGust_mph`, which stays absent on a Davis). **S187 (ops#442, no DEC; found behind at
      S192 by `git log -- docs/INTERFACES.md`)** added the InfluxDB-surface paragraph: a point
      carries the in-memory archive record, so `windGust10_mph` exists there and in no SQLite column. **S198b (DEC-0232)** gives the archive that column (built, prod migration owner-run, `docs/WINDGUST10-MIGRATION.md`).
      **Corrected S97:** this line
      previously also claimed DEC-0053's station-identity finding was documented — it was not; only
      DEC-0053's cache-bounding finding (Finding 1) had actually made it into the doc. §2 now carries
      the missing station-identity/series-key trap (Finding 2), closing that gap for real. Finding 3
      (the SQLite archive's own missing correction flag) stays in `DATA_ERRATA.md` on purpose —
      INTERFACES.md scopes itself to the two *published* surfaces, and SQLite is neither. This item
      is about closing what remains, not starting from zero.
      **Audited S197:** `docs/INTERFACES-AUDIT-S197.md` lists what remains (16 findings) and
      proposes an eight-part decision, not logged; it needs the owner's go. It finds the SQLite
      archive is a third surface in practice: HLF reads nothing else.
      **Decided and written S199 (DEC-0233), parts 1 to 4 and 8:** INTERFACES.md is now a
      specification with three surfaces (§3 is the SQLite archive, which also states Finding 3's
      missing flag, superseding the scope note above), a §0 rules and meanings table, a row per
      field with InfluxDB's three tiers, one contract version (1.1) and one owner; the history moved
      verbatim to its Appendix A. What remains is the next line.)

---

## Block 7 (S212) — Banner and guardrail entries for S202 and S210c (ROADMAP lines 6–10, 29–45 and 49–55 at `f361182`)

**Last updated:** 2026-11-21 (S210c — **the ROADMAP diet, a targeted pass, not the full reconciliation**:
shipped and closed text moved verbatim to `docs/ROADMAP-ARCHIVE.md`, and the lines left were read against
DEC-0229 to DEC-0244. Five statuses moved, detail in the guardrail section. **Tripwire still S212.**)
Prior: 2026-11-14 (S202 — **scheduled full reconciliation, on time**: six lines moved,
detail in the guardrail section. Next check: S212.)

- Last full reconciliation: **S202, 2026-11-14** — **on time** (due S202; S193 to S201 each updated
  only their own lines, as the banner shows). **Six lines were behind and are fixed.** P1.9's
  #536 item stopped at the 11-08 10:52 ET clear window: it now reads clear to 11-12 19:43 ET and
  names DEC-0230, which makes CI fail rather than skip the Go gate tests. P0.8 phase 2 did not
  say the next minor image is owed: it carries DEC-0235's devsel patch and DEC-0232's migration
  and is not built. P0.8 phase 4 pointed at `BOOT.md` job 1 for the upstream watch, which is now
  job 4. The P0 freeze row lacked S201's reading of blocker 1: #579 (a vanished dongle never exits
  the container) and the librtlsdr USB hang as inferred shapes for the long tail. P3's INTERFACES
  line already carried DEC-0233 and DEC-0234 (shipped S201) and its status is verified against
  `git log -- docs/INTERFACES.md`: no line moved there. A sixth line moved late in the session:
  phase 2's owed image now also names the V4L (the NAS's second stick is a V4L, which the image's
  librtlsdr does not support; osmocom v2.0.3 does). Classed, no line: DEC-0230 (CI tooling,
  folded into #536's line), DEC-0231 (tier-file diet), DEC-0232 (already on P1.9's and P3's
  lines), DEC-0235 (V4 support and device pinning: the second-dongle A/B is `BOOT.md` job 8,
  `BACKLOG.md` and ops#440, an owner decision, and a decoder swap needs a DEC). Not added: #475
  (parked), #514, #558, #561, #553 (each waits on a DEC or the owner). Verified current: the P0
  DB-lock row, P0.7, P1's arc, P1.8, P2's header, phases 1, 3, 5, 6.

- Last targeted pass: **S210c, 2026-11-21** — the diet (not a full reconciliation; **next check stays
  S212**). Moved: P1.9's #536 item (a third live drop, 11-14 06:36:24 ET, +640 ms, still no gap; clear to
  11-16 09:24 ET); P0.8 phase 2's owed image (now also DEC-0237, DEC-0240 and DEC-0244, all baked on
  `dev`, and DEC-0242 riding the mounted checkout); the P0 freeze row (DEC-0237's decision and DEC-0238's
  pin named, the long-tail shapes labeled inferred); P2 (DEC-0241: campaign apparatus kept, stood
  down); P3 (DEC-0242, DEC-0243, DEC-0244 on the extension lines). Classed, no line: DEC-0230 and
  DEC-0239 (CI and tier gates), DEC-0231 (tier-file diet), DEC-0236 (the NAS run, `BOOT.md` job 2).

---

## Block 8 (S222) — Banner and guardrail entry for S212 (ROADMAP lines 6–7 and 29–36 at `640434f`)

**Last updated:** 2026-11-25 (S212 — **scheduled full reconciliation, on time**: seven lines moved, detail
in the guardrail section. Next check: S222.)

- Last full reconciliation: **S212, 2026-11-25** — **on time** (due S212). Every open line was read
  against DEC-0230 to DEC-0248, `CHANGELOG.md`, `BOOT.md` and the open issues. **Seven lines moved:**
  P0.8 phase 2 (DEC-0238's soak is running, DEC-0247 joins the owed image, confirm-on-reject follows in
  its own minor, DEC-0246's release gate); P1's header, its cap-16 line (DEC-0248 withdraws DEC-0056's
  safety claim) and its "Still open" list (DEC-0245 and DEC-0248 accepted, not built; DEC-0247 on
  `dev`); P1.9's #536 item (fifteen live drops, and the 11-20 gap the gate missed); the P0 freeze row
  (the same gap); P2's closing sentence (it did not name the apparatus decision left open). Classed, no
  line: DEC-0230, DEC-0231, DEC-0239 (CI and tier gates), DEC-0236 and #586 (`BOOT.md` job 2), C1
  (held) and C4 (accepted, DEC-0229) of the outside review. Not added: #475 (parked), #514 and #380
  (watches), ops#465 (weewx's part is done: DEC-0243, DEC-0244).

## Block 9 (S231) — Text replaced by the S231 reconciliation

_From `docs/ROADMAP.md` at `512af45`, verbatim: the banner, the S222 guardrail entry, P0.8 phase 2 and
P3's INTERFACES bullet._

_Banner:_

**Last updated:** 2026-12-08 (S222 — **scheduled full reconciliation, on time**: six lines moved, detail
in the guardrail section. Next check: S232.)

_Guardrail: S222 entry:_

- **Next scheduled reconciliation check: by S232** (~10 sessions out). If the session counter is
  at or past S232 and this line still says S232, that itself is the signal it's overdue — run the
  same pass as S56, S66, S76, S86, S96, S106, S116, S126, S136, S146, S156, S172, S183, S192, S202, S212 and S222 did (diff every
  open/pending item here against DECISIONS.md, CHANGELOG.md and `BOOT.md`).
- Last full reconciliation: **S222, 2026-12-08** — **on time** (due S222). Every open line was read
  against DEC-0249 to DEC-0253, `CHANGELOG.md` S213 to S222, `BOOT.md` and the open issues. **Six
  lines moved:** P0.8 phase 2 (it still said confirm-on-reject was owed on the owner's yes and cap
  choice: DEC-0249 built it with a cap of 45, on `dev` since S218, its own minor after DEC-0236's
  window); phase 4 (pointed at `BOOT.md` job 5 for the upstream watch, now job 4); P1's header (said
  two designs were unbuilt; one is, DEC-0245); P2's opening (called the apparatus decision deferred
  and open; DEC-0250 retired it in S213); P3's `influx.py` line (said `0.20+ws.3` reaches prod at the
  next restart; it has run since 2026-12-02, S215); P3's ops-issue line (filed as ops#488 on 11-26 and
  closed 11-30, so no owner's go is owed). Classed, no line: DEC-0251 and DEC-0252 (already on P1's and
  phase 2's lines), DEC-0253 (a process rule, `CLAUDE.md`), ERR-0013 to ERR-0015 (`docs/DATA_ERRATA.md`),
  DEC-0236, #586 and `s202-v4l-test`'s retirement (`BOOT.md` jobs 1 and 2), #625 (weewx 5.6.0, on
  `dev`). Not added: #475 (parked), #514 and #380 (watches), #584 (DEC-0245 is on P1's line). Verified
  current: P0.7, P1.8, P1.9 (closed S219), phases 1, 3, 5, 6, the P0 freeze row and the P0 DB-lock row.

_P0.8 phase 2:_

- [~] **Phase 2 — the image, one release at a time.** v2.0.21 released S169; since then v2.1.0 (S176,
      DEC-0222's first minor: the burst gate and `windGust10`), v2.2.0, v2.3.0, v2.4.0 (S190,
      DEC-0229's time gate) and **v2.5.0 (S215, in prod since 2026-12-02 23:03 ET)**: DEC-0235 (device
      pinning), DEC-0232's starter schema, DEC-0237 (#579), DEC-0240/0244 (starter conf), DEC-0247,
      DEC-0251 (#620) and DEC-0238's librtlsdr v2.0.3 pin; DEC-0242's `influx.py` rode the same
      restart. DEC-0252 (S217) backfilled the stored `windGust10`. `:latest` = `:v2.5.0` since
      2026-12-04 (S217). Left: the first arm64 run against a
      live radio (README says smoke-tested until then). **v2.6.0 (S227, in prod since 2026-12-13):**
      confirm-on-reject (DEC-0249, cap 45) with `[StdQC]` rain 0.6, and weewx 5.6.0 (#625). Each release carries a one-line
      reason for its number; a major needs the owner's explicit yes (DEC-0246). DEC-0242 (`influx.py` `0.20+ws.3`) rides
      the mounted checkout, not the image. **V4L (ops#440):** the NAS stick is a Blog V4L, which the
      image's librtlsdr (osmocom v2.0.2+2) does not support and v2.0.3 does
      (`docs/RTLSDR-V4-AND-PINNING.md`); DEC-0236's NAS run judges a reference receiver and is not
      evidence for that bump. Release history and merged PRs: archive Block 3.

_P3 INTERFACES bullet:_

- [ ] Harden INTERFACES.md as the stable contract; document it well enough for a non-Davis WeeWX or
      CumulusMX producer to satisfy it. **Written S199 (DEC-0233): `docs/INTERFACES.md` is a
      specification** — three surfaces (loop JSON, InfluxDB, and the SQLite archive as §3, which states
      Finding 3's missing correction flag), a §0 rules and meanings table, a row per field with
      InfluxDB's three tiers, one contract version (1.1), one owner; the history moved verbatim to its
      Appendix A. The per-DEC progress list this line carried (DEC-0032, 0053, 0086, 0091, 0093, 0200,
      0202, 0209, 0211, 0220, 0221, 0224, the S146 and S97 corrections, ops#442) is in
      `docs/ROADMAP-ARCHIVE.md` Block 6. **DEC-0232** (S198b) gives the archive a `windGust10` column
      (built; prod migrated and backfilled S210, 11-21 summaries rebuilt S211, `docs/WINDGUST10-MIGRATION.md`). Audited S197
      (`docs/INTERFACES-AUDIT-S197.md`, 16 findings): parts 1 to 4 and 8 done S199, parts 5 to 7 shipped
      as `loopjson` 1.2.0 (next line). What remains is the ops issue below.)

## Block 10 (S242) — Guardrail entry for S231 (replaced by the S242 reconciliation)

_From `docs/ROADMAP.md` at `c177cd4`, verbatim._

- Last full reconciliation: **S231, 2026-12-21** — **on time** (due by S232). Every open or partial
  line was read against DEC-0253 to DEC-0256, `CHANGELOG.md` S223 to S230, `BOOT.md`, the git and
  release tags and the issue states. **Three lines moved:** P0.8 phase 2 (it ended at v2.6.0 and said
  `:latest` = `:v2.5.0`; v2.7.0 is in prod since 12-21, `:latest` = `:v2.6.0` since 12-14, the image
  has had librtlsdr v2.0.3 since v2.5.0 and DEC-0236 passed 12-13); P1's header text (DEC-0245's
  margin also needs a re-measure after DEC-0254); P3's INTERFACES line (its last remainder, ops#488,
  closed 11-30, so it is done). Classed, no line: DEC-0253 (process), DEC-0256 (a runbook, not run
  live end to end), #650 and ops#543 (operations), #673 (a user question). Still open and verified:
  phase 6's acceptance test, both P0 rows, the `influx-v0.20+ws.3` tag (not on origin). #579 is
  left to its own S231 session.

## Block 11 (S254) — Guardrail entry for S242 (replaced by the S254 reconciliation)

_From `docs/ROADMAP.md` at `ac24b78`, verbatim._

- Last full reconciliation: **S242, 2026-12-25** — **on time** (due by S242). Every open or partial
  line was read against DEC-0257 to DEC-0265, `CHANGELOG.md` S232 to S242, `BOOT.md`, the git and
  release tags and the issue states. **Two lines moved:** P1.9 (closed at S219; DEC-0265 changes
  DEC-0229's gate, so its header and its gate bullet now say so) and the plan's rows 4 and 5.
  Classed, no line of their own: DEC-0257 and DEC-0259 (P1's header already carries the bad-wind
  rule), DEC-0258 (shipped in v2.8.0, phase 2's line), DEC-0260 and DEC-0261 (the plan's rows 9 and
  10), DEC-0262 to DEC-0264 (rows 1 to 3). Still open and verified: phase 2's first arm64 run
  against a live radio and phase 6's acceptance test (both wait for the Pi), the bad-wind rule's
  release, the `influx-v0.20+ws.3` tag (not on origin). `BOOT.md` listed #586 as open; it closed
  12-23 and the line is corrected.
