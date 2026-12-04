# Changelog — weewx-rtldavis

Most recent first. Governance-era entries are session-tagged (`[S16]`, `[S17]`, …). Release tags
(`v2.0.1`, `prod-baseline-20260704`, …) are called out inline. Pre-governance history is summarized
under [Pre-S16].

---

## [S217] — 2026-12-04 — ERR-0014: the 12-03 bad gust sample nulled in the archive and InfluxDB

- **Prod data change (owner's request):** one ~28 mph ISS-side sample at 2026-12-03 08:37 ET (calm) nulled with its wind means and derived fields, and `windGust10` 08:39 to 08:46 nulled; `rebuild-daily` for 12-03; InfluxDB points rewritten with `windGust_qc`/`windSpeed_qc`/`windGust10_qc`. By `ops/err0014_correct.py` (marvinctl exec only, guarded, re-runnable, backup + before-CSV on the box). Day max now 9 mph. Dashboard guard for `windGust10` filed as dash#1488; its `eh_rollup` 12-03 row still reads 28.

## [S216] — 2026-12-04 — DEC-0236's frame-level A/B run started; owner steps batched into one script

- **Prod change:** the live config's `debug_rtld` 1 → 2 plus the `[[[user.rtldavis]]]` DEBUG logger, edited in place by `ops/dec0236_logging.py prod-on` (marvin-sudo, owner's in-chat yes); restart 00:49:53 ET; ` data:` frames logging. Image unchanged (`v2.5.0`).
- **NAS:** `weewx-v4lab` (V4L, `:v2.4.0-v4l-test`, gain 372, 60 s) started 00:46:26 ET by `ops/dec0236_nas_start.sh` (#632: one owner command, one password); `weewx-v4ltest` killed, kept. Burn-in to 12-05 00:46; scored window 12-06 00:00 to 12-13 00:00 ET (a day later than planned, since the start slipped past midnight). At gain 372 the V4L caught ~18% of frames vs prod's ~92%; DEC-0236 amended (owner's menu choice): `ops/dec0236_gain_sweep.sh` picks the NAS gain by a pre-registered sweep in the burn-in and restarts at the winner; the window holds. The sweep ran 01:46 to 03:19 ET (#634 first fixed its detach, which had died silently): medians 60/0/0/15/36 scored frames for gains 0/207/297/372/445, so automatic gain won; `weewx-v4lab` restarted at it 03:19:14 ET and logs 16–18 frames a minute vs prod's 21–22.
- Merged: #631 (`ops/dec0236_logging.py`, a line-level config editor with byte-exact revert, 10 tests); the editor's `nas` mode now takes a gain, and the sweep's scoring and pick are tested from the shipped awk (13 more tests), #632. Filed ops#500 at the owner's request: owner-run privileged steps go in one script with one credential, never a string of per-step `ssh`/`sudo` lines. Opus 5.5, no bare `/model`.

## [S215] — 2026-12-02 — v2.5.0 released and in prod; DEC-0242's influx.py live

- **Prod change:** `:v2.5.0` as `:marvin-live` since 11:03:03 PM ET (image `099c1dbe…`, banner `0.20+ws.11`, driver sha `dc49b5f7…`, librtlsdr v2.0.3). It carries DEC-0232's starter schema, DEC-0235, DEC-0237, DEC-0240, DEC-0244, DEC-0247, DEC-0251 and DEC-0238's pin. Start log: `dongle: using 0 of 1` (the v3), `influx` `service version is 0.20+ws.3` with the one `lease_dir` line (DEC-0242), no fatal or traceback; one missed record (23:03). Rollback tag `:v2.4.0-v4l-test-prod-pre-v2.5.0`
- Version bump #627 (driver `ws.11`, URLs, banners); #626 merged first (DEC-0251). `:v2.5.0-amd64` pushed from marvin (= prod); `:v2.5.0` joined with CI's arm64; tags `v2.5.0` and `prod-baseline-20261202`; GitHub release from `docs/RELEASE-NOTES-NEXT.md`, which this closeout deletes. `:latest` stays the owner's move. Opus 5.5, no bare `/model`.

## [S214] — 2026-11-30 — #620: message 9's gust takes the speed correction (DEC-0251, rides v2.5.0); DEC-0232 complete

- DEC-0251 (#620, owner's menu choice): `wind_gust_10` = `round(calc_wind_speed_ec(gust_raw, pkt[2]))`, the form message 1's speed uses; stored raw it read ~1 mph low (dashboard S470). Tests: `tests/test_gust10_ec_620.py` (71 cases red on the pre-fix driver; forcing the angle to 0 fails 22). ERR-0013 records the raw rows from 10-28; backfill decided after the release. `docs/INTERFACES.md`'s `windGust10` row and the v2.5.0 notes updated. No prod change until v2.5.0
- Prod: DEC-0232 step 8, `weewx.sdb.pre-dec0232` deleted (owner's yes, marvin-sudo). 11-29 has 1,440 of 1,440 records, no gap, so heartofgold's planned marvin reboot had not run that day. DEC-0236's run confirmed not started (prod `debug_rtld = 1`); it cannot start retroactively.
- `CLAUDE.md` adopts STANDARD §12 rule 7a (OPS-DEC-0268, ops#498): peer dialog only inside the trio or box stacks, five peer rules. Opus 5.5, no bare `/model`.
