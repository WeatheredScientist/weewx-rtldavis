# Changelog — weewx-rtldavis

Most recent first. Governance-era entries are session-tagged (`[S16]`, `[S17]`, …). Release tags
(`v2.0.1`, `prod-baseline-20260704`, …) are called out inline. Pre-governance history is summarized
under [Pre-S16].

---

## [S220] — 2026-12-05 — Cross-repo answers; `s202-v4l-test`'s end condition set

- ops#440: answered heartofgold S138, prod-off and its restart move to 12-14, so the UPS plug-pull on marvin stays 12-13 (HoG recorded it in `RB-post-soak` `99f466a`). dash#1488: after the 12-05 00:15 ET nightly run, 12-03's `eh_rollup` `daily` `windGust_mph` max reads 9 (maxtime 12:36 PM ET), healed with no replay. BOOT now says when `s202-v4l-test` becomes a tag. HoG's marvin reboot (12-05, 2:06 PM ET, cleared by weewx) cost 4 archive records (14:07 to 14:10); prod verified back on `099c1dbe…`, every minute recorded since 14:11. No weewx prod change. S217 rolled to the archive.

## [S219] — 2026-12-04 — P1.9 closed: DEC-0229's time gate held over its 30-day re-run

- DEC-0229's 30-day re-run, 11-04 18:36 to 12-04 18:36 ET, by `ops/garbage_gap_corr.py` over `marvinctl grep` extracts (read-only; neither DEC-0236 receiver touched): outside the five restarts and deploys, 1 archive gap and 3 records missing, against S188's 16 and 50; no silent gap, against 4. The gate dropped 19 off-schedule frames, none followed by a gap, and passed 1 (11-20, 83.6 mph, the known miss): 5% against the 7% a 100 ms window admits. The post-soak burst of drops subsided to the base rate (0.4 a day) by 11-25. ROADMAP P1.9 step 4 and P1.9 closed. No prod change. S216 rolled to the archive.

## [S218] — 2026-12-04 — DEC-0249 confirm-on-reject merged to `dev` (rain catch-up, cap 45)

- DEC-0249, built S212 on held `claude/c3-rain-confirm-a9f413` (`454f638`), carried onto current `dev`: a rain-counter jump rejected for size is booked in full, up to 45 tips, when the next reading continues from it and the elapsed time allows it; one INFO line per catch-up; the rejection email now sends the reader to `weewx.log` first; `weewx.conf.example`'s `[StdQC]` rain 0.3 to 0.6 in. Positive control rerun: 23 of the 39 new tests fail on `dev`'s old driver, all pass on the new one. Ships in its own minor image after DEC-0236's window (12-13); prod's live `[StdQC]` edit is owner-run at rollout (`docs/RAIN-CAP-DESIGN.md` §7). No prod change. S215 rolled to the archive.
