# Changelog — weewx-rtldavis

Most recent first. Governance-era entries are session-tagged (`[S16]`, `[S17]`, …). Release tags
(`v2.0.1`, `prod-baseline-20260704`, …) are called out inline. Pre-governance history is summarized
under [Pre-S16].

---

## [S238] — 2026-12-25 — A Heltec radio board joins the test bed plan (DEC-0261). No prod change

- Read Universal Weather Node, firmware that receives a Davis ISS on a $30 Heltec V4 board and feeds WeeWX. It refills gaps after a WeeWX outage; ours keeps every wind packet, the station's stored gust and the checks on bad readings. From its code, documents and user reports, not a run.
- `docs/PI4-TESTBED-DESIGN.md` §11 sets a side-by-side test and its pass marks before a board is bought: our extensions on its WeeWX driver after stage 1, and its reception against our stick and decoder during the #514 port comparison. The stack stays a stick on a Pi or other low-cost, always-on computer; the board could only replace the stick.

## [S237] — 2026-12-24 — The bad-wind rule passed on a windier night (DEC-0259). No release

- Replayed 27,724 new packets with gusts to 26 mph raw through the driver: no real reading dropped, all 27 held readings confirmed by the station within 98 s, every published value the same as the old driver's (`docs/DAVIS-PARITY-DESIGN.md` §3.3). Real wind above 26 mph is still untested, so the 20 m/s step limit stays.
- Sessions now commit, and merge their own green PRs into `dev`, without asking; every push, promotion, release and deploy still asks (owner, 2026-12-23, ops#570). `CLAUDE.md`, `AGENTS.md`, `docs/CONVENTIONS.md` and `CONSTANTS.md` agree.
- `ops/marvin-maintenance.md`: when marvin may go down from weewx's side, for how long, and how to check weewx is back (ops#570).

## [S236] — 2026-12-23 — The Raspberry Pi test bed is agreed (DEC-0260). No prod change

- `docs/PI4-TESTBED-DESIGN.md` rewritten to the owner's goals: one Pi 400 and the V4L read the Davis station first, then a bought 433 MHz station through stock WeeWX and `rtl_433`, then the whole stack runs on one Pi. The #514 port comparison follows the second stage. The Zaphod design is retired, never built. Nothing is built or bought.
- `docs/STATION-LANDSCAPE-RESEARCH.md`: which weather stations people use by region, and how each reaches WeeWX. 915 or 433 MHz holds for the US; Europe mostly uses 868 MHz, and many stations need no radio stick. The second stage's station is the AcuRite Iris 01528.

## [S235] — 2026-12-23 — Old InfluxDB token deleted; V4L test cleaned up. No release

- marvin's leftovers from the V4L radio test are gone: `builds-v4l-test/` (identical to the tag `record/s202-v4l-test`) and two local test images, still on Docker Hub. Owner-run, `ops/cleanup_v4l_test_marvin.sh`; weewx was not restarted.
- The owner deleted the stray Docker Hub repo `weewx-rtldavisatest`. Claude's commands on the Mac now run in bash, not zsh, which caused it (ops#560, closed).
- The old InfluxDB token was deleted at 6:28 PM ET (ops#543), and weewx kept publishing. InfluxDB does not log a refused switched-off token, so its request counters were read instead: none refused since its 12-22 9:18 PM ET restart (`docs/GOTCHAS.md` §3).
- The standing lifeboat kit on Foundation was remade for `v2.8.0`, with the new token.
- #584: five packet extracts around stored gusts, from the 12-07 to 12-13 logs, sent to cdavis289 as a public gist. Their emulated VP2 console (firmware 3.88) accepted all five.
- `ops/packet_logging.sh` turns raw packet logging in prod on or off in one owner command. Run at 7:52 PM ET for a windy night: logging had been off since 12-13, so a windy day would not have been captured. Two archive records missed (19:52, 19:53).
- Packet logging turned off 12-24 at 5:33 PM ET: 27,724 packets saved with no gaps, raw gusts to 26 mph. One archive record missed (17:34). The script's red result was a false alarm: it counted the old process's last packet. It now counts only from the new weewx's startup line.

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
