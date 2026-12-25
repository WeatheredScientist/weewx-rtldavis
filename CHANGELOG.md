# Changelog — weewx-rtldavis

Most recent first. Governance-era entries are session-tagged (`[S16]`, `[S17]`, …). Release tags
(`v2.0.1`, `prod-baseline-20260704`, …) are called out inline. Pre-governance history is summarized
under [Pre-S16].

---

## [S239] — 2026-12-25 — A plan for the next ten sessions (DEC-0262). No prod change

- Reviewed S233 to S238 and what other Davis receiver projects shipped this month. `docs/ROADMAP.md` now opens with the order for S239 to S248: the port comparison's tooling, two reception checks taken from reports on the Python port (weewx-packages#21, #23, #24), v2.9.0 with the bad-wind rule, miss-cause diagnostics after `jbonzey/weewx-rxprobe`, an MQTT output, then the Pi readouts.
- The #514 port comparison now runs right after stage 1 of the Pi test bed, before the 433 MHz stage (owner, 12-25). `docs/PI4-TESTBED-DESIGN.md` §3, §9 and §10 follow.
- S238's last change (#715) had no line here: the README now says correctly which receivers Davis sells.

## [S238] — 2026-12-25 — A Heltec radio board joins the test bed plan (DEC-0261). No prod change

- Read Universal Weather Node, firmware that receives a Davis ISS on a $30 Heltec V4 board and feeds WeeWX. It refills gaps after a WeeWX outage; ours keeps every wind packet, the station's stored gust and the checks on bad readings. From its code, documents and user reports, not a run.
- `docs/PI4-TESTBED-DESIGN.md` §11 sets a side-by-side test and its pass marks before a board is bought: our extensions on its WeeWX driver after stage 1, and its reception against our stick and decoder during the #514 port comparison. The stack stays a stick on a Pi or other low-cost, always-on computer; the board could only replace the stick.

## [S237] — 2026-12-24 — The bad-wind rule passed on a windier night (DEC-0259). No release

- Replayed 27,724 new packets with gusts to 26 mph raw through the driver: no real reading dropped, all 27 held readings confirmed by the station within 98 s, every published value the same as the old driver's (`docs/DAVIS-PARITY-DESIGN.md` §3.3). Real wind above 26 mph is still untested, so the 20 m/s step limit stays.
- Sessions now commit, and merge their own green PRs into `dev`, without asking; every push, promotion, release and deploy still asks (owner, 2026-12-23, ops#570). `CLAUDE.md`, `AGENTS.md`, `docs/CONVENTIONS.md` and `CONSTANTS.md` agree.
- `ops/marvin-maintenance.md`: when marvin may go down from weewx's side, for how long, and how to check weewx is back (ops#570).
