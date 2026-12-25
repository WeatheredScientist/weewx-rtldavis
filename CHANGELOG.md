# Changelog — weewx-rtldavis

Most recent first. Governance-era entries are session-tagged (`[S16]`, `[S17]`, …). Release tags
(`v2.0.1`, `prod-baseline-20260704`, …) are called out inline. Pre-governance history is summarized
under [Pre-S16].

---

## [S241] — 2026-12-25 — Reception is counted in the record it belongs to (DEC-0264). No prod change

- Measured two reports from the Python port's users on our own packet log of 12-23/24 (27,724 frames, 19 missed slots). weewx-packages#23 applies: the driver read its counters at the archive event, about 16 s after the record's end, so 4 of 1,298 records showed a miss they did not have and 4 hid one. The totals were right.
- `rtldavis.py` now cuts the count at the record's own `dateTime`. Replaying the same frames through the change leaves no misfiled miss. A minute with no packet still writes no value. In prod with the next release.
- weewx-packages#24 does not apply: with packet logging on or off, the median is 14 dropped packets a day here (8 days on, 21 off). Our Go decoder hops in its own process. #22 was fixed here by #317.
- The #514 comparison keeps the port's frame log on, in a local file, and its results post will say that this may cost the port frames (`docs/PI4-TESTBED-DESIGN.md` §5).
- 16 tests in `tests/test_rxcheck_record_edge.py`.

## [S240] — 2026-12-25 — The port comparison's tooling (DEC-0263). No prod change

- `ops/ab_adapt.py` reads the Python port's log and the Heltec board's saved packet lines into the frames `ops/ab_frames.py` pairs. `ops/ab_compare.py` is the readout for both comparisons: the per-day table, the bars of `docs/PI4-TESTBED-DESIGN.md` §5 and §11, and both verdicts.
- `ops/pi_arm_swap.py` and its timer swap the Pi between our Go decoder and the port at midnight ET, stopping one before starting the other. `ops/heltec_capture.py` and its timer save the board's lines every 15 minutes.
- The board's firmware moved its packet log to `/api/rf/trace` on 12-24; the capture tries that and the old address. The adapter checks every accepted frame's CRC, so a changed byte order stops the readout.
- 48 tests. The formats are from the two projects' sources, not from a run: the first real log is the test.

## [S239] — 2026-12-25 — A plan for the next ten sessions (DEC-0262). No prod change

- Reviewed S233 to S238 and what other Davis receiver projects shipped this month. `docs/ROADMAP.md` now opens with the order for S239 to S248: the port comparison's tooling, two reception checks taken from reports on the Python port (weewx-packages#21, #23, #24), v2.9.0 with the bad-wind rule, miss-cause diagnostics after `jbonzey/weewx-rxprobe`, an MQTT output, then the Pi readouts.
- The #514 port comparison now runs right after stage 1 of the Pi test bed, before the 433 MHz stage (owner, 12-25). `docs/PI4-TESTBED-DESIGN.md` §3, §9 and §10 follow.
- S238's last change (#715) had no line here: the README now says correctly which receivers Davis sells.
