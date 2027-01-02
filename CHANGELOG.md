# Changelog — weewx-rtldavis

Most recent first. Governance-era entries are session-tagged (`[S16]`, `[S17]`, …). Release tags
(`v2.0.1`, `prod-baseline-20260704`, …) are called out inline. Pre-governance history is summarized
under [Pre-S16].

---

## [S259] — 2027-01-02 — The sky node's program and receiver (DEC-0283, ops#110). No prod change

- `skynode/`: the board's program, its decisions in a part tested on any computer, and the receiver that writes its readings to a file. They compile and pass a
  simulated day with outages. They have never met a board.
- The dashboard's changes to the "no reading" rule and to marks S2 and S6 are in the design, before any data.

## [S259] — 2027-01-01 — The sky and lightning node's design, accepted (DEC-0283, ops#110). Docs only

- `docs/SKY-NODE-DESIGN.md`: one plastic box on its own pole, on a swappable battery, no solar; pass marks written before any data. No purchase is approved.

## [S259] — 2027-01-01 — The sky sensor gets no heater (DEC-0282 amended). Docs only

- The owner's decision: a heater would tie the sensor to house power. Dew and frost will blank some readings; the bench test now covers that.
- One sensor is ordered (ops#110).

## [S259] — 2027-01-01 — One infrared sky sensor chosen for every project (DEC-0282). Docs only

- The MLX90614ESF-BCC on Waveshare board 13461, bench first, then the mast (ops#110). Nothing is bought.
- `BACKLOG.md`: the sensor node's old parts list is marked out of date (ops#470).

## [S259] — 2027-01-01 — A 433 MHz listen for the Pi 400, built and tested on recordings (ops#440). No prod change

- `ops/rtl433/Dockerfile` (`rtl_433` 25.12 on librtlsdr 2.0.3, arm64) and `ops/listen_433.sh`, which borrows the dongle from WeeWX and always gives
  it back (`tests/test_listen_433.py`). It waits for the reception test to end. Steps: `BACKLOG.md`.

## [S259] — 2026-12-31 — v2.10.1 prepared (DEC-0281). No prod change

- Version numbers in every file that names them: driver `0.20+ws.17`, loop writer 1.2.2, extension `loopjson-v1.2.2`. Draft notes and the release-day order: `docs/RELEASE-NOTES-NEXT.md`.
- It carries DEC-0280, the setup script's restart message, the US default config and the log text. It goes live after 01-03.
- The Pi 400: the owner moved its antenna, reception went from about 86% to 99%, and its reception test runs: scored 12-31 10 PM to 01-03 10 PM ET.

## [S259] — 2026-12-30 — The Pi 400 receives the station; quick start fixed where its first real run got stuck; a clock jump is not silence (DEC-0280). No prod change

- First live radio on arm64: v2.10.0 and the V4L on a Raspberry Pi 400. The run took 55 minutes and needed help, so the quick start's 30-minute bar was not met.
- `docs/QUICKSTART.md`: says where to type the commands, how to leave `less`, how to edit `.env` (delete the `#`), and to restart after the setup script. "Ten minutes" is now "allow an hour". README's short version points new users there.
- `scripts/host-setup.sh` (next release): its last line asks for a restart when the TV driver would not unload or the user was just added to the `docker` group.
- `ops/pi_first_setup.sh`: the test bed's first root step (ssh by key only, security updates, drive health).
- DEC-0280, for the next release: a host that sets its clock is no longer taken for a silent decoder. Found on the Pi 400, which has no battery-backed clock: its clock jumped 3 min 30 s after a start, and the driver ended itself.
- The dashboard as an optional add-on: plan on ops#465, the dashboard agrees; it waits for the Pi's reception test and the dashboard's own script.

## [S258] — 2026-12-29 — Public docs sorted by reader (DEC-0279). No code or prod change

- `docs/README.md` lists every page under using it, contributing, or maintainer's records, and the README links it. The internal records stay in this repo.
- README: two troubleshooting tips and the build section matched an older setup. `docs/ROADMAP.md`: the date v2.10.0 went into prod.
- `CLAUDE.md` (#747, ops#587): in a coordinated run, child sessions do not prompt the owner and do not merge.

## [S257] — 2026-12-28 — Text users see: no internal numbers in logs, a US default config. For the next release; no prod change

- The log lines of the driver, `dewpoint_service.py`, `loop_json_writer.py`, `pressure_service.py` and `seed_config.py` no longer carry decision, erratum or issue numbers. 1,098 lines of the driver's recorded test output changed, and only by the number.
- The driver's default config (what `weectl` writes) has the image's decoder path, the US band and a 0.01 inch bucket. The built-in values for a setting left out stay EU and 0.2 mm, and the Docker image's own config does not change.
- `tests/test_runtime_text.py` keeps the numbers out. `ops/garbage_gap_corr.py` told a station gust by "DEC-0245" in the line; it now reads "bad station reading", which old logs have too.
- Prod check, 10:14 PM ET: 1,907 records since the v2.10.0 deploy, none missing or doubled, no driver error.

## [S256] — 2026-12-28 — `:latest` is v2.10.0

- Moved with `scripts/move_latest.sh v2.10.0 --apply` (`276cb350…`, amd64 and arm64) after prod's first night: from 2:28 PM ET 12-27 to 8:41 AM ET 12-28, 1,094 records, none missing or doubled, no driver error or warning, no unplanned restart.
- The miss log named all 14 misses of that night (about 0.06% of packets): 13 "overlap", 1 "garbled". Too few to judge DEC-0267; its week is read from 01-03.

## [S256] — 2026-12-27 — v2.10.0 published

- PR 744 promoted `dev` to `main` (`f992459`). Tags `prod-baseline-20261227` and `v2.10.0`, the GitHub release, and Docker Hub `:v2.10.0` = `276cb350…` (amd64 = prod's image, arm64 from CI). Extension releases `influx-v0.20+ws.5` and `loopjson-v1.2.1`.
- `:latest` stays on v2.9.0 until prod's first night on v2.10.0 is checked (owner's choice).

## [S256] — 2026-12-27 — v2.10.0 in prod

- `ops/restart_release.sh v2.10.0 --go` at 2:27 PM ET, GREEN on its first run: image `c93379e3…`, driver `0.20+ws.16` (sha `d213380d…`), `influx.py` `0.20+ws.5`, `loop_json_writer.py` 1.2.1, monitor restarted. One archive record missed (2:27 PM), as expected: v2.9.0 left no frame file. Rollback `:v2.9.0-prod-pre-v2.10.0`.
- **The first of three judged restarts passed** (2:50 PM ET, packet logging turned off; DEC-0276, `docs/RESTART-REFILL-DESIGN.md` §10): first packet 1.8 s after the decoder's start (mark 10 s) and 1.8 ms off the resumed schedule, no record missing or doubled, 19 packets replayed. No rain fell, so the rain mark is hardly tested.
- DEC-0264's live check on v2.9.0 passed: 1,445 records in 24 hours, none showed or hid a miss that was not its own.

## [S256] — 2026-12-27 — v2.10.0 prepared (DEC-0278). No prod change

- Bump to v2.10.0, driver `0.20+ws.16`, `influx.py` `0.20+ws.5`, `loop_json_writer.py` 1.2.1. *Why 2.10.0:* a minor release; a restart keeps minutes and rain it used to lose, and there is one new setting, `frame_log`. No edit needed for an existing config. `docs/RELEASE-NOTES-NEXT.md` is the draft, with the release-day order, the prod bars and the rollback.
- Fixed before release: going back to an older image and forward again within the hour counted the same rain twice.
- `ops/restart_release.sh` works while packet logging is on (it would have reported RED), and checks that the two mounted files start in their new versions.
- A restart test that failed when it ran within half a millisecond is fixed, and `docs/RESTART-REFILL-DESIGN.md` §10 says how each prod mark is read. Both come from PR 741, a second session's draft of the same release.
- The image build tries its two source downloads again for about a minute. GitHub answered 503 four times on 12-27, and each one failed a build.
- The decoder's CPU on v2.9.0, for DEC-0267's mark: 1.63% of one core over 20 hours.
