# Changelog — weewx-rtldavis

Most recent first. Governance-era entries are session-tagged (`[S16]`, `[S17]`, …). Release tags
(`v2.0.1`, `prod-baseline-20260704`, …) are called out inline. Pre-governance history is summarized
under [Pre-S16].

---

## [S254] — 2026-12-26 — The records a restart loses: design (DEC-0276). No code or prod change

- 31 days of prod logs: 18 restarts lost 75 one-minute records. A new decoder waits up to 143 s for the station, WeeWX drops its unfinished minute, and rain in the gap is never counted.
- The station's last frame predicts its channel without an error for at least two hours, so the decoder does not have to wait. Modeled: 15 records lost in ordinary restarts become 0.
- Found: WeeWX in our container ignores a stop signal and starts a new decoder. `tini` in the next image.
- The roadmap check, two sessions late: three lines moved, one added.

## [S253] — 2026-12-26 — The live check DEC-0264 still owes (#737). Prod: packet logging on for one day

- `ops/rxcheck_check.py` finds the packets each archive record really missed and compares them with the driver's own figure. On the v2.8.0 logs it reproduces DEC-0264's table.
- Packet logging in prod is on since 12-26 1:58 PM ET (one restart, one record lost, 1:59 PM). Readout after 12-27 2:00 PM ET, then off.

## [S252] — 2026-12-26 — What outside users of the repo see, cleaned up (#735). No behavior or prod change

- The driver's example config in `rtldavis.py` matches `weewx.conf.example`.
- The monitor's emails and log lines carry no internal IDs, and a test keeps it so. The monitor on marvin picks up the new text at its next restart.
- Issue templates added. `SECURITY.md` no longer says the documented setup runs `--privileged`. The pre-commit mypy is 2.3.0, as in CI.
