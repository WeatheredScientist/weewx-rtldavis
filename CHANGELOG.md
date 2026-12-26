# Changelog — weewx-rtldavis

Most recent first. Governance-era entries are session-tagged (`[S16]`, `[S17]`, …). Release tags
(`v2.0.1`, `prod-baseline-20260704`, …) are called out inline. Pre-governance history is summarized
under [Pre-S16].

---

## [S245] — 2026-12-25 — Why a packet is missed: design (DEC-0267), and a hole in the time gate (DEC-0268). No code or prod change

- `docs/MISS-CAUSE-DESIGN.md`: the decoder will measure signal power at each miss and the driver will name the cause. Accepted, not built. Idea from jbonzey's weewx-rxprobe.
- Measured on nine logged days: 124 misses, 70 of them on channels 38 and 40. No channel is weak, and the V4L missed 92 of prod's 105 at the same moment.
- A noise frame up to 100 ms after a real one passes the time gate and costs 3 to 4 minutes. Reproduced on the real decoder with a stand-in dongle; the fix is DEC-0268, accepted, not built.
- Corrected: a 150 s stall is not a deaf receiver (DEC-0081), and the 10-22 outage was marvin down, not RF.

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
