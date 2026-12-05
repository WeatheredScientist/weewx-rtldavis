# Changelog — weewx-rtldavis

Most recent first. Governance-era entries are session-tagged (`[S16]`, `[S17]`, …). Release tags
(`v2.0.1`, `prod-baseline-20260704`, …) are called out inline. Pre-governance history is summarized
under [Pre-S16].

---

## [S219] — 2026-12-04 — P1.9 closed: DEC-0229's time gate held over its 30-day re-run

- DEC-0229's 30-day re-run, 11-04 18:36 to 12-04 18:36 ET, by `ops/garbage_gap_corr.py` over `marvinctl grep` extracts (read-only; neither DEC-0236 receiver touched): outside the five restarts and deploys, 1 archive gap and 3 records missing, against S188's 16 and 50; no silent gap, against 4. The gate dropped 19 off-schedule frames, none followed by a gap, and passed 1 (11-20, 83.6 mph, the known miss): 5% against the 7% a 100 ms window admits. The post-soak burst of drops subsided to the base rate (0.4 a day) by 11-25. ROADMAP P1.9 step 4 and P1.9 closed. No prod change. S216 rolled to the archive.

## [S218] — 2026-12-04 — DEC-0249 confirm-on-reject merged to `dev` (rain catch-up, cap 45)

- DEC-0249, built S212 on held `claude/c3-rain-confirm-a9f413` (`454f638`), carried onto current `dev`: a rain-counter jump rejected for size is booked in full, up to 45 tips, when the next reading continues from it and the elapsed time allows it; one INFO line per catch-up; the rejection email now sends the reader to `weewx.log` first; `weewx.conf.example`'s `[StdQC]` rain 0.3 to 0.6 in. Positive control rerun: 23 of the 39 new tests fail on `dev`'s old driver, all pass on the new one. Ships in its own minor image after DEC-0236's window (12-13); prod's live `[StdQC]` edit is owner-run at rollout (`docs/RAIN-CAP-DESIGN.md` §7). No prod change. S215 rolled to the archive.

## [S217] — 2026-12-04 — DEC-0252: `windGust10` backfilled (ERR-0013); ERR-0014: the 12-03 bad gust sample nulled; owner steps done

- **Prod data change (owner's go): DEC-0252 / ERR-0013** applied 12:03 PM ET by `ops/err0013_gust10_backfill.py` (#637; snapshot first, InfluxDB then archive, idempotent, `--revert`): 10,669 of 33,788 `windGust10` rows changed in the archive and InfluxDB (+1 on 10,286, +2 on 382, +3 on 1), `archive_day_windGust10` rebuilt for 36 days, both stores read back; the eight cells ERR-0014 nulled stay NULL. Fifth apply passed; four earlier attempts moved nothing. Backups under `weewx-data/corrections/err0013/`.
- **Owner steps (#636, `ops/owner_lease_dir_and_latest.sh`, one command):** Docker Hub `:latest` now = `:v2.5.0` (`5b884cfa…`); `lease_dir` deleted from the live `weewx.conf` and the rx-baseline copy (backups in `conf-archive/`, stamp `20261204-095920`), live at the next restart.
- Merged: #636, #637, #638 (ERR-0014), #639 (`docs/UPSTREAM-THREADS.md` refresh). Verdicts held for the owner: #625 (weewx 5.6.0) merge to `dev`, prod after 12-13; #536's 30-day rerun cut garbage-then-gap events from 13 of 16 to 1 of 4, so it can close. Dashboard: dash#1488 / PR #1490 (DEC-0474) guards the 10-minute gust line; dash#1487 is its duplicate.
- **ERR-0014, prod data change (owner's request):** one ~28 mph ISS-side sample at 2026-12-03 08:37 ET (calm) nulled with its wind means and derived fields, and `windGust10` 08:39 to 08:46 nulled; `rebuild-daily` for 12-03; InfluxDB points rewritten with `windGust_qc`/`windSpeed_qc`/`windGust10_qc`. By `ops/err0014_correct.py` (marvinctl exec only, guarded, re-runnable, backup + before-CSV on the box). Day max now 9 mph. Dashboard guard for `windGust10` filed as dash#1488; its `eh_rollup` 12-03 row still reads 28.
