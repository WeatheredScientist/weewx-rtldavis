# Changelog — weewx-rtldavis

Most recent first. Governance-era entries are session-tagged (`[S16]`, `[S17]`, …). Release tags
(`v2.0.1`, `prod-baseline-20260704`, …) are called out inline. Pre-governance history is summarized
under [Pre-S16].

---

## [S218] — 2026-12-04 — DEC-0249 confirm-on-reject merged to `dev` (rain catch-up, cap 45)

- DEC-0249, built S212 on held `claude/c3-rain-confirm-a9f413` (`454f638`), carried onto current `dev`: a rain-counter jump rejected for size is booked in full, up to 45 tips, when the next reading continues from it and the elapsed time allows it; one INFO line per catch-up; the rejection email now sends the reader to `weewx.log` first; `weewx.conf.example`'s `[StdQC]` rain 0.3 to 0.6 in. Positive control rerun: 23 of the 39 new tests fail on `dev`'s old driver, all pass on the new one. Ships in its own minor image after DEC-0236's window (12-13); prod's live `[StdQC]` edit is owner-run at rollout (`docs/RAIN-CAP-DESIGN.md` §7). No prod change. S215 rolled to the archive.

## [S217] — 2026-12-04 — DEC-0252: `windGust10` backfilled (ERR-0013); ERR-0014: the 12-03 bad gust sample nulled; owner steps done

- **Prod data change (owner's go): DEC-0252 / ERR-0013** applied 12:03 PM ET by `ops/err0013_gust10_backfill.py` (#637; snapshot first, InfluxDB then archive, idempotent, `--revert`): 10,669 of 33,788 `windGust10` rows changed in the archive and InfluxDB (+1 on 10,286, +2 on 382, +3 on 1), `archive_day_windGust10` rebuilt for 36 days, both stores read back; the eight cells ERR-0014 nulled stay NULL. Fifth apply passed; four earlier attempts moved nothing. Backups under `weewx-data/corrections/err0013/`.
- **Owner steps (#636, `ops/owner_lease_dir_and_latest.sh`, one command):** Docker Hub `:latest` now = `:v2.5.0` (`5b884cfa…`); `lease_dir` deleted from the live `weewx.conf` and the rx-baseline copy (backups in `conf-archive/`, stamp `20261204-095920`), live at the next restart.
- Merged: #636, #637, #638 (ERR-0014), #639 (`docs/UPSTREAM-THREADS.md` refresh). Verdicts held for the owner: #625 (weewx 5.6.0) merge to `dev`, prod after 12-13; #536's 30-day rerun cut garbage-then-gap events from 13 of 16 to 1 of 4, so it can close. Dashboard: dash#1488 / PR #1490 (DEC-0474) guards the 10-minute gust line; dash#1487 is its duplicate.
- **ERR-0014, prod data change (owner's request):** one ~28 mph ISS-side sample at 2026-12-03 08:37 ET (calm) nulled with its wind means and derived fields, and `windGust10` 08:39 to 08:46 nulled; `rebuild-daily` for 12-03; InfluxDB points rewritten with `windGust_qc`/`windSpeed_qc`/`windGust10_qc`. By `ops/err0014_correct.py` (marvinctl exec only, guarded, re-runnable, backup + before-CSV on the box). Day max now 9 mph. Dashboard guard for `windGust10` filed as dash#1488; its `eh_rollup` 12-03 row still reads 28.

## [S216] — 2026-12-04 — DEC-0236's frame-level A/B run started; owner steps batched into one script

- **Prod change:** the live config's `debug_rtld` 1 → 2 plus the `[[[user.rtldavis]]]` DEBUG logger, edited in place by `ops/dec0236_logging.py prod-on` (marvin-sudo, owner's in-chat yes); restart 00:49:53 ET; ` data:` frames logging. Image unchanged (`v2.5.0`).
- **NAS:** `weewx-v4lab` (V4L, `:v2.4.0-v4l-test`, gain 372, 60 s) started 00:46:26 ET by `ops/dec0236_nas_start.sh` (#632: one owner command, one password); `weewx-v4ltest` killed, kept. Burn-in to 12-05 00:46; scored window 12-06 00:00 to 12-13 00:00 ET (a day later than planned, since the start slipped past midnight). At gain 372 the V4L caught ~18% of frames vs prod's ~92%; DEC-0236 amended (owner's menu choice): `ops/dec0236_gain_sweep.sh` picks the NAS gain by a pre-registered sweep in the burn-in and restarts at the winner; the window holds. The sweep ran 01:46 to 03:19 ET (#634 first fixed its detach, which had died silently): medians 60/0/0/15/36 scored frames for gains 0/207/297/372/445, so automatic gain won; `weewx-v4lab` restarted at it 03:19:14 ET and logs 16–18 frames a minute vs prod's 21–22.
- Merged: #631 (`ops/dec0236_logging.py`, a line-level config editor with byte-exact revert, 10 tests); the editor's `nas` mode now takes a gain, and the sweep's scoring and pick are tested from the shipped awk (13 more tests), #632. Filed ops#500 at the owner's request: owner-run privileged steps go in one script with one credential, never a string of per-step `ssh`/`sudo` lines. Opus 5.5, no bare `/model`.
