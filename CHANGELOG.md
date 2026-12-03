# Changelog — weewx-rtldavis

Most recent first. Governance-era entries are session-tagged (`[S16]`, `[S17]`, …). Release tags
(`v2.0.1`, `prod-baseline-20260704`, …) are called out inline. Pre-governance history is summarized
under [Pre-S16].

---

## [S215] — 2026-12-02 — v2.5.0 released and in prod; DEC-0242's influx.py live

- **Prod change:** `:v2.5.0` as `:marvin-live` since 11:03:03 PM ET (image `099c1dbe…`, banner `0.20+ws.11`, driver sha `dc49b5f7…`, librtlsdr v2.0.3). It carries DEC-0232's starter schema, DEC-0235, DEC-0237, DEC-0240, DEC-0244, DEC-0247, DEC-0251 and DEC-0238's pin. Start log: `dongle: using 0 of 1` (the v3), `influx` `service version is 0.20+ws.3` with the one `lease_dir` line (DEC-0242), no fatal or traceback; one missed record (23:03). Rollback tag `:v2.4.0-v4l-test-prod-pre-v2.5.0`
- Version bump #627 (driver `ws.11`, URLs, banners); #626 merged first (DEC-0251). `:v2.5.0-amd64` pushed from marvin (= prod); `:v2.5.0` joined with CI's arm64; tags `v2.5.0` and `prod-baseline-20261202`; GitHub release from `docs/RELEASE-NOTES-NEXT.md`, which this closeout deletes. `:latest` stays the owner's move. Opus 5.5, no bare `/model`.

## [S214] — 2026-11-30 — #620: message 9's gust takes the speed correction (DEC-0251, rides v2.5.0); DEC-0232 complete

- DEC-0251 (#620, owner's menu choice): `wind_gust_10` = `round(calc_wind_speed_ec(gust_raw, pkt[2]))`, the form message 1's speed uses; stored raw it read ~1 mph low (dashboard S470). Tests: `tests/test_gust10_ec_620.py` (71 cases red on the pre-fix driver; forcing the angle to 0 fails 22). ERR-0013 records the raw rows from 10-28; backfill decided after the release. `docs/INTERFACES.md`'s `windGust10` row and the v2.5.0 notes updated. No prod change until v2.5.0
- Prod: DEC-0232 step 8, `weewx.sdb.pre-dec0232` deleted (owner's yes, marvin-sudo). 11-29 has 1,440 of 1,440 records, no gap, so heartofgold's planned marvin reboot had not run that day. DEC-0236's run confirmed not started (prod `debug_rtld = 1`); it cannot start retroactively.
- `CLAUDE.md` adopts STANDARD §12 rule 7a (OPS-DEC-0268, ops#498): peer dialog only inside the trio or box stacks, five peer rules. Opus 5.5, no bare `/model`.

## [S213] — 2026-11-26 — DEC-0238's window moves to 11-27 to 12-04; V4L vs v3 compared; a USB fault test written

- DEC-0238's scored window moved to 11-27 00:00 to 12-04 00:00 ET (owner's choice; amendment in `docs/DECISIONS-FULL.md`): bars unchanged, 11-24 to 11-26 reported separately and any fault there must be explained before a PASS. No prod change
- 11-25 met every bar (1,440/1,440 records, 0 gaps, exits, PLL or stalls; mean `rxCheckPercent` 99.93%); 2 time-gate drops. heartofgold's radar alarm install (4:24:50 to 4:24:59 PM ET 11-25) left no gap
- The NAS V4L against prod's v3, 5-minute slots: 98.4% vs 99.8% from 11-15 to 11-20, ~88.7% vs 99.95% since 11-22 (an LNA likely left inline unpowered after the AcuRite listen; owner to check). Losses uncorrelated, so receiver-side
- `docs/RTLSDR-V4-AND-PINNING.md`: a USB fault test for the NAS V4L, exercising v2.0.3's one change on the v3's path (#618, proposed, not run). DEC-0250 retires the RX campaign apparatus to `ARCHIVE/rx-campaign/` (supersedes DEC-0241, #553), keeping the hot-swap; BOOT's V4L line corrected: the antenna move on 11-21, not the LNA. DEC-0238's soak closed early as PASS on 4.4 clean days (owner's call, 11-27, amendment in `docs/DECISIONS-FULL.md`); the V4L back to ~98% after the antenna was raised. No prod change
- Merged: #621 (DEC-0250), #622 (soak PASS), #623 (librtlsdr v2.0.3 pin, rebased from `s212-librtlsdr-pin`, now deleted). S197 drift filed as ops#488 (the dashboard accepted all three items; hyperlocal-forecast tracks usUnits as hlf#724). heartofgold removed the rx unit from marvin (ops#489, 11-27 6:07 PM ET), so `ops/tenant_mounts.py` drops it from `OWN_UNITS`. Opus 5.5, no bare `/model`.
