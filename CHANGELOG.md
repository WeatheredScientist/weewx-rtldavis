# Changelog — weewx-rtldavis

Most recent first. Governance-era entries are session-tagged (`[S16]`, `[S17]`, …). Release tags
(`v2.0.1`, `prod-baseline-20260704`, …) are called out inline. Pre-governance history is summarized
under [Pre-S16].

---

## [S256] — 2026-12-28 — `:latest` is v2.10.0

- Moved with `scripts/move_latest.sh v2.10.0 --apply` (`276cb350…`, amd64 and arm64) after prod's first night: from 2:28 PM ET 12-27 to 8:41 AM ET 12-28, 1,094 records, none missing or doubled, no driver error or warning, no unplanned restart.
- The miss log named all 14 misses of that night (about 0.06% of packets): 13 "overlap", 1 "garbled". Too few to judge DEC-0267; its week is read from 01-03.

## [S256] — 2026-12-27 — v2.10.0 published

- PR 744 promoted `dev` to `main` (`f992459`). Tags `prod-baseline-20261227` and `v2.10.0`, the GitHub release, and Docker Hub `:v2.10.0` = `276cb350…` (amd64 = prod's image, arm64 from CI). Extension releases `influx-v0.20+ws.5` and `loopjson-v1.2.1`.
- `:latest` stays on v2.9.0 until prod's first night on v2.10.0 is checked (owner's choice).

## [S256] — 2026-12-27 — v2.10.0 in prod

- `ops/restart_release.sh v2.10.0 --go` at 2:27 PM ET, GREEN on its first run: image `c93379e3…`, driver `0.20+ws.16` (sha `d213380d…`), `influx.py` `0.20+ws.5`, `loop_json_writer.py` 1.2.1, monitor restarted. One archive record missed (2:27 PM), as expected: v2.9.0 left no frame file. Rollback `:v2.9.0-prod-pre-v2.10.0`.
- **The first of three judged restarts passed** (2:50 PM ET, packet logging turned off; DEC-0276, `docs/RESTART-REFILL-DESIGN.md` §10): first packet 1.8 s after the decoder's start (mark 10 s) and 1.8 ms off the resumed schedule, no record missing or doubled, 19 packets replayed. No rain fell, so the rain mark is hardly tested.
- DEC-0264's live check on v2.9.0 passed: 1,445 records in 24 hours, none showed or hid a miss that was not its own.

## [S256] — 2026-12-27 — v2.10.0 prepared (DEC-0278). No prod change

- Bump to v2.10.0, driver `0.20+ws.16`, `influx.py` `0.20+ws.5`, `loop_json_writer.py` 1.2.1. *Why 2.10.0:* a minor release; a restart keeps minutes and rain it used to lose, and there is one new setting, `frame_log`. No edit needed for an existing config. `docs/RELEASE-NOTES-NEXT.md` is the draft, with the release-day order, the prod bars and the rollback.
- Fixed before release: going back to an older image and forward again within the hour counted the same rain twice.
- `ops/restart_release.sh` works while packet logging is on (it would have reported RED), and checks that the two mounted files start in their new versions.
- A restart test that failed when it ran within half a millisecond is fixed, and `docs/RESTART-REFILL-DESIGN.md` §10 says how each prod mark is read. Both come from PR 741, a second session's draft of the same release.
- The image build tries its two source downloads again for about a minute. GitHub answered 503 four times on 12-27, and each one failed a build.
- The decoder's CPU on v2.9.0, for DEC-0267's mark: 1.63% of one core over 20 hours.

## [S255] — 2026-12-27 — A restart keeps its records: DEC-0276 built (DEC-0277). For the next release; no prod change

- The driver keeps the last ten minutes of raw frames in a file (`[Rtldavis] frame_log`, on by default). After a restart WeeWX gets the ones it had not archived, and rain in a gap of up to an hour is counted.
- An eighth decoder patch: a new decoder starts on the station's schedule instead of waiting up to 153 s for it.
- `tini` is process 1 in the image, so a stop signal ends the container. `scripts/stop_image.sh` proves it in CI.
- Real WeeWX 5.0.0 and 5.6.0, killed 18 times in 51 minutes: no record missing or doubled. 479 cuts of 8 logged days: the same records and the same rain.
- The driver loads on WeeWX 5.0.0 again; it had not since `windGust10` got its archive column.
- Not tested: anything on the real stick.

## [S254] — 2026-12-26 — The records a restart loses: design (DEC-0276). No code or prod change

- 31 days of prod logs: 18 restarts lost 75 one-minute records. A new decoder waits up to 143 s for the station, WeeWX drops its unfinished minute, and rain in the gap is never counted.
- The station's last frame predicts its channel without an error for at least two hours, so the decoder does not have to wait. Modeled: 15 records lost in ordinary restarts become 0.
- Found: WeeWX in our container ignores a stop signal and starts a new decoder. `tini` in the next image.
- The roadmap check, two sessions late: three lines moved, one added.
