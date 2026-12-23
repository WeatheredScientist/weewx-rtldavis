# Changelog — weewx-rtldavis

Most recent first. Governance-era entries are session-tagged (`[S16]`, `[S17]`, …). Release tags
(`v2.0.1`, `prod-baseline-20260704`, …) are called out inline. Pre-governance history is summarized
under [Pre-S16].

---

## [S234] — 2026-12-22 — InfluxDB write token replaced. No release

- weewx's InfluxDB write token, pasted into a chat on 09-07, was replaced with `ops/rotate_influx_token.sh --go` (ops#543). weewx has written on the new one since 4:51 PM ET; the old one was turned off at 5:41 PM and is deleted a day later. Two weewx restarts, three archive records missed (16:52, 17:37, 17:38).
- From heartofgold's review (#701): rollback, turn-off and delete act only on a write-only token for the weewx bucket, and the sweep prints what it did not read.
- The first run could not turn the old token off: in prod's `influx` CLI, `auth active` and `auth inactive` send no login. Both now use InfluxDB's API (#702). The test stub had hidden it by letting the CLI succeed.
- #673, a new install: `docs/QUICKSTART.md` now says what a missing `weewx.log` means, and that the simulator's database goes too when the radio arrives.
- `scripts/move_latest.sh` now moves Docker Hub's `:latest`, with the repo fixed inside it. Typing it by hand in zsh created a stray public repo, `weewx-rtldavisatest`, on 12-14 and again on 12-21, after the owner had deleted the first one.
- After marvin's planned power-off (ops#555) weewx came back by itself: started 9:18:48 PM ET, six archive records missed (21:15 to 21:20). Closed #380 (record only).

## [S233] — 2026-12-22 — A rule for bad wind readings (DEC-0259). No prod change

- `docs/DAVIS-PARITY-DESIGN.md` (#693, #694, #696): match a Davis console on conversions, keep our own false-gust check. The owner's 6313 corrects wind speed, close to our table, and recorded a false station gust as real. Injected faults: the gust check stops none up to 30 mph when a wind sample agrees.
- DEC-0259: drop a wind reading only when the station's own stored gust contradicts it; flag a lone spike. Built (`WindHold`), not released: on ten days of saved packets no real reading is dropped and at least 95.6% of false ones are. ERR-0014's correction figure fixed (#695).
- From the #698 review: `influx.py` with `binding = loop` keeps every packet that shares a second, so a late gust is not overwritten; `docs/INTERFACES.md` says when `windSpeed` is null and which record a late gust counts in (#699).

## [S232] — 2026-12-21 — v2.8.0 published

- Promoted to `main` (#691), tags `v2.8.0` and `prod-baseline-20261221b`, GitHub release, Hub `:v2.8.0` joined multi-arch (`9bc4ef14…`), `:latest` moved to it (owner's yes). The release stayed a draft until the Hub tag existed. New installs no longer get v2.4.0: the published `host-setup.sh` names v2.8.0.

## [S232] — 2026-12-21 — v2.8.0 in prod

- `ops/restart_release.sh v2.8.0 --go` at 8:54 PM ET, GREEN on its first run: image `eaaa5e4a…`, driver `0.20+ws.14` (sha `561d0300…`), one archive record missed (20:55). Rollback `:v2.7.0-prod-pre-v2.8.0`. DEC-0257 and DEC-0258 are live.

## [S232] — 2026-12-21 — v2.8.0 release PR

- DEC-0258 built: librtlsdr's `cb transfer status:` line ends the decoder at once and is logged as USB, not RF; each decoder gets its own stderr queue; the Dockerfile checks that the library still holds the string. Tested against a real child process, not a real dongle.
- Bump to v2.8.0, driver `0.20+ws.14`. *Why 2.8.0:* `windGust10` can now be null (DEC-0257); no edit needed for an image-created config. Also carries the arm64 librtlsdr fix (#686). `docs/RELEASE-NOTES-NEXT.md` drafted.
