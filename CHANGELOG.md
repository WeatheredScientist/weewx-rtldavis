# Changelog — weewx-rtldavis

Most recent first. Governance-era entries are session-tagged (`[S16]`, `[S17]`, …). Release tags
(`v2.0.1`, `prod-baseline-20260704`, …) are called out inline. Pre-governance history is summarized
under [Pre-S16].

---

## [S244] — 2026-12-25 — The Heltec board is a second way in (DEC-0266). No code or prod change

- DEC-0266 changes DEC-0261's framing: our offer is everything after the receiver, and the board is supported once its WeeWX half passes. The radio comparison still runs, with its pass marks unchanged, and decides only whether the board is still called experimental.
- The board's WeeWX half no longer waits for the Pi's stage 1. Our two extensions also run against a simulated board, without waiting for a real one.
- The plan is reordered (`docs/ROADMAP.md`): the portable checks (#475) join it, because no wind check was found in the board's firmware (read at 4.1.17, not run).

## [S243] — 2026-12-25 — v2.9.0 published

- Promoted to `main` (#722), tags `v2.9.0` and `prod-baseline-20261225`, GitHub release, Hub `:v2.9.0` joined multi-arch (`16ac3c1e…`), `:latest` moved to it (owner's yes). The release stayed a draft until the Hub tag existed.
- The InfluxDB uploader extension is released as `influx-v0.20+ws.4`; its last release was `ws.2`. The install line in `extensions/influx/README.md` names it.
- The stray Docker Hub repo `weewx-rtldavisatest` is still gone.

## [S243] — 2026-12-25 — v2.9.0 in prod

- `ops/restart_release.sh v2.9.0 --go` at 12:15 PM ET, GREEN on its first run: image `d25a20a2…`, driver `0.20+ws.15` (sha `e5abfd6c…`), `influx.py` `0.20+ws.4`. Two archive records missed (12:16, 12:17). DEC-0265's build guard passed. Rollback `:v2.8.0-prod-pre-v2.9.0`.

## [S243] — 2026-12-25 — v2.9.0 release PR

- Bump to v2.9.0, driver `0.20+ws.15`, `influx.py` `0.20+ws.4`. *Why 2.9.0:* a minor release; a loop packet's wind can now be empty while a sharp rise is checked (DEC-0259), and `rxCheckPercent` counts each miss in its own record (DEC-0264). No edit needed for an existing config. Also carries DEC-0265's decoder patch. `docs/RELEASE-NOTES-NEXT.md` is the draft.
- README's version table named the loop writer as 1.1.0; it is 1.2.0.

## [S242] — 2026-12-25 — The time gate follows a schedule that moved (DEC-0265). No prod change

- Read 31 days of the time gate's drops. 13 were lone noise frames, correctly dropped. One episode was not: on 2026-12-06, 6:11 to 6:28 AM ET, the prod host's clock moved by up to 0.9 s, the gate dropped 51 real frames in a row, the decoder re-synced twice and dropped 27 more. Prod accepted 212 of 427 frames in those 20 minutes; the V4L on the NAS decoded 414.
- A sixth decoder patch, `patch/rtldavis-reanchor.patch`: the schedule is kept on a monotonic clock, and a second off-schedule frame 1 to 3 whole periods after the first is accepted and re-anchors the schedule. The two-frame rule is jbonzey's, from the Python port (weewx-packages#21). Replayed on the 12-06 time stamps: 1 and 2 frames lost, not 51 and 27. A lone noise frame is still dropped.
- The driver logs `Go time gate moved the schedule:` for Go's new `reanchor packet:` line. `-maxmissed` and `-tolerance` are unchanged.
- The roadmap's full check, due this session, is done: two lines moved (`docs/ROADMAP.md`). Next check S252.
- 9 tests in `tests/test_reanchor_patch.py`, 11 Go tests, 1 driver test. In prod with the next release.

## [S241] — 2026-12-25 — Reception is counted in the record it belongs to (DEC-0264). No prod change

- Measured two reports from the Python port's users on our own packet log of 12-23/24 (27,724 frames, 19 missed slots). weewx-packages#23 applies: the driver read its counters at the archive event, about 16 s after the record's end, so 4 of 1,298 records showed a miss they did not have and 4 hid one. The totals were right.
- `rtldavis.py` now cuts the count at the record's own `dateTime`. Replaying the same frames through the change leaves no misfiled miss. A minute with no packet still writes no value. In prod with the next release.
- weewx-packages#24 does not apply: with packet logging on or off, the median is 14 dropped packets a day here (8 days on, 21 off). Our Go decoder hops in its own process. #22 was fixed here by #317.
- The #514 comparison keeps the port's frame log on, in a local file, and its results post will say that this may cost the port frames (`docs/PI4-TESTBED-DESIGN.md` §5).
- 16 tests in `tests/test_rxcheck_record_edge.py`.
