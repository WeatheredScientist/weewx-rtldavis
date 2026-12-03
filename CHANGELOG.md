# Changelog — weewx-rtldavis

Most recent first. Governance-era entries are session-tagged (`[S16]`, `[S17]`, …). Release tags
(`v2.0.1`, `prod-baseline-20260704`, …) are called out inline. Pre-governance history is summarized
under [Pre-S16].

---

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

## [S212] — 2026-11-25 — ROADMAP full reconciliation (on time); partial read of the first soak day

- `docs/ROADMAP.md` read line by line against DEC-0230 to DEC-0248: seven lines moved, the S202 and S210c entries moved verbatim to `docs/ROADMAP-ARCHIVE.md` Block 7, next check S222. No code, no prod change.
- DEC-0238's soak: 11-25 to 7:57 AM ET meets every bar (478 records, 0 gaps, exits, PLL or stalls; mean `rxCheckPercent` 99.96%), as does 11-24 (unscored, 1,440 records). Reported, not scored: 7 time-gate drops in the 48 h after the swap against 8 in the 18.6 days before it, with CRC failures per minute unchanged (about 254); none followed by a gap, cause unknown.
- Next-image prep on held branch `s212-librtlsdr-pin` (`1cba5bc`, pushed, no PR until DEC-0238's PASS): librtlsdr v2.0.3 pinned and asserted, `docs/RELEASE-NOTES-NEXT.md` (v2.5.0 draft and release-day checklist), `doctor`'s V4L caveat dropped, DEC-0237's missing QUICKSTART row. The base stage builds on arm64 and a wrong sha256 stops it; amd64 and the full image wait for CI. S209 rolled to the archive.
