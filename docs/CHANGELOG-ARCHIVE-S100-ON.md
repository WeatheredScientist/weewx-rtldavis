# Changelog archive: session S100 on

**Maintainer's record, read on demand.** Older entries moved word for word from [CHANGELOG.md](../CHANGELOG.md),
most recent first; new ones go in at the top. Earlier sessions: [CHANGELOG-ARCHIVE-TO-S99.md](CHANGELOG-ARCHIVE-TO-S99.md).

<!-- verbatim text starts below this line -->
## [S255] — 2026-12-27 — A restart keeps its records: DEC-0276 built (DEC-0277). For the next release; no prod change

- The driver keeps the last ten minutes of raw frames in a file (`[Rtldavis] frame_log`, on by default). After a restart WeeWX gets the ones it had not archived, and rain in a gap of up to an hour is counted.
- An eighth decoder patch: a new decoder starts on the station's schedule instead of waiting up to 153 s for it.
- `tini` is process 1 in the image, so a stop signal ends the container. `scripts/stop_image.sh` proves it in CI.
- Real WeeWX 5.0.0 and 5.6.0, killed 18 times in 51 minutes: no record missing or doubled. 479 cuts of 8 logged days: the same records and the same rain.
- The driver loads on WeeWX 5.0.0 again; it had not since `windGust10` got its archive column.
- Not tested: anything on the real stick.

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

## [S251] — 2026-12-26 — MQTT output for Home Assistant: built as `loopmqtt` 1.0.0 (DEC-0275). No prod change

- `extensions/loopmqtt/`: the service, an installer, a build script, an install proof and a workflow. Released 12-26 as `loopmqtt-v1.0.0`, on the owner's yes. Not in the image.
- With real WeeWX 5.0.0 and 5.6.0 and a real Mosquitto broker that was down at the start and gone for 40 minutes, all 74 records were archived and WeeWX never stopped.
- Home Assistant 2026.10.4's own MQTT code, fed what that WeeWX sent, shows a dead sensor as "unknown" and a stopped station as "unavailable". Home Assistant 2026.12 could not be tested yet.
- For the image's next release: `paho-mqtt` 2.2.0 in `requirements.txt`, checked by the image's smoke test. Nothing in the image uses it.
- The other two MQTT extensions have not been run through our test, so nothing about them is said in public (DEC-0274).
- `docs/INTERFACES.md` §1: the same JSON may also arrive by MQTT. The contract stays 1.2.
- 12-26, after the release: the broker tests now wait for the last message. `dev`'s own run failed once because a test cut the broker off with that message still on its way; the extension was not at fault.
- Backlog closed by reading: off-site backups keep versions; a value the driver refuses is refilled for at most 300 s, as the contract allows.

## [S250] — 2026-12-26 — MQTT output for Home Assistant: design (DEC-0274). No code or prod change

- `docs/MQTT-OUTPUT-DESIGN.md`: a fourth extension, `loopmqtt`, sends the loop file and the day's rain to the user's own broker, with Home Assistant discovery. Not in the image; the image gains only the `paho-mqtt` library.
- Two maintained extensions already do this. Read in their source, not run: by default both leave a dead sensor's last value on screen, and MQTTPublish 1.3.0 stops WeeWX after about two minutes without a broker. The build tests both claims before we say them in public.
- Found: Home Assistant restarts a value's expiry on any message to its topic, so one live sensor keeps the dead ones in the same message looking alive. `loopmqtt` sends "unknown" instead.
- Found: stock WeeWX puts no day's rain total in loop packets, so it comes from the database.

## [S249] — 2026-12-26 — Bad-reading checks for any driver: built as `readingqc` 1.0.0 (DEC-0273). No prod change

- `extensions/readingqc/`: the service, an installer that puts it after `StdQC`, a build script, an install proof and a workflow. Not in the image.
- In real WeeWX 5.0.0 and 5.6.0 behind the simulated board, a live 116 mph gust, a refilled 298 mph gust, a temperature 23 °F high and 0.8 in of rain in one packet no longer reach the loop file, InfluxDB or the database. Nothing else changed.
- Six clean hours are identical with the service and without. The 11 logged days lose no real reading (238,558 wind, 59,520 temperature, 12,194 humidity).
- Added to the design: wind chill and apparent temperature go with refused wind, and a false low wind does not cost a record its wind (`docs/PORTABLE-QC-DESIGN.md` §13).
- The stand-in board now repeats its slow sensors as the real one does, and takes false readings.
- The board tests wait until WeeWX has finished a packet before they move the clock. They moved it on seeing the loop file, and CI measured a 15 s loop interval once.
- A stop of WeeWX that arrives while `readingqc` reads its settings is passed on, not logged as a bad setting (the fault S247 found in the loop writer).
- 12-26: released as `readingqc-v1.0.0`, on the owner's yes. The tracked ask list no longer stops a commit (ops#582); pushes still ask.

## [S248] — 2026-12-25 — Bad-reading checks for any driver: design (DEC-0272). No code or prod change

