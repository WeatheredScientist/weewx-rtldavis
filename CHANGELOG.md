# Changelog — weewx-rtldavis

Most recent first. Governance-era entries are session-tagged (`[S16]`, `[S17]`, …). Release tags
(`v2.0.1`, `prod-baseline-20260704`, …) are called out inline. Pre-governance history is summarized
under [Pre-S16].

---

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

## [S253] — 2026-12-26 — The live check DEC-0264 still owes (#737). Prod: packet logging on for one day

- `ops/rxcheck_check.py` finds the packets each archive record really missed and compares them with the driver's own figure. On the v2.8.0 logs it reproduces DEC-0264's table.
- Packet logging in prod is on since 12-26 1:58 PM ET (one restart, one record lost, 1:59 PM). Readout after 12-27 2:00 PM ET, then off.