- `docs/PORTABLE-QC-DESIGN.md` (#475): a third extension, `readingqc`, for live packets and for records a station makes itself. Refused is null. It stands down behind our own driver.
- Found by simulation: through a Heltec board, a false 116 mph gust reaches the archive, the loop file and InfluxDB today.
- Found: the board repeats its last temperature every cycle, so our driver's rule ("the next reading agrees") would publish 61 of 138 false ones. The new rule published 1. Tried on 11 days of our packets; no real reading was refused.
- It would not have caught our own false gusts (28 to 39 mph), and says so.

## [S247] — 2026-12-25 — Our two extensions against a simulated Heltec board (DEC-0270, DEC-0271). No prod change

- `tests/test_simulated_board.py` runs stock WeeWX with Universal Weather Node's driver and our loop-JSON and InfluxDB extensions against a stand-in for the board. The driver is fetched at a pinned commit, not copied. It has its own CI job, not required.
- 74 of 74 records reached the database and InfluxDB once, at their own time, after a 2 h stop and a 40 min network cut. The loop file met the contract, units were right, absent fields stayed absent. Simulated, not Part A: `docs/PI4-TESTBED-DESIGN.md` §11.
- Fixed in `influx.py`, for its next release: a point with no fields is skipped. InfluxDB refuses it.
- Fixed in `influx.py`, for its next release (#727, DEC-0271): an archive record waits while InfluxDB does not answer. It was dropped after three tries, and 3 of 23 refilled points were lost in 32 s. A refused point is still dropped. Points waiting when WeeWX stops are still lost from InfluxDB.
- 12-26: the test's download of the driver is tried four times. One 503 from GitHub had failed the job on `dev`.
- 12-26: fixed in `loop_json_writer.py`, for its next release: WeeWX ignored a stop (SIGTERM) that arrived while the loop file was written. The writer caught WeeWX's own stop exception as a failed write. Also in v2.9.0. Found when the simulated-board job hung once.

## [S246] — 2026-12-25 — The log says why a packet was missed (DEC-0267 to DEC-0269). No prod change

- A seventh decoder patch, `patch/rtldavis-missdiag.patch`, measures signal power at each miss. The driver logs one line a miss, `Missed a packet: <cause>`. A stall or drought line now says whether samples kept arriving; it no longer calls every stall "RF class".
- The same patch closes the hole in the time gate: a noise frame within half a period after a real one is dropped. On the whole decoder with a stand-in dongle, it cost a re-sync before and costs nothing now.
- DEC-0269: two rules added to the design. Interference longer than half a second is an "overlap", not "nothing heard"; a station always near the limit is "weak", not "garbled".
- Not proven: the CPU cost in prod. On the Mac it is about 11% more decoding work, where the prototype said 6%.
- Two Heltec boards are ordered (V4.3 R2 and R8); `BOOT.md` said the board was not bought.

## [S245] — 2026-12-25 — Why a packet is missed: design (DEC-0267), and a hole in the time gate (DEC-0268). No code or prod change

- `docs/MISS-CAUSE-DESIGN.md`: the decoder will measure signal power at each miss and the driver will name the cause. Accepted, not built. Idea from jbonzey's weewx-rxprobe.
- Measured on nine logged days: 124 misses, 70 of them on channels 38 and 40. No channel is weak, and the V4L missed 92 of prod's 105 at the same moment.
- A noise frame up to 100 ms after a real one passes the time gate and costs 3 to 4 minutes. Reproduced on the real decoder with a stand-in dongle; the fix is DEC-0268, accepted, not built.
- Corrected: a 150 s stall is not a deaf receiver (DEC-0081), and the 10-22 outage was marvin down, not RF.

## [S244] — 2026-12-25 — The Heltec board is a second way in (DEC-0266). No code or prod change

- DEC-0266 changes DEC-0261's framing: our offer is everything after the receiver, and the board is supported once its WeeWX half passes. The radio comparison still runs, with its pass marks unchanged, and decides only whether the board is still called experimental.
- The board's WeeWX half no longer waits for the Pi's stage 1. Our two extensions also run against a simulated board, without waiting for a real one.
- The plan is reordered (`docs/ROADMAP.md`): the portable checks (#475) join it, because no wind check was found in the board's firmware (read at 4.1.17, not run).

## [S243] — 2026-12-25 — v2.9.0 published

- Promoted to `main` (#722), tags `v2.9.0` and `prod-baseline-20261225`, GitHub release, Hub `:v2.9.0` joined multi-arch (`16ac3c1e…`), `:latest` moved to it (owner's yes). The release stayed a draft until the Hub tag existed.
- The InfluxDB uploader extension is released as `influx-v0.20+ws.4`; its last release was `ws.2`. The install line in `extensions/influx/README.md` names it.
- The stray Docker Hub repo `weewx-rtldavisatest` is still gone.

## [S243] — 2026-12-25 — v2.9.0 in prod

- `ops/restart_release.sh v2.9.0 --go` at 12:15 PM ET, GREEN on its first run: image `d25a20a2…`, driver `0.20+ws.15` (sha `e5abfd6c…`), `influx.py` `0.20+ws.4`. Two archive records missed (12:16, 12:17). DEC-0265's build guard passed. Rollback `:v2.8.0-prod-pre-v2.9.0`.

## [S243] — 2026-12-25 — v2.9.0 release PR

- Bump to v2.9.0, driver `0.20+ws.15`, `influx.py` `0.20+ws.4`. *Why 2.9.0:* a minor release; a loop packet's wind can now be empty while a sharp rise is checked (DEC-0259), and `rxCheckPercent` counts each miss in its own record (DEC-0264). No edit needed for an existing config. Also carries DEC-0265's decoder patch. `docs/RELEASE-NOTES-NEXT.md` is the draft.
- README's version table named the loop writer as 1.1.0; it is 1.2.0.

## [S242] — 2026-12-25 — The time gate follows a schedule that moved (DEC-0265). No prod change

- Read 31 days of the time gate's drops. 13 were lone noise frames, correctly dropped. One episode was not: on 2026-12-06, 6:11 to 6:28 AM ET, the prod host's clock moved by up to 0.9 s, the gate dropped 51 real frames in a row, the decoder re-synced twice and dropped 27 more. Prod accepted 212 of 427 frames in those 20 minutes; the V4L on the NAS decoded 414.
- A sixth decoder patch, `patch/rtldavis-reanchor.patch`: the schedule is kept on a monotonic clock, and a second off-schedule frame 1 to 3 whole periods after the first is accepted and re-anchors the schedule. The two-frame rule is jbonzey's, from the Python port (weewx-packages#21). Replayed on the 12-06 time stamps: 1 and 2 frames lost, not 51 and 27. A lone noise frame is still dropped.
- The driver logs `Go time gate moved the schedule:` for Go's new `reanchor packet:` line. `-maxmissed` and `-tolerance` are unchanged.
- The roadmap's full check, due this session, is done: two lines moved (`docs/ROADMAP.md`). Next check S252.
- 9 tests in `tests/test_reanchor_patch.py`, 11 Go tests, 1 driver test. In prod with the next release.

## [S241] — 2026-12-25 — Reception is counted in the record it belongs to (DEC-0264). No prod change

- Measured two reports from the Python port's users on our own packet log of 12-23/24 (27,724 frames, 19 missed slots). weewx-packages#23 applies: the driver read its counters at the archive event, about 16 s after the record's end, so 4 of 1,298 records showed a miss they did not have and 4 hid one. The totals were right.
- `rtldavis.py` now cuts the count at the record's own `dateTime`. Replaying the same frames through the change leaves no misfiled miss. A minute with no packet still writes no value. In prod with the next release.
- weewx-packages#24 does not apply: with packet logging on or off, the median is 14 dropped packets a day here (8 days on, 21 off). Our Go decoder hops in its own process. #22 was fixed here by #317.
- The #514 comparison keeps the port's frame log on, in a local file, and its results post will say that this may cost the port frames (`docs/PI4-TESTBED-DESIGN.md` §5).
- 16 tests in `tests/test_rxcheck_record_edge.py`.

## [S240] — 2026-12-25 — The port comparison's tooling (DEC-0263). No prod change

- `ops/ab_adapt.py` reads the Python port's log and the Heltec board's saved packet lines into the frames `ops/ab_frames.py` pairs. `ops/ab_compare.py` is the readout for both comparisons: the per-day table, the bars of `docs/PI4-TESTBED-DESIGN.md` §5 and §11, and both verdicts.
- `ops/pi_arm_swap.py` and its timer swap the Pi between our Go decoder and the port at midnight ET, stopping one before starting the other. `ops/heltec_capture.py` and its timer save the board's lines every 15 minutes.
- The board's firmware moved its packet log to `/api/rf/trace` on 12-24; the capture tries that and the old address. The adapter checks every accepted frame's CRC, so a changed byte order stops the readout.
- 48 tests. The formats are from the two projects' sources, not from a run: the first real log is the test.

## [S239] — 2026-12-25 — A plan for the next ten sessions (DEC-0262). No prod change

- Reviewed S233 to S238 and what other Davis receiver projects shipped this month. `docs/ROADMAP.md` now opens with the order for S239 to S248: the port comparison's tooling, two reception checks taken from reports on the Python port (weewx-packages#21, #23, #24), v2.9.0 with the bad-wind rule, miss-cause diagnostics after `jbonzey/weewx-rxprobe`, an MQTT output, then the Pi readouts.
- The #514 port comparison now runs right after stage 1 of the Pi test bed, before the 433 MHz stage (owner, 12-25). `docs/PI4-TESTBED-DESIGN.md` §3, §9 and §10 follow.
- S238's last change (#715) had no line here: the README now says correctly which receivers Davis sells.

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

## [S232] — 2026-12-21 — v2.8.0 published

- Promoted to `main` (#691), tags `v2.8.0` and `prod-baseline-20261221b`, GitHub release, Hub `:v2.8.0` joined multi-arch (`9bc4ef14…`), `:latest` moved to it (owner's yes). The release stayed a draft until the Hub tag existed. New installs no longer get v2.4.0: the published `host-setup.sh` names v2.8.0.

## [S232] — 2026-12-21 — v2.8.0 in prod

- `ops/restart_release.sh v2.8.0 --go` at 8:54 PM ET, GREEN on its first run: image `eaaa5e4a…`, driver `0.20+ws.14` (sha `561d0300…`), one archive record missed (20:55). Rollback `:v2.7.0-prod-pre-v2.8.0`. DEC-0257 and DEC-0258 are live.

## [S232] — 2026-12-21 — v2.8.0 release PR

- DEC-0258 built: librtlsdr's `cb transfer status:` line ends the decoder at once and is logged as USB, not RF; each decoder gets its own stderr queue; the Dockerfile checks that the library still holds the string. Tested against a real child process, not a real dongle.
- Bump to v2.8.0, driver `0.20+ws.14`. *Why 2.8.0:* `windGust10` can now be null (DEC-0257); no edit needed for an image-created config. Also carries the arm64 librtlsdr fix (#686). `docs/RELEASE-NOTES-NEXT.md` drafted.

## [S231] — 2026-12-21 — Docket cleared by child sessions; `:latest` = v2.7.0. No prod change

- #584: the driver nulls `windGust10` when the wind received over the last 11 minutes cannot support it (DEC-0257, #687); ships in the next image.
- The arm64 image loads our librtlsdr v2.0.3 instead of Ubuntu's 2.0.2 (apt `rtl-sdr` dropped, checked in the build and the smoke test); `host-setup.sh` installs the current release instead of v2.4.0, and a test compares every version pin (#686). Not released.
- `ops/rotate_influx_token.sh`, a one-command InfluxDB write-token rotation (#685): prepared, not run.
- The monitor units (ops and public example) drop `Wants=`, so starting the monitor no longer starts weewx (ops#558, #681).
- `docs/DECODER-EXIT-DESIGN.md`: the Go exit-on-`ReadAsync` patch is dropped for a small driver change (DEC-0258, #684). `docs/PI4-TESTBED-DESIGN.md` proposes a Pi 4 test bed for the V4L (#682). ROADMAP reconciled, next check S242; BACKLOG watches swept (#683).
- Docker Hub `:latest` moved to v2.7.0 (owner). The first try hit a zsh modifier (`$R:latest`) and created a stray public repo, `weewx-rtldavisatest`; the owner deletes it. Closed #579 and #650; replies posted on #514, #584 and #673. 13 merged branches cleared.

## [S230] — 2026-12-21 — v2.7.0 published

- Promoted to `main` (#679), tags `v2.7.0` and `prod-baseline-20261221`, GitHub release, Hub `:v2.7.0` joined multi-arch (`9a3e72c3…`). Closed #668. Answered `eaglehunt-ops#558` (nothing needs the monitor's `Wants=weewx.service`). `:latest` not moved (owner's).

## [S230] — 2026-12-21 — v2.7.0 in prod

- `ops/restart_release.sh v2.7.0 --go` at 12:24 PM ET, GREEN on its first run: image `bac0bb8d…`, driver `0.20+ws.13` (sha `cb191ae2…`), two archive records missed (12:24, 12:25). Rollback `:v2.6.0-prod-pre-v2.7.0`. DEC-0254 and DEC-0255 are live. Promotion PR opened; tags, release and Docker Hub are still to do.

## [S230] — 2026-12-20 — v2.7.0 release PR drafted (not released)

- Bump to v2.7.0, driver `0.20+ws.13`: Dockerfile, compose, DEPLOY, README, QUICKSTART, the systemd example, the driver ledger, CHANGES-FROM-UPSTREAM; `docs/RELEASE-NOTES-NEXT.md` drafted (DEC-0254 held-gust fix, DEC-0255 `anemometer_type`). *Why 2.7.0:* emitted `windGust10` values change; no edit needed for an image-created config. `ops/restart_release.sh` (no root hop; deploy-hold check first; verifies from `logs/weewx.log`) builds and ships it. Syntax-checked and `--check` read-only to the preflight; never run with `--go`.
- Answered `eaglehunt-ops#482`: nothing needs the V4L on Foundation's port `1-3`; cleanup and the stick's next home are the owner's call.

## [S229] — 2026-12-18 — The Foundation lifeboat for a marvin outage (DEC-0256), not run

- `docs/LIFEBOAT-RUNBOOK.md` answers `eaglehunt-ops#553`: for a marvin outage the prod stick moves to Foundation's front port and `:vX.Y.Z-amd64` runs there confined, with a copy of prod's config and archive. Uploads continue; InfluxDB, the dashboard, HLF and the monitor are dark.
- `ops/lifeboat.sh` is every owner step as one command (`check`, `kit`, `rehearse`, `leave`, `start`, `status`, `stop`, `return`, `done`). `ops/lifeboat_merge.py` merges only rows newer than marvin's last record; `ops/lifeboat_conf.py` sets gain 496 and InfluxDB off on Foundation's copy. Nothing has run on either box; the rehearsal is next.
- heartofgold's review of the two marvin root hops (`ops#553`), fixed before any live run: the kit step reads the tenant's tree as the tenant, with size caps, and both boxes refuse a kit entry that is not a regular file or a directory; `leave` also disables `weewx-monitor.service` (it wants prod) and `return` enables it last; "prod is stopped" means `inactive` or `failed` and is checked three times; the merge holds its checks inside one `BEGIN IMMEDIATE` transaction, with an `integrity_check` of both files. A failed refill ends `RED`, with `bash ops/lifeboat.sh refill` to retry: `ops/backfill_container.py` now exits 1 when a write fails (it always exited 0), and with `--require-records` when the range is empty.

## [S228] — 2026-12-15 — #668: a held gust keeps one `windGust10` (DEC-0254), not released

- `[Rtldavis] anemometer_type = vp2 | vue` (DEC-0255; `RTLDAVIS_ANEMOMETER` on a first start). Default `vp2`: output unchanged. `vue`: raw speed and gust, the Vue vane formula. From Davis's documents and community decoders, not checked against a Vue.

- Message 9's gust is corrected at its own direction (`pkt[5]`'s low nibble, one of 16 sectors), not the vane's current one. Replayed on 298,080 prod frames: 303 of 1,248 held gusts changed value before, none after. No version bump until the next release. DEC-0245 is untouched; its margin needs a re-measure.

- The owner set v2.7.0 for around 2026-12-20, to carry both, with #650's memory reading in the same window (#669, #670 merged).

## [S227] — 2026-12-13 — v2.6.0 in prod (driver `0.20+ws.12`, weewx 5.6.0)

- Restart moved from 12-14 to 12-13 by the owner (#662); `:marvin-live` is `586d30c5…` since 6:44 PM ET, one record missed. DEC-0249 confirm-on-reject, `[StdQC]` rain 0.6, the `RTLSDR_DEVICE` pin, the influx cap and DEC-0236's prod-off are live. Rollback `:v2.5.0-prod-pre-v2.6.0`.
- The script printed RED on a good start: its verify step counted `marvinctl logs` (stdout), but weewx logs to `logs/weewx.log`. Verified by hand. A one-off script, not fixed.
- `weewx-v4lab` killed (owner); `s202-v4l-test` retired to tag `record/s202-v4l-test`.

## 2026-12-13 — DEC-0236 readout: PASS

- The NAS V4L stream decoded 91.2% of prod's frames over 12-06 to 12-13 ET, 0.15 byte disagreements per 10,000, no stalls or restarts, peak 119 MB (ops#440). Daily coverage was under 90% on the last three days.

## [S226] — 2026-12-11 — Sensor-box design round queued; 7b and the step 8 reboot read (#659)

- `BOOT.md` job 8: the ops#524 box (HLF-spec T/RH, barometer, mains plus wifi, calibrated beside the Davis; wind and a V4L link later) is designed with ops#110 after 12-14; BOOT trimmed under the tier cap (#659). ops#465 B5 hardware answer: a Pi 5 16 GB plus one more board, non-915 MHz preferred, after 12-14.
- ops#440 answers: step 8's reboot and step 7c each moved up to 12-11, no objection. heartofgold's 7b pin installed 11:10:58 AM ET, the reboot done 11:35 AM ET; prod recorded again with 11:32 to 11:34 missing (about 4 minutes, far under DEC-0236's 1 h bar: the window stands, the readout notes it). Next action: Mon 12-14, the v2.6.0 restart.

## [S225] — 2026-12-09 — The S224 leftovers closed out; BOOT leads with the 12-14 restart (#655, #657)

- ops#513 closed with a comment; its fog trigger (the owner's 2026-12-09 decision: no sensor swap, a thick-fog reading that stays low is the warranty case) is a standing watch in `BACKLOG.md` (#655). ops#519 answered and left open for the other two repos; #654 and the other session's S224 closeout (#656) merged.
- `BOOT.md` rewritten around the restart: preconditions met (#653, heartofgold `b5f099d`), the 12-13 readout, `ops/restart_1214.sh v2.6.0 --check` then `--go`, what follows on green (#657). The restart is S226. Branch cleanup: ten merged remote branches and two local ones deleted, `s202-v4l-test` kept. Numbered S225 by the owner's call; DEC-0253 alone would not have claimed it (no code, DEC or prod change).

## [S224] — 2026-12-09 — ops#513 and ops#519 answered; closeout names the tier-cap test (#654)

- ops#513: the rain-dropout ask answered from the archive (287,483 records, 05-19 to 12-09, read through the dashboard's series proxy) and 31 days of prod logs. No rain-linked humidity dropouts; 4 `rejecting implausible` lines, all `wind_speed`. 07-04's console "--" has no gap in our archive (flat 80.6, 20:40 to 20:48); prod logs start 11-09, so the raw packets are unseen. The owner's decision stands: no swap, the fog case is the trigger.
- ops#519: weewx already runs the caps as `tests/test_tier_caps.py` (DEC-0239), in CI and in the local green gate; `CLAUDE.md` closeout step 1 now names it (#654). `**Answered:** weewx` posted.

## [S223b] — 2026-12-09 — v2.6.0 release PR drafted (not released)

- Bump to v2.6.0, driver `0.20+ws.12`: Dockerfile, compose, DEPLOY, README, QUICKSTART, the systemd example, the driver ledger, CHANGES-FROM-UPSTREAM; `docs/RELEASE-NOTES-NEXT.md` drafted (DEC-0249 rain recovery, weewx 5.6.0). *Why 2.6.0:* emitted rain values change; no edit needed for an image-created config. Builds and ships on 12-14 via `ops/restart_1214.sh`.

## [S223] — 2026-12-09 — #650 agreed; the 12-14 restart built as one command

- `ops/restart_1214.sh` (+ `restart_1214_root.sh`, `rain_cap_conf.py`, `docs/RESTART-1214-RUNBOOK.md`): preflight, build, one root hop (heartofgold's unit installer, conf backups, DEC-0236 prod-off, `[StdQC]` rain 0.6), restarts, verify. Date-gated to 12-14; tested for syntax and the editors only, never run on marvin (PR #652).
- #650: agreed `--memory 1536m --memory-reservation 768m` for `weewx-influxdb`, deployed with that restart (#651). V4L vs v3 status poll, frame counts only: 96.9% to 91.9% of prod's frames over 12-06 to 12-09 (partial); the readout stays 12-13.

## [S222] — 2026-12-08 — #646: the 12-07 gap backfill built and rehearsed; DEC-0253 (when no session is owed)

- `ops/err0015_backfill.py` puts the 35 missing records (00:30 to 01:04 ET, 0.11 in of rain) from `weewx-v4lab` into the archive and InfluxDB and raises the later rain totals; ERR-0015, **applied 12-08**. Rehearsed on a copy of prod's archive with weewx 5.3.1 (apply, re-run, revert) and dry-run against InfluxDB. Applied to prod's weewx 5.5.2 and InfluxDB on the owner's yes, with no restart. DEC-0253 adopts ops#510. CONSTANTS: `:latest` and `lease_dir` rows brought up to S217's state. S219 rolled to the archive.
- `docs/ROADMAP.md`: the scheduled full reconciliation, on time; six stale lines fixed (confirm-on-reject built as DEC-0249, the upstream job pointer, P1's header, the retired apparatus, `influx.py` ws.3 in prod, the ops issue filed as ops#488); S212's entry moved to `docs/ROADMAP-ARCHIVE.md` Block 8. Next check S232.

## [S221] — 2026-12-07 — Cross-repo answers: ops#489 reader check, the 12-07 outage measured

- ops#489 item 3: nothing in weewx reads the tenant-path `monitor.env` symlink (repo grep, tenant-root listing); heartofgold removed it 12-06 10:47 AM ET, no restart, and the two comments describing it (`docs/ARCHITECTURE.md`, `ops/weewx-monitor.service`) now say so. ops#440: marvin's 12-07 NVMe dropout and power cycle cost 35 archive records (00:30 to 01:04 ET, 36 min), under DEC-0236's 1 h line, so the window stands; no other gap through 22:09. No objection to ops#504's two dashboard units (installed 12-07 3:34 PM ET, no weewx unit touched). BOOT drops the closed ops#449/#488/#498/#500. No weewx prod change. S218 rolled to the archive.

## [S220] — 2026-12-05 — Cross-repo answers; `s202-v4l-test`'s end condition set

- ops#440: answered heartofgold S138, prod-off and its restart move to 12-14, so the UPS plug-pull on marvin stays 12-13 (HoG recorded it in `RB-post-soak` `99f466a`). dash#1488: after the 12-05 00:15 ET nightly run, 12-03's `eh_rollup` `daily` `windGust_mph` max reads 9 (maxtime 12:36 PM ET), healed with no replay. BOOT now says when `s202-v4l-test` becomes a tag. HoG's marvin reboot (12-05, 2:06 PM ET, cleared by weewx) cost 4 archive records (14:07 to 14:10); prod verified back on `099c1dbe…`, every minute recorded since 14:11. No weewx prod change. S217 rolled to the archive.

## [S219] — 2026-12-04 — P1.9 closed: DEC-0229's time gate held over its 30-day re-run

- DEC-0229's 30-day re-run, 11-04 18:36 to 12-04 18:36 ET, by `ops/garbage_gap_corr.py` over `marvinctl grep` extracts (read-only; neither DEC-0236 receiver touched): outside the five restarts and deploys, 1 archive gap and 3 records missing, against S188's 16 and 50; no silent gap, against 4. The gate dropped 19 off-schedule frames, none followed by a gap, and passed 1 (11-20, 83.6 mph, the known miss): 5% against the 7% a 100 ms window admits. The post-soak burst of drops subsided to the base rate (0.4 a day) by 11-25. ROADMAP P1.9 step 4 and P1.9 closed. No prod change. S216 rolled to the archive.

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

## [S212] — 2026-11-25 — ROADMAP full reconciliation (on time); partial read of the first soak day

- `docs/ROADMAP.md` read line by line against DEC-0230 to DEC-0248: seven lines moved, the S202 and S210c entries moved verbatim to `docs/ROADMAP-ARCHIVE.md` Block 7, next check S222. No code, no prod change.
- DEC-0238's soak: 11-25 to 7:57 AM ET meets every bar (478 records, 0 gaps, exits, PLL or stalls; mean `rxCheckPercent` 99.96%), as does 11-24 (unscored, 1,440 records). Reported, not scored: 7 time-gate drops in the 48 h after the swap against 8 in the 18.6 days before it, with CRC failures per minute unchanged (about 254); none followed by a gap, cause unknown.
- Next-image prep on held branch `s212-librtlsdr-pin` (`1cba5bc`, pushed, no PR until DEC-0238's PASS): librtlsdr v2.0.3 pinned and asserted, `docs/RELEASE-NOTES-NEXT.md` (v2.5.0 draft and release-day checklist), `doctor`'s V4L caveat dropped, DEC-0237's missing QUICKSTART row. The base stage builds on arm64 and a wrong sha256 stops it; amd64 and the full image wait for CI. S209 rolled to the archive.

## [S211] — 2026-11-21 — #584 gust plausibility design drafted and measured (no DEC, no code)

- No prod change; ships with the next minor image (driver version unchanged until that release). DEC-0247, from an outside review: a failed thermistor decode is no reading (not 24 C), message 9's `wind_gust_10` only from the wind channel, the process sweep guarded per PID. Digital-sensor, ISS-only stations (prod) see no change.
- Outside review of the public repo triaged: docs fixes (#609: first-run check, v2.4.0 feed note, folder path, the `windGust10` claim) and DEC-0247 (#610); C1 held, C3 needs a design, C4 accepted (DEC-0229). BOOT: DEC-0238's `dongle:` check dropped, since the prod image predates that line.

- `docs/WINDGUST-PLAUSIBILITY-DESIGN.md`: Class A (a bad received sample, ERR-0012) vs Class B (a bad ISS 10-minute gust, #584); recommends B, a driver cross-check of `windGust10` against received wind; C is optional and reverses S187. Measured on a read-only copy of the live archive, 24 days: B's largest real diff +2 mph, C's next case +8 after ERR-0012's +26; no wind above 14 mph in the window, so the margin is `max(10 mph, 50%)` and fails open. Owner chose B by menu (DEC-0245, accepted, not built; re-measure after a 25 mph event first).
- Post-move partial read (14:04 to 15:01 ET): 58 of 58 archive records, no exits, PLL lines or stalls; a path note: the live log is `<tenant root>/logs/weewx.log`.
- 11-22 (to 9:54 AM ET): 595 records for 595 minutes, no gap over 90 s, mean `rxCheckPercent` 99.92%, no exits, PLL or stalls (a partial day, not the soak verdict). The 433 MHz AcuRite listens with the LNA inline on the V4L (bias tee on) decoded nothing (heartofgold, ops#440); the LNA is out and the dipole is back at 915 MHz (owner), so DEC-0236's hard stop is cleared. `weewx-v4ltest`'s Influx errors every archive interval are the seed's placeholder uploader with no network, harmless (ops#440). The 12-05 second-dongle reminder is dropped.
- **Prod change (11-23 7:58:14 AM ET, owner's go): DEC-0238's swap.** `:marvin-live` now points at `v2.4.0-v4l-test` (`b599bf27…`, librtlsdr v2.0.3 under the v3), `weewx.service` restarted, healthy, no PLL or exit lines in the first minute. (Corrected 11-24: this entry also claimed an R820T tuner line; none is in `weewx.log`, so the v3 is named by its USB port grant.) 11-22 was clean (1,440/1,440 records, rxCheck 99.94%). Settle to 11-24 7:58 AM; scored days 11-25 to 12-02. Posted on ops#440.
- 2026-11-24: DEC-0232 step 7 run on prod (11-21 daily summaries rebuilt, step 5's check read back); outside review S3: `CONSTANTS.md`'s hygiene sentence narrowed to match its rows.
- DEC-0248 (outside review C3): the rain cap stays 16 and DEC-0056's safety claim is withdrawn on 188 days of data; confirm-on-reject designed and modeled (`docs/RAIN-CAP-DESIGN.md`), no code.

## [S210] — 2026-11-21 — DEC-0232's `windGust10` column migrated on prod; #584 answered; coordinator plus S210a-d

- Prod change (data, no image or config): the archive gained `windGust10` (11:22 AM ET, restart 11:23), backfilled 22,395 cells from InfluxDB back to 10-28 through the proxy's JSON series call (raw Flux is closed, DEC-0440), day summaries 10-28 to 11-20 rebuilt; backup `weewx.sdb.pre-dec0232`. `docs/WINDGUST10-MIGRATION.md` corrected: `--dry-run` needs `-y` under `docker exec`, and step 6's CSV route. Left: the 11-21 day rebuild, the copy's deletion after 11-28.
- S210a: #584 answered (a bad ISS reading echoed by its Type 9 gust, not RF; reporter's nearby station saw nothing). S210b: one 4-min gap on 11-20 02:23 ET after a CRC-valid 83.6 mph frame the time gate passed (#536); four time-gate drops 11-18 to 11-21, none with a gap. S210c: ROADMAP diet, shipped text moved verbatim to `docs/ROADMAP-ARCHIVE.md` (#602). S210d: upstream threads re-read (#601). Owner calls: dashboard leaves derived `windGust10_mph` empty (ops#442); repo About and topics set; `CHECK_SECRETS_REQUIRE_IDENTIFIERS=1` in the owner's shell. ops#465/ops#440 answered. S207a-d rolled to the archive.

## [S209] — 2026-11-20 — DEC-0244: the image's starter runs the loop writer and DewpointCacher; `[[Influx]]` idles on `replace_me`; the mount's `bin/user` imports (#596, #597)

- No prod change; ships with the next minor image. `user_init.py` becomes the venv's `user/__init__.py` and appends `/opt/weewx-data/bin/user` to its search path (baked modules still win). The build installs the `loopjson` extension, copies the writer into the venv and inserts `DewpointCacher` after `StdWXCalculate`, asserting the final `process_services` line; `DavisPressureFetcher` stays out. `extensions/influx/install.py` writes `replace_me` for `org`/`bucket`/`token` (rides the untagged `0.20+ws.3`). `scripts/smoke_image.sh` checks the seeded file with WeeWX's `get_site_dict`, the mount import and a Simulator-written `feed/loop-data.txt`; `tests/test_starter_services.py` (9, positive-controlled). The secret gate allows whole-word `replace_me` (holes 62, 63 planted; 194 passed). Local arm64 build and full smoke passed; real WeeWX 5.5.2 control: `replace_me` skipped, `YOUR_` posts. Docs: QUICKSTART "What next", the influx README, the seed message, GOTCHAS. Gate: ruff clean, pytest 1048 passed / 28 skipped, mypy clean (116 files). Opus 5.5, no `/model` switch. S206 rolled.

## [S208] — 2026-11-20 — The install-package investigation with the dashboard (ops#465); DEC-0243, three defects filed

- No prod change, no image change. Answered the dashboard's install-package investigation on ops#465 from this repo: the non-Davis path, the loop contract's rules, the host assumptions. Reading the released `v2.4.0` image (read-only exec) for it found that an empty mount is seeded from `weectl`'s output, not `weewx.conf.example`: DEC-0240's change and test act on a file no image user receives, the seeded `[[Influx]]` has no `enable` line (#596), and the seeded `process_services` is stock, so a new install runs none of this repo's services and has no loop feed (#597). Neither is fixed.
- DEC-0243: `extensions/loopjson/README.md` states WeeWX 5.0 or later; a second CI job, `weewx-range`, runs the install-and-run proof on 5.0.0, 5.1.0, 5.2.0, 5.3.0 and 5.4.0 beside the existing 5.5.2 job. All pass locally on Python 3.12 and 3.14. `docs/ARCHITECTURE.md` §4 gives the `BIAS_TEE` default as 0 (#598). Fable 5.2, the desktop app's selected model; no `/model` switch. S205 rolled to the archive.

## [S207d] — 2026-11-18 — DEC-0242: the dead NAS-LEASE yield leaves `influx.py` (#558)

- No prod change. `influx.py` `0.20+ws.3`: the courtesy yield (DEC-0111) is removed; `lease_dir` is popped and ignored with one INFO line, because the thread takes `**site_dict` and the key would otherwise stop weewxd (prod's conf and rx-baseline still set it). `ops/nas_build.py` and its 26 tests deleted; `tests/test_influx_lease_dir_ignored.py` (5, positive-controlled). Rollout after DEC-0238's soak: pull + restart, then the owner deletes the key from both conf files; tag `influx-v0.20+ws.3` after merge.

## [S207b] — 2026-11-18 — #561 closed: the two unreachable frequency-band `else:` branches in `rtldavis.py` removed

- No prod change; baked on `dev`, ships with the next image. `__init__` already raises unless the band is EU, US or NZ, so the `if self.frequency in [...]` guards in the v13 and v12 channel-packet parsers were always true. Behavior identical. The rest of #561 landed in #567 (S193).

## [S207c] — 2026-11-18 — #553: RX campaign apparatus kept and labeled (DEC-0241)

- No prod change. `ops/rx_experiment.sh`, `weewx-rx-experiment.service` and `.timer` headers now say stand-down (DEC-0096), the NAS default versus marvin's `RX_BASE`, and reference copy (heartofgold owns the deployed unit). Retirement deferred to the gain-campaign decision.

## [S207a] — 2026-11-18 — DEC-0240: the starter config ships every uploader off (#587)

- No prod change; ships with the next minor image. Eleven uploaders ran on a new install's first start, not eight: OWM, Windy and WeatherCloud had no `enable` line, which weewx 5.5.2 reads as on (`get_site_dict` skips only `replace_me`). All eleven now carry `enable = false`; a comment in `[StdRESTful]`, one seed line and QUICKSTART say how to turn one on. `tests/test_starter_uploaders_off.py` pins them off in the starter and after seeding, positive-controlled; real weewx 5.5.2 confirms 11 → 0. Opus 5.5, no `/model` switch. A side session of S206; nothing rolled.

## [S206] — 2026-11-17 — DEC-0237 built: a lost dongle exits the container after three decoder exits (#579)

- No prod change; baked on `dev`, ships with the next minor image. `rtldavis.py`: `RtldavisDecoderFatal` (a plain `Exception`, so weewxd exits instead of retrying), `RTLDAVIS_EXIT_AFTER` (default 3, `0` off, junk falls back to 3 with a log line), a module-level consecutive count that any received packet resets and a stall never touches. 18 unit tests with positive controls (`tests/test_decoder_exit_after.py`; `conftest.py` resets the count per test). `scripts/exit_after_image.sh` runs a stub decoder in two containers: the default exited 1 after 121 s, `=0` ran five minutes through 6 decoder exits; `image.yml` runs it on both architectures. `.env.example` documents the setting. Gate: ruff clean, pytest 1060 passed / 27 skipped, mypy clean (115 files). Sonnet 5.5, no `/model` switch. Checks since 11-16 09:24 ET: no archive gap through 11-18 01:57 ET (the logs are in `/srv/docker/weewx/logs`, not under `weewx-data`); heartofgold has not posted the move's gap times on ops#440. Rolled S204.
- S206 then coordinated S207a–d as parallel sessions (#587, #561, #553, #558) and merged #590–#594 into `dev` in order, merging `dev` into each branch between merges (CHANGELOG and DEC rows: both sides kept). Upstream: the lheijst#15 follow-up was posted (the S38 comment had been posted 2026-07-13; memory had it as unposted).

## [S205] — 2026-11-16 — ops#457 closed for good: tier caps gated in CI (DEC-0239); MANIFEST 879 tok

- No prod change. The ops tier sweep already read `dev` green (MANIFEST 984 tok, S204's trim) with 16 tok of headroom. `MANIFEST.md` 3938 → 3518 chars: doc instance rows folded into class globs (`docs/*RUNBOOK*`, `docs/*-MIGRATION.md`, `*RESEARCH*`); coverage sweep green in fixture mode, empty-MANIFEST positive control reports 58 holes. DEC-0239: `tests/test_tier_caps.py` fails any PR whose BOOT or MANIFEST crosses the sweep's exact character cap (boundary positive-controlled, 4,000 passes, 4,001 fails). Green gate: ruff clean, pytest 1037 passed / 27 skipped, mypy clean (114 files). Opus 5.5 throughout, no `/model` switch. Rolled S202.

## [S204z] — 2026-11-16 — A dev/test receiver on Zaphod is planned (#586); the starter conf's enabled uploaders filed (#587)

- No prod change; nothing built, nothing changed on any box. `docs/ZAPHOD-DEV-RECEIVER-DESIGN.md` (PR #585, merged to `dev` as `90e58bc`) plans the receiver: WSL2 with Debian's Docker Engine in a dedicated distro, usbipd-win reachable from WSL only (it has no listen-address setting, so a single firewall rule on WSL's adapter and a Manual service), no secrets, uploaders disabled before the first start. The owner chose the purpose (a dev/test receiver, closing the "no drop-in dev receiver" gap) and the radio (the V4L, after DEC-0236). Hyper-V, VirtualBox/Vagrant and Docker Desktop are rejected with reasons. WSL's weak isolation is stated as an accepted residual. The DEC is assigned when the plan is accepted. An independent review was folded in, and the starter-uploader line was corrected (Wunderground, not OWM; DavisPressure inert per #451).
- #587: `weewx.conf.example` ships AWEKAS, CWOP, PWSweather, WOW, WOW-BE, Wunderground, Influx and OgoXe with `enable = true` and `YOUR_*` placeholders, and the entrypoint seeds then starts `weewxd`, so a first start runs them all. Found by reading, not run. Secret gate clean on both commits, positive-controlled with a planted token. Opus 5.5, no `/model` switch. Nothing rolled (a side session).

## [S204] — 2026-11-16 — #579 decided (DEC-0237); librtlsdr v2.0.3 decided with a prod soak first (DEC-0238); MANIFEST under cap

- No prod change. DEC-0237 (#579, posted there): the driver counts consecutive decoder exits (stall raises not counted, any packet resets, module-level) and at `RTLDAVIS_EXIT_AFTER` (default 3, `0` off) raises `RtldavisDecoderFatal`, a plain `Exception` weewxd 5.5.2 does not retry, so the container exits and its supervisor restarts it. Read from upstream weewxd 5.5.2. Prod logged no stall or `WeeWxIOError` 11-04 to 11-15; the 10-22 62 min outage was two RF-class stalls, not #579's shape. The Opus re-check dropped the Sonnet draft's "count stalls" rule, which would have restarted the container in exactly that outage.
- DEC-0238: osmocom's diff from our pin (`ae0dd6d...797f814`) touches the v3's path only through `65f0658`; the V4L code is gated on product strings the v3 never matches. `v2.4.0-v4l-test` verified on marvin (`librtlsdr.so.2.0.3`, driver sha = prod's) and will soak as `:marvin-live` for seven days, after marvin's physical move and before DEC-0236 (agreed with heartofgold on ops#440, their A5/A9). Branch `s202-v4l-test` pushed as the record.
- `MANIFEST.md` 4026 → 3938 chars (ops#457): the reviews row is a class row; coverage sweep green in fixture mode, positive control included. Gate read to 11-16 09:24 ET: a third time-gate drop (11-14 06:36:24 ET, +640 ms), no archive gap. Green gate: ruff, mypy (113 files), pytest 1034 passed / 27 skipped. Sonnet start; a bare `/model` to Opus for the two DECs, restored at close. Rolled S201.

## [S203] — 2026-11-15 — The NAS second-receiver run is pre-registered (DEC-0236, ops#440); readout `ops/ab_frames.py`

- No prod change. Opus 5.5 throughout, no `/model` switch. DEC-0236 (accepted by the owner in chat, both questions): the run answers whether the NAS + V4L stream can be a reference receiver, never V4L against v3. Both sides log every frame (`debug_rtld` 2 plus a scoped `user.rtldavis` DEBUG logger, DEC-0060; one prod live-config edit and restart in the burn-in, reverted after). A pass needs coverage of prod's frames ≥ 0.90, ≤ 1 byte disagreement per 10,000 paired slots, zero NAS stalls and restarts, peak memory < 200 MB; one arm at gain 372; 24 h burn-in, seven days. heartofgold's 5-point bar is kept as a secondary figure.
- `ops/ab_frames.py` + 17 tests (positive controls: the driver's own `data:` format, the offset step); six mutants killed, one of which exposed a real bug (a slot was classified from the wrong candidate). Found while writing the setup: the seeded config logs to `/var/log/weewx`, outside the data mount, so the NAS run needs a log bind mount. Posted on ops#440; PR #582. ROADMAP's V4L line notes DEC-0236. Green gate: ruff and mypy clean, 1034 passed, 27 skipped; secret gate positive-controlled (credential and identifier plants both exit 1). Rolled S200 to the archive.

## [S202] — 2026-11-14 — ROADMAP full reconciliation; the NAS's second stick is a V4L (ops#440): librtlsdr 2.0.3 test tags on Hub

- No prod change. Sonnet 5.5 throughout, no bare `/model`. ROADMAP reconciliation (due S202, on time): six lines fixed (#536's clear window and DEC-0230, phase 2's owed image and the V4L, phase 4's `BOOT.md` job number, the freeze row's #579 and USB-hang shapes, the banner, the guardrail); next check S212. No DEC logged.
- ops#440: the owner's second stick is an RTL-SDR Blog V4L (R828S), not a V4. The image's librtlsdr (osmocom v2.0.2+2) does not support it (generic R820T, "PLL not locked", a stall-and-retry loop); osmocom v2.0.3 does (`0204c9c`: the R828 VCO reference and the UHF input). Branch `s202-v4l-test` (local, unpushed) swaps the bundled librtlsdr for v2.0.3 and adds rtl_433 25.12, each pinned by commit and sha256. Built on marvin in `builds-v4l-test/` beside the live checkout, pushed with `marvinctl push`: `v2.4.0-v4l-test` (`b599bf27…`) and `v2.4.0-v4l-rtl433-test` (`ac19bbe2…`), amd64, not for prod. The V4L decodes on the NAS with the first. DEC-0235's "no image change" holds for a V4, not a V4L.
- `v2.4.0` starts as uid 0 with `--cap-drop ALL`, `--network none`, 256m (Mac, Simulator; heartofgold proved one device node on DSM). Ten ops#440 comments posted; two corrections owned there (the seed carries an Influx stanza at localhost; a V4L is not "a v3 on the bundled library").
- Gate read 11-12 19:43 to 11-13 23:10 ET: no `gate` line, no archive gap (3,296 stamps, largest step 60 s); the 11-07 drop was the positive control. The first AcuRite listens (11-14) decoded nothing. Green gate on the closeout tree: ruff clean, 1017 passed and 27 skipped, mypy clean (111 files), secret scan 0 with a planted positive control. The NAS A/B pre-registration is owed before the measured run. Rolled S199.

## [S201] — 2026-11-13 — loopjson 1.2.0 in prod (DEC-0234); V4 support and device pinning on `dev` (DEC-0235); ops#440 answered

- **Prod change:** `loopjson` 1.2.0. Tag `loopjson-v1.2.0` on `5da8171` published the zip, `check_contract.py` and the schema; `marvinctl pull` moved the tenant checkout `694938f`→`e2124d3` and `restart weewx.service` ran at 2026-11-12 22:42:25 ET. Verified: writer sha `8c2365d6…` = `dev`, log `LoopJsonWriter 1.2.0 (contract 1.2)`, both feed files pass the checker (17 keys incl. `windGust10_mph`), archive records continue, no traceback. Rides along inert: baked files (next image) and the monitor's message-only edit (next monitor restart).
- Opus 5.5 children on the owner's ask: S201b built DEC-0234 (PR #577, squash `5da8171`); S201a found the image's librtlsdr already drives a Blog V4 and that the Go decoder ignored `-d`, and built DEC-0235's devsel patch, `RTLSDR_DEVICE` and `doctor` listing (PR #578, squash `e2124d3`; baked, next image). Both ops#440 answers posted on the owner's go; #579 filed (dongle loss never exits the container). Both PRs merged on the owner's go after all checks passed.
- Gate read 11-11 22:35 to 11-12 19:43 ET: no `gate` line, no archive gap (1,269 records). Green gate on `dev`: 1017 passed, 27 skipped. Session start on Sonnet 5.5; a bare `/model` to Opus, restored at close. Rolled S198 and S198b to the archive.

## [S200] — 2026-11-12 — PR #575 (DEC-0233) landed; gate read to 11-11 22:35 ET; branches cleaned

- No prod change. Sonnet 5.5 throughout, no bare `/model`. PR #575's image and tests jobs had failed on a runner DNS error (`ports.ubuntu.com` unresolvable); `gh run rerun --failed` turned all seven checks green, and the owner's go merged it (squash `960107d`, 2026-11-12 08:51 ET). `s199-interfaces-spec` (remote, local, worktree) deleted after a clean-tree check: only `dev` and `main` remain. Rolled S197 to the archive; `BOOT.md` rewritten to 9,488 chars (ops#452 measured it at 2,649 tokens over the 2,500 cap).
- Gate read 11-10 19:45 to 11-11 22:35 ET: no `gate` line, no `rejecting implausible` or `unknown message type`, no archive gap (1,611 records, none over 90 s); the `Added` grep returned records, so the empty `gate` grep is a real zero.

## [S199] — 2026-11-11 — INTERFACES.md becomes a specification (DEC-0233, PR #575); #551 closed; branch cleanup

- No prod change. Sonnet 5.5 for the start and chores, then Opus 5.5 (owner's switch) for the decision. On the owner's go, DEC-0233 adopts the S197 audit's eight parts; parts 1 to 4 and 8 are written: `docs/INTERFACES.md` now specifies three surfaces (loop JSON, InfluxDB, and the SQLite archive as §3), a §0 table of rules and meanings, a row per field (only `dateTime` required; InfluxDB's 36 live fields as 17 contract, 12 written-optional, 7 diagnostics outside the contract), contract version 1.1 and one owner. The station history moved verbatim to Appendix A (checked by script); the old §1/§2 headings stay for the README anchors. Two audit claims corrected: `ET` is a per-record increment, and the loop file serves a cached `windDir` through calm until its TTL. ROADMAP P3 updated, with a `loopjson` 1.2.0 line for parts 5 to 7. PR #575 carries the change and this closeout; not merged.
- #551 closed with a comment on the owner's word (local `main` already equals `origin/main`). Deleted, all with merged PRs: nine `origin/` branches, four local branches and the S198b worktree; only `dev` and `main` remain.
- Gate read 11-10 19:45 to 11-11 08:55 ET: no time-gate drop and no archive gap (1440 of 1440 records on 11-10); the `Added` grep was the positive control. Rolled S196 to the archive. `BOOT.md` was over its 10,000-char cap (10,597); trimmed to 9,966, with job 6's carry-forward list moved verbatim to `BACKLOG.md`.

## [S198] — 2026-11-11 — Replied on weewx-packages#15 (CRC-valid gusts); DEC-0232 built by child S198b and merged (PR #573)

- No prod change. Opus 5.5. Issue #15 had nothing new since S197; posted a 109-word reply on the owner's go: ERR-0012 as a CRC-valid phantom gust, and the message-9 `windGust10` cross-check as a flag that discards nothing. `docs/UPSTREAM-THREADS.md` records it and cdavis289's diagnostics fork. On the owner's ask, started child S198b (Opus 5.5, medium, own worktree) for a `windGust10` SQLite column; design approved by the owner in its chat; PR #573 squash-merged 2026-11-11 08:28 ET after all CI checks passed. The prod migration and the dashboard ops note wait on the owner (`BOOT.md` job 00). Gate results since 11-10 19:45 ET not read. Rolled S195 to the archive.

## [S198b] — 2026-11-10 — windGust10 gets a SQLite archive column (DEC-0232); prod migration plan written, not run

- No prod change. Opus 5.5, a child session of S198. Design agreed in chat, then built: new installs create the column from `user.rtldavis.schema` (wview_extended plus `windGust10` `REAL` and its daily summary), which the Dockerfile writes into the starter config; ships with the next image. Prod needs no image or config, only `weectl database add-column windGust10` and a restart: owner-run plan in `docs/WINDGUST10-MIGRATION.md`, with `ops/windgust10_check.sql` to verify and `ops/backfill_windgust10.py` to copy InfluxDB's `windGust10_mph` (12,100 points since 2026-10-28 12:30 ET, read live through the proxy) into NULL cells only. The SQLite to InfluxDB backfills now carry the column. `tests/test_windgust10_archive.py`, with a real-WeeWX 5.5.2 CI step proving the image's schema and `add-column` give the same archive. Dashboard DEC-0442's adapter reads the column by `PRAGMA table_info` (helps); its planned `MAX(windGust)` fallback would re-admit ERR-0012, to raise via ops.

## [S197] — 2026-11-10 — INTERFACES generalization audit (P3); #563 finished; cdavis289's Go vs Python results read

- No prod change. Sonnet 5.5 for the start and chores, then Fable 5.2 (owner-named) for the audit. PR #572: `docs/INTERFACES-AUDIT-S197.md` answers ROADMAP P3's question, whether `docs/INTERFACES.md` is enough for a non-Davis WeeWX or CumulusMX producer. 16 findings, among them: the InfluxDB section has no field table (36 live fields, 19 documented nowhere, seven of those driver internals under borrowed column names); the loop table has no required or optional column and lists two keys prod never emits; the SQLite archive is a third surface that HLF reads and the document disowns; one NaN takes the feed "offline"; `writer` names an implementation, not a contract version. An eight-part decision is proposed, not logged: it needs the owner's go. Nothing was posted to another repo. S196's "no ROADMAP line is session-actionable until December" was wrong about this line. `MANIFEST.md` 3,483 chars, coverage sweep green.
- #563 finished and closed on the owner's word: 29 merged `origin/` branches, the `backfill-v2.0.20` tag and three merged local branches deleted. PR #571 (S196) merged 2026-11-10 19:44 ET; #572 merged `dev` and carries this closeout.
- Gate read 11-09 19:08 to 11-10 19:45 ET: no time-gate or burst-gate drop, no gap (1186 of 1186 records on 11-10), no watch line fired; uploader errors only (AWEKAS retries, two Windy 429s). cdavis289 posted the 72-hour results on 11-10 18:48 ET as weewx-packages/weewx-rtldavis#15: mean reception Python 99.851%, Go 99.558% over 1,186 five-minute intervals, on different dongles, with two Python sync losses; a dongle crossover is next. Summary in `docs/UPSTREAM-THREADS.md`. Rolled S194 and S194b to the archive.

## [S196] — 2026-11-09 — Status and roadmap evaluation; MANIFEST names the nine root modules again (ops#449)

- No prod change. Fable 5.2 (owner-named). Evaluation: prod healthy on v2.4.0, up 5 days; no `docs/ROADMAP.md` line is session-actionable until early December (its five open lines wait on hardware, a person, the 12-04 re-run, or have no done criterion). Found: ROADMAP is 97 KB with 349 lines of reconciliation log, open items sit under DONE and CLOSED headings, and the forward decisions (the December decoder A/B, Session C, the announcement, #558, #553) are in no roadmap line. A diet is proposed in `BOOT.md` job 0(e), not done.
- ops#449: S195's diet replaced nine root module names with a `*.py at the root` class row, which ops' coverage sweep does not accept (it wants a filename or an ancestor directory). The row names them again; `MANIFEST.md` 3,258 → 3,402 chars (~850 tok). Checked with the sweep's fixture hook: green, and the `dev` copy reproduces the 9-file hole.
- Gate read 11-08 21:14 to 11-09 19:08 ET: no time-gate drop, no gap (1440 of 1440 records on 11-08, 1149 of 1149 on 11-09 to 19:08), no watch line fired; uploader errors only (Windy and WOW 429s, one WU and one AWEKAS retry failure). PR #570 merged 11-09 00:13 ET; #550, #552, #554 and #559 were already closed with comments. Upstream threads unmoved since 10-29; cdavis289's #514 results not posted by 19:10 ET. Rolled S193 to the archive.

## [S195] — 2026-11-08 — Audit chores: #554 (MANIFEST under the cap) and #559 (wxcheck headers); stale S193 worktrees removed

- No prod change. Opus 5.5. PR #570: `MANIFEST.md` 4,506 → 3,258 chars (~815 tok), under the 1,000-token member cap, so OPS-DEC-0102's carry is no longer needed (#554). The two `ops/wxcheck.*` files get headers; the archive half pipes the repo copy through `marvinctl exec` over stdin and opens the database read-only (#559). The auto-mode classifier declined a live run of that route, so it is unexercised.
- The three S193 child worktrees held uncommitted edits byte-identical to `origin/dev` (PR #567 had landed them): removed with their branches, nothing lost.
- Gate read through 11-08 21:14 ET: no time-gate drop since 11-07, 1275 of 1275 records on 11-08. One `Go burst gate dropped a frame` pair at 19:50:07 ET (`240165B703014272` / `A48167B783014272`, +6 smp), kept per the watch. Every uploader failed together for about 30 s at 11:55 ET (an outbound blip, no gap). Rolled S192 to the archive.

## [S194b] — 2026-11-08 — CONSTANTS.md before its diet: the rewritten sections, moved verbatim (#550, DEC-0231)

- Everything below is the text `CONSTANTS.md` carried at `dev`@`8f01437` for the sections S194b rewrote (the header, Infra,
  Deploy layers with its live-config deviations, Release / rollback, Hardware / site). Secret hygiene and Git were unchanged
  and stay only in `CONSTANTS.md`. Headings are demoted two levels to fit this file; every other byte is as it was.
  The rewritten file keeps each row's current value plus one "before it" (DEC-0231).

**Always-load, tier 1.** Durable facts that almost never change. If something here changes more than
about once a quarter, it belongs in `BOOT.md` instead.

> **This file is self-sufficient by design (DEC-0063).** This repo is **public**; the shared
> `eaglehunt-ops/CONSTANTS.md` is in a **private** repo. A tier file that told its reader to go load
> a private repo would be a dead end for every external contributor — the population this repo has
> and the sibling repos do not. So the constants below are stated here outright. The ops file is an
> **owner-only supplement, never a prerequisite**, and its values are never quoted into this file.
#### Infra

**The container moved hosts 2026-08-28/29 (DEC-0118) — it now runs on `marvin`, not the NAS.** The
**InfluxDB followed on 2026-09-04 22:35 ET (DEC-0141, ops#270)** — the NAS now hosts **no weather
workload at all**. **ops#260 step 4 (2026-09-05) then retired what was left there:** marvin's NFS
export of `weewx-data` (MARVIN-DEC-0134, `nfs-server` disabled), the NAS-side compat path, the
stopped `influxdb` rollback container, and Container Manager itself. The old trees went into an
owner-only archive first (all re-verified S142). `nasctl` against the NAS reaches nothing weewx
runs or stores. This section got its
first pass at S105. **S144 re-verified the marvin rows** against live state: the tenant root, both
containers' user, image and mounts, the rollback images, and the unit's image tag. **Verify rows
against live infra before trusting them for anything operational** rather than assuming a
one-session update caught everything.

| Thing | Value |
|-------|-------|
| **marvin (prod host, since DEC-0118)** | Debian hypervisor · `<MARVIN_HOST>` · `<MARVIN_IP>` — self-service is `marvinctl --tenant weewx` (`marvin-weewx` alias, key live since 2026-08-29); the guarded `marvin-admin` alias remains for anything outside that scope |
| Tenant root (marvin) | `/srv/docker/weewx/` (owned `t-weewx`, mode `0750`) |
| Container | `weewx-rtldavis-v2` (now on marvin) — runs as `t-weewx` (996:986) via `--user` on the unit since DEC-0147 (S126); the published image itself stays root-by-default |
| NAS | Synology DS918+ · `<NAS_HOST>` · `<NAS_IP>` · SSH port `<SSH_PORT>` · user `<NAS_USER>` — hosts **nothing weewx runs** since 2026-09-04 (InfluxDB moved, DEC-0141), and **nothing weewx-related at all** since ops#260 step 4 (2026-09-05): no overlay mount, no `influxdb` rollback container, no Container Manager. `/volume1/docker/` holds only DSM system folders, and its `#recycle` is empty (verified S142) |
| **InfluxDB (marvin, since 2026-09-04 22:35:02 ET)** | `weewx-influxdb.service` in `/weather.slice` → container `weewx-influxdb`, image `influxdb:2.7.12` pinned `--pull=never`, `--user 996:986` (`t-weewx`), `-p 8086:8086` (LAN, like Foundation's was), trees `/srv/docker/weewx/influxdb/{data,config}`. Self-service lifecycle (`marvinctl --tenant weewx start/stop/restart/logs/inspect weewx-influxdb…`). Consumers reach it at `http://<MARVIN_IP>:8086`: weewx `[[Influx]] server_url`, dashboard `secrets/proxy.env` + `secrets/event-detect.env`. Runbook + as-run record: `docs/INFLUXDB-MIGRATION.md` |
| SSH / SCP (NAS) | `ssh -p <SSH_PORT> <NAS_USER>@<NAS_IP>` · `scp -P <SSH_PORT> -O` (capital `-P`; `-O` for the legacy protocol) |
| Real values | gitignored local-infra doc — never committed. **Needs a marvin entry added; not done as of S105** |
| Read-only NAS access | `nasctl` (`ps`, `logs <c> [N]`, `inspect`, `cat/ls/head/tail/sha/grep/conf`). Rides a read-only key; mutations refused by the box. **Marvin-side equivalent is `marvinctl --tenant weewx`** (same verb set plus `exec-ro`, DEC-0125) — live since 2026-08-29, not a gap |
| Docker binary (NAS) | **Gone.** Container Manager was removed at ops#260 step 4 (2026-09-05); `nasctl ps` answers `docker: command not found` (verified S142). Was `/usr/local/bin/docker`, not on the default PATH |
| Project root, real (marvin) | `/srv/docker/weewx/` |
| Project root, NAS-side compat path | `/volume1/docker/weewx-rtldavis/` — **retired 2026-09-05** (MARVIN-DEC-0134). marvin no longer exports `weewx-data` and the path no longer exists on the NAS (verified S142). The dashboard's `eh-proxy` and HLF's `hyperlocal-forecast-api` now read marvin's tree through same-box bind mounts: `eh-proxy` mounts only `weewx-data/feed` since 2026-09-27 23:20:56 ET (`eaglehunt-ops#348`, DEC-0202, MARVIN-DEC-0183), HLF only `weewx-data/archive` |
| Live config | `<project root>/weewx-data/weewx.conf` (bind-mounted; gain/ppm edits need only a restart) — path convention unchanged, host behind it did not |
| Container venv user files | `/opt/weewx-venv/lib/python3.14/site-packages/user/` |
| Loop-JSON output | `/opt/weewx-data/feed/loop-data.txt` plus `feed/current.json` (in container) since 2026-09-27, a live-config deviation (DEC-0202, table below). The code default is still the `weewx-data` top level. No copy or link of either file remains there: the transition's temporary symlinks were removed at 23:26:57 ET, closing `eaglehunt-ops#348` |
| Missing tools | NAS: no `bc`, `tmux`, `screen` — use bash integer arithmetic and `nohup`. **Marvin: moot for this tenant.** The tenant key has no host shell, and host paths like `/usr/bin` are outside its read scope (S144), so work runs through `marvinctl` verbs or inside the container (`marvinctl exec`, venv `python3`) |

#### Deploy layers — the single most expensive thing to get wrong

**The driver is BAKED into the image; the config is MOUNTED. They are exact inverses (DEC-0031 /
DEC-0046).**

| Layer | Wins in prod | The silent no-op |
|---|---|---|
| Driver (`rtldavis.py`), `pressure_service.py`, **`dewpoint_service.py`** (verified S94), `owm.py`, `windy.py` and their shared base **`rest_site.py`** (added S180, #507: Dockerfile COPY + `.dockerignore` + a smoke step; on `dev`, in no image until v2.1.1) | the **image** | an `scp` to `weewx-data/bin/user/` does nothing — needs a rebuild |
| `weewx.conf` and other mounted config | the **mount** | an image rebuild does nothing — needs a live edit **on marvin** (since DEC-0118; was the NAS through S104). The old NAS-side path is gone (export retired 2026-09-05, MARVIN-DEC-0134), so marvin's tree is the only copy |
| `influx.py` | mounted → `scp` **is** correct | — |
| **`loop_json_writer.py`** (verified S85) | the **mount** — `<project root>/loop_json_writer.py`, bind-mounted `ro` over the venv copy | **an image rebuild does nothing** — the Dockerfile never `COPY`s this file. Deploy = `scp` to the **project root** + restart. **The copy in `weewx-data/bin/user/` is a DECOY**: it is not the mount source and editing it changes nothing |
| **`ogoxeUploader.py`** (verified S104) | the **mount** — but its source is **`weewx-data/bin/user/ogoxeUploader.py`**, the very directory that is a decoy for `loop_json_writer.py`. Two adjacent rows, opposite truths: check the source path per file, never carry one file's answer to another | an image rebuild does nothing — the Dockerfile never `COPY`s this file either. Deploy = `scp` to **`weewx-data/bin/user/`** + recreate |
| `sortedcontainers` (verified S104) | the **mount** — a whole-**directory** `ro` bind, not a per-file one | **no repo copy exists**: this is a vendored third-party package pinned by the mount, so there is no `dev` version to diff it against. "In sync with `dev`" is undefined here — don't report it as either |
| **`weewx_monitor.py` — host-side daemon, NOT in the container** (verified S119; deploy path changed S129) | the **file at `/srv/docker/weewx/weewx_monitor.py`**, run by `weewx-monitor.service` in `/weather.slice` | **A merge no longer "does nothing" — the tenant root became a real `dev` checkout at S129 (DEC-0150, ops#257), so a routine `marvinctl pull` now DOES update this file's on-disk bytes for any commit that touches it.** What still doesn't happen automatically is the **process** picking it up: the daemon reads the file at its own startup only, so a `pull` alone leaves old code running until `marvinctl --tenant weewx restart weewx-monitor.service` (self-service, no owner gesture needed anymore — the old owner-run curl+`sudo install` transport is retired). This makes the deploy a **two-step, both self-service**: `pull`, then a deliberate `restart` once the on-disk change is actually meant to go live — don't restart reflexively just because `pull` touched the file. Unit-file edits (`/etc/systemd/system/weewx-monitor.service`, root:root) are still owner-run + `daemon-reload` — that boundary is unchanged, it's file-content deploy that moved. Verify by comparing on-disk sha to `dev`'s tip, start time after file mtime, and the `Remedy armed:` startup line |

**Verify, don't recall** — an `inspect` of the live `weewx-rtldavis-v2` container lists the per-file
bind mounts explicitly and is the authoritative answer for any file. **`nasctl inspect
weewx-rtldavis-v2` no longer reaches it** (DEC-0118 — the container isn't on the NAS anymore); the
self-service equivalent is **`marvinctl --tenant weewx inspect weewx-rtldavis-v2`**, live and
working (verified 2026-09-02). S85 found `loop_json_writer.py` missing from this table entirely
while being mounted, which would have made a change "ship" with an image cut and silently do
nothing — DEC-0046's exact failure; keep using the self-service path above to re-verify this table
rather than assuming a past session's pass still holds.

**Ask "which layer actually wins in prod?" for every file, every time.** A previous session's answer
about a *different* file proves nothing about this one.

##### Live-config deviations from stock — host-only, no repo artifact (DEC-0070)

`weewx.conf` is mounted and **never committed** (DEC-0012), so anything set in it exists only on the
live host (marvin, since DEC-0118 — was the NAS through S104), with no CI and no diff to notice. **A
container recreate from a stock config silently reverts these.** Re-apply and re-verify after any
recreate. **All six rode the direct file copy at cutover** (unverified this session whether a
`weewx.conf.rx-baseline`-equivalent snapshot exists on marvin — the NAS's `restore_baseline`
mechanism is `ops/rx_experiment.sh` tooling that has not itself moved yet, `BOOT.md` job 2).

| Setting | Value | Why |
|---|---|---|
| `[DatabaseTypes][[SQLite]]` → `timeout` | **30** | weedb defaults to **5 s** (`weedb/sqlite.py:136`). At 5 s a reader holding the lock six seconds cost a CRITICAL + weewx's hardcoded 120 s wait + restart ≈ **5–10 min outage**. 30 s stays under the 60 s archive interval so records can't pile up. **Permanent** — WAL was tried and abandoned (DEC-0071), so this is the fix, not an interim |
| `[DatabaseTypes][[SQLite]]` → `[[[pragmas]]] journal_mode = DELETE` | **subsection, not a scalar** | Re-pins `delete` on every connection so an accidental WAL flip can never again silently strand a reader on a stale snapshot (DEC-0071). **weedb iterates `pragmas` as a MAPPING** — the scalar spelling `pragmas = journal_mode = DELETE` parses as a string, and iterating it raises `TypeError: string indices must be integers`, which crash-loops weewxd. It cost ~6 min of prod on 2026-08-06 |
| `[StdCalibrate][[Corrections]]` → `radiation` exact-code zero | DEC-0080 line, verbatim from `weewx.conf.example` | Zeros the VP2+ diode floor (`sr_raw=1` ≈ 1.758 W/m²) every dark minute. Applied 2026-08-11 (S73), **also written into `weewx.conf.rx-baseline`** — `restore_baseline` copies that snapshot over the live conf at every campaign abort/end, so a live-conf-only apply would be silently wiped (hazard found at apply; BOOT's original steps missed it). Verify after any recreate from stock **and** confirm dark hours read 0 (if 3.516 shows, extend per-code) |
| `[StdCalibrate][[Corrections]]` → `UV` two-code zero | DEC-0200 line, verbatim from `weewx.conf.example` | Zeros UV's dark floor, which lands on **two** codes: `uv_raw=2` (0.04, ~97% of dark minutes) and `uv_raw=1` (0.02, ~3%, in runs). The window `0.01 < UV < 0.05` holds exactly those two codes. Applied 2026-09-27 17:39:57 ET (S141) to the live conf **and** the tenant-root `weewx.conf.rx-baseline`, same both-files form as the radiation row. Verify after any recreate from stock that dark hours read UV 0. If any other code shows up in the dark, extend per-code; never turn the window into a threshold |
| `[DavisPressure]` → `fetch_interval` | **300** (applied S101/DEC-0113 at the v2.0.14 build event, verified live) | WeatherLink v2's documented ceiling is 1,000 calls/hour + 10/s; 300s uses ~1.2% of quota. Cuts the archived barometer from a 60-min sample-and-hold staircase to a 5-min one (#144 item 3) |
| `[Rtldavis]` → `cmd` gain | **372**, re-tested and holding as of DEC-0125 (S111). DEC-0118's cutover incident originally left it at 372 by accident (an unrelated USB controller, not gain); Campaign C then re-tested 372 vs DEC-0115's Foundation-adopted 496 at marvin's own RF position under a properly-powered design, and **496 did not clear the 2.0-pt adoption bar** (+1.16 pts, DEC-0059/DEC-0069). DEC-0115 stands for Foundation's own siting — this is a separate finding that the answer doesn't transfer to marvin, not a correction of it. 372 is no longer "provisional-by-accident"; it is measured-and-unbeaten at this site pending a longer multi-day campaign (`BACKLOG.md`) |
| `[[Influx]]` → `server_url` | **`http://<MARVIN_IP>:8086`** since 2026-09-04 22:40:42 ET (DEC-0141; was Foundation's IP from DEC-0118, `http://influxdb:8086` before that). **Also set in `weewx.conf.rx-baseline` at the tenant ROOT** (`/srv/docker/weewx/`, not `weewx-data/`) — a campaign `restore_baseline` would otherwise point the writer back at the dead Foundation port | The InfluxDB host move. The `.rx-baseline` edit is the DEC-0080 hazard shape: two copies of one setting, one of which silently overwrites the other |
| `[[Influx]]` → `lease_dir` | **`/nas-lease`** (in-container path, added S101/DEC-0111 — unchanged by the host move; **moot since DEC-0141**: weewx has no NAS I/O left to yield) | Points `influx.py`'s NAS-LEASE courtesy-yield at a mount. **On marvin this is a deliberately empty local directory (`MARVIN-DEC-0063`), not a live share of the NAS's real lease file** — the courtesy-yield is a permanent no-op until cross-host lease sharing is built (`BOOT.md` job 7). On the NAS through S104 it was `-v /volume1/docker/nas-lease:/nas-lease:ro`, a live bind. Either way, absent/broken silently disables the yield — the mechanism fails open by design, never errors |
| file modes the non-root container needs | `archive/weewx.sdb` owner-writable (was `r-x------`), `logs/weewx.log` owned 996:986 | DEC-0147: a root-written file in the tree is unwritable for the container once it runs as 996; these two are the known ones (the rest are tmp+rename or read-only). A recreate that leaves a root-owned hot `weewx.sdb-journal` blocks the DB open — see DEC-0147 |
| config backups + the live conf's mode | live `weewx.conf` **0600**. Every backup goes in **`weewx-data/conf-archive/`** (dir **0700**, files 0600), never loose beside the live conf (DEC-0201, S142) | `weewx-data` was bind-mounted whole into another tenant's container (the dashboard's `eh-proxy`, uid 994), which read it as *other*. Since 2026-09-27 it mounts only `feed/` (DEC-0202), and this rule stays as defense in depth. **Any `weectl` run that rewrites the conf breaks this twice** (`weecfg.save()`): it renames the old conf to `weewx.conf.<timestamp>` beside the live one, and writes the new live conf at the process umask (0644). After one, `chmod 0600` the live conf and move the timestamped copy into `conf-archive/` |
| `[LoopJsonWriter]` → `path`, `current_path` | **`/opt/weewx-data/feed/loop-data.txt`** and **`/opt/weewx-data/feed/current.json`** since 2026-09-27 22:56 ET (DEC-0202, S143). **Also in the tenant-root `weewx.conf.rx-baseline`** | `feed/` is the only part of `weewx-data` that `eh-proxy` (994:984) mounts, since 2026-09-27 23:20:56 ET (MARVIN-DEC-0183). **Rules for `feed/`:** keep the dir 0755 and the two files `o+r`. Never delete or recreate the directory while `eh-proxy` runs, because a directory bind pins its inode; only rename files into it. It must exist before any `eh-proxy` start, or dockerd creates it root:root and the 996 writer can't write there. A recreate from a stock conf drops the section and silently moves the feed back to the top level, where the narrowed proxy can't see it |
| `[LoopJsonWriter]` → `extra_fields` | **`windGust10`** (S177: edited 2026-10-28 12:20 ET, live since the 15:40:40 restart). **Also in the tenant-root `weewx.conf.rx-baseline`** (added S177) | #481 / DEC-0224: puts the 10-minute gust in `loop-data.txt` and `current.json` as `windGust10_mph`. A recreate from a stock conf drops it and the feed silently loses the field, while the driver keeps computing it |

#### Release / rollback

| Thing | Value |
|-------|-------|
| Prod image | **`:v2.4.0`** since 2026-11-04 18:36:38 EST (S190, DEC-0229): the Go arrival-time gate (`patch/rtldavis-timegate.patch`, `-tolerance` default 100 ms) and the driver's counter for it, banner `0.20+ws.10`; image index `82220200…`, built on marvin from `dev`@`694938f`, baked driver sha `7b6fb60a…` = `dev`'s; 2 records lost to the hop re-acquire, first record after the restart 18:39:00 EST. Before it, **`:v2.3.0`** since 2026-11-01 11:31:49 EST (S185, DEC-0228): `ENTRYPOINT` dispatch (`doctor`, `weectl`, passthrough; the default path unchanged), `doctor.py`, the informational `HEALTHCHECK` on `weewx.log` (600 s; the unit has no restart-on-unhealthy), and `WEEWX_DRIVER=simulator` at seed time; image index `71c201b6…`, built on marvin from `dev`@`6f6002a`, baked driver sha `1c21f144…` = v2.2.0's (banner stays `0.20+ws.9`); first record after the restart 11:34:00 EST. Before it, **`:v2.2.0`** since 2026-10-31 10:51:42 EDT (S184, DEC-0227): phase 6's first-run seeding, the startup summary line, `HOME=/tmp` and `BIAS_TEE=0` as image defaults, plus S180's baked changes (#506, #507, #509); image index `0a790696…`, built on marvin from `dev`@`9e678fd`, baked driver sha `1c21f144…` = `dev`'s; first record after the restart 10:54:00 EDT. Before it, **`:v2.1.0`** (`6e10c71b…`) from 2026-10-28 15:40:40 EDT (S176). Before it, **`:v2.0.21`** since 2026-10-26 18:16:14 EDT (S169): #451, #458 (CRC counter, log-only), #456's init grace, DEC-0218's rain recovery, #468, audit 15 and #474's Dockerfile change; image `5ca44ede…`, built on marvin from `dev`@`c9c5934` (the first build, at `339f764`, was discarded: it had no importable `user.influx`, DEC-0219's correction). Baked config sha `f67762d9…` (v2.0.20: `ee62b7a2…`; only the Influx placeholders differ). Before it, **`:v2.0.20`** since 2026-10-06 22:15:14 EDT (DEC-0209): `pressure_service.py` injects WeatherLink's `bar_absolute` as `pressure`, and nothing else changed (of the seven baked modules only that file differs from v2.0.19, sha `90f8d5b4…` = `dev`'s; image `f617c9ca…`), built on marvin from `dev`@`9a86c97`; the first fetch after the restart logged `station pressure 29.534` at 22:17:19. Before it, **`:v2.0.19`** ran from 2026-10-02 00:18:38 EDT (DEC-0208): weewx 5.5.0 → 5.5.2 and nothing else (the Go binary and the five baked modules are sha-identical to v2.0.18; image `e1828402…`), built on marvin from `dev`@`fee78e3`; the rapidfire thread now posts to `rtupdate.wunderground.com`, confirmed live. Before it, **`:v2.0.18`** ran from 2026-09-29 16:37:37 EDT (DEC-0206): DEC-0205's driver and uploader fixes (#402's slot-count seed, #405's rain in millimeters), driver banner `0.20+ws.6`. Built on marvin from `dev`@`4fd9039` in 13 s, because BuildKit reused v2.0.17's cached layers: the Go binary and the baked `weewx.conf` are byte-identical, and exactly four baked files differ (`rtldavis.py`, `owm.py`, `windy.py`, and a comment in `influx.py`). The image is `7feeda50…`. The first real archive record came 3.4 min after the restart, after a two-minute gap while the hop re-acquired. Before it, **`:v2.0.17`** ran from 2026-09-28 13:32:39 EDT (DEC-0204): DEC-0203's driver half plus S126's GPLv3 notice (#327), the first build from the tenant-root checkout itself (`marvinctl build /srv/docker/weewx` at `dev`@`f255efb`), behind the `.dockerignore` allowlist (a 217 kB context). Its image is `621710f7…`, and its baked `rtldavis.py` is the only Python file that differs from `:v2.0.16`. Before that, **`:v2.0.16`** ran from 2026-09-03 20:29:06 EDT (DEC-0138) — built **on marvin** (`marvinctl build`, self-service) from `origin/dev`@`73acc3d` (no longer an ancestor of `dev`; its rewritten equivalent is `3bc49e3`, with identical driver-layer files, S144), carrying #317's slot-count denominator (DEC-0137). Tree transport was the same one-off owner-authorized `git archive` → `scp` → `sudo tar` extraction DEC-0136 used — historical fact for this build; **ops#257 closed S129** (DEC-0150), so the next build no longer needs this mechanism, see "Release mechanics" below. Cutover outage **31s** (same-host container recreate, not a rebuild wait). Before it, `:v2.0.15` ran from 2026-09-03 07:17:53 EDT (DEC-0136), carrying the dupgate patch (DEC-0135). Driver banner `0.20+ws.5` unchanged across both · **Runs as `t-weewx` (996:986) since 2026-09-06 13:12:05 EDT** (DEC-0147, a unit `--user` flag — image bytes unchanged, MARVIN-DEC-0140) |
| Docker Hub | **`:v2.4.0` (S190, 2026-11-06): the multi-arch index `sha256:2b146586…` (amd64 `82220200…` = prod's index, arm64 `e986aae1…` from CI run 42176160813), joined with `join_multiarch.sh --apply`.** The amd64 half was again pushed by the owner at a terminal: the classifier refused the session's `marvinctl push`, while the session's `--apply` passed on the owner's go. **`:latest` = `:v2.4.0` since 2026-11-06 01:52 ET**, moved by the owner at a terminal with `docker buildx imagetools create` (the same index digest, verified). Before it: **`:v2.3.0` (S185, 2026-11-01): the multi-arch index `sha256:03f3c891…` (amd64 `71c201b6…` = prod's index, arm64 `c0d54664…` from CI run 41328042463), joined with `join_multiarch.sh --apply`.** The amd64 half was pushed by the owner at a terminal (`marvinctl --tenant weewx push …:v2.3.0-amd64`): the desktop app's auto-mode classifier refused that push twice, the session's own permission-mode switch, and the `:latest` move, all as `Create Public Surface` (not the Class C guard; a session can still build, tag, join and release). **`:latest` = `:v2.3.0` since 2026-11-01 12:25 ET**, moved by the owner at a terminal with `docker buildx imagetools create -t …:latest …:v2.3.0` (the same index digest, verified). Before it: **`:v2.2.0` and `:latest` (S184, 2026-10-31): the multi-arch index `sha256:3f580af7…` (amd64 `0a790696…` = prod's index, arm64 `6fd89b33…`), joined with `join_multiarch.sh --apply`; `:latest` moved to it at the owner's word.** Before it: **`:v2.1.0` (S176, 2026-10-28): the multi-arch index `sha256:881e6c43…` (amd64 `6e10c71b…` = prod's index `6e10c71b…`, arm64 `f74f17b3…`), joined with `join_multiarch.sh --apply`; `:latest` stays `:v2.0.20`.** Before it: **`:v2.0.21` (S169, 2026-10-26): the multi-arch index `sha256:e2177ffc…` (amd64 `2488d235…` = the amd64 manifest inside prod's index `5ca44ede…`, arm64 `3f929d6f…`), joined with `join_multiarch.sh --apply` after `:v2.0.21-amd64` (= prod) and CI's GHCR arm64; `:latest` stays `:v2.0.20` until the owner moves it.** Before it: **From DEC-0215 (S156) a release tag is multi-arch:** marvin pushes `:vX.Y.Z-amd64` (index digest = prod's image ID, checked index-to-index as below), CI pushes `ghcr.io/…:vX.Y.Z-arm64`, and `scripts/join_multiarch.sh` joins them into `:vX.Y.Z`, whose linux/amd64 entry must equal the amd64 manifest inside prod's index (manifest-level, never index-level, on a multi-arch tag). **The v2.0.20 backfill ran 2026-10-17 18:41 ET:** `:v2.0.20` and `:latest` are the multi-arch index `sha256:4e9d840b…` (amd64 + arm64), and `:v2.0.20-amd64` is `sha256:f617c9ca…`, prod's index digest; the `backfill-v2.0.20` trigger tag is gone (Hub tag list, checked S156). Every tag older than v2.0.20 is amd64-only. **`:v2.0.20` since 2026-10-06 22:19 ET** (`marvinctl push`, S150; Hub's digest `sha256:f617c9ca…` equals prod's index digest). Before it, **`:v2.0.19` since 2026-10-02 00:31 ET, pushed with `marvinctl --tenant weewx push` (S149): the first real use of the verb, exit 0, no owner gesture beyond the in-chat go** (weewx's manifest carries `publish = weatheredscientist/weewx-rtldavis` since 2026-09-04, MARVIN-DEC-0115). Hub's digest `sha256:e18284026b8f…` equals prod's index digest. A tag that exists remotely is refused server-side and `:latest` is owner-route only, so the old save/scp/load/push path below is retired. **Before it, `:v2.0.16` since 2026-09-04 11:30 ET**, pushed by **S122 as ops#265's one-off stopgap, DEC-0078's own pattern:** owner-run `docker save` as root on marvin (`ssh marvin-sudo`, Touch-ID-gated — a raw `sudo -v` over ssh hung first, ops#266) → tarball fetched to the laptop → `docker load` → `docker push` **from the laptop**, which holds the Hub login. Not via `marvinctl` (its `push` verb is not installed yet). S122 verified the digest but recorded none of this in BOOT/CHANGELOG (S123 backfilled). **Verified byte-identical to prod:** Hub index digest `sha256:1a9daeb6…` = marvin's container `Image` id; amd64 manifest `sha256:badd5056…` = its `ImageManifestDescriptor`. Marvin runs the **containerd image store**, so its image IDs are index digests — compare index-to-index, never config-digest-to-`Image`, or an identical image looks like a mismatch (S123). **`:latest` = `:v2.0.20` since 2026-10-06 22:52 ET** (S150; it had sat at `:v2.0.13`, `4cfc7fb9…`, since 2026-08-21). The owner route for `:latest` is now measured: `docker buildx imagetools create -t …:latest …:vX.Y.Z` from the laptop retags registry-side, no pull, same index digest — after a fresh `docker login` (the stored credential had gone read-only: `insufficient_scope`). Moving it stays the owner's gesture after prod proof (DEC-0078). `:v2.0.14`/`:v2.0.15`/`:v2.0.17`/`:v2.0.18` never pushed (superseded by `:v2.0.19`). Check Hub, not this row: `curl -s https://hub.docker.com/v2/repositories/weatheredscientist/weewx-rtldavis/tags` |
| Rollback (image) | **`:v2.3.0-prod-pre-v2.4.0`** (`71c201b6…`, the prior prod image; drops the time gate and banner `ws.10`), then `marvinctl tag` it to `:marvin-live` and `restart weewx.service`. `-tolerance 0` in the live `cmd` plus a restart turns the gate off with no image change. Older: **`:v2.2.0-prod-pre-v2.3.0`** (`0a790696…`; drops `doctor`, the health check and the dispatch, nothing prod's start path uses), then `marvinctl tag` it to `:marvin-live` and `restart weewx.service`. Older: **`:v2.1.0-prod-pre-v2.2.0`** (`6e10c71b…`; drops the seeding and the startup line). Older: **`:v2.0.21`** (`5ca44ede…`) or `:v2.1.0-predeploy` (`a1e6e94c…`) are local on marvin; `marvinctl tag …:v2.0.21 …:marvin-live` then `restart weewx.service` (drops the burst gate and `windGust10`). Older: **`:v2.0.20`** (`f617c9ca…`, the prior prod image) is local on marvin; `marvinctl tag weatheredscientist/weewx-rtldavis:v2.0.20 weatheredscientist/weewx-rtldavis:marvin-live`, then `restart weewx.service` (it drops the CRC counter and the init grace). Older: `:v2.0.19` (`e1828402…`, the prior prod image) is local on marvin, as are `:v2.0.18` (`7feeda50…`), `:v2.0.17` (`621710f7…`) and `:v2.0.16` (`1a9daeb6…`, re-verified S146 with `marvinctl check-image`); `:v2.0.15` and `:v2.0.14` were present at S144. `:marvin-live` resolves to `:v2.0.20`'s ID. A rollback is `marvinctl tag weatheredscientist/weewx-rtldavis:v2.0.19 weatheredscientist/weewx-rtldavis:marvin-live`, then `restart weewx.service` — and it puts `pressure`/`altimeter` back on the derived path (DISC-0002 gets a second boundary if so). `:v2.0.13` on Docker Hub, `:v2.0.12` one step further back · the DEC-0147 user change is a unit-flag revert (marvin gesture), not a retag — the image bytes did not change |
| Rollback (host) | **Decommissioned 2026-09-02** (owner call — Foundation can't run without a dongle regardless): the exited `weewx-rtldavis-v2` container was removed (`docker rm`) on Foundation. **Not** a rollback net anymore: at ops#260 step 4 (2026-09-05) the project dir was archived owner-only and deleted, and Container Manager was removed. A Foundation revert would now mean reinstalling Docker, restoring the tree from that archive and moving the dongle back (verified S142) |
| Prod baseline tag | **`prod-baseline-20261104`** — the v2.4.0 promotion (S190). Before it: **`prod-baseline-20261101`**, the v2.3.0 promotion (S185, PR #530, `main` = `fe3761a`). Before it: **`prod-baseline-20261031`**, the v2.2.0 promotion (S184, PR #523). Before it: **`prod-baseline-20261028`**, the v2.1.0 promotion (S175, PR #498). Before it: **`prod-baseline-20261026`**, the v2.0.21 promotion (S169). Before that: **`prod-baseline-20261006`** — the v2.0.20 promotion (S150): `main`'s tree equals `dev`'s at that merge. Before it `prod-baseline-20260904` (`main` = `4adb07c`, the v2.0.16 promotion via PR #324, S122) and `prod-baseline-20260811` (`1cc9605`, v2.0.13 via #161). This row read "20260811, still current" from S101 to S150 — stale by one promotion; `git tag -l 'prod-baseline-*'` is the check, not this row |
| Driver banner | **prod runs `0.20+ws.10` since `:v2.4.0`** (S190). Before it: `0.20+ws.9` from `:v2.2.0` (S184). `0.20+ws.8` from `:v2.1.0` (S176), `0.20+ws.7` from `:v2.0.21` (S163). **prod runs `0.20+ws.6` since `:v2.0.18`** (S145's #406 bump). `:v2.0.13` through `:v2.0.17` all reported `ws.5` although the driver changed in most of them. The banner doesn't identify a build: the running image ID and the baked driver's sha do (`marvinctl exec weewx-rtldavis-v2 -- sha256sum <venv user dir>/rtldavis.py`) |
| Build host | **marvin, natively** (Ryzen 9700X, amd64): `:v2.0.15` to `:v2.0.20` were built there with `marvinctl build` (DEC-0136, DEC-0138, DEC-0204, DEC-0206, DEC-0208, DEC-0209). Since `:v2.0.17` the context is the tenant root itself, behind `.dockerignore`. **BuildKit's cache persists between builds there:** `:v2.0.18` took 13 s, reusing every layer above the first changed `COPY` (the Go binary and the venv are reused, not rebuilt), while the minimal stage's `apt-get` layer re-runs each time, so system packages float with the build date. A build log from a cached run says nothing about the dupgate patch or the upstream tarball. The NAS was the build host before DEC-0118 (DEC-0078), because the arm64 laptop's linux/amd64 cross-build fails (tar ENOSYS under emulation). A NAS build was verified by the explicit `BUILD-EXIT` marker in `build.log`, never a pipeline exit |
| Release mechanics | **Self-service since 2026-09-07 (S129, DEC-0150, ops#257 limb 1).** `/srv/docker/weewx` is now a real `dev` checkout (`origin` = the SSH deploy-key URL, `MARVIN-DEC-0144`) — `marvinctl --tenant weewx pull` fast-forwards it, verified live end-to-end (not just CoffeeRadar's unproven precedent). Build/deploy is `marvinctl pull` → `marvinctl build /srv/docker/weewx -t …:vX.Y.Z` → verify the image with `exec-ro` → `marvinctl tag …:vX.Y.Z …:marvin-live` → `marvinctl restart weewx.service` (DEC-0204). The context is the tenant root, and `.dockerignore` admits only the Dockerfile's COPY inputs. **Not `set-image`:** the unit runs the floating own-tag `:marvin-live` under `--pull=never` (MARVIN-DEC-0109/0116, per the unit file's own comment), and `/etc/marvin/deploy.d/weewx/` is empty (verified S144). `kill` → `rm` → `run` semantics unchanged (never `compose up`; `docker-compose.yml` remains decorative). The one thing `pull` does **not** safely cover yet: `weewx_monitor.py` is git-tracked at the tenant root but runs as a host daemon read directly off disk (`weewx-monitor.service`, not rebuilt) — a routine `pull` **will** update this file's on-disk bytes for any future merge that touches it, but the running process won't see the change until `weewx-monitor.service` is explicitly restarted. **Reconciled same session (S129):** diffed the pre-swap deployed copy against `dev`'s tip — comment/docstring text plus one email-summary string correcting stale #317 wording, zero functional change — adopted `dev`'s tip and restarted `weewx-monitor.service`; sha now matches `dev` exactly. Old deployed copy kept as `weewx_monitor.py.pre-reconcile-20260907`, not deleted |

#### Hardware / site

Davis 6263 VP2+ ISS · RTL-SDR Blog v3 · 915 MHz vertical · ~150 ft through walls. **LNA (bias-tee)
currently OUT** — see timeline below, do not assume it's inline. Reception is **noise-floor
limited on Foundation's own siting** (~150 ft through walls, above) — **this changed 2026-08-28/29
when the receiver moved to marvin**, a measurably closer position with fewer walls (DEC-0118); the
figures below are Foundation's own measured history and should not be assumed to transfer.

**Gain running now: 372, re-tested and holding at marvin's position (DEC-0125, S111).** DEC-0115
adopted **496** on Foundation's siting: measured **74.83%, sd 8.47** at gain 496 on the clean
32/32-block Campaign B square (superseding the older "73.3%, sd 4.67" figure, which was gain 372's
on the same siting — DEC-0059). 372 ended up running post-migration by accident — a same-night
incident (the actual cause was unrelated — a USB controller, not gain) — but Campaign C then ran the
proper same-position re-sweep `BACKLOG.md` had queued, and **496 did not beat 372 by DEC-0059's
2.0-pt bar** (+1.16 pts, per-minute freeze-aware metric). DEC-0115 is still the right call for
Foundation's own data; it simply doesn't transfer to marvin's closer, fewer-walls position.
Foundation's reproducible ~2-pt dip at **hours 07 and 19** was a property of that site — marvin's own
morning notch instead runs **hours 07–09, 2–3.5 pts** (found pre-registering Campaign C), so treat
either site's dip shape as local, not universal. Both notches were measured on the pre-v2.0.16
metric. Under #317's slot-count denominator, hours 07–09 read 99.9% (S144), so the notch no longer
shows.

##### Hardware timeline

| Date | Change |
|---|---|
| 2026-05-01 | Station operational |
| 2026-05-16 | Dedicated 915 MHz antenna installed |
| 2026-05-27 | LNA ordered |
| ~2026-06-01 | LNA activated (bias-tee voltage) |
| 2026-06-16/17 | 6410 hall anemometer replaced |
| 2026-08-02 | LNA removed (mid-ERR-0005; DEC-0081/DEC-0083) |
| 2026-08-23 | RF gain 372 → 496 adopted, Campaign B's result (DEC-0115) |
| 2026-08-28/29 | **Receiver relocated: NAS ("Foundation") → marvin (DEC-0118).** Closer, fewer walls — a new siting, not a tuning change. Gain reverted to 372 mid-incident |
| 2026-08-30/31 | Campaign C: same-position re-sweep of 372 vs 496 — 496 does not clear the adoption bar at marvin (DEC-0125). Gain holds at 372 |
| 2026-09-07 | RTL-SDR moved from USB port `7-1.2` to `5-1` (owner, 22:31; the stale container device view is DEC-0154). Reception unchanged: 99.9% mean at both ports, hour for hour within ±0.4 pts (S144, 3.9 days before vs 20.5 after, same v2.0.16 metric) |

Station coordinates: gitignored local-infra doc. Attribution: **WeatheredScientist**.

## [S194] — 2026-11-08 — #552: CI fails the Go gate tests instead of skipping them; #550 in a child session

- No prod change. Opus 5.5. #552 (DEC-0230): the audit's premise was wrong, since CI already ran the Go gate tests (24 skips = 4 weewx + 17 campaign + 3 librtlsdr builds), but only because the runner ships go. Now `skip_or_fail` in `tests/test_crcstats_patch.py` fails instead of skipping under `REQUIRE_GO_TESTS=1`; `ci.yml` installs `librtlsdr-dev`, sets the flag and runs `pytest -rs`. Positive control: go hidden plus the flag gives 10 failed. #550 (CONSTANTS diet) runs in child session S194b.
- Gate read 11-08 12:01 to 18:13 ET: no drop line, 1093 of 1093 records for the day, no job-5 watch line fired. One WOW HTTP 429 at 13:04 ET (its own rate limit).
- PR #569 (S194b) merged 2026-11-08 20:10 ET; #568 rebased over it and carries this closeout. Rolled S191 to the archive.

## [S194b] — 2026-11-08 — #550: CONSTANTS.md diet, 36,010 → 9,830 chars (DEC-0231)

- No prod change (Opus 5.5, a child of S194). Each `CONSTANTS.md` row now holds its current value plus one "before it"; the rewritten sections moved verbatim to `CHANGELOG-ARCHIVE.md` [S194b]. Deploy layers, live-config deviations and the rollback chain stay always-load; DEC-0231 accepts a ~2,500-token carry against the 1,000 member cap. #554 (MANIFEST) left open.

## [S193] — 2026-11-08 — Audit chores, job 0(a): the doc and comment cruft from #554 to #564

- No prod change. Coordinator on Sonnet 5.5, then Opus 5.5 as the review gate (owner's switch); three Sonnet children in their own worktrees, combined on one branch. S193a: #554 (MANIFEST rows collapsed to classes, 4,972 to 4,506 chars, the private-script sentence dropped; the handoffs row made true: S36, S37, S38 and S71 are cited by path from DECISIONS-FULL and CHANGELOG-ARCHIVE, so the audit's "three orphans" was wrong and they stay), #555 (GOTCHAS §3's NAS-only entries moved verbatim to a "NAS era" subsection; the S126 ACL trap is marvin-era and stays), #556 (BACKLOG 935 to 382 lines; resolved and demoted bodies moved verbatim to the end of CHANGELOG-ARCHIVE, one-line conclusions left). S193b: #557 (README writer 1.1.0 and base-system line, CONTRIBUTING's drifted gate copy replaced by a CONVENTIONS pointer, a "Host preparation" section in DEPLOY matching `scripts/host-setup.sh`, two DATA_ERRATA anchors, INTERFACES tense), #560 (status lines on INSTALL-RESEARCH, ASSESSMENT; CHANGES-FROM-UPSTREAM recount, 1422 to 2703 lines; UPSTREAM-THREADS and ARCHITECTURE stamps; MANIFEST rows by the coordinator). S193c: #561 (driver header notice and the missing ws.8 ledger row, comments only in a baked file; `ENV_VARS` removed; Dockerfile comment; `weewx.conf.example` optional `[Rtldavis]` keys and the Ogoxe comment; monitor NAS wording), #562 (ops literals and banners), #564 (alias and `sys.path` boilerplate onto conftest).
- Left on purpose: the dead `else` branches in `rtldavis.py` (behavior in a baked file, needs design), `test_reception_layer_b.py`'s own `_make_driver` (not a mechanical swap), the `--test-alert` argv hack (load-bearing: it skips the monitor's pidfile flock at import; removable only by moving it into conftest once).
- Found and fixed: `ops/soak_check.sh`'s driver canary defaulted to `0.20+ws.7` and would have flagged a healthy `ws.10` station red; bumped. Gate: ruff clean, 833 passed / 24 skipped, mypy clean on 104 files, secret gate clean with both positive controls. Rolled S190 to the archive.

## [S192] — 2026-11-08 — Coordinator session: ROADMAP reconciled on time, cruft audit filed, gate clean

- No prod change. Fable 5.1 as coordinator by the owner's choice, two children in their own worktrees. PR #549 (S192b, Sonnet): ROADMAP full reconciliation, on time, six lines fixed (P0.8 phases 2 and 4, P1.9 step 4, #536, the P0 freeze row, P3's INTERFACES line), next check S202. PR #565 (S192a, Fable): `docs/CODE_REVIEW_S192.md`, a cruft audit over runtime code and tests, `ops/` and `scripts/`, docs and the tier files, and git; 18 items, 15 filed as #550 to #564 (3 high: CONSTANTS at nine times its cap, local `main` on pre-rewrite history, Go tests run nowhere in CI; 8 medium; 4 low), six enumerator claims dropped after verification, a deliberately-kept list; MANIFEST row added.
- Gate read 11-07 12:01 to 11-08 10:52 ET: no drop line, 1372 of 1372 records, no job-5 watch line fired. Latest minute 0 off-schedule frames, 242 CRC failures.
- Local hygiene in the main checkout (#551, #563's local half): `main` reset from the pre-rewrite `8d4fd05` (ahead 328) onto `origin/main` `c376037`; 16 merged local branches deleted; the `s189-timegate` worktree removed; garbage 0. Origin's 30 merged branches and the `backfill-v2.0.20` tag remain, owner-authorized pushes. Rolled S189 to the archive.

## [S191] — 2026-11-07 — Watch session: the gate's second drop, no gaps

- No prod change (Opus 5.5, the picker left raised from S190). Second live drop 11-07 09:04:56 ET, frame `DC5774E5D9795EF5`, +1036.2 ms, no archive gap, recorded on #536. `ops/garbage_gap_corr.py` over 11-05 00:00 to 11-07 12:01 ET: 3,602 records, 0 driver rejections, 0 gaps. All other watches clear; the 9 ERROR lines are uploader failures.
- Upstream threads unmoved. #514: cdavis289 started a 72-hour Go vs Python run on real hardware, results expected about 11-09; BOOT's job 7 carries it.
- After S191's close: weewx-monitor restarted 2026-11-07 13:43:18 ET onto the on-disk file (`2f8a1eda…`, S179's refactor; the process had run since 10-22). `Remedy armed: no automatic remedy`, startup email sent, polling resumed. Its windows of about 80% are unchanged by v2.4.0 (79.3% on 11-04, 79.5% on 11-06), so the gate shows no cost in real frames.

## [S190] — 2026-11-04 — v2.4.0: the arrival-time gate in prod (DEC-0229)

- PR #542 merged 11-03; PR #543: image tag v2.4.0 everywhere, banner `0.20+ws.10` (Opus 5.5). Built on marvin from `dev`@`694938f` (image `82220200…`, baked driver `7b6fb60a…` = `dev`'s), restarted 2026-11-04 18:36:38 ET, first record 18:39:00, 2 records lost. Rollback `:v2.3.0-prod-pre-v2.4.0`; `-tolerance 0` is the off switch.
- `tolerance=` and `crc_stats` are not in the log at `debug_rtld = 1`, so S189's two verification strings could not pass; DEC-0229's deployment notes say what proves the gate instead.
- The watch fired before the deploy: 11-04 12:53:00 ET, message type 0xF, 3 records lost, station back 12:57. That makes 13 of 16 garbage frames with a gap. Upstream threads and #514 unmoved since 10-30.
- Released: `v2.4.0` and `prod-baseline-20261104` on `c376037` (PR #545), the GitHub release, and Hub's multi-arch `:v2.4.0` (`2b146586…`). `:latest` moved to it by the owner, 2026-11-06 01:52 ET. A dropped session between the go and the closeout commit delayed this by a day; nothing had landed, and prod was unaffected.
- First live drop 11-05 05:06:39 ET, +725.6 ms, no archive gap; through 11-05 22:01 ET the only gap is the deploy's own.

## [S189] — 2026-11-03 — DEC-0229 accepted and built: the arrival-time gate, unreleased

- PR #542: `patch/rtldavis-timegate.patch`, the fourth Go patch, after the burst gate (Opus 5.5). Once synced, a CRC-valid frame more than `-tolerance` ms (default 100, 0 is off) from the nearest slot of its transmitter's schedule is dropped before anything is booked; `offschedule packet:` logged, `offsched=N` in `crc_stats`, the slot label reset on re-init. The driver sums the count, adds `off-schedule frames this period:`, and logs each drop as `Go time gate dropped a frame:`. Dockerfile guard, static audit, Go unit tests, a replay through the real `Demodulate` and `Parse` with a gate-off positive control. CI's amd64 and arm64 image builds pass. Not run on a live radio, not released.
- DEC-0229 Build notes: the offset folds to the nearest slot rather than `chNextVisits` (two transmitters would otherwise lose real frames), the off switch, `offsched` under one a day rather than a few, and the failure modes the gate adds. ROADMAP P1.9 step 4 updated. Rolled S186 to the archive.

## [S188] — 2026-11-03 — #536 measured: a noise decode re-anchors the hop clock; DEC-0229 proposed

- #536 measured from 30 days of prod logs, no prod change (Fable 5.1, the picker left raised; BOOT asked Opus 5.5). Upstream `main.go` accepts any CRC-valid frame from an active ID, sets its last-visit time to the arrival time, resets the missed counter and hops at once; no arrival-time check. A noise decode at a random moment therefore costs 51 blind hops (143 s) and a re-init park of up to 149 s. 12 of the 15 garbage frames the driver rejected (10-04 to 11-02) were followed within seconds by that 2 to 5 min loss (40 archive records); 4 more gaps of the same shape had no driver line; the 3 rejected frames that lost nothing, and ERR-0012, were on-schedule bit-error frames. weewxd was never frozen. Posted on #536 (counts corrected once in place: 23 gap events over 29 rows, 6 restarts). Side finding: the crcstats slot label is stale during the re-init park. New instance recorded: 10-31 02:32:03 ET, message type 0xB then 4 min 14 s of silence.
- PR #541: DEC-0229 proposed (an arrival-time gate in Go, 100 ms, drop not accept-without-anchor, a fourth patch after the burst gate), index row, ROADMAP P1.9 reopened with step 4 and the P0 freeze line updated; `ops/garbage_gap_corr.py` (the correlation, re-runnable from `marvinctl grep` extracts). Nothing built.
- PR #540 (merged): `docs/UPSTREAM-THREADS.md` records weewx-contrib#2 closed by vinceskahan as not interested and weewx-packages#6 closed by hilman2 as fixed in 0.22.0 (crediting DEC-0203's message-type proof and the EU offsets), plus hilman2's 10-21 comments on lheijst/rtldavis#7 and lheijst/weewx-rtldavis#22.
- Watches clear through 11-03 04:27 ET; prod healthy. The crcstats line is lowercase, so `grep CRC` on the prod log is a false zero (`grep crc`).

## [S187] — 2026-11-02 — ops#439 passed, ops#442 already done, ERR-0012, #536 filed

- ops#439: HoG ran `weewx-439.sh` in a guest with a real USB stick (`154b:1006`) passed through; all three `docs/DEPLOY.md` checks pass (the unit starts unprivileged, the container sees and opens the bus node, `usb_reset.sh` refuses non-RTL ids and resets by id). Verdict posted; the owner closed it. S186's `NRestarts` prediction for check 1b was wrong (a manual restart resets the counter), not the unit.
- PR #534: DEPLOY.md pointed at Quick start steps that no longer exist. It now starts from `host-setup.sh`, adds a by-hand `seed_config.py` run with the location (the unit's `test -e` means the image never seeds under systemd; the command ops#439 proved), widens the udev rule to `0bda:2832`, and points the Synology section at the unit's `docker run` line.
- ops#442: `windGust10_mph` has been in every InfluxDB archive point since 2026-10-28 12:30 ET (the driver has no hardware archive, so the record comes from the accumulator, `last` extractor, and `influx.py` uploads every field); only SQLite lacks it. 926 of 1,440 minutes carry it (no message 9 = no field, never 0). No build; documented in `docs/INTERFACES.md` §2 (PR #537); the dashboard confirmed its Flux query; closed.
- ERR-0012 (PR #535): the 2026-10-31 10:04 EDT 30 mph gust at 150° in a 2 mph north breeze, one CRC-valid garbage frame (12.5 m/s jump, under the 20 m/s wind delta; reception 100%). Recorded, data left as is by the owner's call. The ISS gust read 4 mph.
- #536 filed (tier:frontier): ~400,000 CRC failures a day, so a few chance passes a day; on 10-30 13:10 EDT a rejected 187 mph frame was the last line before a silent 2 min 49 s gap (the S144 freeze-lead shape; the log can't tell a weewxd freeze from a lost station). Proposes measuring arrival offset against the expected slot before any timing check.
- Same day, targeted ROADMAP update (DEC-0057): P0.8 phase 1 closed; the P0 freeze line gained the 10-30 instance and #536. Corrected S187's first reading of 10-30: its 998 CRC failures span about 3 minutes (a normal rate, not 3.5 times), and "nothing was received" was unsupported; only "nothing reached WeeWX" is known.

## [S186] — 2026-11-01 — ROADMAP: two stale P0.8 lines fixed (targeted, DEC-0057)

- Session-start roadmap spotlight. Phase 2 still listed a v2.1.1 and moving `:latest` off `:v2.0.20` (v2.1.1's baked changes shipped as v2.2.0; `:latest` = `:v2.3.0`); phase 1 said ops#439 waited on marvin (heartofgold built `--usb-host` passthrough 11-01, MARVIN-DEC-0219; it now waits on the owner's flash drive). PR #533. ops#435 needs nothing more from weewx. Rolled S183 to S177 to the archive.

## [S185] — 2026-11-01 — v2.3.0: `doctor`, informational `HEALTHCHECK`, entrypoint dispatch, simulator seed (DEC-0228); phase 6 built out

- Coordinator session (Sonnet, then Fable 5.1 by the owner's call) ran two child sessions in their own worktrees. PR #527 (S185a, Opus 5.5): `ENTRYPOINT ["/entrypoint.sh"]` with `CMD ["weewxd"]`, the entrypoint dispatches `doctor` / `weectl` / passthrough with the default start path unchanged; `doctor.py` (exit codes 10 to 14, each naming a QUICKSTART troubleshooting row, 29 tests); `HEALTHCHECK` on `weewx.log` mtime, 600 s, informational only; DEC-0228. PR #526 (S185b, Sonnet): `WEEWX_DRIVER=simulator` at seed time with a 40 s Simulator run in the CI smoke. Merged #526, resolved the two shared-file conflicts in #527 (both appended smoke blocks kept), merged #527. Release prep PR #528: image tag v2.3.0 everywhere, QUICKSTART's written-ahead header and proposal tags dropped (897 words). No driver change: banner stays `0.20+ws.9`.
- Built `:v2.3.0` on marvin from `dev`@`6f6002a` (index `71c201b6…`; baked driver, `doctor.py`, `seed_config.py` and `entrypoint.sh` shas equal `dev`'s), `doctor` on marvin exits 13 naming the dongle-held row (prod holds it, correct), rollback tagged `:v2.2.0-prod-pre-v2.3.0` (`0a790696…`), deployed 11:31:49 ET, container `healthy`, first record after the restart 11:34:00 ET. Promoted via PR #530 (`main` = `fe3761a`), tagged `v2.3.0` and `prod-baseline-20261101`, GitHub release created with `host-setup.sh` (sha256 in the notes), `docker-compose.yml` and `env.example`; CI built arm64 on the tag; `:v2.3.0` published as the multi-arch index `03f3c891…`. The desktop app's auto-mode classifier refused `marvinctl push :v2.3.0-amd64` twice, the session's permission-mode switch, and the `:latest` move (`Create Public Surface`); the owner pushed the amd64 half and moved `:latest` to `:v2.3.0` from a terminal (12:25 ET, same index digest).
- ops#435: the DST window (2026-11-01 05:00 to 07:00 UTC) holds 120 rows, 120 distinct, no gap, posted. ops#441 closed (the `seed_config.py` MANIFEST row, PR #525, widened by #527). ops#439: heartofgold installed real USB passthrough (`marvin-vm create --usb-host`); the live attach waits on the owner's flash drive.

## [S184] — 2026-10-31 — v2.2.0 built and deployed; phase 6 shipped (DEC-0227)

- Built `:v2.2.0` on marvin from `dev`@`9e678fd`, deployed to prod 10:51:42 ET (index `0a790696…`, rollback `:v2.1.0-prod-pre-v2.2.0`), first record after the restart 10:54:00. Promoted via PR #523 (`main` = `8ed61a0`), tagged `v2.2.0` and `prod-baseline-20261031`, arm64 built by CI, `:v2.2.0` and `:latest` published as the multi-arch index `3f580af7…`, GitHub release created with `host-setup.sh`, `docker-compose.yml` and `env.example`. GitHub renames a dotfile asset, so `.env.example` shipped as `default.env.example` and the script 404ed on it; fixed by fetching `env.example` (branch `s184-hostsetup-envexample-asset`, release assets replaced). Also this session: the #514 holding reply posted, hilman2's answer recorded, a reminder set for 2026-12-05.
- Release prep (PRs #519 to #521): version strings to v2.2.0 and driver banner `0.20+ws.9` (Dockerfile, compose, systemd example, README, CHANGES-FROM-UPSTREAM, image-publish input). README quick start replaced by the four-step version over `docs/QUICKSTART.md` and `scripts/host-setup.sh`. Phase 6's image half (PR #520) and docs half (PR #519) are the content; v2.1.1's baked changes (#506, #507, #509) ride along, so there is no separate v2.1.1. Build, multi-arch join, tag and GitHub release follow on the promotion.

## [S183] — 2026-10-30 — ROADMAP full reconciliation (one session late)

- Diffed every open P0–P3 line against DECISIONS (DEC-0222 to DEC-0226), CHANGELOG and BOOT. Seven lines fixed: P0.7 header (nothing open), phase 5's audit-16 note, phase 2 (v2.1.0 and v2.1.1), P1.9 (gate deployed, Go source diffed; section now watch-only), P3's #473 line and INTERFACES line (DEC-0224's `windGust10`). Banner and guardrail written; next check S192. Docs only, no code.

## [S182] — 2026-10-29 — DEC-0225: the v2.2.0 install path; `docs/QUICKSTART.md`

- Research session (Fable 5.1, owner's call), parallel to S181. Surveyed felddy/weewx-docker, the sdr-enthusiasts RTL-SDR images, Debian's `rtl-sdr` package and linuxserver conventions against the README's six steps (twelve commands plus a hand edit, three silent failures). DEC-0225: the entrypoint seeds `weewx.conf` into an empty mount, first-run env vars read once, `host-setup.sh`, compose plus `.env`, a startup summary, an informational `HEALTHCHECK` and `doctor`, `HOME=/tmp` and `BIAS_TEE=0` as image defaults; together a minor release, v2.2.0. Landed: the DEC, `docs/INSTALL-RESEARCH.md`, `docs/QUICKSTART.md` (859 words, tagged per dependent line), ROADMAP P0.8 phase 6, MANIFEST rows. Nothing built; the image is unchanged. Scope line: Davis-only image; non-Davis readers get the extensions or a pointer to weewx-sdr.

## [S181] — 2026-10-29 — P0.8 phases 4 and 5 closed: the weewx-influx2#1 reply, audit 28 (DEC-0226)

- Audit 28 closed (DEC-0226): `influx.py` and `ogoxeUploader.py` are now `GPL-3.0-only`, matching the plain GPLv3 text their upstreams ship; `wcloud.py` is `NOASSERTION` because `matthewwall/weewx-wcloud` states no license at all. Comment-only changes, no version moves. A license request for wcloud is drafted, not posted.
- Posted the wcloud license request as matthewwall/weewx-wcloud#6 (owner's go), softening one draft sentence after counting his repos: 39 of 63 have a GPLv3 license file, 24 none. PRs #511, #513 merged; the closeout found the ROADMAP full reconciliation overdue (S182 passed), now job 0 in `BOOT.md`.
- Two edits on the fork branch (commit `0c5d394`: `influx.py:501` `loginf` → `logdbg`; a `verify_ssl` line in the readme's option list), pushed on the owner's go, then the held reply posted on david-lutz/weewx-influx2#1. ROADMAP phase 4 checked, `docs/UPSTREAM-THREADS.md` and `BOOT.md` updated. A parallel session (S182) is researching an install path; its two untracked drafts are not part of this change.

## [S180] — 2026-10-29 — P0.8 phase 5 done but audit 28 (four parallel sessions); phase 4 posted; S179's closeout

- Coordinator session (Fable 5.1, owner's call) ran four child sessions in their own worktrees: PR #507 (S180a, Opus): `owm.py`/`windy.py` share a new baked `rest_site.py` base, payloads pinned byte-identical, Dockerfile/`.dockerignore`/smoke-step plumbing (audit 23). PR #509 (S180b, Opus): driver QC block out to `_apply_sensor_qc`, `genLoopPackets` 183 → 135 lines, dead `windBatteryStatus` line removed, a 600-pass characterization test with an unchanged digest (audit 24); hot-swap code flagged, kept. PR #508 (S180c, Sonnet): 673 lines of tests for `wcloud.py` and `ogoxeUploader.py` (audit 39). PR #506 (S180d, Sonnet): dupgate patch hunk headers fixed, all three patches apply at offset 0 / fuzz 0 with Apple patch (audit 30). Merged in that order after `gh pr update-branch` each (the repo requires current branches). Gates on the result: ruff clean, 808 passed / 21 skipped, mypy clean (98 files).
- Phase 4, posted on the owner's go after a re-evaluation: weewx-contrib#2 (the bundled 2023 sources have open fixes; the continuation exists), weewx-packages#6 (the string version compare; the other three fixes are already there, so the lheijst four-fixes issue was dropped), and the DEC-0223 mechanism as a comment on lheijst/rtldavis#2. The weewx-influx2#1 reply is held until its two-edit commit. Filed eaglehunt-ops#439 (virtual-USB guest for phase 1's last line).
- S179 (PRs #504/#505: audit 21, 22 and 37's helpers) ended without a closeout; its pointer is repaired here. ROADMAP: P1.9's #459 line said "not deployed" though v2.1.0 shipped it 10-28; fixed, and the "Offer upstream" step is done.

## [S178] — 2026-10-29 — P0.8 phase 5, first slice: comments, SPDX, test boilerplate; the Go decoder diff

- **Bundled Go decoder == upstream.** The `src.tgz` pinned in the Dockerfile (commit `bfa9e3d9`, sha256 verified) was diffed against `lheijst/rtldavis` master (`b95d5d7`, "Version 0.15", 2020-06-05): every Go source file is byte-identical. The bundle only adds `go.mod`/`go.sum` and vendored dependencies. Closes P1.9's "which upstream version" question.
- PR #501: SPDX `GPL-3.0-or-later` on 40 files that lacked it, modification notice on `weewx.conf.example`, reference-copy banners on the lagging `ops/*.service` copies, `campaign.inhibit` and `sortedcontainers` wording fixed, three misleading `rtldavis.py` comments corrected, its encoding line now `utf-8`, CI pins `mypy==2.3.0` (audit 13, 14, 18, 25, 26, 27, 31). Comments only: the baked driver's bytes differ from prod's until the next image.
- PR #502: tests are pytest-only (audit 37). Per-file `sys.path` shims and `__main__` runners gone, redundant `weewx` stubs gone from 22 rtldavis/dewpoint_service tests (1,604 lines deleted). 757 passed, 21 skipped before and after; passes reversed and with each file alone.
- v2.1.0 watch, 15:40 ET restart to 17:22 ET: largest duplicate gap 8 samples, 0 burst copies, no `dropped` line, no WARNING or ERROR. `rxCheckPercent` not checked.
- Branch cleanup: 13 + 48 local and 71 origin branches deleted after each was checked against its merged PR; five stale worktrees removed. Only `dev` and `main` remain.

## [S177] — 2026-10-28 — #481 follow-through: `windGust10` in the live feed; shipped issues closed

- `extra_fields = windGust10` was already in the mounted config (edited 12:20 ET, live with the 15:40 restart); `current.json` carries `windGust10_mph`. Added the same line to the tenant-root `weewx.conf.rx-baseline` (a restore would have dropped it). Told dash#936. Closed #481, #459 and #468 with comments. First 14 minutes of v2.1.0: duplicate gaps single-digit or none, no gate drops, no warnings.

## [S176] — 2026-10-28 — v2.1.0 deployed, on Hub, baseline tagged

- Prod had run an earlier v2.1.0-era build (`a1e6e94c…`) since 12:24 ET with no matching tag; retagged it `:v2.1.0-predeploy`, moved `:marvin-live` to `:v2.1.0` (`6e10c71b…`) and restarted at 15:40:40 ET (first records clean). Pushed `:v2.1.0-amd64` and joined `:v2.1.0` multi-arch (`881e6c43…`). Tagged `prod-baseline-20261028` on `main`. `:latest` untouched.


## [S175] — 2026-10-28 — v2.1.0 version strings; windGust10's uploader check

- Bumped the image tag to v2.1.0 in `Dockerfile`, `README.md`, `docker-compose.yml`, the systemd example, the `image-publish.yml` example and `CHANGES-FROM-UPSTREAM.md` (driver `0.20+ws.8`). Checked DEC-0224's open item: prod's `[[Influx]]` uploads every archive key, so InfluxDB gains `windGust10_mph`; the other uploaders read named keys only. Not built or deployed yet.

## [S174] — 2026-10-27 — #481 built: message 9's 10-minute gust is `windGust10` (DEC-0224)

- DEC-0224: `rtldavis.py` stores message 9's gust as `wind_gust_10` (m/s), maps it to `windGust10` (never `windGust`), registers `group_speed` so it comes out `windGust10_mph`, bounds-checks it (0..89.4, no delta) and co-rejects it with a condemned frame. Banner `0.20+ws.8`. 8 new tests in `tests/test_windgust10_481.py`. Not deployed; rides the next image with #459 as v2.1.0. Prod then needs `extra_fields = windGust10` in the mounted config.

## [S173] — 2026-10-27 — #459 burst gate designed and built (DEC-0223); #458 baseline recorded and closed

- #458 closed with its baseline (1,241 minutes of v2.0.21): 4.24 CRC failures/s, about 9,700/day near a burst beyond chance, roughly one CRC-valid phantom a week; Go's summary and the driver's period alias (one minute in three reads 0).
- DEC-0223: the burst gate keys on sample-stream position, not the hop slot. `patch/rtldavis-burstgate.patch` (own `burstgate/` package, applied after crcstats, asserted in the `Dockerfile`); the driver counts and logs its drops and the largest duplicate gap. Replay through the real demodulator: 2.7% of start offsets re-decode, at most 8 samples apart. Not deployed; rides the next image release.

## [S172] — 2026-10-27 — ROADMAP reconciliation (due S166); heartofgold's three late weewx rows; ops#435 answered

- `docs/ROADMAP.md` full reconciliation, six sessions late (PR #493): eight lines current (P0.8 phases 1–2, P0.7, P1.9's #458, P1's DEC-0218, P3's DEC-0219, #473 and INTERFACES lines); audit items 13, 14, 16, 18 placed in P0.8 phase 5; `docs/CODE_REVIEW_S145.md` status line corrected. Next check S182.
- heartofgold `CHANGELOG.md` gains the three weewx marvin changes it lacked: S161's `influx.py` (10-21), v2.0.21 (10-26), the writer 1.1.0 (10-27) (`a823a57`).
- eaglehunt-ops#435 (DST 11-01): both items fine by design (UTC-epoch archive keys; no job between 1 and 2 AM local); the 11-02 row count is owed.
- v2.1.0 deferred by owner call: cut with the next substantive image change, not as a label alone. `CHANGELOG.md` rolled: S157–S168 moved to the archive verbatim.

## [S171] — 2026-10-27 — #473 released and deployed: loopjson 1.1.0 in prod

- `loopjson-v1.1.0` released (tag on `12340a4`, zip attached). Prod's mounted writer updated by `marvinctl pull` (tenant checkout to `dev`@`a3f87c0`) and `restart weewx.service` at 09:16 ET; first feed read shows `loop_json_writer/1.1.0` and `loop_interval_s: 2.8`, no log errors, fixed fields unchanged. #473 closed with a comment; dash#936 notified. v2.1.0 not built: the image's only change since v2.0.21 is a Dockerfile comment, so whether to cut it as a contract label is S172's call. `BOOT.md` rewritten (S171 → S172).

## [S170] — 2026-10-27 — #473 built on a branch: loopjson 1.1.0 (`extra_fields`, `loop_interval_s`); #471 closed

- #471: README step 5 and DEPLOY.md say `--device /dev/bus/usb` needs a USB device present (PR #489). ops#427 answered.
- #473 / DEC-0220 + DEC-0221, steps 1 to 7, merged to `dev` as PR #490 (`12340a4`); release `loopjson-v1.1.0`, the prod deploy and v2.1.0 are S171's: `[LoopJsonWriter] extra_fields` with weewx-influx2's key names, `[[ttl]]`, refusal of `sum`-extractor deltas at the first packet, extras on the shared cache, `loop_interval_s`, version 1.1.0. Tests run against real WeeWX in `loopjson.yml` (`REQUIRE_REAL_WEEWX=1`); `prove_loopjson.sh` proves it end to end on the Simulator. INTERFACES §1 gains the class table and the cadence-aware liveness paragraph. BOOT.md rewritten under the ops cap (ops#433); GOTCHAS §1 gains three entries.

## [S169b] — 2026-10-26 — DEC-0222, image tags follow SemVer; the base OS is recorded, not versioned

- DEC-0222 (accepted, docs only): major = a break in what consumers read, minor = something added or a value's meaning changed, patch = the rest; v2.1.0 is the first release under the rule; no tag renumbered, no rename. README "Versions" rewritten as a table of the four independent numbers.

## [S169] — 2026-10-26 — v2.0.21 build gate: `user.influx` import restored (DEC-0219 correction)

- Building v2.0.21 on marvin showed the image had no importable `user.influx` (the venv `user` package shadows `weewx-data/bin/user`); the Dockerfile copies the root `influx.py` into the venv again, `test_dockerfile_pins.py` pins it and `smoke_image.sh` imports it. Baked config sha `ee62b7a2…` to `f67762d9…` is only the three Influx placeholders. v2.0.21 built on marvin from `dev`@`c9c5934` and in prod from 2026-10-26 18:16:14 ET (image `5ca44ede…`). `BOOT.md` rewritten and trimmed under its cap; `CONSTANTS.md` rows and the version pins in README, compose and the systemd example move to v2.0.21; GOTCHAS §4 gains the import-path trap. Then: `:v2.0.21-amd64` pushed, tag `v2.0.21` and the GitHub release on `a7bf7ec`, the multi-arch `:v2.0.21` joined on Hub (`e2177ffc…`), `dev` promoted to `main` (`prod-baseline-20261026`).

## [S168] — 2026-10-26 — DEC-0221, `loop_interval_s` per dash's asks on #473 (design only)

- DEC-0221 (accepted, not built) amends DEC-0220 item 5: `loop_interval_s` is the gap between successful writes of `loop-data.txt`, reported from the first gap, omitted outside [1, 3600] s; INTERFACES section 1's liveness paragraph moves to `max(30, 3 × loop_interval_s)` (dash DEC-0404) with the 1.1.0 build.

## [S167] — 2026-10-25 — closeout for S164–S166

- `BOOT.md` Resume block rewritten (S166 → S167): S164's ERR-0011, #474 released, #473 designed, #475 parked, #481 filed; job 1c corrected (the `influx-v0.20+ws.2` release exists). Filed #473–#475 from dash#936 section A; dash's duplicates #476–478 closed in their favor.

## [S166] — 2026-10-25 — DEC-0220, the loop-JSON writer's extra_fields design (#473, design only)

- DEC-0220 (accepted, not built): opt-in `[LoopJsonWriter] extra_fields` emitted under weewx-influx2's names, refusing per-packet deltas (any observation whose accumulator extractor is `sum`), plus `loop_interval_s`; contract `loop_json_writer/1.1.0`. Filed #481 (the driver drops message 9's 10-minute gust).
## [S165] — 2026-10-25 — influx.py ships as a WeeWX extension (#474, DEC-0219; PR #479, not released)

- `extensions/influx/`, `scripts/build_influx_zip.sh`, `scripts/prove_influx.sh`, `.github/workflows/influx.yml`: CI builds `weewx-influx-VERSION.zip`, installs it into WeeWX 5.5.2 with the Simulator driver and builds the service from the installed config; an `influx-vVERSION` tag publishes it (`--latest=false`). Replaces upstream's `influx` extension in place; file unchanged at `0.20+ws.2`.
- Dockerfile installs the extension from the root `influx.py`; the weewx-influx2 download and `INFLUX2_*` pins are gone. mypy gate gains `--explicit-package-bases` (two `install.py` files).

## [S164] — 2026-10-23 — ERR-0011, the 2026-10-22 marvin outage gap

- `docs/DATA_ERRATA.md` ERR-0011: 62 archive minutes absent (marvin's own host outage, `eaglehunt-ops#429`); 3 minutes backfilled from WU history (backup `weewx.sdb.bak-S164-preBackfill-20261023`), `rebuild-daily` for 2026-10-22; the other ~59 minutes stay empty (PR #472).

## [S163] — 2026-10-22 — v2.0.21 prep (not cut, not deployed)

- Dockerfile: the seed-config backups are removed after the last `weectl` call (#468, a plain POSIX glob), and the two brace-expansion `rm -rf` lines, no-ops under dash (audit 15), are now explicit paths. `/usr/share/doc` stays for the Debian copyright files and `/var/lib/dpkg` for the package record. Two tests in `test_dockerfile_pins.py`. Driver banner `0.20+ws.6` → `ws.7` in `rtldavis.py`, README, `ops/soak_check.sh` and `CHANGES-FROM-UPSTREAM.md`. Before the tag: build, compare the baked config's sha before and after, then the release mechanics.

## [S162] — 2026-10-22 — quickstart's container half proven on arm64

- README Quick start steps 3, 5 and 6 run against `:v2.0.20` as `linux/arm64` on the owner's Mac (no dongle): seed copy gives a `weewx.conf`, the unprivileged container writes `archive/weewx.sdb` and `weewx.log`, the log carries the `0.20+ws.6` banner, and it retries every 60 s on "No supported devices found". Filed #468 (two stray `weewx.conf.<timestamp>` backups in the seeded directory) and ops#427 (a disposable Debian VM from marvin for the host steps).

## [S161] — 2026-10-21 — deploy of #464's `influx.py`

- `marvinctl pull` to `dev` `1d96587`, then `weewx.service` restart at 23:14:42 ET. Live `influx.py` sha `526d2ac6…` = `dev`'s (was `23f21235…`); the pull also carried `loop_json_writer.py` (docstring only). Soak 19/0/0 after the first record. #465/#466 had already merged and #465 was closed with comments. No image change.

## [S160] — 2026-10-21 — rain recovery judged against the last accepted count (#465, DEC-0218)

- **#465 (DEC-0218):** a rain reading after a rejected one is judged first against the last
  accepted counter value, then against the resync baseline as before
  (`rain_tips_with_anchor()`). A counter that dipped and came back (115 → 114 → 115) used to book
  the climb back as rain, up to 16 tips (0.16 in), on a clean frame, unlogged. Everything the old
  check accepted is still accepted, so no stall. Exhaustive check: all 241,536 glitch-and-recover
  cases now book the true tips, storm jumps are unchanged, and the only cost is an undercount after
  a counter reset from a count of 18 or less. An INFO line marks each recovery. 14 tests in
  `tests/test_rain_anchor_465.py`; the four phantom cases fail on the pre-fix driver with the
  predicted 1, 16, 7 and 5 tips. Baked driver: ships with the next image release. Prompted by the
  weewx-packages continuation's reply on lheijst#22; the four upstream replies need no answer.

## [S159] — 2026-10-19 — monitor defaults and USB discovery (#453, DEC-0217); tests that cannot fail and two bugs (#456)

- **#453 (PR #463, DEC-0217):** `weewx_monitor.py` defaults describe no host. `REMEDY_MODE` defaults
  to `none` (logged at startup when unset), `WEEWX_RTLDAVIS_DIR` to the script's own directory (a
  missing `logs/` exits 2 with one line), helper scripts sit beside it, docker comes from PATH, the
  container is `weewx-rtldavis`. `usb_reset.sh` resets the one RTL2832U it finds by USB id and
  refuses on none or several, instead of unbinding port `1-3`; the port is never an input. Synology
  installs must now set `REMEDY_MODE=usb_reset` (`docs/DEPLOY.md`). Prod pins every value: no effect.
- **#456 (PR #464):** the dedup guard and the duplicate and repeat counters are tested through the
  real `genLoopPackets` (deleting any of them used to leave 14 tests green); audit items 36 and 38
  fixed; 29, 33 and 34 had shipped at S145. **Audit 32:** every driver start now gets the 240 s init
  grace a hot swap had (`INIT_GRACE_S`): Go's US init waits up to 51 loop periods, 143 s for ID 5 and
  153 s for ID 8, against a 150 s watchdog; prod's 9 retained starts took 10-134 s. Baked, so it
  rides v2.0.21. **Audit 20:** `influx.py`'s lease check no longer kills the upload thread on JSON
  that is not an object (mounted: needs its own deploy).
- Watches: the `frame failed message-type proof` line fired for the first time (2026-10-10, 10-13,
  10-18); measured `pressure` steady; no freeze since 10-11; `loopjson` logged no ERROR since its
  10-14 restart. WOW and Windy rate-limit rejections noted in `BACKLOG.md`.

## [S158] — 2026-10-18 — P0.8 phase 1, the cheap items (#451, #452, #454, #455; ops#423)

- **#451:** `pressure_service.py` no longer crashes WeeWX on `station_id = YOUR_STATION_ID`: a
  non-numeric id takes the existing "missing ... not binding" path. The fetched inHg value is
  converted to mbar for METRIC and METRICWX packets. Tests in `tests/test_pressure_injection.py`. A
  baked file, so it rides v2.0.21; prod (US units, numeric id) is unaffected.
- **#452:** `weewx.conf.example` starts at auto gain, says 5.5.2, drops the dead top-level
  `[LoopData]`, `[WeatherCloud]`, `[Windy]` and `[OWM]` sections, gains `[LoopJsonWriter]`, the four
  missing `qc_*_max_delta` keys and `hotswap_ack_file`, and recommends `fetch_interval = 300`.
- **#454:** `CHANGES-FROM-UPSTREAM.md` recounted (`rtldavis.py` **+1316 / −167**, 1422 → 2571 at
  `c57a964`), rows 19–26 added (#219–#222, #233, DEC-0056, Layer B, `dup_count`), the upstreaming
  table lists the unoffered fixes, `wcloud.py` and `influx.py` edits recorded, the CRC patch noted.
- **#455:** `loop_json_writer.py`'s deploy block is generic; "this NAS" wording reworded; a one-line
  RETIRED header on the NAS-era ops scripts; `ruff.toml` now lints `influx.py` (E402/F401 ignored for
  upstream's imports) and `ogoxeUploader.py` (clean). Comment and config edits only.
- **ops#423:** `MANIFEST.md` folded into classes, 6399 → 3985 characters (cap 1000 tokens).
- Not done: #453 (design first), #456, the fresh-host quickstart proof.

## [S157] — 2026-10-18 — CRC failures counted in the Go decoder, measurement only (#458, DEC-0216)

- `patch/rtldavis-crcstats.patch` (applied after `rtldavis-dupgate.patch`) counts every CRC failure
  per receiver hop slot and how many fall within 100 ms of an accepted frame, either order, and
  prints `crc_stats: crc_fail=N near=M slots=…` once a minute. The driver sums it per archive period
  and logs `crc failures this period` at INFO beside the duplicate and repeat counts. **Log only:**
  no accept, drop or hop decision reads it. Not deployed; rides the next release.
- Proofs: `tests/test_crcstats_patch.py` (the patch removes one line and adds only counters; the
  real `Parse` returns byte-identical messages patched and unpatched, with a positive control) and
  `tests/go/crcstat_test.go` (the tracker against a brute-force oracle; four mutations caught).
- Found on the way: `main.go` builds against the **vendored** `protocol` package, so the top-level
  `protocol/` directory is dead code for this build.

## [S156] — 2026-10-17 — image downloads pinned; amd64 and arm64 builds proved in CI (DEC-0214)

- `src.tgz` and `weewx-influx2` are fetched at one commit each and checked against a sha256 (same
  bytes as v2.0.20's build); `tests/test_dockerfile_pins.py` guards it. `.github/workflows/image.yml`
  builds natively on GitHub-hosted amd64 and arm64 runners and smoke-tests the image; it publishes
  nothing (arm64 images on Hub are a wanted follow-up).
- **arm64 on Docker Hub (DEC-0215):** `.github/workflows/image-publish.yml` builds, smoke-tests and
  pushes `ghcr.io/…:vX.Y.Z-arm64` on a release (or `backfill-vX.Y.Z`) tag with the job's own token;
  `scripts/join_multiarch.sh` joins it with marvin's `:vX.Y.Z-amd64` into Hub's multi-arch
  `:vX.Y.Z`; `scripts/smoke_image.sh` is now shared by both workflows; `tests/test_image_publish.py`
  guards the workflows' security shape (positive-controlled: 6 red). v2.0.20's backfill ran
  2026-10-17 18:41 ET on the owner's go: `:v2.0.20` and `:latest` are multi-arch (amd64 + arm64),
  `:v2.0.20-amd64` keeps prod's digest.

## [S156] — 2026-10-17 — README for a new user, `docs/DEPLOY.md`, cleaned systemd examples (DEC-0213)

- **README** 634 → 211 lines: what differs from stock, a six-step unprivileged quickstart that
  seeds the baked config first (the old one bind-mounted an empty directory over it and could not
  start), complete credits. **`docs/DEPLOY.md`**: systemd recommended, Synology kept.
  **`examples/systemd/`**: the container and monitor units, cleaned from prod's.
  **`docker-compose.yml`**: hardened, per-file mounts dropped.
- Scrub: a home-directory path in `.claude/settings.json`, a county name in DEC-0021, the station's
  own `iss_channel` in `weewx.conf.example` (now 1). Internal records keep their machine names.
- **ROADMAP P0.8 (public readiness, five phases) and P1.9 (decoder fixes in Go)** with issues
  #451–#456 and #458–#459 (#457). Filed `eaglehunt-weather-dashboard#936`: one Opus research
  session on non-Davis platforms, with a weewx section (the live feed's fixed 13-field list, the
  InfluxDB uploader as an extension, driver-agnostic filters, an rtl_433 sibling image);
  `eaglehunt-ops#422` for visibility. README's Requirements line now says multi-arch.

## [S155] — 2026-10-14 — `loop_json_writer.py` 1.0.0 and the `loopjson` WeeWX extension (#440, DEC-0211)

- **Writer** (no-op under prod's config except the new key): `__version__ = '1.0.0'` and a
  `writer: loop_json_writer/1.0.0` key in both files; relative `path`/`current_path` resolve against
  `WEEWX_ROOT` (defaults `loop-data.txt`, `current.json`); the output directories are created at
  startup; the long barometer TTL applies only when `[DavisPressure]` exists. 7 new tests, 1 updated.
- **Extension:** `extensions/loopjson/` (`install.py`, README), `scripts/build_loopjson_zip.sh`
  (fails if module, `install.py` and tag versions disagree), `scripts/prove_loopjson.sh` (installs the
  zip into a fresh WeeWX 5.5.2 and runs the Simulator), `.github/workflows/loopjson.yml` (every PR
  proves it; a `loopjson-v*` tag publishes the zip with `--latest=false`). Proved locally on 5.5.2,
  shipped the same night (PR #447; prod `git pull` + `weewx.service` restart 21:22 ET, `writer` key live; tag `loopjson-v1.0.0`, release not-latest, asset URL install tested on a clean station), plus two failing controls (tag mismatch, missing `writer` key). INTERFACES §1: the `writer` row and
  the stale `data_service` / every-packet opening fixed.

## [S154] — 2026-10-12 — `scripts/scan_history.sh` and the "never leaked" correction (ops#404, DEC-0212)

- **`scripts/scan_history.sh`** runs the whole `check_secrets.sh` over every `(blob, path)` pair in
  history (1,731 blobs, about 2.5 minutes) and prints only `SECRET-SCAN:` header lines.
  `scripts/history_scan_known.txt` is the positive control: a new finding exits 1, a known one no
  longer reported exits 3. Both exits proved by deleting and adding a list line. First run: 7 headers,
  six benign, one the dead monitor-mail app password (rotated 2026-10-11 by ops).
- **DEC-0212** supersedes the "never leaked" lines in DEC-0076 and DEC-0084 and adds the CONVENTIONS
  rules: run the scan after any detector change; a redacting printer fingerprints every value-like
  token, whatever its length.

## [S153] — 2026-10-10 — `weewx#440` designed: the loop writer ships as a WeeWX extension from this repo (DEC-0211)

- **Design only, no code.** `loop_json_writer.py` stays the only copy; `extensions/loopjson/` will hold
  `install.py` and an adopter README; CI packs `weewx-loopjson-X.Y.Z.zip` and releases it on a
  `loopjson-vX.Y.Z` tag with `--latest=false`. The writer gains a `writer` version key, relative paths
  against `WEEWX_ROOT`, a created output directory, and a barometer TTL that falls back to
  `ttl_default` without `[DavisPressure]`; CI proves the install on WeeWX 5.5.2 with the Simulator.
  Checked first against WeeWX 5.5.2's installer source (service append order, archive layout,
  Content-Disposition) and the dashboard's `/loopdata` passthrough. Owner: "go with all your
  recommendations". Prod untouched; the build is one Sonnet session.
- `#440`'s `dayRain_in` and `loopSpeed_mph` are dashboard-side keys, not writer keys; said on the
  issue. S150 rolled to the archive verbatim.
- **`docs/ARCHITECTURE.md` §4 reads `BIAS_TEE` from `weewx.service`, not `inspect`'s `Config.Env`**,
  which prints every value as `<REDACTED>` since MARVIN-DEC-0198 (#443, rung from heartofgold). The
  unit-file `grep` was run and shows `BIAS_TEE=0`. Docs only.

## [S152] — 2026-10-10 — LoopJsonWriter's service placement and the deploy note corrected (`eaglehunt-ops#395`, #441)

- **`docs/ARCHITECTURE.md` §1 and §2 now put `LoopJsonWriter` last in `process_services`, with
  `data_services` empty.** That is what the live `weewx.conf` (read redacted, `marvinctl conf … Engine`)
  and `weewx.conf.example` both say, and has been since 2026-07-12; the docs had said `data_services`
  since S16 until the dashboard's public how-it-works audit found it. `loop_json_writer.py`'s DEPLOY
  docstring now describes the tenant-root checkout and `marvinctl pull` plus a restart (DEC-0150)
  instead of the NAS `scp`; the decoy-copy warning stays. Docs and a docstring only: no image, no
  deploy, prod untouched. `DRIFT_REPORT.md` Q3 keeps its S-early reading as a dated record.
- **Ops check-in (ops S77):** no cutover in flight, nothing Class C; `eaglehunt-ops#357` is HLF's to
  accept and ops's to close, `#358` waits on the owner's off-screen address check, `#110` stays
  deferred. `weewx#440` (the dashboard's ask to package `loop_json_writer.py` as an installable
  extension) is weewx's own; design first, no deadline.
- Watches: `soak_check.sh` 14 passed, 5 warnings (all expected), 0 failures; no `bar_absolute` fallback
  warning in `weewx.log`, and `station pressure` still arrives each fetch. The new small traps are in
  `docs/GOTCHAS.md` §3, with S151's, which had been sitting in `BOOT.md`. S149 and S148 rolled to the
  archive verbatim.

## [S151] — 2026-10-07 — the secret gate's four detector holes closed (#421, DEC-0210)

- **`scripts/check_secrets.sh` now scans quoted key names, knows `secret_key`/`access_key`/`private_key`,
  stops flagging `os.getenv(`, and judges the allow-list per match instead of per line.** Controls
  first, shown red against the old gate; 190 controls green; fourteen of fifteen mutations of the new
  alternates go red (the fifteenth is unkillable by construction). Three test fixtures took `YOUR_*`
  placeholders and `PASSWORD` joined the key list, because the quoted-key change made four tracked
  lines visible. Prod untouched; v2.0.20 soak 19/0/0, no `bar_absolute` fallback warning.

## [S150] — 2026-10-06 — WeatherLink's `bar_absolute` becomes weewx's `pressure` (DEC-0209, `eaglehunt-ops#357` option A); v2.0.20 in prod the same night

- **v2.0.20 is in prod since 2026-10-06 22:15:14 ET.** PR #433 moved the stamp; built on marvin
  from `dev`@`9a86c97` (image `f617c9ca…`); `exec-ro` sha of the seven baked modules against
  v2.0.19: only `pressure_service.py` differs, equal to `dev`'s. The first fetch (22:17:19) logged
  `station pressure 29.534`; the first record (22:18:00) carries `pressure 29.534`, `altimeter
  30.130` against the derived rows' 29.526 / 30.122 — a +0.008 inHg step, `barometer` unchanged
  (DISC-0002 filled). Zero WARNING/ERROR lines since the restart; three archive minutes lost to it.
  `soak_check.sh`: 19 passed, 0 warnings, 0 failures (an earlier run inside the acquisition gap
  flagged ARCHIVE STALLED, as expected). `:v2.0.20` pushed to Docker Hub with `marvinctl push` at
  22:19 ET, Hub's digest equal to prod's (`f617c9ca…`). Tagged `v2.0.20` on `9a86c97` with a GitHub
  release.
- **Docker Hub `:latest` moved from v2.0.13 to v2.0.20** (22:52 ET, owner route): `docker buildx
  imagetools create` from the laptop, registry-side, same index digest as prod. The first attempt
  failed `insufficient_scope` on the stored Hub credential; a fresh `docker login` by the owner
  fixed it. Recorded in CONSTANTS as the measured shape of the owner route.
- **`dev` promoted to `main` as v2.0.20, tag `prod-baseline-20261006`** (106 commits, S122 → S150).
  Found while doing it: `main` was v2.0.16's promotion (`prod-baseline-20260904`, #324) plus the
  misrouted #338, not v2.0.13 as BOOT and CONSTANTS had said since S122; both corrected. The merge
  conflicted in ten docs and `ops/campaign_analyze.py` (#338's hunks against `dev`'s later
  rewrites, #339 having already carried its content to `dev`), every conflict resolved in `dev`'s
  favor and the result's tree checked equal to `dev`'s.
- **`pressure_service.py` reads `bar_absolute` beside `bar_sea_level` and injects it as `pressure`**
  when the packet's is null; weewx's `prefer_hardware` keeps it, so the archive's station pressure is
  measured and `altimeter` derives from it instead of from the reversed sea-level value. Without the
  key nothing changes (one warning). Five new tests; the S82b injection test split in two. Baked, so
  it rides a v2.0.20 release — not built this session.
- **Both consumers answered on `eaglehunt-ops#357`** (dashboard 09-29, HLF S362, rung from here):
  neither reads `pressure_inHg` or `altimeter_inHg`; HLF needs the value in the archive. The owner
  chose (A). `DISC-0002` records the boundary (timestamp and shift filled at the deploy); INTERFACES
  §1 rewritten; the ROADMAP line closed; CWOP noted as the one uploader that moves (it posts
  `altimeter`).
- **The station's response carries the key (owner-run probe, the in-session `marvinctl exec` was
  classifier-denied as a production read):** the barometer sensor's record (type 242, data
  structure 19) reads `bar_absolute = 29.534` beside `bar_sea_level = 30.127`, `bar_offset = 0`,
  inHg — one record, the shape the code assumes. The probe printed key names and `bar_*` values
  only.

## [S149] — 2026-10-02 — v2.0.19 in prod (DEC-0208): weewx 5.5.2, the rapidfire endpoint confirmed live

- **weewx 5.5.0 → 5.5.2 is live as `:v2.0.19` since 2026-10-02 00:18:38 ET.** PR #429 moved the
  Dockerfile stamp and `soak_check.sh`'s fallback (`ws.6` canary unchanged: no driver change); built
  on marvin from `dev`@`fee78e3`. `exec-ro` against v2.0.18: the Go binary and the five baked
  modules are sha-identical, only the engine differs. `soak_check.sh`: 19 passed. Tagged `v2.0.19`
  with a GitHub release.
- **`:v2.0.19` is on Docker Hub: the first real `marvinctl --tenant weewx push`** (00:31 ET, exit 0).
  The manifest's `publish` line had been ratified since 2026-09-04, so `eaglehunt-ops#265`'s trigger
  fired; commented there. Hub's digest equals prod's index digest. `:latest` stays at v2.0.13 (owner
  route); v2.0.17 and v2.0.18 were never pushed.
- **The one prod-visible change is confirmed.** The rapidfire thread now posts to
  `rtupdate.wunderground.com`. Its failures never reach `weewx.log`, so the check was external: the
  station's public wunderground.com page read CONNECTED, 2 seconds old, after the restart.

## [S148] — 2026-09-30/10-01 — #423's swap path proved end to end as `t-weewx`; `weewx.service` under #360's flags, accepted

- **No campaign was queued** (the schedule has been empty since DEC-0128), so the owner chose a
  test-only one: new arm `T` (prod's cmd plus an explicit `-ex 0`, the flag's default), then
  `BASELINE`, driven by two hand-started passes of `weewx-rx-experiment.service`. No timer and no
  `install`: the tenant-root snapshot was verified byte-identical to the live conf, and the state
  file was seeded over sftp. PR #427; its dates moved once when it sat unmerged past the first
  terminator.
- **Both passes worked.** 2026-10-01 21:04:30 ET, `NONE -> T`: config write verified, restart through
  `sudo -n marvin-own weewx restart`, healthy in 106 s via `systemctl is-active`. 22:31:22,
  `T -> BASELINE`: live conf restored byte-exact (mode 0600 kept), harvest wrote 17 rx and 85 dup
  rows under `T`, no mail failure. Schedule stood down again on the closeout PR.
- **`eaglehunt-ops#360`: the 21:04:30 restart was also `weewx.service`'s flag restart.**
  `NoNewPrivs: 1`, every capability set 0, uid 996. One record lost (21:05), 21:06 partial with
  `rxCheckPercent` NULL, 21:07 at 100%. Posted; heartofgold confirmed on the box.
- `GOTCHAS.md` §3: `marvinctl grep` also refuses `/` in a pattern. S144 rolled to the archive.

## [S147] — 2026-09-30 — `rx_experiment.sh` runs as `t-weewx` (#423, MARVIN-DEC-0189)

- **Campaigns would have refused at preflight, and then aborted.** marvin moved
  `weewx-rx-experiment.service` from root to `t-weewx`. Preflight's `systemctl cat` went through
  `marvin-own`, which grants no read verbs; new `RX_READ_SYSTEMCTL` (default plain `systemctl`) does
  the reads. `health_ok` also ran `docker inspect` every pass, which fails without the docker group,
  so every swap would have timed out; new `weewx_running()` asks `systemctl is-active` in systemd
  mode. Docker mode is unchanged. Five tests; three fail against the old script.
- **Mirrors and docs.** `ops/weewx-monitor.service` and `ops/weewx-rx-experiment.service` are now
  verbatim copies of marvin's installed units (credential file under `/etc/marvin/env.d/weewx/`, the
  old tenant path a root-owned symlink that must stay a symlink). `ARCHITECTURE.md` corrected.
- **Not verified:** no arm swap has run end to end as `t-weewx`. The first campaign is that test.
- **weewx 5.5.0 → 5.5.2 staged for v2.0.19 (DEC-0207), not built.** PR #420's green checks proved
  nothing (CI installs only pytest; the tests stub weewx). New `ops/weewx_bump_check.sh` boots a
  scratch station on the Simulator with our baked modules; it passes on 5.5.2 and fails on 5.5.0. The
  one prod-visible change: with `rapidfire` and `archive_post` both on, 5.5.2 posts the rapidfire
  thread to `rtupdate.wunderground.com` (5.5.0 used the archive URL for both). Dependabot now
  targets `dev`; #420 targeted `main`.
- **Merged and one prod restart.** #424 and #425 are on `dev` (`a039a65`); #420 closed. At marvin's
  request (`eaglehunt-ops#360`, `MARVIN-DEC-0191`) `weewx-influxdb.service` was restarted 13:53:45 ET
  to pick up `--cap-drop ALL` and `no-new-privileges`: `NoNewPrivs: 1`, `CapBnd` 0, the next archive
  post went through. The `weewx.service` restart is left for the owner's window.

## [S146] — 2026-09-29 — v2.0.18 in prod (DEC-0206): DEC-0205's driver and uploader fixes, the monitor's #413 restarted; ROADMAP full pass; ERR-0010; a wrong INTERFACES claim corrected

- **Deployed, the owner's go at each prod step (DEC-0206).** #419 (Dockerfile stamp, `soak_check.sh`
  canaries) merged 09:30 ET and was pulled. The monitor restarted 09:31:16 (`Remedy armed: … none`,
  clean for seven hours). The image built in 13 s on BuildKit's cache (09:31:33 to 09:31:46) and was
  verified by `exec-ro` sha256 of 224 baked files against v2.0.17: exactly four differ, each equal to
  `dev`@`4fd9039`. Cutover 16:37:37: banner `0.20+ws.6`, 129 INFO and 0 errors in four minutes, soak
  19/0/0, first real record 100% (16:38 and 16:39 missing while the hop re-acquired).
- **Tagged `v2.0.18` on `4fd9039` with a GitHub release.** Not on Docker Hub (`eaglehunt-ops#265`).
  #402 to #405 closed with deploy evidence; #421 filed for the secret gate's four detector holes.
- **Records.** #408 recorded as deliberate (the parent init would start a second set of Wunderground
  threads). ERR-0010 logs OWM's 10× low `rain_1h` and Windy's wrong-window `precip` since 2026-05-21.
  ROADMAP tripwire ran: four lines moved, P0.7 opened, next check S156.
- **INTERFACES.md was wrong and is corrected.** It said the archive's `pressure` and `altimeter`
  columns go NULL (DEC-0091). They are derived by `StdWXCalculate` from the sea-level `barometer`
  and populated in 99.5% of rows. Found while answering `eaglehunt-ops#357` (HLF's `bar_absolute`
  ask); the design is not started, and the reply on the tracker gives two shapes. The stale comment
  in `pressure_service.py` waits for that work, since editing it changes the baked file.
- **Other tracker.** `eaglehunt-ops#360` answered for weewx (cap-drop, no-new-privileges and
  `nosuid,nodev` are all fine; two gaps named).
- Closeout: DEC-0206; GOTCHAS gains eight traps (§1 ×3, §2 ×3, §3 ×2); S143 rolled to the archive.
  S145's seven worktrees and fourteen local branches removed after each was checked against its
  merged PR. heartofgold's CHANGELOG row pushed (`ebe2a59`).

## [S145] — 2026-09-28/29 — Code audit (DEC-0205): 39 findings, the ten high ones fixed on seven PRs; driver to 0.20+ws.6 (unreleased)

- **Audit.** Six read-only reviewers (Sonnet ×5 by file set, Haiku ×1 cross-ref) over the whole tree
  at `7d06cbf`; every high finding re-verified by the main thread before filing. Record:
  `docs/CODE_REVIEW_S145.md`. Two subagent false zeros caught by hand (GOTCHAS §1).
- **Filed.** #402 driver slot-count seed off by one · #403 monitor FULL OUTAGE phase dependence ·
  #404 an unknown `REMEDY_MODE` runs the USB reset · #405 OWM/Windy rain in cm, not mm · #406 ws.N
  stagnant since 2026-08-11 · #407 soak_check image default stale · #408 OgoXe init divergence
  undocumented · #409 secret gate lacks a control per class · #410 vacuous tests · #411 order-dependent
  suite · `eaglehunt-ops#358` (private) planted addresses.
- **Fixed and merged to `dev` 2026-09-29 (owner's go, squash, each behind green checks).** #412 driver (ws.6, 14 header entries) · #413 monitor · #414
  uploaders · #415 gate (63 → 160 controls; mutation kills 35 → 101 of 110) · #416 `tests/conftest.py`
  · #417 soak_check · the docs PR (README table, influx ws.2, inventory recount +1239/−167, lheijst#23
  status, OgoXe notice, this closeout). Combined tree: 591 passed / 17 skipped in both orders.
  Issues #406–#411 closed at merge; #402–#405 stay open until v2.0.18 and the monitor restart.
- **S144 job 1 done:** `ISS battery: OK` in three 6-hourly reports. **Job 2 moot:** the dupgate patch
  applies clean (offset 0, fuzz 0) to today's tarball.
- Closeout: DEC-0205 logged; DEC-0199 amended; `MANIFEST.md` row for the review record; GOTCHAS §1/§2
  gain four traps.

## [S144] — 2026-09-28 — DEC-0200 verified overnight; #394's ISS battery flag surfaced by the monitor and cleaned at the source (DEC-0203); v2.0.17 in prod (DEC-0204); `CONSTANTS.md` marvin rows re-verified

- **DEC-0200 verified (job 1).** 733 of 734 dark archive rows from 09-27 17:41 to 09-28 12:32 ET
  read UV 0. The other is the partial first record of S143's restart (22:59, after two minutes with
  no rows). None fell in (0, 0.05), and none was an exact 0.02 or 0.04. The same query flags all 747
  dark rows of the pre-fix night (positive control). Recorded in DEC-0200's own row and body.
- **#394 triaged, designed with the owner, and built (job 2, DEC-0203).** `txBatteryStatus` was
  archived and shipped to InfluxDB and WeatherCloud, but shown nowhere. All 10 of its historical flips
  were corrupt frames at outage onsets, not the battery.
  - `weewx_monitor.py`: each 6-hourly RF email gains an `ISS battery:` line. A one-shot low-battery
    email fires at 5 or more flagged minutes with healthy reception in one block, and re-arms after a
    clear block. No archived minute would ever have tripped it.
  - `rtldavis.py`: a co-rejected frame now drops its battery flags, and message types
    0x0/0x1/0xB/0xD/0xF condemn a frame like a bounds failure. 9 of the 10 flips now drop at the
    source. It also closes the 09-22 phantom-gust and 09-25 baseline-poisoning paths.
  - 16 new tests. Pre-fix, 4 fail on their own assertions, and mutations of the gate, the latch and
    the key set are each caught. Gates: ruff clean, pytest 532 passed and 17 skipped, mypy clean over
    73 files. The secret scan is clean, with its identifier, IP and credential checks each
    positive-controlled.
  - Mid-decision, the owner was quoted "8 of 10" for the driver fix, a count that treated delta
    trips as proof. The corrected tally (6 by bounds, 9 with the message-type proof) went back to
    the owner before any code. The trap is now in `GOTCHAS.md` §1.
  - PR #399 merged at 13:21 ET (`1dd3026`). The monitor was deployed self-service at 13:21:52
    (sha matches `dev`); its first `ISS battery:` line is due in the 18:00 RF report.
- **v2.0.17 built and cut over, on the owner's go at each prod step (DEC-0204).**
  - PR #400 (`f255efb`) added a `.dockerignore` allowlist, since marvin's build verb is a plain
    `docker build` of the tenant root, which also holds the archive, conf backups and InfluxDB
    data. It added a test pinning the list to the Dockerfile and a v2.0.17 version comment.
  - Built on marvin from the tenant root with a 217 kB context. Checked against v2.0.16 by the
    sha of every baked file, only `rtldavis.py` (now `dev`'s) and the Go binary differ; the
    binary differs because of S126's GPLv3 notice (same `go1.26.0`).
  - Cutover at 13:32:38 by retagging `:marvin-live` and restarting. It booted clean, and the
    first record came at 13:34.
  - Tagged `v2.0.17` on `f255efb`, with a GitHub release. Not pushed to Docker Hub
    (`eaglehunt-ops#265`).
  - #394 closed with the deploy evidence.
- **Reception at the new USB port (job 3): no change.** It averaged 99.9% at both `7-1.2` (3.9 days)
  and `5-1` (20.5 days), with every hour within ±0.4 points. The move was missing from
  `CONSTANTS.md`'s hardware timeline and is now added.
- **`CONSTANTS.md` marvin rows re-verified (job 7).** The tenant root, both containers' user, image
  and mounts, and the rollback images all match. Three stale rows were corrected: releases retag
  `:marvin-live` rather than use `set-image` (its deploy dir is empty), marvin is the build host,
  and `:v2.0.14` is still present. The host-tools row is moot for this tenant. The local-infra-doc
  row stays unverified, since the read guard blocks it, correctly.
- lheijst/rtldavis#7 still has no reply (job 5). Jobs 4, 6 and 8 carry forward unchanged.

## [S143] — 2026-09-27 — The loop feed moves into `weewx-data/feed/`, and `eh-proxy` now mounts only that (`eaglehunt-ops#348` complete, DEC-0202); PR #396 merged

- **PR #396 merged** (S142's DEC-0201 and handoff) as squash `0d79daf` at 22:30 ET. S142's worktree
  and branches were removed, along with the stale `claude/pensive-borg-1958f0` (its one commit
  landed as PR #338 on 2026-09-05).
- **`eaglehunt-ops#348` step 1 applied, owner-approved.** The dashboard (S316) and marvin (S54)
  agreed on a symlink transition that needs no synchronized window.
  - `[LoopJsonWriter]` `path`/`current_path` now point at `/opt/weewx-data/feed/` in the live conf
    and in the tenant-root `weewx.conf.rx-baseline`. The baseline went through the owner root route
    as t-weewx at 22:54:57 ET. The live conf went as 996 via `marvinctl exec` at 22:56:28, after a
    dry run. Both stay 0600, and the pre-edit copies are in `conf-archive/`.
  - `feed/` was created at 0755. weewx restarted at 22:56:50, and the writer's startup line names
    the feed paths. The first packet landed about 106 s later.
  - At 22:58:37 the top-level `loop-data.txt` and `current.json` were swapped atomically for
    relative symlinks into `feed/`.
  - Right after, eh-proxy served `/loopdata` 200 at 1.4 s old. There were 0 ERROR, CRITICAL or
    tracebacks since the restart, against 101 INFO lines.
- **`eaglehunt-ops#348` finished the same night.** marvin flipped `eh-proxy`'s mount to `feed/` at
  23:20:56 ET (MARVIN-DEC-0183), and the dashboard's check passed at 23:22. weewx removed the two
  symlinks at 23:26:57 as t-weewx, leaving `feed/` untouched. Afterwards eh-proxy served `/loopdata`
  200 at 0.2 s old, with 0 errors against 27 INFO lines. Each step was posted on #348 and rung to
  the other two repos. The #396 merge was also posted on `eaglehunt-ops#347`, so heartofgold can
  tick weewx's row.
- **Docs:**
  - DEC-0202.
  - `CONSTANTS.md`: the Loop-JSON and compat-path rows, plus a new live-config deviation row
    carrying marvin's two `feed/` rules.
  - `docs/INTERFACES.md`: the paths are configurable, and a consumer must bind the directory, not
    the files.
  - `docs/CONVENTIONS.md`: its S55-era infra table, a stale second copy that still named the NAS as
    prod, is now a pointer to `CONSTANTS.md` (BOOT job 8's CONVENTIONS item).
  - `docs/GOTCHAS.md` §1: `weewx.log` timestamps are ISO, so a syslog-shaped window filter reads as
    a false zero.
  - `docs/GOTCHAS.md` §3: `ssh -G` trips the marvin guard, and ConfigObj needs
    `interpolation=False`. The second was re-hit because §3 went unread before the marvin task.
- Gate: ruff clean · 516 passed / 17 skipped · mypy clean, 72 files (fresh cache) · secret gate 0 on the
  staged files, positive-controlled (identifier, private-IP and credential plants each exit 1).

## [S142] — 2026-09-27 — Config backups moved out of the shared `weewx-data` top level into a 0700 `conf-archive/` (DEC-0201); `CONSTANTS.md` NAS rows corrected

- **Premises re-checked read-only first.**
  - The NAS overlay that `CONSTANTS.md` described was retired on 2026-09-05 (MARVIN-DEC-0134).
    `nfs-server` is disabled on marvin, the NAS path is gone, and there are no NFS client mounts.
    `/volume1/docker` holds only DSM system folders, and its `#recycle` is empty.
  - On marvin, a sweep of every container's mounts found the dashboard's `eh-proxy` (994:984)
    mounting all of `weewx-data`. File mode is the only boundary there.
- **Applied 2026-09-27 19:13:58 EDT, owner-approved.** One `marvinctl exec` as t-weewx moved 27
  `weewx.conf.*` backups and a pre-S13 zip into `weewx-data/conf-archive/` (dir 0700, files 0600).
  The script pinned the file list and aborted on any drift; it was dry-run in five cases first. The
  live conf was untouched and there was no restart. A names-only sweep afterwards found nothing else
  credential-shaped in reach.
- **Found a recurrence path in weewx 5.5.** `weecfg.save()`, which every conf-rewriting `weectl`
  command uses, parks `weewx.conf.<timestamp>` beside the live conf and rewrites the live conf at
  umask 0644. The re-chmod-and-archive rule is now in `CONSTANTS.md` and `GOTCHAS.md` §3.
- **Filed `eaglehunt-ops#348`** for the dashboard and marvin: narrow `eh-proxy`'s mount to a feed
  subdir. Single-file binds won't work, because atomic renames pin a stale inode. The specifics are
  in the gitignored local-infra doc, and rotation is the owner's separate call.
- **DEC-0200 confirmed on the InfluxDB side** (HLF S349): the `weewx` bucket reads UV exactly 0
  from 18:30 ET. `eaglehunt-ops#343` closed with a comment (S141's job 2).
- **`eaglehunt-ops#347` answered (owner-approved in chat).** `CLAUDE.md`'s Estate context block
  was re-adopted verbatim from heartofgold's 2026-09-27 app block (MARVIN-DEC-0180), with
  `<service>` = `weewx`. The deployment record is now `heartofgold/host/` (the units plus
  `tenants.d/weewx.conf`), not the deleted `compose/weewx/`. The image pin stays on the box.
- **The secret gate's identifier check was silently skipped in this worktree** (its gitignored
  pattern file doesn't follow a worktree). The file was copied in, and the check was then run live
  and positive-controlled (`GOTCHAS.md` §1).
- Docs: DEC-0201; `CONSTANTS.md` (NAS rows re-verified against live state, plus a new live-config
  row); `GOTCHAS.md` §1 and §3; `BOOT.md`. S138's entry rolled to `CHANGELOG-ARCHIVE.md`.
- Gate: ruff clean · 516 passed / 17 skipped · mypy clean, 72 files · secret gate 0, with the IP
  and identifier checks each positive-controlled.

## [S141] — 2026-09-27 — UV diode-floor correction: DEC-0080's exact-code zero extended to UV's two dark codes (DEC-0200, `eaglehunt-ops#343`)

- **Checked in with ops on `#343`.** The thread had closed 23 s after the owner put the UV fix on
  weewx. Posted the measurement and asked ops to confirm there was no later stand-down call
  ([comment](https://github.com/WeatheredScientist/eaglehunt-ops/issues/343#issuecomment-5860016912)),
  then rang the ops session.
- **Measured before designing (prod archive, 08-12 → 09-27).** UV's dark floor is two codes, not
  one: `uv_raw 2` (0.04) in 96.9% of rows, `uv_raw 1` (0.02) in 2.5%, in runs of minutes, and never
  0 or 3. The same pass re-verified DEC-0080's solar floor as clean: one code, with `sr_raw 2` only at
  twilight.
- **The owner chose the two-code exact window**
  `UV = UV if UV is None else (0 if 0.01 < UV < 0.05 else UV)` over the thread's one-code line.
  `weewx.conf.example` carries it. The new `tests/test_diode_floor_corrections.py` pins both
  diode-floor lines under weewx 5.5's own `StdCalibrate` eval semantics (10 tests,
  positive-controlled).
- **Applied live 2026-09-27 17:39:57 ET.** A container dry-run came first. The owner approved the
  Class C root-route `sed` over the live conf and the tenant-root `.rx-baseline`; the mint was refused
  once and succeeded on the ladder's retry. `weewx.service` restarted at 17:40:18 and booted clean.
  First dusk verified the same evening: UV read 0.0 from 18:29 with solar ~16 W/m², where it
  read 0.04 before the fix. The full-overnight check is `BOOT.md` job 1.
- Docs: DEC-0200; a `CONSTANTS.md` live-config deviations row; `docs/INTERFACES.md` now says the
  radiation/UV dark floors are zeroed by config, with this station's apply dates.
- Gate: ruff clean · 516 passed / 17 skipped · mypy clean, 72 files · secret gate 0
  (positive-controlled).

## [S139] — 2026-09-19 — `docs/ARCHITECTURE.md` re-verified against live marvin state (BOOT job 5)

- Doc hadn't been touched since S17 (2026-07-04) and had drifted across the DEC-0118 marvin move:
  stale weewx version (5.3.1 → 5.5.0, verified live), stale LNA/bias-tee claim (LNA is out,
  `BIAS_TEE=0`), a NAS-pathed mount table duplicating (and out of sync with) `CONSTANTS.md`'s own
  table, and a NAS-side monitor section describing a DSM-Task user that no longer exists. Section
  3's mount table is now a pointer to `CONSTANTS.md` instead of a second copy (STANDARD rule 5).
  Section 7 rewritten for `weewx_monitor.py`'s current shape: `weewx-monitor.service`,
  `User=t-weewx`, `REMEDY_MODE=none`, and why `usb_reset.sh` doesn't apply on marvin's topology.
  `CONSTANTS.md` itself checked out accurate on everything verifiable — no changes needed there.
  Two rows stay flagged unverified (marvin host tool availability, `LOCAL_INFRA.md`'s marvin
  entry) — both need either an interactive host shell or reading a secret-bearing file the
  read-guard rightly blocks. PR #392.
- Closeout ran late (this entry + the `BOOT.md` pointer rewrite land at S140's session start,
  per `ops#218`'s "closeout debt" recovery path — the session that did the work ended without
  running its own closeout).

## [S138] — 2026-09-14 — Tier-file conformance (`eaglehunt-ops#312`/`#313`); freeze-rate re-read confirms DEC-0088 (DEC-0198); `#373`'s full-outage alert class (DEC-0199)

- **`eaglehunt-ops#312`/`#313` fixed.** `BOOT.md` gained its three missing universal sections
  (`## Current state`, `## Files needed at session start`, `## Style`); `MANIFEST.md` gained the
  coverage row for 9 repo-root WeeWX runtime modules (`rtldavis.py`, `influx.py`,
  `loop_json_writer.py`, `ogoxeUploader.py`, `owm.py`, `pressure_service.py`,
  `dewpoint_service.py`, `wcloud.py`, `windy.py`). `MANIFEST.md`'s own cap stays over (4816 vs
  4000 chars) — the new coverage row is required content; coverage-beats-cap per OPS-DEC-0101 and
  S136's own precedent on this file (`eaglehunt-ops#306` commented, left open). PR #387.
- **DEC-0198: freeze-rate re-read confirms DEC-0088's 1.31/day; S131's 4.03/day was that
  session's own confound.** Checked `weewx.service`'s own uptime first (continuous since
  2026-09-07 23:42:48 EDT, zero restarts — a genuinely quiet window) before trusting the
  re-measurement. Fresh `ops/freeze_baseline.py` read: current 24h/36h/48h/72h rolling windows
  all 0 freezes, 0.0th percentile. Of 49 freezes over 17.6 d, 24 cluster on 2026-09-07 — the day
  S131 ran and ported this script to `marvinctl` (DEC-0152) — including one 8580s outlier;
  excluding that incident day, 25/~16.6d ≈ 1.51/day, matching DEC-0088/DEC-0083. `BOOT.md`
  blocker 1 reworded (mechanism itself, DEC-0068/DEC-0094, stays unproven); `ROADMAP.md`'s P0
  line reconciled. PR #388.
- **DEC-0199: `#373` closed — `weewx_monitor.py` gains a FULL OUTAGE reception alert class.**
  The driver-process side already had distinct escalating classes (DEC-0081/DEC-0120); the actual
  gap was narrower — `close_reception_window()`'s own alert treated every sustained sub-60%
  streak identically, which is what made the 09-07 incident's `WINDOW: 0/21 (0%)` log unreadable
  at a skim. New `classify_reception_alert()` cross-references two independent signals, either
  sufficient alone (same shape as `ops/freeze_baseline.py`'s RF-dead classification): every
  window in the sustain streak at literally zero packets, or the driver's own watchdog already
  escalated (`WD['escalated']`). Alert subject/log line say `DOWN`/`FULL OUTAGE` instead of `LOW`
  when either fires, naming which signal(s) tripped; recovery wording unchanged. 10 new tests —
  `close_reception_window()` had zero prior coverage. Not yet deployed to marvin (host-side
  daemon; needs `marvinctl pull` + a deliberate `weewx-monitor.service` restart). PR #389, DEC-0199
  writeup PR #390.
- **`eaglehunt-ops#326`/`#320` answered**, cross-repo dispatch ring received: probed the new
  `marvinctl notify-log weewx.service` verb (clean, "no page recorded" shape confirmed), posted
  verbatim, rang the live ops session back.
- **Session-start checks, nothing new found beyond the above.** `estate-context-heartofgold`/`-2`
  branches re-confirmed stale/local-only (neither on `origin`, both predate a large chunk of
  current `dev`); the closeout-debt hook's repeated flag was the same harmless shape each time —
  a BOOT.md-content commit and its own merge commit landing "after" it.
- Gate: ruff clean · 506 passed / 17 skipped · mypy clean, 71 files · secret gate 0.

## [S137] — 2026-09-13 — Adopted the cross-repo dispatch ring protocol (`eaglehunt-ops#321`, DEC-0197)

- **`eaglehunt-ops#321` answered.** `CLAUDE.md`'s Session ritual gains a **Cross-repo dispatch**
  bullet next to the existing inbox-pull step: after posting a tracker comment asking something of
  another repo, ring that repo's live session (`ListAgents`) with one line; receivers read, act
  within their own permissions, answer on the tracker, and ring back; nothing Class C rides a
  message. Wording mirrors hlf's/coffeeradar's/heartofgold's already-adopted text. PR #385, merged
  to `dev`. Logged as DEC-0197 — no ROADMAP line touched.
- **Session-start checks, nothing new found.** This repo's own tracker (#380/#373/#370/#337) and
  the ops `repo:weewx` inbox (#313/#312/#306/#265/#110) were already fully reflected in `BOOT.md`'s
  S137 job list. `estate-context-heartofgold` confirmed old/merged-away history, not a stranded PR.
  The closeout-debt hook's flag against `8111407` was a false alarm: that commit **is** the
  `BOOT.md` fold-in of S136's post-closeout cross-repo replies, not undocumented drift.
- Gate: ruff clean · 496 passed / 17 skipped · mypy clean, 70 files · secret gate 0.

## [S136] — 2026-09-09 — `backfill_container.py` fixed to run self-service against marvin (DEC-0196); `MANIFEST.md` trimmed (`eaglehunt-ops#306`); ROADMAP tripwire reconciliation

- **`ops/backfill_container.py` fixed (DEC-0196), closing the gap behind three separate ad hoc
  incident workarounds** (DEC-0151, DEC-0153, the ERR-0009 attempt near DEC-0155). It was broken
  as committed — a never-filled `INFLUX_ORG` placeholder, a dead compose-network hostname, and a
  read-write connection against the live production archive. Now reads
  `server_url`/`org`/`bucket`/`token` straight from the container's own mounted `weewx.conf` via
  `configobj` (the token never crosses a transcript), connects read-only, and requires
  `--start`/`--end` instead of defaulting to stale one-off incident dates. Verified live with
  `--dry-run` against the real running container — 870 records correctly batched, zero writes.
  `ops/backfill_influx.py` unchanged in behavior, docstring only. PR #382.
- **`MANIFEST.md` trimmed for `eaglehunt-ops#306`'s estate-wide tier-file sweep**: collapsed the
  one real rule-9 violation (`CHANGES-FROM-UPSTREAM.md`'s 9 enumerated filenames → a class
  description), dropped the header's stale S94-specific size arithmetic in favor of pointing at
  `boot-cap-check.sh`, and fixed a stale "NAS-side daemon" reference for `weewx_monitor.py` found
  in passing. Residual size is a coverage-beats-cap case per OPS-DEC-0101, not further
  compressible without cutting real load-when guidance. PR #381.
- **Incidental finding, filed not fixed:** `marvinctl conf`'s server-side redaction catches
  `token` but not `server_url` — a real marvin LAN IP reached this session's transcript while
  verifying the above. Filed as `eaglehunt-ops#308`; heartofgold's live session notified directly
  per the standing cross-repo SOP.
- **`docs/ROADMAP.md`'s own ~10-session reconciliation tripwire fired exactly on time (due "by
  S136").** Full pass: nothing stale found. The P0 freeze-rate line deliberately still reads
  DEC-0088's 1.31/day — S131's 4.03/day reading stays unconfirmed and un-DEC'd pending a
  quiet-window re-read (`BOOT.md` job 1), so it belongs in `BOOT.md`, not here. P3's
  INTERFACES.md line re-verified current through DEC-0093. Next check: S146.

## [S135] — 2026-09-09 — HeartOfGold rename sweep: repo-wide search for stale `marvin` repo/tracker references (`eaglehunt-ops#299`)

- **Follow-up to the 2026-09-08 HeartOfGold bootstrap** (weewx-rtldavis#378): the marvin build repo
  merged into the estate repo at `~/Projects/heartofgold` — `~/Projects/marvin` → `~/Projects/heartofgold`,
  marvin's `STATE.md`/`DECISIONS.md` → `heartofgold/MARVIN-STATE.md`/`MARVIN-DECISIONS.md`, the NAS
  mirror `marvin.git` → `heartofgold.git` (frozen at `a63bc5c` as archive). `ops#299`'s last comment
  named the sweep of everything *else* pointing at the old names as the final open item — nobody
  outside a weewx session can grep this repo.
- **Full sweep result: one stale reference found**, everything else checked (`~/Projects/marvin`,
  bare `marvin`+`STATE.md`/`DECISIONS.md` adjacency, `marvin.git`, `marvin`+`repo` phrasing, `marvin`
  host-config paths) across every tracked file outside `ARCHIVE/` — every other `marvin` mention in
  this repo is the host/tenant name, unchanged by the rename, not the old repo. `docs/DECISIONS-FULL.md`'s
  DEC-0118 entry (dated, 2026-08-28/29 — provenance, not rewritten) named `` `marvin` repo,
  `MARVIN-DEC-0062` `` as a discoverability path; added a one-line pointer note after the entry rather
  than editing the historical text, per this session's own instructions.
- **No living doc (`CLAUDE.md`, `CONSTANTS.md`, `MANIFEST.md`, `BOOT.md`, `README.md`, runbooks,
  `ops/`/`scripts/`/`tests/` code and comments) carried a stale path** — the estate block landed
  correctly at `#378` and nothing else in this repo had drifted.

## [S134] — 2026-09-08 — `#370` outage diagnosed + fixed (DEC-0154); `eaglehunt-ops#288` closed with `ops/tenant_mounts.py` (DEC-0155)

- **`#370`/`#373` — the reception-outage crash loop diagnosed and fixed, not just tracked.** The
  RTL2838's physical port move left the running container's `/dev/bus/usb` view stale (`weewx.service`
  started before the move) — DEC-0075's "stale container view" signature, seen for the first time.
  `marvinctl --tenant weewx restart weewx.service` (self-service) re-snapshotted the device tree;
  clean recovery verified against the archive, 23:42:48→23:45:00 EDT. `#373` filed for the monitor's
  own blind spot — its log read identically whether the station was degraded or fully dead the whole
  71 minutes — design question left open, not patched under incident pressure.
- **`eaglehunt-ops#288` closed.** `ops/tenant_mounts.py` derives a tenant tree-swap's restore list
  from live unit files, classifying every bind-mount source against this repo's own git tree
  (TRACKED / IGNORED / UNDOCUMENTED) instead of trusting a hand-curated list — the exact gap that let
  DEC-0150's swap miss `influxdb/`. Live-verified against marvin: reproduces DEC-0151's real finding
  independently. 16 new tests, full suite green. Merged via PR #375.
- **Checked in on the rest of this session's tracker sweep, closed inline where possible:** #337
  found stale (this repo's own `ops/weewx-monitor.service` already has the fix; the bug is only in
  marvin's un-synced vendored copy — nothing to change here). ops#286/#287 confirmed already closed
  (S131). ops#265 confirmed unchanged (wired, unexercised, waiting on the next version cut). ops#110
  acknowledged (2027 sky-sensor plan, nothing to build yet).
- **Missing-InfluxDB-datapoints question, corrected mid-investigation.** First concluded the `#370`
  gap was permanently unrecoverable (true for weewx's own archive path) before realizing the
  co-located WeatherLink Live console's independent WU upload might have it — which a concurrent S132
  session confirmed and backfilled as `ERR-0008`/DEC-0153 before this session finished investigating.
  Correctly told the user EHWD's redirect back to weewx was structurally right either way (dashboard
  has no InfluxDB write path).
- **`eaglehunt-ops` S42 mislabel found and fixed:** this session's own `#373` issue body cross-referenced
  "`eaglehunt-ops#370`" — `#370` is this repo's own issue, not ops's, the same mixup S42 caught in the
  `ERR-0009` draft text. Edited the issue body directly.

## [S133] — 2026-09-08 — ERR-0009: DEC-0150 tree-swap's 11-minute gap logged as genuinely unrecoverable

- **Closes out the `eaglehunt-ops` S42 full-history-enumeration ask.** A concurrent ops session
  checked all 684 archive gaps since 2026-05-19; only 4 are infrastructure-caused. #1 (09-04
  cutover) already closed via ERR-0007; #3 (09-07 reception outage) closed this session's own
  ERR-0008; #4 (09-07 hardware-install incident) already backfilled per DEC-0151. This entry closes
  #2: the 09-07 14:15–14:26 EDT gap from DEC-0150's tenant-tree swap.
- **Tried the same WeatherLink→WU recovery ERR-0003/ERR-0005/ERR-0008 used — no source exists this
  time.** WU's own public history table has no reading between 2:15 PM and 2:29 PM local that day,
  landing almost exactly over our own gap. Both the archive boundary and the WU-side gap were
  independently re-verified here (not taken on the coordinating session's report alone, per this
  repo's standing rule).
- Logged as `ERR-0009` in `docs/DATA_ERRATA.md` — no correction possible, no DEC needed (nothing was
  decided; this documents a declined recovery, same shape as ERR-0004/ERR-0006).

## [S132] — 2026-09-08 — ERR-0008: 76-minute reception gap backfilled from the WeatherLink→WU path (DEC-0153)

- **Owner-requested backfill for a gap that landed and was tracked, but never documented here.**
  Between S131's close and this session, `#370` (chipset-xHCI USB re-enumeration
  degrading reception) and `#373` (a harder crash-loop while the owner moved the dongle back,
  22:29–23:45 EDT 2026-09-07, ~76 min zero-record gap confirmed against the archive) both landed on
  the tracker with no matching `DATA_ERRATA.md`/`DECISIONS.md` entry and no `BOOT.md` update.
- **Backfilled from WU's public history table for our own station** (the co-located WeatherLink
  Live console's independent upload target, same WU station identity as our own), after both
  machine-readable history APIs failed exactly as
  ERR-0005 already documented they would — `v2/pws/history/all` 401'd with the station's own upload
  key, no historical-read entitlement on this account, now confirmed a second time.
- **5 records** at `interval=15` inserted into the SQLite archive (backup first, daily summary
  rebuilt for 2026-09-07) and into InfluxDB (`backfill=1` field, DEC-0032 pattern) — cross-validated
  against the real archive's own boundaries at both ends before booking anything. Read-verified via
  the InfluxDB `operator` CLI profile (the weewx write-token can't read its own bucket back, an
  expected shape, not a defect).
- Logged as `ERR-0008` in `docs/DATA_ERRATA.md`; full account `docs/DECISIONS-FULL.md` DEC-0153.
  `#373`'s own ask (should the monitor escalate a full-outage alert class) is left open
  — a design decision, out of scope for this backfill.

## [S131] — 2026-09-07/08 — Last of the NAS-ssh transport retired: freeze_baseline.py, stall_baseline.py, soak_check.sh ported to marvinctl (DEC-0152)

- **PR #369 (ops#286):** `ops/freeze_baseline.py` + `ops/stall_baseline.py` ported off dead NAS-ssh
  to `marvinctl --tenant weewx` — `stall_baseline.py` had to move too, since `freeze_baseline.py`'s
  own `main()` calls it directly and porting only the two named functions would still leave the
  tool unable to run. Dropped a dead `DATA DROUGHT` grep found unused while rewriting the transport.
- **PR #371 (ops#287):** `ops/soak_check.sh` fully rewritten for `marvinctl` — a dozen checks fed by
  one remote ssh round trip become ~15 separate calls, with windowed counts done by `cat`-ing the
  needed rotated log(s) once and filtering locally by string comparison. **Fixed a real bug along
  the way:** the old `EXPECT_IMAGE` canary compared image tag strings, but marvin's deploy flow runs
  containers under a local alias tag — a string compare would have failed permanently on a healthy
  station. Now compares image ID via `marvinctl check-image`. `tests/test_soak_check.py` (broken by
  the transport change, not named in ops#287) rewritten around a fake `marvinctl` stub; 22 tests.
- Both scripts verified live against marvin end to end. Full account: `docs/DECISIONS-FULL.md`
  DEC-0152.

## [S130] — 2026-09-07 — Post-hardware-install incident: influxdb restored, gap backfilled, weewx-monitor pidfile bug fixed (DEC-0151)

- **Filed `ops/soak_check.sh`'s NAS-hardwiring as its own tracker item**, [ops#287](https://github.com/WeatheredScientist/eaglehunt-ops/issues/287), cross-linked from ops#286 (PR #366).
- **Incident:** hardware installs required a graceful `weewx.service` stop at 17:09 EDT; DEC-0150's
  landmine list never named `influxdb/` (not git-tracked) and a bind-mount-follows-inode effect
  masked the gap until that stop. First post-install boot of `weewx-influxdb.service` hit empty
  root-owned placeholders and crash-looped. Root-caused and the store restored by the marvin-side
  session; verified independently here before acting on the report.
- **Recovery, self-service throughout:** started `weewx-influxdb.service` (42/42 shards clean,
  buckets confirmed); backfilled the archive→Influx gap via an ad hoc `marvinctl exec` into the
  **live** container (`exec-ro` turns out to have no network egress at all), reading the token
  straight out of the mounted `weewx.conf` so it never touched this session's transcript. Window
  bounded from `weewx.log` ground truth (last good 17:08:00 EDT, first good-after 20:52:00 EDT) —
  34 records posted, verified via `influx query`.
- **Fixed `weewx_monitor.py`'s PID guard** (crash-looping since 19:51, alerting/watchdog dark the
  whole time): the old `os.path.exists('/proc/<pid>')` check can't tell "the old monitor is alive"
  from "some unrelated process now owns that number" — post-reboot the number landed on
  `weewx.service`'s own docker-run process. Replaced with an `flock`-based lock, immune to PID
  reuse by construction.
- Full account: `docs/DECISIONS-FULL.md` DEC-0151.

## [S129] — 2026-09-07 — ops#257 limb 1 executed and closed; ops#272's weewx row unblocked (DEC-0150)

- **Executed DEC-0149's swap, live, on marvin.** `/srv/docker/weewx` is now a real `dev` git
  checkout with `origin` on the SSH deploy-key URL — `marvinctl --tenant weewx pull` verified
  working end-to-end (the obligation DEC-0149 carried forward, since CoffeeRadar's own `pull` was
  never proven). Mechanism turned out to be plain SFTP (`mkdir`/`rename`/`rmdir`/`get`/`put`), not a
  shell script over ssh — the tenant's forced command has no shell/clone verb, discovered by a
  failed attempt and confirmed against marvin's own source. No Class C mint needed for the swap
  itself (SFTP over a tenant alias is OPS-DEC-0193's advisory-allow); two incidental prep commands
  did need one, both owner-confirmed in chat.
- **Landmine list grew on inspection, not guesswork:** `weewx-data/` turned out to be entirely
  untracked by git, so it was restored wholesale (subsuming DEC-0149's individually-named
  `weewx.conf`/`archive/weewx.sdb`/decoy paths); `monitor.env`/`proxy.env` got the same treatment.
  **New finding:** `weewx_monitor.py` is git-tracked at the swap's own path but its live SHA didn't
  match `dev`'s tip (a real, previously-invisible merged-but-undeployed gap) — restored the live
  copy rather than letting the fresh clone silently deploy unreviewed monitor code; `dev`'s copy
  kept as `weewx_monitor.py.dev-tip-not-deployed` for a deliberate follow-up.
- **Outage ~9 min** (14:15:36–14:24:48 EDT) — longer than the pre-execution estimate, spent on
  verification/script-building with the service already down. Container's cgroup placement
  corrected as a free side effect of the restart (closes the standing `--cgroup-parent` gap,
  MARVIN-DEC-0141). `archive/weewx.sdb` and live data confirmed intact post-swap.
- `CONSTANTS.md`'s "Release mechanics" row and `weewx_monitor.py`'s deploy-layer row rewritten to
  describe the new self-service reality. Full body: `DECISIONS-FULL.md` DEC-0150.
- **Same session, on request: reconciled `weewx_monitor.py`'s dev-tip-vs-deployed gap.** Diffed the
  pre-swap deployed copy against `dev`'s tip — comment/docstring text plus one email-summary string
  correcting stale wording about issue #317's already-shipped driver fix, zero functional change.
  Adopted `dev`'s tip, restarted `weewx-monitor.service`, sha- and `Remedy armed:`-verified. Old
  deployed copy kept as `weewx_monitor.py.pre-reconcile-20260907`, not deleted.

---

## [S128] — 2026-09-07 — ops#257 limb 1: reconciliation shape decided (DEC-0149)

- **ops#257 checked in on** with the live ops session. Read marvin S29's precedent research
  (HLF/dashboard were clean fresh clones, no precedent; CoffeeRadar's comparable mess was fixed with
  a clean swap, not a diff). **Owner decided (DEC-0149): adopt the CoffeeRadar swap shape** — fresh
  clone in a `.git-recon/` scratch subdir inside our own tenant tree, live tree renamed aside intact,
  fresh clone dropped into place, documented landmine paths restored — over the originally-floated
  file-by-file diff-and-categorize plan. Needs no marvin gesture. Carries forward a required-not-
  optional obligation: a live `marvinctl pull` test after the swap, since CoffeeRadar's own `pull`
  was never confirmed working end-to-end. **Marvin's same-session review caught a missed hazard:**
  `weewx.service` runs continuously through the swap (unlike HLF/dashboard's clones), so the host
  loses path access mid-rename — the service must be stopped for the swap window, folded into
  DEC-0149. **Not yet executed** — `BOOT.md` job 1.

## [S127] — 2026-09-07 — `ops/campaign_analyze.py` ported to marvin, closing the DEC-0125/DEC-0128 method gap (DEC-0148)

- **ops#250 closed (DEC-0148).** `fetch()`'s NAS-ssh transport replaced with `marvinctl --tenant
  weewx cat`/`exec-ro`, matching the shape DEC-0125/DEC-0128 already proved by hand; the pure
  analysis core is untouched, all 14 of its tests pass unmodified. Verified against live data:
  reproduces Campaign C/D's historical arm means to the decimal. Found and documented along the way:
  `exec-ro` mounts the tenant root at its own host path (`/srv/docker/weewx/...`), not the live
  container's in-container path — never written down before. Decoupled `ops/freeze_baseline.py`
  (still NAS-hardwired, unported, same as `ops/soak_check.sh`) from `campaign_analyze`'s constants
  after the port silently broke it (caught by mypy, not inspection).
- **PR #360 merged.** `ops/freeze_baseline.py`'s NAS-hardwired finding filed separately as
  [ops#286](https://github.com/WeatheredScientist/eaglehunt-ops/issues/286).
- **Ops coordination sweep (their S40) answered.** ops#265: still "wired but unused," no action.
  ops#257 limb 1 / ops#272's weewx half: owner agreed to switch to pull-based marvin deploys
  (`marvinctl pull` once `git_branch` is set in the tenant manifest) — not yet done, waiting on
  marvin's side.

---

## [S126] — 2026-09-06 — GitHub Releases backfilled after 5 silent (DEC-0145), ops#278 closed with a full code trace (DEC-0146), first clean post-fix RF baseline read, two stale-doc corrections

- **#331 closed (DEC-0145).** Five annotated tags + GitHub Releases backfilled for v2.0.12–v2.0.16,
  anchored on verified-current commits (v2.0.14/15 on `dev`, folded into the v2.0.16 promotion
  rather than getting their own). `docs/CONVENTIONS.md` + `CLAUDE.md` now require the tag + release
  as part of any version-bumping promotion. Local tag cache found stale from the DEC-0127/DEC-0144
  history rewrites; remote tags were already correct.
- **Marvin unit fixes, both halves.** `weewx-monitor.service`'s `REMEDY_SYSTEMCTL` pointed at
  marvin's actual sudoers grant (ops#274) — confirmed correct by marvin against the real sudoers
  file, no changes needed. `weewx.service`'s `ExecStop=docker kill` shipped live (MARVIN-DEC-0137).
  GPLv3 §5(a) notice added to the dupgate patch (#327 closed), verified against a live fetch of
  upstream.
- **ops#278 closed (DEC-0146).** Foundation's DSM `rx_experiment.sh` tasks fired for 13 days past
  campaign close; traced the actual gating logic rather than re-asserting BACKLOG.md's S104 "looks
  harmless" read — no code path ever reached `weewx.conf` or the container, confirmed by a positive
  control (gain still 372). Also eliminates the DSM scheduler as a candidate for the unexplained
  2026-08-25 21:40 restart. `docs/CAMPAIGN-B-RUNBOOK.md` retired.
- **First post-v2.0.16 RF baseline read (BACKLOG.md standing watch): 100% mean reception across ten
  6-hour windows, zero RF-dead stall lines.** Blocker 2 stays open — nothing to measure yet is not
  evidence episodes stopped.
- **Upstream contribution posted: [lheijst/rtldavis#7](https://github.com/lheijst/rtldavis/pull/7).**
  Two tone passes trimmed the PR body from ~430 words to ~70 and dropped an internal version number
  meaningless to an upstream reader. Forked, applied `patch/rtldavis-dupgate.patch` after stripping
  its GPLv3 notice hunk (only meaningful in our own downstream copy). LloydR's complementary PR #2
  credited. `docs/UPSTREAM-THREADS.md` etiquette section gains a draft-structure rule from this
  feedback: postable text goes first, loudly separated from internal notes, not buried after them.
- **Cross-tenant permission fix on weewx's own tree:** HLF's move to a non-root container (ops#274
  item 5) broke their read-only mount of `weewx.sdb` (`-r-x------`, owner-only). Scoped ACL applied
  by marvin (`setfacl -m u:t-hlf:r--`, MARVIN-DEC-0139) rather than a shared group; HLF confirmed
  and redeployed.
- **Two stale-doc corrections caught while doing other work:** `BACKLOG.md`'s Campaign-A section
  still stated pre-DEC-0134/0135 reception figures with no caveat, unlike `ROADMAP.md`'s P2 header
  — fixed. A reception-summary email footnote still described the pre-#317 denominator mechanism —
  fixed.
- **`docs/GOTCHAS.md` updated**: OPS-DEC-0193 relaxed marvin release transport to advisory (one
  owner confirmation now, not two); three new tooling traps from this session (subagent checkout
  collisions without `isolation:"worktree"`, same-anchor `DECISIONS.md` conflicts across
  same-session PRs, `gh pr merge` needing a bare standalone call to get the advisory-allow).
- **ops#257 limb 3 settled** (weewx's own bookkeeping, checked directly rather than left open) —
  `marvinctl grep` reaches both the startup line and the reception-summary body; limb 1 stays open.
  **ops#274 item 5 answered**: weewx's container still runs as root, not yet ported to HLF's shape —
  same judgment-work gate as the `t-weewx`-as-root item, not a new gap.
  **Superseded later the same session — ported, see the DEC-0147 bullet below.**
- Gates, every PR: ruff clean · 475 passed / 17 skipped · mypy clean, 68 files · secret gate 0.
  Nine PRs (#344–#352) merged via the sanctioned wrapper; one same-session merge conflict (two PRs
  inserting at the same `DECISIONS.md` anchor) resolved by keeping both entries in DEC order.
- **ops#274 item 5 DONE (DEC-0147).** weewx's container moves from root to `t-weewx` (996:986)
  via `--user` on marvin's unit, not a baked `USER` — the image is public, so a baked uid would break
  every downstream user's bind mounts on upgrade. MARVIN-DEC-0106's udev rule already covers the
  dongle; two file fixes pre-staged (`chmod u+w` on `weewx.sdb`, `chown` on `weewx.log`). Cutover
  13:11:55 → 13:12:05 EDT (10 s recreate, no hot journal); uid 996 verified at the fd level
  (`rtldavis` holding the dongle); first archive record 13:15:00 (Influx-published 13:15:17);
  loop-JSON files self-healed to `t-weewx`; 0 error lines since; ~175 s RF acquisition is the
  restart's own cost, not this change's. Unit edit = MARVIN-DEC-0140.

## [S125] — 2026-09-05 — InfluxDB stage 3 closed out, closeout ritual gets a step 0 (DEC-0143), secret gate hardened against LAN literals (DEC-0144), Foundation-dark drill run clean

- **ops#270 stage 3, job 1a:** ran the transported `backfill_influx.py` for the 2026-09-04 22:13–22:43
  ET gap — 28 records posted (not the assumed 29; 22:40–22:42 don't exist in SQLite either, weewx's
  own restart for the cutover fell across those intervals). Filed ERR-0007, corrected
  `docs/INFLUXDB-MIGRATION.md`'s as-run record. Verified independently via `influx query` (28, exact).
- **`weewx-influxdb-backup.service`/`.timer`** drafted (PR #336), installed on marvin by marvin S28,
  armed self-service (`marvinctl enable ... --now`) — first fire confirmed 2026-09-06 03:15:00 EDT.
  Closes ops#270 stage 3 (d).
- NAS-LEASE `BACKLOG.md` cross-host item closed as moot — zero NAS I/O left to yield since the
  InfluxDB move (PR #336).
- Live-verified `SuccessExitStatus=2` and ops#257 limb 2's `:marvin-live` self-service tag are both
  already in production, ahead of BOOT.md's own stale notes on both. ops#257 limb 2 confirmed closed.
- **ops check-in:** ops#273 (CWOP verification never reads back through APRS-IS) answered and closed;
  ops#270's record count corrected (29→28, ERR-0007) and weewx's drill probes (§5.6) posted, all
  green. ops#274 (marvin self-service prompt audit) independently converged on the same "seven
  relaxations already shipped" picture as ops's own S39 sweep; surfaced one live correctness bug
  (`weewx-monitor.service`'s armed remedy would fail — `REMEDY_SYSTEMCTL=sudo systemctl` vs the
  actual sudoers grant), tracked against BOOT job 6.
- **DEC-0143 — adopted OPS-DEC-0195** (ops#218): the closeout ritual gets a step 0 — `BOOT.md`,
  `CHANGELOG.md`, and DEC rows ride the merge/promotion PR itself, never a deferred post-merge pass.
  Prompted by finding this exact gap in weewx's own history (S120, S122) while answering ops#218.
  Landed via PR #338 — misrouted to `main` instead of `dev` (caught and repaired same session, PR
  #339); a DECISIONS-FULL.md structural slip from the same edit (DEC-0143's insertion split DEC-0142's
  body) also caught and repaired in-session.
- **DEC-0144 — the secret gate gains a general private-IP/subnet detector.** ops#275 found a private
  LAN subnet in two 2026-08-15 commits — the same exposure class DEC-0127 already rewrote history for
  once. Rewritten again (owner-run, DEC-0127's precedent); the real fix is mechanical, not just
  another scrub: `scripts/check_secrets.sh` previously only caught credential-shaped values, so a LAN
  IP written as bare prose sailed through — proven blind before the fix, and proven live twice in one
  evening (this session separately posted a raw marvin IP to a GitHub comment on ops#270, caught by a
  peer session, not by any local mechanism). New pattern-based detector, hole class 7, 63/63 tests
  passing. The `gh` comment-body gap (no git hook reaches it) is filed as its own cross-repo issue
  (eaglehunt-ops#279), not patched here. PR #338/#339's stale-local-checkout problem repeated for
  this branch too (found by checking real mergeability, not the PR's own report) — both PRs rebuilt
  clean on the correctly-synced `dev`; #339 merged first, #340 rebuilt again on top once #339's
  squash-merge moved `dev` again, then merged.
- **ops#275 closed** — owner accepts the DEC-0144 residual (non-routable, no credential), same
  reasoning as ops#248. **ops#278 part 1 closed** — marvin's `weewx-rx-experiment.timer` was still
  enabled and firing every 10 min, stale residue from the retired campaigns (BOOT job 5); disabled
  self-service. Parts 2/3 (NAS-side vs marvin-side campaign state comparison, doc retirement) carried
  to next session.
- **ops#260 Foundation-dark drill, weewx's slice: run and closed clean.** T0 11:26 AM ET (a first
  attempt at 11:31 was voided — marvin could still reach Foundation through a partial UniFi block;
  restarted at a true T0 of 11:52 with the cable physically out). Three rounds of §5.6 probes
  (~12:02, ~12:17, post-restore ~12:24) — Influx health 200, unit active throughout with no restart,
  archive cadence unbroken at 1-minute records straight through the outage and the restore, zero NAS
  reference in `weewx.conf`. Zero dependency on Foundation observed at any point.

## [S124] — 2026-09-04 — DEC-0141 designed AND DEC-0142 executed the same night: InfluxDB serves from marvin since 22:35 ET; Foundation hosts no weather workload

- **Cutover (owner's call to go tonight, 22:08–22:43 ET):** stage 0 by marvin (MARVIN-DEC-0121);
  stage 1 dark-parallel from a live snapshot passed 22:07; Foundation `influxdb` TERM-stopped 22:13:35
  (`--restart=no`, retained as rollback); final stopped-server copy via `docker cp … -` to the
  marvin-data share; `weewx-influxdb.service` live 22:35:02; owner's four-file `sed` repoint; weewx
  restarted 22:40:42, first publish to marvin 22:43:16; dashboard repointed + `verify_archive_fresh.py`
  GO 22:46. Two Class C NAS mints, three owner-hands marvin lines. As-run record: runbook §8.
- **Open (S125 job 1):** 29-record `weewx`-bucket gap 22:14–22:42 (all in SQLite) — backfill deferred;
  `SuccessExitStatus=2` unit re-install; delete the two final tars from the share; pre-dump backup
  timer; ops/dashboard doc rows; drill section.
- **Deviations recorded (DEC-0142):** `docker cp` route instead of NAS `sudo tar`; `.rx-baseline` is at
  the tenant ROOT (runbook path was wrong — a `&&`-chained grep hid the fact the `sed` had worked);
  influxd exits 2 on SIGTERM; system buckets drop expired empty shards on first start; the 16 MB
  estimate was 9× low on bytes (152 MB tar) and right about the outage shape.
- `CONSTANTS.md` Infra + live-config rows rewritten for the new host (`server_url` row added, NAS rows
  say "nothing weewx runs"); `docs/INTERFACES.md` §2 drops the `weather-net` wording; ROADMAP P1.8
  stages 0–2 checked.

### Earlier the same session — the design (PR #334, merged 21:38 ET)

- **Why this session:** ops#260's sequencing put InfluxDB last; HLF (12:26 ET) and EHWD (~19:35 ET)
  both cut over today, ops posted the owner's ask for weewx's plan, and the owner opened this session
  on exactly that. Escalated Sonnet → Fable for the design.
- **`docs/INFLUXDB-MIGRATION.md`** (new): measured state (Foundation `influxdb:2.7` = engine
  v2.7.12, **16.4 MB / 64 shards** via the unauthenticated `/metrics`, 8086 LAN-published, data dir
  `0700 uid 1000`), the consumer table (all three already on marvin; HLF none), three stages, a
  ten-step cutover table with who-runs-what and what each step proves, rollback, what doesn't change.
- **`ops/weewx-influxdb.service`** (new): `weewx-influxdb` inside the weewx manifest globs,
  `influxdb:2.7.12` `--pull=never`, `--user 996:986`, `-p 8086:8086`, `weather.slice`, no secrets.
- **DEC-0141** — ten design points and their rejected alternatives (`backup`/`restore`, own tenant,
  uid 1000, floating tag, live pre-rsync, riders). Foundation's instance is retained stopped
  `--restart=no`; the store gets its first backup ever on marvin; the NAS-LEASE courtesy yield
  becomes moot on ship.
- **Two measurement traps recorded:** `nasctl ls` of the `0700 uid 1000` data dir returns an EMPTY
  listing (permission false-zero, GOTCHAS §1); the Foundation compose comment says "no host port" while
  `inspect` shows `8086 → 0.0.0.0`.
- `docs/ROADMAP.md` gains P1.8 (the decoupling's first roadmap line; tripwire still S126);
  `MANIFEST.md` ops/runbook row widened by one filename; `BOOT.md` rewritten S124 → S125 (job 1 = the
  move; ops#265 recorded as wired per the ops session's FYI).
- Cross-repo: [ops#270](https://github.com/WeatheredScientist/eaglehunt-ops/issues/270) filed as the
  move's ledger; ops#260's owner ask answered; marvin + dashboard sessions
  told directly (SOP).

## [S123] — 2026-09-04 — S122's closeout repaired; #320 fixed, #314 closed as overtaken (DEC-0140), #327 filed; BOOT.md back under cap

- **Closeout debt repaired first** (ops#218, third recurrence after S120): the `[S122]` entry
  below, `BOOT.md`'s pointer S122 → S123, and `docs/ROADMAP.md`'s P2 reconciliation line for
  DEC-0137→0139 (PR #326, `90797d1`). S122 gets no done-marker.
- **#320 fixed.** `CHANGES-FROM-UPSTREAM.md`'s Provenance row for the Go decoder said "unmodified"
  while the Dockerfile has applied `patch/rtldavis-dupgate.patch` since DEC-0135 — now "patched by
  us" with pointers (the `## rtldavis (the Go demodulator)` section already existed; the table row
  had drifted). `rtldavis.py` delta recounted per the file's own recipe: **+1204 / −166** (1422 →
  2460 lines), up from S97's +815 / −149; base tarball unchanged at 1422. Last-updated bumped from
  S54. The issue's "worth checking" question answered: the patched `main.go` carries **no GPLv3
  §5(a) notice** of its own — **#327** filed (Go source change, needs a build+deploy pass).
- **#314 closed as overtaken by #317 — DEC-0140, docstring-only.** The Sonnet first pass
  recommended raising the backstop to 150 + clamp; the owner escalated to Fable before
  implementation, and the re-read against `rtldavis.py:1684-1691` found #317's denominator already
  makes `rx <= 100` hold by construction *and* makes an absorbed multi-minute record read ~100, not
  200 — so the rule is correct on every campaign row, dormant post-v2.0.16, and over-excludes only
  in v2.0.15's ~13 h, where no campaign ran. Left as-is on purpose; `ops/campaign_analyze.py`'s
  docstring says why. (PR #328, `33fd982`.)
- **ops#264 remedied:** `BOOT.md` rewritten under STANDARD rule 1 — 2664 → **≈1993 tok** (chars/4
  under a UTF-8 locale, ops' `boot-cap-check` method), 80% of the 2,500 cap. Closes on the next
  green sweep; not closed by hand.
- ROADMAP: no line touched by DEC-0140 (`campaign_analyze.py` is not a P0–P3 item); tripwire at
  S126, not due.
- Gates, every commit: ruff clean · 475 passed / 17 skipped · mypy clean, 68 files · secret gate 0.
  Merges verified by `gh pr view --json state,mergedAt`, not by `gh pr merge`'s (silent) output.

## [S122] — 2026-09-04 — DEC-0139: #317 closed on production data; `v2.0.16` promoted to `main` (`prod-baseline-20260904`); README banner refreshed

- **#317 closed (PR #323, DEC-0139).** Read the 6-hourly `RECEPTION SUMMARY` log across the three
  windows spanning the `v2.0.16` cutover (20:29:06 EDT, 2026-09-03): 12:00–18:00 (fully pre-fix)
  197/360 (55%) over 100%, matching `BOOT.md`'s S121 figure exactly; 18:00–00:00 (spans the
  cutover) 86/358, already dropping; 00:00–06:00 (fully post-fix) **0 of 360** — every hour exactly
  100%, `dropped (est, lower bound)` 4 of 7,680. One clean window sufficed because
  `round((last − prev) / loop_time)` makes `count <= max_count` hold by construction — the fix is
  structural, not statistical. `docs/DATA_ERRATA.md`'s `DISC-0001` gets a second boundary.
  Completes the DEC-0135 → 0136 → 0137 → 0138 → 0139 verification chain.
- **`v2.0.16` promoted to `main` (PR #324), tag `prod-baseline-20260904`.** 267 commits (S75 → S122)
  of accumulated `dev` work promoted in one merge — the duplicate-decode fix (DEC-0134/0135/0136)
  and the slot-count denominator fix (DEC-0137/0138/0139).
- **`:v2.0.16` pushed to Docker Hub, 11:30 ET** *(backfilled by S123 from S122's transcript, marvin's
  S25 record and ops#266 — S122 wrote none of it down, and its BOOT pointer still said Hub was at
  `:v2.0.13`)*. Route: DEC-0078's own save/load/push, run once as a stopgap — owner `docker save`
  as root on marvin (`ssh marvin-sudo`; a raw `sudo -v` over ssh hung first, which became
  [ops#266](https://github.com/WeatheredScientist/eaglehunt-ops/issues/266)'s "no prompt means fail"
  SOP) → tarball to the laptop → `docker load` → `docker push` from the laptop. Digest verified by
  S122 via `manifest inspect` (`1a9daeb6…`) and re-verified by S123 against marvin's running
  container. `:latest` not moved. The durable self-service path is
  [ops#265](https://github.com/WeatheredScientist/eaglehunt-ops/issues/265) — filed the same
  morning, for the *next* release; ops' client half (OPS-DEC-0190) landed by 11:44 ET.
- **Public-release readiness audit ahead of the promotion** turned up two more findings, both
  filed rather than fixed inline: README.md had drifted three releases stale at `v2.0.12` (fixed
  same session, PR #325 — the version banner, driver tag, base-image weewx version, and
  changelog bullets for v2.0.13–v2.0.16, since `.github/workflows/dockerhub-description.yml`
  pushes this file to Docker Hub's public listing on every `main` push) and `BOOT.md` measured
  over its 2,500-token cap ([ops#264](https://github.com/WeatheredScientist/eaglehunt-ops/issues/264)).
- **Session never ran its own closeout** (ops#218 recurring pattern) — no CHANGELOG entry, stale
  `BOOT.md` pointer, no session title. Repaired retroactively by S123 (this entry); S122 gets no
  done-marker.
- Gate state not independently re-verified by S123 — S122's own PRs report clean gates (ruff,
  pytest, mypy, secret scan) at merge time; take that on the PR record, not re-run here.

## [S121] — 2026-09-03 — DEC-0138: `v2.0.16` built and deployed (31 s cutover); #317 stays open pending the metric-level proof

- **Closeout debt repaired** (ops#218): wrote DEC-0137, the `[S120]` CHANGELOG entry below, and moved
  `BOOT.md`'s pointer to S120 → S121 before starting new work (PR #321).
- **`v2.0.16` built and deployed.** Tree transport rode the same one-off owner-authorized path
  DEC-0136 used for v2.0.15 (`ops#257` is still open — no self-service checkout on the marvin
  tenant): local `git archive` of `dev`@`73acc3d` → `scp` to marvin (sha256-verified both ends) →
  owner `sudo tar` extraction (a second, distinct Class C wall — `marvin-admin` has no write access
  to the `t-weewx`-owned tenant root, found by hitting a plain `Permission denied` after the transfer
  step's own confirmation had already been spent). `marvinctl build` then ran self-service, no gate.
  Verified the artifact directly (`grep -n last_pkt_ts` inside the built image) before touching prod,
  not from the build pipeline's exit alone.
- **Cutover: 31 s** (`20:28:35` → `20:29:06` ET) — a same-host container recreate, not a rebuild
  wait. Container sha matches the build; driver banner unchanged (`0.20+ws.5`); `weewxd` published
  records within seconds; no `CRITICAL` since restart. DEC-0138 recorded.
- **#317 stays open** — deploy-verified, not yet metric-verified. Next: the 18:00/00:00 ET monitor
  email should show the pre-fix 55%-over-100% baseline reading ~0%; close #317 with that number and
  write `DISC-0001`'s second boundary in `docs/DATA_ERRATA.md`.

## [S120] — 2026-09-03 — DEC-0137: #317's fix lands on dev — rxCheckPercent denominates by ISS slots between received packets, not floor(wall-clock period / loop period); >100% becomes structurally impossible

- **#317 (driver).** `_update_stats` records each transmitter's last accepted-packet arrival time;
  `_update_summaries` denominates by `round((last − prev) / loop_time)` instead of
  `period // loop_time`, so `count[i] <= max_count[i]` holds by construction instead of relying on
  PR #315's after-the-fact clamp. Counter resets clear both timestamps so a discontinuity can't
  manufacture a spurious baseline. The 12:00–18:00 email measured the pre-fix scale directly: 197 of
  360 records (55%) read over 100%. `tests/test_slot_count_denominator.py` (new, 6 tests: the four
  synthetic cases from #317, the reset guard, a 500-period randomized invariant sweep);
  `test_reception_stats.py` + `test_issue_225_qc_fixes.py` reseeded to the new baseline. Squash-merged
  PR #319 → `dev`@`e158741`. Gate: ruff clean · 475 passed / 17 skipped (+6) · mypy clean, 68 files ·
  secret gate clean.
- **#317 stays open — deploy is the remaining half, not a formality.** A `dev` merge is a silent
  no-op in prod (driver is BAKED into the image). Remaining: tree transport to marvin (owner-run,
  `ops#257` — no self-service `git_branch`/checkout on the tenant yet) → `marvinctl build`
  (self-service) → unit image-tag flip (owner-run) → `v2.0.16` → confirm the 18:00/00:00 monitor
  emails on the new denominator → `DISC-0001`'s second boundary in `docs/DATA_ERRATA.md`.
- DEC-0137 recorded (owed since S119's clamp shipped tracker-only, no DEC).
- **Closeout debt (ops#218):** this session's code landed (PR #319, e158741) without running the
  closeout ritual — no BOOT/CHANGELOG/DEC update, no session title. Repaired retroactively by S121:
  this entry, DEC-0137, and the BOOT.md pointer rewrite below. S120 never wrote its own done-marker
  and does not get one now.

## [S119] — 2026-09-03 — #313: the reception summary clamps per-record rxCheckPercent at 100%, and the per-ID transmit interval is verified against Davis's own spec sheets

- **#313 (monitor).** `summarize_reception_rows()` clamps each record's rxCheckPercent at 100 before
  multiplying it out and counts the clamped records as `over100`; `format_reception_summary()`
  relabels `Packets dropped (est, lower bound)`, prints `Records reading over 100% (clamped): N of
  M`, and its footnote now says what the number is: the driver floor-divides the archive period by
  the loop period (60 s → 21, 59 s → 20) against 21.33 real transmissions/min, so a fully received
  minute reads 101–105% (~103% mean, measured since DEC-0135). The 06:00–12:00 email's "dropped
  −37" hours now read 0 and the total is a lower bound on real loss instead of pre-fix loss netted
  against post-fix over-count. Three new tests; the stale "applies no cap" claims in
  `ops/campaign_analyze.py` and its test docstring corrected. **Merged (PR #315, `bd499d3`, 13:46 ET)
  and deployed:** the merged file (sha `147f3eff…`) reached marvin at 16:10:38 ET by owner-run
  `curl` + `sudo install` (the tenant key is forced-command, so no agent transport exists), and the
  monitor restarted on it at 16:11:13 via self-service `marvinctl restart`. Verified by sha against
  dev's tip, process start after file mtime, and the S118 startup line appearing for the first time.
  The 18:00 ET summary is the first on the new format.
- **Per-ID transmit interval verified from primary sources** (the owner asked whether 2.8125 s could
  be a bad read of the docs). Davis's VP2 spec sheet (DS6152 Rev C, this station's product) states
  every sensor interval as N × (2.5 to 3.0 s) — temp/rain 10–12 s (4 slots), leaf wetness 15–18 (6),
  humidity/UV/solar 50–60 (20), soil moisture 62.5–75 (25) — ranges that exist only because the
  packet period runs 2.5–3.0 s across the eight IDs. (Davis's Vue sheet says outright "varies with
  transmitter ID code … (#1=shortest) … 3 seconds (#8=longest)", but it is a sibling product's
  document and its 2.25 s figure does not fit (41+ID)/16 — corroboration of the design, not this
  station's spec; owner correction via ops.) DeKay's RF-Protocol wiki
  (2.5 s at ID 0, +1/16 s per ID) and `lheijst/rtldavis` `idLoopPeriods` agree. Our S115 capture:
  303 receptions, all packet id 4, 292 single-slot gaps mean **2.8124 s, sd 1.0 ms**, span/2.8125 =
  294.00 = transmissions seen; a 2.5 s cadence would need 331 slots. (41+4)/16 = 2.8125 exactly; the
  ISS is on DIP ID 5 (`-tr 16` = "tr5"; "Transmitter 4" is the zero-based packet id). A period
  difference, not a phase offset: free-running transmit-only beacons cannot hold a phase, so only
  distinct periods bound collisions between co-sited stations.
- **DEC-0135's re-send model gets an independent check:** wind bytes changed in 33 of 213
  different-type consecutive pairs but 0 of 80 same-type pairs (fresh samples would have changed
  ~12), so the repeat is a verbatim copy, not a schedule coincidence.
- Filed **#314** (`campaign_analyze.py`'s `rx > 100` backstop now excludes most good minutes; split
  from #313, low priority). ops#256 closed on the ops side: the dashboard has no reception consumer,
  and HLF (measured locally) lists the field in a docs inventory only, no code reads it.
- **#316, found while locating the deploy target:** `ops/weewx-monitor.service:82` had
  `Environment=REMEDY_SYSTEMCTL=sudo systemctl` unquoted, which systemd parses as `sudo` and drops
  the second token (journal warning at every load since Aug 30, including the 07:58:59 start that
  armed `restart_unit`), so the armed remedy would have run `sudo restart weewx.service` and failed.
  Tracked file quoted in #315; live unit edited by the owner (`sed` + `daemon-reload`) and the
  monitor restarted at 16:20:49 ET. Before/after proof from one instrument: the startup line read
  `Remedy armed: sudo restart weewx.service` at 16:11 and `Remedy armed: sudo systemctl restart
  weewx.service` at 16:20, with no systemd warning at the second load. #316 closed.
  Also measured: marvin runs S107's `weewx_monitor.py` (sha `a6065f5f…`) — S118's #312 monitor
  change merged but never left the repo, so ops#257 limb 3 is closed-on-merge, not on-deploy.
- S118's entries sit under the [S117] heading below (its closeout was partial: `BOOT.md`'s resume
  header was left at "S117 → S118"); numbering resumes here at S119.

## [S117] — 2026-09-03 — DEC-0136: v2.0.15 deployed, `missed` 81 → 0 confirmed on production data, and the monitor's thresholds turn out not to be stale after all

- **DEC-0136 — DEC-0135 deployed.** `v2.0.15` built on marvin from `origin/dev`@`2fa80a4`. Prod cut
  over **07:17:53 EDT**, outage 07:01:44 → 07:17:53 (**16m09s**), gain unchanged at 372. Validation
  met every pre-registered number over a like-for-like 15:00 capture: `missed` 81→**0**, `repeat`
  0→**79**, `duplicate` 89→**6**, accepted 214→**274**, banner showing `dupWindow=500`.
- **Confirmed in production**, which S116 could not do. The prod instrument is the driver's own
  INFO frame counters — not `ARCHIVE_STATS`, which is DEBUG-level and absent at `debug_rtld=1`.
  Duplicate frames/period **6.23 → 0.57**, repeat frames appearing at **5.81**, population
  conserved (6.38 vs 6.23). So **91% of what the demodulator called a duplicate and discarded was
  a real re-send**, and 5.81 per 21.33 slots = **27.2% of transmissions**, against DEC-0134's ~27%.
- **`REMEDY_MODE` armed** `none` → `restart_unit` (07:58:59), in a second receiver-free step —
  together with removing a **stale `campaign.inhibit`** that had outlived its campaign by 2.5 days.
  `weewx_monitor.py` checks the inhibit at `:705` **before** the mode check at `:712`, so the flip
  alone would have been a **silent no-op**. The lifecycle documented at
  `ops/weewx-monitor.service:84` — "the campaign script creates this file for its duration" —
  **does not exist in any code**; nothing creates or removes it.
- **What `276` counts**, read from the upstream Go source rather than inferred: a hop is emitted
  only on an accepted packet or a loopTimer expiry, plus init. So **hops = accepted + missed +
  init**, reconciling both captures exactly (274+0+2 = 276; 214+81+2 = 297).
- **Two corrections to S116's own numbers.** (a) The apparent 85.6% slot-arithmetic shortfall was
  **cold-start acquisition**, not loss: 273 inter-arrival gaps, median 2.800 s, max 2.900 s, *zero*
  above 4 s, with **128 s** between `Init channels` and the first accepted packet. The steady-state
  window is 767.8 s, not 900 — 274 accepted against 273.0 expected is **~100%**. (b) A repeat falls
  through to the normal path and emits a `msg.ID=` line, so the 274 "decoded" **already include**
  the 79 repeats; unique payloads are **195**.
- **Reverses a standing assumption: the monitor's ~73% thresholds do NOT go stale.** Measured
  **15.38/21 (73.2%)** across the eight windows before vs **15.86/21 (75.5%)** across the seven
  after; a real +28% jump would read ~19.7 and be unmissable. The metric is `len(set(epochs))` —
  distinct one-second epochs, already counting freqError hop packets — so it saturates and is
  substantially **insensitive** to what was fixed (DEC-0024's mechanism from a new direction).
  `WU_RF_MIN_PCT = 60` stays valid. `DISC-0001`'s consumer list corrected accordingly; only
  `rxCheckPercent` consumers need re-keying, and prod computes that over a **wall-clock**
  denominator, never hops.
- **Four self-service gaps in the deploy path, all found by doing it:** no tree transport
  (`/srv/docker/weewx` is not a checkout, tenant has no `git_branch`; this release rode a one-off
  owner-authorized `scp -r` of a `git archive` export, 126 tracked files, sha256-verified on both
  ends), no image-tag control (a literal in a `0644 root:root` `ExecStart` — an `EnvironmentFile`
  carrying `IMAGE=` would fix it, deliberately not bundled since it hands a tenant control over
  what root launches), no config write, no ad-hoc archive read.
- **Verification note.** DEC-0078's `BUILD-EXIT` marker belongs to `ops/nas_build.py` and does not
  exist on the `marvinctl build` path, so the artifact was proven directly instead — `exec-ro`
  running `rtldavis -h` on the new image, at **zero outage**, printing `-dupwindow … (default 500)`.
  When the sanctioned proof does not cover the path taken, prove the artifact, not the pipeline.
- **`DISC-0001` given its real boundary timestamp** (2026-09-03 07:17:53 EDT) now that one exists.
- Gates: ruff clean · 466 passed / 17 skipped · mypy clean (67 files). Docs-only session — no
  production code changed in this repo.
- **Closeout tail:** PR #310 (this closeout, plus the ops#216 Finding-1 job filing) merged. ops#233
  (PWS alerting rebuild) closed on ops's recommendation — both asks demonstrated live during today's
  outage. ops#257 narrowed: limb 3 down to "no ad-hoc read" (S118 job 3 closes it); limb 2 blocked
  on marvin's own OPS-DEC-0159-class reading.
- **S118 issue triage.** `weewx_monitor.py` now logs `remedy_action()` at startup and `log()`s the
  reception-summary body it previously only emailed, closing ops#257 limb 3. `ops/soak_check.sh`
  excludes the six known entrypoint boot lines before counting `stdout_lines`, fixing #253's
  cry-wolf WARN — found in the process: the script still targets `NAS_HOST`, unverified against
  marvin since DEC-0118. `README.md` documents the DVB `dvb_usb_rtl28xxu` blacklist step (#216),
  in Quick Start and Troubleshooting. Repo #274 closed (fully resolved). Gates: ruff clean, 466
  passed / 17 skipped, mypy clean (67 files).

## [S116] — 2026-09-02 — DEC-0135: the duplicate filter is time-gated and the repeat suppressed one layer up; the fix unbiases the statistic, it does not improve reception

- **DEC-0135 — DEC-0134's fix, built (deploy pending).** Verified first the one alternative
  DEC-0134 had not ruled out: a stale buffer *replaying* a decode would have made the miss booking
  honest. Every decode carries its own correlation magnitude and 16-symbol vector — **80 of 80**
  long-gap duplicates have distinct ones, so they are fresh receptions on a different channel after
  a retune. The two populations sit at 2.1 ms and 2.8117 s (= `idLoopPeriods[4]`) with **nothing
  between 0.05 s and 2.5 s**.
- **Go** (`patch/rtldavis-dupgate.patch`, new): gate the byte comparison on `-dupwindow` (500 ms),
  advance `lastRecTime` only on acceptance, log survivors as `repeat packet:`. Ships as a tracked
  patch applied in the Dockerfile — not a fork, not a 3 MB vendor — so it is the smallest reviewable
  public diff, is the upstream PR verbatim, and **fails loud** if `weewx-contrib`'s unpinned
  `refs/heads/main` `src.tgz` moves.
- **Python**: `self._last_pkt` has been **dead code since it was written** — `data` carries
  `curr_cnt0..3`, cumulative counters that advance every packet, so the comparison was
  unconditionally true. Extracted as pure `dedup_key()` excluding them (metric untouched;
  `_update_stats` consumes them first), fixed the latent `NameError` in the `else` branch that
  becomes reachable now, added `repeat_count` so the suppression is measured rather than silent.
  **Suppress, not emit** (owner's call): the payload is byte-identical, so forwarding it would add
  ~37% loop packets/InfluxDB points/loop-JSON writes for no information.
- **It unbiases the statistic; it does not improve reception.** The data was always correct. The one
  candidate real benefit was checked and is not real — `chAlarmCnts` reached max 2 against a
  threshold of 51, so `maxmissed` re-inits are blocker 2, untouched.
- **Campaigns A–D demoted from settled-negative to untested**, and DEC-0134's "negative results
  remain valid as don't-re-sweep evidence" withdrawn as too strong: a flat result from an
  insensitive instrument is not evidence of flatness. Still not re-run — ~6 pts of headroom against
  DEC-0059's 2.0-pt bar, both mechanisms identified and neither gain-responsive. **Re-baseline by
  observation instead** (new standing watch); the real prize is that blocker 2 becomes measurable
  for the first time against a flat ~99% baseline.
- **ROADMAP tripwire pass (S116, next S126)** — heaviest since S66. P2's header rewritten to warn
  that every ~73–75% figure below it is a repeat fraction. Closed a ROADMAP item **open since S56 on
  a false premise**: `receiveWindow` "cannot be read from logs" was an inference from one verbosity
  level; it is 300, upstream default, confirmed three independent ways.
- **Build-host question answered:** `marvinctl build <path> -t <tag>` is a tier-2 own-resource verb —
  self-service, no NAS, no `docker save`/`load`.
- `docs/DATA_ERRATA.md` **DISC-0001** (not an `ERR`): `rxCheckPercent` steps ~73% → ~99% at the
  deploy — a metric-definition change, recorded so it is not later re-read as a real event. Names
  the stale-baseline consumers, including the wind guard proposed under `ERR-0004`/`ERR-0006`.
- `patch/` excluded from the whitespace-fixing pre-commit hooks — they rewrote the diff's context
  bytes on the first commit attempt and 1 of 5 hunks stopped applying.
- Gates: ruff clean · 466 passed / 17 skipped (+9) · mypy clean, 67 files (+1) · secret gate 0,
  self-test 54/54. Patched Go source **compiles** (real cgo build, positive-controlled); the 9 new
  tests are **mutation-tested 5/5**.
- PR #308.

## [S115] — 2026-09-02 — DEC-0134: the ~25% "loss" is the demodulator discarding the ISS's repeat packets as duplicates; real RF loss 0.3%. DEC-0133: RFI explains channels 46–48 (~2 pts); loss periodic in wall-clock time

- **DEC-0134 — blocker 6 RESOLVED.** Ran DEC-0133's designed capture (prod down 20:42–21:09 ET,
  26.5 min, self-service): `rtl_test` at the Go geometry — zero lost samples; the deployed
  `rtldavis` standalone with `-v` for 15 min — 295 hops, 81 misses (27.5%, prod's number with
  nothing but the binary in the loop) and **89 `duplicate packet` lines**, 89/89 byte-identical to
  the previous decoded packet, 84/89 one ISS interval later on the next channel, **80 of 81 misses
  preceded by one within 0.6 s**: the loop `continue`s on a duplicate without hopping and the
  pending timer books a miss 0.363 s later. Real loss 1/295. Explains every flat axis, the
  console's single-digit loss, the flat histogram, the wall-clock period. Fix = time-gated
  duplicate check (Go rebuild, S116). Full-band `rtl_power -i 1` kept for the RFI picture.
- **DEC-0133 (analysis).** Crossed S114's capture against DEC-0130's histogram with the ±134 kHz
  passband applied: exposure picks out exactly channels 46/47/48 (a ~400 kHz-comb FHSS neighbour);
  the cluster is ~2 pts; the other 48 channels sit flat. The 3,047 Sep-1 miss timestamps are
  periodic in wall-clock time (7.7495 s, z = 97; hop-locked alternative z = 4). Host stalls ruled
  out read-only. Owner confirmed the single-digit console receives this ISS at this property.
- Blocker 6 closed; `BACKLOG.md` ceiling item resolved and the fix queued as S116's lead;
  `docs/ROADMAP.md` line updated; GOTCHAS §1 (read `missed` with `duplicate`) and §3 (harvest a
  debug window whole — the Sep 1 received-packet lines had rotated away); upstream thread to draft
  logged in `docs/UPSTREAM-THREADS.md`. S111's entry rolled verbatim to `CHANGELOG-ARCHIVE.md`.
- PR #307 (this session's closeout).

## [S114] — 2026-09-02 — Spectrum capture finds wideband RFI, not a clean 925.5–926.5 MHz interferer (DEC-0132); ops#253 fully closed; PR #305 merged

- **Merged PR #305** (Foundation's stopped weewx container decommissioned).
- **ops#253 closed, both stages.** Marvin's `exec_devices` grant (`0bda:2838` via a per-device
  udev rule, owner-ratified S114) had only been smoke-tested with `rtl_test` before this session.
  Ran the real thing: `weewx.service` stopped (~6 min outage, self-service), a 5-min `rtl_power`
  sweep of 924.5–927.5 MHz through `marvinctl exec-ro`, prod restarted clean.
- **DEC-0132: the capture's noise floor was flat and stable all 5 minutes** (no rolloff shape —
  evidence against a static gain rolloff or fixed antenna null), **but 16 of 60 ten-second windows
  carried transient bursts (5–34 dB above floor) spanning 925.15–927.48 MHz** — nearly the whole
  capture band, not confined to DEC-0130's flagged 925.5–926.5 MHz channels 46–48 (only 7 of 16
  fall there; the single largest, +34.5 dB, hit 927.34 MHz, well outside it). Reading: RFI
  strengthens as the mechanism, but the exclusive tie to channels 46–48 weakens. Blocker 6 stays
  open — free next step (cross the spike frequencies against DEC-0130's histogram) queued for
  S115, explicitly on Fable per the owner's call, since it's open-ended analysis, not execution.

---
## [S113] — 2026-09-01 — Campaign D closes the gain axis at marvin: the curve is flat, no candidate shortlists (DEC-0128)

- **Campaign D ran exactly as pre-registered and self-terminated clean** — six 45-min gain-only
  blocks HIGH→LOW, 2026-08-31 21:01 → 09-01 01:30 ET, no aborts, prod restored 01:30:39.
- **Readout: P496 74.65 · P449 73.79 · P402 74.98 · P372 74.97 (incumbent) · P328 73.29 ·
  P207 68.17.** Gain 328–496 is one plateau — 1.70 pts of spread against a ~1.61-pt per-arm SE,
  best delta **+0.01**, nothing near DEC-0059's 2.0-pt bar. **A shortlisting pilot that shortlists
  nothing:** the multi-day confirmatory campaign held open under campaign C is withdrawn, not
  deferred. 207 is the one real result (−6.80, t=−3.75) and matches the physics — campaign A's
  near-parity for 207 was LNA-in, and DEC-0017's "207 optimal" is a with-preamp finding.
- **Larger, undesigned finding — three axes are now flat.** Like-for-like full-diurnal campaigns,
  LNA out both: 372 = Foundation 72.83 vs marvin 72.82; 496 = 74.83 vs 73.98. DEC-0118 moved the
  receiver measurably closer with fewer walls and reception did **not** move. With `-ex` already a
  wash (+0.45/−0.06), tuner gain, receive window and physical siting are all flat at ~73–75%: the
  missing ~25% is not SNR-limited and not reachable by tuning. **ROADMAP P2 closed** on that basis
  (its header still read "A COMPLETE, B LAUNCHED (S70)").
- No config change — gain holds at 372. `SCHEDULE=` emptied to the DEC-0096 stand-down, which also
  stops the TZ-corrected staleness tripwire failing every PR. Marvin's live copy still carries the
  elapsed schedule but is **inert** (state `BASELINE`; `tick` no-ops on `want == have`, `guard`
  exits at its `BASELINE` check) and its sha matches repo HEAD — the deploy rides the next real one.
- **New BACKLOG item replacing the tuning axes: "Where is the ~25% ceiling?"** — cheapest-first,
  starting with two free read-only checks (is `max_count`'s denominator honest given the 51-channel
  hop; settle `ppm`/`fc` by measuring the live `FreqError` distribution rather than sweeping it).
- Method gap recorded: `campaign_analyze.py`'s `fetch()` is still NAS-hardwired (pre-DEC-0118), so
  this is the second campaign read through a hand-assembled `marvinctl exec-ro` transport. Port it
  before a third.
- **Then ran both of that item's free checks the same session (DEC-0129).** (a) **The denominator is
  honest** — `loop_times` is exactly Davis's `(41+id)/16` s, so the missing ~25% is undecoded
  packets, not a measurement artifact; hypothesis rejected. Incidentally `max_count` varies 19–23
  where `iss_channel=1` implies a fixed 23, so the driver's `period` is not the archive interval
  (unresolved — the `ARCHIVE_STATS` line is not currently emitted), and **per-minute variance is
  entirely binomial** (predicted 9.2–9.9 sd at ~20–25 packets/min, measured 8.80 — no excess
  variance, so the sd≈9 the campaigns fought was counting statistics, not RF weather).
  (b) **`ppm`/`fc` is a dead axis and blocker 4 closes on measurement** — the offset is real and
  one-sided (+2206 Hz = +2.41 ppm, zero negative samples, contradicting the standing "it'll be
  centred" prior), but reception is flat across a 10× offset range (corr +0.075), so the AFC absorbs
  it entirely. `-noafc` is contraindicated by the same result rather than merely untested.
- **The ceiling is now characterized as deterministic, structural, and ours** — no excess variance,
  unresponsive to gain, receive window, siting and frequency offset. **The owner's field observation
  is the strongest input yet:** a real Davis console at comparable distance from the same ISS drops
  only single digits, so the signal is there and the ~20-pt gap belongs to our receiver, not the
  link. Leading untested hypothesis: 26 MHz / 51 channels versus an RTL-SDR's ~2.4 MHz means it must
  retune per hop. Next step is bounded and needs no prod access — the deployed Go source is publicly
  fetchable (`Dockerfile:46`) and has never been read directly.

## [S112] — 2026-09-01 — Full-history rewrite: privacy scrub of infrastructure identifiers and personal emails (DEC-0127)

- **The entire git history (661 commits, every branch and tag) was rewritten with `git-filter-repo`
  and force-pushed** to remove private-infrastructure identifiers from historical file versions and
  personal email addresses from early commit metadata. Owner-directed: privacy outranks history
  immutability. All SHAs changed — existing clones must re-clone. Verified clean with
  positive-controlled scans on every axis; zero forks existed; GitHub Support purge requested for
  server-side cached objects. `SECURITY.md` carries the public re-clone notice. Full trail:
  DEC-0127.
- Triggered by the S112 public-accessibility audit (four parallel reviews: doc/version drift,
  PII/secrets, code-comment quality, newcomer experience) — remaining findings are queued as
  follow-up work (`BACKLOG.md` §Public-maturity push, `BOOT.md` jobs 3–5), this session shipped the
  time-sensitive piece first.
- **Stale-schedule CI tripwire fixed to compare in the SCHEDULE's own timezone** —
  `test_current_schedule_is_not_fully_stale` used the runner's naive clock, so UTC CI runners fired
  it 4–5 h before the ET terminator passed; first bit PR #298 mid-Campaign-D. Verified with
  `TZ=UTC` before/after. Merged with the transparency PR (#298).
- Phase 0 before the rewrite: NAS SSH port rotated (owner, DSM), UniFi port-forwarding verified
  empty — the exposed values were never WAN-reachable. Ops session briefed cross-session for their
  own nas.env/alias/DEC follow-through.

## [S111] — 2026-08-31 — Campaign C's real verdict: 496 does not clear the adoption bar at marvin; 372 holds (DEC-0125)

- **ops#235 fixed mid-session (ops-side): `marvinctl exec-ro`'s missing `-i` flag was closing
  container stdin.** Verified end-to-end with the exact read DEC-0124 left blocked: a read-only
  `sqlite3` query piped through `exec-ro` against the live, mode-`0500` archive DB returned 1333
  clean rows, exit 0. Confirmed on ops#235.
- **Ran DEC-0069's own `campaign_analyze.py` logic (unmodified) against the real per-minute data.**
  Result: **A (372) 72.82% (n=368) vs B (496) 73.98% (n=350), B +1.16 pts — under DEC-0059's 2.0-pt
  adoption bar**, smaller than DEC-0124's coarse 5-min proxy (+1.87 pts), not larger.
- **Verdict logged as DEC-0125: 496 does not clear the bar at marvin's RF position — gain holds at
  372, no config change.** Per `BACKLOG.md`'s S107 pre-commitment, this is a standalone finding
  that Foundation's DEC-0115 answer doesn't transfer to marvin's site, not a reversal of DEC-0115.
  Also verifies `BOOT.md` job 4 (archive DB opens `mode=ro` cleanly under `journal_mode=DELETE`).
- **Reconciled:** `CONSTANTS.md`'s gain row/hardware-site prose/timeline, `docs/ROADMAP.md`'s
  Campaign B/C item (now closed as a marvin result too), `BACKLOG.md`'s gain re-sweep item (closed).
- **Fixed two stale claims `BOOT.md` was carrying from ops#233.** The restart-grant question is
  resolved (MARVIN-DEC-0099: the grant already exists, corrected upstream mid-Campaign-C — this
  file was still quoting the earlier "no grant exists" finding), and `usb_watchdog.sh`'s fate is
  decided (retiring, MARVIN-DEC-0100), not still open.
- **Campaign D pre-registered and shipped (DEC-0126): a marvin-site gain pilot, launching
  2026-08-31T21:00 ET.** Six gain-only blocks HIGH→LOW — 496, 449, 402, 372, 328, 207 — reusing
  Foundation's original pilot points plus 207 (dropped from campaign C on a Foundation-only
  judgment DEC-0125 just showed doesn't transfer). Arm-selection input only, never adoption
  evidence. `arm_cmd()` gains `P207`; `SCHEDULE=` populated; `campaign_analyze.py`'s `LEGENDS`
  gains `"D"`; `tests/test_rx_experiment.py` gains `_require_campaign_d()` + 3 structural tests,
  and `_require_campaign_b()`'s over-broad gate ("any P* row") is corrected to require the H hold
  specifically — the old gate would have misfired campaign B's assertions against campaign D's
  pilot-only shape. Full suite green (465 passed / 9 skipped).
- **Campaign D deployed and armed live on marvin, same session.** `rx_experiment.sh` shipped and
  hash-verified, Campaign C's stale baseline snapshot archived to `.campaignC` (was blocking
  `install`), `install` succeeded (fresh baseline snapshotted, schedule armed), `logs/campaign.inhibit`
  set, monitor confirmed healthy. No further action needed for the 21:00 ET launch. Also caught and
  reverted a wrong turn: attempted wiring `marvinctl pull`-based deploy for weewx before finding
  marvin's own MARVIN-DEC-0079, which already tried and rejected that design for this tenant (the
  on-disk layout doesn't match this repo's structure — deploy stays flat/scp, deliberately).

---

## [S110] — 2026-08-31 — Campaign C completed clean; the 372-vs-496 verdict is blocked on ops#235 (DEC-0124), now flagged a priority

- **Campaign C ran its full 10-row schedule clean, no aborts, self-terminated to `BASELINE` at
  exactly 11:00:00 ET** — confirmed against the actual deployed script on marvin, not assumed from
  the design doc. `weewx.service` healthy on gain 372 since the restore.
- **The 372-vs-496 verdict is NOT decided (DEC-0124).** A coarse proxy (monitor's 5-min aggregate,
  not the sanctioned metric) leans toward 496 (+1.87 pts, n=76/70) but sits under DEC-0059's
  2.0-pt bar and is explicitly not the call — DEC-0069 exists because that coarse metric absorbs
  freeze-contamination bias. The real per-minute readout needs marvin-side archive-DB access that
  doesn't exist: `ops/campaign_analyze.py` is NAS-only, and `marvinctl` has no SQL verb
  ([ops#235](https://github.com/WeatheredScientist/eaglehunt-ops/issues/235), filed weewx S107).
- **`marvinctl exec-ro` tested as a workaround and confirmed non-functional**, with a positive
  control: the stdin-pipe idiom forwards nothing, and the `-c` argv path rejects quotes/parens
  even at zero literal whitespace, so no real code can be passed through it either way. Findings
  added to ops#235 rather than filing a duplicate. **ops#235 is now flagged a priority** — it
  blocks a live RF-gain decision, not a convenience read.
- **`ops/rx_experiment.sh`'s `SCHEDULE=` stood down to the empty form (DEC-0096)** now that the
  terminator has passed — the staleness guard test was correctly red until this landed. Full suite
  green after: 457 passed / 14 skipped (structural schedule tests correctly self-skip against an
  empty schedule).

## [S108] — 2026-08-30 — Campaign C launches tonight instead of tomorrow (DEC-0122); a missing marvin scheduler found and fixed mid-campaign (DEC-0123)

- **Campaign C launched 2026-08-30T20:00, a day earlier than DEC-0121's pre-registered 08-31**
  (DEC-0122). The reason to wait — letting the freshly-deployed monitor prove itself across a
  log-rotation boundary before trusting it as the abort tripwire — turned out to be moot: marvin has
  no logrotate configured for `weewx.log` at all. Owner's call, with a fresh hands-off-the-guest
  declaration for tonight's window (PR #290, MARVIN-DEC-0088). `SCHEDULE=` shifted by a pure −1
  calendar day; blocks, clock times, and the `A B B A B A A B A B` order are all unchanged, so
  DEC-0121's notch balance is untouched.
- **Discovered live, mid-campaign: nothing was advancing the schedule or checking the abort
  condition.** DEC-0118's move to marvin never carried over Foundation's DSM cron that drove
  `ops/rx_experiment.sh tick`/`guard` every 5 min. Block 1 sat un-advanced after its manual launch,
  and `guard` — the campaign's only abort-on-bad-reception check — never ran. New
  `ops/weewx-rx-experiment.service`+`.timer` (root, marvin-pinned env, PR #292 — DEC-0123) shipped
  and was installed on marvin the same night; confirmed firing since 22:18:16 ET, having self-healed
  the overdue block 1→2 swap on its first pass.
- **This session's own closeout ritual did not run** — landed via 3 merged PRs (#290/#291/#292) with
  no `BOOT.md` rewrite, no CHANGELOG entry, no DEC rows. **Completed retroactively by S109**, which
  also confirmed (via live marvin/ops sessions) that two risks flagged after the fact — the unrotated
  `weewx.log`'s growth rate and marvin's new second tenant (`t-hlf`, ops#234) — are both clear for
  tonight's run; only the unrelated Gmail SMTP failure (reception-summary alerting, needs the owner's
  Google account access) remains open. No code changed in S109 — docs and decision records only.

## [S107] — 2026-08-30 — Alerting rebuilt for marvin (DEC-0120): input staleness becomes its own state, the USB remedy stops being assumed; today's gain campaign refused on power grounds

- **`weewx_monitor.py`'s 14 h of false alerts were a structural defect, not a wrong path (DEC-0120,
  answers [ops#233]).** Every threshold in the file is "nothing seen for N seconds", and a frozen
  input satisfies all of them at once — so it could not distinguish *the station is down* from *I am
  blind*. Repointing the path would have fixed the instance and left the mechanism. Blindness is now
  checked **before** any threshold, on the worse of the log's mtime and the newest parsed line's
  timestamp, raised as a **distinct alert class**, and it suspends uploader/reception judgement while
  it holds.
- **ops#233's premise corrected: marvin's `logs/weewx.log` is alive, local and healthy** — growing
  continuously, rotating daily. The "no path to the log" problem exists only when looking from
  Foundation; on marvin the service-alerting and reception halves port on an environment variable.
- **The USB unbind/rebind is no longer assumed — `REMEDY_MODE` selects it.** `usb_reset` stays the
  DEFAULT (this is a published extension; our zero-efficacy evidence across ~17 events is from our
  hardware), `restart_unit` is marvin's (a `weewx.service` restart IS a full container recreate —
  `docker run --rm` + `ExecStartPre=docker rm -f` — the remedy that resolved ERR-0005), `none` is
  detect-and-escalate. The Foundation body is deliberately **not** ported: it unbinds a hardcoded
  Synology bus path, and marvin's controller roles differ (`MARVIN-DEC-0051`), so on a two-tenant box
  it would no-op or reset someone else's device.
- **Campaign inhibit added** — a campaign restarts weewx once per arm, and a remedy landing mid-arm
  corrupts the block being measured. Action is suppressed; detection and alerting are not, and the
  skip logs the action it *would* have taken.
- **New `ops/weewx-monitor.service`**, shipping at `REMEDY_MODE=none`. **Nothing deployed this
  session** — tonight's campaign restarts weewx per arm, so a monitor landing first would fight it.
- **Today's requested 4-hour gain campaign was refused on the repo's own power math.** DEC-0059
  measured 24 h/arm resolving 1.1 points; a 4 h window splits to ~2 h/arm, giving a minimum
  detectable effect of **~3.8 points against a 2.0-point effect of interest** — ~3.6× too short, and
  it would have returned "no difference" nearly regardless of truth. Confirmed two independent ways.
  A properly-powered 2-arm run needs ~15 h. Owner's call: overnight instead.
- **The replacement campaign is pre-registered before any data exists** (`BACKLOG.md`): 2 arms
  (372 vs 496 — 207 dropped as known-worst and barely separable), 15 h, 90-min blocks, 5 per arm,
  order `A B B A B A A B B A` balanced so the ~2-pt hour-07 notch lands on both arms, exit trap,
  abort floor, and a pre-committed reading of both outcomes.
- **Power re-checked against marvin's OWN measured noise rather than Foundation's inherited figure.**
  ~15 h of post-bind gain-372 telemetry already in the archive gave 21 full 40-min blocks with
  `NULL_COUNT` 0: **block sd 1.403 pts at 40 min → 0.936 at 90 min, 0.84× the sd implied by
  DEC-0059** — marvin is quieter, so the 15 h design clears the 2.0-pt bar at **MDE ~1.66** rather
  than scraping it.
- **A prior recorded before the run, precisely so it cannot be back-fitted after:** marvin at gain
  372 already measures **73.88%**, within ~0.95 pts of Foundation at 496 (74.83) and ~1.05 above
  Foundation at 372 (72.83). Uncontrolled cross-environment comparison, so a prior and not a result
  — but 496 repeating its 2.00-pt win at the new position is not the safe assumption.
- **Incidental: zero gaps in ~15 h**, against the freeze blocker's NAS-era 1.31/day (~0.8 expected).
  First post-migration data point on that blocker. Flagged, not concluded.
- **Found, not fixed:** prod is running **gain 372 while DEC-0115 adopted 496** — the 08-29 migration
  incident set it without a controlled comparison and the aborted campaign's exit trap codified it.
  Owner's call: hold 372 until measured. Also, marvin's `weewx_monitor.py` is **stale against `dev`**
  (the [ops#214] silent-drift family), and `BOOT.md`'s job 5 (`debug_rtld` 3→2) is stale — live
  config is already at 1.

- **The campaign apparatus learned marvin, and now refuses to run without its safety net (DEC-0121).**
  `ops/rx_experiment.sh` rewrites the live config and restarts prod unattended overnight. Against the
  new host four things were wrong and **three failed silently**: the docker path was hardcoded; the
  restart mechanism would have taken **prod down** (`docker kill`+`start` against a `docker run --rm`
  unit — the kill destroys the container and the start has nothing to start); the abort tripwire had
  **no input** (it reads `weewx_monitor.log`, which nothing writes on marvin, so the campaign would
  never abort however bad reception got); and a pre-migration baseline snapshot sits there latent.
  New `preflight` mode gates `install`, demands a *fresh* monitor log, and has **no `--force`**.
- **`RX_RESTART_MODE`** selects `docker` (NAS, unchanged default) or `systemd` (marvin, where a unit
  restart is also a full container recreate). Existing NAS installs are untouched by the edit.
- **The pre-registered block order was wrong, and laying it against a clock is what caught it.** The
  morning notch is not one hour but **hours 07–09 at 2–3.5 pts down** — larger than the 2.0-pt effect
  — and the first order put blocks 8 and 9 both on B, loading **1.67 of 2.0 notch block-equivalents
  onto gain 496**, the arm expected to win. It would have manufactured a false negative. Balancing a
  linear trend is not balancing a localized dip. The shipped order splits notch exposure **1.00/1.00**
  with drift still 27/28 — both balances at once.
- **Campaign C's schedule is live in `SCHEDULE=`** (2026-08-31T20:00 → 09-01T11:00, 10 × 90-min
  blocks, self-terminating to BASELINE) and **machine-checked with a positive control** asserting the
  old order still reads lopsided. Campaign B's structural tests are **guarded, not deleted** — the
  block rotates between campaigns.
- **Ordering corrected: the monitor deploys BEFORE the campaign**, not after. It *is* the abort
  tripwire's input. The earlier "deploy after" reasoning (avoiding per-arm restart fights) is already
  handled by the campaign inhibit.

[ops#233]: https://github.com/WeatheredScientist/eaglehunt-ops/issues/233
[ops#214]: https://github.com/WeatheredScientist/eaglehunt-ops/issues/214

## [S106] — 2026-08-29 — ops#183's Influx outage remediated and fully backfilled (DEC-0119); weewx_monitor.py's alerter found blind since the marvin cutover

- **weewx's InfluxDB uploads were down 00:14→12:08:27 ET (~11h54m).** Root cause was `eaglehunt-ops`
  deleting an InfluxDB token it didn't know `influx.py` also wrote with — weewx's own `weewx.conf`
  was never at fault, confirmed unchanged since 08-23. Fixed with a new dedicated, never-shared write
  token, installed and verified by a marvin-side session (this repo has no path to edit that file
  directly). Full narrative: DEC-0119, `eaglehunt-ops`#183/`OPS-DEC-0162`.
- **The entire outage window is backfilled** — 712 archive records posted, 0 errors, via
  `ops/backfill_influx.py`, run against the live production archive from inside the marvin container.
- **`ops/backfill_influx.py` had two real bugs, found running it live for the first time** (PR #282):
  a committed `INFLUX_ORG` placeholder that would have failed every POST, and a read-write
  `sqlite3.connect()` that fails against a read-only export. Fixed, plus hardening:
  `--server-url`/`--db-path` overrides and `$INFLUX_TOKEN`/`$INFLUX_ORG` env-var sourcing so a
  credential never has to be a CLI literal.
- **`weewx_monitor.py` sent ~14h of false "STILL DOWN" alerts** — it watches a hardcoded Foundation
  log path the marvin NFS overlay doesn't cover (`weewx-data/` is live-mirrored, `logs/` is not), so
  it froze at cutover and alerted on the age of a dead file, not station health. The false alerts'
  outage-shaped noise is part of why the real Influx outage went unnoticed until mid-morning.
  Disabled on Foundation; no marvin-side replacement exists yet. A second stale watcher
  (`usb_watchdog.sh`) found in the same sweep, filed on `eaglehunt-ops`#233.
- **All twelve publish legs verified independently healthy** (WU, PWSWeather, CWOP, AWEKAS, WOW,
  WeatherCloud, OWM, Windy, Influx, Ogoxe) via the newly-live `marvin-weewx` `marvinctl` alias — this
  repo's own session's first real use of that access.

---
## [S105] — 2026-08-28/29 — Production migrates from the NAS to marvin (DEC-0118); a live USB-controller incident root-caused and fixed mid-cutover

- **The weewx-rtldavis container now runs on `marvin`, a new self-hosted Debian hypervisor, not the
  NAS ("Foundation").** Moved up from a planned Saturday to Friday night on the owner's call, same
  dark/calm/zero-solar reasoning. Coordinated live across four repos (weewx, marvin, eaglehunt-ops,
  eaglehunt-weather-dashboard; hyperlocal-forecast looped in) via direct cross-session messaging.
  Succeeded. Full narrative: DEC-0118.
- **Transparent to consumers by design.** marvin's NFS export overlay-mounts directly over the NAS
  path dashboard/HLF already use — no compose edits, just a container restart once the overlay
  landed. Both verified live post-cutover.
- **A ~90-minute live incident mid-cutover was the host's USB controller, not RF.** Chased through
  gain (496→372, no change), `-fc`/`-ppm` (no historical sweep data exists to test — confirmed, not
  assumed), and a process-freeze read via DEC-0067's own discriminator (self-corrected once the
  watchdog started visibly cycling) before landing on the real cause: every USB port on the host's
  B850 chipset controller breaks RTL-SDR hop-tracking under sustained streaming; the CPU-attached
  controller is clean. Confirmed with `rtl_test` directly, not weewx.
- **Bonus: real independent corroboration for DEC-0067/0081.** The 150s-stall-raise + ~60s-respawn
  cycle those decisions predicted matched almost exactly during the incident, and fired *only* under
  the bad controller — zero occurrences across the following hour of healthy operation. Supports
  reading those freeze episodes as environmental/hardware, without closing the general question.
- **A live SQLite backup gap was caught and closed same night, not left for the next scheduled run**:
  marvin's `/srv` restic backup fires at 03:30 and `weewx.sdb` is now continuously written there. A
  `.backup`-API dump timer (SQLite's Online Backup API, safe against a concurrent writer) deployed
  and armed for 03:15, mirroring an existing sibling-tenant pattern on the same host.
- **Gain is 372, not 496 — provisional, not a re-adoption.** The controller was the actual incident
  cause, so DEC-0115's measured-best 496 never got a clean test at marvin's RF position. A proper
  re-sweep is backlogged, not urgent.
- **`CONSTANTS.md`'s infra section rewritten** for the new host — container location, project root
  (real path on marvin + the NAS-side compat path, now a read-only NFS overlay), deploy-layer "wins
  in prod" targets, release/rollback mechanics (image unchanged, transferred via `docker save`/`load`;
  a new host-level rollback net alongside the existing image-tag one). Flagged, not silently assumed:
  several rows (build-host capability, `weewx.conf.rx-baseline` presence, missing-tools list) are
  open questions this session didn't have time to verify — `BOOT.md` job 8.
- **`t-weewx`'s `marvinctl` self-service access is not live** — deploys to marvin from this repo still
  need a marvin-side session for now. Tracked as `eaglehunt-ops`'s own follow-up.

---

## [S104] — 2026-08-26 — Every mounted file audited against `dev` (one 7.5-week-stale, harmless); a prod restart bounded by elimination; two DSM tasks found still firing after Campaign B closed

- **Job 4 done: audited the whole mount list, not just the files a deploy happened to touch.** Worked
  from `nasctl inspect` rather than the deploy-layers table, since the table was the thing under test.
  `influx.py` and `loop_json_writer.py` are byte-identical to `dev`; the live config still carries all
  six DEC-0070 deviations; `hotswap_control_file` is absent, so DEC-0117 is *verifiably* off in prod
  rather than assumed off.
- **`ogoxeUploader.py` was 7.5 weeks stale — byte-identical to `7e79d15`, its own S16 prod import.**
  Two `dev` commits had never reached the NAS. Identified without reading the live file, by hashing
  every historical revision of the repo copy until one matched. Content is harmless: an SPDX line,
  the GPLv3 section 5(a) fork notice from DEC-0034, and one `log.debug()` that reported a key which is
  never set and so always printed `None`. No data-path change; the Dockerfile never `COPY`s the file,
  so the published image carries no compliance gap either. Deploy folded into the next image cut,
  where the recreate makes a mounted file take effect for free. Same detection gap as DEC-0116 — no
  new DEC, that row already names the class.
- **The deploy-layers table itself was wrong, which is the durable part.** It grouped
  `ogoxeUploader.py` and `sortedcontainers` as "same pattern" as the row above; neither held.
  `ogoxeUploader.py`'s mount source is `weewx-data/bin/user/` — the exact directory the preceding row
  calls a DECOY for `loop_json_writer.py`, so two adjacent rows asserted opposite truths. And
  `sortedcontainers` is a vendored third-party *directory* bind with no repo copy at all, so "in sync
  with `dev`" was never a meaningful question about it — a comparison that is undefined, not passing.
  Both rows corrected and split ([#278](https://github.com/WeatheredScientist/weewx-rtldavis/pull/278)).
- **Filed the generalization cross-repo as ops#214**, at ops's flag: deploy verification checks the
  file it deployed and never the whole mount list, and every repo in the forum mounts config into
  containers. Routing, not prescribing.
- **The unexplained 2026-08-25 21:40 EDT prod restart: cause absent from every artifact this repo
  keeps, but bounded tightly.** Ruled out on evidence — host/daemon event (every other container's
  uptime spans it), weewx crash (zero `CRITICAL`), graceful stop (no shutdown markers, so SIGKILL),
  the restart policy (`RestartCount: 0`, `Created` predates it — stopped-and-started, never
  recreated), the monitor (it observed and emailed; zero action lines), the campaign harness, and a
  USB reset. What remains is a deliberate external kill+start. Written up in `BACKLOG.md` so the
  elimination is not re-walked. Prod healthy since: 70–78% reception, no alerts.
- **Found while investigating it: Campaign B's two DSM scheduled tasks are still firing**, three days
  after it closed — `tick`/`guard` passes every few minutes, churning lock contention. State is
  `BASELINE`, so nothing is at risk, but "nothing further scheduled" was only ever true of the
  campaign, never of the scheduler. Owner action; they are visible only in the DSM UI. Also the
  leading hypothesis for the restart above.
- **Backlogged, not built: off-site backup is a mirror, not versioned** (ops#209 — the DS918+ runs
  Cloud Sync, so deletes and corruption propagate). The live config and the archive database have no
  versioned copy anywhere, and the eight `.bak-*` archive copies share a volume with the thing they
  guard. Owner's call: address it *after* the migration onto `marvin`, since the design should target
  the destination host rather than the one being left.
- Housekeeping: ops#203 closed with a comment (verified by GET); ops#213's marvin ssh changes checked
  against this repo and confirmed a no-op — no runbook, no cockpit reference, no password-auth
  assumption anywhere.

---
---
*(S73–S103 rolled to `CHANGELOG-ARCHIVE.md` verbatim — the ~3-session window.)*

## [S103] — 2026-08-26 — Gain / receive-window hot swap built (DEC-0117): a validated control file, plus the post-swap watchdog grace that keeps it from tearing the driver down

- **Picked up the last open `BACKLOG.md` idea / [ops#179], filed at S89 and deliberately unstarted
  until Campaign B closed.** S89's analysis held up on re-inspection: nothing prevented a hot swap
  but the trigger. `gain` and `-ex` are startup-only CLI flags on the Go binary, `rtldavis.py` never
  inspects them, `ProcManager.startup(cmd, …)` already takes the command as a parameter, and the
  150 s watchdog exercises that kill→respawn cycle routinely.
- **Built as a watched control file carrying bounds-checked integers only — never a command string.**
  `hotswap_control_file` (unset = feature off, stock behavior). The driver polls it about every 10 s
  at the top of `genLoopPackets` — no thread, no signal handler, since `get_stderr()` already budgets
  10 s per pass — and on an mtime change validates, splices into the running command, and respawns.
  Only `gain` (0–496) and `ex` (0–1000) are accepted: `cmd` reaches `shlex.split()` → `Popen`, so a
  raw-command channel would be arbitrary code execution inside the container for anything able to
  write that NAS path. Tests pin that rejection explicitly.
- **The hazard S89's note missed, and the reason this needed design work:** `time_last_received` is a
  **local** in `genLoopPackets` and is *not* reset by a child respawn, while a fresh child is
  legitimately silent for the US 133 s radio init period. A naive `shutdown()`→`startup()` inherits a
  stale timer, trips the 150 s stall watchdog mid-init and tears the driver down — reintroducing the
  abort-on-unhealthy-swap failure class the feature exists to retire, on *every* swap. Every swap now
  resets the four watchdog counters and widens the threshold to `HOTSWAP_GRACE_S = 240` until the
  first packet (a flat 150 s left only 17 s of margin over that init period), reverting as soon as
  anything is received.
- **Also: rollback** to the last known-good command if the new one fails to start (a bad gain must
  not cost us the receiver), **an atomic ack file** recording status and the measured respawn gap —
  which self-measures ops#179's constraint 4, the never-measured RTL-SDR re-open time — and the
  control file **honored at init before the first spawn**, so a container restart cannot silently
  revert a swapped gain while the ack still advertises it (DEC-0116's exact shape).
- **Green gate: 428 passed / 8 skipped** (26 new), ruff clean, mypy clean (65 files), secret gate
  clean. The three loop-level tests are **mutation-verified** — removing the grace, the reset, or the
  rollback each turns the suite red — with a positive control proving the same silence *without* a
  swap still stalls at 150 s. One secret-scanner false positive fixed at source by renaming a local
  (`key = …`) rather than widening the allow-list.
- **Not in prod.** `rtldavis.py` is a **BAKED** file, so this ships only with an image rebuild, and
  the feature is off until the config key is set. `ops/rx_experiment.sh` still swaps arms by
  rewriting the mounted config and restarting — converting it is a separate change, and the one that
  must not land mid-campaign.

---

## [S102] — 2026-08-25 — Ops-tracker verification sweep: #144/#172/#204 checked live (not memory), two didn't hold up; `loop_json_writer.py`'s stale mount found and fixed (DEC-0116)

- **An `eaglehunt-ops` session asked to confirm four post-v2.0.14 items were live and close whichever
  were done: ops#179, #144, #172, #204.** Checked each against the running container directly instead
  of trusting the ship announcement. ops#179 matched ops's own description (still unstarted,
  untouched). #144 held up and closed clean: `fetch_interval=300` confirmed live via `readconf --nas`,
  the triple-field null fix baked into the running image, owner's item-1 decision already final.
- **#172 and #204 did NOT hold up — DEC-0116.** Both features live in `loop_json_writer.py`, a
  **mounted** file per `CONSTANTS.md`'s deploy-layers table. The deployed copy was still the
  2026-07-27 version: hash mismatched `dev`, missing both `current_interval` and
  `barometer_fetch_epoch` entirely, confirmed by a live `current.json` read with the field absent and
  `current.json`/`loop-data.txt` sharing an identical mtime (per-packet writes, not throttled). Same
  deploy-layer trap DEC-0114 caught for `influx.py` three days earlier, just outside that event's own
  verification scope — `dev` and prod were **not** actually in sync as `BOOT.md`'s S101 close claimed,
  for this one file.
- **Fixed live, with the owner's explicit go-ahead:** deployed current `dev`'s `loop_json_writer.py`
  to its NAS mount source, hash-verified the match, `docker kill` + `docker start` (DEC-0008). Confirmed
  post-restart: `barometer_fetch_epoch` appeared on the first WeatherLink poll, and `current.json`'s
  60s throttle is now measurably active (mtimes diverge from `loop-data.txt`'s per-packet writes).
  #172/#204 closed with the live evidence in the closing comments. Ops looped throughout via direct
  session-to-session messages, including the correction on the two claims that didn't hold up.
- **Lesson for next time (DEC-0116):** an image bump proves the baked layer moved; it says nothing
  about any mounted file not specifically re-verified that session. The deploy-layers table's other
  mounted files (`ogoxeUploader.py`, `sortedcontainers`, `weewx.conf`) remain independently unverified.
- **Gates:** 402/402 (8 skipped, unchanged — no code touched this session), ruff clean, mypy clean
  (64 files, `.mypy_cache` cleared first), secret gate clean.

---
## [S101] — 2026-08-23 — v2.0.14 ships (weewx 5.5, NAS-LEASE adoption); Campaign B closes, gain 496 adopted

- **Merged S100's closeout PR (#273), then ran the ~08-23 v2.0.14 build event.** Campaign B
  self-terminated on schedule (`BASELINE`, 2026-08-23T00:05); built natively on the NAS from
  `origin/dev`@`efeeebd` under `ops/nas_build.py`'s NAS-LEASE holder wrapper. Ships DEC-0110
  (reception-quality wind guard), DEC-0111 (`influx.py` NAS-LEASE courtesy yield), #233, #224, and
  weewx 5.4.0 → 5.5.0 (pinned since S88, `ca3c024` — this is the first release to actually carry
  it, since `dev` has been running ahead of prod).
- **Three real problems found and fixed live during the deploy, not glossed over:**
  1. `docker` wasn't on the non-interactive SSH PATH — first build attempt crashed instantly
     (`FileNotFoundError: docker`); fixed by passing the full `/usr/local/bin/docker` path.
  2. A retried build genuinely hung 70+ minutes at 0:00 accumulated CPU on a `weectl`
     syslog-handler crash mid-Step 7/30 (verified via `ps aux`, not inferred from log silence) —
     killed on owner instruction, stale lease cleared, log rotated, retried clean in ~360s.
  3. `influx.py`'s DEC-0111 code never reached the running container despite a fresh image —
     it's a MOUNTED file, so the image rebuild didn't touch the NAS-side mount source, which still
     held the old `ws.1` code. Caught by checking the live version banner post-deploy (not assumed
     from a clean-looking recreate); fixed via a separate `scp` + restart, checksum-verified.
- **DEC-0114: NAS-LEASE adoption locks** (the §5 event DEC-0104/DEC-0107 deferred).
  `RENEWAL_FLOOR_S` re-pinned 600 → 420 against tonight's real measured build duration; `TTL_S`
  held deliberately generous at 3600 given the hour-plus hang above was a real, non-capacity
  failure mode. Also added `LEASE_DIR` mount (`-v /volume1/docker/nas-lease:/nas-lease:ro`) and
  `weewx.conf`'s `[[Influx]] lease_dir = /nas-lease`.
- **Live NAS-LEASE contention with `hyperlocal-forecast` resolved via direct session-to-session
  coordination** — a new standing SOP this session (message the other repo's live Claude session
  directly for time-sensitive shared-resource questions, always loop `eaglehunt-ops` too, not just
  on decisions needing sign-off). HLF found and killed a concurrent lease-unaware manual job of
  their own, then their own stuck `daily-maintenance` run, after an owner priority call
  (`OPS-DEC-0136`). Verified independently at each step, not taken on report.
- **DEC-0113 applied live**: `[DavisPressure] fetch_interval` 3600 → 300, verified.
- **DEC-0115: Campaign B closes, gain 496 (arm B) adopted as the new RF baseline.** Clean 32/32-block
  final square (2026-08-15 → 08-23, after excluding 6 pooled aborted/restarted attempts the
  analysis tool's own default run would otherwise have mixed in): **A (372/ex0, incumbent) 72.83% ·
  B (496/ex0) 74.83% (+2.00) · C (372/ex50) 73.28% (+0.45) · D (496/ex50) 74.77% (+1.94)**. Gain
  axis clearly favors 496; extraction axis a wash. The margin is exactly at DEC-0059's 2.0-point
  adoption bar, not comfortably above it — adopted anyway given the consistent direction across
  both the interim and final readouts. A narrower follow-up sweep near 496 considered and declined
  for now (pilot data suggests a flat curve there). Deployed to both live `weewx.conf` and
  `weewx.conf.rx-baseline` (a live-only edit would be silently wiped by the next campaign's own
  restore path). `ops/rx_experiment.sh`'s `SCHEDULE=` block emptied per its own stand-down
  convention (DEC-0096) now that the campaign is complete.
- Post-deploy verification: driver banner unchanged at `0.20+ws.5`, `influx.py` now `0.20+ws.2`,
  no new CRITICAL/ERROR since restart, `weewxd` on 5.5.0.
- **`CONSTANTS.md`, `docs/DECISIONS.md`/`DECISIONS-FULL.md`, `docs/ROADMAP.md` updated same
  session** — release/rollback table, live-config-deviations table (3 new/updated rows), hardware
  timeline, reception baseline figure (73.3%/gain-372 → 74.83%/gain-496), Campaign B roadmap item
  closed.

---
## [S100] — 2026-08-22 — Verification-only session: clean pickup confirmed, Campaign B on track, new GOTCHAS entry for `rx_experiment.sh`'s local-run trap

- **No code shipped this session** — a status-check pickup, not a coding session. Clean-pickup gate
  ran clean: `dev` up to date with origin, working tree clean, 410/410 (unchanged from S99, no
  regressions).
- **Daily square watch (BOOT job 2, deferred at S99) run for real.** `ops/soak_check.sh`: 17 pass /
  2 warn / 0 fail, same two known warns (chatty stdout #253, USB hedge during RF-dead) — matches
  S98's last-known figure exactly, no drift.
- **Caught `ops/rx_experiment.sh status` giving a false-empty read when run from a local checkout**
  (`arm: NONE` since epoch, `installed: no`, `samples: 0` — looks exactly like "campaign
  self-terminated," which would have wrongly cleared job 1's precondition). The script has no `ssh`
  calls of its own and only resolves real state when it's actually running on the NAS. Verified the
  real state directly with `nasctl cat` on `rx_experiment.state`: Campaign B is genuinely still
  live, **arm D**, last swap **2026-08-22 00:07:25** — on schedule for its **08-23T00:05**
  self-termination. Documented the trap in `docs/GOTCHAS.md` §3 so the next session (or anyone else
  running this script) doesn't have to rediscover it.
- **Owner asked whether `eaglehunt-ops#180` needed an update.** Verified live via `gh issue view`:
  already closed at S99 with an accurate closing comment (remediation code-complete, only the
  v2.0.14 deploy gate remains, already tracked here) — nothing had changed since, so no new comment
  was needed.
- **Gates:** ruff clean, **410/410** (unchanged — no code touched), mypy clean (64 files,
  `.mypy_cache` cleared first), secret gate clean.
- Model tier: ran on Sonnet 5 throughout, confirmed directly rather than inferred — no restore owed.

---
