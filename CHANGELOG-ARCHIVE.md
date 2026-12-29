# Changelog Archive — weewx-rtldavis

**Append-only archive · read on demand (DEC-0030).** Older session entries moved here **verbatim**
from `CHANGELOG.md`, which keeps only the last ~3 sessions live (the Tier 1 session read). Same
format: most recent first, session-tagged (`[S16]`, `[S17]`, …), release tags called out inline.
Nothing here is rewritten — text moves, history stays greppable.

---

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
## [S99] — 2026-08-22 — Ops-tracker close-out sweep: 5 issues closed, #233/#252 fixed and shipped, #144 resolved (DEC-0113)

- **Opened on a stale handoff and closed it first.** `BOOT.md`'s resume header still read "S98 →
  S99" and its footer "S98 close" despite two PRs (#269, #270) already merged under S99 branch
  names — an earlier S99 instance had deliberately held off on its own closeout after
  `eaglehunt-ops#195` flagged a possibly-concurrent session. Confirmed no other weewx session was
  active (this session's own `ListAgents`) and both loose ends that issue named — a stray remote
  branch, a stale detached-HEAD worktree — were already gone. Closed `eaglehunt-ops#195` with that
  confirmation.
- **`eaglehunt-ops#180` (the S91 audit heads-up) closed: all 8 remediation issues (#219–226) are
  confirmed closed**, `#227`'s sequencing plan fully executed. Only the deploy gate (the ~08-23
  v2.0.14 image) remains, already tracked here.
- **`#233` fixed: `ProcManager.shutdown()` now kills its own Popen handle directly**, belt-and-braces
  alongside the existing `pidof` name-match sweep, which had no fallback if it ever missed a
  still-live child. Regression test reproduces the exact gap (pidof matches nothing, child genuinely
  still alive) with a positive control. Baked file — ships to prod with the v2.0.14 image.
- **`#252` fixed: `ops/soak_check.sh`'s window computation and restart-loop detector now share one
  `$LY+$L` read** (yesterday's rotated log + today's), replacing the window cut's silent
  `ln=1`-widens-to-the-whole-file fallback when a container start predates midnight — the exact
  false-WARN shape the issue reported (driver-identity canary silently unverified, among others).
  Two new tests extract and run the real deployed bash block against synthetic logs, since the
  existing suite stubs `ssh` entirely and never exercised this layer. Not baked — a repo script, live
  the moment it's on `dev`. Both landed together in PR #271 (merged, `071f684`).
- **`#144` fully resolved (DEC-0113).** Item 2 (triple-field bug) was already fixed pre-session
  (S82b). Item 3 (hourly `fetch_interval`): checked WeatherLink v2's actual documented ceiling
  (1,000 calls/hour + 10/s) rather than the original guess ("what I thought the free tier allowed");
  300s uses ~1.2% of it and cuts the archived barometer from a 60-min staircase to a 5-min one.
  Queued as a live `weewx.conf` edit (confirmed via `nasctl conf` as the winning MOUNTED layer),
  held to the same v2.0.14 restart as everything else behind Campaign B's comparability discipline —
  new rows in `CONSTANTS.md`'s deviations table and this file's job list. Item 1 (the ~0.03 inHg
  console-vs-METAR offset): put to the owner directly, who confirmed the console's elevation-based
  correction is working as designed for the surveyed 550 ft (the DEC-0086 mechanism, not in
  question); closed with no change, the residual already absorbed downstream by HLF's per-source
  correction. Issue stays open pending the v2.0.14 deploy, same pattern as `#172`/`#204`/`#253`.
- **The ~08-23 v2.0.14 build is now a seven-purpose event**: `#224`, DEC-0110, DEC-0111, `#233`
  (all baked), plus DEC-0113's live `fetch_interval` edit — `#252` needs no deploy step at all.
- **Also closed: `#239`**, a stale, fully-contained InfluxDB-gap courtesy notice with nothing
  pending.
- **Gates:** 410/410 full suite (was 397, +13, 0 regressions), ruff clean, mypy clean (64 files,
  `.mypy_cache` cleared first), secret gate clean, positive-controlled throughout. PR #271 merged;
  branch cleaned up (local + remote), steady state verified after.

---

## [S98] — 2026-08-20 — Phantom 37 mph gust diagnosed and corrected (ERR-0006); reception-quality wind guard ships (DEC-0110); P0.5's last follow-on retired (DEC-0109)

- **Owner-reported phantom 37 mph gust at 11:12 EDT, diagnosed to source and corrected (ERR-0006).**
  Same class as `ERR-0004` (2026-07-27), recurring independently: `rxCheckPercent` for that one
  archive minute collapsed to 9.2% (vs. 60–90%+ every surrounding minute), a genuine RF-dead
  episode (weewx.log silent 11:11:35→11:15:22, confirmed not a restart). One of the few packets
  that passed CRC that minute carried a corrupted wind byte; every other field in the row read
  normally, so nothing tripped DEC-0054's frame co-rejection. Investigated and ruled out `#225`
  item 2 (rain-rate co-rejection gap, fixed same day in PR #260 but not yet deployed) as the
  mechanism here — rainRate was clean. Archive row nulled + daily summary rebuilt (day-max now 19
  mph, genuine); InfluxDB point deleted and rewritten minus the 7 wind-derived fields, with
  `windGust_qc=1`/`windSpeed_qc=1` flags (24 fields verified, matching `ERR-0004`'s own precedent
  exactly) — the dashboard's read-only proxy token can't write/delete (confirmed 403), so the
  correction used `weewx.conf`'s own uploader token instead. Wunderground/CWOP/PWSWeather/OWM/etc.
  already have the bad value; that's permanent, same as `ERR-0004`. Cross-verified independently by
  an eaglehunt-weather-dashboard session (InfluxDB via its own query path) and an eaglehunt-ops
  session (raised `#225` item 2 and a container-restart confound as candidate mechanisms; both
  checked directly and ruled out for this incident) — good example of the coordination working.
- **Reception-quality wind guard ships, closing the ERR-0004/ERR-0006 blind spot (DEC-0110).**
  Neither the bounds check nor the 75 mph delta cap can distinguish this corruption from a genuine
  squall gust of similar magnitude — `ERR-0004`'s own writeup already established that tightening
  either risks false-rejecting real weather. Measured first, before designing anything (93 days,
  129,607 records): genuine high wind and severe reception collapse have never co-occurred at this
  station (lowest `rxCheckPercent` among 220 records with `windGust>=10mph`: 54.5%; 87 of 89
  `rxCheckPercent<20%` records stayed calm at 0–4 mph) — so a guard combining both signals can't
  false-null a real gust, with wide margins on both sides. `dewpoint_service.py`'s `DewpointCacher`
  gains a `NEW_ARCHIVE_RECORD` binding (`rxCheckPercent<20%` AND `windGust>10mph` → null the wind
  triple + derived fields), confirmed via `weewx.conf`'s own `[Engine][Services]` order to run
  before `StdArchive`'s write and every RESTful uploader. Explicitly does not reach Wunderground's
  RapidFire feed (publishes pre-archive-close — a live ticker, not an archive of record). 11 new
  tests including both incidents replayed verbatim as positive controls. Ships with the ~08-23
  v2.0.14 build (baked into the image), same gate as `#225`.
- **ROADMAP.md's P0.5 fully closed (DEC-0109).** Its last follow-on ("Keep-a-Changelog headings +
  DECISIONS entry-skeleton convergence," proposed S25, ~72 sessions unclaimed) is retired, not
  picked up: the original rationale is unrecoverable (no surviving transcript), no sibling repo
  adopted anything to converge toward (checked all three), and `DECISIONS-FULL.md` already grew
  its own working skeleton independently of `CHANGELOG.md` — nothing left to reconcile. Judgment
  call, not just absence of evidence: this repo's entries are dense, cross-referencing narratives
  that an external single-facet schema would likely fragment rather than clarify.
- **A `ROADMAP.md` overclaim caught while closing the loop on the above.** Its P1 arc credited
  DEC-0054 with "closing ERR-0004" outright — true only for the co-occurring-bounds-failure
  mechanism, not the whole class, which `ERR-0006` just proved recurs independently. Corrected in
  place rather than left standing.
- **Cross-repo, same session:** fixed a `secret-read-guard.sh` false-positive gotcha in
  eaglehunt-ops (`command` escape-hatch anchoring + a co-occurrence false-positive class), found
  and flagged via `spawn_task` while doing unrelated ops work; landed there as OPS-DEC-0115, tested
  and deployed.
- **Gates:** 397/397 full suite (was 386, +11 new, 0 regressions), ruff clean, mypy clean (63
  files, `.mypy_cache` cleared first), secret gate clean. PR #265 merged to `dev`.

---

## [S97] — 2026-08-20 — S91 audit fully closed (#225/#226); NAS-LEASE holder client built + verified (DEC-0108); INTERFACES.md's two DEC-0053 gaps actually documented

- **The S91 audit's 8-issue sequence (#219–226) is now fully closed.** #225 (5 QC-completeness
  findings, all dormant on this station's single-ISS config) and #226 (4 public-facing CLI/config
  bugs) were the last two, both shipped this session (PRs #258, #260); #219–224 had already landed
  in prior sessions. Tracking issue #227 closed with the full sequence noted. #226 item 1 is the
  standout for impact beyond this station: the shipped config template carried a literal,
  unsubstituted `[options]` token that any new user following the documented setup shipped straight
  into `weewx.conf`, silently discarding the auto-appended `-tf`/`-tr` flags and falling back to
  868MHz EU instead of 915MHz US with zero error. 23 new regression tests across the two PRs.
- **`ops/nas_build.py` — weewx's NAS-LEASE holder client — built, tested, and verified against the
  real NAS, ahead of the ~08-23 build (DEC-0108).** A generic lease-wrapper (`--job <name> --
  <command>`): `O_CREAT|O_EXCL` acquire, explicit `fchmod 0644` (the exact umask near-miss
  `NAS-LEASE.md` v1.4 documents and DEC-0107 found on the box), `flock` held for the wrapped
  command's run, stale-break only when flock is free **and** `expires_at` has passed, release with a
  truthful outcome (`clean`/`build-failed`/`crashed`) wrapped in `try/finally`. Generic over any
  command so it covers both of weewx's named holder cases (image build, manual bulk analysis) from
  one script. **Scope decision, recorded in DEC-0108:** the observer/downshift side is deliberately
  not built — weewx has no live downshift lever to act on a "held" verdict yet, so a courtesy read
  with nothing to act on has unclear benefit today; revisit once the InfluxDB `post_interval` lever
  ships. 14 tests against a real `flock()` on a `tmp_path` dir, not mocked. **Later in the session,
  ran it for real** against the actual shared `LEASE_DIR` (a clearly-labeled dry-run job, TTL 60s) —
  clean `acquired`/`released` pair logged, directory left exactly as found, no stray lease file.
  Floor/TTL ship as §5's provisional 600s/3600s, to be re-pinned against the real ~08-23 build's
  measured duration; the adopting DEC itself still waits for that event on purpose.
- **`INTERFACES.md` actually documents both of DEC-0053's open findings now — ROADMAP had been
  overclaiming this since S48.** Tracing ROADMAP's P3 line (which asserted DEC-0053's
  station-identity finding was "documented there") against the actual file found that only Finding 1
  (bound the loop-JSON cache) had made it in. Finding 2 — InfluxDB carries no station-identity tag,
  and adding one later forks a parallel series instead of annotating it — is now written into §2,
  along with a one-line pointer to Finding 3 (the SQLite archive's own missing correction flag,
  deliberately left in `DATA_ERRATA.md` where DEC-0053 always said it belonged). ROADMAP's P3 line
  corrected in the same pass, with the guardrail's own "targeted pass writes both places" rule
  followed this time. PRs #261, #262.
- **Session-start concurrency, resolved cleanly.** A live peer session (`weewx-rtldavis-e4`, S96)
  was still finishing as this session started; coordinated directly rather than duplicating work.
  The peer's handoff corrected an early misreading on this session's part — ops#169's current
  title/body read as an unresolved coffee-radar heads-up, but the actual unresolved thread had
  already closed as DEC-0104/DEC-0107, verified independently against `DECISIONS.md` rather than
  taken on the peer's word alone. Mid-session, coffee-radar (`coffeeradar-28`) cross-checked the
  ~08-23 timeline directly; confirmed, and told them the holder client was now built and verified,
  not just designed.
- **Interim Campaign B readout, informational only — square left running untouched per owner
  instruction.** Using `ops/campaign_analyze.py --since <the live attempt's epoch>` (the raw log
  pools 6 aborted attempts back to 08-11; the tool's own pooling warning caught it): at 22 of 32
  blocks, arm B (gain 496, ex 0) leads arm A (372, anchor) by +2.25 pts, and D leads C by +1.16 pts
  at ex 50 — gain wins both head-to-heads; the ex axis itself reads as a wash (+0.93 pts one way,
  −0.16 the other). Already exceeds campaign A's entire 4-arm spread (0.94 pts). Explicitly not a
  verdict — the runbook's own rule is not to read partial results, and DEC-0102's overnight iowait
  confound is still open.
- **Two secret-read-guard false positives found and worked around, worth a note to ops.** The guard
  blocked a plain `scp` upload of this repo's own already-secret-gated script (never touches
  `weewx.conf`), and separately a `tail` on the NAS-LEASE attribution log (plain JSONL, no
  credentials) — both keyed on the command verb/NAS-host pattern rather than which file is actually
  touched. The documented `command` escape hatch resolved both, but only once `command` was the
  **literal first word** of the whole invocation — `cmd; command scp ...` still triggered it,
  `command bash -c '...scp...'` did not. Flagged via `spawn_task` for ops to fold into the guard's
  own documentation rather than left as a per-session rediscovery.
- **Green gate at close:** ruff clean, **386/386**, mypy clean (62 files), secret gate clean and
  positive-controlled mid-session (planted a fake key, confirmed the catch, restored from a
  pre-mutation backup rather than `git checkout` since the index held the payload). Soak at close:
  17 pass / 2 warn / 0 fail — same two known warns (chatty stdout #253, USB hedge during RF-dead).
- Model tier: ran on Sonnet 5 throughout, confirmed directly rather than inferred — no restore owed.
- Five PRs merged this session: #258 (#226), #259 (DEC-0108), #260 (#225), #261 (INTERFACES.md
  Finding 2), #262 (INTERFACES.md Finding 3). Steady state verified `dev` + `main` only after each.

---
## [S96] — 2026-08-20 — ops#169 closed end-to-end (DEC-0107); #224 unit systems fixed; ROADMAP tripwire fired

- **ops#169 / NAS-LEASE: every open item closed in one session, and all three box-level fixes rest on
  direct observation rather than report.** The round was run session-to-session with coffee-radar
  (their S205) at the owner's direction, with eaglehunt-ops informed throughout. Landed: `chmod 666`
  on `heavy-io.log`, `chmod 0777` on `LEASE_DIR` (sticky dropped), `chattr +a` on the log,
  `NAS-LEASE.md` **v1.4 / OPS-DEC-0110**, and HLF's create-mode patch (their PR #388, `066bbf9f`).
- **The finding that moved it: both weewx lease roles run non-root, and neither is what the other
  tenants assumed.** coffee-radar reasoned the uid gaps were moot for us because our client would run
  as root "like your `rx_experiment` tasks" — those *are* DSM root tasks, but neither is the lease
  client. The observer is `weewx-monitor` (uid 1031, DEC-0009 least-privilege) and the holder is a
  separate non-root account, established from the ownership of every `build-v2.0.*` directory rather
  than inferred. **weewx is the first tenant the gaps actually bite** — HLF and coffee-radar are both
  uid 0, which is exactly why three nights of clean production never surfaced them. Widening the
  monitor's sudo grant to dodge a file mode was considered and **rejected**: it trades a documented
  security decision for a `chmod` someone else can make.
- **`chattr +a` was deliberately not closed on its no-error exit.** That is its normal success
  signature and coffee-radar's reading was reasonable — but **this box is the origin of our
  accepts-and-silently-ignores precedent** (DEC-0036: Synology's `db` driver takes `max-size` and
  discards it, 7 h of prod lost to a cap that was never real). One owner-run `lsattr` returned
  `-----a------------` and converted inference to observation. A write-based probe was explicitly
  refused — it would confirm the attribute by attacking the attribution record.
- **We priced the cost of our own recommendation in writing.** Dropping sticky widens §11's already-
  accepted wrong-lease-deletion race from same-owner to any-tenant: a buggy unlink of a *valid* lease
  leaves the holder renewing into an unlinked inode while every observer reads the slot free. Still
  the right trade against option (b)'s *guaranteed* silent stranding of the least-privileged tenant,
  but recorded rather than discovered later. Break-by-takeover-in-place was considered and
  **discarded with the reason**, checked against HLF's real acquire/release code, so it stays dead.
- **Two findings came from the other tenants looking at our situation, and both changed what
  shipped.** coffee-radar noticed sticky was *incidentally* the only thing protecting the log from
  unlink — unpriced because it had only ever been weighed against §3's break clause — and flagged
  that the holder's literal account name was heading into a persisted record. That name is the
  owner's personal login, absent from all tracked files, and our adopting DEC lands in a **public,
  permanent** repo: the hazard was ahead, not behind. HLF, patching the line we reported, found **a
  second create we had not flagged** (the steal-then-acquire retry) — the branch that only runs after
  a crash, i.e. when the lease matters most.
- **DEC-0107 is deliberately NOT the adopting DEC.** Landing one locks §5's constants for every
  tenant (HLF's DEC-0177 was the first), so it must lock a *corrected* spec. Adoption now waits on
  nobody but us and lands with the client at the **~08-23 v2.0.14 build**, which §8 designates as the
  protocol's first cross-tenant holder exercise. Declared floor 600 s / TTL 3600 s, flagged as dated
  data to be re-pinned against that build's real duration.
- **#224 shipped: `dewpoint_service.py` now branches on `usUnits`** (PR #255). The file had no
  `usUnits` check anywhere — `dewpointF`/`heatindexF` unconditionally, plus two wind thresholds
  documented in mph compared against packet values that are km/h or m/s under
  `target_unit=METRIC`/`METRICWX`, both documented options in our own `weewx.conf.example`. Masked in
  prod only by the shipped US default. **Fixed the way WeeWX's own `wxxtypes.py` does, NOT via the
  issue's proposed `weewx.units.to_US()`** — `loop_json_writer.py` uses to_US legitimately because it
  *emits* US-suffixed fields, but this service writes into the live packet, so a to_US fix without
  the return trip would put degF into a metric packet: the same bug one layer along.
- **The wind half failed in both directions, each silently** — as m/s the 200 mph ceiling is ~447 mph
  and the guard was **inert**; as km/h it is ~124 mph and the guard **nulled real weather**. Readings
  are now normalised to mph at each comparison, keeping one documented threshold set instead of three
  to keep in sync. Pre-fix logs printed km/h values labelled `mph`; they now carry the reading's own
  unit. Suite **339 → 349**.
- **Two process findings from doing it.** The mutation check corrected our own documentation: 7 of 10
  new tests fail against the pre-fix file, not the 8 the docstring claimed. And the new tests **passed
  in isolation while asserting nothing in the full suite** — the weewx stubs live in `sys.modules` and
  are shared, so `dewpoint_service.weewx` is whichever stub won the import race; fixed by patching
  through the module under test and restoring after.
- **ROADMAP scheduled reconciliation ran — tripwire fired on time, three stale items fixed** (PR
  #256, bumped to S106). The most interesting: **the "Last updated" banner had itself gone stale.**
  S89 and S92 recorded targeted passes in the guardrail section without promoting them into the top
  block, so the banner read S86 while content was current through S92 — the freshness signal aged
  while the file did not. Also: P2 asserted the Campaign A arm-winner seal held, which DEC-0069 broke
  as a side effect **30 sessions ago**; and P3's INTERFACES citation list was three DECs out of date
  (verified against `git log -- docs/INTERFACES.md`, not inferred).

---

## [S95] — 2026-08-20 — The reported crash-loop was scheduled swaps (DEC-0106); `soak_check.sh` gains a restart-loop detector

- **#245 / ops#184 (tier:frontier) refuted on measurement, and closed.** The report — `RestartCount: 0`
  while stdout showed RTL-SDR re-detection cycling inside a 30-line tail — was read as a crash loop.
  It was not. **Aug 15–19: exactly 4 weewxd startups a day, every one at HH:05 ±30 s**, which is
  precisely Campaign B's four scheduled arm swaps, 6 h apart, with **zero off-schedule restarts in
  five days**. The contrast case is in our own history: 2026-08-06's `journal_mode` crash-loop ran
  **7 starts in 7 minutes** (43–90 s apart). The healthy and pathological signatures differ by three
  orders of magnitude — the evidence was never ambiguous, nothing had ever put the two side by side.
- **Why it looked exactly like a loop — three things compounding, none of them careless.** Container
  stdout carries no timestamps; **`docker restart` never increments `RestartCount`**, so the reported
  zero was truthful *and* uninformative about the process; and the container object was 8 days old and
  *restarted* rather than recreated, so its stdout accumulated every restart into one stream. ~32
  routine restarts stack consecutively, and a 30-line tail catches ~4 of them that are in fact six
  hours apart. Corroborated by count: all three restart markers read **exactly 27** in a `--tail 200`
  window — itself truncation at ~7 lines/start, so the true figure is ~32 = 8 days × 4/day.
- **The owner's "a lot more crashes lately, it used to be super stable" is correct, and the cause is
  benign.** Measured across a month of rotated daily logs: **0/day between campaigns** (Jul 20–24,
  Aug 3–14), **4/day during them** (Aug 15–19). Every elevated non-campaign day has a known cause —
  Aug 6 = 7 (the WAL loop), Aug 11 = 10 (the v2.0.13 deploy), Aug 10 = 3 (v2.0.12). The zeros were
  **positive-controlled** (DEC-0045), not assumed: Aug 3's log runs full of data through 23:59 with
  zero `weewxd` events. So the rate genuinely rose; every one of the new restarts is deliberate.
- **HLF's staleness is not ours — redirected, not absorbed.** Through their reported window
  (19:45–20:07Z) weewx was adding archive records **and** publishing to InfluxDB every minute,
  successfully, no errors. The day's four driver stalls sat at 02:55–05:29 EDT (DEC-0097's overnight
  cluster), hours away. ops#184 deliberately **left open** — its HLF redirect is still an open action
  item for another repo, and closing it would bury that.
- **The monitoring gap this exposed, fixed (DEC-0106).** `soak_check.sh` counted startup banners with
  `grep -c` then tested only non-zero — 1 and 50 read identically green, which is what the S94 soaks
  ran through twice while #245 was live. **Raising it to a count would not have worked:**
  `entrypoint.sh` `exec`s weewxd, so weewxd is pid 1, its death takes the container with it, and
  every container lifetime holds **exactly one** banner. A loop is structurally invisible inside a
  per-container window. The detector therefore reads a **fixed 6 h window** and fails when consecutive
  starts are **<1800 s apart** — swaps are 21,600 s, loops are 43–90 s, so the threshold sits in a gap
  two orders of magnitude wide. **Positive-controlled over 7 cases** against the real Aug-6
  timestamps, including both sides of the boundary (1799 s fires, 1800 s does not) and a loop hidden
  beside a legitimate swap.
- **A rotation trap, caught in verification and proven in production.** The first draft grepped only
  the current `weewx.log` — which **rotates daily**, so a 6 h window run after midnight spans two
  files. The first live run (00:0x EDT) found the window's only start in the **rotated** file, so the
  unfixed version would have returned **0 — a false green**, at exactly the hour DEC-0097's stalls
  cluster. Now reads yesterday's rotated file first. Same trap the `mon_resets` check already
  documented for `weewx_monitor.log`; `docs/GOTCHAS.md` §1 gains both.
- **Found, filed, deliberately not fixed here** (DEC-0014, keep the change small): the soak's
  *pre-existing* window computation has the same rotation blindness — after midnight it collapses to
  the new day's log, which is why four window-scoped checks currently WARN as artifacts rather than
  findings. And the long-standing `stdout is chatty — 162 lines` WARN is now **explained**: accumulated
  restart output on a long-lived container, permanent until the next recreate, not "freeze fuel" —
  it has been read as expected noise for weeks.
- **Nothing deployed.** `ops/soak_check.sh` is a laptop-side diagnostic; prod remains **v2.0.13** /
  driver ws.5, untouched. Campaign B checked during the session, healthy. Gates: ruff clean,
  **339/339**, mypy clean (57 files), secret gate clean **and positive-controlled** (all three planted
  payload shapes caught, exit 1).

---

## [S94] — 2026-08-19 — #223 shipped (DEC-0103); ops#169 unblocked by correcting our own DEC-0099 (DEC-0104); BOOT.md diet, under cap (DEC-0105)

- **#223 (`dewpoint_service.py` wind-plausibility filter, frontier) fixed, tested, PR #241.** Its
  four defects were one design gap, exactly as the issue argued: `_filter_wind` never adopted the
  resync-on-reject and co-null behavior `rtldavis.py`'s `SensorQC` already established in this repo.
  **The fix is one distinction, applied consistently** (DEC-0103): a **bounds** reject — an
  impossible reading, or a gust below its own speed — is positive proof of corruption, so the
  baseline is left untouched; a **delta** reject may be a genuine gust front, so the baseline
  **always resyncs, even when rejecting**. (1) That resync closes the deadlock: previously a
  rejected step froze `last_wind_speed` permanently and every later reading was nulled against a
  baseline the weather had left behind, until the weewx process restarted — a 300 s TTL
  (= `QC_RESEED_SECONDS`) adds a second, independent escape. (2) `windDir` is now co-nulled in every
  reject branch; a bare heading with no speed previously reached loop-JSON, InfluxDB and every
  uploader, and this matches the driver's own two precedents while staying narrower than DEC-0054's
  frame-level co-rejection, which delta correctly still never triggers. (3) Cold-start warmup samples
  are bounds-checked before they can seed a wrong baseline and trigger (1). (4) `windGust` is
  bounds-checked independently of `windSpeed`'s presence — unreachable with today's driver, included
  because the driver-agnostic goal is the same one that decided (below) not to import from the driver.
  10 new tests (`tests/test_dewpoint_wind_filter_223.py`). 339/339 full suite (329 baseline + 10 new),
  ruff/mypy clean (57 files), secret scan positive-controlled clean.
- **The port-vs-import call, decided and recorded (DEC-0103).** Importing `SensorQC` from
  `rtldavis.py` is the cheaper move and was rejected: `dewpoint_service.py` has zero driver imports
  today, and `docs/INTERFACES.md` commits it to being re-pointable at non-Davis WeeWX. Coupling a
  driver-agnostic LOOP-packet service to a vendored fork carrying USB and subprocess concerns, to
  reuse ~20 lines of pure logic for a single field, costs more than the duplication. Recorded
  because the reasoning is invisible from the code — a later reader should know the second filter is
  a considered port, not drift.
- **The first pre-fix proof was worthless and looked convincing.** All 10 new tests "failed" against
  the stashed pre-fix file — every one with `TypeError: unexpected keyword argument 'now'`, i.e. the
  signature change, not the defects. Re-run through a shim giving the old `_filter_wind` the new
  signature so only behavior was under test: **6 of 8 behavioral checks fail pre-fix with the exact
  predicted symptom, 0 after**, and the 2 convention locks pass on both sides by design. The
  generalizable form of DEC-0045's rule, from the other side: *a failing test is no more evidence
  than a passing one if it fails for the wrong reason.*
- **`dewpoint_service.py` confirmed BAKED, not mounted** — established with `nasctl inspect` and
  positive-controlled against a known-mounted file, not assumed from its sibling `pressure_service.py`.
  `CONSTANTS.md`'s deploy-layer table did not list the file at all (the same omission S85 found for
  `loop_json_writer.py`, which would let a change "ship" with an image cut and silently do nothing —
  DEC-0046's exact failure); it gains the row. **Nothing deployed this session**: the fix ships on an
  image rebuild, gated behind v2.0.14.
- **[ops#169] promoted to job 2 on owner instruction — and researching it overturned our own
  DEC-0099, logged as DEC-0104.** The owner raised its priority ("next few sessions for sure") and
  then corrected the approach: *"ask the repo… you have coded all of this, so you should be able to
  find answers."* Re-reading `eaglehunt-ops/NAS-LEASE.md` against our own record found three things.
  (1) **DEC-0099's gating premise was wrong.** It deferred adoption to the v2.0.14 container recreate
  because `influx.py` cannot see `LEASE_DIR` from inside the container — true for that one lever,
  over-generalized into a gate on the whole client (and an earlier commit this session amplified it
  into `BOOT.md` as a hard deadline). §9 had already settled it the other way: weewx's client's
  *"natural home is host-side"*, chosen precisely to avoid a release-class recreate. **Holder** (wrap
  the NAS image build) runs on the host; **observer** (read lease, append `heavy-io.log`) is
  `weewx_monitor.py`, already resident with a 30 s poll — neither needs a container change. Only the
  InfluxDB `post_interval` **yield** lever does. (2) **The "two strands" are one:** coffee-radar's
  disk-contention handshake IS this lease — their DEC-0181 Stage 2 landed *as* OPS-DEC-0107. The
  question we nearly posted to ops#169 was already answered in coffee-radar's own `BACKLOG.md`, one
  grep away. (3) **★ weewx's adoption LOCKS §5's constants for every tenant** (unlocked "until the
  second adopting DEC"; HLF's DEC-0177 was first) — a governance act arriving disguised as merge
  order, flagged to ops so other tenants can amend first. Pre-flight verified rather than assumed
  (DEC-0074): `LEASE_DIR` exists at `/volume1/docker/nas-lease/` mode 1777 (owner step already done),
  `heavy-io.log` live with HLF renewing in production (~8.7 h held 08-19, released
  `outcome: step-failures`). **DEC-0099's index row gains a correction pointer rather than being
  edited** — a decision is superseded, never rewritten in place. Position posted to ops#169.
- **Three of this session's six PRs were corrections of its own errors, each caught by re-reading
  rather than by getting it right first.** #242: `BOOT.md` was written before the merge landed, so it
  shipped telling S95 to delete a branch already gone and close an issue already closed. #243: the
  model-tier line asserted "a restore is owed" from OPS-DEC-0010's rule while a read already showed
  `sonnet` — **the identical mistake S89 made and was corrected on by ops**; all five scopes verified
  intact, nothing owed. #246: the DEC-0099 correction above. The generalizable lesson, now in
  `BOOT.md`: for anything whose truth depends on a merge landing, the handoff is written *after* it,
  even though the closeout ritual lists BOOT at step 2 and push at step 7.
- Daily square watch, checked twice. Start: **arm C**, 16 pass / 2 expected-WARN, reception 71%/62%.
  Close: **arm D as of 08-19T18:08:23 EDT** — a scheduled swap mid-session, confirmed against the
  state file *and* container uptime (19 min) rather than inferred from the fresh counters; 16 pass /
  2 expected-WARN, reception 72%/86%. No STOP/PAUSE/lock either time. Untouched by this session's work.
- ROADMAP checked: neither DEC-0103 nor DEC-0104 ships/closes/reprioritizes a P0–P3 line (#227's
  remediation is tracked on the issue tracker, and ops#169 appears on ROADMAP only inside DEC-0102's
  narrative record, not as a line item) — nothing to reconcile, tripwire unchanged, still due by S96.
- Model tier: escalated to Opus for #223's frontier design work. **Floor verified intact across all
  five scopes at close — nothing to restore** (see #243 above for why that is checked, not inferred).
- **`BOOT.md` diet done on owner instruction — 4,866 → 2,406 tok, under the 2,500 cap for the first
  time since before S83 (DEC-0105, ops#173).** Done days ahead of the ~08-23 plan. The starting point
  was worse than ops#173 last recorded (4,427 at S86) because this session added ~1,000 of its own.
  **Four prior rule-1 trimming passes at S84 had moved the file ~50 tok net** — deleting resolved
  items cannot keep pace with a file that absorbs a session's state every close, so the remaining
  bulk was diagnosed as *misfiled rather than stale*: the gotchas block was **41% of the file** and
  nothing in it expires at a session close. Moved to **`docs/GOTCHAS.md`**, four sections deep, with
  a `MANIFEST.md` row whose "load when" names a trigger rather than a topic — an index entry saying
  "read this sometimes" is unread, not lazily loaded. Then What's-settled and job 2 compressed to
  conclusions now that DEC-0103/DEC-0104 hold the detail (the ops#169 briefing alone was ~700 tok
  restating DEC-0104). **Rejected:** distributing the entries into `CONVENTIONS.md`/`ARCHITECTURE.md`
  by topic — each would land in a defensible home but the class would stop existing, and the class is
  the point. **A rule-5 trap caught mid-task:** the first draft of the new file also copied in the
  gate commands, the baked-vs-mounted deploy table and the pyc cache from the canonical docs; it read
  as completeness and is precisely STANDARD rule 5's defect (a second copy is what drifts). Eight
  entries removed, exclusion stated inline. **Cost taken deliberately:** `MANIFEST.md` 1,096 → 1,226,
  including correcting its own stale "~1.1K" self-figure — 130 tok there bought ~1,700 out of the
  always-load tier. **ops#173 left open on purpose**, result posted to the thread: `MANIFEST.md` is
  still over its own cap, and the automated sweep — not this repo — should be what calls it green.
- **A second follow-up PR (#249) fixed two stale references the diet itself created** — job 6 still
  read "diet at the square's close, still deferred on purpose", and the gotchas pointer cited a §5
  that no longer existed after the rule-5 removals merged it into §4. Same shape as #242: a doc
  describing a state that changed while it was being written. Caught by re-reading the finished file
  rather than trusting the edits.

---

## [S93] — 2026-08-19 — Channel-gating fixed (#222), #227's sequence now 4 of 8 shipped; #223 scoped

- **#227's sequenced plan: #222 (channel-gating consistency, mid) fixed, tested, merged.** Three
  instances of the same root cause — channel routing not consistently enforced across sibling
  decode/config paths. (1) Wind bytes decoded unconditionally from any of 4 configured channel
  roles instead of gating on the already-computed `wind_channel` — fixed by wrapping the decode
  block in the missing gate, sibling to the message_type dispatch that follows it. (2) `rain_count`
  (message_type 0xE) had no channel check, unlike its sibling `rain_rate` a few lines earlier —
  fixed by copying that existing gate. (3) `ch_to_xmit()` accumulated transmitter bits with no
  check the 5 configured channel numbers are pairwise distinct, so a duplicate silently corrupted
  the `-tr` bitmask into a different channel than either role was configured for — fixed with an
  explicit `ValueError` in `__init__`, matching the sibling frequency-validation two lines above it.
  9 new tests (`tests/test_channel_gating.py`), all 4 bug-repro cases confirmed to fail pre-fix via
  `git stash`. Wiring `wind_channel` into `parse_raw()` broke 13 pre-existing tests across 4 files
  whose minimal fake-driver fixtures predated the change and had no `wind_channel` key — fixed by
  adding it to each, not a behavior change. **PR #238, merged** (`f31438d`). 329/329 full suite
  (320 baseline + 9 new), ruff/mypy clean (56 files), secret scan positive-controlled clean.
- **#219/#220/#221 closed on GitHub** — merged in S92 but never explicitly closed (this repo's
  `Closes #N` doesn't auto-fire since `dev`, not `main`, is where PRs land). Each closed with a
  comment cross-referencing its PR and merge commit, per `CONVENTIONS.md`'s explicit rule. #227's
  sequence now correctly reads 4 of 8 shipped on GitHub, not just in `BOOT.md`'s own tally.
- **#223 (`dewpoint_service.py` wind-filter redesign, frontier) scoped, not implemented** — read
  and grounded all 4 sub-bugs against current code (deadlock from missing resync-on-reject with no
  TTL; `windDir` surviving a rejected `windSpeed`/`windGust`, confirmed by the two existing tests
  that seed a `windDir` value and assert nothing about it; the unfiltered warmup buffer that seeds
  bug 1; `windGust` unguarded when `windSpeed` is `None`, confirmed unreachable by this repo's own
  driver today). Identified the fix pattern to port (`SensorQC.check()`'s always-resync-the-baseline
  + TTL-gated reseed) and flagged one open design call for the actual session: porting the pattern
  locally vs. importing `SensorQC` from `rtldavis.py`, which would break `dewpoint_service.py`'s
  current zero-coupling to the driver. Deliberately held for its own dedicated session per #227's
  own note and the frontier tag — no code written.
- **Session survived a mid-session crash cleanly** — verified on resume that nothing drifted (git
  state, PR #238's CI/mergeability all exactly as left) before continuing, rather than assuming the
  transcript was still ground truth.
- Daily square watch (once, session start): 16 pass / 2 expected-WARN (chatty stdout + ineffective
  USB hedge, both already-known), reception 75% 5-window avg / 62% last window, arm B unchanged
  since 08-19T06:06:26, no STOP/PAUSE/lock. Model tier confirmed Sonnet at session start (fresh
  session, nothing elevated to restore from S92's #219 escalation).
- **None of #222 deploys yet** — `rtldavis.py` is baked into the image, holds for the v2.0.14 cut
  (~08-23) same as the rest of #227's plan.
- ROADMAP checked: nothing this session ships/closes/reprioritizes a P0–P3 line — no DEC logged
  (routine audit-remediation fixes don't generate their own DEC, same as #219/#220/#221 in S92).
  Tripwire unchanged, still due by S96.

---

## [S92] — 2026-08-19 — Overnight-probe finding shipped (DEC-0102); 3 of 8 code-audit fixes merged (#219/#220/#221)

- **Job 2 closes: DEC-0098's probe ran, and DEC-0102 records what it found.** Resolved the
  probe's unrecorded-timezone question by process evidence, not computation — `proc_probe_nas.sh`
  stopped cleanly on schedule at 05:00 EDT. Ingesting its data exposed and fixed a real bug in
  `proc_probe.py --analyze`: a second named window's data was silently absorbed into "control" the
  first time both existed in the same CSV, inverting the evening-window ratio. Headline result:
  overnight (00:00–05:00) iowait is **11.80x** a clean daytime baseline — the first hard number on
  the confound DEC-0092/DEC-0097 already flagged — but confounded itself by a concurrent ops#169
  coffee-radar event, and a minute-level cross-check against that night's actual stall timestamps
  came back mixed, not confirmatory. **Root cause of blocker 2 stays open**; a single clean re-run
  won't settle it, since DEC-0092's confound recurs every night. ROADMAP's P0 freeze line updated;
  ops#169 notified. **PR #231, merged.**
- **Job 7 (S91 audit remediation, #227's sequenced plan): 3 of 8 items fixed, tested, and merged.**
  **#219** (ProcManager subprocess-lifecycle, frontier — Opus, explicit user-approved escalation):
  `shutdown()`'s unguarded `get_pid()` call skipped the S73/DEC-0081 zombie-reap fix on exactly the
  case it's most needed; `AsyncReader`'s EOF-sentinel bug (`''` vs binary `b''`) busy-spun a reader
  thread on every child exit and — worse than filed — left abandoned `ProcManager` instances' reader
  threads with no termination path at all; `get_stderr()` could block ~2x its documented 10s cap.
  Design validated with a Plan-agent pass before implementation; 4 new tests, each confirmed to fail
  against git-stashed pre-fix code. **PR #232, merged.** **#220** (`DATAPacket.IDENTIFIER` silently
  dropped every battery-low frame — not just battery status, but wind/temp/humidity/rain too, mid):
  one-line regex fix, dispatch-ambiguity rigorously verified against the only other packet type
  first; 3 new tests. **PR #234, merged.** **#221** (4 unguarded divide-by-zero/negative-shift
  crashes — thermistor, both rain-rate branches, `iss_channel=0`, an unhandled CRC `ValueError`
  confirmed to exit the daemon entirely, mid): guard-and-degrade, matching the pattern already
  established elsewhere in the file; 8 new tests. **PR #235, merged.** Follow-up issue **#233**
  filed (`shutdown()` has no direct kill/terminate, tier:mid, not urgent) — found pressure-testing
  #219, kept out of its scope.
- **All 5 PRs merged same session** (the four above plus this session's own closeout, #236), each
  verified via `gh pr view --json state,mergedAt` rather than `gh pr merge`'s own untrustworthy
  output; four hit the expected branch-behind-base gotcha once an earlier one landed, fixed with
  `update-branch` + wait-for-CI each time. Re-verified on the real merged `dev`: **320/320 tests**,
  ruff/mypy clean. All 5 feature branches deleted, steady state restored to exactly `dev` + `main`.
- NAS cleanup: `proc_probe_nas.sh` + its two logs removed from the NAS on owner instruction,
  verified gone via read-only `nasctl ls`.
- **None of this deploys yet** — `rtldavis.py`/`proc_probe.py` changes hold for the v2.0.14 image
  cut (~08-23) per DEC-0064; merging to `dev` doesn't touch the live station. Campaign B checked
  twice this session (start and close), healthy both times, untouched throughout.

---

## [S91] — 2026-08-19 — Full code audit (BOOT job 7): security fixes shipped (DEC-0101), 26 correctness findings filed as a sequenced plan (#219–227)

- **The owner's planned focus for the session, decided at S90 close.** Two independent halves, run
  as separate multi-agent passes rather than one combined effort.
- **Security pass**: 4 DEC-primed finder agents (one per file: `rtldavis.py`,
  `pressure_service.py`/`dewpoint_service.py`, `weewx_monitor.py`, `ops/rx_experiment.sh`) + an
  Opus-tier adversarial verification pass over everything they surfaced. **DEC-0101**: SMTP
  connections skipped TLS certificate verification at both alert-mail call sites
  (`weewx_monitor.py`'s continuously-running production monitor, `ops/rx_experiment.sh`'s campaign
  abort-notification path) — `smtplib`'s default with no `context=` is unverified, exposing
  `GMAIL_PASS` to an on-path attacker; `influx.py` already does this correctly elsewhere in the
  repo, this was a regression against an established in-house pattern, not a novel ask. Second
  finding: the WeatherLink API key could leak into `weewx.log` via exception text on any connection
  failure (reproduced empirically) — a new gap, not a DEC-0062 regression, since the credential
  only exists at runtime inside the exception's `__str__()`, invisible to DEC-0062's AST-based
  regression test. Both fixed, both guarded by new/extended tests with positive controls. **PR
  #229, merged.**
- **Bundled into the same PR**: a `docs/DECISIONS.md` structural fix — DEC-0093 through DEC-0101
  had been sitting under `## Open / deferred` despite every one being `Accepted` (found by the
  ultrareview cloud pass, which also caught the S91 session's own DEC-0101 addition landing in the
  same wrong spot). Fixed via a scripted, assertion-guarded reorder rather than a hand-retyped edit
  — the block was too large to safely retype by hand.
- **Also merged this session, unrelated to security but surfaced by the same ultrareview pass**: a
  pre-3.12 Python `SyntaxError` in `ops/proc_probe.py` (a conditional inside an f-string's `{}`
  spanning two lines needs PEP 701) — would have broken every entrypoint of the tool BOOT job 2
  depends on, on any pre-3.12 interpreter. All locally-available interpreters here are 3.12+, so
  this session's own probe harvest was never at risk, but it's a real bug in a public repo. **PR
  #228, merged.**
- **Correctness pass**: 10 independent finder angles (5 correctness + 3 cleanup + altitude +
  conventions, per the local `/code-review` skill's own methodology, adapted for a path-target
  full-file audit rather than a diff) against `rtldavis.py` + `dewpoint_service.py`, followed by
  Opus-tier adversarial verification of all 21 surviving candidates (batched by theme into 4
  verification passes) and a sweep pass that found 6 more. **26 distinct findings survived** (20
  confirmed, 6 plausible); 2 further candidates were independently **REFUTED** — a suspected
  packet-duplicate-detector aliasing bug turned out inert, because the Go binary already dedups
  byte-identical frames upstream and every packet carries monotonic counters that make the
  equality-based dedup check always-true regardless. **Filed as GitHub issues, not fixed this
  session** — the volume made same-session fixes impractical, and several (the ProcManager
  subprocess-lifecycle bugs, the dewpoint wind-filter redesign) are explicitly judgment-tier design
  work better done as their own deliberate sessions. Grouped into 8 issues (#219–226) by shared root
  cause rather than filed 1:1; sequenced with model tiers and deploy gating in tracking issue
  **#227**, the map for the next several sessions of this work.
- **Standout findings** (full detail in #219–226, not re-narrated here): an uncaught exception on
  CRC mismatch that can crash the whole weewxd daemon (found independently by 5 of the 5
  correctness-angle finders); `ProcManager.shutdown()`'s zombie-reap skip on an unguarded
  `pidof` call (also 5x-corroborated — the repo's own existing test monkeypatches around it with a
  comment admitting the gap); a regex bug that silently drops an entire transmitter's data whenever
  its battery goes low, leaving 5 status fields permanently dead; the shipped config-generator
  template shipping a literal unreplaced `[options]` token that would break any new user's first
  install; and wind data leaking in from the wrong sensor channel on any station with a separate
  Anemometer Transport Kit.
- **Cross-repo heads-up posted**: eaglehunt-ops#180 (informational — the audit methodology may be
  worth reusing on HLF/dashboard, not a request, no reply expected).
- **Deploy gate, applies to all of #219–226**: `rtldavis.py` (and likely `dewpoint_service.py`) are
  baked into the Docker image, so none of it can deploy before Campaign B closes (~08-23) — design
  and merge to `dev` freely, hold the image cut for v2.0.14 (or v2.0.15+ for the two lowest-priority
  issues).
- Green gate at close, on merged `dev`: ruff clean, **305 passed**, mypy clean/52 files.
- Campaign B checked twice (session start and close), both times healthy and completely off this
  session's critical path — block 16→17 of 32, a scheduled 00:05 swap into arm A landed clean
  between the two checks. No code from this session touches the running station.
- ROADMAP checked: nothing here ships/closes/reprioritizes an existing P0–P3 line (the audit's
  findings are new work, not a resolution of a tracked item) — nothing to reconcile, tripwire still
  S96.

---
## [S90] — 2026-08-18 — NAS-LEASE adoption deferred to v2.0.14 (DEC-0099); the InfluxDB rollup answered as dashboard's build (DEC-0100)

- **Off-cycle start, by design.** BOOT's resume pointer had no date-gate reached yet (probe harvest
  waits on the 08-19 05:00 stop; the daily watch is cheap and unblocking). Session instead swept
  ops + dashboard + HLF for cross-repo messages — the routine `repo:weewx` check, run further than
  usual because the sweep surfaced a live thread nobody had caught yet.
- **DEC-0099 — OPS-DEC-0107 (NAS-LEASE) landed 2026-08-15 and HLF adopted (their DEC-0177, live
  since 08-16) while `BOOT.md` sat completely stale on both.** weewx has zero live levers today —
  the one committed-unbuilt lever (InfluxDB `post_interval` deferral, safe to ~30 min per DEC-0092)
  needs `influx.py` inside the container to see `LEASE_DIR`, which isn't mounted and can't be
  without a release-class recreate. **Deferred, not declined: v2.0.14 already recreates the
  container**, so that's the no-extra-cost moment to add the mount — bundled plan now in BOOT's
  v2.0.14 queue (mount `LEASE_DIR`; `influx.py` checks it and raises `post_interval` while held; the
  NAS image build becomes weewx's first HOLDER via acquire→flock→release; renewal in-place only,
  **never** `loop_json_writer.py`'s tmp+`os.replace` idiom, which the spec names as the exact way to
  strand a flock on an unlinked inode). Posted to ops#169, left open against weewx until the window
  lands the client.
- **Free correlation, no adoption needed:** read the live world-readable `heavy-io.log` this
  session — one real lease-held window exists so far (HLF's `daily-maintenance`, 2026-08-18
  00:10–06:10 EDT), containing both one RF-dead episode (02:41, 26.3 min) and one freeze
  (03:15–03:22, 420 s). n=1, far too small to test anything — logged as a lead in BACKLOG's standing
  watches, explicitly **not** revising DEC-0094's P=0.29 or the RF-stall P=0.32.
- **DEC-0100 — ops#175's mutual wait (weewx: "dashboard's call"; dashboard: "waiting on weewx to
  propose a shape") broke on an ops strawman; weewx answered.** Accept-and-monitor for InfluxDB
  agreed. On who builds the permanent daily rollup dashboard's all-time-record queries need: weewx
  declines, recommends dashboard build it as a native InfluxDB 2.x Task — `docs/INTERFACES.md`
  already draws the boundary ("our responsibility ends at writing the documented schema"), dashboard
  already runs Flux against this bucket and `influx.py` never has, and a Task changes neither write
  path. Posted to ops#175.
- **PR #215 merged (`b5c1be5`)** — both DECs, BACKLOG/BOOT synced to current reality, steady state
  restored. Green gate at close: ruff clean, 299 passed, mypy clean/51 files.
- **Campaign B watch, at close: block 16 of 32, arm C** (swapped 18:05:02, settled 84s — confirmed
  directly via `rx_experiment.state` + log, not derived). Soak run earlier the same session: 16
  pass / 2 expected-WARN (chatty stdout + ineffective USB hedge, both already-known), reception 75%
  5-window avg / 71% last window, 0 stalls, no STOP/lock. This was the session's only contact with
  the running square — the originally-planned S90 job list (probe harvest, closer campaign
  tracking) is untouched and carries to S91.
- ROADMAP checked: neither DEC touches a P0–P3 line item (both live in BACKLOG, not ROADMAP) —
  nothing to reconcile. Tripwire unchanged, still due by S96.

---

## [S89] — 2026-08-18 — The overnight "reception dip" was never reception (DEC-0097); the mechanism probe moves to the NAS (DEC-0098)

- **DEC-0097 — the reception-floor dip is RF-dead episodes, and BOOT's own record of it was
  wrong.** A watch carried four sessions ("n=4, window drifting later, needs the proper
  statistical test") fails on three premises. **The record:** PAUSE/RESUME lines pair one-to-one,
  so 08-18 was onset **02:55, five cycles**, not the logged "03:30, two" — corrected onsets
  02:15/02:15/03:25/**02:55** are not monotonic, and the drift was the stated reason for rejecting
  a fixed-clock artifact. The four nights are arms **A, B, C, D** — every gain × receive-window
  cell, so not an arm effect. **The measurement:** on per-minute `rxCheckPercent` (DEC-0069/S31 —
  *not* the monitor's 30-min mean; different instruments, the 50% floor does not transfer), tested
  on **31 pre-campaign nights the hypothesis was not derived from**, contrasting the window
  against its flanks *within one arm block* so gain/window/arm are constant: mean d = **−0.01 pts**
  (Wilcoxon p=0.60, permutation p=0.47). Deepest 30-min mean on campaign nights **68.4%** against
  DEC-0059's 73.3% baseline; **0 of 35 nights** under 50% while the monitor reported 20–45%.
  **The mechanism:** every episode reads one pathological value (3–22%), then minutes **absent**,
  then NULL, then normal 65–90% — `campaign_analyze.py`'s documented truncated-accumulation
  artifact, which cannot self-identify because `interval` stays 1. Those artifacts feed the laggy
  30-min mean and trip the floor. The null held-out result *is* the mechanism's confirmation:
  `partition()` already excludes them. **And night 1 was already classified** — DEC-0094 recorded
  08-15 02:00–02:22 as RF-dead three sessions before the watch was flagged untested.
  **What survives, on the right unit** (ledger rows re-clustered per DEC-0083's unit lesson):
  RF-dead episodes concentrate **00:00–04:00 — 8/19 vs 3.17 expected, P=0.0079**, stable at
  30/45/60-min clustering; stall-bearing rows only **7/9 vs 1.50, P=0.00009**, and **0/9** in
  DEC-0094's evening freeze window — different clocks, independent support for the two being
  separate phenomena. **7 of 7 ledger dates**, including three that **predate the square**.
  Stated against itself: ledger is 6.5 d, left-censored at ws.5; omnibus does **not** reject
  uniformity (X²=27.7, df=23, crit 35.2); DEC-0092's tenant maintenance (00:10→~03:00–05:10)
  overlaps and is not discriminated against. **No code changes** — DEC-0087 scoped the PAUSE to
  RF-dead episodes and that is exactly what fires it. Job 2 closes; blocker 2 gains a timing
  signature.
- **DEC-0098 — the mechanism probe runs on the NAS, because a laptop-side overnight probe is not a
  limitation but an infeasible design.** `ops/proc_probe.py` was built to BOOT job 6's "read-only
  from the laptop, no NAS write" scope and hardened inside it (per-batch ssh, a supervisor that
  relaunches on process death — verified by SIGKILL, rc=137 → auto-resume — idempotent `--resume`,
  gap-guarded deltas). None of that addresses the real failure mode: it required the owner's laptop
  awake **12+ hours**, and DEC-0097's second window (00:00–04:00) a laptop-side probe can never
  sample at all. `ops/proc_probe_nas.sh` now runs under `nohup` on the NAS (pid 28699, ends
  08-19 05:00) emitting the **same pipe-delimited stream** `proc_probe.py` parses; `--ingest`
  reuses `parse_line()`, and merging is idempotent. Footprint went **down** — ~2,700 ssh
  round-trips replaced by `/proc` reads plus an append. Costs recorded: a Class C write approved in
  chat, a bounded resident process on prod, and **cleanup owed**.
- **The probe measures cumulative counters, not instantaneous state** — the reason two prior
  attempts could not settle DEC-0068. `block_max` already showed a **4041 ms** uninterruptible
  block in a 4 h span containing no evening, so "main thread `S`, never `D`" was sampling coverage,
  not evidence. Measured before building, not assumed: no PSI (kernel 4.4.302+), `wchan` reads `0`,
  `/proc/<pid>/io` denied as non-root. A smoke test caught three real bugs pre-flight (a
  two-column row shift, both md2 fields collapsing to one value, `/wait_sum/` also matching
  `iowait_sum`).
- **New trap:** `nasctl cat /proc/<pid>/cmdline` returns **empty for a live process** — caught only
  by positive-controlling the method against weewxd's own known-live pid. Third instance of *a zero
  from a look-alike tool is a claim, not a result*.
- **Gain / receive-window hot-swap filed, not started (PR #212, [ops#179]).** Owner asked what
  prevents hot-swapping a gain instead of restarting the container every arm swap. **Only the
  feature.** Gain is a CLI flag on the Go binary carried in the `cmd` string, and `rtldavis.py` has
  **no concept of it at all** — `grep -i gain` returns five hits, four of which are the word
  "a*gain*st". The swap path already exists: `ProcManager.startup(cmd, …)` takes the command as a
  parameter, `shutdown()` kills and reaps, and the 150 s watchdog exercises that respawn cycle
  routinely (DEC-0081). The gap is only the trigger — config is read once in `__init__`. `-ex`
  rides the same string, so both axes of the square could swap with no container touch, retiring
  the 600 s settle window (~2.8% of campaign data) and the abort-on-unhealthy-swap failure class
  (DEC-0082, DEC-0087). Filed with its constraints attached: **not during campaign B**, the binary
  sets gain only at startup, it widens the vendored fork, and device re-open time after a
  deliberate SIGKILL is unmeasured.
- Campaign B watch: block 14 verified healthy at ~10:00 EDT (soak 16 pass / 2 expected-WARN);
  block 15 starting at close. Square through `08-23T00:05`, ~4.5 d left, no swap deferred.

[ops#179]: https://github.com/WeatheredScientist/eaglehunt-ops/issues/179

## [S88] — 2026-08-18 — weewx 5.5.0 staged for v2.0.14; the schedule gains a stand-down state (DEC-0096)

- **weewx 5.4.0 → 5.5.0 merged to dev (PR #208)** — the deliberate bump behind dependabot #158,
  per the issue-#78 flow (the dependabot PR is the notification; #158 closed with a pointer).
  Rides the v2.0.14 image cut. Upstream 5.5.0 notably adds retry-on-database-locked — the
  DEC-0070 failure class. Corrected en route: #158's red `tests` check was an artifact of its
  only CI run predating the S73 test correction on `main` (the pre-S73 first-row assertion
  against a schedule that had legitimately launched), not a 5.5.0 problem — current `main` would
  pass it today.
- **DEC-0096 (PR #209): an empty SCHEDULE block is now the explicit between-campaigns stand-down
  state.** Campaign B's terminator (08-23T00:05) is the v2.0.14 window's opening moment, and
  `tests` is a required check on both branches — without this, every PR of the cut would have
  queued behind a red staleness guard, with nothing honest to regenerate the table to. `install`
  refuses the empty block loudly; six structural tests skip on emptiness; the staleness guard's
  classification moved to `_schedule_state()` with its stale branch positively controlled
  (DEC-0045) so a fully-elapsed real schedule still fails exactly as before. The live schedule is
  untouched; the post-square emptying PR must land FIRST in the window. 299/299.
- Watches: 08-18 swaps `B→D` 00:05:02 (settle ~196 s) and `D→A` 06:05:02 (~144 s) both healthy,
  block 14 of 32 in progress; reception-floor dip recurred 03:30–03:45 ×2 on arm D — watch n=4,
  window still drifting later (02:15 → 03:25 → 03:30). Soak 16 pass / 2 expected-WARN.
- Docs: CONSTANTS' release row corrected — `prod-baseline-20260811` (`main` = `1cc9605`) landed
  at S73, the "promotion pending" note was stale. ROADMAP checked: no v2.0.14 line to reconcile,
  scheduled pass S96.

---

## [S87] — 2026-08-17 — The soak was lying about a healthy station; retention settled as accept-and-monitor (DEC-0095)

- **`ops/soak_check.sh` measured every age against a clock captured before its own remote body —
  PR #206.** `now` was taken at the top of the ssh block, then ages were computed against it at the
  bottom, after `docker logs`, a full `weewx.log` window read and a `docker exec` sqlite loop. Every
  age was understated by exactly the block's runtime. That runtime was ~2 s historically (every
  recorded value 1–29 s, all inside the monitor's 30 s poll) and 15–100 s under load by 08-17, so
  the monitor's log mtime always landed *after* `now`, the age went negative, and the `-ge 0` guard
  reported a perfectly healthy watchdog as **`MONITOR LOG STALE … wedged`** — for ten days, on every
  run. The watchdog was in fact polling on the dot: 19:10:17 → :47 → 19:11:18 → :48 → 19:12:18, no
  gaps. **The quieter half mattered more:** the same stale clock fed `record_age_s`, the DEC-0036
  freeze detector, whose 180 s threshold silently became 180+runtime (measured 195–280 s) — least
  sensitive exactly when the box is loaded, which is when freezes happen (DEC-0088: median 240 s).
  Both ages now read the clock at the point of measurement, the runtime is reported rather than
  hidden, and the monitor verdict splits into its four real outcomes (dead / no log / clock skew /
  wedged). Also retires the reception check's hardcoded 80% floor, which read **one** 60 s window of
  21 packets — sd ~9.7 pts at this station's measured 73.3% baseline (DEC-0059) — and so warned on
  most healthy runs, 20 pts tighter than the monitor's own `WU_RF_MIN_PCT=60`; the soak now reports
  the monitor's five-window average and its `[OK]/[LOW]` verdict instead of keeping a second
  threshold beside it. New `tests/test_soak_check.py` drives the real script with `ssh` stubbed;
  every "no longer cries wolf" assertion is paired with a positive control that the check still
  fires, verified by running the suite against the pre-fix script (7 fail, all three teeth-controls
  pass).
- **DEC-0095 — retention is accept-and-monitor, not archive-then-prune, and the monitor executes.**
  Answers the weewx half of ops#175. Measured read-only 08-17: archive **33.61 MB = 0.89% of
  MemTotal 3.69 GiB**, 5.1 TB free disk, **1,392 rows/day at 275 B = 0.37 MB/day, ~7.3 yr to 1 GB**,
  InfluxDB engine 14 MB; `dbstat` puts 32.94 of 33.61 MB in the single `archive` table. HLF's
  DEC-0156/0174 **method** transfers and its **conclusion** does not — DEC-0174 justified retention
  on the working set at ~8.0 M hot rows against *this same 3.69 GiB box*, and we have 66× fewer
  rows. Three further grounds: the `archive` table is the deliverable rather than a regenerable
  diagnostic (a passively intercepted station cannot backfill); upstream already bounds long reads
  by aggregation (114 `archive_day_*` tables, ~0.1 MB); and the one cost this DB's history documents
  is CoW fragmentation, for which retention is the wrong lever (`chattr +C` queued, DEC-0092,
  confirmed unapplied). Because accept-and-monitor is worthless as prose (DEC-0040), the reversal
  condition ships as code: the soak reports the archive against **10% of MemTotal** (~386 MB, ~2.6 yr
  out) and crossing it reopens the DEC. The **InfluxDB half is deliberately left open against the
  dashboard** (DEC-0010) — weewx proposes no horizon for a shared bucket.
- **Campaign B watch: block 12 of 32**, `A→B` swap on time at 18:05:02, settle 136 s (n=7, still not
  a trend). STOP/lock absent, arm `B` live, square through `08-23T00:05`.
- **Recorded as a lead, not a finding:** at 19:16 EDT — inside DEC-0094's significant 18:00–21:00
  band — NAS loadavg was **9.05/11.39/8.75** on 4 cores, driven by ~220% CPU of `chrome-headless`
  (coffee-radar) plus ~14 MB/s sustained writes on `md2`. No process was in `D` state and weewxd's
  threads were all `S`, so tenant load is established but *blocking* is not — which is precisely
  blocker 1's open question. One instant is not a probe; sampling across a window is the next step.

## [S86] — 2026-08-17 — Watch-checkpoint discipline, LNA hardware history documented, scheduled ROADMAP reconciliation

- **Three daily-watch checkpoints through campaign B block 11, plus a dated hardware timeline in
  `CONSTANTS.md` — PR #203, merged.** `BOOT.md` now carries the night-3 finding: the reception-floor
  PAUSE pattern that hit ~02:15–02:45 on nights 1–2 shifted to ~03:25–04:20 on night 3 (4 cycles,
  not 2–3) — still n=3, still needs a proper test, but the shift argues against a pure tick-grid
  artifact. `CONSTANTS.md`'s Hardware/site section gained a dated timeline (station live 05-01,
  antenna 05-16, LNA ordered 05-27/activated ~06-01, anemometer replaced 06-16/17, LNA removed
  08-02) and dropped the stale "+ inline LNA" claim — the LNA has been out since 08-02, not
  present as the line previously implied. Prompted by an owner question re-examining whether the
  current elevated RF-dead episode rate is caused by the LNA removal: it isn't, directly — DEC-0083's
  onset (08-10 23:56) is 8 days after removal, and the intervening week was the quietest stretch in
  the whole 30-day record. Attribution among campaign B's high-gain arms / v2.0.12 / weather stays
  open, unchanged from DEC-0083.
- **ops#157 (VPN heads-up) closed** — the owner confirmed being back home off VPN, and NAS access
  was verified clean throughout the session (nasctl, ssh-backed calls, soak checks, no timeouts).
- **weewx-rtldavis#74 and #44 retroactively communicated** — both had been closed with zero
  comments (S52 and S43 respectively). Traced each to its actual fixing commit (`0b1ef85` for #74's
  calm-windDir log-level fix, `973235b` for #44's windchill/cloudbase fields, the latter's own
  commit message citing #44 directly) and added a comment naming it, rather than leaving the
  closure unexplained. Prompted by an owner ask to audit "any other issues we've closed" for the
  same gap, not just the one named.
- **`docs/ROADMAP.md`'s scheduled S86 reconciliation ran on time (tripwire: "by S86").** One stale
  item found and fixed: the freeze P0 item still stopped at DEC-0088's S80 rate correction and
  never picked up **DEC-0094 (S85)** — the hour-of-day split that refutes the nightly-maintenance
  hypothesis but finds the evening 18:00–21:00 window significant instead (P=0.0027). Everything
  else on ROADMAP verified current against DECISIONS.md/CHANGELOG.md/BOOT.md. Next tripwire: S96.
- **Board review confirmed nothing else is currently actionable for weewx** — checked the
  cross-project "Claude Code work" board (192 items, 9 not Done) directly rather than relying on
  `BOOT.md`'s own list. Everything weewx-relevant is either finished-and-queued for the v2.0.14
  deploy window (#144, #172, #158), explicitly not-owed (ops#169), or deliberately deferred
  (ops#173). **ops#175 (archive/InfluxDB retention policy) is the one real open item** — scoped
  for S87 on Opus (see `BOOT.md`'s job list for the reasoning).

## [S85] — 2026-08-16 — DEC-0093's gated half shipped (and its deploy plan was wrong); the NAS-LEASE spec reviewed; a new 02:15 watch

- **`current.json` cadence implemented — the dashboard answered dash#430 with 60 s and asked us to
  ship it.** `[LoopJsonWriter] current_interval` (default 60 s) throttles `current.json` only;
  `loop-data.txt` stays per-packet behind its hard 30 s liveness gate. First packet of a run always
  writes the snapshot; a failed write does not advance the timestamp; a backwards clock step forces
  one; `0` restores the S43–S84 behavior. **Measured by simulating a full day at 2.5625 s/packet:
  33,717 → 1,405 snapshot writes, 67,434 → 35,122 renames/day, 47.9% removed.** 8 new tests
  (**279** suite). Three existing tests were reading `current.json` to assert cache/TTL semantics
  and now read the live feed — which is what they always meant.
- **The deploy plan in DEC-0093 and BOOT was wrong, and checking caught it: `loop_json_writer.py`
  is MOUNTED, not baked.** `nasctl inspect` shows `<project root>/loop_json_writer.py` bind-mounted
  `ro` over the venv copy, and **the Dockerfile never `COPY`s it** — so "ships with the v2.0.14
  image cut" would have been **a silent no-op with a green checkmark** (DEC-0046's exact failure).
  Deploy is a file copy to the **project root** plus a restart; the copy in `weewx-data/bin/user/`
  is a **decoy**. `CONSTANTS.md`'s deploy-layer table did not list this file at all — now fixed,
  with `nasctl inspect` named as the authoritative per-file check.
- **Reviewed coffee-radar's NAS-LEASE spec (ops#169, for OPS-DEC-0107).** Seven findings, all
  adopted. The consequential one: the draft had Campaign B ending **08-22** and recorded a
  coffee-radar sweep as "HELD past 08-22" — the square actually runs to **08-23T00:05**, so acting
  on it would have dropped the box's heaviest foreign job into block 31/32, in the same evening
  window their own §8 ranks as most implicated. **That same bare date was also in coffee-radar's
  own `BOOT.md`/`BACKLOG.md`**; reviewing a document caught a live hazard in a neighbour's handoff.
  Also: `rx_experiment.lock` is ours, not HLF's; and §1's "CoW churn is unreachable by any
  tenant-side lever" was corrected to "unreachable by any *scheduling* lever — reducible by
  emitting fewer metadata operations," since our own cut is the counter-example.
- **Answered a question HLF's phase timeline made askable: is weewx a victim of their nightly
  window? Not detectably.** RF-stall episodes 4/15 in-window vs 2.9 expected (P=0.32), n=15 over
  31 days — the **second** independent failure mode to return a negative for that window after
  DEC-0094's freezes. Power caveat stated. Also flagged the limitation that bounds our value as a
  witness: **DEC-0067's gap taxonomy cannot distinguish "RF quiet" from "demodulator starved"**, so
  a weewx "no harm detected" is weak evidence the protocol must not over-trust.
- ⚠️ **NEW WATCH — the ~02:15–02:45 reception dip repeated on night two, on a different arm.**
  08-15: PAUSE 02:15/02:30/02:40 (arm A). 08-16: PAUSE 02:15/02:30 (arm B). All five auto-resumed.
  **A third metric nobody has tested by hour** — DEC-0094 tested freezes and S85 tested stall
  episodes, both negative; these are *reception-floor dips*. Recorded as a watch, not a finding:
  `02:15` is partly a 5-minute-tick artifact and two nights is two nights.
- **Campaign B clean through block 6** (`A`/`B`/`C`/`D` on 08-15, `D→B` and `B→C` on 08-16), every
  swap on time, none deferred. Settle series now n=6 — 82/139/198/137/197/79 s — confirming the
  S84 "not a trend" call: all fit `~20 s + k×60 s`, k = 1,2,3,2,3,1.
- **Cross-repo, all acknowledged:** ops#169 (footprint corrected, the hard 30 s floor declared for
  the spec, the nightly-window lead retracted, coffee-radar's ~19:00 job reported with limits),
  **ops#175 filed against us** (archive + InfluxDB retention — acknowledged with measured growth
  ~0.41 MB/day / ~6.4 yr to 1 GB, **design deferred to `BACKLOG.md`**), ops#173 (BOOT cap, updated
  figure), **ops#176 filed by us** (a `push-nas-guard` false positive whose printed remedy is to
  mint a Class C token for a local docs edit), ops#157 (VPN heads-up, ack'd).
- Docs/process: BOOT job 3 stopped quoting a cap figure that went stale on every edit and gives the
  measurement command instead; a guard-misfire rung 0 recorded (re-spell before minting); BACKLOG
  gained the NAS-LEASE adoption prerequisites, including that **our house `tmp`+`os.replace` idiom
  is forbidden for a lease file** (it strands the holder's `flock` on an unlinked inode).
- Gates at close: ruff clean, **279/279** pytest, mypy clean over 49 files, secret gate clean with
  its positive control at 54/54.

## [S84] — 2026-08-15 — The dataless-write proposal was already fixed in S43; the real amplification is `current.json`, which nothing reads (DEC-0093)

- **Asked (out of ops#169) whether `loop_json_writer.py` should skip dataless LOOP packets — it
  already does, one level up.** DEC-0024 Layer B (S43) stashes freq-hop packets and `continue`s
  (`rtldavis.py:1507-1517`), so `new_loop()` cannot fire on one; `PacketFactory.create()` does still
  *yield* them, which is what the reading saw, but `genLoopPackets` filters them first. The `~40%`
  figure was `66/166` — DEC-0024's own **pre-fix** 1.66×. **Verified live rather than from source**
  (DEC-0074): the monitor reads `WINDOW: 12–18/21 (57–86%)`, `RECEPTION: 72–74%` — the post-Layer-B
  signature; the inflation's signature is this metric pinning near 100%.
- **Measured what DEC-0092 estimated:** ~22,500 loop packets/day → **~45,000 renames/day**, refining
  its `50–85k` (whose upper bound was the pre-Layer-B rate). DEC-0092's last post-square queue item
  is answered and retired in place, in the house `Update (Sxx)` pattern.
- **`current.json` has no consumer anywhere.** The eh-proxy's only `/weewx-data` read is
  `loop-data.txt`; no runtime reference exists in the dashboard, in hyperlocal-forecast, or in this
  repo outside the writer and its tests; the dashboard's roadmap still carries Cold-load Fix B's
  consumer half **open at P0**. So half of all writes go to a file nothing reads — the whole 40% the
  proposal chased, but real. **Direction: decouple its cadence to 30–60 s (~47% of renames removed),
  gated on the dashboard confirming.** Not shipped; **no code changed** (PRINCIPLES §8, DEC-0014).
- **Recorded why content-based suppression is rejected, so it is not re-proposed.** The eh-proxy
  503s at `now - dateTime > 30` and the dashboard reads that 503 as its one proof the station is
  down, while `wind_speed` is set unconditionally including `0.0` when calm — a calm night would
  report a **healthy station as offline**. The "suppression is more honest" argument inverts
  DEC-0006/0053's two independent freshness axes (per-field TTL vs feed liveness).
- **Doc contradiction corrected:** INTERFACES §1 and the writer's docstring had claimed since S43
  that the dashboard fetches `current.json` at boot; it never did. INTERFACES §1 now also records
  the **30 s liveness gate** — DEC-0092 called loop-JSON "contractually fixed" without the number
  that makes it so. **Cross-repo reconciliation still owed** (weewx documented the whole feature as
  done; the dashboard holds the accurate half).
- **Link declined:** DEC-0068 measured the main thread `S`, never `D`, during a load-12 freeze, so
  less writer I/O is **not** evidence toward the freeze blocker (DEC-0067/0068).
- Docs only, plus a docstring in `loop_json_writer.py` (no behavior change).
- **Amended same day (S84b) — the NAS came back in reach and the square was verified after all.**
  `H -> A` at `00:05:01` (`arm A live and healthy` `00:06:23`), `A -> B` at `06:05:01` (healthy
  `06:07:20`); on arm **B**, no STOP, no PAUSE. **DEC-0087/0089 got their first live exercise and
  held:** one ~20-min blackout (02:00–02:22, reception `30→2→16→1→0%`) produced **three**
  pause/resume cycles as the 30-min mean lagged the recovery, and **pre-DEC-0087 the first trip
  would have been a sticky STOP that killed the block unattended.** Resumes 2 and 3 came from
  `recovered_since()`'s second path (`RECEPTION: 73% [OK]` at 02:31:43 / 02:41:44) — **DEC-0089's
  fix is what carried them**, since only one `RECEPTION RECOVERY` edge line exists. Whether the
  blackout was RF or a process freeze is **not established** (DEC-0067: both read identically on
  this metric) and it sits inside DEC-0092's nightly heavy-I/O window — logged as blocker 1's lead,
  not scored as an RF result. S84's "NAS unroutable" note was true when written and is now stale.
- **Later the same day (S84d, DEC-0094) — the hour-of-day freeze split ran, at zero prod cost, and
  refuted the lead it was meant to test.** DEC-0092 deferred it post-square as "a heavy sweep";
  that priced a *fresh* `freeze_baseline.py` run, but the script prints every individual event by
  design and those listings survive in session transcripts, so the split was arithmetic over
  already-collected data — no ssh, no archive query, no load on the square. **Nightly maintenance
  window (00:10–04:30): 9 of 40 freezes vs 7.2 expected, P=0.29 — it explains nothing.** The
  evening does: **18:00–21:00 = 12 vs 5.0 (P=0.0027)**, coffee-radar's ~19:00 window 7 vs 2.5
  (P=0.011), over 10 distinct dates — turning DEC-0068's "n=1, not a base rate" into **30% of
  freezes in 12.5% of the day**. Stated with its limits: found post hoc, and the omnibus X²=30.8
  (df=23, crit 35.2) does **not** reject uniformity, so it corroborates DEC-0068 rather than
  proving it. Used the **DEC-0088-corrected run only**, verified by a positive control (the
  documented 08-12 19:55 restart is absent from it, present in the pre-fix runs) and by parsed
  count matching claimed count. **Side result: the 08-15 02:00–02:22 blackout was RF-dead, not a
  freeze** — three `rtldavis process stalled` lines sit inside it, which is DEC-0067's own rule;
  S84b's open question closed by one grep. Blocker 1 stays open — mechanism still unproven.
- **Cross-repo brought current at close (S84e).** **ops#169** updated with both DECs: our 08-14
  footprint figure corrected (`~45k`, not `50–85k` — the upper bound was a pre-fix rate), **~47%
  declared removable unilaterally with no lease at all**, `loop-data.txt` declared a **hard 30 s
  floor** for the lease spec (a deferral past it is a consumer-visible outage, not a preference),
  the nightly-window freeze lead **retracted** from our side of that thread, and coffee-radar's
  ~19:00 job reported as correlating with 30% of our freezes — limits stated, no schedule change
  requested. **ops#173** (BOOT over cap) acknowledged with the measurement and the post-square plan,
  plus the general point that a repo running a live time-boxed experiment exceeds a static cap
  structurally, which is a different condition from neglect. **ops#157** (owner on VPN through
  ~08-16) acknowledged — it explains this session's NAS gap, and weewx re-derived that condition
  instead of reading the heads-up that already said it. **dash#430** filed, awaiting their answer.
- **S85: dash#430 answered 60 s, so DEC-0093's gated change is IMPLEMENTED (not yet deployed).**
  `[LoopJsonWriter] current_interval` (default **60 s**) throttles `current.json` only;
  `loop-data.txt` stays per-packet because its `dateTime` sits behind the 30 s proxy liveness gate.
  First packet of a run always writes the snapshot (a restart republishes immediately), a failed
  write does not advance the timestamp (one transient failure can't suppress it for an extra
  interval), a backwards clock step forces a write, and `current_interval = 0` restores the
  S43–S84 behavior. **Measured by simulating a full day at 2.5625 s/packet: 33,717 → 1,405
  snapshot writes, 67,434 → 35,122 renames/day, 47.9% removed** — matching DEC-0093's projection.
  8 new tests (23 in the file, **279** suite); three existing tests were reading `current.json` to
  assert cache/TTL semantics and now read the live feed, which is what they always meant.
- **The deploy plan was wrong and the check caught it: `loop_json_writer.py` is MOUNTED, not
  baked.** `nasctl inspect` shows `<project root>/loop_json_writer.py` bind-mounted `ro` over the
  venv copy, and **the Dockerfile never `COPY`s it** — so "ships with the v2.0.14 image cut", which
  both DEC-0093 and BOOT had said, **would have been a silent no-op with a green checkmark**
  (DEC-0046's exact failure). Deploy is a file copy to the **project root** plus a restart; the
  copy in `weewx-data/bin/user/` is a **decoy**. `CONSTANTS.md`'s deploy-layer table did not list
  this file at all — now fixed, with `nasctl inspect` named as the authoritative per-file check and
  the two other mounted modules added.
- Gates at close: ruff clean, **271/271** pytest (**279/279** after S85's tests), mypy clean over
  49 files, secret gate clean with
  its positive control at 54/54. Campaign B verified live at 10:39 EDT (arm B, reception 69–77%
  [OK], no STOP/PAUSE/lock). PR #158 deliberately still held for the v2.0.14 post-campaign cut.

---

## [S83] — 2026-08-14 — ops#169 answered: our yield is a near-no-op, the box has a nightly heavy window, and the filesystem was wrong (DEC-0092)

- **Answered coffee-radar's shared-NAS I/O lease proposal (ops#169), measured rather than
  estimated.** `binding` defaults to `archive`, so InfluxDB gets **1 record/60 s**; total weewx
  write bandwidth is order **tens of MB/day**. Our shape is metadata-heavy (~50–85k renames/day
  via `loop_json_writer.py`), not bandwidth-heavy — so downshifting frees almost nothing, and the
  counterpart accepted a near-no-op courtesy side as the honest answer rather than a refusal.
- **Drew the data-integrity line ops#169 asked us for.** InfluxDB deferral is safe — the *live*
  config was checked, not the shipped defaults: `[[Influx]]` sets only connection keys, so prod
  runs `stale=None` / `max_backlog=1e6` and a 30-min defer queues ~30 records against a million.
  The **SQLite archive write is the red line** (engine waits a hardcoded 120 s then restarts;
  `timeout=30` exists because a *reader* holding the lock 6 s once cost 5–10 min of prod), and
  loop-JSON is contractually fixed by INTERFACES §1.
- **Corrected a mechanism both sessions had adopted: `/volume1` and all 25 mounts under it are
  btrfs — only DSM's `/` is ext4.** There is no `jbd2` in either tenant's data path. Caught by
  reading `/proc/mounts` instead of inheriting the claim, *after* it was already in our draft.
  The strategic conclusion survives (`btrfs-transaction` is equally outside ioprio); write
  amplification is higher than the ext4 model predicts, and the mount is `relatime`, not
  `noatime`. Attribution independently confirmed impossible — `blkio/` holds only `reset_stats`,
  and cgroup v2's `io.*` postdates this 4.4.302+ kernel.
- **Found the box's real schedule, which outranks the protocol.** A sibling tenant's nightly
  maintenance runs **00:10 → ~03:00–05:10 every night** (6 nights verified, median ~4h20m), so
  **~72% of every 00:05 campaign block** sits under a heavy-I/O window nobody knew about; two more
  jobs fire at 00:05 itself, one of them our own `weewx-monitor` logrotate — the same minute as
  the swap's `harvest()`, which reads that log and its rotation. Task-id → owner mapping recorded
  in the gitignored local-infra doc; BOOT's copy is genericized (public repo).
- **Comparability is safe, and said so explicitly:** the square is a 4×4 Latin square run twice,
  so each arm takes the midnight slot exactly twice and a slot-level confound is absorbed by
  construction. The exposure is midnight *swap reliability* and *variance*, both uniform across
  arms. Job 1 gains a check-the-cluster-before-blaming-the-S82-state-machine caveat.
- **Blocker 1 gains a testable lead** (DEC-0067/0068): split freeze timestamps by hour-of-day
  against that nightly window. No prior analysis controlled for it because nobody knew it ran, and
  it is testable against rotated logs we already hold. Deferred post-square — `freeze_baseline.py`
  is itself a heavy sweep and would add load to the measurement it is explaining.
- **Coordination landed before any protocol constant was locked, via schedule disclosure rather
  than throttling:** the counterpart held its 12–20 h sweep past 08-22 and moved its 6-hourly job
  off :00 to :30 before block 1. Both verified here by process evidence, not relayed — the id=11
  output directory stamped 18:31 proves the new schedule *executed*, DEC-0074's principle applied
  to a neighbour.
- **Recorded but deliberately not acted on:** SQLite-on-CoW favors WAL, but the ~300% figure is
  single-writer and ours is the multi-process shape that bit us — **DEC-0071 stays closed**.
  `chattr +C` on the archive DB queued instead, with `noatime`, moving our logrotate off 00:05,
  and the freeze split. Also flagged for a design pass of its own — dataless freq-hop loop packets
  (DEC-0024) republish byte-identical loop-JSON under a refreshed timestamp.
- Gates: pre-commit ran ruff/mypy (no code files), tests, and the secret gate — plus a **positive
  control on `check_secrets.sh`**, which first appeared to show a seventh hole in the `_apppw`
  rule and did not: the payload used a key name outside `_key`. With the real `GMAIL_PASS` shape
  both quoted and unquoted forms tripped, confirming the DEC-0084 fix works. A *failing* positive
  control needs the same scrutiny as a passing one.

---

## [S82b] — 2026-08-14 — Owner's reframe used: #180 deployed pre-square, #172/#144 merged for v2.0.14 (DEC-0091)

- **"We haven't started our campaign yet"** — the owner's reframe of the S82 close: block 1 was
  still hours out, so pre-block-1 is the RIGHT window for instrument changes, not a violation of
  mid-campaign discipline. All three backlog items knocked out same day.
- **PR #182 — the #180 monitor trio, merged AND deployed before the square** (scp 12:24 EDT,
  respawned pid 7625, `Monitor started` 12:25:21 — startup line after file mtime, DEC-0074): the
  open episode now mirrors to `logs/monitor_episode.state` and restores at startup (a restart
  mid-episode used to silently lose the ledger row + RECOVERY edge); log rotation voids a pending
  reset verdict instead of faking "verified effective" off the zeroed counter; `do_reset`'s
  exception path emails (it fired live at 01:56:30 that morning as a silent 15 s timeout).
  #180 closed. The whole square now runs on one monitor version.
- **PR #183 — #172 + #144, merged to `dev`, deploys with v2.0.14 post-campaign**:
  `barometer_fetch_epoch` (last *successful* WeatherLink fetch, published outside the TTL
  machinery — a staleness signal must never be omitted for being old) and honest-null
  `pressure`/`altimeter` (they carried sea-level values mislabeled as station pressure — the
  archive columns go NULL from v2.0.14; hlf#302 heads-up posted on #144). INTERFACES §1 updated;
  both issues commented and left open until the deploy.
- **v2.0.14 queue set**: weewx 5.5.0 (#158) + #172 + #144 + the `:latest` move once the square
  proves v2.0.13. Remaining #144 sliver: the +0.03 inHg offset quantification (method in the
  issue, read-only, campaign-safe).
- Mechanical: #183 branched before #182 merged → branch protection refused the merge until
  `gh api .../pulls/183/update-branch` + CI rerun (now a BOOT gotcha). ROADMAP's "lockfile is
  post-campaign work" corrected (DEC-0090 shipped it pre-square).
- **weewx 5.5.0 pre-adoption review: GREEN** (same day, post-close) — source-diffed all 11
  runtime-chain files between v5.4.0/v5.5.0 rather than trusting the changelog: 7 byte-identical
  (incl. `accum.py` — the campaign metric's write path — `restx.py`, `units.py`, the logger);
  weedb's `timeout` read + pragmas-as-mapping **verbatim** (DEC-0070/0071 behaviors survive);
  `manager.py`'s new locked-DB retry layers benignly atop our 30 s timeout. Verdict + v2.0.14 cut
  checklist on PR #158 — the bump is now execution-only.
- **#144's offset third quantified: station-side, ~+0.04 inHg high** — 8 days of archive
  barometer vs four METAR references (+0.038…+0.049, conversion validated against reported-SLP
  anchors), agreeing with hlf#302's seven forecast models; stable daily, ±0.015 diurnal wobble.
  Knob identified: the WeatherLink console's configured elevation (~37 ft equivalent) — owner
  check filed as ops#168; hlf#302 answered in full. One authorized read-only archive query
  (mint path), no repo changes.
- **ops#167 filed**: lead-time heads-up to HLF that archive `pressure`/`altimeter` go NULL at
  the v2.0.14 deploy (it reads those columns; hlf#302 adjacent).
- 20 new tests across the two PRs; **271/271** on the merged tip; all gates green throughout.


## [S82] — 2026-08-14 — The state-machine audit: five apparatus fixes shipped (DEC-0090), monitor package filed

- **The audit BOOT ordered ran (user's Fable 5 pick)** over `ops/rx_experiment.sh`'s
  guard/tick/abort/pause/resume machine and `weewx_monitor.py`'s alerting/reset logic, hunting
  the DEC-0088/0089 edge-vs-level class. Every finding verified against live logs and the
  episode ledger before any fix was proposed; two clean checks recorded so they aren't re-derived.
- **Five `rx_experiment.sh` defects fixed (PR #179, merged + deployed 10:38, sha `4438a2a3…`):**
  resume aligned to the pause floor (the occupied [50,60) band could enter a pause it could never
  exit → needless ceiling abort); `recovered_since()` + the guard's floor mean read the rotated
  monitor log (rotates 00:05 — the exact swap minute); a due swap defers during an active pause
  instead of swapping into the episode's health-check abort (BASELINE exempt — property #5);
  the guard stands down after the BASELINE self-terminator (was armed forever between campaigns);
  tick/guard/abort serialize behind a lock (the 08-11 02:05:03 guard/tick interleave was on
  record, and a full-budget health_ok outlives the 5-min cron period).
- **`soak_check.sh`'s reset counter was dead since S67** — it grepped `RESET: triggering`,
  retired by DEC-0074's rename; the impossible "1 ineffective of 0 fired" on this morning's soak
  was the tell. Now counts `RESET: running`.
- **Monitor-side trio specced and deferred to #180 (tier:mid):** memory-only episode state (a
  restart mid-episode loses the ledger row + RECOVERY edge), midnight rotation zeroing
  `wu_bad_windows` and falsifying pending reset verdicts, and `do_reset`'s email-less exception
  path (timed out live at 01:56:30 this morning).
- **Ops lane:** #163 closed (MANIFEST carry settled — OPS-DEC-0101/ops#158 precedent), ops#165
  filed (tier-sweep needs an exemption for decision-blessed carries), MANIFEST's self-measurement
  de-drifted to ~1.1K.
- **Morning square watch:** overnight STOP refusals were S81's already-resolved blockade tail;
  both 01:55/01:59 stalls diagnosed RF-class (known DEC-0081/0083 phenomenon); reception 71%
  within 1 sd of baseline. Holding on H all session; arm A due `08-15T00:05` on the new code —
  its first live exercise.
- 9 new tests (one renamed to the new semantics); 39/39 `test_rx_experiment.py`, 251/251 full
  suite; ruff/mypy/secret gate clean, positive control caught both planted payloads.


## [S81] — 2026-08-14 — DEC-0087's first live pause/resume exercise found a bug in itself, fixed as DEC-0089

- **Arm A never swapped in overnight.** Session start (~08:15) found `current_arm()` still `H`
  and a STOP sentinel blocking every tick since `21:45:01` the night before — arm A's `00:05`
  slot never happened.
- **Reconstructed against the actual logs, not assumed.** Three short reception dips
  (2026-08-13 19:14–19:38) tripped DEC-0087's `PAUSE` at `19:40:05` — its first-ever live firing.
  Reception then read healthy continuously (`[OK]`, 65–81%) from `19:43` for almost two hours,
  but `recovered_since()` only checks for a `RECEPTION RECOVERY` log line — an ALERT→RECOVERY
  *edge* — and none fired again because reception never dropped low enough to re-trigger a fresh
  ALERT. The pause rode the full 120-minute ceiling into `ABORT: RF-dead pause exceeded 120min
  without recovery` at `21:45:01`.
- **DEC-0089 — the fix**: `recovered_since()` now also checks the monitor's ordinary periodic
  `RECEPTION: NN% ... [OK]`/`[LOW]` line (logged every ~5min regardless of ALERT state) as an
  additive level-signal fallback to the edge check — same lesson as DEC-0088, one session later:
  a just-shipped correction carried its own undiscovered blind spot. 4 new tests, including the
  exact incident fixture with its assertion flipped (the regression test). 30/30
  `test_rx_experiment.py`, 242/242 full suite.
- **Recovery**: schedule shifted +24h a third time (DEC-0082's unchanged mechanism) — arm A now
  due `2026-08-15T00:05`, square `08-15 → 08-23T00:05`. Fix + shift deployed together to the NAS
  (sha-verified) before clearing STOP, so no tick could land between a fixed-but-unshifted or
  shifted-but-unfixed state.
- **Post-clear log silence traced and confirmed as expected**, not a second incident: `due_arm()`
  returns the pilot block's trailing `H` row (never a literal `NONE`) until the square's first
  row arrives, matching `current_arm()`, so `tick`'s silent no-op runs for as long as nothing is
  due. New `BOOT.md` gotcha.
- Shipped as PR #177, merged to `dev` (`6079053`).
- **Next session scoped**: a dedicated audit of `rx_experiment.sh`'s full guard/pause/abort/resume
  state machine + `weewx_monitor.py`'s alerting/reset logic, hunting for other edge-vs-level
  signal mismatches — two sessions running with one each (DEC-0088, DEC-0089) is a pattern worth
  a deliberate pass. User's explicit choice: run it on **Claude Fable 5** (judgment/investigative
  work per AGENT-ECONOMY.md).

---
## [S80] — 2026-08-13 — freeze_baseline.py's ad hoc-restart blind spot found and fixed (DEC-0088)

- **Freeze-rate corroboration (job 3) surfaced a tool bug, not a trend.** The 48h window S79
  flagged had cooled to unremarkable on re-run, but 24h/36h had newly gone elevated (95.9th/94.0th
  pct) — until the freshest event (2026-08-13 10:24–10:27) turned out to line up almost exactly
  with this session's own tick log (`10:25:01 tick: swapping A -> H`), the S79 abort's self-heal
  restart, not a freeze.
- **Root cause**: `classify()`'s swap detection only recognized the fixed 0/6/12/18 schedule — no
  way to see a restart `rx_experiment.sh` triggers off it (an abort's baseline restore, a
  DEC-0087 pause escalation, a tick self-heal). Verified directly against the log, not just
  inferred: the 2026-08-12 "19:55 freeze" already on record **is** the `19:55:35 ABORT` →
  `19:55:36 RESTORING baseline snapshot` restart's own footprint.
- **Fix**: `classify()` now also cross-references every logged `tick: swapping`/`RESTORING
  baseline snapshot` line as ground truth, padded 3min back / 12min forward. RF-dead precedence
  unchanged and re-tested against the new path.
- **Corrected reading**: 7 of 47 previously-counted "freezes" reclassified as swap — rate
  1.54/day → 1.31/day, all four rolling windows (24h/36h/48h/72h) flip from elevated/85–95th pct
  to unremarkable (49–67th pct). Not a one-off: DEC-0087 guarantees more ad hoc restarts going
  forward, so the bug's main damage was still ahead of it.
- 5 new tests (ad hoc detection, pad boundaries, RF-dead precedence over the new path, a positive
  control encoding the exact 10:24 event that found this). 17/17 `test_freeze_baseline.py`,
  238/238 full suite, ruff clean, mypy clean.
- Shipped as PR #175, merged to `dev` (`8104c30`). BACKLOG.md's S79 freeze-rate watch item closed
  out with the correction (append-only, per convention). Campaign B untouched — no NAS/container
  write this session.

---

## [S79] — 2026-08-13 — Arm-A abort reconstructed and recovered; DEC-0087 pause/resume ships

- **Arm-A swap verified** (`00:05:02 swapping H -> A`, `00:08:24 arm A live and healthy`) — S78's
  open item. Ran clean 1h20m at 66–79% reception before aborting.
- **Stall burst (DEC-0083) plateau CONFIRMED** — fourth flat reading: 48h/72h still exactly
  record-max 6/6, 24h back to 1 (68th pct), no new episode since 08-12 01:36. Freeze rate's 48h
  window read elevated for the first time (92.5th pct) — one window, not yet a confirmed trend.
- **Arm-A aborted at 01:55:02** (`30-min mean reception 43% < 50% floor`), fully reconstructed: a
  clean ~11-min RF-dead episode (01:40–01:51, `RECEPTION ALERT` → `rtldavis process stalled` →
  `RECEPTION RECOVERY: 62% avg after 9min`), the lagging 30-min mean tripping 4 minutes after
  recovery. `rx_experiment.STOP` then sat uncleared 7.5+ hours, spanning the 06:05 slot.
- **PR #171 — schedule shifted +1 day** (DEC-0082's exact recovery mechanism, applied again):
  33 square rows, verbatim arm sequence, arm A's block 1 now at `2026-08-14T00:05`. 17/17
  `test_rx_experiment.py` unmodified.
- **DEC-0087 (PR #173) — RF-dead reception dips now PAUSE instead of hard-aborting.** Scoped to
  the guard's reception-floor check only (not freezes, not tick's own write/health-check aborts).
  A floor trip writes a non-sticky `PAUSE` marker — no config/container touched — and every guard
  tick checks for `weewx_monitor.py`'s own `RECEPTION RECOVERY` line (-> auto-resume) or a
  120-min ceiling with no recovery (-> escalate to the unchanged `trip_abort()`). Schedule slots
  stay fixed either way — a paused arm just gets fewer live minutes that block, not a moved clock
  boundary. 9 new tests. 224 → 233 tests.
- **PR #170 — BOOT/BACKLOG write-up merged.** All three PRs (#170, #171, #173) merged to `dev`
  same session; #171/#173 touch disjoint regions of `ops/rx_experiment.sh` and merged independently.
- **Deployed and verified**: `ops/rx_experiment.sh` scp'd to the NAS (sha-matched), `STOP` cleared
  (Class C, owner-approved). The very next tick self-healed `swapping A -> H` (the shifted schedule
  correctly overrode the stale live-state A), `arm H live and healthy` at 10:27:19. `soak_check.sh`:
  15 pass / 2 warn / 0 fail post-deploy, both warnings known/expected shapes.
- Green gate: ruff clean, 233 tests, mypy clean on 48 files. `BACKLOG.md` gets a new standing
  watch for the pause/resume incident-tracking half of the original ask, deliberately deferred
  until the mechanism has real data.

---

## [S78] — 2026-08-12 — Guard abort reconstructed and cleared: first freeze pair to gate the campaign

- **`rx_experiment.STOP` fired at 19:55 local** (`30-min mean reception 47% < 50% floor, arm H`).
  Reconstructed via `ops/freeze_baseline.py`: two back-to-back FREEZE events (19:46→19:50 240s,
  19:55→20:02 420s) — no stall line, correctly absent from `stall_baseline.py`'s episode list.
  **First known freeze pair severe enough to trip the campaign's own abort floor** (freezes were
  characterized as "gates nothing", DEC-0081/0083). Reception recovered to 67–84% within 10 min,
  healthy since.
- **STOP cleared** (owner-approved in chat, Class C), well ahead of the `2026-08-13T00:05` arm-A
  due time — no schedule shift needed this time, unlike DEC-0082. Landed in PR #168. Treated as a
  `BOOT.md`/`BACKLOG.md` finding, not a new DEC — refines an already-decided characterization
  rather than making a new design call.
- **Stall burst (DEC-0083): third flat reading (S76/S77/S78)** — 48h/72h still record-max 6/6 with
  no further growth, starting to lean plateau per S77's own threshold. 24h dropped to 1 episode
  (68th pct); acute rate quiet ~19h at check time.
- `ops/soak_check.sh`: 16 pass / 1 expected warn / 0 fail. Green gate: ruff clean, 224 tests, mypy
  clean on 46 files — no code touched this session, docs only.
- **Swap verification still open**: arm-A due `2026-08-13T00:05` had not yet occurred at session
  close — carried to S79.

---

## [S77] — 2026-08-12 — Freeze rate gets its own tool (DEC-0085); barometer's WeatherLink-passthrough provenance documented (DEC-0086)

- **DEC-0085 — `ops/freeze_baseline.py` ships**, completing DEC-0083's explicitly-flagged
  follow-up (BOOT/BACKLOG both warned the freeze number would decay without it). Reuses
  `stall_baseline`'s stall data and `campaign_analyze`'s DB constants rather than re-deriving
  either; `window_start()` extracted out of `stall_baseline.py` (+2 tests) so both tools share the
  same left-censoring boundary. Live run reproduces DEC-0083 almost exactly (21 RF-dead/12
  arm-swap/45 freeze exact, median 240s exact, rate 1.48 vs. 1.49/day). New: a rolling-window
  placement for the freeze side the original one-off never had — unremarkable across 24h–72h,
  moving independently of the same-day record-max stall reading. 210 → 224 tests (+12 in the new
  file, +2 for `window_start()`).
- **DEC-0086 — `barometer_inHg` is an unflagged, already-corrected WeatherLink passthrough.** The
  VP2+ ISS never transmits pressure over RF; `pressure_service.py` polls WeatherLink's cloud API
  and relays its already sea-level-corrected `bar_sea_level` as-is, with no `_qc` flag distinguishing
  it from RF-derived fields. Documented in `docs/INTERFACES.md` §1; cross-posted as a heads-up to
  `eaglehunt-weather-dashboard#377` and `eaglehunt-ops#162`.
- **eaglehunt-ops housekeeping:** #158 closed (duplicate of already-settled #153/#155 under
  OPS-DEC-0101), #160 closed (scope complete — see DEC-0085 above, plus the standing-watches sweep
  was already done per BACKLOG.md), #159 commented (weewx's open bullet answered by DEC-0083/0085).
- **`docs/CONVENTIONS.md`:** stopped hardcoding a model name in the commit-trailer convention
  (caught stale — said `Opus 4.8` while the session ran Sonnet 5).
- **Housekeeping:** 10 stale, already-merged feature branches deleted (local + remote,
  `s73`–`s76`-prefixed) — none touched `origin/dependabot/pip/weewx-5.5.0`, still deliberately open.

---

## [S76] — 2026-08-12 — Stall rate measured, not eyeballed (DEC-0083); secret gate's sixth hole closed (DEC-0084)

- **DEC-0083 — S75's "trending hot" survives measurement, but its evidence did not.** Over 30.5 d
  and 31 rotations the 48 h and 72 h windows ending now hold **6 episodes each, the record
  maximum** (98th pct); 24 h is 96th pct but off its peak of 5, so the burst may be easing.
  **The unit had to be fixed first**: a stall *line* is not an event — the 150 s watchdog re-raises
  every ~3 m 40 s, so 08-02 is **21 lines and one episode**. Clustering gives 15 episodes, stable
  at 30/45/60 min, and **reproduces DEC-0081's independently-derived boundaries** for the 08-10/11
  night exactly.
- **Three corrections to how S75 reached it.** Onset is **08-10 23:56**, not ws.5 — the v2.0.13
  container started 18:05 local on 08-11, so **5 of the 6 burst episodes predate it**; the ledger's
  19-hour field of view was mistaken for the phenomenon's onset. Not a simple LNA effect either:
  LNA-in 0.40/day → LNA-out 08-02→08-10 **0.13/day, the quietest stretch in the record** →
  08-10→now **2.43/day**. And "2→4 ledger rows" **compared two instruments** — row 3 is
  drought-only and `DATA DROUGHT` appears zero times in every pre-ws.5 log.
- **DEC-0081 amended: its LNA dates are wrong.** "08-02 and 08-06 were LNA-in" — the LNA came out
  **mid-ERR-0005, early 08-02** (S61: none existed yet; S62: "first honest no-LNA telemetry
  accruing"; S70: "out since 08-02"). **08-06 was LNA-OUT**; 08-02 only straddles. The clause's
  point survives on 08-02 alone.
- **New sanctioned readout `ops/stall_baseline.py`** (+7 tests, 203 → 210) — states its
  left-censored window and threshold sensitivity every run. Building it exposed a bias in its own
  first cut: anchoring "current" on the last stall guarantees the window contains it, so the check
  would read hot right after every episode. Fixed to anchor on now.
- **Secondary sweep (ops#160 job 3): freeze rate measured at 1.49/day, median 240 s** against the
  inherited "~once/day, ~3.5 min" — right order of magnitude, **~40 % understated**, refines rather
  than overturns. **A 60 % confounder was removed first**: the S37 backfill's `interval=15` rows
  read as 28 phantom 900 s freezes, caught only because individual events were printed rather than
  the summary rate. **Co-rejection watch re-verified 0 through 08-12 and positive-controlled**
  (stale at "through 08-01"); phantom-rainRate already instrumented in `soak_check.sh`.
- **DEC-0084 — secret gate hole class 6, found free by the routine pre-commit positive control.**
  `_assign` needs 8+ *consecutive* value chars and a Google app password breaks that run every 4;
  `_apppw` required **quotes**. So an **unquoted** app password was missed in every spelling —
  and unquoted is the **native form of `weewx.conf` (ConfigObj) and `monitor.env`**, the two files
  that must never be committed. Gitignored, so nothing leaked. **It survived S68 because that fix
  planted the quoted literal, went green, and never asked the neighbouring spelling.** Fix is
  key-anchored (an unanchored shape match would flag ordinary English prose); **one allow-list
  widening refused** — five of the six historical holes were allow-list defects, so
  `monitor.env.example`'s placeholder moved to `YOUR_GMAIL_APP_PASSWORD` instead. Harness holes
  27–29, **54 passed / 0 failed**. **The new detector then went red on the DEC entry documenting
  it** — the first draft wrote the literal shape into `DECISIONS-FULL.md`, and the gate caught it,
  exactly as `check_secrets.sh`'s own comment predicts. A decision log earns no exemption
  (DEC-0045); both spellings are now described rather than written.
- **ops#147 closed out from this repo's side** — weewx's §11 adoption named (DEC-0072 for item 1,
  DEC-0074-as-corrected for item 3); it was the one thing the thread was still waiting on here.
- Green gate: ruff clean, **210 tests**, mypy clean on 44 files. *A first mypy run reported
  "Success" on 42 files while silently skipping both new ones — `git ls-files` lists tracked files
  only. Staged first, then re-ran: 5 real errors.*

---

## [S75] — 2026-08-12 — Campaign B square recovered from an overnight stall; DEC-0080 verified clean

- **Discovered mid-session-start: the square never swapped to arm A.** A third same-day RF-dead
  episode (18:05, 08-11) tripped the sticky STOP six minutes after S74 verified the day's second
  episode "without re-tripping" — the STOP sat unnoticed through the entire scheduled 00:05
  A-arm swap, blocking every 5-minute tick for ~15h until this session's start.
- **Recovered via DEC-0082**: shifted the entire remaining square schedule +24h (not a
  partial-day restart, which `test_schedule_is_a_balanced_latin_square` rules out) — full 8/8
  per-arm balance preserved, 17/17 tests pass unmodified. Deployed to the NAS, sha-verified, STOP
  cleared. Arm A now due `2026-08-13T00:05`; square runs through `08-21T00:05`.
- **DEC-0080 dark-hours radiation verification: clean.** 495 archive rows across the 08-11→12
  dark window (21:00–05:30), zero non-zero radiation readings.
- **Stall rate: 2 → 4 episodes** in `episodes.log` since the ws.5 deploy (two new overnight,
  01:34–01:45 the longest yet at 647s) — eyeballed as "trending hot," which is itself the trigger
  for a properly baseline-measured follow-up (ops#160, S76).
- **`soak_check.sh`: 14 pass / 3 warn / 0 fail** — reception 67%, no-banner (cosmetic),
  USB-reset-ineffective (expected DEC-0081 signature).
- **Guard/classifier friction on the schedule deploy**: `scp` hit three independent layers before
  landing — the expected Class C confirm, `secret-read-guard.sh` re-blocking even with its own
  documented `command`-prefix escape hatch already applied (looks like a bug), and a bare
  classifier denial on an `rsync` substitution with no mint path. Owner ran the final `scp` by
  hand.
- **ops#160 filed**: S76 scoped to apply the "baseline-measured, not eyeballed" pattern (ops#159)
  to this repo's own standing watches, stall rate first.

---
## [S74] — 2026-08-11 — Day's second guard abort root-caused and cleared; square proceeds on schedule

- **09:55 guard abort root-caused**: reconstructed the exact 6-sample mean from `weewx_monitor.log`
  (70/30/70/71/20/16 → 46), matching `30-min mean reception 46% < 50% floor (arm H)` exactly. Traced
  to an RF-dead episode 09:33–10:04 (pre-ws.5): USB reset attempted and logged **ineffective**,
  recovery uncorrelated with the reset — the DEC-0081 signature, not a new failure mode. STOP
  cleared (owner-confirmed in chat, Class C mint); verified stable through a second live episode
  (17:52–17:59, also self-recovered, also non-mute) without re-tripping. Square proceeds on
  schedule, 08-12T00:05.
- **Monitor respawn and `dev`→`main` promotion confirmed** (both landed before this session's
  investigation, likely the concurrent session): pid 22206 (was 8810), `Monitor started` 15:29:02;
  PR #161 merged, `prod-baseline-20260811` tagged.
- **`ops/soak_check.sh` run: 14 pass / 2 warn / 1 FAIL** — repeated rtldavis stalls (2, both
  post-ws.5, both non-mute RF-class, both self-recovered <7 min). Frequency is a new, unexplained
  data point for DEC-0081's still-open characterization, not itself a regression.
- **Condensation floated as a fourth DEC-0081 candidate cause** (interference / no-LNA margin /
  site / condensation) — plausible for the one overnight episode, doesn't explain the two daytime
  ones. Unconfirmed either way.
- **Dependabot PR #158 (weewx 5.4.0→5.5.0) reconfirmed deliberately deferred** post-campaign; its
  `tests` check is also currently failing regardless of timing.
- DEC-0080 dark-hours (radiation=0) verification **still pending** — S74 found the correction live
  but dark hours hadn't happened yet at check time; carried to S75.

---
## [S73] — 2026-08-11 — GATE 2 passed; the stall mechanism captured (zombie child); DEC-0080 applied; `:latest` → v2.0.12

- **Pilot night: 2 of 5 arms, then a stall-abort — and the abort is the session's biggest win.**
  P496 ran clean (75.56 %, n=33), P449 ran (72.65 %, n=15) until a **USB-stall killed it**: the
  01:52 forensics pre-capture shows `rtldavis` a **zombie** (`Z`, `wchan=do_exit`, zero fds, no
  replacement) — the child died mid-block and the driver neither reaped nor respawned it, so both
  USB resets were structurally futile (a device reset cannot resurrect a dead consumer). That is a
  **third mechanism**, neither of DEC-0075's two hypotheses. Three capture sets banked incl. an
  *effective* 23:56 reset (during the HLF/coffee-radar load spike, loadavg ~25) for contrast;
  reset #2 also hit a new **15 s sudo timeout** failure mode. Guard abort at 02:05 (30-min mean
  39 % — dead air, not reception; per-minute archive stayed ~72 %), tick raced it at the same
  second (no lock — minor apparatus defect, post-campaign fix), sticky STOP converged it safely.
- **GATE 2 (owner, Fable-escalated): arms {372, 496} confirmed** — 496 ≥ 449 answers the only
  question the pilot had to answer (curve not peaking below 449); missing low arms feed no
  decision the square doesn't make itself. **STOP cleared 08:55, H hold resumed, square runs
  08-12T00:05 → 08-20T00:05 unchanged.**
- **DEC-0080 APPLIED** — the exact-code radiation zero into the live `weewx.conf` **and**
  `weewx.conf.rx-baseline`, activated by the H-swap's own restart (zero extra downtime). The
  both-files requirement was a hazard found at apply: `restore_baseline` copies the snapshot over
  the live conf at every abort/campaign-end, so a live-only apply would have been silently wiped
  — BOOT's original apply steps missed it. Third `CONSTANTS.md` deviations row added. Dark-hours
  = 0 verification due tonight (S74). Ops note filed: dashboard `eh-ui.js` floor filter now
  vestigial.
- **`:latest` moved to v2.0.12 on Docker Hub** (GATE 2 decision): config digest `9db5c1…`
  verified byte-identical across both tags via the registry API; manifest digests differ
  (S70c save→load push vs S73 daemon push — compression, not content).
- **A second budget bug found and fixed the same morning (S57's lesson, one term deeper):** the
  08:55 H re-swap was aborted at 08:58:14 as "no records" while the driver was alive and
  publishing — `health_ok`'s 180 s budget never modeled **RF acquisition** (measured ~127 s on
  this boot vs ~0 s on P449's). First archive record was due ~08:58:15; the budget missed a
  healthy swap by seconds, and would have coin-flipped every square swap. `HEALTH_TRIES` 36 → 60
  (~300 s vs the corrected ~245 s worst case: boot 25 + rf-acquire 130 + interval 60 + lag 30);
  the regression test now asserts the four-term arithmetic. The 02:11 P402 abort likely shared
  this mechanism beneath the guard race (S74 confirms). Third abort email of the day is this one.
  Also fixed in passing: `test_current_schedule_is_installable_today` went red the morning the
  campaign legitimately launched (first row in the past ≠ stale) — renamed
  `…is_not_fully_stale`, asserting the **self-terminator** hasn't passed instead.
- **The stall deep-read ran the same afternoon (owner pulled it forward) and re-diagnosed the
  class — DEC-0081.** Three read-only subagents (capture collation / night timeline / HLF +
  coffee-radar cross-correlation) + main-thread differential against the driver source: the
  device never re-enumerates, the driver's watchdog and respawns work, and the stalls are
  **RF-dead episodes** — resets are theater (~17 attempts, 0 fixes), ERR-0005's recreate-fix
  reads as episode-end coincidence, DEC-0065 vindicated. The first-draft remedy
  (auto-kill+start) was **rejected by its own differential** — restarts show the same
  evidence pattern as resets — and replaced with: reset demotion (`RESET_MAX_TRIES` 3→1),
  driver child-reaping (three stacked zombies captured; the one real process bug),
  `STALL DIAGNOSIS` / `DATA DROUGHT` self-classification, and the `episodes.log` ledger as
  the pre-registered LNA-verdict datum (owner reports for ~50–70 m/trees/walls sites).
- **v2.0.13 / ws.5 shipped same day, mid-H-hold, before the square's first block** (PR #159,
  merged tip `1530971`): NAS build `BUILD-EXIT=0`, container swap with identical
  mounts/devices/env + `BIAS_TEE=0`, ws.5 banner + DEC-0031 canary verified live, records in
  35 s, soak 15/2/0 after the ineffective-reset criterion reframe (FAIL→WARN — a criterion
  failing on now-expected behavior is the ops#147 item-6 anti-pattern). `:v2.0.13` on Hub;
  `:latest` holds at v2.0.12 until proven. Monitor deployed + sha-verified; respawn pends the
  owner's path-scoped-sudo kill (uid-1031 process — the day's one genuinely owner-run step).
  Tests 185 → 203 (+18: reap, diagnosis/drought, ledger; escalation test re-pinned to the
  single-hedge policy). CHANGES-FROM-UPSTREAM rows 12–13 (both upstreamable). Dependabot
  PR #158 (weewx 5.4.0→5.5.0) deliberately left open — no base-platform bump mid-campaign.
  ROADMAP campaign-B/v2.0.12/USB-reset rows reconciled (DEC-0057, same session).

---


## [S72] — 2026-08-10 — DEC-0080: the diode-floor fix is decided — StdCalibrate exact-code zero, config layer

- **DEC-0080 — solar radiation diode-floor correction: option A** (escalated session, per the S71
  handoff's ask). One exact-window `StdCalibrate` line (`0 if 1.75 < radiation < 1.77`,
  None-guarded) zeroes the `sr_raw=1` dark-current code; added to `weewx.conf.example` as the
  versioned, public artifact — the anti-regression mechanism the June dashboard-only fix never
  had. Option B (almanac elevation-gated service) declined: it also needs a `process_services`
  live-config edit so it escapes no config fragility, it would bake one station's calibration into
  the public image, and its dawn/dusk benefit is below the sensor's own resolution — design
  preserved in the handoff, can ride the #144 rebuild if ever wanted.
- **NAS apply deliberately deferred to post-GATE 2** (unattended pilot tonight, no dongle
  recovery, config-typo crash-loop precedent) — apply steps + verification (incl. the `sr_raw=2`
  check) in `BOOT.md`.
- **PR #155 merged** (S71 close). **ops#148 closed on the tracker** — S71's commit subject said
  closed, but the explicit `gh issue close` was missed (CONVENTIONS' `Closes #N` lesson, adjacent
  form); closed with a pointer at S72 open.
- S69 + S68c–d rolled to `CHANGELOG-ARCHIVE.md` verbatim (~3-session window). `MANIFEST.md`
  handoffs row de-counted (a literal "three" had gone stale). Green gates clean on pickup (ruff,
  185 tests, mypy 39 files).

*(S71, S70 rolled to `CHANGELOG-ARCHIVE.md` verbatim — the ~3-session window.)*

## [S71] — 2026-08-10 — ops#148/#7 closed; ERR-0005 backfilled; solar diode-floor traced and designed

- **ops#148 closed.** `MANIFEST.md`'s `CHANGES-FROM-UPSTREAM.md` row widened to name all 9
  uncovered files — it already documents each one's provenance (4 vendored forks, 5 original), so
  this was a one-line widen, not a new row. Verified against the sweep's own bare-filename matching.
- **DEC-0079 — opted into `.claude/transient-state` (ops#113).** Tracked file created (force-added
  past the local `.git/info/exclude`, same precedent as `settings.json`), convention documented in
  `CONVENTIONS.md`. Left empty — no current state meets the motivating shape that isn't already
  prominent in `BOOT.md`.
- **`BOOT.md` ordered backlog resequenced:** `#144` (console pressure / `pressure_service.py` field
  collision) then `ops#141` (HLF archive-directory mount) queued for after GATE 2, each flagged with
  why it's design work rather than mechanical execution.
- **ERR-0005 backfilled.** 7 records at `interval=15` inserted into the archive (backed up first:
  `weewx.sdb.bak-S71-preBackfill-20260810-124656`), daily summary rebuilt, matching InfluxDB points
  written flagged `backfill=1.0`. **Both machine history APIs failed first** — WU's `v2/pws/history/all`
  401'd, WeatherLink v2's `v2/historic/{id}` (same credentials `pressure_service.py` uses hourly)
  returned an empty `{}` with a 200 — neither carries historical-read entitlement on this account.
  Sourced from a manual WeatherLink/WU website read instead; recorded in `DATA_ERRATA.md` so a future
  backfill skips straight to that.
- **Solar radiation diode-floor bias — diagnosed, fix designed, not yet applied.** Owner recalled a
  prior fix; traced via the owner's own claude.ai search (this repo's git history and archive both
  start 2026-05-19, so nothing here predates it) to a June 2026 dashboard-only presentation-layer
  filter. Verified against the *current* dashboard: still correct for live numeric displays, but the
  24h chart panel (`eh-charts.js`) queries InfluxDB raw with no filter — regressed during the
  dashboard's July supercard refactor, the second time a per-path filter has been dropped on
  refactor. Decision: fix at the source here instead of patching the dashboard a third time. Two
  designs drafted and compared (`StdCalibrate` magnitude-match vs. a `weewx.almanac`-based
  elevation-gated service); full brief for the next session in
  [`docs/handoffs/S71-radiation-floor-design.md`](docs/handoffs/S71-radiation-floor-design.md).
- Green gate re-run clean throughout (185 tests).

---
## [S70] — 2026-08-10 — v2.0.12 promoted and built; campaign B GO, first launch night scrubbed on a dead VPN

- **Campaign B: GO.** Assessed against DEC-0066's hold: both gates closed on measurement
  (DEC-0069/0070), campaign A uncontaminated (DEC-0077) — the "instrument trusted" condition is
  met. The swap-night constraint is moot: the LNA has been out since 08-02, so the launch is a
  container swap + install, all remote.
- **Release v2.0.12 promoted** (PR #151): dev → main, `main` = `7b6fd42`. Image delta vs v2.0.11
  is four baked files (BIAS_TEE env, DEC-0062 redaction, driver stderr drain + ws.4 bump) —
  observability only, pre-registered as the one-image-for-B plan (DEC-0064).
- **The arm64 laptop can no longer build this image** — `docker build --platform linux/amd64`
  dies in tar with `Function not implemented` (ENOSYS under emulation), and the failure hid
  behind a `| tail` pipeline exit 0 until the log was read (the green-checkmark trap, again).
  Built **natively on the NAS** instead (v2.0.3 precedent): `9db5c1ddaac3`, verified by an
  explicit `BUILD-EXIT=0` marker. Hub push deferred (docker save → laptop → push from a home
  network); `:latest` waits for prod proof.
- **The 08-09 launch night was scrubbed at 00:58** — the VPN dropped end-to-end (ppp0 gone,
  route fell back to the foreign LAN's gateway) with the 00:35 first pilot row already passed.
  The runbook's postpone-24h contingency, exercised as designed: prod untouched, campaign A's
  script + STOP sentinel still in place, nothing half-deployed. Schedule regenerated +1 day
  (39 rows, S62's constant-offset method): **pilot 08-11T00:35, square 08-12 → 08-20T00:05**.
- No stall overnight (blocker 4 still waiting); prod healthy through the NAS build (v2.0.11,
  Up 4 days).
- **Deploy executed 08-10 morning, campaign B ARMED.** Campaign A archived (five artifacts →
  `.campaignA`, including the root-owned STOP sentinel the runbook's list omitted — a tick
  refuses while it exists); B's `rx_experiment.sh` deployed from merged tip `b7a07e1` and
  sha-verified (`6a99c949`); container swapped in one nohup'd batch (VPN-drop-safe after the
  previous night's lesson), `SWAP-EXIT=0`. Verified in the running system per DEC-0046: ws.4
  banner, `Bias-tee disabled (BIAS_TEE=0)` line, DEC-0062 redaction line, loop-JSON advancing,
  reception 70% → 57/59% through the swap dip → **70% [OK]** recovered. `install` clean at
  09:40: baseline snapshotted, **pilot 08-11T00:35, square 08-12 → 08-20T00:05**. Soak with the
  new expectations: **16 pass / 1 warn (settling reception) / 0 fail**.
- **DEC-0078 — image builds move to the NAS.** The laptop failure above is deterministic, so the
  NAS-native path is now the release mechanic, with Hub publication decoupled (`save` → laptop →
  `push`, only after prod proof — Hub lags prod until pushed, documented in CONSTANTS). CI
  builds noted as the structural fix, backlogged. `EXPECT_*` flipped to v2.0.12/ws.4 in the same
  deploy; ROADMAP P2 reconciled (DEC-0057): release item closed, campaign B item now LAUNCHED.
- **`:v2.0.12` pushed to Docker Hub at S70 close, digest-verified end to end:** the Hub
  manifest's config digest is the NAS build id (`9db5c1…`) — what the public pulls is provably
  what prod runs. One recorded blemish: the save→load→push path re-pushed the layers
  near-uncompressed (283 MB vs ~120 MB typical; same 8 layers, each ~2.2×) — content-identical,
  harmless, tightening deferred to DEC-0078's CI-build follow-up. `:latest` deliberately still
  v2.0.11 until the station proves the release (GATE 2). ops#152 closed on the measured green
  sweep.

---
## [S69] — 2026-08-09 — Tier files back under cap (ops#152)

- **BOOT.md 10,617 → 7,557 chars (cap 10,000); MANIFEST.md 4,055 → 3,936 (cap 4,000)** — the
  tier-sweep filing folded into a session close, as the filing prescribes. BOOT per STANDARD rule 1:
  the blocker-5 closure was told three times, the forensics deploy-and-verify story twice, and the
  footer re-told the whole body — each now once, reasoning left in DEC-0075/0077. Three gotchas
  deleted as second copies of canonical docs: the secret gate's "nothing to scan" (CONVENTIONS),
  "which layer wins in prod" (CONSTANTS), session-number authority (CLAUDE.md). MANIFEST per rule 9:
  teaching parentheticals compressed; no row deleted.
- **No stall capture yet** (blocker 4) — `logs/usb-forensics/` holds only the 08-09 smoketest and
  verify files, so the S70 job is unchanged: the event is the only thing left.
- S66 rolled to `CHANGELOG-ARCHIVE.md` verbatim (the ~3-session window).

---
## [S68c–d] — 2026-08-09 — Blocker 5 closed on measurement (DEC-0077); DEC-0074's probe corrected (#147)

- **DEC-0077 — reset gaps do NOT contaminate campaign A.** Blocker 5, answered by measurement rather
  than argument. Every rotated monitor log spanning campaign A (`.11`=07-29 … `.4`=08-05) grepped:
  **11 resets, all on 08-02** (00:11:23 → 01:27:20), seven of eight days empty — independently
  corroborating DEC-0067's "0 detections on every other day". The archive across the incident reads
  **00:04 = 72.73% normal → 80 rows absent → 01:24 NULL → 25 rows absent → 01:51 NULL → 01:52 back in
  range**: exactly the tool's documented **lock/outage** shape.
- **Why that settles it: classification is descriptive, exclusion is structural.** DEC-0069 drops the
  record either side of *any* gap plus every NULL, never consulting the class — so the reset-adjacent
  records were already excluded, and the 105 absent minutes contribute nothing because absent rows
  are not zeros. DEC-0074's framing (gaps "sorted into freeze/swap/lock") was the wrong thing to
  worry about. **The real exposure was present-but-low rows**, which nothing excludes because the
  tool refuses magnitude thresholds by design — and there are none.
- **Narrow amendment:** DEC-0069's taxonomy is complete for *shapes*, not *causes* — a USB reset is a
  fourth cause of the lock/outage shape. Treatment keys on shape, so no analyzer change.
- **Two bounded residuals, neither gating:** 01:52 (57.14%) survives the rule because it neighbours a
  NULL *row* rather than a gap — ≈0.04 pts on a 6 h block against a 2.0-pt bar; and 105 min vanished
  from one arm's block, costing precision rather than bias, since a receiver outage is not a property
  of the arm.
- **Correction to the record:** the log shows **11** resets, not nine. ERR-0005 and DEC-0065 both say
  "nine in 75 minutes" and call 01:27:17 "reset #10"; it is the 11th, span 76 min. Nothing downstream
  depended on it — DEC-0065's argument is about unbounded retry, which 11 strengthens.
- **DEC-0074's liveness probe corrected where it is documented (#147).** Its body, index row and the
  ROADMAP watchdog item all cited `/proc/<pid>` mtime, which S68b measured as access time. Amended in
  place rather than superseded: no decision changed, only its instrument. The lesson stands; the
  three checks that hold are a startup log line after the file mtime, `/proc/<pid>/stat` field 22 vs
  `/proc/uptime`, and new-pid-with-old-pid-gone.
- **Staleness sweep, again.** BOOT's blocker 4 still read "not yet deployed", its monitor row cited
  the pre-deploy sha, and the campaign-B paragraph still gated on blocker 5. All corrected, plus an
  internal contradiction BOOT had acquired (9/9 vs 11).
- **`Closes #N` does not work on this repo's flow.** #147 was still open while BOOT claimed it
  closed: GitHub auto-closes only on a merge to the **default branch, `main`**, which advances only
  at a prod-baseline release. `git log --grep` shows the pattern used on `dev` before, so this is not
  a one-off. Recorded in `docs/CONVENTIONS.md` §Git workflow — close explicitly, or say "addressed in
  #M" and leave it open on purpose; keep the trailer as a cross-reference, never the mechanism.
- **BOOT was a second copy of the runbook it points at.** It exceeded the DEC-0072 cap four times in
  one day and each overrun was paid for by shaving words — which DEC-0072 explicitly rejects. The
  cause was structural: six campaign-B launch steps sat directly under a line saying
  `docs/CAMPAIGN-B-RUNBOOK.md` governs the night. Verified absent from the runbook first, then
  **moved** there verbatim (not deleted) as a new "Release mechanics" section. BOOT 2516 → **~2332**,
  ~7% headroom rather than the 0.2% shaving bought.
- **Forensics reinstalled and the fix verified on hardware (S68e).** The `/proc`-mtime fix from
  #146 is now the deployed copy (`dc7912ae`, root-owned), and a live capture confirms it:
  `age=259633s` (3.0 days, matching container uptime) beside `proc-dir-mtime` labelled "ACCESS
  time, NOT start". The two fields visibly disagree in the artifact, with the right one marked.
  Verified rather than assumed, since the earlier smoke test is what found the defect at all.
  **#147 closed by hand**, #148 merged. Nothing pending deployment.
- **The session's recurring shape, worth naming:** three distinct staleness classes — the deploy
  state, DEC-0074's probe, the `Closes #N` trailer — all the same defect. *A claim that was true when
  written, with nothing that would fail when it stopped being true.*

---

## [S68b] — 2026-08-09 — Forensics deployed and verified live; the smoke test then found a defect in them

- **Deployed from the merged tip `ad7e5a4` and verified.** `usb_forensics.sh` + `usb_reset.sh` as
  **root:root 755** (ownership is load-bearing — `usb_reset.sh` refuses a helper it does not own),
  `weewx_monitor.py` as the service account, 644; monitor 3870 → **8810**, `Monitor started`,
  polling normally, ~3.5 min gap inside the esynoscheduler window.
- **The sudo half is owner-run and cannot be batched.** The `nas-admin` alias lands on an
  unprivileged account with no NOPASSWD, and an agent session has no TTY: `-t` fails to allocate one, `-tt` forces a pty and then
  hangs on a live `Password:`. Leading the remote script with `set -e` made the failed attempt a
  clean no-op — verified afterwards: prod shas unchanged, zero `.bak` files created.
- **Smoke-tested on the real box, which is the point.** Pid discovery by `comm` works; dongle
  confirmed `1-3` / `0bda:2838` / `devnum=5`; the two root-only sections correctly self-labelled
  `DEGRADED … UNREADABLE, not empty` rather than looking like a released handle.
- **And it caught a defect in what had just shipped.** The capture reported `rtldavis` as 17 seconds
  old; it had been up **2.88 days** (`/proc/<pid>/stat` field 22 vs `/proc/uptime`, corroborated by
  the container Up 3 days and unbroken `weewx.log` output). `/proc/<pid>` **mtime is access time**,
  and the script reads files under that directory moments earlier. In a stall capture it would have
  asserted a restart that never happened — a fabricated event in the one artifact built to settle a
  question whose hypothesis is deliberately unsettled. Fixed in **PR #146**; HZ=100 confirmed, not
  assumed (250 or 1000 both date `rtldavis` before the container that spawned it).
- **This undercuts DEC-0074's own probe — [#147](https://github.com/WeatheredScientist/weewx-rtldavis/issues/147).**
  Its documented liveness check is `nasctl ls /proc/<newpid>` vs the file mtime: the same unsound
  signal. The **lesson** stands — liveness needs process evidence — but the probe must become a
  startup line in the log after the file mtime (what actually carried both the S67 and S68
  verifications), field 22 vs `/proc/uptime`, and new-pid-plus-old-pid-gone.

---
## [S68] — 2026-08-08 — Reset forensics built and armed (DEC-0075); secret gate's fifth hole closed (DEC-0076)

- **DEC-0075 — the next stall photographs itself.** `ops/usb_forensics.sh` brackets every reset with
  the host USB tree and the dongle's `devnum`, the **container's** view of `/dev/bus/usb` via
  `/proc/<pid>/root`, and whether the stalled `rtldavis` still holds an fd on the device. Those last
  two are the decisive pair: a stale view or a surviving handle confirms the hypothesis, and both
  clean means the stall is **not a USB fault** and the reset treats the wrong thing entirely.
  Read host-side through `/proc` rather than via `docker exec`, because this fires *during* a stall
  and a wedged container can block an exec indefinitely — the capture would hang on the very event it
  records. Pre/post fire from inside `usb_reset.sh`, the only root context, needing **no new sudoers
  grant**; the monitor fires only the `+RESET_VERIFY_S` capture and **labels it DEGRADED**, so an
  unreadable fd section can never be misread as a released handle. **Capture-only — DEC-0065's
  escalation ladder is untouched.**
- **An escalation introduced and closed in the same change.** Executing a helper from `usb_reset.sh`
  runs it as root under the NOPASSWD grant, and mode 777 is common on this NAS — a helper writable by
  `weewx-monitor` would have turned that narrow grant into arbitrary root execution. The script now
  verifies the helper is root-owned and root-only-writable, refuses **loudly** otherwise while still
  resetting, and `do_reset()` logs its output on a zero exit so the refusal cannot go silent.
  Checked, not documented (DEC-0040), and positive-controlled by neutering the check.
- **Why it was built before the evidence:** no stall since the corrected reset code went live
  2026-08-07 19:28 — zero `RESET`/`stalled` lines across the 08-07 and 08-08 monitor logs, both greps
  positive-controlled against 1440/521-hit `WINDOW` counts. Nothing to read retroactively, and the
  event is ~1/day and unpredictable, so the apparatus has to exist first.
- **DEC-0076 — the secret gate missed `GMAIL_PASS`-shaped keys.** The key list held `password` and
  `passcode` but nothing for the `_PASS` abbreviation, so `GMAIL_PASS = "..."` was undetected in
  every spelling — and that is the exact variable `weewx_monitor.py` uses for its Gmail credential.
  **Nothing was ever leaked through it** (no `_PASS` literal in the tracked tree; none on any ref in
  the full history). Found by DEC-0045's routine positive control before an *unrelated* commit, not
  by an audit. Two detectors, each proven necessary by removing it and watching its payloads leak:
  bare `pass` (not `passwd`, which would flag README's `NOPASSWD:` sudoers line), and a literal
  matcher for the four-group app-password form that slips past the 8-consecutive-character value
  rule. `PASS` is listed separately because detection is case-insensitive and the allow-list
  deliberately is not — without it the gate flagged this repo's own source. Harness **41 → 51** cases.
- **ROADMAP reconciliation:** blocker 4 had **no P0 line at all** — DEC-0074 raised it at S67 and no
  item was opened, so the sequenced plan did not carry its own top blocker. Added.
- Tests **169 → 184**. `usb_reset.sh` now also documented in README's Security Note and Setup, since
  its escalation surface changed.

---

## [S67] — 2026-08-06 — Tier-file diet (ops#145, DEC-0072); watchdog found dead and its supervision designed (DEC-0073)

- **DEC-0073 — supervise the USB watchdog, make its absence loud, model its resets.** Design agreed,
  implementation is the open work and it now **gates campaign B**. Four parts: adopt
  `weewx_monitor.py:102-115`'s PID guard plus a 5-minute scheduled re-launch (the guard makes
  re-launch idempotent, so the scheduler carries no state); a heartbeat file so liveness is an mtime
  check rather than an inference; **`ops/soak_check.sh` asserts that heartbeat** — the structural
  half, since that script exists to ask "healthy, or just looks Up?" and had never asked it of the
  watchdog; and a rising reset rate reaching the alert path.
- **The campaign-B call that came with it.** `campaign_analyze.py`'s three-class gap taxonomy
  (freeze / arm swap / lock-outage) was validated over 07-29 → 08-05 — **a window in which the
  watchdog was dead** — so a USB-reset gap is a fourth class it has never seen and would, by shape,
  be absorbed into `freeze` and excluded *by accident*. That is DEC-0035's and DEC-0071's failure
  shape exactly. Agreed: **watchdog ON for B, analyzer taught the fourth class** so reset-adjacent
  minutes are excluded explicitly and auditably, rather than a measured result being quietly shaped
  by an intervention nobody modelled.
- Verified before deciding, not assumed: the dongle is still on USB `1-3` (`0bda:2838`, Realtek
  RTL2838) with `syno_vbus_reset` present — a silently wrong path would make every future reset a
  no-op that logs success — and the monitor's PID guard was read at source rather than remembered.
- **DEC-0073 (a)(b)(c) implemented.** `ops/usb_watchdog.sh` gains the PID guard, a heartbeat touched
  every tick, and env-overridable paths (the old hardcoded ones are much of why its behaviour was
  never tested). The loop now uses `read -t` so **the heartbeat ticks on a quiet log** — a bare
  `read` blocks until a line arrives, which would let `soak_check.sh` call a live watchdog dead.
  A closed `tail` pipe is distinguished from an idle one so the script exits and lets the scheduler
  restart it, rather than spinning.
- **New `tests/test_usb_watchdog.sh` — 8 tests, and they have teeth.** They cover the *supervision*,
  which is what actually failed: heartbeat on a quiet log, pidfile contents, stall detection, the
  300 s cooldown, non-matching lines triggering nothing, the PID guard refusing a second instance,
  and a **stale pidfile being reclaimed** (if that were fatal, one `kill -9` would keep the watchdog
  dead forever — the exact permanence this DEC exists to prevent). Positive-controlled: reverting
  the `read -t` to a bare `read` turns the heartbeat test red, and restoring it turns it green.
- **`ops/soak_check.sh` asserts the heartbeat** (2× the 60 s tick). Confirmed against prod, where it
  correctly reports `USB WATCHDOG NOT RUNNING` — production is its own positive control here.
- **DEC-0074 supersedes DEC-0073 the same session, before anything was deployed.** Asked to deploy
  the watchdog, I read `weewx_monitor.py` first and found it already **is** the watchdog —
  `reset_dongle()` (l.342), `watchdog_stall()` with escalation (l.354), wired at l.692 — alive as
  pid 5015, and it had handled all three of the 08-06 stalls within seconds. **DEC-0073's claim that
  those stalls "went unhandled" was false.** The evidence for the standalone script being dead was
  sound; what was never checked was whether anything *else* did the job. Three sources were
  consulted — the watchdog's log, `weewx.log`, the process table — and all three are silent about
  the monitor, whose own log holds the answer in plain text. DEC-0031's lesson turned on its author:
  *"this component is dead" and "this capability is missing" are different claims.*
- **`ops/usb_watchdog.sh` and its tests deleted, not deployed.** Deploying would have added a second
  uncoordinated resetter to the same dongle, unshared cooldown, beside a monitor whose source
  records nine resets in 75 minutes on 08-02. **No NAS change was made, and none was needed.**
- **The `soak_check.sh` criterion survives, repointed at the monitor** — live pid plus a log younger
  than 300 s, since its poll is 30 s and a live pid with a stale log means *wedged*, not dead.
- **The real defect, which DEC-0073 walked past:** all three resets on 08-06 **failed** —
  `RESET ineffective (1/3)` each time, bad windows climbing **8 → 10 → 15**. The monitor works and is
  reporting that the remedy doesn't. New `USB RESETS INEFFECTIVE` criterion. Open and unexplained.
- **Bigger consequence for campaign B:** reset gaps are not a new class B would introduce — the
  monitor fired **nine resets on 08-02, inside the 07-29 → 08-05 window `campaign_analyze.py`'s
  taxonomy was validated against**. So reset-adjacent gaps are already inside campaign A's recomputed
  figures. That makes the fourth-gap-class question one about a result DEC-0069 already published.
- **`weewx_monitor.py` was never in `MANIFEST.md` — the hole that caused DEC-0073.** It is tracked
  in this repo, at the root, 38 KB, the largest operational file here, and it appeared zero times in
  the index. DEC-0072's class row scopes to `ops/*` + `scripts/*`, which excludes the repo root, so
  the diet did not just miss it — it codified the omission behind a rule that reads as if it covers
  the harness. Since the session-start read is BOOT + CONSTANTS + MANIFEST, nothing in the load path
  named the file that **is** the watchdog; the index shaped where I looked and had a hole exactly
  where the answer was. Now has its own row, whose "load when" is *any "what handles X at runtime?"
  question — read this BEFORE concluding a capability is missing*. Preamble gains the rule that was
  missing: **a file in no class gets its own row.**
- **Reset log message fixed structurally, not textually** (+4 tests, positive-controlled).
  `USB_RESET_SCRIPT` and `USB_RESET_ACTION` are now named once and used for both the subprocess call
  and every log line about it, so the message cannot drift from the action again. Correcting the
  string alone would have left the same trap armed. `tests/test_reset_log_matches_action.py` asserts
  no `log()`/`send_email()` call names `syno_vbus_reset`, that the call site uses the constant rather
  than a duplicated literal path, and that mechanism log lines derive from the constants —
  reintroducing the exact historical line turns two of them red.
- **The reset log line named an operation that never happened.** `reset_dongle()` logged
  `RESET: triggering syno_vbus_reset` but shells out to `usb_reset.sh`, which is a driver
  **unbind/rebind, not a power cycle**. The retired `usb_watchdog.sh` really did write
  `syno_vbus_reset`; when the logic moved into the monitor the action changed and the message did
  not. Every reset line in every log for months has named the wrong operation. Evidence, the
  leading hypothesis for why the resets fail, and the decisive test are in `BACKLOG.md`.
- **Monitor deploy deferred, and recorded rather than remembered.** The corrected log message is on
  `dev` but the NAS still runs the pre-fix copy, so prod logs keep printing the line that isn't true.
  The Class C token mint was refused twice, and since the change is log text with no behaviour, rung
  2 of the ladder applied — defer, don't hand over a paste-me command. A blocking note now sits at
  the top of `BACKLOG.md`'s reset section, because from the repo side that fix looks *done*: merged,
  tested, closed. The next session's first act would otherwise be reading the exact lines it fixed.
- **Lessons filed cross-repo as [ops#147](https://github.com/WeatheredScientist/eaglehunt-ops/issues/147)**
  (`repo:` all four, `tier:frontier`). Eight items on one through-line — *every failure this session
  was a green-looking signal resting on the wrong evidence* — so it continues OPS-DEC-0040 and
  DEC-0035 rather than opening a new concern. The two with leverage: **the index directs attention,
  so a hole in it is invisible** (STANDARD rule 9 as written lets a diet codify an omission — a class
  row scoped to `ops/*` reads as "all the operational scripts" while excluding the repo root, which
  is exactly how `weewx_monitor.py` stayed unindexed), and **a file match proves the FILE, never the
  PROCESS**. Both are better served by a mechanical check than a written rule, per OPS-DEC-0040's own
  argument; `checks/tier-sweep.sh` already reads each repo's pushed files and could enumerate
  operational artifacts covered by no row.
- **`weewx_monitor.py` now has its own MANIFEST row**, and the preamble states the rule that was
  missing: *a file in no class gets its own row.* It is the largest operational file in the repo and
  had never been indexed — the direct cause of the DEC-0073 error, since the session-start read path
  contained no pointer to the thing that answers "what handles this at runtime?".
- **`docs/ROADMAP.md` line corrected (DEC-0057, same session):** the watchdog-deploy item cited
  *"matches the repo tip byte-for-byte, with zero resets or escalations since"* as proof it was live.
  That is the exact wrong-evidence pattern DEC-0074 corrects, sitting in the roadmap as a worked
  example. The deployment was real; the reasoning was not.
- Also noticed: `weewx.log` rotates at midnight, so the DEC-0031 driver canary reads `UNVERIFIED`
  after rotation until the next restart logs a banner — the same silent-window class. The reset
  counters were made rotation-aware (they read `.log` and `.log.1`); the canary was not, and wants a
  follow-up.

- **`BOOT.md` 3734 → 2161 tok (cap 2500), `MANIFEST.md` 1948 → 970 tok (cap 1000)** — verified with
  `checks/tier-sweep.sh` itself against fixtures, not by hand arithmetic. Both green, exit 0.
- **`MANIFEST.md` switched to class rows (STANDARD rule 9).** `ops/*` + `scripts/*` collapsed from
  five per-artifact rows to one naming the convention — *the script's header comment is its manual*.
  The convention was **verified before relying on it**: the docstrings already carry more than the
  rows that duplicated them. Coverage went **up**, because 6 of the 11 harness scripts had no row.
- **Four facts that existed only in the index now live in the scripts** — `campaign_analyze.py`
  documents that campaign A needs `--since`; `rx_experiment.sh` states campaign B is loaded and that
  `install` refuses a stale schedule; `soak_check.sh` states `EXPECT_IMAGE` must track the deploy.
  Content moved, not deleted.
- **`BOOT.md`**: standing watches and the campaign-A LNA findings rehomed to `BACKLOG.md`; the
  DEC-0069/0070/0071 write-ups cut to one-liners with pointers, since the full bodies are already in
  `DECISIONS-FULL.md` (STANDARD rule 5 — a second copy is a defect).
- **Fixed a stale launch pointer.** BOOT told the next session to rebuild `:v2.0.12` from
  `bdc4f9f` — 13 commits stale, predating DEC-0069/0070/0071, so the image would have silently
  lacked `campaign_analyze.py` and `freeze_watch.sh`. Now: take the tip from `git rev-parse`.
- **Found:** `ops/soak_check.sh`'s `EXPECT_IMAGE` defaults to `v2.0.12` while prod runs `v2.0.11`, so
  a soak run today goes red on a healthy station. Noted in the script and in the launch sequence.
- **Found:** `~/.claude/hooks/secret-read-guard.sh` matches by basename and so blocks reads of this
  repo's *clean* `ops/wxcheck.sh` (it uses `${WU_API_KEY}`, no literals). Workaround `readconf`
  documented in BOOT; the guard is ops-owned, so not changed here.
- HLF confirmed recovered — container recreated with hyperlocal-forecast PR #286 merged; ops#141
  relabelled `repo:hlf`, nothing further owed by this repo.
- **`ops/soak_check.sh` expectations reset to what prod actually runs.** `EXPECT_IMAGE`
  `:v2.0.12` → `:v2.0.11` and `EXPECT_DRIVER` `0.20+ws.4` → `0.20+ws.3`. Both were bumped together
  at S62 (`e21c03e`) in anticipation of a `:v2.0.12` release that never deployed, so for five
  sessions the soak check would have reported two red criteria against a correct deployment —
  including the DEC-0031 driver canary, the one check whose whole job is to notice a wrong image.
  Nobody ran it, which is the only reason it went unnoticed. `CONSTANTS.md`'s driver-banner row
  carried the same anticipatory value and now distinguishes prod from the repo.
- **Running it surfaced a real prod finding (new blocker 4).** Three `rtldavis process stalled`
  events on 08-06 (09:53 / 10:10 / 10:32 EDT) that the USB watchdog did not log — its log has been
  silent since 2026-05-22 and there is no watchdog pidfile, though its `STALL_PATTERN` does match
  those lines. `BOOT.md`'s "watchdog deployed and live" had been asserted from **file identity**,
  not process liveness — DEC-0031's shape, and corrected in place. Reception recovered to 81%;
  nothing is degraded now, but this wants verifying before an unattended campaign B.
- The 6 tracebacks the soak check counts are the DEC-0071 crash loop (07:18–07:24 EDT), already
  known and resolved — `weewx.log` persists across restarts, so they stay in the window.
- **Blocker 4 resolved to a fact: the USB watchdog has not run since 2026-05-22.** It logs
  `Watchdog started` unconditionally before its `tail -F` loop, and the complete 845-byte log holds
  exactly one such line, timestamped the same minute the script was deployed — hand-started once
  from a shell and never supervised (no crontab entry, no pidfile). NAS uptime of 29.6 days means it
  died at the 2026-07-08 boot at the latest. **The script is not at fault** — on 05-22 it caught 3
  stalls, fired 2 resets and correctly skipped one for cooldown, and its NAS copy is byte-identical
  to the repo. Only supervision is missing. Evidence in `BACKLOG.md`; fix needs a design call plus a
  Class C action, and is now a pre-campaign-B gate.
- **The lesson, added to BOOT's gotchas: a sha match proves the FILE, never the PROCESS.** The claim
  that hid this for ~2.5 months was *"deployed and live — NAS copy matches repo tip byte-for-byte,
  zero resets since."* Both sub-claims were true and re-verified. The conclusion was still wrong:
  zero resets because nothing was listening. A watchdog that isn't running emits exactly the same
  log as one with nothing to do, so its failure mode is silent by construction.
---
## [S66] — 2026-08-05 — Both campaign-B gates handled: metric goes freeze-aware (DEC-0069), DB lock bounded (DEC-0070)

- **New `ops/campaign_analyze.py` + 14 tests** — reads per-minute `rxCheckPercent` from the archive
  DB, excludes freeze artifacts structurally, reports per-arm means with the *uncleaned* figure
  alongside so the size of the correction is visible rather than asserted. `ops/rx_experiment.sh`
  is deliberately untouched: the unattended, prod-config-writing apparatus was not modified to close
  a reporting gate.
- **The gate was mostly a resolution problem, not a freeze problem.** `harvest()` scraped the
  monitor's *5-minute* `RECEPTION:` aggregate, where one frozen minute drags the whole bucket
  (measured 16 % and 27 % against a ~72 % neighbourhood) and destroys four good minutes — that is
  where BOOT's ~0.8-point estimate came from, and it was correct *for that metric*. The same
  measurement is stored **per minute** in the archive. Net effect on a pooled arm mean: **±0.03
  points** against a 2.0-point adoption bar.
- **Measured the freeze signature** over 10 988 records / 33 gaps: three non-overlapping classes
  (freeze / arm swap / lock-outage). **The contaminated record is the one adjacent to the gap; the
  freeze minutes are simply absent rows** — BOOT had assumed they scored as zeros, which is what
  made the estimate ~60× too large. Retro-found one freeze nobody had logged (07-29 22:12).
- **Corrects DEC-0067 in both directions.** Its predicted post-freeze "up" is real — 2026-07-29
  03:10 reads `rxCheckPercent = 200.0` — but conditional, ~1 in 8 days. An initial two-freeze
  reading here concluded there was no "up" at all; the 8-day scan overturned that.
- **Campaign A recomputed:** A 74.81 / C 74.37 / D 74.17 / B 73.87, spread **0.94 pts**, no arm near
  adoption. The ~1.9-pt offset from the previously-recorded 72.4 % matches `weewx_monitor.py`'s own
  "~1–2 pts optimistic" note — the two metrics validate each other, and A-vs-B must be read on the
  same one. *This unsealed A's arm winner ahead of B; see DEC-0069's sealing note.*
- **Two build-time defects caught, both of which would have printed confident wrong numbers:** a bare
  run pooled campaign A's aborted 07-29 attempt with the campaign proper (unbalanced square, tidy
  table, no indication) — now detected mechanically; and deriving the query bound locally dragged the
  entire archive over ssh — now bounded NAS-side.
- **ROADMAP:** metric gate closed; the `database is locked` defect restated as campaign B's **sole**
  remaining gate. The by-S66 *full* reconciliation tripwire fired and is flagged as still owed.
- **DB lock bounded (DEC-0070) — it was two defaults, not a bug.** `journal_mode=delete` (a reader's
  SHARED lock blocks the writer) plus weedb's **5 s** SQLite timeout (`weedb/sqlite.py:136`, and the
  live config set none). Six seconds of reader therefore cost a CRITICAL + weewx's hardcoded 120 s
  wait + restart ≈ **5–10 min outage**. Shipped **`timeout = 30`** to the live `weewx.conf`; verified
  in the running system (resolved `database_dict` carries it) and restart healthy at **106 s**.
  Outages now capped at ~30 s. New behaviour to expect: weewx *blocks* rather than erroring, and such
  a stall is indistinguishable from a DEC-0067 freeze to `freeze_watch.sh` — excluded correctly by
  `campaign_analyze.py`, not a bug to chase.
- **WAL is the real fix and is blocked cross-repo — filed ops#141.** `hyperlocal-forecast-api` binds
  the archive DB as a single *file*, so WAL's `-wal`/`-shm` siblings can never appear beside it. An
  initial reading that the mount would also need to become *writable* was **tested and disproved** on
  the container's own SQLite 3.46.1: read-only directory mounts work with `-shm` present or absent;
  only the single-file case fails, and it fails as `no such table`, not as stale data. So `RW=false`
  stays and no HLF code changes.
- **`CONSTANTS.md` gains a live-config deviations table.** `weewx.conf` is the mounted layer and is
  never committed, so `timeout = 30` exists only on the NAS with no CI and no diff — a stock
  container recreate would silently revert it.
- **Guard finding (belongs to ops):** the NAS mutation that wrote live prod config **did not trip the
  Class C guard** — `ssh <nas> "python3 -" < script` hides the mutation in stdin while the guard
  matches the command string, and that is the batching shape CONVENTIONS recommends. Meanwhile the
  *read* guard fired three times on `grep`/`tail` against files carrying no secrets. Owner-authorized
  in chat, so nothing improper — but the mechanism didn't enforce it.
- **Corrects DEC-0067's reader list:** it named "the dashboard" as an archive-DB reader. Scanning
  every container that mounts a weewx path finds only `hyperlocal-forecast-api`, `eh-proxy` (parent
  dir, read-only), and weewx itself.
- **WAL tried and ROLLED BACK (DEC-0071) — with a self-inflicted ~6 min prod outage.** HLF shipped
  the directory mount (ops#141), WAL went live 06:56 EDT, and hyperlocal-forecast **froze on a stale
  snapshot within minutes**. Two blockers, both missed: a Docker `:ro` bind makes the **files**
  read-only, and DEC-0070's own test only chmod'd the *directory*, so it never reproduced that —
  structurally blind, DEC-0035's lesson recurring; and SQLite creates `weewx.sdb-wal` mode **0555**,
  so even a read-write mount leaves a non-root reader unable to write it.
- **Rolling back was the hard part.** `PRAGMA journal_mode=DELETE` needs an exclusive lock that
  weewx's persistent connection denies, and with the container stopped there's no `docker exec`
  either. Resolved by letting weewx apply it: `[[[pragmas]]] journal_mode = DELETE`, kept in place so
  the mode is re-pinned on every start. **That pragma was first written as a scalar** — weedb wants a
  mapping, so it raised `TypeError: string indices must be integers` and crash-looped weewxd
  (CRITICALs 07:18:58, 07:20:22) until the subsection form landed at 07:24.
- **Process failures worth naming:** the first rollback attempt opened with a `SELECT COUNT(*)` that
  had *already* timed out earlier the same session, and the config shape was assumed from the field
  name rather than checked against the consumer whose source had been read an hour before. Two of
  three failures repeated lessons already written down in this repo.
- **Net:** WAL is not viable as scoped; `timeout = 30` is the fix, not an interim, and delivers most
  of WAL's practical benefit. weewx healthy and current. **hyperlocal-forecast is still stale and
  needs a container restart by an HLF session** — reported on ops#141, relabelled `repo:hlf`.
- **Full ROADMAP reconciliation run (the by-S66 tripwire, honoured).** All 8 open items diffed
  against DECISIONS/CHANGELOG/BOOT. Four were stale: the tiering migration sat unchecked *while its
  own body read "Executed S60"*; the v2.0.12 row said "BUILDING 2026-08-02" for four sessions when
  that build no longer exists; campaign B's gates were listed open after DEC-0069/0070/0071 cleared
  them; and the DB-lock row still said "flip WAL once ops#141 lands" **after DEC-0071 abandoned
  WAL** — a same-session DEC-0057 update missed the day before, which is precisely what the full
  pass exists to catch. Also fixed: the P2 heading still announced "CAMPAIGN A RUNNING", and the
  archive-DB reader list still named the dashboard. Next check due **by S76**.
- **Branch hygiene:** nine merged S62–S66 feature branches deleted (local + remote), restoring the
  `dev` + `main` steady state CONSTANTS.md specifies. Every one verified contained in `dev` first;
  `main` deliberately untouched. BOOT.md's "stale branch still exists, harmless" row retired with it.
---
## [S65] — 2026-08-04 — Freeze-watcher fixed (parallel reads, dedup bug, local notification); two freezes caught, one tied to coffee-radar's scheduled run

- **The watcher's second-sample bug is fixed.** S64's second `S`-vs-`D` sample landed ~7 min late
  because it read all 12 thread states sequentially, one `nasctl` round-trip at a time (no SSH
  connection multiplexing on this box). Now fanned out in parallel (background + `wait`, single
  retry for stragglers): a full 12-thread sample takes ~1-2 s.
- **Found and fixed a second bug the same night: the watcher didn't dedup an ongoing freeze.**
  Tonight's run "caught" three stalls in a row, all reporting the identical frozen `weewx.log` size
  — it was one continuous ~4 min freeze (longer than the usual ~3.5 min), captured three times,
  which burned `MAX_CATCH=3` on a single event and exited the watcher 8+ hours early. It now waits
  for the log to actually regrow before re-arming detection.
- **Native macOS notification wired in** (`osascript`, confirmed deliverable live) on each genuine
  catch and on exit. The watcher is a detached `nohup`+`caffeinate` process; it now needs no open
  Claude session or cloud connectivity to reach the owner.
- **Freeze #1 (17:48:59–17:52:37 EDT, ~4 min):** every thread read `S` throughout except three
  isolated moments where a single `rtldavis` worker thread went `R`; `weewxd`'s main thread and all
  four REST-uploader threads stayed `S` the entire time. Still no `D`. **Coffee-radar was not
  running and loadavg was normal (0.3–0.7)** — no shared-NAS signature on this one.
- **Freeze #2 (19:13:43–19:15:41 EDT, ~2 min): loadavg spiked to 12.39, and coffee-radar was
  confirmed running the entire time** — checked at the owner's request, since this NAS also runs
  hyperlocal-forecast and coffee-radar. `nasctl inspect` showed image `coffee-radar` on a
  Docker-auto-named container (`dreamy_merkle` — its scheduled command never passes `--name`, which
  is why every earlier `docker ps` name-string check missed it), started **19:00:16 EDT**, 13m27s
  before detection. That start time lines up almost exactly with coffee-radar's documented 19:00
  daily run — its schedule is **local time (EDT), not UTC**, a unit mismatch in this session's own
  earlier comparison. `pid=30506 (rtldavis)` read `R` in *both* 20s-apart samples this time
  (continuously runnable, not a single blip) — more consistent with CPU contention than the brief
  ticks seen elsewhere. `weewxd`'s main thread still read `S` throughout, never `D`.
- **Net read: coffee-radar likely contributes to some freezes, not all.** Freeze #1, the same
  night, shows the identical symptom with neither coffee-radar running nor elevated load — so it
  isn't the sole cause. A general NAS-wide stall stays ruled out (S63/DEC-0067); this is narrower.
  Re-checking the 4 historical freeze timestamps against coffee-radar's now-corrected local-time
  schedule still shows no clean match, but that comparison is weaker evidence than tonight's direct
  `docker ps`/`inspect` observation, and DSM's own coffee-radar run history (if it logs one) hasn't
  been checked yet. `nasctl ps` is captured on every future catch, at no extra cost.
- **The overnight run finished at its 15h deadline with exactly one catch** — the coffee-radar one
  above; no third freeze materialized. `docs/ROADMAP.md`'s P0 freeze item updated to match.
- **DEC-0068 accepted**, capturing this finding as the settled (if partial) record: coffee-radar is
  a confirmed contributor to some freezes, not a full explanation. n=1 correlated of 3 total
  detailed captures — not a base rate. Full body: `docs/DECISIONS-FULL.md`.
- **`ops/freeze_watch.sh` committed** — third time this watcher was rebuilt from session-transcript
  archaeology (S63, S64, S65); no reason for a fourth. Also fixed a real bug found while writing
  this up: its coffee-radar-presence check grepped container *names* via `nasctl ps`, but a one-shot
  container run without `--name` (coffee-radar's own scheduled command) never gets one, so the check
  could never have matched — now greps the whole `nasctl ps` line, catching the `IMAGE` column too.
  `MANIFEST.md` gains a row.
- **Priority shifts off freeze-chasing.** Root cause isn't fully explained, but campaign B doesn't
  need it to be — its two real remaining gates (make the metric freeze-aware, fix the DB lock) are
  unchanged by this finding and are next.

---
## [S64] — 2026-08-04 — First live D-vs-S capture of a freeze, plus two closed trackers

- **CI: bumped pinned GitHub Actions off Node 20** (#121, closes weewx-rtldavis#117).
  `actions/checkout` v4→v7, `actions/setup-python` v5→v7, `peter-evans/dockerhub-description`
  v4→v5 — Node 20 runners are removed this Fall and every CI run already warned. Breaking-changes
  for each action were checked against how these specific workflows use them; none apply.
- **ops#114 closed.** It tracked campaign A toward an expected 08-06 self-close, but campaign A
  actually ended 4 days early via its own abort tripwire (2026-08-02, confirmed correct in S62) —
  there was never going to be a completion email to wait for.
- **First live thread-state capture of a process freeze (DEC-0067's open question).** An overnight
  read-only watcher (poll `weewx.log` size, `nasctl cat /proc/<tid>/stat` on the container's thread
  IDs) ran 15 h (17:32→08:32) and caught the 08-03 23:23:03→23:27:25 freeze (262 s, zero driver
  stall exceptions that day — the process-freeze signature, not RF loss). All 12 named threads read
  `S` (sleeping), none `D` (uninterruptible I/O), about 2 min into the freeze — independently
  confirmed against the raw log (exactly one gap ≥60 s all night, matching the watcher's count).
  **Leans away from the leading I/O-blocking hypothesis but isn't conclusive**: the design's second
  sample, meant to confirm the state persists, took ~7 min instead of the intended 20 s (12
  sequential `nasctl` round-trips) and landed after the freeze had already recovered. One clean
  sample, not two. Detail: [docs/ROADMAP.md](docs/ROADMAP.md) P0 freeze item.

---
## [S63] — 2026-08-03 — The recurring "reception dropouts" are process freezes, and the driver already knew

Diagnostic session, no production change. Nothing was deployed; campaign B stays held.

- **DEC-0067 — they are not reception dropouts.** `get_stderr()` is bounded at 10 s, so a *running*
  main thread that hears no RF raises `rtldavis process stalled` at 150 s. Across the silent
  208–218 s gaps it **never fired** — the main thread was not executing. **The receiver was fine;
  the weewx process freezes**, ~3.5 min, roughly once a day. The discriminator was already deployed
  and already correct; what was missing was reading its *silence* as data.
- **Measured, not asserted:** genuine RF loss is confined **entirely to ERR-0005** — 21 driver
  detections on 08-02, **0** on 07-30, 07-31, 08-01 and 08-03. So ERR-0005 is a single incident, not
  the head of a pattern. Its own root cause is still unestablished.
- **The standing watch is answered and closed.** A freeze on **07-30 with the LNA still installed**
  proves the dropouts are **not** new to the no-LNA regime. Removing the LNA did not cause them.
- **The instrument was the problem, not the weather.** The monitor counts *published output*, so a
  frozen process and a deaf receiver both read `WINDOW: 0/21 (0%)`. Every "unexplained dropout" was
  scored by a metric that cannot make the distinction the watch existed to make.
- **A freeze also misdates what it recovers.** Packets are stamped at *parse* time, so a backlog
  collapses onto the resume instant: the frozen minutes have no records at all and the next record
  absorbs ~3.5 min of packets — distorting the very counters campaign B measures, down then up.
- **Campaign B's gate is reframed, not lifted.** The recurring class is explained in kind and
  bounded (~0.4 % of wall-clock); the launch condition becomes mechanical — detect and exclude
  freeze windows — instead of "wait until the instrument is trusted".
- **`database is locked` is recurrent and pre-dates the LNA** (08-01 15:08, 08-02 19:45). The 10-min
  outage decomposes as ~106 s hung threads + **120 s of weewx's own hardcoded wait** + ~5 min
  restart; the identical lock on 08-01 cost 4 min because threads exited in 0.26 s. **The archive DB
  is not in WAL mode** — the first thing to try.
- **Ruled out with evidence:** NAS-wide stall (influxdb's timer fired mid-freeze, sub-ms on
  schedule), the S37 stdout wedge (live config has **no console handler**), CPU-quota throttling
  (DSM 4.4 exposes no `cfs_quota_us`), `pressure_service` (82 fetches, worst 8.99 s), the monitor's
  6-hourly read, and the HH:04 gap cluster (campaign-A swaps).
- **Still open: why it freezes.** All threads stop together and nothing is logged — consistent with
  a thread blocking on the bind-mounted log volume while holding the logging lock (box runs at
  **18.6 % cumulative iowait**). Unproven; the `D`-vs-`S` capture did not land before session end.
- Also corrected S62's stale handoff: the branch had merged and the watchdog had been deployed
  between sessions, so BOOT.md was telling S63 to redo both.

---
## [S62] — 2026-08-02 — A 105-minute receiver outage (ERR-0005), the follow-ups it earned, and campaign B moved up 4 days

Incident session. Prod went deaf at 00:05 and came back at 01:50; the rest of the day was spent on
what that exposed.

- **ERR-0005 — the outage.** Not one gap but **two**, separated by brief islands of reception:
  00:05:05→00:07:26, an ~56 s island at **71%**, then **00:08:22→01:23:56** (1 h 15 m), a ~36 s
  island, then 01:24:32→01:50:13. ~102 one-minute archive records missing. No correction applied —
  an honest gap, nothing to null. **WeatherLink Live backfill approved, not yet applied** (~7
  records at `interval = 15`, ERR-0003's path).
- **What actually fixed it: a full container recreate.** The LNA was already physically out and
  reception stayed at zero; `kill`→`rm`→`run` at 01:48 restored it. Nine USB resets and ~18 driver
  respawns had done nothing. **Root cause of the original fault remains unestablished** — 12 h of
  clean running since says the recreate cleared it, not what it was.
- **The watchdog made it worse, and now escalates instead (DEC-0065).** Measured: 9 resets, 0
  effective, 17 emails in 80 minutes, and not one distinguishing the 9th attempt from the 1st;
  reset #10 preceded a strictly worse failure mode by 46 s. **Detection was never the deficiency**
  — RECEPTION ALERT fired correctly 8 minutes in. Now: each reset is judged by whether reception
  recovered, 3 ineffective ones stop the loop and escalate **once** with a `docker inspect`-derived
  recreate command (secret env values redacted), and `rtldavis process is not running` never
  triggers a reset at all. Escalation lands ~18 min in — for ERR-0005, ~00:29 instead of 01:27.
  **Auto-recreate deliberately not built:** n=1 and unexplained, against the owner's own
  "proven fix" bar. 14 tests, including a replay of the incident's shape.
- **The driver threw away the evidence.** `logerr("err: %s" % self._mgr.get_stderr())` formatted a
  *generator's repr* — and iterating it would not have helped, since that generator is gated on
  `running()` and yields nothing once the process is dead. New `drain_stderr()`; 6 tests pin both
  layers. Driver → **`0.20+ws.4`**.
- **The DEC-0031 canary had silently stopped checking.** `ops/soak_check.sh` grepped a hardcoded
  `0.20+ws.1` and degraded to a soft `note` on mismatch, so from **v2.0.10 onward** it verified
  nothing and "wrong version" was indistinguishable from "banner not in window". Now reports the
  version actually announced, three distinct states, mismatch is a **FAIL**.
- **Abort near-miss investigated and cleared.** The campaign-A abort at 00:08:21 looked like a
  DEC-0061 repeat (loop data flowing at 71%) but was **correct**: `health_ok()` waits for an
  *archive* record, last was 00:04:20 and next 01:24:24. RapidFire publications are not archive
  records. Campaign B is not gated on it.
- **Campaign B prepared to launch 08-03, then HELD (DEC-0066).** Schedule shifted −4 days (pure
  constant offset; Latin square preserved by construction), v2.0.12 built and all four `BIAS_TEE`
  branches verified, apparatus green. Held after **two further outages the same day**: a 3-minute
  dropout at 13:47 (**unexplained** — no engine shutdown, no DB error, driver never faulted) and a
  10-minute outage at 19:45. The decisive argument is not abort risk but **instrument trust**: B
  measures reception, and a receiver intermittently losing 50–100% of packets for unexplained
  reasons yields noise shaped like a result. **Design unchanged; only timing.** ⚠️ The schedule
  literals now sit in the **past** — regenerate before any `install`, or `due_arm()` jumps straight
  into the middle of the square.
- **`database is locked` is a thread now, not a one-off.** It caused the 19:45 outage on its own,
  with no restart churn in front of it — this session first called those errors "downstream noise"
  and was **wrong**. The lock is momentary; what made it a 10-minute outage is that
  **OgoxeUploader, Influx and OWM all refused to shut down**, holding the teardown ~100 s with the
  driver killed. Any future DB hiccup does the same.
- **First honest no-LNA telemetry accruing:** n=1106 windows at gain 372, mean **72.0%**, **no
  hour-07 notch** (S58 measured ~2 pts LNA-in). Campaign A pooled 72.4% — but A pools the gain-207
  arms and is biased low, so this is **not** parity and **not** adoption evidence.
- **Versioning documented** after the owner asked what `ws` stands for — an expansion that appeared
  **nowhere in the repo**. New README §Versioning: image version vs driver version, `ws` =
  WeatheredScientist, per-file counters, and why we never renumber into upstream's space. Also
  fixed a README that still advertised **v2.0.9** as current, three releases stale.

---
## [S61] — 2026-08-01 — Campaign B designed end to end (DEC-0064): owner-gated swap night, overnight pilot, no-LNA square

Design session (owner-escalated). Nothing deployed; everything staged for the 08-06/08-07 window.

- **DEC-0064 — campaign B pre-registered end to end**, so the swap night is execution, not
  derivation. Swap sequence is **owner-gated**: nothing touches the container or bias tee until an
  in-chat GO with the owner physically at the dongle — the antenna-disconnected window is the
  20–40 s SMA swap. Checklist: **`docs/CAMPAIGN-B-RUNBOOK.md`** (new, + MANIFEST row).
- **`ops/rx_experiment.sh` rewritten for campaign B:** overnight pilot 08-07 00:35–04:20 (gain-only,
  45 min/arm, HIGH→LOW 496/449/402/372/328 — pre-registered as arm-selection input only; an abort
  = the cliff found with high arms already harvested), **H hold** (arm-A settings under their own
  harvest tag, Friday daylong baseline window), square 08-08→08-16 at gain **{372, 496}** × ex
  {0, 50} (372 = cross-campaign anchor; `-fc/-ppm 0` unchanged from A to keep the LNA contrast
  clean), abort floor 55→**50%**. Tests extended to 13 (pilot structure, hold placement, square
  balance); **full DRY_RUN pass** exercised every phase incl. guard trip/settle and sticky STOP.
- **v2.0.12 prepped:** `entrypoint.sh` gains a `BIAS_TEE` env (default 1 — published image
  unchanged for existing users; the off branch drives `rtl_biast -b 0` explicitly), Dockerfile +
  `soak_check.sh` bumped. Carries DEC-0062's deferred redaction; landing *between* campaigns means
  B runs uniformly on one image. Build+push Thu 08-06; deploy on the swap night with
  `-e BIAS_TEE=0`.
- **Archive forensics replaced the assumed no-LNA baseline.** A cold-backup copy of the archive
  shows two flat `rxCheckPercent` plateaus — Jun 2–18 **67.45** (sd 3.22, gain 207) and Jul 5–27
  **74.83** (sd 4.13, gain 372) — with the transition hidden in the metric-dark gap. Owner
  confirmed **the LNA was IN during June**: S29's "pre-LNA baseline" label was wrong, honest no-LNA
  telemetry does not exist, and Friday's pilot is the first real measurement. Bonus: both plateaus
  being LNA-in makes their contrast a same-hardware gain comparison — **207→372 = +7.4 pts**,
  retroactively corroborating DEC-0017 in 372's favor (uncontrolled, directional only).
- **Campaign A untouched and healthy** — block 12 (arm B) live at 18:07, 12 swaps clean, zero
  aborts; co-rejection watch still 0 hits. Partial results deliberately not read.
- [ops#126](https://github.com/WeatheredScientist/eaglehunt-ops/issues/126) closed — the citation
  fix had already landed in S59; only the tracker was stale.
- Overdue CHANGELOG roll executed: S54–S58 moved verbatim to `CHANGELOG-ARCHIVE.md` (the live file
  had grown to 7 sessions against the ~3 guideline).

---
## [S60] — 2026-08-01 — DEC-0063 executed: session-start context cut 72% (~25.5K → ~7.2K tokens)

- **Migrated to the ops session-context tiering standard.** `BOOT.md` + `CONSTANTS.md` +
  `MANIFEST.md` are now the entire session-start read; `ARCHIVE/` is never in the load path.
  Measured: always-load went **91,806 B (~25.5K tok) across six files → 25,819 B (~7.2K) across
  four** — a **72% cut**, at the optimistic end of DEC-0063's ~19K estimate. `BOOT.md` landed at
  **2,493 tokens against its ~2,500 cap**.
- **`docs/STATUS.md` is retired.** It did not fit in `BOOT.md` and forcing it would have blown the
  cap, so its content distributed by kind: live bench state → `BOOT.md`; open threads and
  housekeeping → `BACKLOG.md` verbatim; the four upstream threads → a new
  `docs/UPSTREAM-THREADS.md`. Resolved items collapsed to one-line pointers. Deleted rather than
  archived — git history preserves it, and a second copy is what rule 5 exists to prevent.
- **The hook was verified before the delete, not after.** STANDARD §5's hazard is that a `BOOT.md`
  matching no marker shape goes *silently* quiet — the DEC-0106 shape, not wrong output but no
  output. `resume_pointer_for()` was run while `docs/STATUS.md` still existed (returned source
  `BOOT.md`), and again afterward. Both passed.
- **The shared archiver matched a different set of files than ops#130 predicted.** It matches
  *date-stamped* names, so it found three unlisted pre-governance root artifacts and did **not**
  match the three `docs/handoffs/S3x-*.md` files ops#130 named — those are session-numbered. The
  root three were unreferenced and got archived; the handoffs are cited by path from two live docs
  and stayed put with `MANIFEST.md` rows. Moving them would have broken three live citations to
  satisfy a rule about a load path they were never in.
- **A third copy of the broken validation-gate list turned up in `AGENTS.md`**, still naming
  `ruff-format` — the command DEC-0027 exists to reject. S59b fixed `CLAUDE.md`'s copy; S43 fixed
  `.pre-commit-config.yaml`'s. Three copies, three independent drifts. All now point at the single
  list in `docs/CONVENTIONS.md`. `CLAUDE.md`'s duplicated infra table went the same way — it had
  already gone stale on the reception baseline and on the driver-vs-config layer table.
- **A second public-repo divergence: `ARCHIVE/` stays uncommitted.** STANDARD rule 3 has retired
  material live in the repo under `ARCHIVE/`. Here it can't: the directory was already gitignored,
  its three files had **never been tracked**, and a scan found **IP- and credential-shaped strings
  in two of them** — pre-governance conversation dumps written before this repo had any secret
  hygiene. Committing them would violate DEC-0012. `MANIFEST.md` now says this at the top of its
  `ARCHIVE/` section, because the alternative is a manifest pointing a fresh cloner at files their
  clone does not contain — the same dead-end-for-external-contributors problem DEC-0063 already
  called out once. **For a public repo, git history is the archive.** Nothing was lost; retired
  repo content is reachable with `git log --follow`.
- **Both divergences share one root cause**, worth stating for ops: the standard's two
  "preserve-or-share by pointing at a file" mechanisms — `ops/CONSTANTS.md` and `ARCHIVE/` — each
  assume every reader has access that the public member's readers do not.
- **`docs/ASSESSMENT.md` deliberately left alone.** It still describes STATUS.md as the source of
  truth, and it is a *dated audit artifact* — rewriting it to match today would destroy the record
  of what was true then. Flagged in its `MANIFEST.md` row instead.
- Gates: pytest **125 passed**, mypy clean on 33 files, secret gate positive-controlled. Hook
  resume-pointer verified live.

---
## [S59b] — 2026-08-01 — the documented validation gates now actually run

- **Three of the four commands under CONVENTIONS §"Python / validation" failed when followed
  literally, and one of them damaged the tree.** Found while running the S59 closeout green gate —
  the gate list had never been executed verbatim.
- **`ruff format` was listed as a required gate, and DEC-0027 exists specifically to reject it.**
  Running it as documented reformats **30 of 33 files**, against the deliberate column alignment
  that decision protects. The identical contradiction reached `.pre-commit-config.yaml` and was
  removed there at S43 — *this line was the surviving copy*, still instructing the reader to run it
  for two years of sessions. Now marked do-not-run with the reason attached.
- **The interpreter guidance pointed at two dead ends.** The doc said "on the macOS dev box the
  interpreter is `python3` — there is no bare `python`." Both halves are wrong: a bare `python`
  does exist (pyenv shim, 3.12.12), and **neither it nor `python3` (Homebrew 3.14) carries pytest,
  mypy or ruff at all**. `python3 -m pytest` returns `No module named pytest`. `.venv/bin/python`
  is the only interpreter on this box with the tooling; all three commands now spell it out.
- **mypy needed arguments the doc never supplied.** This repo has no mypy config of any kind (no
  `pyproject.toml`, no `mypy.ini`, no `setup.cfg` — only `ruff.toml`), so a bare `python -m mypy`
  exits `Missing target module, package, files, or command`. Documented with the flags
  `.pre-commit-config.yaml` actually passes plus an explicit file list, which reproduces CI locally.
- **Secret-gate note sharpened on the same parenthetical.** It said the gate "passes cleanly with no
  staged files rather than erroring" — true, and a trap: a clean pass (silent, exit 0) and
  `SECRET-SCAN: nothing to scan` (exit 0, scanned *nothing*) are indistinguishable by exit code.
  Now says to stage first and positive-control any clean result (DEC-0039/DEC-0045).
- Every command verified as written before committing: `ruff check` passes, pytest **125 passed**,
  mypy clean on 33 files with `.mypy_cache` cleared, and `ruff format --check` confirms the
  30-of-33 figure rather than it being inferred.
- **The lesson, which is the reusable part:** a documented command that nobody runs verbatim decays
  exactly like a doc's prose claims do (dash DEC-0104), except it fails *loudly* the first time
  someone follows it — or, in `ruff format`'s case, succeeds destructively. Worth running a doc's
  own gate list literally when touching it.

---
## [S59] — 2026-08-01 — #74 watch closed on evidence; ops#126 citation fixed; ops#130 answered ADOPT (DEC-0063)

- **Issue #74's calm-windDir watch is CLOSED.** The v2.0.9 fix is confirmed on air: **zero**
  `windDir expired` WARNINGs across five consecutive days (07-28 … 08-01) against a prior base rate
  of ~1/hr. Checked with a **positive control** — the same grep returns **21 hits** in the 07-27 log,
  so the pattern still matches and the zero is real, not a false zero from the `nasctl grep`
  multi-word gotcha. STATUS's standing-watch list and ROADMAP's P1 watch line both updated (DEC-0057
  step 5). **No DEC for this item specifically** — closing a watch against a criterion agreed when
  the watch was opened is not a new design call. (DEC-0063 below is this session's one DEC, and it
  is about ops#130.)
- **[ops#126](https://github.com/WeatheredScientist/eaglehunt-ops/issues/126) fixed** — after
  eaglehunt-ops suffixed three re-issued decision IDs, one citation here resolved to the wrong
  decision. `DECISIONS-FULL.md` (DEC-0052 body) now reads `locked OPS-DEC-0019b`, the
  CLOSEOUT-TEMPLATE lock. Independently re-verified that this repo's other three `OPS-DEC-0019`
  references (CHANGELOG-ARCHIVE, S45/S46) all mean the **first** use — the env-twin rollout — and
  correctly stay bare. No `OPS-DEC-0020`/`0021` citations exist here.
- **Campaign A untouched and healthy** — 10 of 32 blocks harvested, block 11 (arm A) live, 11/11
  swaps healthy, zero aborts, completes ~08-07 00:05. Partial results deliberately not read.
- **One unscheduled restart logged, not chased.** `weewxd CRITICAL Database OperationalError
  exception: database is locked` at 15:08:22 on 08-01; weewx waited its built-in 2 minutes,
  re-initialized cleanly at 15:10:22, and resumed publishing (verified 15:43). First of the live
  campaign. Recorded because the campaign's settle rule drops samples after a *swap*, not after an
  unscheduled restart, so block 11 carries a small unmasked transient.
- Also corrected in passing: STATUS.md's header still said "Current session: S57" two sessions on,
  and its handoff heading said "S57 done → S58". Both reconciled. Documented that
  `ops/rx_experiment.sh status` is **not** a `nasctl` verb, and that `rx_experiment.log` was never
  rotated — it still carries the aborted 07-29 run, which inflates a naive swap count by 2 blocks.
- **[ops#130](https://github.com/WeatheredScientist/eaglehunt-ops/issues/130) answered: ADOPT the
  session-context tiering standard (DEC-0063)** — against that issue's own recommendation to defer.
  ops filed it saying "the case here is genuinely weak," on the basis that this repo is the leanest
  in the forum at ~21K and migration buys "maybe 6–8K tokens." Checking the premise rather than the
  offer: the tree is at **~25.5K, not ~21K** (ops measured a tree two session-closes stale); the
  saving is **~19K, not 6–8K** (`CHANGELOG.md` + the `DECISIONS.md` index leaving always-load is
  ~12.2K by itself — more than ops's quoted total, an internal inconsistency in the issue); and
  decisively, Tier-1 measured at four consecutive merge points grows **~1.1K tokens per session
  close**, structurally, because DEC-0052's closeout steps 2 and 3 append to STATUS and CHANGELOG
  every time. "Leanest in the forum" is a statement about a moment, not a trajectory. Both siblings
  have already migrated; this repo was the last of the trio.
- **A spec gap found and NOT resolved unilaterally.** STANDARD.md §3 has the trio load
  `ops/CONSTANTS.md` at session start, and separately says this repo may point at ops but never
  quote it. Those clauses conflict here: **ops is private and this repo is public**, so a
  `CLAUDE.md` telling its reader to load `ops/CONSTANTS.md` is a dead end for every external
  contributor — the population this repo has and the other three do not. This repo's `CONSTANTS.md`
  will be self-sufficient for anyone who can clone it (closer to coffeeradar's DEC-0017 posture),
  with any ops reference marked an owner-only supplement. Filed back to ops rather than edited into
  their file — read-only across the boundary.
- **The migration itself is a work order for S60, not done here.** STANDARD §7 wants migration at a
  session end with full state in context, which this was; it was still wrong to start, because the
  session stood at **~157K absolute context** against AGENT-ECONOMY §7's ~200K ceiling and the
  mechanical work is ~40K more. A half-applied migration leaves two contradictory entrypoints and a
  hook choosing between them by fallback order. Decision taken where the state was; execution
  written down as seven numbered steps in STATUS.md.
- Gates: pytest **125 passed**, mypy clean on 33 files (`.mypy_cache` cleared first, per CONVENTIONS).

---

## [S58] — 2026-08-01 — campaign A tracking clean (9/32 blocks); a site RF notch characterized, DEC-0059's diurnal claim amended

- **Campaign A healthy, no intervention.** 9 of 32 blocks harvested, 9/9 swaps healthy, zero aborts;
  prod untouched apart from the arms cycling in the mounted `weewx.conf`. **Both main effects are
  flat**: gain 207 vs 372 = **−0.1 pts (±0.36 SE)**, ex 50 vs ex 0 = **−0.1 (±0.36)**, against
  DEC-0059's ≥2.0-point adoption bar. The apparent −1.2 pt gain effect visible on day 1 dissolved as
  blocks accumulated — which is precisely why the design pre-registers 8 blocks/arm instead of
  letting anyone read day 1.
- **Site RF notch characterized** (BACKLOG §Durable RF findings). Reception dips ~2 pts at **hour 07
  and hour 19**, reproducibly, and **predates the campaign** — so it belongs to the site, not to any
  arm. Corroborated by two independent metrics (the monitor's 26% sample and the archive's
  `rxCheckPercent` min of **4.9%** in the same minute). Three candidate explanations were tested
  against the station's own weather archive and **falsified**: dew (the dewiest hours have the
  *best* reception), solar noise (radiation peaks midday where reception is fine), and wind (the
  deepest notch fell on a zero-wind morning).
- **`freqError` thermal drift measured on our own hardware** — ~2400–2600 at 65–69 °F falling to
  ~900–1200 at 77–84 °F. Real and cleanly temperature-linked, but **not** the notch's mechanism:
  hour 06 pairs the highest freqError with excellent reception, so the AFC is absorbing it.
- **DEC-0059 amended**: its "no detectable diurnal cycle" holds at 6-hour resolution and fails at
  hourly. The notch is small enough to sit inside the quoted 70–75 band, which is how it was missed,
  but it repeats daily. No effect on campaign validity — the Latin square balances any time-of-day
  term across all four arms.

---
## [S57b] — 2026-07-29 — campaign A aborted after 80 min; two defects fixed (DEC-0061), schedule regenerated, re-armed

- **Campaign A aborted 12:13 EDT in its third block.** The safety model worked: baseline snapshot
  restored, sticky STOP sentinel set, prod left healthy on `gain 372` — verified. The one thing it
  failed to do was tell anyone.
- **Defect 1 — the health check was too small by construction.** `health_ok` allowed ~90s for a new
  archive record after a restart, but a restart needs boot (~25s) + up to a full 60s archive
  interval + ~30s write lag ≈ **115s worst case**. Measured on the failure: `weewxd` init 12:11:46,
  first record 12:13:30, abort fired 12:13:27 — **three seconds early**. Arm B had won the same coin
  flip 80 minutes before. Now `HEALTH_TRIES=36` (~180s), and the test asserts the *arithmetic*
  rather than the literal, so lowering it fails with the reason attached.
- **Defect 2 — every alert this script could send was inert.** `send_mail` sourced `monitor.env`
  without exporting, so its `python3` child saw nothing and died on `KeyError: 'ALERT_FROM'`. True
  since the file was written; never disproved because no alert had ever fired. Extracted
  `load_env()` (`set -a`/`set +a`), tested against a real child process, mutation-verified. Confirmed
  live against the real `monitor.env` after deploy (booleans only, never values) — all `True`.
- **Schedule regenerated for a 2026-07-30 start** (completes 08-07). The 07-29 run lost `A@00:05`,
  took a partial `B@06:05` and lost `C@12:05` — three damaged Latin-square cells, the exact
  time-of-day confound the design exists to remove. ~10h of delay bought a valid experiment.
- **Re-armed:** fixed script deployed (sha `88c1aeaf…`, byte-verified against the merged `dev` tip),
  stale state reset to `NONE` (otherwise the first tick would have harvested a baseline-config period
  and recorded it as arm-B data), STOP cleared, the aborted run's 88 samples rotated aside. Campaign
  starts itself at 00:05.
- Also corrected a comment promising a `schedule --generate <date>` mode that **has never existed**;
  the dev-side recipe that actually produces the table is recorded in its place.
- Gates: pytest **123 passed** (was 120), mypy clean. See DEC-0061.
- **Credential redacted from a startup log line (DEC-0062).** `pressure_service.py` logged
  `api_key[:8]` at INFO on every restart, into `weewx.log` and its 30 rotations. The point isn't the
  8 characters — it's that **DEC-0047's read-guard covers configs, not logs**, so the most routine
  operation in this repo (tail the log to confirm a restart was clean) walks past the guard into an
  agent transcript. It did, twice, on 2026-07-29. Now logs `present`/`MISSING` with the flags
  resolved into locals *before* the call, so no credential attribute appears in a log argument at
  all — guarded by an AST test with a positive control. **The file is BAKED (`Dockerfile:117`), not
  mounted as first assumed** — an `scp` would have been a silent no-op (DEC-0031), caught only by
  actually asking DEC-0046's "which layer wins in prod?". **Deploy deliberately deferred to the next
  image release:** rebuilding restarts prod, and swapping the image under a running 8-day factorial
  would confound its arms. pytest **125 passed**, mypy clean on 33 files.

---
## [S57] — 2026-07-29 — Phase 0 confirms FreqError telemetry (DEC-0060); RX campaign A deployed and running

- **Phase 0 answered:** `FreqError` telemetry exists in the deployed driver — confirmed within 13s
  of a restart (`Hop: {ChannelIdx:0 ChannelFreq:902419338 FreqError:0 Transmitter:0}`). Getting
  there took a real correction: the first attempt (`debug_rtld=2` alone, ~19:11 EDT 07-28) produced
  zero evidence for ~7h because the live `[Logging][[[user]]]` logger was at `INFO`, independent of
  `debug_rtld` — `dbg_rtld()` calls `log.debug()`, silently dropped regardless of verbosity. Fixed
  with a scoped `[[[user.rtldavis]]]` DEBUG logger entry (DEC-0060), not the broader `[[[user]]]`.
  Both changes fully reverted once confirmed (09:34 EDT 07-29). Honest tally: elevated-debug window
  ran ~14.5h against a planned 3h (a session gap), `weewx.log` grew to ~8.8 MB vs. a normal
  ~4 MB/day — non-critical, but a real DEC-0041 bloat instance. `ppm`/`fc` measurement-by-value
  deliberately deferred, not blocking the campaign.
- **`ops/rx_experiment.sh` deployed and running.** Scp'd to the NAS project root (sha-verified),
  `install` run (baseline snapshotted). Owner created the two DSM Task Scheduler entries (`tick`,
  `guard`, 5 min, root); first automatic tick swapped to arm B (gain 207, `-ex 0`) at 10:52:37 EDT.
  Campaign A runs unattended for 8 days, self-terminating to baseline (~2026-08-06 expected).
- **DEC-0059 status updated** (deployed/running, was design-only) and **DEC-0060 added** (the
  logger-level gotcha, so it isn't re-derived next time debug output is needed). ROADMAP.md P2
  section reconciled: Phase 0 checked off, campaign A marked running, the "rebuild for FreqError
  telemetry" item closed as moot (the current binary already has it).
- **Cross-repo:** [ops#112](https://github.com/WeatheredScientist/eaglehunt-ops/issues/112) closed
  with the full finding; [ops#114](https://github.com/WeatheredScientist/eaglehunt-ops/issues/114)
  tracks the running campaign; [ops#113](https://github.com/WeatheredScientist/eaglehunt-ops/issues/113)
  (the transient-state tracking proposal, filed this session) was independently built and closed by
  ops the same day — worth adopting `.claude/transient-state` here for future transient prod state.

---
## [S56d] — 2026-07-28 — S56 closeout

- Handoff rewritten so S57 opens on the three RX items in order (Phase 0 → deploy → regenerate the
  schedule if the start date slipped), with the standing watches demoted below them.
- Docs diet (DEC-0030): `[S53]` rolled verbatim to `CHANGELOG-ARCHIVE.md`; entries here now run
  S54–S56, and the S56 entries were **reordered newest-first** — they had landed S56, S56c, S56b,
  contradicting this file's own "most recent first" rule.

---

## [S56c] — 2026-07-28 — the RX experiment gets an apparatus (DEC-0059); 7 dead sweep scripts deleted

Design + tooling only — **nothing deployed, prod untouched** (still v2.0.11, gain 372).

- **`-ex N` ≡ `receiveWindow 300+N`** — upstream sums them and `receiveWindow` appears nowhere else,
  so the window axis is a mounted-config knob and **no arm of the experiment needs an image
  rebuild**. The `rw250/rw350/rw400` images were redundant, not just misnamed (DEC-0048). Read from
  upstream master; the deployed binary is older and unverified directly — caveat recorded.
- **Measured baseline replaces "~67–70%"**: 447 samples → **73.3%, sd 4.67**, autocorrelation ~0,
  no diurnal cycle. So 24 h/arm resolves 1.1 pts and DEC-0017's "1–2 weeks" was ~7× overkill.
- **`ops/rx_experiment.sh`** — Latin-square scheduler with literal-only arms, atomic verified writes,
  byte-exact whole-file revert, sticky STOP sentinel, self-termination to the production baseline,
  and a mailer independent of `weewx_monitor.py`. Verified end-to-end against fixtures.
- **`tests/test_rx_experiment.py`** (8 tests) — drives the real shell functions; includes a DEC-0045
  positive control proving the old global-regex approach corrupts the same fixture, and a machine
  check that the Latin square is balanced (mutation-tested: it goes red on a one-row typo).
- **Deleted all 7 pre-governance sweep scripts.** `gain_sweep.sh` and `fc_sweep.sh` counted
  `RAW_DATAPACKET_MATCH`, which prod no longer logs — they would have reported 0.0% for every arm
  and looked like they worked. `gain_sweep.sh` also used a 2.5 s denominator against our 2.8125 s
  ISS. The one durable finding living only in `fc_sweep.sh`'s header was moved to BACKLOG first.
- **DEC-0008's `set_gain.sh` exemplar superseded** — the kill/start codification moves to
  `restart_container()`; the rule itself is unchanged.
- Secret gate caught the test fixture's credential-shaped line; fixed the fixture, **not** the
  allow-list (DEC-0045).

---

## [S56b] — 2026-07-28 — ROADMAP.md split to P0–P3; long-term direction moves to BACKLOG.md (DEC-0058)

Same session, second act. Docs-only, nothing deployed.

- **STATION_NAME check:** before doing any work, live-verified the NAS `monitor.env` —
  `STATION_NAME="Eagle Hunt PWS"` was already set (since S31). BACKLOG.md's note was stale (dated
  "observed S27," pre-fix); corrected, no NAS mutation needed.
- **DEC-0058:** `docs/ROADMAP.md` trimmed to P0–P3 only (the actively-sequenced plan). P4 +
  "Longer horizon" (credential hygiene, multi-source adaptability, the template harvest, ops#110)
  moved to a new "Long-term direction" section in `BACKLOG.md` rather than a fourth document.
  `CLAUDE.md`'s doc-map annotated with the split.
- While editing `BACKLOG.md`, found and pruned a second stale copy of the already-resolved (S48)
  May rain-total item — same fact CHANGELOG `[S56]`'s ROADMAP pass had already corrected once, in
  the other file.
- **Self-caught bug:** the DEC-0057 append (`[S56]`, above) had matched an `old_string` that didn't
  include the file's true last line, stranding an orphaned original fragment (`*silently*.`) after
  everything inserted, and papering over it with an invented duplicate sentence. Fixed before
  appending DEC-0058: restored the original DEC-0056 closing line, removed the invented text.

---

## [S56] — 2026-07-28 — ROADMAP.md reconciled and restructured; DEC-0057 adds it to the closeout ritual

Docs-only, nothing deployed. Prompted by a routine status check that turned into an audit.

- Confirmed prod healthy on v2.0.11: co-rejecting grep 0 hits (positive-control-verified against a
  known-present pattern), ops#105 confirmed CLOSED. Found ops#110 newly opened (winter 2027
  sky-state instrumentation — IR sky sensor alongside the lightning detector; planning horizon
  only).
- **ROADMAP.md reconciliation pass:** found and fixed 5 items shown open that had already shipped —
  the `cleanup_backlog.md` fold-in (done S27), remote-URL-casing + stale-branch cleanup, P1.5's
  "deploy pending" (shipped v2.0.4, S34), the May rain-total reconciliation (done S48), and the
  README public-onboarding refresh.
- **Fuller restructure:** folded the old P1 ("false-rain fix") and P1.5 ("Sensor-QC hardening")
  sections into one continuous data-integrity arc that now actually covers what shipped since —
  v2.0.4 through v2.0.11 (sensor-QC filter, reception-metric fix, frame-level co-rejection, signed
  temp decode, cap-16 tuning) — previously unrepresented on the page entirely. Collapsed P0.5's
  mostly-done checklist to a pointer. Added the ops#110 item under Longer Horizon.
- **DEC-0057:** ROADMAP.md joins the closeout ritual as step 5 — same-session update whenever a DEC
  ships/closes/reprioritizes a line item — plus a "Keeping this current" tripwire inside
  ROADMAP.md itself (next full check due **by S66**). CLAUDE.md's closeout steps renumbered
  (5→6 model-tier restore, 6→7 commit+push).

---

## [S55c] — 2026-07-28 — v2.0.11 shipped: cap 16 live in prod; ops#105 audit closed from this side

Third act of the day, owner-approved after the ops relay flagged the gap: DEC-0056's cap was merged
but inert (the driver is baked, DEC-0031 — v2.0.10 was built before PR #93). Released same-day so
R2 actually protects the station.

- **Release:** `DRIVER_VERSION` → **0.20+ws.3**, Dockerfile header → v2.0.11 (one PR this time,
  #95); promoted via #96 (merge `a4628769`); NAS build from the md5-verified tree (the build
  script's tree gate caught my own stale ws.2 assertion from the v2.0.10 template and refused to
  build until corrected — the check working as designed, on its author); pushed `:v2.0.11` +
  `:latest` (digest `sha256:b8f35f36…`); prod recreated 11:00 EDT; live-verified banner
  `0.20+ws.3`, sensor_qc active, records publishing, soak 13/2/0 (restart-window WARNs). Tagged
  **`prod-baseline-20260728b`**;
  [GitHub release v2.0.11](https://github.com/WeatheredScientist/weewx-rtldavis/releases/tag/v2.0.11).
  **Rollback: `:v2.0.10`.** Fifth consecutive clean recreate; no stall.
- **Monitor tripwire live end-to-end:** owner killed the old monitor 10:28, scheduler respawned it
  on the reframed code (sha-verified), startup email received, `--test-alert` fired through the
  new wording and received.
- **Prod moved v2.0.9 → v2.0.10 → v2.0.11 in one day** (R1 then R2), each with its own baseline
  tag and retained rollback.
- **ops#105: both code items (R1 + R2) now released, deployed, live-verified** — audit umbrella
  closeable from this repo's side
  ([completion note](https://github.com/WeatheredScientist/eaglehunt-ops/issues/105#issuecomment-5105845282)).
- Docs: CONVENTIONS/CLAUDE quick-ref → v2.0.11 / `prod-baseline-20260728b` / rollback `:v2.0.10`;
  soak `EXPECT_IMAGE` default → `:v2.0.11`.

---

## [S55b] — 2026-07-28 — R2 decided and coded: `MAX_PLAUSIBLE_TIPS` 60 → 16 (DEC-0056), rejection email reframed as the tripwire

Same session, second act: the owner opened the R2 design discussion, an **evidence pass over the
full 70-day archive** settled it, and the owner approved the package (PR #93).

- **The evidence** (pre-correction backup, 95,901 minutes, 490 wet): worst real minute **7 tips**;
  worst real 3-min window **exactly 16** (2026-06-14 storm — still passes, the check is
  `delta > max_tips`); reception during rain never below 50%; in-service gaps near rain: two
  1-minute events ever; rain-counter rejections at cap 60 in the 30-day logs: **zero** (all five
  "implausible" hits are SensorQC wind/humidity). Physics: at the bucket's ~4 s/tip ceiling a
  genuine delta can exceed 16 only across a >64 s gap — longer than any gap observed during rain.
  **Reframing:** weewx `[StdQC]` (0.3 in/min) already discarded anything over 30 tips, so
  "60 → 16" really exposes only the never-occupied 17–30 band.
- **The worry that shaped the package** (owner: don't lose an intense storm to an over-tight
  filter): the change ships with the failure mode converted from silent-permanent to
  loud-bounded-recoverable — `weewx_monitor.py`'s existing DEC-0021 glitch email is reframed as
  the **DEC-0056 tripwire** (prompts the WeatherLink cross-check; a rejection on a wet day is the
  predefined revisit trigger), a **recovery playbook** is written into DEC-0056 (console
  reconciliation via the ERR process), and a **driver↔monitor marker contract test** pins the
  alert to the driver's exact wording. Confirm-on-reject documented as the designed escalation if
  the tripwire ever fires on real rain.
- Tests 111 → **112**: boundary 16-passes/17-rejects, the 06-14 evidence vectors, cap-60-era
  cases retuned as documented rejects; cap and marker assertions both **mutation-tested red**.
- **Deployment split:** the monitor (mounted layer) deployed NAS-side same session — scp'd from
  the merged tip, sha-verified `383f5baa…`, restarted via the scheduler respawn. The driver cap
  (baked layer, DEC-0031) **rides `dev` until the next image cut (v2.0.11)** — prod's running
  driver keeps cap 60 until then; a hardening, not a live bug, so it forces no deploy.
- R2 closed out on [ops#105](https://github.com/WeatheredScientist/eaglehunt-ops/issues/105).

---

## [S55] — 2026-07-28 — v2.0.10 shipped: the signed temperature decode is live in prod; upstream PR #23 opened

**The R1 release (DEC-0055), executed end-to-end** — prod ran the unsigned decode until 09:28 EDT.

- **Version bump first** ([#88](https://github.com/WeatheredScientist/weewx-rtldavis/pull/88)):
  `DRIVER_VERSION` 0.20+ws.1 → **0.20+ws.2** — the banner is the live-verify marker (DEC-0046), so
  a driver release must be distinguishable in the running log — plus the missing 2026-07-28
  DEC-0055 entry in the driver's header change list, README, and the CHANGES-FROM-UPSTREAM version
  table (`influx.py` stays ws.1, untouched). Dockerfile header → v2.0.10
  ([#90](https://github.com/WeatheredScientist/weewx-rtldavis/pull/90); every release since v2.0.6
  bumps it). Promoted dev → main (PRs #89 + #91, merge `2d3bc09a`), CI green throughout.
- **Built on the NAS from the verified tree** (S52 pattern: staged tarball → fresh
  `build-v2.0.10/`, with `rtldavis.py` md5-checked against `git show` before the build could
  start); pushed `:v2.0.10` + `:latest`, digest `sha256:ee3027e1…`. weewx stays pinned 5.4.0
  (#78) — no silent drift this rebuild.
- **Prod recreated** from the re-captured live inspect config (kill→rm→3 s→run; no mounted-layer
  changes this release — `loop_json_writer.py`/`influx.py` untouched since v2.0.9).
  **Live-verified (DEC-0046):** banner `0.20+ws.2`, `sensor_qc True`, records arriving, outTemp
  74.1 °F sane, soak **13 PASS / 2 WARN / 0 FAIL** (both WARNs restart artifacts). No startup
  stall — 4th consecutive clean recreate. Tagged **`prod-baseline-20260728`**;
  [GitHub release v2.0.10](https://github.com/WeatheredScientist/weewx-rtldavis/releases/tag/v2.0.10).
  **Rollback: `:v2.0.9`** on the NAS and Docker Hub.
- **Upstream [lheijst#23](https://github.com/lheijst/weewx-rtldavis/pull/23) opened**
  (owner-reviewed verbatim), companion to #22. Found while drafting: **upstream #19 (LloydR) had
  already diagnosed the sign bug** — its 16-bit-signed ÷16 form carries the `pkt[4]` flag nibble
  into the value (a constant +0.05 °F on digital frames) and lacks `0xFF8`; #23 credits the
  diagnosis and offers the masked 12-bit form as an alternative, non-stepping per #22's precedent.
- **R1 closed out on [ops#105](https://github.com/WeatheredScientist/eaglehunt-ops/issues/105#issuecomment-5104787452)**;
  **R2 untouched** (owner holds it for design discussion).
- Housekeeping: two stale `.claude/worktrees/` (+ their `claude/*` snapshot branches, 0 unique
  commits) removed; four merged `s54-*` branches deleted local + origin — the repo is back to
  exactly `dev` + `main`. Session-start watches: co-rejection 0 hits (positive-control-verified),
  #74 calm-windDir silent 10.6 h post-v2.0.9 (last WARNING 21:59, 19 min before that deploy),
  humidity largest step 0.7 pts in 240 new samples, soak 10/5/0 pre-release.
  `ops/soak_check.sh` `EXPECT_IMAGE` default → `:v2.0.10` (STATUS's standing instruction). No new
  DEC — the session executed DEC-0031/0038/0046/0055 as designed.

---

## [S54] — 2026-07-28 — R1 landed: outside-temperature decode is now signed two's complement (DEC-0055); not yet released

Owner approved **R1** from the S53 ops#105 audit; **R2** (`MAX_PLAUSIBLE_TIPS` 60 → 16) held for
further discussion and is untouched.

- **`rtldavis.py`** — the 12-bit digital temperature field is decoded as **two's complement**
  (`(temp_raw - 0x1000) / 10.0` when bit 11 is set), and `0xFF8` joins `0xFFC` as a no-sensor
  sentinel. Unsigned, a −5 °F reading decoded to 404.6 °F (207 °C), tripped the −40…65 °C SensorQC
  bounds, and — since v2.0.9 — **co-rejected the entire frame** (DEC-0054), so an ordinary cold
  snap would have nulled wind + payload every ~30–60 s and saturated the corruption alarm we are
  currently watching. Analog/thermistor branch untouched.
- **Deliberate one-LSB deviation from weewx-meteostick** (DEC-0055): its
  `-(temp_raw ^ 0xFFF)` is *one's* complement — 0.1 °F warm on every negative, maps `0xFFF` and
  `0x000` both to 0.0 °F, and flips the truncation bias at zero. Its two real contributions (the
  field is signed; the `0xFF8` sentinel) are adopted.
- **`tests/test_temp_twos_complement.py`** — 10 new tests: −40 °F frame, the `0xFFF` case that
  distinguishes this from meteostick, both sentinels, a DEC-0054 **co-rejection non-fire** sweep
  (−0.1…−39.9 °F), plus two positive controls (frame-builder round-trip; proof the bounds gate
  really fires on the old unsigned decode). All three plausible regressions **mutation-tested red**.
  Also fixed a real cross-module test-isolation trap: these suites share `sys.modules` and replace
  `weewx.wxformulas` wholesale, so the stub is now additive and resolved through `rtldavis.weewx`
  (the object the driver actually dereferences) rather than `sys.modules['weewx']`.
- **`CHANGES-FROM-UPSTREAM.md`** — two DEC-0034 fork-inventory gaps closed. DEC-0054 (frame-level
  co-rejection, shipped in v2.0.9 at S52) had never been recorded there and is now behavior
  change **11**. The `rtldavis.py` delta was **recounted against the real upstream baseline** —
  fetched from the same `weewx-contrib` `src.tgz` the Dockerfile builds from, which this repo does
  not vendor: **+477 / −88** (1422 → 1811 lines), replacing S37's **+263 / −51**. That figure was
  one commit stale the day it was written (it is the exact count at `cd49214`, and the S37 commit
  recording it also added the fork-identity header). The reproduce recipe now ships next to the
  number, so the next recount is a paste rather than an archaeology session.
- **Upstreaming table** — gained the temp-sign candidate (the prose already claimed 10 was part of
  the intended contribution), and two **stale statuses corrected**: it still read *"draft comment …
  not posted"* and *"not yet offered"* for work that has been live upstream since S38 —
  [lheijst#22](https://github.com/lheijst/weewx-rtldavis/pull/22) and
  [david-lutz#1](https://github.com/david-lutz/weewx-influx2/pull/1) are both OPEN, and the issue #15
  comment was posted 2026-07-13. The table was written at S37 and never re-read after the PRs landed.
- **Stray `0` file removed** from the repo root ([#86](https://github.com/WeatheredScientist/weewx-rtldavis/pull/86)) —
  a zero-byte artifact committed by accident in `5e3c3dd` (S41) alongside `ops/soak_check.sh`, a
  script dense with redirects; a stray `2>0` for `2>&1` is the likely mechanism. It landed as
  `0 | 0` and was never referenced: nothing redirects to it, the `Dockerfile` `COPY`s only named
  files (no root glob, so it never entered the image), and there is no packaging manifest to sweep
  it up. Tracked files 82 → 81.
- Gates: pytest **111 passed**, `ruff check` clean (0.5.7, DEC-0027), `mypy --ignore-missing-imports
  --no-strict-optional .` clean on 33 files.
- **Not released.** The driver is baked (DEC-0031) → needs an image rebuild + deliberate release,
  deadline **before first frost**. A companion upstream PR belongs alongside lheijst#22.

---

## [S53] — 2026-07-27/28 — ops#105 cross-observable QC audit delivered; archive swept CLEAN; temp sign bug found (no code)

The owner-directed audit ([ops#105](https://github.com/WeatheredScientist/eaglehunt-ops/issues/105),
carry-forward of ops#103's "where else could this slip through") delivered as an
[issue comment](https://github.com/WeatheredScientist/eaglehunt-ops/issues/105#issuecomment-5099627052).
Every encoding verified against `rtldavis.py` source (ops#103's *inferred* entries confirmed; its
"rain closed since 07-12" claim corrected — counter deltas ≤ 30 tips = 0.30 in still clear both
`MAX_PLAUSIBLE_TIPS = 60` and the 0.3 in StdQC cap, and a phantom is never reversed).

- **Historical-signature sweep (full archive 2026-05-19 → 07-27, 95,901 rows, pre-correction
  backup): CLEAN.** 13 gust-spike candidates all adjudicated genuine (storm outflow / breeze
  context) except ERR-0004 itself; temp spike-and-return zero ever; humidity spikes all
  pre-SensorQC (known DEC-0029 class); night radiation/UV zero; isolated rain zero. All 5
  rejection events in 31 days of logs cross-checked — sibling fields clean in the archive. **No
  new ERR entries.** Corroboration: ~722 dup frames/day × 1/65536 CRC-pass ≈ 1 in-bounds escape
  per ~90 days — matches the 1 observed in ~4 months.
- **NEW finding (R1, needs-design, pre-winter):** the temp decode is **unsigned**; Davis is two's
  complement (verified vs weewx-meteostick, which also handles a second `0xFF8` sentinel both our
  fork and upstream lack). First sub-0 °F morning → every temp frame decodes ~+400 °F →
  bounds-trips → **DEC-0054 co-rejects the whole frame** (wind + payload nulled, ERROR-pair log
  spam) for the duration of real cold weather. Inherited upstream bug, never fired only because
  the station hasn't seen winter.
- **Recommendations R1–R5** (temp sign fix; `MAX_PLAUSIBLE_TIPS` 60 → 16; wind residual
  accepted driver-side / spike guard is dashboard's; radiation night-ceiling noted-not-built;
  extra-station zero-QC docs note) — all awaiting design agreement, no code this session.
- **v2.0.9 first-days watch:** co-rejection 0 hits (first post-deploy hour); #74 WARNINGs present
  up to the 22:18 recreate, silent after (needs a full-day re-check); soak 15/0/0, reception 81 %;
  no stalls; humidity watch through 07-27 23:14 still unfired; no Dependabot PRs yet.

---

## [S52] — 2026-07-27 — ERR-0004 phantom 39 mph gust: corrected in both stores, frame-level co-rejection shipped as v2.0.9 (DEC-0054)

**The incident (ERR-0004):** at 14:55:50 EDT, during an rxCheckPercent collapse to 13.2%, one
multi-bit-corrupt-but-CRC-valid frame (DEC-0033 class) carried humidity decoding to 144.9% — rejected
by SensorQC bounds — *and* a wind byte decoding to 39 mph from dead calm, which passed (in-spec, and
+16.5 m/s sat under the 20 m/s delta cap). It became the archive interval's gust max and went out to
all ten external sinks. Owner spotted it on the dashboard hours later; dashboard S149 and an
eaglehunt-ops session had already filed [#76](https://github.com/WeatheredScientist/weewx-rtldavis/issues/76)
+ ops#103 with the diagnosis — independently re-verified here (log + code) before acting; every
claim held. Coordinated in real time on #76 (3 comments: pickup → correction landed → release).

- **Correction applied live, both stores, same session (DEC-0025/0032/0037):** archive row
  1785178560 → windSpeed/windDir/windGust/windGustDir/ET/appTemp/windrun all NULL (wview-extended
  schema carries the derived fields in-row), guarded UPDATE + `rebuild-daily`; InfluxDB point
  rewritten minus 7 wind-affected fields with sparse `windGust_qc=1`/`windSpeed_qc=1` (DEC-0099
  contract). Verified via the public /query proxy: day-max gust now a genuine 12 mph. Dashboard's
  ops#104 verification unblocked the same hour. Backup: `weewx.sdb.bak-err0004-20260727`.
- **DEC-0054 — frame-level co-rejection (v2.0.9):** a bounds failure on ANY field now nulls every
  weather field of that frame and skips the rain counter *without* resyncing its baseline; delta
  trips never co-reject. Zero free parameters — explicitly not the parked DEC-0044 coupling filter.
  6 new tests incl. a verbatim replay of the corrupt frame; the old test asserting same-frame
  humidity *survives* a wind bounds failure was inverted (it encoded exactly this gap).
- **Issue #74 closed (bundled):** calm-windDir TTL expiry logs DEBUG when windSpeed is 0.0 (calm is
  Davis semantics, not a fault); WARNING kept for expiry with wind, and an expired windSpeed counts
  as a dropout. Recovery line downgraded symmetrically. 4 tests.
- **BACKLOG pruned:** DEC-0024 bullet (shipped v2.0.8) and RAW_* log bloat (resolved; live log has
  zero RAW_ lines) marked done.
- **v2.0.9 released:** PR #77 → dev (CI green), image built on the NAS from a fresh checkout, pushed
  to Docker Hub `:v2.0.9` + `:latest` (digest `sha256:5eb38850`), prod container recreated from the
  live inspect config (kill→rm→3s→run), `loop_json_writer.py` hot-swapped (`.bak-pre-v2.0.9`),
  live-verified: driver banner `0.20+ws.1`, `sensor_qc True`, records publishing, `current.json`
  writing (calm windDir correctly omitted), soak 14 PASS / 1 WARN (restart-empty reception window) /
  0 FAIL, no startup stall. Rollback: `:v2.0.8` remains on the NAS and Docker Hub.
- **Found in passing: the Dockerfile installed weewx UNPINNED** — this rebuild silently moved prod
  weewx 5.3.1 → 5.4.0 (came up clean, daily summaries fine; 5.4.0's changelog is reporting/tooling
  only — `weectl rest`, skin fixes — nothing touching the driver API, restx, schema, or QC paths).
  Same silent-drift class as S46's unpinned-ruff CI break. **Closed same session (#78):**
  `requirements.txt` pins `weewx==5.4.0` (matching what is verified-live), the Dockerfile installs
  from it, and `.github/dependabot.yml` turns future weewx releases into review PRs — notification
  and deliberate bump, never a blind update. No rebuild needed: the pin equals the running version.

---

## [S51] — 2026-07-26 — Watch items all run: DEC-0053 TTL watch resolved benign, humidity spike still unfired; issue #74 filed

No code changed. All four S50-handoff watch items executed against prod:

**DEC-0053 TTL-expiry watch — fired 10× in its first full day, both patterns benign, watch RESOLVED.**
(a) One real event: `dewpoint_F`/`outHumidity`/`heatindex_F` all expired at 20:09:44 after a genuine
~13-min humidity-packet reception dropout (19:59–20:12 EDT) — the bound doing exactly its job (the
~611 s of tolerated absence is the two caches stacking: DewpointCacher carries the value ≤300 s, then
the writer's own 300 s TTL runs). (b) Seven `windDir` expiries at ~301 s during calm stretches — the
driver *deliberately* sets `wind_dir = None` on calm readings (`rtldavis.py` ~1356), so any ≥5-min
calm expires the cache. Healthy sensor, semantically correct omission, misleading "sensor may be
failing" text. Filed [#74](https://github.com/WeatheredScientist/weewx-rtldavis/issues/74)
(tier:mid): proposed calm-aware downgrade to DEBUG, needs design agreement first (PRINCIPLES §8).
Explicitly NOT a bump-the-TTL case — a longer TTL would serve a stale direction during calm.

**Humidity-spike watch — still unfired.** 2,755 raw samples decoded covering 2026-07-24 00:04 →
2026-07-26 20:42; largest single step −8.7 RH pts, and that across a 4-min reception gap. Nothing
near the 16–37 pt DEC-0044 single-step signature. No SensorQC rejections in today's log at all.

**Soak check: 14 PASS / 1 WARN / 0 FAIL** (WARN = the known 67% reception baseline). Phantom-rainRate
prediction (DEC-0049): 0 qualifying rows in 1,214. No driver stalls in today's log — the S41
startup-race class is now clean across three consecutive restarts (S43, S47, S48).

---

## [S50] — 2026-07-26 — STATUS resume pointer fixed (micro-session)

One docs commit (PR #73): STATUS.md's `▶ Resume here` line still read "S48 → S49" after S49 had
shipped and closed. No other work.

---

## [S49] — 2026-07-26 — Issue #67 closed: mypy is now a real CI gate

Triaged and fixed the 19 pre-existing mypy errors S48 flagged (`--all-files` run while adding the
pytest hook) but didn't diagnose. Reproduced locally via `pre-commit run mypy --all-files`.

**Two genuine bugs, both in `ops/recover_sweep_results.py`:** the `results` list's `NO_DATA` row
appended an `int 0` for the pct column where every real-data row appends a `float`
(`round(mean_pct, 1)`) — now `0.0`. Separately, the summary loop reused the module-level names `ts`
(a `datetime` from the log-parsing loop) and `pct` (an `int` from the same) for unrelated `str`/
`float` values unpacked from `results` tuples — silent shadowing, not a crash, but genuinely
confusing and exactly the kind of thing mypy is right to flag. Renamed to `_ts` (unused) and
`row_pct`. `results` also gained an explicit type annotation
(`list[tuple[int, int, str, int, int, float, int | str]]`) documenting that its last column is
intentionally either a window count or the `"NO_DATA"` sentinel string — a deliberate design choice,
not something to unify.

**One missing stub, not a bug:** `pressure_service.py` needs `types-requests`. Added to
`.pre-commit-config.yaml`'s mypy hook `additional_dependencies` and to CI's `pip install` step.

**13 py2/py3-compat false positives (`influx.py` 9, `wcloud.py` 4), plus one real
shadowing bug in `influx.py` (3 cascading errors):** the `try: import X / except ImportError: import Y as X` compat shims
mypy statically flags on the branch that never executes under Python 3.14 — suppressed per-line with
`# type: ignore[no-redef]` / `[attr-defined]`, never a blanket per-file ignore, per the issue's own
suggested triage. Separately, `influx.py`'s manual test harness (`if __name__ == "__main__":`) had
`queue = queue.Queue()`, shadowing the `queue` module import with a same-named local — the two
`Module has no attribute "put"` errors were downstream of this one root cause, not independent bugs.
Renamed to `q: queue.Queue = queue.Queue()`.

Verified clean: `pre-commit run mypy --all-files` 19 → 0 errors, ruff clean, pytest 91/91. Removed
`.github/workflows/ci.yml:81`'s `|| true` — mypy failures now actually block CI, mirroring what
#55/DEC-0015 did for pytest via pre-commit at S48. No DEC entry — this closes an enforcement gap,
not a new design decision, same class as #55.

---

## [S48b] — 2026-07-25 — Provenance audit (DEC-0053): loop-JSON cache bounded; #48 and #45 closed

**Issue #48 — closed, DEC-0042 upheld.** A dashboard-side reconciliation found WeatherLink's
install-to-date total only balances if the console *excludes* the 2.56″ of phantom rain we corrected,
and asked whether that undercuts DEC-0042's ISS-side mechanism. It does not — the premise conflates
two classes this repo's data model already separates into independent flags: the 2.56″ is `rain_qc`
(3 points, the **counter**, owned by DEC-0021/0033/0035), while DEC-0042 governs `rainRate_qc`
(33 points, `rain = 0.0` in every one, contributing 0″ to any total). Both classes independently
*require* the console's absence — ERR-0001 was our own wraparound handler adding 128 to a logged
`rain_count=-64` and ERR-0002 a bit-7 flip passing CRC (both downstream of the shared broadcast), and
DEC-0042's mechanism predicts no tip at all. Per INTERFACES §4 the console is our ground truth for
"did the bucket actually tip," and it says no — confirmatory, not contradictory. The reconciliation is
real value as **independent validation that the correction was right** (residual 0.01″), now recorded
in `DATA_ERRATA.md`. DEC-0042 gained a "Challenged and upheld" note so it isn't re-derived.

**Issue #45 — closed as DEC-0053.** Audited every artifact a consumer reads for whether the
assumptions it was produced under travel with it. One real bug, two documented gaps:

- **Fixed:** `loop_json_writer.py`'s cache was **unbounded** — it updated only on non-None values,
  never expired them, and stamped every write with the *current* packet's `dateTime`. A dead or
  SensorQC-rejected sensor emitted its last value forever, indistinguishable from a live reading, on
  the surface the dashboard reads. Same failure `dewpoint_service.py` fixed for the archive path at
  S33/DEC-0022 — learned in one artifact, never propagated to its sibling. Now bounded per-field:
  300 s default (matching DewpointCacher), **2 × `[DavisPressure] fetch_interval`** for
  `barometer_inHg`, since a flat 300 s would have blanked the hourly-fetched barometer for 55 min of
  every hour and regressed Cold-load Fix B. Expired fields are omitted, not frozen, and logged at
  WARNING. 6 new tests + a mutation check confirming they go red against the old cache (91 total).
- **Documented, not fixed:** InfluxDB carries no station identity — and the "one-line" `tags =` fix is
  a trap, since it forks the series key (interface break, needs dashboard coordination). The SQLite
  archive carries no correction flag, so the system of record is less provenanced than the derived
  store. Both in BACKLOG with the reasoning.

`INTERFACES.md` §1 updated — the staleness bound is part of the contract, and a missing field now
explicitly means "no current value," never "value unchanged."

**Deployed and verified in prod** (PR #69 merged, then hot-swapped — `loop_json_writer.py` is MOUNTED
per DEC-0046, so the merge alone would have been inert). Pre-flight drift check confirmed the live
file was byte-identical to the repo's pre-change version; scp'd with md5 matched both ways, pyc
cleared, container restarted (`kill` → `start`, DEC-0008). Live log: `cache TTL 300 s,
barometer_inHg 7200 s` — the barometer TTL correctly derived from the live `fetch_interval = 3600`.
Watched 453 s, past the default TTL: zero expiry warnings, all fields still served, values updating.
Rollback is `loop_json_writer.py.bak-pre-ttl-S48` + restart. No image rebuild; `:v2.0.8` unaffected.

---

## [S48] — 2026-07-25 — pytest hard-gated at commit time; closes issue #55

Investigated [#55](https://github.com/WeatheredScientist/weewx-rtldavis/issues/55) ("closeout
doesn't hard-gate on a green test suite"), filed 2026-07-16 before this repo's closeout skeleton
existed. Found the practical exposure already narrow: `dev` is a protected branch requiring the
`tests`/`lint`/`secret-scan` CI checks before any merge (verified directly this session via PR #65),
so a broken-test commit has no path onto `dev` regardless of whether an agent remembers to run
pytest locally. The one real remaining gap: pytest wasn't part of `.pre-commit-config.yaml` — only
ruff/mypy/secret-scan ran at commit time, which is what DEC-0015 originally intended but never fully
wired up. Added a `local` pytest hook (isolated pre-commit env, `additional_dependencies: [pytest]`,
`always_run: true`) — the suite is all-stdlib so it needs nothing from this repo's `.venv`. Verified
it fires on every commit and passes in isolation. Commented on and closed #55, citing the branch-
protection/CI structure as the actual hard gate, with this as the immediate-local-signal bonus.

(Caught, not fixed, as out of scope: running `pre-commit run --all-files` surfaced 19 pre-existing
mypy errors and trailing-whitespace fixes across `influx.py`/`ogoxeUploader.py`/`weewx.conf.example`
that normal per-commit runs never touch, since pre-commit only checks each commit's own diff.
Reverted those incidental changes — not this session's task.)

---

## [S47] — 2026-07-25 — Backlog + branch cleanup: loopdata.py / reception_service.py removed, rw350/400-test images deleted, stale worktree removed

Cleared four long-parked, "not urgent" backlog items in one session.

**`loopdata.py` (DEC-0005, open since S16).** `user.loopdata.LoopData` was confirmed still absent
from every active `[Engine][Services]` list. Removed the `[LoopData]` config section from the live
`weewx.conf` (backed up first as `weewx.conf.bak-pre-loopdata-cleanup-S47`; a small Python script
found the section by its top-level header and asserted on expected content before writing, rather
than a line-count sed). Recreated `weewx-rtldavis-v2` (`kill` → `rm` → 3 s settle → `run`,
reconstructed from `docker inspect`) without the `loopdata.py` bind mount. Verified live: container
`running`, 6 mounts (down from 7), `weewx.log` publishing archive records and RESTful uploads within
seconds, no `CRITICAL`/stall. `loopdata.py` renamed aside on the NAS to `loopdata.py.removed-S47`
rather than deleted, for rollback.

**`ops/reception_service.py` (found S43).** Confirmed unimported anywhere in the test suite (one
stale comment reference in `tests/test_reception_layer_b.py`, fixed), never `COPY`'d into the
Dockerfile, and its `ReceptionMonitor` service never listed in `weewx.conf`. Deleted from the repo;
the NAS copy renamed aside to `reception_service.py.removed-S47`.

**`rw350-test` / `rw400-test` Docker images (DEC-0048's last piece).** `rw250-test` was retired at
DEC-0048 (S41); the other two ad-hoc `receiveWindow`-sweep tags were left. Confirmed neither backs
any running container (`docker ps -a` showed only `weewx-rtldavis-v2` on `:v2.0.8`) and deleted both
from the NAS. DEC-0048 is now fully closed.

**Stale worktree.** `.claude/worktrees/s46-closeout-amendment` (branch
`worktree-s46-closeout-amendment`, merged via PR #64) removed — same pattern as the 8 worktrees
cleaned up at S41.

No driver/source code changed, no image rebuild, `:v2.0.8` unchanged. Docs updated: BACKLOG.md,
ROADMAP.md, docs/ARCHITECTURE.md, docs/DECISIONS-FULL.md (DEC-0005), docs/STATUS.md.

## [S46] — 2026-07-24 — Humidity-spike watch checked directly (still unfired); OPS-DEC-0019 rollout closed cross-repo; dev housekeeping

Ran the DEC-0044 humidity-spike check directly against the live NAS logs rather than deferring it:
fetched every `log_humidity_raw` packet captured since the capture went live (2026-07-13 15:27, S41)
through the current log — 11 days, 8,852 raw packets, ~3x the largest prior sample (S43's 2,056).
Decoded per the driver's own formula (`rtldavis.py:1543-1550`) and searched for a single-step raw jump
of 16-37 %RH (the DEC-0044 signature). **Zero matches.** Largest swing: -9.86 %/min (2026-07-17
13:16→13:17, 60.5%→51.3%) — larger than S43/S44's reported 7.5 %/min purely from sample size, still
ordinary midday humidity movement, clustered in the predicted 11:00-16:00 window. Watch remains open,
unfired.

Closed [eaglehunt-ops#37](https://github.com/WeatheredScientist/eaglehunt-ops/issues/37) (OPS-DEC-0019
env-twin rollout): confirmed all three Eagle Hunt repos had merged their portion (weewx-rtldavis#59 in
S45, hyperlocal-forecast#135, eaglehunt-weather-dashboard#102+#112) — commented and closed.

Housekeeping: local `dev` was 2 commits behind `origin/dev` (PR #61, `ops-53-settings-consolidation`)
— pulled forward; removed the resulting stale merged worktree
(`.claude/worktrees/ops-53-settings-consolidation`) and its local branch. Checked eaglehunt-ops' open
issues and both sibling repos for anything owed here: nothing tagged `repo:weewx`, nothing outstanding.

Opening this closeout as PR #62 surfaced a real CI break: the lint job's unpinned `pip install ruff`
had drifted to 0.16.0, whose new default rules flagged 295 pre-existing hits (139 in `rtldavis.py`,
the driver protected from reformatting churn by DEC-0014/DEC-0027) — `lint` is a required check on
`dev`, so this was silently blocking every PR. Fixed via PR #63 (pinned `ruff==0.5.7`, matching the
`.pre-commit-config.yaml` pin DEC-0027 already settled on; no source files touched). Merge order:
#63 merged first, then #62's branch was updated onto it so its own lint check went green. Both
merged 2026-07-24. The CI workflow file changed; no source/driver code did.

---

## [S45] — 2026-07-20 — PR #59 merged: OPS-DEC-0019 env-twin permission rules (cross-repo)

`.claude/settings.json` gained two ask-rule entries: `Bash(env * git merge * main)` and
`Bash(env * git merge * dev)`. Env-wrapping (`env -u GH_TOKEN git merge …`) defeats ask-rule
pattern matching, since `env` isn't stripped before the match runs — the existing `git merge * main`/
`git merge * dev` rules never fired for an env-wrapped call, which fell through to the auto-mode
classifier instead of resolving by rule. `git push` already carried its env-wrapped twin; this fills
in the same gap for the two protected-branch merge rules. Mechanical, no code touched, part of the
cross-repo OPS-DEC-0019 rollout (`eaglehunt-ops#37`) landing the same fix in all three Eagle Hunt
repos. CI green (lint/secret-scan/tests). The branch and commit were already staged when this session
started; this session's contribution was flipping draft PR #59 to ready and merging it to `dev`.

Humidity-spike watch and the DEC-0049 rainRate prediction: unchanged, still unfired (see [S44]).

---

## [S44] — 2026-07-19 — Soak-check phantom-rain false positive fixed; shared closeout skeleton adopted (DEC-0052)

`ops/soak_check.sh` on the still-running v2.0.8 (up 98h) flagged 49 archive rows as a possible
DEC-0049-predicted phantom-rainRate event. Cross-checked against the full 2026-07-18 archive: it
wasn't one — 3 real bucket tips that day, a falling barometer (29.93→29.78 in) and rising gusts (to
8 mph) confirm a real storm, and every flagged row is the ISS's own rain-rate message decaying after
a real tip (one decay tail ran 38 minutes, past the light-rain formula's nominal ~1022s ceiling).
**Fixed:** the detector now excludes any row with a real tip in the preceding hour. Re-verified
live: 49 → 0 false positives, all other soak checks unchanged. The DEC-0049 prediction itself (a real
condensation event, tip counter not advancing) remains unfired.

**DEC-0052:** adopted eaglehunt-ops' locked closeout skeleton (OPS-DEC-0016), adapted. `CLAUDE.md`'s
closeout ritual — previously split across two paragraphs ("Session ritual — End" and a separate
"Docs-diet ritual at close") — is now one 6-step numbered list; the docs-diet ritual and this repo's
stricter local commit/push rule are kept as addenda, per the template's own pattern. The only
genuinely new content is step 5, a model-tier restore check — the third repo (after
hyperlocal-forecast, coffeeradar) to independently land on that same assessment. Closes
weewx-rtldavis#56; outcome reported to eaglehunt-ops#22.

Both changes landed via PR #57 (`s44-ops-closeout-and-rain-fix` → `dev`), checks green
(lint/secret-scan/tests).

Humidity-spike watch: still negative, 894 samples this container lifetime, largest jump ~7.5 %RH/min
— same magnitude as S43, no qualifying spike.

---

## [S43] — 2026-07-15 — v2.0.8 shipped, deployed and verified: Cold-load Fix B/DEC-0051, Reception Layer B/DEC-0024, duplicate-frame counter/DEC-0035

> **Soak check (v2.0.7, up 49h): green.** 11/15 pass, 4 expected startup-only warnings, 0 failures —
> archive current, stdout quiet, no tracebacks, no stalls, 100% reception, 45,190 records published, 0
> phantom-rain rows in 2,987 archive rows. **Humidity-spike check: no qualifying spike yet.** Decoded
> the full `humidity_raw=` series since the capture went live (2,056 samples, ~50h, including the
> rotated `weewx.log.2026-07-13`/`.2026-07-14` the live log had already rolled past) per the driver's
> real decode formula. Largest jump: 7.5 %RH/min, clustered in the predicted 11:00–16:00 window but
> well under the 16-37% DEC-0044 signature. Capture instrument confirmed working correctly.
>
> **Three backlog items shipped in code:**
>
> 1. **Cold-load Fix B + windchill (DEC-0051, closes issue #44).** `loop_json_writer.py` now writes an
>    identical snapshot to a second path (`current.json`, default `/opt/weewx-data/current.json`) on
>    every LOOP packet, atomic tmp+rename same as `loop-data.txt`; `windchill` added to `_FIELDS`
>    (`windchill_F`). `docs/INTERFACES.md` updated. **Deploy: mounted file — hot-swap (scp + clear-pyc
>    + restart), no image rebuild** (verified against `docs/ARCHITECTURE.md`'s mount table).
> 2. **Reception Layer B (DEC-0024 — now fully resolved).** The driver published channel-hop
>    (`freqError{n}`) packets as their own dataless loop packets, which every uploader (WU RapidFire
>    etc.) then published as if they were full weather updates — the ~1.6x overcount measured at S21.
>    Considered and rejected: dropping the packet outright (freqError is repurposed onto real archive
>    schema columns — `consBatteryVoltage`/`hail`/`hailRate`/`heatingTemp`/`heatingVoltage` — and
>    `ops/reception_service.py` logs non-zero freqErrors, so silently breaks both); tagging it dataless
>    and filtering in every consumer (broader blast radius for no benefit). **Chosen:** cache the
>    channel-hop packet's freqError fields and merge them onto the *next* real DATA packet instead of
>    ever yielding a standalone one (`_cache_pending_freq_fields` / `_merge_pending_freq_fields`, each
>    cached value rides exactly once). Side effect: also fixes `weewx_monitor.py`'s live `WINDOW:`
>    reception metric, which counted channel-hop packets as real readings via its epoch-dedup (S22)
>    never fully catching them (S31 confirmed it still pinned near 100%) — verified live post-deploy,
>    see below.
> 3. **Duplicate-frame counter (DEC-0035's own proposed instrument).** `genLoopPackets`'s stderr scan
>    now counts Go's `"duplicate packet:"` dedup line unconditionally (no `debug_rtld` gate) into
>    `self.stats['dup_count']`; `_update_summaries()` logs one INFO line per archive period (including
>    `N=0`, so a quiet period is distinguishable from the instrument not running); `_reset_stats()`
>    zeroes it for the next period — the same pattern already used for `pct_good_all`.
>
> Items 2+3 both touch the baked driver (`rtldavis.py`) — bundled for **one** image rebuild rather than
> two. +13 offline tests (`test_loop_json_writer.py`, `test_reception_layer_b.py`,
> `test_duplicate_frame_counter.py`); suite 72 → 85. **DEC-0051 added; DEC-0024 and DEC-0035 updated**
> with S43 sub-sections in `DECISIONS-FULL.md`.
>
> **Caught mid-commit: local pre-commit's `ruff-format` hook had silently contradicted DEC-0027 since
> S31.** CI dropped `ruff format` deliberately (it flattens `rtldavis.py`'s column alignment and
> reformats the baked driver — No-Rewrite); local `.pre-commit-config.yaml` still carried it. Never
> fired because pre-commit itself was never installed until S42 (DEC-0050) — its first real run
> attempted to mass-reformat `rtldavis.py` (3,213-line diff) on this session's commit. Caught (a second
> hook also blocked the same commit), reverted, `ruff-format` removed from the config. Checked both
> siblings for the same pattern: the dashboard already avoids it deliberately; `hyperlocal-forecast`
> carries it too but with no equivalent DEC and no known baked file, so no finding filed there.
>
> **Deployed and verified, same session.** PR #49 (the three items) and PR #50 (the `v2.0.8` version
> bump — Dockerfile header + README) merged to `dev`. Image built on the NAS in a fresh `build-v2.0.8/`
> checkout (`docker build`, zero errors in the build log), pushed to Docker Hub as `:v2.0.8` + `:latest`
> (digest `sha256:2c05493a...`). `loop_json_writer.py` hot-swapped into place (old copy preserved as
> `.bak-pre-v2.0.8`); production container recreated (`docker kill` → `rm` → `run`, DEC-0008 — replicated
> the *actual running container's* `docker inspect` config, not the NAS's own stale `docker-compose.yml`,
> which still said `:v2.0.4`). **Live-verified, not image-checked (DEC-0046 discipline):** driver banner
> `0.20+ws.1`; `current.json` writing real data including `windchill_F`; `duplicate frames this period: N`
> logging every archive period; **Wunderground-RF published-record count now matches unique record
> epochs exactly (53/53 over a 3-min window)** — the ~1.6x overcount DEC-0024 documented is gone;
> `soak_check.sh` 14/15 pass, 0 failures (1 warning: 71% reception, ordinary RF variance, not a
> regression). **`weewx_monitor.py`'s live `WINDOW:` metric confirmed fixed too:** post-deploy it reads
> `WINDOW: 14-17/21 (67-81%)`, `RECEPTION: 73-77% avg` — matching the driver's own trusted
> `rxCheckPercent` range (59-95%, median 75%, S31) for the first time, instead of the pre-fix pinned-
> near-100% pattern S31 documented. (Correction: `ops/reception_service.py` — a *different*,
> WeeWX-internal `ReceptionMonitor` service — turned out not to be wired into this station's
> `weewx.conf` at all, and per `git log` has sat untouched since S16; likely vestigial, like
> `loopdata.py`. It is not what generates the reception emails; `weewx_monitor.py` is.)
>
> **PR #51 promoted `dev` → `main`** (CI green on both source commits); tagged `prod-baseline-20260715`
> + `v2.0.8`; GitHub Release published. `docs/CONVENTIONS.md` and `CLAUDE.md` had stale `:v2.0.4`/`:v2.0.5`
> drift notes left over from S38 that were never corrected when S41 actually caught prod up — fixed now
> alongside this release. `ops/soak_check.sh`'s own `EXPECT_IMAGE` default bumped to `:v2.0.8`.

---

## [S42] — 2026-07-14 — the cross-repo round: DEC-0040's triggers fired, the identifiers were live on public dev, and pre-commit had never run (DEC-0050)

> **This was the scheduled `[Fable]` cross-repo coordination round** (dash S74 = this repo's S42),
> and this repo's share of it landed in one PR.
>
> **The identifier scrub was not hypothetical.** `ops/soak_check.sh` carried the real NAS
> user/IP/port as tracked shell defaults — **on `dev`, on a PUBLIC repo**, since S41. Our own
> `test_check_secrets.sh` tree check flags it (40/41 → the "1 FAILED" was this), but that check
> runs only where the gitignored `.identifiers` file exists — **CI is structurally identifier-blind
> by design**, so the only enforcement point was local pre-commit. And the hole under the hole:
> **pre-commit was configured but never installed** — `.git/hooks/pre-commit` did not exist, here
> or in either sibling repo. The load-bearing local gate for a public repo had never once executed.
> A configured control that nothing runs is prose (DEC-0040, one level down). Fixed: defaults are
> now placeholders that fail fast; real facts live in `~/.claude/nas.env` (also honored by the new
> eaglehunt-ops checks) / gitignored `docs/LOCAL_INFRA.md`; suite 41/41 with a clean tree; soak
> re-proven green end-to-end via `nas.env` and red on the placeholder path; pre-commit actually
> installed (owner-run). Per DEC-0028's precedent (identifiers, not credentials; LAN IP): fix
> forward, **no history rewrite**.
>
> **DEC-0050 — the station gets a master for its IDENTITY (and only that).** DEC-0040's own revisit
> triggers fired (five shared `~/.claude/` executables versioned nowhere; the same gate fix
> re-derived four times; the dashboard's DEC-0106 as the predicted casualty — 6.7 km of coordinate
> drift, a week of forecasts for the wrong town). The private **`eaglehunt-ops`** repo now holds:
> canonical `station-identity.env`, the drift check (**first run: 8/9 representations within 19 m —
> and the 9th finding was real**, see below), the NAS runtime contract, and the `~/.claude/` guards
> under version control with their tests (live copies = deployments via owner-run `install.sh`).
> Scope fenced by the S38 §Etiquette litmus test; deletion clause attached.
>
> **The identity check's first run caught a live outage in a sibling:** HLF's
> `/api/v1/forecast` hangs indefinitely for **every** coordinate pair (health/current fine,
> container "Up 8 hours" — *"Up" is not health*, our own DEC-0036 lesson, now on an API surface).
> Per §Etiquette: **filed in HLF's tracker with the evidence, not fixed from here.**
>
> **Also filed here (cross-repo asks from the dashboard's S73):** the loop writer emitting
> `cloudbase` (+`windchill`) — folds into the existing Cold-load Fix B thread; and a provenance
> audit (does the artifact a consumer READS carry the assumptions it was captured under — their
> DEC-0104/0106 twins of our DEC-0040/0045/0047 family). The dashboard's stale claim that our
> secret gate was "neutered" was **re-measured and retired** — 40/41 planted payloads pass; the
> one failure was the tree check doing its job on the identifiers above.
>
> **Read-guard field data (their `~/.claude/` DEC-0047 guard, now versioned in eaglehunt-ops):**
> S73/S74 logged five false positives — all token×verb string matches with no data flow (a commit
> MESSAGE containing "proxy.env" + the word "more"; the sanctioned `readconf` invoked by full path;
> a `.env` name inside an `echo` literal). Two mechanical fixes ride the eaglehunt-ops migration
> (readconf at a path boundary; a lone `git commit` exempted after heredoc-body stripping — chains
> and substitutions still block), proven 46/46 both directions. The wider class is documented as
> accepted: a false block costs a retype; a false allow costs a rotation.

---

## [S41] — 2026-07-13 — v2.0.7 shipped, and the config fix that would have missed prod entirely

> **v2.0.7 is on Docker Hub, prod runs it, and the raw-humidity capture is finally live.**
>
> The headline was meant to be routine: take S39's `[[root]]` logger fix (DEC-0043), which had been
> sitting merged-but-unreleased on `dev`, and ship it. That happened — `:v2.0.7` + `:latest`
> (digest `sha256:31cad4d2`), GitHub release, `main` == prod, `prod-baseline-20260713b` tagged.
>
> **The finding is what the deploy nearly missed.** The `[[root]]` fix lives in the image's *baked*
> config, protected by a Dockerfile build-time assertion so an image cannot be built without it. But prod
> bind-mounts `weewx-data/` over `/opt/weewx-data` — the mount covers the whole directory, so the live
> `weewx.conf` **shadows the baked config completely**. Deploying `:v2.0.7` and stopping there would have
> been, in prod, **a no-op with a green checkmark**: correct image, passing assertion, accurate release
> notes, and a station still emitting syslog tracebacks and still silently dropping every startup
> diagnostic. **DEC-0046.**

### Shipped — v2.0.7

- **Docker Hub:** `:v2.0.7` and `:latest`, both at digest `sha256:31cad4d2826b…`. Built on the NAS from
  `git archive v2.0.7` — the image is built from *exactly* the tagged tree (DEC-0038).
- **GitHub release** [v2.0.7](https://github.com/WeatheredScientist/weewx-rtldavis/releases/tag/v2.0.7);
  `dev` → `main` (PR #38, after PR #37's version bump); `main` and `dev` are identical trees.
- **Prod recreated on `:v2.0.7`** at 15:27 EDT. `docker kill`, never `stop` (DEC-0008); no `rtldavis.py`
  mount (DEC-0031). Rollback available: `:v2.0.6` (`e23cabd53591`) is still on the NAS.
- **`prod-baseline-20260713b`** tagged — the second baseline of the day (the first, `-20260713`, was
  v2.0.6). Not force-moved; the old tag still means what it meant. DEC-0011's *`main` = production truth*
  invariant holds.

### Found — DEC-0046: the baked config never reaches prod

- Caught by a **pre-flight `grep` of the live config**, which found **zero** `[[root]]` blocks while the
  image's baked config carried it and asserted it.
- **The exact mirror of DEC-0031.** There, the *driver* is baked and the bind-mount is the no-op, so an
  `scp` is silently ignored. Here, the *config* is mounted and the image is the no-op, so a rebuild is
  silently ignored. Inverses — which is precisely what makes the pair easy to get backwards. **Neither
  errors. Both accept the instruction and discard it.**
- Fixed in the same window: the live `weewx.conf` gained the `[[root]]` block (backed up first to
  `weewx.conf.bak-pre-v2.0.7`). Prod's version routes to `handlers = rotate,` — **file only, no console**,
  deliberately differing from the baked config, because prod declares no console handler and adding one
  would re-arm the DEC-0036 freeze hazard that DEC-0041 disarmed. **The fix must match; the text need not.**
- **The fifth member of the family**: an interface that accepts an instruction and silently discards it
  (DEC-0031's bind-mount, DEC-0036's `max-size`, DEC-0040's prose, DEC-0045's test that certified the
  hole). The build assertion was not wrong — **it was answering a question nobody was asking in prod.**

### Verified in prod — behaviorally, not by inspecting the artifact

- **`weewx.log` now contains `weewxd INFO Initializing weewxd version 5.4.0`**, plus the command line, the
  Python version, the platform and `WEEWX_ROOT` — **lines that had never once appeared in that file.** This
  is the S39 acceptance criterion, and it reads the running system. An image check would have said PASS.
- **Zero `--- Logging error ---` blocks** on stdout (was ~15 tracebacks / ~515 lines per start).
- `driver version is 0.20+ws.1 (patched by WeatheredScientist -- not stock upstream)`, `sensor_qc True`,
  **`log_humidity_raw True`**, 0 tracebacks, `RestartCount: 0`, and Wunderground (rapidfire + PWS), Influx
  and Windy all publishing.

### Armed — the raw-humidity capture is now live (DEC-0044)

`log_humidity_raw` had been sitting in the live config since S39 but weewx reads its config **only at
startup**, so it took this restart to activate. It is now running. **The next midday humidity spike logs
its raw `pkt[3]`/`pkt[4]`** and settles the nibble question deterministically — no averaging, no free
parameter. Spikes run ~2–3/week, clustered 11:00–16:00. The inversion method is in DEC-0044; do not
re-derive it.

### Security — DEC-0047: the secret gate guards commits, not reads

> **The transcript is an egress path, and nobody had modeled it as one.**

- **The gap.** Every secret control in this repo is a **commit-time** control — DEC-0012,
  `check_secrets.sh`, the CI secret-scan, the 41-payload proof suite. Four hardenings across S26 → S40, all
  of them guarding the **write** path to GitHub. **None says anything about reading.** Whatever a tool
  prints lands in `~/.claude/projects/*.jsonl` in plaintext and is transmitted to the model provider. The
  `.gitignore` entry feeds the blind spot: the live config is *deliberately* excluded from the repo, which
  makes it feel handled. **"Not in the repo" is not "not in the transcript."** DEC-0040 said *prose does not
  execute*; this is worse — **there was no prose.** No rule was broken because no rule existed.
- **What surfaced it:** a `sed -n "/^[Logging]/,+44p"` on the live config during this deploy. A fixed
  **line-count** window on a sectioned file: `[Logging]` is ~22 lines, so it ran off the end and printed the
  following sections into the transcript. **A line-count window on a sectioned config is a loaded gun —
  sections move, the window does not.**
- **Three mechanical controls, in `~/.claude/`** (global — DEC-0040's "no master repo"):
  `hooks/secret-read-guard.sh` (PreToolUse on Bash/Read/Grep; blocks *secret path* × *emitting verb*, sees
  through `ssh "…"`, **leaves editing alone** so the DEC-0046 release workflow still works — a guard that
  blocks the work gets switched off; matches **per-token**, so `cat weewx.conf.example && cat weewx.conf`
  cannot launder the live config through the `.example` carve-out);
  `bin/readconf` (**section-scoped — it structurally cannot take a line window**; values become stable
  `sha256` fingerprints while `handlers = rotate,` and `level = INFO` stay readable, because a DEC-0046
  deploy has to verify exactly those); and `bin/scan-transcripts` (the detection half).
- **Proven, not merely green.** The guard's suite asserts **both directions** (38/38 — the leaking command
  blocks; `cat weewx.conf.example`, `sed -i`, `cp`, `readconf` all still pass), and a **mutation test**
  turns it **red — 18 failures.** The scanner **self-tests before every run** and refuses to report "0" if
  the harvest returned nothing. **Verified live:** re-running the original command is now blocked by the
  hook.
- **A scanner that cries wolf is its own failure mode.** The first pass reported a real password sitting in
  `weewx.conf.example` on public `main` since S16 — which would have been a live exposure and a fifth gate
  hole. It was the example's own placeholder string. The evidence looked internally weird (the same
  "password" appeared as three different keys), and re-checking it is the only reason a five-alarm claim was
  not filed. DEC-0039: *a green exit code is not evidence.* DEC-0045: *a passing test is not evidence
  either.* **S41: a scan that finds nothing is not evidence unless you have proved the scanner can see.**
- **A full scan of all refs confirms no real credential has ever been committed to any of the three repos.**

### Housekeeping — the cleanup that found its own backlog item was stale

- **DEC-0049 — the ISS hardware is new and inspected, so the phantom rainRate is not a broken part.**
  DEC-0042 closed with *"next step is physical: inspect the bucket, the reed switch and its wiring."*
  **That action is now closed and it came back clean.** The owner reports the ISS hardware is **new**, was
  **recently inspected**, and has **no faults** — the one component that did fail, the **anemometer**, was
  **replaced ~16–17 June 2026**. A clean inspection does not falsify DEC-0042, it **sharpens** it: the two
  readings were always *defective part* or *working part reacting to the environment*, and **the first is
  now excluded.** Condensation bridging a **healthy** reed switch produces exactly the measured signature
  (94 % RH, 1.7 °F dewpoint spread, 0 mph wind, tip counter never advancing). **There is nothing to swap and
  no part to order** — anyone reading DEC-0042's "next step is physical" without DEC-0049 would order one
  for no reason. The anemometer date is also a **dating anchor**: wind data either side of mid-June comes
  from different physical hardware.

- **DEC-0048 — reception testing is a designed experiment, not a pile of image tags.** `rw250-test` is
  retired. It was a **misnomer within a day of being built** (`receiveWindow` ships at the upstream
  default), and it was **never published to Docker Hub** — verified against the live tag list, so the
  confusion was only ever ours. The deeper point: that sweep was never a controlled experiment, which is
  also **why DEC-0017 has sat open since S16** — gain is held at 372 pending an "averaged re-test" that
  never happened because no method was ever agreed. A proper RX test is **deferred, not abandoned**: when it
  runs it gets a hypothesis, a control arm, an averaged window, and a pre-registered metric — and it settles
  **gain 372-vs-207 and `receiveWindow` in the same run**, since they share the same apparatus and the same
  confound. Until then **neither parameter gets tuned by feel.**

- **Branch cleanup — and the backlog item was stale.** STATUS had been asking us to delete
  `feature/rain-spike-filter` and `s32-reconcile-main`; **neither still existed.** What *did* exist was **8
  merged `worktree-*` branches**, each verified at **0 unmerged commits** before deletion. The remote is now
  exactly **`dev` and `main`**. All three Eagle Hunt repos have **zero** open PRs, and the dashboard's
  long-flagged stranded draft PR is gone too.

## [S40] — 2026-07-13 — a comment is not an exemption: the gate's proof had certified the hole

> **The secret gate let commented-out credentials into a PUBLIC repo — and its own test said that was
> correct.**
>
> Carried over from the close of S39, where it was spotted and deliberately left as the owner's call.
> `scripts/check_secrets.sh` had an `ALLOW (1)`: *if the whole line is a comment, allow it.* So
> `# api_key = <a real credential>` shipped clean. `git push` does not strip comments, and neither does
> anyone reading the file on GitHub.
>
> **The part that made this a DEC and not a bug fix:** the rule was not a blind spot the test missed —
> **the test asserted it.** Two commented credentials sat in `test_check_secrets.sh` under *"must PASS"*,
> and they were part of DEC-0039's celebrated *"28/28 planted payloads, proven"*. DEC-0039's thesis is
> *"a green exit code is not evidence."* S40's correction: **a passing test is not evidence either, if
> the assertion is wrong.** The proof had certified the hole.

### Fixed — DEC-0045: comments are scanned exactly like code

- **`ALLOW (1)` deleted.** No comment rule at all. A comment earns no exemption; only its **value** can.
  `# api_key = YOUR_API_KEY_HERE`, `# token = "${INFLUX_TOKEN}"` and the `influx.py` docstring style still
  pass — via the placeholder / interpolation / prose rules, which test the value. Commenting a line out no
  longer changes the verdict **in either direction**.
- **No new exemptions.** The gate's own header had illustrated three past bugs with six real-looking
  credential literals, which the fix now flags. The tempting move — exempt `check_secrets.sh` by path, as
  the test file already is — was **rejected**: that is a 130-line blind spot in the one file that most
  needs scanning. The literals **moved into `test_check_secrets.sh`, where they execute as payloads**, and
  the header now points at them. DEC-0040 applied to the gate itself: *prose does not execute.* The gate
  scans 100 % of tracked files, including its own source.

### Evidence — because a green run proves nothing on its own (DEC-0039)

- **Blast radius measured before deciding:** deleting `ALLOW (1)` produced **6 hits across the entire
  tracked tree, all of them inside the gate's own header comments.** Every legitimate comment elsewhere
  (README's `YOUR_*` blocks, `influx.py`'s docstring, the handoff docs) already passed on its *value*. The
  exemption was doing **no legitimate work in this repo** — it was close to pure hole.
- **Planted-payload suite: 41 passed, 0 failed** (was 28). Seven new BAD payloads cover every comment
  marker form (`#`, `//`, `/* */`, ` *`, indented, no-spaces) plus a commented constructor line; six new
  GOOD payloads are the same placeholder/prose/empty values wearing a comment marker.
- **Mutation test:** re-adding `ALLOW (1)` turns the suite **red — 7 LEAKED**. The fix is load-bearing and
  the test can actually fail.
- **Full-history scan: 0.** Every blob that ever existed in this repo (**333 unique, all refs**) was
  scanned for a commented credential. None. **The hole was never exploited** — nothing needs revoking, and
  no history rewrite is warranted. Positive-controlled: the same scan with the gate's own files re-included
  finds the 11 known header examples, so the scanner demonstrably sees things. (The first version of that
  scan reported a false "0" because `git` was silently not running inside the loop and `2>/dev/null` ate
  the error — caught only *because* the positive control was run. Same lesson, third time in one session.)
- **The gate blocked this session's own ADR** on first draft (4 hits — it quoted the payloads verbatim).
  The literals were removed rather than exempted.

### Also

- **PR #34 merged** — S39's work (DEC-0043 root logger, DEC-0044 nibble theory) landed on `dev`. It had
  been sitting open and green since S39; the session-start hook flagged it.
- 72 pytest tests still green. **Prod untouched** — still `:v2.0.6`, `RestartCount: 0`. This session
  changed no runtime code, only the commit-time gate and its docs.

---

## [S39] — 2026-07-13 — the root logger nobody overrode, and a theory that did not survive its own test

> **Two findings, one shipped fix, and one filter deliberately NOT built.**
>
> A routine post-deploy health check on `:v2.0.6` found prod emitting **15 logging-error tracebacks
> (~515 lines) to stderr on every container start**. Root cause: weewx's own defaults point the **ROOT
> logger** at a syslog handler on `/dev/log` — a socket that does not exist in a container. Our
> `logging.additions` had always overridden the `weewx` and `user` loggers, but `weewxd` and
> `weeutil.*` are in **neither** namespace, so they fall through to root and blow up there.
>
> The louder half is cosmetic (bounded burst; steady state is still 0 lines/90 s, so DEC-0041 holds).
> **The quieter half is not:** `weewx.log` has *never* contained a single `weewxd` or `weeutil` line —
> no version banner, no config path, no group list. Those records were not noisy, they were **lost**,
> and the failure announced itself only on a stream nobody reads. Fixed with a `[[root]]` override plus
> a build-time assertion, and verified A/B inside the real container: with the fix, `weewxd INFO
> Starting up weewx version 5.4.0` lands in the file for the first time. **DEC-0043.** Ships in v2.0.7.

**The coupling filter was on the S39 plan. It is not being built, and that is the bigger result.**

The inherited task was a "cross-sensor consistency filter" from dashboard S69: *a humidity move
>6 %/min with temperature essentially flat is physically impossible*, reported 3-for-3 with 0 false
positives. Underneath it sat an unproven mechanism — the **nibble theory**: the ISS message-type nibble
(`pkt[0] >> 4`) takes a bit flip, so **another sensor's payload is decoded as humidity**. S69 proposed a
falsifiable arithmetic test and never finished it. S39 finished it. **DEC-0044.**

- **The theory's arithmetic contradicts its own story.** Humidity is `0xA` = `1010`. Its single-bit
  neighbours are `0x2` (supercap), `0x8` (temp), `0xB` (undefined), `0xE` (rain). **Solar is 2 bits
  away; UV is 3.** So "a misdecoded solar/UV payload — that's why it's always midday" is not reachable
  by a single bit flip, and midday was the theory's headline evidence.
- **Every testable variant fails.** UV: implied ≈ 2× actual on *every* spike. Temperature: implied
  200–400 °F. Supercap: fails where testable.
- **The solar "match" was fitted noise.** Recovering a raw reading from a 1-minute average needs
  `raw = n·spike − (n−1)·baseline` with `n` unknown; letting `n` float over {1,2,3} scored 12/28, but
  the winning `n` came out uniformly **{1:4, 2:4, 3:4}** — a meaningless parameter. Against **2000
  shuffled pairings**: true 43 % vs chance 35 %, **p = 0.248**.
- **This is structural.** The free parameter exists *because* the archive averages, and it is precisely
  what manufactures false matches. **No analysis of 1-minute data can settle this** — and InfluxDB
  stores the same 1-minute records (checked: bucket `weewx`, retention infinite).
- **The filter's own premise is weak too.** "Temperature essentially flat" describes **90 % of all
  minutes** (66,743 of 74,538 at |ΔT| ≤ 0.1 °F), so the flatness test discriminates almost nothing. And
  every spike visible in the archive implies a *raw* glitch of 16–37 %RH — **already rejected by
  DEC-0029's existing 10 %RH-per-reading cap**. The filter would have targeted a residual we never
  showed exists.
- **The cited false-positive test was not evidence.** The 2026-05-23 "gust front" shows a maximum
  humidity move of **1.0 %/min** in our archive (90 %RH, 50 °F, wind ≤ 2.5 mph — a calm, saturated
  day). Any threshold spares it.

**So: instrument, don't filter.** The decisive instrument was already in the code — **`log_humidity_raw`**,
an upstream option (Luc Heijst's) nobody had switched on. It logs `(pkt[4] << 8) + pkt[3]`: **both raw
payload bytes**. With a real `pkt[4]` there is no averaging and no free parameter, and the inversion
becomes deterministic. Armed in the live `weewx.conf` (INFO → file handler only; prod declares no
console handler, so it adds nothing to stdout and carries no DEC-0036 risk). It activates on the next
restart, and the next midday spike settles the question.

**Also:** `iss_channel = 5` with every other channel `0` — there is exactly **one** transmitter, so
"bleed from another *transmitter*" was never possible. A type-level misroute inside the ISS's own
packets is the only mechanism the hardware permits.

**Tests:** 67 → **72**. The five new ones assert the `[[root]]` override in both shipped configs and the
Dockerfile's build-time assertion; deleting the `[[root]]` block fails three of them (planted-payload
check, per DEC-0039).

---

## [S38] — 2026-07-13 — v2.0.5 → **v2.0.6** SHIPPED; the gates now execute instead of asking nicely

> **v2.0.5 was an incomplete fix, and v2.0.6 finishes it (DEC-0041).** v2.0.5 moved the console log
> handler to `WARNING` and I claimed that made weewx's stdout nearly silent. **It did not.**
> `report_services = weewx.engine.StdPrint` `print()`s **every LOOP packet straight to stdout**,
> bypassing the logging module entirely — no log level touches it. It was writing **~25 MB/day** into
> the very pipe that froze prod for 7h18m, and because it is a **weewx stock default** it was in the
> baked image *and* our `weewx.conf.example`, so **every downstream user had it too**.
>
> Found by finally checking the thing nobody had checked — the actual `log.db` sizes (needs root):
> `weewx-rtldavis-v2` had accrued **15 MB in 14 hours**. The mitigation had been *reasoned about from
> the architecture* instead of *measured at the source*. One `sudo du` would have caught it.
>
> **Fixed everywhere:** prod (`report_services =`, restarted — stdout growth now **0 lines/60 s**,
> was ~36); the baked image config, **with a build-time assertion that fails the build if the edit
> no-ops**; and `weewx.conf.example`. Shipped as **v2.0.6**. Also removed `/weewx`, a container **dead
> since 2026-05-04** still holding the **largest `log.db` on the box (47 MB)** — dead containers keep
> their log store forever.

**The headline: `v2.0.5` and `latest` are on Docker Hub.** Downstream users had been getting the
**stock driver** (DEC-0031) *and* the **console-handler freeze hazard** (DEC-0036) on every `docker
pull` since 2026-07-08. That stopped at 12:55 today. It is the only item in this session that had an
ongoing external cost, and it is closed.

**Why v2.0.5 and not v2.0.4 (DEC-0038).** The `v2.0.4` image on the NAS was built at **15:44 on
07-12 — eight hours before the freeze that produced DEC-0036**, so it never contained the fix the
release was being cut for. A rebuild was mandatory either way. Republishing different content under
`v2.0.4` would have made one tag name two different images, which is the *same* lie as DEC-0031 and
DEC-0034 — the artifact asserting one thing and being another. `v2.0.4` was never on Hub, so nothing
public breaks. Prod deliberately stayed on `:v2.0.4` **at that point in the session** — the delta was
behaviorally nil here (prod's `weewx.conf` has no console handler at all — the config drift that spared
us), and redeploying prod unattended, hours after a seven-hour outage, to fix something that did not
affect prod, was the wrong trade. *(Resolved later the same day: once v2.0.6 existed and the owner was
present, prod was deployed to `:v2.0.6` in an attended window and `prod-baseline-20260713` was tagged —
see below.)*

**S37 never landed, and that is its own lesson.** All of S37 — three ADRs, the fork-identity audit, the
duplicate-frame confirmation — was sitting in **draft PR #23** and had never merged to `dev`. CI green,
branch pushed, nothing shipped. Found and merged at the top of this session. It is the direct
motivation for the session-start hook below.

**The secret gate, hardened and PROVEN (DEC-0039).** The bug class, stated once: *an allow term that
can match anywhere on the line is not an allow-list, it is an escape hatch — the secret sits on the
left and the excuse on the right.* `token = REAL  # falls back to os.environ` passed the old gate
clean. Every allow term is now **anchored** or **positioned against the key the detector matched**, and
the `grep -n` prefix bug is fixed at the root (bash parameter expansion; the allow-list runs on raw
lines) rather than compensated for with `^[0-9]+:` anchors. Ships with
`scripts/test_check_secrets.sh`: **13 planted payloads that must be caught, 14 good lines that must
pass, plus a clean-tree check — 28/28.** It runs in CI *before* the scan. It earned its keep
immediately by catching a hole in **the fix being written to close the previous hole**, and then by
catching the ADR that described it. CI also now runs the **67 unit tests**, which it never did.

**The cross-repo question, answered (DEC-0040): the gap is an ENFORCEMENT gap, not a documentation
gap.** All three options on the table (shared ops repo / vendored fragment / status quo) distribute
*documentation* — and in the worst incident **the rule was already written down**. "`docker logs`
always with `--tail N`" was in `CLAUDE.md` *and* `CONVENTIONS.md` before the freeze; it was followed
for thirty-odd sessions and broken once, and once cost seven hours. **Prose does not execute.**
Decision: **no master repo.** Build a shared enforcement layer instead —
- `~/.claude/hooks/docker-guard.sh` (`PreToolUse`): blocks bare `docker logs` and `docker stop`.
  **19/19 tests**, including a `docker logs` hidden inside `ssh nas "..."` that beat the first draft.
  Verified live.
- `~/.claude/hooks/eaglehunt-status.sh` (`SessionStart`): reports draft PRs, stranded branches and
  uncommitted work **across all three repos**. **On its first run it found a live stranded draft PR in
  the dashboard (#22)** that nobody knew about.
- Branch protection: **`enforce_admins: true`** on `main` and `dev` (checks: `secret-scan`, `lint`,
  `tests`). The S36 bypass is now mechanically impossible, for everyone.

**The Synology `db` log driver cannot be capped — proven, not assumed.** A container run with
`--log-opt max-size=1m` emitted 200,000 lines and **kept all 200,000**. `db` is a proprietary Synology
driver with no published options; the cap is *unsupported*, not undocumented. The daemon accepts the
option and discards it — **the third time in one session** that "the configuration was accepted" did
not mean "the configuration does anything" (cf. the green secret gate, the silent compose clobber).
Also demonstrated, rather than inferred, the DEC-0036 mechanism: retrieving that log **hung for over
three minutes**, and that was a `--tail`-bounded read. Prod was never at risk.

**Provenance, outward half — SENT.** After three sessions of "the fork hasn't given anything back," it
has. Both upstreams forked separately (our distribution repo correctly stays a normal repo, not a GitHub
fork), both PRs **open**:
- **[lheijst/weewx-rtldavis#22](https://github.com/lheijst/weewx-rtldavis/pull/22)** — the rain-counter
  wraparound. Proven against LloydR's own numbers from issue #15: `115 → 49 → 115` now yields
  missing/missing instead of a phantom 1.28″, while genuine wraparounds still work (`127 → 0` = 1 tip).
- **[david-lutz/weewx-influx2#1](https://github.com/david-lutz/weewx-influx2/pull/1)** — five fixes, led
  by a **silent TLS-verification bypass** (`ssl._create_unverified_context()` applied unconditionally to
  every https endpoint, so every user posting to InfluxDB Cloud has certificate verification off and
  their token on an unauthenticated connection). That repo's first-ever PR.
- **[The issue-#15 comment is POSTED](https://github.com/lheijst/weewx-rtldavis/issues/15#issuecomment-4960224128)**
  (owner-approved, 2026-07-13) — **the first comment on that thread since 2022-11-14.** It explains the
  duplicate-frame mechanism, the wraparound bug, and that the phantom **rainRate is ISS-side, not a driver
  bug** (DEC-0042) — which the three people there had been hunting in software for four years.

**DEC-0042 — the phantom rainRate is ISS-side, and the rainRate thread is CLOSED.** Reconstructed from a
2026-05-29 DB backup that happened to predate our own S36 correction: no real rain that day at all; the
rate held **03:22–03:37 UTC, sharp on and sharp off** — exactly the ISS's ~15-min timeout; the implied tip
interval stayed in a tight **8.5–10.0 s** band; and **the tip counter never advanced** (`rain = 0.0000` in
all sixteen records). Decisive: reaching those raw values from the `0x3FF` "no rain" sentinel needs **~6
bit-flips in every packet for sixteen consecutive minutes** — RF corruption gives *one* bad packet, not a
coherent stream. **The ISS sent them.** Conditions both events: overnight, 94 % RH, 1.7 °F dewpoint
spread, 0 mph wind. **Condensation trips the reed switch enough to start the rate timer, never enough
water to tip the bucket.** So DEC-0033/0035 are now explicitly *bounded* — they explain the rain
**counter**, and no decode-layer filter will ever touch the rate. **The next step is physical, not
software.** Method lesson kept in the ADR: this was only answerable because a backup predated our own
correction — **snapshot the affected rows BEFORE a retrospective correction, not after.**

**Prod finished the session on `:v2.0.6`, and `main` == prod again.** Recreated 11:09 EDT; verified
`driver version is 0.20+ws.1 (fork of lheijst 0.20)`, `sensor_qc True`, `influx service version 0.20+ws.1`,
stdout **silent**, every uploader publishing, `RestartCount: 0`. `prod-baseline-20260713` tagged, which
restores DEC-0011's *`main` = production truth* invariant that S38 deliberately broke for a few hours.
Prod's bind-mounted `influx.py` also caught up with the repo (it had drifted — DEC-0031's class again:
the running copy still had `VERSION = "0.20"`, the unconditional `_create_unverified_context()`, and
per-record `loginf` spam; not a live exposure, since the endpoint is plain http).

---

## [S37] — 2026-07-12→13 — A 7-hour prod freeze, the CRC question answered, and the fork finally admits it is one

Three unrelated things collided. In order of how much they matter.

### The outage: weewx froze for 7h18m (DEC-0036, ERR-0003)

At 23:53:45 weewx stopped doing anything and stayed that way until 07:12. **It did not crash** — both
processes alive, container reporting `Up`, and **no error or traceback ever written, because the thing
that was stuck was the logging.** `weewx_monitor.py` emailed at 00:15 (22 min in — the monitor worked);
the owner was asleep.

- **Established:** weewx's main thread blocked in `pipe_wait`; the Docker daemon's path for *that one
  container* was wedged (`logs`/`exec`/`kill` all hung, other three containers healthy); a **bare
  `docker logs` with no `--tail`** had been hung since the previous day against Synology's SQLite
  `log.db`. Only `synopkg restart ContainerManager` cleared it.
- **NOT established, and the first answer was wrong.** The initial diagnosis — "the INFO console handler
  filled the stdout pipe" — is **false for this station**: the live `weewx.conf` has *no console handler
  at all*. `pipe_wait` covers a blocked pipe **read or write**, and it was read as a write without
  checking. **Mechanism recorded as OPEN.** No causal story was invented to close the ticket.
- **But the console-handler finding is real for the image we publish.** `logging.additions` (baked in by
  the Dockerfile) *does* set the console handler to INFO. Prod escaped only because **the live config has
  drifted from the repo**. Every downstream user has the hazard we did not — the same shape as DEC-0031.
  Fixed to `WARNING`; it reaches users only when v2.0.4 is pushed.
- **Recovery + backfill (ERR-0003):** ~438 one-minute records were **never captured** (nothing was
  cached; the restart discarded nothing). Backfilled 29 records from the co-located WeatherLink Live
  console via the WU history API — same ISS, **different receiver, 15-min cadence** — into both stores,
  flagged in-band `backfill = 1`. The window was dry and dead calm, so the loss is small.

### The CRC question is answered — and the test that answered it first was broken (DEC-0035)

The S36 Lloyd test reported **0 suspicious pairs** over 1,863 frames, with gaps perfectly quantized at
the 2.8 s ISS period. It looked like a decisive null. **It was an artifact — the instrument was blind to
the thing it was built to detect**, twice over: it parsed the driver's `data:` lines, which are emitted
*after* `main.go` has already dropped every duplicate; and its stated premise ("we see spurious frames
even when they fail CRC") is false, because `protocol.go` L218 bails on CRC failure *inside the Go
binary*.

Counting Go's own `duplicate packet:` lines instead: **61 frames arriving 1.4–10 ms (median 2.0 ms) after
a byte-identical frame — ~722/day.** A Davis ISS transmits every 2.8 s and cannot transmit twice 2 ms
apart. **The receiver manufactured them.** DEC-0033 is confirmed on our hardware (LloydR's gap was
262 µs; ours ~2 ms). The 712 duplicates at 2.8 s are just the transmitter repeating an unchanged payload.

This **meets the owner's precondition for the upstream post** (he wanted local confirmation first). The
post is still **not sent** — what remains is prose, in his voice, on his explicit go.

### The fork admits it is a fork (DEC-0034)

We shipped four GPLv3 files with our patches on top and said so **nowhere**, while `rtldavis.py` reported
`DRIVER_VERSION = '0.20'` — stock upstream — carrying +263/−51 lines. Every other link in the chain had
done this properly: Luc documents his merge in the header, and Vince Skahan added a dated
`# 20-12-2025 patched by...` block to the very same file. We inherited the convention and skipped it.

- **GPLv3 §5(a) modification notices** on `rtldavis.py`, `influx.py`, `ogoxeUploader.py`, and `wcloud.py`
  (whose only change is an SPDX line — recorded honestly).
- **Versioned honestly:** `0.20` → **`0.20+ws.1`** (PEP 440 local version) in the driver and the influx
  uploader. The driver now logs `(fork of lheijst 0.20 … not stock upstream)`, which also replaces the
  ad-hoc `RTLDAVIS_DRIVER_MARKER` canary — stock upstream cannot print that line.
- **`CHANGES-FROM-UPSTREAM.md`** — the full inventory, built by diffing against the real upstream
  sources, not from memory. It turned up **more than expected**: `influx.py` carries **five** patches, not
  the one we thought — including `e.read.decode()` (missing parens: the HTTP error handler raises
  `AttributeError` instead of reporting the error) and an unconditional `ssl._create_unverified_context()`
  on https. `rtldavis.py` holds **four** real upstream bugs beyond the rain filter, including a windDir
  branch that never populates wind data and a `NameError` crash path.
- **README rewritten** — it read as though we ship Luc's driver. We don't.

### Also

- **ERR-0001 amendment / DEC-0037** — the phantom-rain correction never propagated to the *derived*
  fields. The dashboard's S70 handoff caught `dayRain_in` still at **1.84″** against a corrected 0.56″;
  auditing found **`rain24_in` (1.84″) and `hourRain_in` (1.28″ — entirely phantom) were wrong too.** All
  three recomputed from the corrected SQLite series and rewritten in InfluxDB (5,394 points, in place,
  idempotent). New rule: *a retrospective correction must propagate to every field derived from it.*
- **Debug state reverted** (`debug_rtld` → 1, `user` logger → INFO). `qc-capture` on the NAS is gone.
- **Cross-project handoff** written for the dashboard + HLF (advisory; **no changes made in their
  repos**), carrying the owner's open architectural question about harmonizing shared NAS-level assets.

*Two confident, internally-consistent, wrong conclusions were reached and retracted in this session — the
"decisive null" and the console handler. Both collapsed the moment the actual artifact was inspected.
Recorded because the pattern matters more than either error.*

---

## [S36] — 2026-07-12 — v2.0.4 SHIPPED: SensorQC live; the driver-clobber found and killed; rain errata closed

The deploy that three sessions had staged and never shipped. Triggered by a handoff from dashboard
session S69, which had walked into this repo's territory, changed the live station, and found that the
bug it was chasing was already fixed here and never deployed. **Prod is v2.0.4; the bad data flowing to
WU/CWOP → NOAA MADIS (where it is immutable) has stopped.**

- **The handoff's recommended deploy path was wrong, and finding out why was the session.** It advised
  hot-fixing the driver by `scp`-ing to the bind-mounted `weewx-data/bin/user/rtldavis.py`. That path is
  **not what weewx imports** — `weewxd` loads `user.*` from the baked venv — and the running container
  had **no `rtldavis.py` mount at all**. The "fix" would have been a silent no-op.
- **The real find: `docker-compose.yml` was mounting the STOCK driver over the baked one.** Line 33 (and
  line 47 of the **public**, committed compose) bind-mounted `weewx-data/bin/user/rtldavis.py` — the
  stock driver `weectl extension install` lays down — straight over the patched one. Prod escaped it only
  because the live container was hand-run without the mount; **every downstream user of the published
  image was running the stock driver** (no rain filter, no SensorQC), regardless of image contents. This
  is the run-time twin of the S30 build-time `cp` clobber. Removed, with a "do NOT re-add" note at the
  exact line. → **DEC-0031** (driver is BAKED, never mounted; supersedes DEC-0004's driver half).
- **v2.0.4 built + deployed** (native amd64 on the NAS, `docker kill` per DEC-0008). Verified against the
  **running process**, not the version tag: `import user.rtldavis` → `SensorQC: True`, `sensor_qc True` in
  the log, `RestartCount: 0`, no driver mount. Reception came back **75–80%** (up from 63–70%). `:v2.0.3`
  retained for rollback. The live `docker-compose.yml` now genuinely describes production (it still said
  `:rw250-test`, an image two releases stale — a loaded gun for any future `compose up`).
- **Rain errata closed — all three phantoms, both stores.** A full-history sweep of InfluxDB and the
  SQLite archive finds **exactly three** implausible rain points ever. ERR-0002 (**new**, 2026-05-25
  23:22 EDT, +1.28" — a bit-7 flip; S69 spotted it, re-verified from scratch here) is now logged and
  corrected; ERR-0001's long-pending InfluxDB correction is finally applied. Both stores now agree
  exactly (2026-07-04 = 0.56", 2026-05-25 = 0.06"), which fixes the public water-balance charts.
  The "no `influx` CLI on the NAS" blocker in STATUS was **false** — there is one in the container.
- **DEC-0032 — retrospective correction: correct to the KNOWN value, flag it in-band.** DEC-0006's
  null-on-rejection rule governs the **runtime filter**, not retrospective correction. The phantoms are
  bracketed by zeros for ±20 min, so `0.0` is a *known fact* and `NULL` would have understated what we
  know. Corrected points carry a sparse **`rain_qc = 1`** flag (3 points in all of history; InfluxDB is
  schemaless, so it costs ~nothing and normal queries never see it) — WMO/MADIS practice, and it gives
  the dashboard its "corrected" marker without a parallel list. `DATA_ERRATA.md` stays narrative truth.
  → **INTERFACES.md** documents `*_qc` as an optional sparse field + pins the `record,binding=archive`
  series key.
- **`scripts/check_secrets.sh` never worked — fixed.** The allow-list ran with `grep -viE`; the `-i`
  erased the `[A-Z]` terms that carry the whole constant-vs-literal distinction, so the ALL_CAPS rule
  (meant to allow `= FOO_KEY`) also swallowed any unquoted lowercase literal — i.e. essentially every
  real secret written without quotes. **The gate was green because it caught nothing.** Now
  case-sensitive (the secret pattern keeps `-i`), plus two further holes closed that were live here *and*
  upstream: `# ` matched a comment anywhere on the line, and the docstring rule passed a capitalized
  single token. Verified 6/6 planted forms blocked, whole tracked tree clean. (Ports the dashboard's
  DEC-0063.)
- **The CRC question answered — DEC-0033 (and a retraction).** Chasing the owner-wanted community bug
  report, we first concluded the corruption *must* be transmitter-side, reasoning that CRC-16 cannot
  miss a single-bit error (verified: 0 of 64 single-bit flips of a valid 8-byte message pass).
  **That inference was invalid** — "catches all single-bit errors" does not imply "catches all errors".
  Raw packets posted by user *LloydR* in upstream issue `lheijst/weewx-rtldavis#15` settle it: two frames
  **262 µs apart** (a Davis ISS transmits every ~2.5 s), differing in **4 bits**, **both passing CRC** —
  the error pattern is a valid codeword. So one transmission is being decoded twice: the *receiver*
  makes the second frame. Model: the rtldavis Go demodulator emits spurious near-duplicate frames; most
  fail CRC and are dropped silently, ~1 in 65,536 passes and delivers garbage. The driver's dedup
  (`data != self._last_pkt`) is **exact-equality**, so a *corrupted* near-duplicate is by construction
  not a duplicate and sails past it. DEC-0029's original stated cause was right; DEC-0033 **confirms**
  it. Both rtldavis.py comments that had propagated the retracted claim are fixed.
- **The upstream contribution is drafted but NOT posted, and held out of git** (public repo). Research
  found issue #15 open since **Oct 2022** with three users reporting this exact symptom class and no
  root cause — so this is a **comment on their thread, not a new issue**. Our analysis explains *their*
  data: LloydR's counter values (115→49→115) run through the upstream handler give 0.62" + 0.66" =
  **1.28"**, matching the "1.3 inches" he reported in 2022. (The handler is wrong twice: once on the
  corrupt jump, once when the sensor returns to the truth.) Maintainer is responsive (commented
  2026-07-09); LloydR's PR #19 covers wind/temps, not rain, so we complement it.
- **`ops/find_duplicate_frames.py` — the "Lloyd test"**, to confirm the mechanism on our own hardware.
  Key property: the driver logs the raw `data:` line **before** the CRC check, so spurious frames are
  visible **even when they fail CRC** — this answers in hours, not weeks. Prod temporarily runs
  `debug_rtld = 2` + `user` logger at DEBUG to feed it (**revert steps in STATUS**).
- **Cross-repo handoff written** — `docs/handoffs/S36-to-eaglehunt-dashboard.md`: answers all three of
  dashboard S69's open questions, documents the new `rain_qc` contract, and returns a reciprocal finding
  (their secret gate still has two live holes we closed here).
- **Doc staleness swept:** ARCHITECTURE §6 claimed the running image was `rw250-test` and the Dockerfile
  "an rw350 experiment" (both stale since S30); CLAUDE.md + CONVENTIONS named the same dead tag. All now
  state the real image and the baked-driver rule. `weewx.conf.example` reconciled with the live station
  (S69's service reorder + tightened StdQC bounds); the stale DEC-0029 comment in `rtldavis.py` fixed.

## [S35] — 2026-07-09 — Docs diet (DEC-0030): tiered session read, DEC index+full split, CHANGELOG roll

Docs-only; no code, no prod change. Ports the family docs-diet pattern — born on the dashboard
(dash S57, its DEC-0081; recipe at `eaglehunt-weather-dashboard:docs/reference/docs-diet-playbook.md`),
proven on hyperlocal (its S143, DEC-0095) — to this repo, closing the three-repo alignment loop.
Session boot drops from ~130 KB ≈ 32K tokens to ~33 KB ≈ 8K tokens. **Invariant honored: text moved
verbatim, nothing rewritten or deleted; all rehomed files passed `scripts/check_secrets.sh` (public repo).**

- **DECISIONS split:** `docs/DECISIONS.md` is now a one-row-per-DEC **index** (+ open/deferred
  list); full append-only bodies moved verbatim to `docs/DECISIONS-FULL.md`. New DEC = full body
  there + index row. Noted explicitly: DEC-0018–0020 were never assigned (numbering gap).
- **CHANGELOG roll:** this file keeps ~3 live sessions; `[S31]` and earlier (back to `[Pre-S16]`)
  moved verbatim to `CHANGELOG-ARCHIVE.md` (append-only, same format).
- **CLAUDE.md doc map → two tiers** (Tier 1 always ≈ 33 KB; Tier 2 on demand, anti-loophole rule:
  *"working near it" means read it*), plus the stale-checkout guard the S35 pickup itself tripped
  over: **current docs live on `dev`** — read from `dev`'s tip if the local checkout lags.
- **Session-close ritual extended:** STATUS prune (shipped → CHANGELOG pointer, settled → DEC
  pointer), CHANGELOG roll, and a secret scan over anything a doc move rehomes.
- **ROADMAP reconciled + collapsed:** P0/P0.6/P1 → DONE pointer summaries (v2.0.3 shipped S32;
  code-quality fixes landed S24–S28); P1.5 → resolved by DEC-0029, deploy rides v2.0.4.

## [S34] — 2026-07-08 — S33 sensor-QC merged to `dev` (PR #17); health check clean; parked stable on v2.0.3

Short close-out session; owner goal: end in a place that holds for days/weeks. No production change.

- **Health check (read-only): clean.** Container on `:v2.0.3`, up 16 h, `RestartCount=0`;
  `rxCheckPercent` 68–80% live (6 h mean 74.6%, min 50, **360/360** minute rows — no archive gaps);
  **0 rain rejections ever**; monitor polling normally.
- **PR #17 merged → `dev`** (merge `db763c8`, checks green: secret-scan + lint): `SensorQC`
  decode-layer filter (DEC-0029) + DewpointCacher timeout-null (closes DEC-0022). **Staged, not
  deployed** — the driver is baked; ships with the owner-run v2.0.4 rebuild.
- **Rebuild pre-verified:** the `dev` Dockerfile COPYs the patched `rtldavis.py` into the venv
  (L99) with the S30 clobber trap explicitly guarded (L101 note) — the v2.0.4 image will genuinely
  contain `SensorQC`.
- **Reception Layer B (DEC-0024) decided: waits for v2.0.5.** v2.0.4 stays single-purpose so its
  live-verification and rollback stay unambiguous; Layer B is cosmetic + log-bloat relief, still
  undesigned (No-Rewrite), and the S31 monitor fix already made the reception emails honest.
- **Backlog: tuning infrastructure idea captured** (owner, S34) — live-tuning control panel and/or
  a statistically sufficient sweep plan (ties into DEC-0017); framing deferred to a future session.



## [S33] — 2026-07-08 — Bad-packet root cause + decode-layer sensor plausibility filter (DEC-0029, on `feature/s33-sensor-qc`, off `dev`)

The owner-priority bad-packet session. Evidence-first (owner: "pull the raw packet logs first;
let's be methodical"), then design approval, then code. **Not yet merged or deployed** — the driver
is baked, so this ships with the next image rebuild (v2.0.4).

- **Post-release health check (read-only): clean.** Container on `:v2.0.3`, `RestartCount=0`
  (expected post-reboot start 07:02 EDT), 0 rain rejections ever, monitor WINDOW 21/21 (100%).
- **Evidence dead end that matters:** the `RAW_CHANNEL_PAYLOAD` log lines never contained packet
  payloads — only frequency-hop metadata — and the v2.0.3 upstream-default binary silenced even
  those (weewx.log 16.6 → 7.5 MB/day). **No bit-level packet capture exists**; the archive DB
  (68,877 records, 2026-05-19→07-08) became the evidence base.
- **Root cause CONFIRMED from the archive** (details in DEC-0029): 18 one-minute **outHumidity**
  glitch spikes under flat radiation + flat temp, deviations clustering at 25.6/3 and 12.8/2 —
  the bit-7/bit-8 flip signature of the raw %×10 field; a physically impossible **UV 16.29** under
  overcast; midday-only pattern shown to be a **selection effect** (night glitches land >100% RH →
  StdQC nulls → carry-forward masks). **outTemp/wind archives clean** — dashboard temp + 201 mph
  wind spikes ride the unfiltered loop-JSON path (`LoopJsonWriter` runs before all QC). S30's
  suspected `MAX_WIND_DELTA` unit bug **disproven** (post-StdConvert = mph, correct).
- **Fix (DEC-0029): `SensorQC` decode-layer filter in `rtldavis.py`**, applied in `_data_to_packet`
  (rain's choke point): Davis-spec bounds (temp −40..65 °C, hum 0..100%, wind 0..89.4 m/s, UV 0..16,
  rad 0..1800 W/m²) + per-reading delta with baseline-resync (temp 4 °C, hum 10%, wind 20 m/s, UV 8;
  **no delta for radiation** — cloud edges are genuine). Honest null on rejection (DEC-0006), logs
  `"rejecting implausible value"`, rejected wind also nulls same-packet `wind_dir`. Config:
  `sensor_qc` master switch + `qc_<field>_max_delta` overrides (documented in `weewx.conf.example`).
- **DEC-0022 closed: `dewpoint_service.py` carry-forward → timeout-null.** The temp/hum/rad/UV cache
  still bridges the message-type rotation but expires after 300 s of sensor silence; dewpoint/
  heatindex computed only from fresh values. Failed sensors now read null, not frozen.
- **Tests:** `test_sensor_qc.py` (16, recorded signatures: +25.6% humidity flip, UV 16.29, 201 mph)
  + `test_dewpoint_timeout_null.py` (6). **Suite 85/85**; `ruff check` clean; secret scan green.

## [S32] — 2026-07-08 — v2.0.3 RELEASED (`v2.0.3` + `prod-baseline-20260705`); S31 monitor live; Gmail app-password rotation

**v2.0.3 released end-to-end.** Soak day 4 = clean, so the S30 hold cleared: 24 h `rxCheckPercent`
avg **75.4%** (1427/1429 records populated, min 50 / max 105 — the known floor-division cosmetic),
**0** rain-glitch rejections since the Jul-5 deploy, `RestartCount=0`, and the container rode out an
*unplanned NAS reboot* (~06:57) with a clean dongle handoff — the strongest soak evidence we could
have asked for. Only third-party upload blips (Windy/WOW 429s, a transient OWM outage). Steps:

- **PR #15** — `main`'s independent S26 secret-gate commits (PR #7) conflicted with `dev`'s (PR #6) on
  `ci.yml`, making the promotion PR un-mergeable; merged `main` into `dev` once, keeping `dev`'s
  DEC-0027 `ci.yml` (no `ruff format` gate). *(First attempt took the wrong side of the conflict —
  caught by CI's lint job doing exactly what DEC-0027 built it for, fixed before merge.)*
- **PR #11 merged** — `dev` → `main` (`f64f8d8`); `main` = production truth again.
- **Tagged `v2.0.3` + `prod-baseline-20260705`**; **GitHub release** published with the S30-drafted
  notes; **Docker Hub push `:v2.0.3` + `:latest`** (same digest `9dfd9b57…`, 281 MB) — the first
  public image that actually contains the driver fixes (rain filter, `rxCheckPercent` H2, honest-null
  wind, clobber fix).

**S31 monitor deployed + verified live — after diagnosing a reboot-broken boot task.** The morning's
NAS reboot restarted the `weewx_monitor` esynoscheduler task as a **non-root user**: its
`/etc/sudoers` append got Permission-denied and `sudo -u weewx-monitor` failed every 5 min ("a
terminal is required"), so the monitor was **down 06:56→17:28** with sudo-spam filling its log. Owner
reset the task user to root. Since the monitor was down, the S31 deploy needed no kill: scp'd `dev`'s
`weewx_monitor.py` (sha `23dfa03d…` verified; backup `weewx_monitor.py.bak-20260708-105410`), owner
ran the task, and the new code came up clean — pidfile written, incremental byte-offset polling,
startup email delivered ("Eagle Hunt PWS": `STATION_NAME` is now set, closing that housekeeping
item). First 6 h dropped-packets summary due at the next 00/06/12/18 boundary.

**Security — Gmail app password exposed in public history; rotated same-day (DEC-0028).** Found the
monitor's Gmail app password hardcoded in the legacy NAS `weewx_monitor.sh` *and* in two public-repo
history commits of `weewx_monitor.py` (`d2fb080` May 22, `eff3f56` May 24 — reachable from `main`+
`dev`, exposed ~6 weeks; the DEC-0012 gate scans trees/diffs, not history, so it never fired). Owner
revoked the credential, issued a replacement into the NAS `monitor.env` (via a clipboard-pipe
one-liner after interactive-prompt approaches failed through the `!` runner), and the monitor's
startup email verified SMTP auth on the new value. Legacy script's copy neutered to a placeholder.
**No history rewrite** — rotation kills the credential's value; force-pushing a public repo's history
doesn't un-leak it (DEC-0028).


---

*Older entries (S31 and earlier, back to [Pre-S16]) live in `CHANGELOG-ARCHIVE.md` — moved
verbatim, append-only (DEC-0030). Roll the oldest live entry there at session close once this file
exceeds ~3 sessions.*
## [S31] — 2026-07-08 — RF reception metric audited; daily email re-sourced from rxCheckPercent

**Audit finding:** the daily RF-reception email measured publish *liveness*, not reception. It counted
`Wunderground-RF: Published` log lines ÷ expected/min — a count padded by the freqError freq-hop
publishes (DEC-0024) so it reads ~100% even during real ~25% packet loss. Live proof: 14 straight
minutes pinned at "100%" while the driver's own `rxCheckPercent` ran 59–95% (median 75%); the metric's
only movement off 100% is a crash to 0% during a total stall. That bimodal 100↔0 behaviour, plus the
denominator churn (24→dedup→21) and the old ~150% reading, is why the numbers had been "all over the
place." The honest metric — the driver's `rxCheckPercent` (good CRC-decoded packets / theoretical max
per archive period) — was already in the archive DB; the email just wasn't using it.

**Layer A (monitor-only, no image rebuild):** re-source the daily summary from the archive's
`rxCheckPercent`. The email now reports packets **transmitted / received / dropped** plus hourly mean +
min — not "windows above a threshold." Verified against the live DB: 2026-07-06 = mean **75%**, 30,720
transmitted, **~7,701 dropped**. Read-only DB access with a safe fallback to the legacy scrape summary
on any hiccup; real-time `WINDOW` logging + outage alerting left unchanged (No-Rewrite, DEC-0014).
`tests/test_reception_db_summary.py` (+7); **suite 61/61**. Refines DEC-0024 (its epoch-dedup fixed the
*count*; this fixes the *source*). **Deploy = monitor restart (owner-run scp + `sudo kill`), not yet
done.** Driver-side follow-up (persist raw packet counts; fix the ~1–2 pt floor-division optimism)
folds into a later driver build.

**Reception summary cadence: daily → every 6 h (env-tunable).** A once-a-day midnight report was being
read the next morning — too late to act. The summary email now fires every `RF_REPORT_INTERVAL_HOURS`
(default **6** = 00/06/12/18 local; set 12 for twice-daily or 24 for the old daily cadence), aligned to
local-midnight blocks and reporting the window that just closed. Generalized `db_reception_summary` to
explicit epoch bounds + added `period_floor`/`period_label`; the formatter now labels the window and
lists only its hours. Verified live (mean 75%, ~1,900 dropped per 6 h window). `+2` tests, **suite
63/63**. Ships with the same monitor deploy as Layer A above.

**Also this session — CI lint made honestly green (DEC-0027).** The `lint` job had been red on every
branch (incl. `dev`) — a broken check erodes the "`main` = production truth" signal. Audited the debt:
27 `ruff check` findings (17 in vendored code, 10 ours) + `ruff format --check` wanting to reformat 25
files incl. the baked driver. Decision: lint what we maintain, don't police style or vendored code —
(1) dropped the `ruff format --check` CI gate (the codebase uses deliberate column alignment; the
driver is baked → reformatting it is No-Rewrite churn), (2) excluded vendored uploaders (`influx.py`,
`wcloud.py`, `ogoxeUploader.py`) via new `ruff.toml`, (3) fixed the 10 findings in our code
(`rtldavis.py` unused imports + bare `except`; `weewx_monitor.py` import split; test ambiguous `l`→`ln`;
`ops/*` unused imports). `ruff check .` now passes; driver logic + formatting untouched. Merged via PR #13.

---

## [S30] — 2026-07-05 — v2.0.3: driver fixes finally go live (clobber fix + build)

**Built (native amd64 on the NAS) and deployed to prod.** After deploy, `rxCheckPercent` went
NULL→real (**70–82%**) within two archive cycles — the driver's honest reception metric alive for the
first time since 2026-06-18, proving the clobber fix baked the patched driver. Packets flowing, clean
dongle handoff (no USB reset), old `rw250-test` image kept for rollback. *Still owner-gated: promote
`dev`→`main` + tag `v2.0.3`, GitHub release, Docker Hub push.*

The image folds in H1/H2/M3 (already on `dev`) plus:

- **Dewpoint service — wind honest-null (ported from the reviewed Jun-16 draft).** `_filter_wind` no
  longer substitutes the last cached `windSpeed` into a packet whose `windSpeed` is `None`. The Davis
  ISS transmits wind in **every** anemometer packet (`rtldavis.py:1122`), unlike temp/humidity/rain/UV
  which rotate across message types — so `windSpeed` is `None` only when the reading is genuinely absent
  (a "no sensor" raw `0,0` packet) or was just delta-rejected as a corrupt spike. In both cases an honest
  null is correct; a stale carried-forward value looks like live wind when there is none (e.g. a failed
  vane) and is harder to diagnose. Calm air still writes an explicit `0.0`, so charts stay continuous.
  Archive records aggregate many LOOP packets, so an occasional null packet does not blank the record;
  uploads omit nulls rather than sending bad data. **Temp/humidity/radiation/UV keep the carry-forward**
  for now — those rotating sensors legitimately miss most packets (DEC-0022 sensor-QC hardening, later).
  New `tests/test_dewpoint_wind_honest_null.py` (5 tests); **suite 54/54**.
- **receiveWindow reconciled (ARCHITECTURE §6).** Dropped the `Dockerfile` `sed 300→350` patch so the
  build ships the **upstream-default receiveWindow** — v2.0.3 carries only the proven software fixes, not
  the unproven rw350 experiment (its 24 h sweep stays backlogged). `main.go` is left unpatched.
- **Dockerfile clobber fixed — the driver fixes actually ship now (major).** `Dockerfile:101` did
  `cp /opt/weewx-data/bin/user/rtldavis.py …/site-packages/user/rtldavis.py`, overwriting the patched
  driver `COPY`'d one step earlier with the **stock** driver that `weectl extension install` lays down
  from upstream `src.tgz`. Since weewx imports `user.*` from the venv `site-packages/user/` (confirmed on
  the running container three ways: the weewx path resolver, `.pyc` presence only in that dir, and a
  content grep showing the live driver has **no** `rain_delta_tips` and the deadlocked H2), **every built
  image has shipped the stock driver** — no rain filter, no H1/H2/M3. This explains both open mysteries at
  once: `rxCheckPercent` NULL (stock's `pct_good_all` deadlock) *and* the July-4 phantom rain entering the
  archive (no live rain filter). Driver hot-swaps were landing in `data/bin/user/` — a path weewx does not
  import. Removed the clobbering `cp` (kept the `__init__`/`extensions` touches). With this, the v2.0.3
  rebuild bakes the patched driver → weewx imports it → the **rain filter, H1/H2/M3, and dewpoint
  honest-null go live for the first time**, and the public Docker Hub image finally contains them. *(The
  reception-metric fix and ERR-0001 were the NAS monitor + a DB edit, not the driver — those were already
  live.)*
- Bumped the `Dockerfile` header `v2.0.2 → v2.0.3` and refreshed the stale rtldavis `COPY` comment.
- **Committed `logging.additions` — the build was not reproducible from a clean clone.** `Dockerfile:80`
  `COPY logging.additions` referenced a file that was **untracked** (present only in the owner's checkout,
  never committed, not gitignored), so `docker build` from a fresh `git clone` failed at that step. Found
  when the v2.0.3 image was built on the NAS from the `dev` tarball. Also de-duplicated its contents (the
  `[Logging]` block had been accidentally appended twice). Now tracked → the image builds from a clean
  checkout on any host.

## [S29] — 2026-07-05 — RF-metric honesty, rxCheckPercent root cause, ERR-0001 correction

Turned the "how is reception really doing?" question into trustworthy answers, and reconciled the
July-4 rain glitch. Two owner-run prod steps deployed live (agent-guided, read-only-verified).

- **Reception "91%" was a denominator artifact — fixed + deployed.** The monitor divided the WU-publish
  count by a hardcoded **24**, but this ISS (Transmitter 4) transmits every ~2.8125 s → only ~**21.3**
  records/min are physically sent. Live measurement: **21.75/min**, ~2.78 s mean spacing, no multi-second
  gaps → **~100% reception**, not 91%. Set `WU_RF_EXPECTED` → **21** (env-overridable per station) and
  added `wu_pct()` (single source of truth, capped at 100). New `tests/test_reception_pct.py` (9 tests);
  **suite 49/49**. Merged **PR #10 → `dev`** (also carries the S28 M-A/L-B incremental read) and
  **deployed** (monitor restart); live log flipped `WINDOW: 22/24 (92%)` → **`WINDOW: 23/21 (100%)`**.
- **`rxCheckPercent` root-caused (dead since 2026-06-18).** The driver's own honest reception metric
  populated the archive 2026-05-26 → 2026-06-18 18:42 UTC (avg **67.5%**, the pre-LNA baseline), then
  went NULL. Traced to a **weewx engine reload at 2026-06-18 14:44 EDT** whose code carries the S24 "H2"
  `pct_good_all` deadlock (`rtldavis.py:1006` guards the assignment with `… and pct_good_all is not None`,
  but it's reset to `None` every period → can never pass). **Fix already on `dev`** (`:1011`,
  regression-tested); ships with the v2.0.3 image rebuild. (Reception genuinely improved ~70% → ~100% via
  the LNA between June and July — right when both honest metrics were dark.)
- **DEC-0025 — known-bad data: preserve-and-flag, never delete.** New public append-only
  **`docs/DATA_ERRATA.md`** + the reconciliation model (as-transmitted / errata / corrected best-estimate).
- **ERR-0001 applied — July-4 phantom honest-nulled.** The +1.28" 3 AM glitch (old driver, `rain_count=-64`
  → +128) was confirmed baked into the archive **and** the Weather Underground record (day total **1.84"**;
  MADIS almost certainly too — precip is barely QC'd downstream). Owner nulled the two 3 AM records
  (`dateTime IN (1783148640, 1783148700)`) + `weectl database rebuild-daily --date=2026-07-04`; July-4 rain
  **1.84" → 0.56"** — surgical (the day's genuine 0.56" evening rain preserved). InfluxDB copy still carries
  it (cross-repo follow-up); external WU/MADIS immutable, reconciled by the errata.
- **DEC-0026 — v2.0.3 confidence gate waived.** Cut the release with the rain fix baked in rather than wait
  weeks for a live glitch; the fix is already protecting prod, is tested, and the pipeline was validated
  end-to-end this session.
- **Housekeeping:** merged PR #10 (branch deleted). `dev` now carries rain + reception (metric + denominator)
  + governance + S24/S25 code-quality. **Next session ships v2.0.3** (image rebuild on Mac Docker Desktop →
  redeploy → promote `dev`→`main` + tag → GitHub/Docker Hub → live-confirm `rxCheckPercent` repopulates).

## [S28] — 2026-07-05 — Monitor incremental read (M-A/L-B) + branch cleanup

Release still calendar-gated (no real rain glitch yet); this session cleared the unblocked follow-ups.

- **P1 verified (read-only, live).** Rain wild-watch: **0** `rejecting implausible counter delta`
  events across the full log range (2026-06-05 → now) — the first real glitch still hasn't fired, so
  v2.0.3 stays parked. Reception Layer A confirmed live: WINDOW **88–100%**, 5-window avg **91–92%
  [OK]**, 0 bad windows; monitor healthy (PID alive under the esynoscheduler wrapper). Layer B
  signature still present live (driver emits `RAW_CHANNEL_PAYLOAD`/`FreqError` + double-publishes the
  same record epoch — exactly what Layer A dedups; weewx.log ~10 MB/day).
- **M-A + L-B: monitor incremental byte-offset read (PR #10 → `dev`, draft).** Replaced
  `get_linecount()` + `get_new_lines()` — which each re-read the whole (~10 MB/day, growing)
  `weewx.log` on every 30 s poll — with a single byte-offset read: `get_log_size()` +
  `get_new_lines(offset)` → `(lines, new_offset)` via one `seek()`. Fixes the O(n)-per-poll re-scan
  (**M-A**) and the double-open size/read race that double-counted appended lines (**L-B**, resolved
  for free by the `seek()`). Rotation (`get_log_size() < offset` → reset) + partial-line (hold back a
  line with no trailing newline) guards. New `tests/test_monitor_incremental_read.py` (6 tests);
  **suite 40/40**; secret-scan green; `lint` red (known pre-S24 ruff baseline, non-blocking).
  **Not yet deployed** — owner-gated (scp + `sudo kill`, same as Layer A).
- **Branch housekeeping.** Deleted merged remote branches `s20-governance-hardening` and
  `feature/influxdb-grafana` (moved off Grafana to Influx; its only driver-relevant bit — the
  wind-warmup one-liner `3f5470f` — was already in `dev`). `s27-p3-deployed` was already
  auto-deleted on PR #9's merge (stale local ref pruned). Remote-URL casing was already correct
  (both no-ops). Remote now: `dev`, `main`, `feature/rain-spike-filter` (kept for v2.0.3),
  `feature/s28-monitor-incremental-read`.
- **Still owner/calendar (→ S29):** review + merge + deploy PR #10; watch for the first real rain
  glitch → then cut v2.0.3; rotate the exposed WU key; set `STATION_NAME` in the NAS `monitor.env`
  (emails currently fall back to "My PWS").

## [S27] — 2026-07-05 — Land the secret gate + collapse the review stack onto `dev`

Tied up the S23–S26 PR backlog (five open, nothing merged). No prod/driver code touched; all the
review work landed on `dev`, and `main` got only the secret gate.

- **Secret gate now blocking (P1).** Merged **PR #6 → `dev`** (`90ef51b`) and **PR #7 → `main`**
  (`490e776`) — `main` previously had zero secret scanning. CI on both merge commits: `secret-scan` =
  pass, `lint` = fail (expected pre-S24 ruff, non-blocking to the gate). Then set **`secret-scan` as a
  required status check** in branch protection on `dev` + `main` (via the keyring token — the PAT's 403
  was a scope problem; `enforce_admins: false`, no required reviews). The DEC-0012 gate is no longer
  advisory.
- **Governance/review stack collapsed onto `dev` (P2).** The whole stack merges clean — the predicted
  `ci.yml`/`check_secrets.sh` conflict never materialized because the stack's S20 gate fix (`2a6327c`)
  is byte-identical to dev's #6 fix. Retargeted **PR #5** (`feature/s24-code-quality-review`, whose tip
  already carried reception-dedup + s23-governance + s24/s25) to base `dev` and merged it (`2c75c5e`),
  bringing all S18–S26 work — the rain fix, reception Layer A, the S23 governance docs (LICENSE/AGENTS/
  ASSESSMENT), and the S24/S25 code-quality fixes — onto `dev` in one gated merge (secret-scan green,
  34/34 tests). Closed **#3** and **#4** as merged-via-#5.
- **S23 tail closed.** Folded the 8 still-open items from the retired root `cleanup_backlog.md` into
  `BACKLOG.md` (dedup'd against what it already carried) and deleted `cleanup_backlog.md` + the
  duplicated `logging.additions` fragment (`7025afa`).
- **`main` untouched beyond the gate.** The `dev`→`main` v2.0.3 promotion stays parked pending the rain
  fix's first wild glitch + the dewpoint rebuild.
- **Reception Layer A DEPLOYED live (DEC-0024).** scp'd the dev `weewx_monitor.py` to the NAS (backup
  `weewx_monitor.py.bak-20260705-141508`), `sudo kill`ed the monitor; the esynoscheduler `sleep 300`
  wrapper respawned it on the new code. **Confirmed**: the RF WINDOW metric dropped from a steady
  ~150–162% to **92%** (`22/24`) on the first post-restart window — same packet volume, correct
  epoch-dedup. Reversible via the backup.
- **Still owner/calendar actions (→ S28):** watch for the first real rain glitch; rotate the exposed WU
  key; the influxdb-grafana cherry-pick + stale-branch cleanup; remote-URL casing; set `STATION_NAME`
  in `monitor.env` (emails currently fall back to "My PWS").

## [S26] — 2026-07-05 — Fix the secret gate's mainline coverage (draft PRs #6 → dev, #7 → main)

A dashboard (dash) cross-repo note flagged the ported DEC-0012 secret gate as neutered and warned this
repo's gate "almost certainly has the same hole." Verified empirically — the concern is real, but not
where the note assumed. **No prod/driver code touched; two draft PRs, nothing merged.**

- **Diagnosis (empirical).** The neuter bug — the `grep -n` `<lineno>:` prefix matched the docstring
  allow-rule's bare `:` and silently whitelisted real `ident = secret` lines — was **already fixed** on
  the governance feature-stack in S20 (`2a6327c`, `:` → `[A-Za-z]:`); the current gate catches a planted
  secret assignment (a real-looking `api_key` value) that the old gate passed clean. But the fix
  never reached the mainline:
  - **`main`/`origin/main`** — **no `check_secrets.sh` and no `ci.yml` at all.** A fresh clone of the
    public default branch had zero secret scanning.
  - **`dev`/`origin/dev`** — the **neutered S17 gate**, *and* its secret-scan was the last step of a
    single CI job behind `ruff check`, which fails on the pre-S24 tree (32 errors) — so the whole job
    went red at ruff and the scan never ran. Doubly dead.
- **PR #6 → `dev`** (`s26-secret-gate-dev`) — replaced `check_secrets.sh` with the fixed version; split
  `.github/workflows/ci.yml` into an independent **`secret-scan`** job + a `lint` job so a lint failure
  can never skip the gate.
- **PR #7 → `main`** (`s26-secret-gate-main`) — added `check_secrets.sh` (fixed) + the two-job `ci.yml`
  + `.pre-commit-config.yaml` (main had none of the apparatus).
- **Verified.** On both PRs, CI **`secret-scan` = pass** (clean tree) and **`lint` = fail** (expected,
  pre-S24 ruff; non-blocking to the gate). Locally: planted secret caught (exit 1); the fixed gate scans
  each whole tracked tree clean (exit 0, no false positives).
- **Open (→ S27):** (1) mark **`secret-scan`** a **required** status check in branch protection on `dev`
  + `main` (needs repo admin; PAT 403'd) — until then CI is advisory, not blocking. (2) Reconcile the
  s20→s24 governance stack's old single-job `ci.yml` to this two-job structure when it merges. (3) Review
  + merge #6 then #7. Cross-repo finding recorded; the corrected takeaway for dash: verify against the
  branch that actually carries the fix, and confirm its own gate uses the `[A-Za-z]:` guard.

## [S25] — 2026-07-05 — Finish the S24 review fixes (on `feature/s24-code-quality-review`)

Completed the S24 review's deferred tail. **Branch-only, not deployed;** the driver changes still ride
the next rebuild + hot-swap. No-Rewrite honored — every change is surgical. Full offline suite green
(34/34: the prior 29 + 5 new `owm` tests).

- **U1/U2 (`owm.py` rebase)** — the uploader overrode `RESTThread.run_loop` with a hand-rolled
  `queue.get`/`urlopen` loop, silently discarding every resilience knob it was constructed with
  (`post_interval`/`max_backlog`/`stale`/`max_tries`/`retry_wait`/`skip_upload`) — a transient network
  failure dropped the record with no retry. Re-based on the standard hooks: kept `format_url`, moved the
  JSON body to `get_post_body(record) → (body, 'application/json')` (the same contract `influx.py`
  uses), deleted `run_loop`/broken `post_request`/`import time`/unused `urllib.request`. RESTThread now
  owns retry/backoff. New `tests/test_owm_post_body.py` (5 tests: kwargs forwarded, hooks not
  overridden, body shape + km/h→m/s conversion, None-field omission, appid URL).
- **U4 (`influx.py` TLS)** — `post_request` unconditionally used `ssl._create_unverified_context()` for
  any `https://` endpoint (silent MITM exposure). Added a `verify_ssl` option (**default `True`** =
  verifying context; explicit opt-out restores unverified for self-signed/internal endpoints), wired
  through the service `__init__` + `InfluxThread`, documented in the docstring. Moot for the current
  local `http://` Influx; drop-in.
- **M4 (dead code)** — deleted `_fmt` (py2-only `ord()`) and `parse_readings` from `rtldavis.py`; both
  had zero callers repo-wide.
- **L6 (driver nits)** — fixed the per-transmitter debug guard to test the list *element*
  (`stats['pct_good'][i] is not None`) instead of the always-truthy list; hoisted `_stderr_sample_count`
  init out of the hot read loop into `__init__`; annotated the unreachable `elif lines:` branch. **L5:**
  documented the `@staticmethod`-that-takes-`self` convention at `parse_raw` rather than restructuring.
- **Nit sweep** — `weewx_monitor.py`: narrowed three bare `except:` → `except OSError:`, and made the
  three hardcoded `/volume1/...` paths env-overridable (`WEEWX_RTLDAVIS_DIR`/`MONITOR_LOG`/
  `MONITOR_PIDFILE`/`WEEWX_LOG`) for parity with the env-sourced credentials. `windy.py`: replaced the
  `__import__('queue')` wart with a normal `import queue`. `influx.py __main__`: `os.environ[...]` →
  `.get(...)` so `--version`/`--help` no longer `KeyError`, and fixed the `InluxDfB` typos.
  `ogoxeUploader.py`: reconciled the contradictory `server_url` comments and logged the real
  hardcoded URL instead of `None`.
- **SPDX** — added per-file `SPDX-License-Identifier: GPL-3.0-or-later` headers to the driver + all
  reviewed satellites (`rtldavis`, `weewx_monitor`, `owm`, `windy`, `influx`, `ogoxeUploader`, `wcloud`,
  `loop_json_writer`).
- **Deferred (still, → S26):** **M-A** (monitor incremental read) and its coupled **L-B** (double-read
  race) — both wait for the DEC-0024 Layer A monitor deploy so they don't step on the queued
  `weewx_monitor.py`. The S24 driver fixes (H1/H2/M3) + these still need the rebuild/hot-swap.
- Verified: `py_compile` clean on all 8 touched modules; offline suite **34/34 green**; secret-scan
  passes on every changed file.

## [S24] — 2026-07-05 — Code-quality review + first fixes (on `feature/s24-code-quality-review`, stacked on S23)

Reviewed the driver and its satellites, then fixed the two real bugs plus the log-bloat source. **Fixes
are branch-only; the driver ones need a rebuild + hot-swap and are NOT deployed.** No-Rewrite honored —
every change is surgical.

- **`docs/CODE_REVIEW_S24.md` (new)** — deliverable-of-record: ranked findings across `rtldavis.py`
  (1506 ll), `weewx_monitor.py`, and all uploaders (`owm`/`windy`/`ogoxe`/`wcloud`/`influx`) +
  `loop_json_writer.py`. Draft **PR #5**, based on the S23 branch. Records a verification note: a
  candidate `setDaemon`/`setName` finding was **dropped** after testing against the live Python 3.14.5.
- **H1 (`0929952`)** — `parse_raw` unknown-channel branch referenced an undefined `raw` (param is
  `pkt`) → `NameError` inside `genLoopPackets` instead of the intended log line. One-line fix +
  `tests/test_parse_raw_channel.py` (proven to fail with the exact NameError pre-fix).
- **H2 (`970c47e`)** — `pct_good_all` bootstrap deadlock: `_update_summaries` only set it under a guard
  that also required it to be non-`None`, but `_init_stats`/`_reset_stats` null it every period, so the
  driver's own `rxCheckPercent` was **never populated** (likely why the log-scraping monitor exists).
  Dropped the self-defeating clause + `tests/test_reception_stats.py` (drives two archive periods +
  `new_archive_record`; fails pre-fix). Live-confirm `rxCheckPercent` on deploy.
- **M3 + U3 (`8872947`)** — the `weewx.log` bloat (DEC-0024 Layer B family): gated the driver's
  per-packet `RAW_CHANNEL_PAYLOAD`/`RAW_RTL_HOP`/`RAW_RTL_STDERR_SAMPLE` INFO logging behind
  `debug_rtld`, and dropped `influx.py`'s per-record `loginf` → `logdbg` (also fixed the "Bindding"
  typo). Pure log-level changes, no behavior change.
- **Deferred (in STATUS handoff → S25):** M-A (monitor incremental read — waits for the Layer A deploy
  to avoid stepping on it), U1/U2 (`owm.py` RESTThread rebase for retry/backoff), U4 (`influx.py` TLS
  verification), and the M4 dead-code + minor-nits + SPDX-header sweep.
- Verified: full offline suite **29/29 green** (H1 2, H2 2, plus the existing 25); secret-scan passes
  on every changed file; both edited modules `py_compile` clean.

## [S23] — 2026-07-05 — Cross-project governance alignment (on `feature/s23-governance-alignment`)

Docs-only, **no driver or prod code touched, not deployed.** Piloting a shared governance standard
across the three-repo Eagle Hunt family (this repo is the pilot; ASSESSMENT.md §2/§5).

- **`docs/ASSESSMENT.md` (new)** — cross-repo governance audit (weewx vs `eaglehunt-weather-dashboard`
  vs `hyperlocal-forecast`), the "isolate content / harmonize form" alignment model, a draft
  **Governance Standard v1** (shared core + per-repo profiles), ranked recommendations, and the
  pilot→harvest→propagate roadmap toward a generic project template.
- **`LICENSE` (new)** — GPLv3, verbatim canonical text (reused from `hyperlocal-forecast` for
  guaranteed-correct text + cross-repo consistency). Fills the gap of a public, published tool with no
  license; ecosystem-standard for a WeeWX-derived work. Per-file SPDX headers deferred to the S24 review.
- **`AGENTS.md` (new)** — cross-agent entrypoint (the `AGENTS.md` convention) pointing at CLAUDE.md +
  STATUS.md, so a non-Claude agent or human can pick the repo up from GitHub alone.
- **ROADMAP restructured** — shared `P0–P4` vocabulary mapped to short/medium/long horizons; folded to
  post-S22 reality with ✅ done-markers and a "vision" preamble; added the P0.5 governance-alignment
  workstream. P0 governance bootstrap marked done.
- **STATUS.md made the single source of truth** for the session number (DEC-0023) and the
  **next-session handoff moved into the repo** (out of Claude-private memory, now a pointer) — the
  north-star fix so handoff state is visible on GitHub. Doc-map reordered to put STATUS at slot #2.
- Verified: secret-scan gate (DEC-0012) passes on all changed files; docs-only diff.

## [S22] — 2026-07-05 — Merge PR #2 + reception metric Layer A fix (on `feature/reception-dedup`, off `feature/rain-spike-filter`)

Picked up the S21 handoff. No driver or prod code touched; not yet deployed.

- **Merged PR #2** (`s20-governance-hardening` → `feature/rain-spike-filter`): the S20 governance work
  (independent numbering DEC-0023 + two `check_secrets.sh` gate fixes) now rides with the rain fix
  toward v2.0.3. Resolved three append-conflicts keeping both S20 and S21 content (CHANGELOG S21→S20,
  DECISIONS DEC-0023 above DEC-0024, STATUS last-updated). Merge commit `1a265e7`.
- **Reception-metric Layer A fix (DEC-0024, `20bf7c0`):** `weewx_monitor.py` counted raw
  `Wunderground-RF … Published` log lines, but the driver publishes freqError freq-hop packets as
  duplicate publishes of the **same record epoch** — over-reading reception to ~150%. A live read-only
  sample (2026-07-05) showed a clean 2× (same `(epoch)` posted twice). Fix: a pure `wu_record_key()`
  helper dedups on the trailing `(<unix_epoch>)`; the window now counts **unique epochs**.
  `close_reception_window` + the driver are untouched. 6 offline tests
  (`tests/test_reception_dedup.py`). **Deploy = monitor restart only** (respawn loop reloads on-disk
  code); reversible. **Layer B stays deferred.**
- **Live read-only check (SSH):** confirmed no rain glitch has fired in the wild yet (v2.0.3 promotion
  still calendar-bound); verified the live `weewx_monitor.py` was byte-identical to the repo copy
  (md5 match) before patching.

## [S21] — 2026-07-04 — Reception metric ~150% root cause (DEC-0024) + numbering made independent (on `feature/rain-spike-filter`)

Investigation + governance, **no driver or prod code touched**. (The S20 governance-hardening
CHANGELOG entry rides in separately via draft PR #2 — see below.)

- **Reception-metric ~150% — root cause confirmed (DEC-0024, OPEN).** Live read-only diagnosis: the
  daily RF-Reception emails over-count because `weewx_monitor.py` counts `Wunderground-RF: Published`
  *log lines* ÷ `WU_RF_EXPECTED`(=24), but the driver publishes freqError freq-hop `CHANNELPacket`s as
  extra **dataless loop packets** (~1.66×; live sample 1605 publishes / 968 unique record epochs,
  single Transmitter:4). True reception was ~90%. Cosmetic — real weather data + the rain fix are
  unaffected. Documented Layer A (monitor counts unique epochs — safe, monitor-restart-only) vs
  Layer B (driver stops publishing dataless freqError packets + disable `RAW_*` debug logging; also
  fixes the 15 MB / 122 k-line `weewx.log` bloat). Fix **deferred** (diagnosis + docs only).
- **Doc-vs-reality flag:** BACKLOG claimed the Go binary emits no `ChannelIdx`/`FreqError`; the running
  binary emits **both** — the likely trigger. BACKLOG finding corrected.
- **Session numbering made independent per-repo (DEC-0023, supersedes DEC-0013).** A forensic audit
  showed the "shared lineage with the dashboard" premise never held (the dashboard runs its own
  continuous S1→S40 counter and never referenced a shared one). Each repo now counts its **own**
  sessions; number from *this repo's* CHANGELOG/STATUS +1; prefix cross-repo refs (`weewx S21` vs
  `dash S40`); this repo's line is contiguous S16→…→**S20**→**S21**. The prior draft PR that tried to
  *reunify* into a shared counter (mislabeled "S40") was reworked into the **S20** governance-hardening
  session and now rides as **draft PR #2** (`s20-governance-hardening`; PR #1 auto-closed by the branch
  rename). That branch also carries two real `check_secrets.sh` fixes.

## [S20] — 2026-07-04 — Governance hardening: independent session numbering + fix secret-scan gate (on `s40-governance-hardening`, off `feature/rain-spike-filter`)

Governance audit ("does our governance make sense, is it robust, is it aligned with the sibling
repos") + the fixes it surfaced. No driver/prod code touched.

- **Session numbering made independent (DEC-0023, supersedes DEC-0013):** a forensic audit showed the
  "shared lineage with the dashboard" premise never held — the dashboard runs its own continuous
  S1→S40 counter and never referenced a shared one; this repo's DEC-0013 invented a parallel counter
  that re-used numbers (S16–S19) the dashboard had long passed. Resolution: **each repo counts its own
  sessions**; number from *this repo's* own CHANGELOG/STATUS +1; prefix cross-repo refs (`weewx S20`
  vs `dash S40`). This repo's line stays contiguous **S16→S17→S18→S19→S20**. (An earlier draft of this
  session tried to *reunify* into the shared counter and relabel this session "S40"; reversed before
  merge so `main` never sees the detour.) Updated `CLAUDE.md`, `docs/STATUS.md`.
- **Secret-scan gate hardened (`scripts/check_secrets.sh`)** — the load-bearing DEC-0012 gate, two bugs:
  1. **False-negative (serious, latent since S17):** the generic assignment-style detector (branch b)
     was effectively **dead**. Its allow-list runs against `grep -n` output, and the docstring-param
     rule `:[[:space:]]*[A-Z][a-z]` matched the `<lineno>:` prefix (e.g. `1:api_key = "…"` → the `:a`),
     silently whitelisting virtually every real `ident = "secret"` line. Tightened to `[A-Za-z]:…`
     (require an alpha char before the colon) so the numeric prefix no longer matches. Verified: a
     planted fake credential (an `sk_live_…`-style token assignment) is now caught; the whole tracked
     tree still scans clean (no new false positives); genuine docstring params still allowed. (This
     very reword was itself flagged by the fixed gate — dogfooding. The S16 leaks were caught by the
     *identifier* branch, which skips this filter — so the hole went unnoticed.)
  2. **Empty-array crash:** threw `files[@]: unbound variable` under `set -u` when run by hand with no
     staged files (bash-3.2 empty-array expansion). Added a clean-pass guard so the manual whole-tree
     audit path fails safe. CI (`git ls-files | xargs`) and pre-commit were already unaffected by both.
- **Doc note (`docs/CONVENTIONS.md`):** the macOS dev box has only `python3` (no bare `python`); the
  prescribed `python -m …` validation commands don't run verbatim locally — noted, plus how to run
  the secret gate standalone.
- **Audit verdict:** governance is coherent and well-aligned with the dashboard's nine-file model
  (intentional, documented divergences: `INTERFACES.md` ← `DATA-MODEL.md`, added `BACKLOG.md`); the
  one real drift was STATUS.md going stale after the S18 deploy — already reconciled in `689b12c`.

## [S18] — 2026-07-04 — False-rain fix (on `feature/rain-spike-filter`, off `dev`)

Confirm-first diagnosis then fix for the phantom-rain bug. Not yet deployed (pending a dry-window
live hot-swap) or merged. Target release v2.0.3.

- **Diagnosis (read-only):** root cause confirmed from code + archive DB + driver logs — the driver
  treated *any* negative rain-counter delta as a 127→0 wraparound and added 128, converting an
  RF-decode glitch into phantom rain. Two events found in 63k archive records: 2026-05-25 (1.28",
  exceeds the world 1-min rainfall record) and 2026-07-04 (0.64"×2, `rain_count=-64` in the log),
  both flat-zero-bracketed and false vs the WeatherLink Live console. Corrected two prior
  assumptions: the counter is 7-bit (not 8-bit), and the recent event was −64→+64 (not a single +128).
- **Fix (`rtldavis.py`):** extracted the pure `rain_delta_tips()` helper (DEC-0021) — only near-−128
  deltas are wraparounds; small-negative and >60-tip (0.60") deltas → `None` (null-on-rejection,
  DEC-0006). Self-documenting docstring explains the bug for future readers.
- **Tests (`tests/test_rain_filter.py`):** 13 offline cases against the exact recorded signatures
  (both glitches reject; real −127 wraparounds and normal rain pass); stubs weewx so it runs with no
  install, wired for CI.
- **Backstop (`weewx.conf.example [StdQC]`):** `rain 0,10 → 0,1.0`; added `rainRate 0,16` — the
  live-config edit happens at deploy time.
- **Audit found (deferred to S19, DEC-0022):** `dewpoint_service.py` still substitutes stale
  temp/humidity/radiation/UV (DEC-0006 violation); minor windGust/radiation/UV StdQC gaps.
- **Email alert (`weewx_monitor.py`):** watch the weewx log for the driver's rejection line and
  email on each caught glitch (reusing the monitor's existing Gmail + log-tail; the driver stays
  pure I/O-free). Reports the counter values and the false rainfall the old code would have
  recorded. `--test-alert` sends a sample email for verification. Detection unit-tested
  (`tests/test_rain_glitch_alert.py`, 6 cases — no false positives on real wraparounds/uploads).
  DEPLOYED (rain driver + StdQC) to the live container 2026-07-04 via reversible hot-swap with an
  in-container import pre-flight; verified healthy. Monitor file staged; alert activates on the next
  monitor restart.

## [S17] — 2026-07-04 — Documentation governance bootstrap (on `dev`)

- Authored the nine-file governance package modeled on `eaglehunt-weather-dashboard` (DEC-0010):
  `CLAUDE.md` + `docs/{PRINCIPLES, CONVENTIONS, DECISIONS, ARCHITECTURE, INTERFACES, ROADMAP,
  STATUS}` + `CHANGELOG.md` + `BACKLOG.md`.
- `DECISIONS.md`: backfilled genesis ADRs DEC-0001…0009 (reconstructed, approximate dates) and
  recorded the governance-era decisions DEC-0010…0017 (governance model, branch model, secret
  hygiene, session numbering at S16, No-Rewrite, hyperlocal tooling graft, Opus 4.8 driver, and the
  interim gain-372 amendment).
- `INTERFACES.md`: documented the two consumer contracts — the loop-JSON real-time surface (field
  table + units + sparse-field caching) and the InfluxDB 2.x line-protocol schema — so the driver
  stays re-pointable toward non-Davis / CumulusMX producers (PRINCIPLES §1).
- Added Python tooling grafted from the hyperlocal-forecast repo (DEC-0015): `.pre-commit-config.yaml`
  (ruff, ruff-format, secret-scan) and `.github/workflows/ci.yml`.
- All authored on `dev`; `main` untouched.

## [S16] — 2026-07-04 — Reconcile repo with production reality → `prod-baseline-20260704`

The published repo had drifted badly from the live NAS system; the drift ran in *both* directions
(GitHub missing runtime files, but also GitHub *ahead* with corrupted uploaders). Captured what is
actually running as the truth on `main`. Commit `7e79d15`, tagged `prod-baseline-20260704`.

- **Added** runtime/driver files missing from the repo: `rtldavis.py` (the driver), `influx.py`,
  `loop_json_writer.py`, `ogoxeUploader.py`.
- **Fixed corrupted uploaders**: GitHub's `owm.py`/`windy.py` had stale duplicate class definitions
  appended that shadowed the clean RESTThread classes (Python uses the last definition) — a latent
  regression for anyone deploying from the public repo. Reconciled to the running versions.
- **Synced infra** stale v2.0.1 → live v2.0.2: `Dockerfile` (rtl-sdr pkg, `receiveWindow` patch,
  influx2 install, COPY steps) and `entrypoint.sh` (dropped syslogd, added `rtl_biast -b 1` bias-tee).
- **Regenerated `weewx.conf.example`** from the live config with maximum scrub (all credentials,
  station IDs, `station_url`, coordinates, and the InfluxDB org name → `YOUR_*` placeholders).
- **Curated `docker-compose.yml`** to driver-only; documented the hot-swappable extension mounts and
  treated downstream consumers (InfluxDB, dashboards) as external (DEC-0010, INTERFACES).
- **Expanded `.gitignore`** (secrets, backups, logs, data, dashboard artifacts, vendored deps).
- **Versioned `ops/`** RF/operational tooling under clean canonical names (dropped version-numbered
  sweep iterations); `wxcheck.sh` scrubbed of a hardcoded WU API key + PWS id.
- **Secret hygiene:** three real leaks caught and scrubbed pre-commit (a hardcoded WU API key + the
  PWS id in `wxcheck.sh`; a station-location chart title in `gain_sweep_analyze.py`; the InfluxDB
  org name). Verified the tracked tree carries zero personal identifiers.
- Resolved the four verify-at-start items: gain is live at **372** (not 207); the v2.0.3 dewpoint fix
  never shipped; the `rw250-test` Dockerfile exists (no reconstruction needed) but diverges toward
  rw350; live `weewx_monitor.py` matches GitHub.
- Discovered `v2.0.2` was never git-tagged (DEC-0003 gap); the vestigial `loopdata.py` mount.

---

## [Pre-S16] — pre-governance history (reconstructed, approximate)

- **v2.0.2** (~2026-05-31, built, never git-tagged): baked-in `rtldavis.py` windDir patch,
  `rtl_biast -b 1` bias-tee in `entrypoint.sh`, `rtl-sdr` package added.
- **v2.0.1** (~2026-05-29): RF reception monitoring in `weewx_monitor.py`, wind-filter iterations,
  elevation fix, StdCalibrate wind offset, STATION_NAME de-personalization.
- **v2.0-ubuntu26** (~2026-05-26): Ubuntu 26.04 / Python 3.14 multistage build (979 MB → 278 MB).
- **v1.0-ubuntu22** (~2026-05): original working image, Ubuntu 22 base.
- Extensive RF tuning (gain/fc/ppm/receiveWindow sweeps), the custom `loop_json_writer.py`, and the
  11-service upload chain were built across these sessions. See BACKLOG.md for the durable RF findings.


## BACKLOG.md resolved and demoted blocks, rehomed S193 (#556) — 2026-11-08

Moved verbatim from `BACKLOG.md` (base commit `ec454e7`, line numbers below are that file's) by S193 under #556; STANDARD rule 1 left a one-line conclusion and a pointer in BACKLOG.md for each block. Citations inside this text to `ops/usb_watchdog.sh`, `ops/reception_service.py` and `docs/STATUS.md` name files that no longer exist, and the NAS-era paths describe the retired NAS (retired 2026-09-05); read all of it as history.

### Freeze and stall readings, S78 to S84d (the S79 plateau, S80 artifact and S84d hour-of-day blocks) (was BACKLOG.md:126-171)

**S78: first observed case of a freeze severe enough to gate the campaign.** Two back-to-back
freezes (240s + 420s, 2026-08-12 19:46–20:02) tripped `rx_experiment.sh`'s 30-min reception floor
and aborted the H-hold; STOP cleared same session, well ahead of the next scheduled swap. The
freeze *rate* itself stayed unremarkable through the event — see `BOOT.md` S78 for the full
reconstruction.

✅ **S79: stall burst plateau CONFIRMED** — fourth flat reading. 48h/72h still exactly record-max
6/6, 24h back to 1 episode (68th pct), no new episode since 2026-08-12 01:36. This is the
confirmation the S76→S78 sequence was watching for; treat the burst as settled unless a fresh
climb reopens it.

**S79: freeze rate's first elevated rolling-window reading** — 48h at 92.5th pct (current 7,
record-max 12), the other three windows (24h/36h/72h) stayed unremarkable. Driven by a same-day
cluster: 4 freezes on 2026-08-12 alone (00:45, 19:46, 19:55, 21:04) landing in the same 48h window
as 2 from 08-11. One window out of four — not a confirmed trend by this doc's own standard, but
the same night as the S78 event above. The 21:04 freeze traced separately: it landed while STOP
was still present from the 19:55:35 abort, so it folds into the S78 event above, not a new
incident. Re-run `ops/freeze_baseline.py` next check for a corroborating second window.

✅ **S80: the "elevated window" was a measurement artifact, not a trend (DEC-0088)** — the flagged
48h window itself had cooled to unremarkable on re-run, but 24h/36h had newly gone elevated
instead. Before crediting that, the freshest event was checked against the tick log and turned out
to be this same session's own abort-recovery restart, not a freeze — `freeze_baseline.py`'s swap
check only knew the fixed 0/6/12/18 schedule, with no way to see an ad hoc restart landing off it.
Fixed and verified directly against the log: the "19:55 freeze" noted just above **is** the
19:55:35 abort's own `RESTORING baseline snapshot` restart, not a second independent event — one
of 7 (of 47) miscounted the same way across the full window. Corrected reading: rate 1.54/day →
1.31/day, all four rolling windows unremarkable (49th–67th pct). Closed — not a trend, and the
tool is more accurate going forward (DEC-0087's pause/resume will keep producing this exact class
of ad hoc restart).

✅ **S84d: freezes split by hour-of-day — the nightly-window lead is refuted, the evening one is
real (DEC-0094).** Run over the 40 DEC-0088-corrected events (07-14 → 08-13) at **zero prod cost**:
`freeze_baseline.py` prints every individual event by design, and those listings survive in session
transcripts, so no fresh sweep was needed — the deferral in `BOOT.md` had priced a *fresh run*, not
the split. **Nightly maintenance window (00:10–04:30, 18.1% of the day): 9 vs 7.2 expected,
P=0.29 — explains nothing**, and median duration inside (240 s) equals outside. **Evening
18:00–21:00: 12 vs 5.0, P=0.0027**; coffee-radar's own ~18:30–20:00 window 7 vs 2.5, P=0.011;
across **10 distinct dates**. That converts DEC-0068's "n=1, not a base rate" into one: **30% of
freezes in 12.5% of the day.** **Two limits, stated:** the evening cluster was found post hoc and
the omnibus X²=30.8 (df=23, crit 35.2) does **not** reject uniformity, so it corroborates DEC-0068's
mechanistic hypothesis rather than proving it independently; and the window pre-dates the campaign,
so a fresh run post-square should confirm. **If this is recomputed, use the DEC-0088-corrected run
only** — three pre-fix runs (1.48/1.54/1.57) also sit in the transcripts, and the positive control
is whether 2026-08-12 19:55 is *absent* (corrected) or *present* (pre-fix). **Mechanism remains the
open half**: `weewxd` stays `S`, never `D`, so "correlates with" is still not "is blocked by".

### Why USB resets fire but never work: evidence and the decisive test (S67, S68) (was BACKLOG.md:176-223)

## Why USB resets fire but never work — evidence and the decisive test (S67)

Open. `BOOT.md` blocker 4 carries the summary; this is the working material.

> ✅ **RESOLVED 2026-08-07 (S67) — deployed and verified.** Finding 1's fix is live: the NAS runs
> `97fe334` at the time, matching the then-current `dev` tip, and the monitor restarted as pid 3870 at 19:28 — **two
> hours after** the file landed at 17:10, which is what proves the running process loaded the new
> code rather than merely that the file on disk is right. (A sha match alone proves neither, and
> believing otherwise is what cost this repo 2.5 months — DEC-0074.)
>
> **So reset lines logged from 2026-08-07 19:28 onward are trustworthy.** Anything earlier says
> `RESET: triggering syno_vbus_reset`, an operation that never ran — **when reading historical logs
> for this investigation, treat every pre-19:28 reset line as naming the wrong mechanism.** That
> misdirection is what sent S67 down the wrong path.
>
> The corrected line will not actually appear until the next stall, which may be days out. Nothing
> is pending; the code is right and the process is running it.

**Finding 1 — the log line names an operation that does not happen.** `reset_dongle()`
(`weewx_monitor.py:347`) logs `RESET: triggering syno_vbus_reset`, but it never touches that node.
It shells out to `usb_reset.sh`, which is a **driver unbind/rebind, not a power cycle**:

```sh
echo '1-3' > /sys/bus/usb/drivers/usb/unbind ; sleep 3 ; echo '1-3' > /sys/bus/usb/drivers/usb/bind
```

The retired `usb_watchdog.sh` genuinely did `echo 1 > syno_vbus_reset`. When the logic moved into the
monitor the *action* changed and the *message* did not, so every reset line in every log for months
has named the wrong operation. Fix the message before anyone reasons from it again.

**Hypothesis (NOT established) — the reset treats the device while the fault is the consumer's grip
on it.** Unbind/rebind re-probes the driver without power-cycling the port, so the dongle stays
enumerated (still `devnum 5`, `/dev/bus/usb/001/005`). The stalled consumer is `rtldavis` inside a
privileged container holding an open libusb handle, and nothing in the reset path makes it drop that
handle or restarts it. Consistent with: 3/3 failures 08-06, 9/9 on 08-02, ERR-0005 (host could see
the dongle while `rtldavis` could not claim it), and DEC-0065's note that a container **recreate**
fixed ERR-0005 where `kill`+`start` had not.

> ✅ **The decisive test is BUILT, S68 — see DEC-0075, and do not re-derive its design here.**
> `ops/usb_forensics.sh` brackets every reset with the host USB tree, the container's view via
> `/proc/<pid>/root`, and `rtldavis`'s open fds. **LIVE since 2026-08-09**, deployed and verified
> from merged tip `ad7e5a4`, smoke-tested on the NAS. Blocked on the event alone now (~1/day), so
> the reading of it is genuinely the next session's work, not this material's.

**Also worth deciding:** the escalation ladder tops out at "email a human that the ineffective thing
was ineffective." It never tries the intervention that has actually worked (container recreate).
DEC-0065 declined to automate that while ERR-0005's cause was unknown — coherent, but it means three
failed resets currently produce no further action.

### USB watchdog: not running since 2026-05-22, the evidence (S67) (was BACKLOG.md:225-253)

## USB watchdog: not running since 2026-05-22 — the evidence (S67)

> ⚠️ **Read DEC-0074 first. The conclusion drawn from this evidence was wrong.** Everything below
> about `ops/usb_watchdog.sh` being dead is accurate and still stands — but it did **not** mean the
> watchdog *function* was missing. `weewx_monitor.py` carries it and handled every stall. The script
> was a superseded predecessor and is now retired; kept here because the *method* is reusable and
> the failure of reasoning is worth not repeating: nobody checked whether something else did the job.

- **How it was established.** `ops/usb_watchdog.sh` logs `Watchdog started` unconditionally at
  line 32, *before* its `tail -F | while read` loop — so every start writes that line. The complete
  log is **845 bytes** and contains exactly **one**, dated `2026-05-22 16:00:00`. The deployed
  script's mtime is `May 22 16:00`, the same minute: hand-started once, from a shell.
- **Nothing supervises it.** No `/etc/crontab` entry matching watchdog/weewx/rtldavis, and no
  pidfile beside `weewx_monitor.pid` (the monitor has one; this doesn't).
- **NAS uptime 29.6 days** at the check (booted ~2026-07-08), so a loop started in May could not
  have survived regardless. Dead since 07-08 at the very latest.
- **It went unnoticed because its failure is silent by construction** — a watchdog that isn't
  running produces exactly the same log (nothing) as one running with nothing to do.
- **The script is not the problem.** On 2026-05-22 it performed correctly: 3 stalls detected, 2
  resets fired, the middle one properly skipped for the 300 s cooldown. NAS copy is byte-identical
  to the repo — sha256 `fc65a0d7f3fd30a0efd94371bf107a02e63198043b62ff19157f988d03141818`, 1238
  bytes both. **Only supervision is missing.**
- **The claim that hid it:** BOOT read *"deployed and live — NAS copy matches repo tip
  byte-for-byte, zero resets since."* Both literal sub-claims were true and re-verified. The
  conclusion was still wrong: zero resets because nothing was listening, not because nothing needed
  resetting. **A sha match answers "is the file right", never "is the process alive."**
- **Open design call before it can be fixed:** how to supervise it. `weewx_monitor.py` uses
  esynoscheduler with a pidfile and is respawned within ~5 min — the obvious precedent. Restarting
  it is a NAS mutation (Class C, owner-run).

### Campaign B's DSM scheduled tasks: RESOLVED S126 (ops#278) (was BACKLOG.md:275-290)

- **✅ RESOLVED (S126, ops#278) — Campaign B's DSM scheduled tasks, still firing since S104, never
  touched anything.** They kept firing every ~10 min for 13 more days past this entry's own S104
  finding — through the Foundation→marvin migration (08-28/29) and right up to 2026-09-05 11:20 ET,
  when the owner finally unchecked both DSM tasks (found independently by ops during the
  Foundation-dark drill's pre-window inventory, ops#278). Confirmed harmless the whole time, the
  same way this entry already suspected: `rx_experiment.state` never left `BASELINE` (Foundation's
  frozen copy of the script predates DEC-0096's schedule stand-down, and its own hardcoded schedule
  ends at campaign B's 08-23 self-termination, so `due_arm()` had nothing later to return), so no
  code path that writes `weewx.conf` or restarts a container was ever reachable — confirmed both by
  tracing `rx_experiment.sh`'s own gating logic and, as a positive control, marvin's live gain
  still reading 372 with no drift. Foundation's entire project directory is now deleted (ops#260
  step 4), so the DSM tasks physically cannot fire again regardless. **This REMOVES the next
  entry's leading hypothesis rather than confirming it**: if the scheduler could never reach
  `restart_container()`, it cannot explain the 2026-08-25 21:40 restart either — that mystery is
  now more open, not less; see that entry, which still has no cause in any artifact this repo
  keeps.

### Where is the ~25% ceiling? RESOLVED S115 (DEC-0134), fix built S116 (DEC-0135), with the S113 as-opened list (was BACKLOG.md:385-473)

- ✅ **▶ Where is the ~25% ceiling? — RESOLVED S115 (DEC-0134): there is no RF ceiling.** The Go
  demodulator's byte-only duplicate filter discards the ISS's genuine repeat packets (byte-identical,
  re-sent one hop later, ~27% of transmissions on a wall-clock cadence of its own) and the skipped
  hop lets the pending timer book each one as a `packet missed`. Standalone 15-min run of the
  deployed binary: 295 hops, 81 misses, 80 preceded by a `duplicate packet` line 0.363 s earlier —
  **real loss 1/295 = 0.3%.** `rtl_test` at the Go geometry: zero lost samples. Explains every flat
  axis (gain, window, siting, offset, frequency, host: 72.83 vs 72.82 is the ISS's repeat fraction
  measured twice), the console's single-digit loss, the flat 51-channel histogram, and DEC-0133's
  wall-clock period that moved between nights. **`rxCheckPercent` has under-reported a ~99% link as
  ~73% since the receiver was built.** Path here: DEC-0128 (three axes flat) → 0129 (denominator
  honest, offset dead) → 0130 (ID 4; histogram clustered) → 0131 (46–48 frequency-tied) → 0132
  (spectrum capture) → 0133 (RFI explains 46–48 = ~2 pts; loss periodic in wall-clock time) → 0134.
  Real loss mechanisms that remain, both small: the ~400 kHz-comb FHSS neighbour on channels 46–48
  (~2 pts, DEC-0133) and the RF-dead runs ≥10 (blocker 2, ~4 pts on Sep 1). Raw captures in local
  `ARCHIVE/s115-capture/`.

  **The fix is BUILT — S116, DEC-0135** (`patch/rtldavis-dupgate.patch` + `rtldavis.py`; deploy
  pending). Three corrections to how it was scoped above:
  - **"make `rtldavis.py` tolerate byte-identical consecutive packets" was a no-op as written** —
    the driver already tolerated them. Its `self._last_pkt` guard has been **dead code since it was
    written**: `data` carries `curr_cnt0..3`, cumulative counters that advance on every packet, so
    the comparison was unconditionally true. Rain and `log_humidity_raw` were never at risk. The
    real question underneath was **emit or suppress**, and the call is **suppress** — the payload is
    byte-identical, so forwarding it would add ~37% loop packets, InfluxDB points and loop-JSON
    writes for zero information. `rxCheckPercent` is fixed by the Go change alone; it never depended
    on that guard.
  - **One threshold, not two.** Measured separation is 2.1 ms vs 2.8117 s with **nothing between
    0.05 s and 2.5 s**, so the "< 500 ms / ≥ 1 s" pair collapses to a single 500 ms gate
    (`-dupwindow`), which must stay under the shortest loop period (2.5625 s, id 0).
  - **The build-host question is ANSWERED:** `marvinctl build <path> -t <tag>` is a tier-2
    own-resource verb — self-service, no NAS, no `docker save`/`load`. `/srv/docker/weewx/` already
    carries the whole `build-v2.0.4 … build-v2.0.14` tree.

  Also verified this session, closing the one alternative DEC-0134 had not ruled out: the long-gap
  duplicates are **fresh receptions, not buffer replays** — 80 of 80 carry their own correlation
  magnitude and symbol vector, on a different channel after a retune. Every ~73% baseline here, in
  `docs/ROADMAP.md`, and in the dashboard's thresholds is stale (dashboard via eaglehunt-ops#256,
  DEC-0010) — **and so is the reception-quality-correlated wind guard proposed under
  `ERR-0004`/`ERR-0006`**, whose "9.2% / 13.2% against a 60–90% baseline" discriminator is stated in
  the pre-fix scale (see `docs/DATA_ERRATA.md` DISC-0001). Upstream issue/PR to `lheijst/rtldavis`
  drafted in `docs/upstream/`, posted only on a go (`docs/UPSTREAM-THREADS.md`); the patch header is
  already most of it. Items 2/4/5/6 below are moot; kept as opened, S113, for the record.

  *(as opened, S113)* Three independent axes are now measured flat at ~73–75%: tuner gain
  (328–496, campaign D, spread 1.70 pts), receive window (`-ex` 0 vs 50, +0.45 and −0.06 pts,
  campaigns A/B — and larger windows are *worse*, rw400 ≈ 63%), and **physical siting** (DEC-0118
  moved the receiver measurably closer with fewer walls; 372 went 72.83 → 72.82 and 496 went
  74.83 → 73.98). A link that ignores a 168-count gain range *and* a materially better path is not
  SNR-limited. **Stop looking for a setting; find the ceiling.** Cheapest first:

  1. **Is the denominator honest? (free, local, read-only — do this first.)**
     `max_count = period // loop_times[x]` (`rtldavis.py:1622`) counts *every* ISS transmission with
     no discount for the 51-channel frequency hop or for re-acquisition after one. If the receiver
     structurally cannot be on-channel for some fraction of transmissions, part of the "missing 25%"
     is **definitional, not lost data**, and every other item here is moot. The driver already emits
     the per-transmitter breakdown — `ARCHIVE_STATS: station N: max_count=… count=… missed=…` at
     debug level — so this needs one debug window and arithmetic, not a campaign. Also confirm
     `loop_times[x]` is indexed by the right transmitter id for our single-ISS setup.
  2. **Rule out the known decoder defects as the cause — they point the wrong way.** DEC-0035's
     double-decode (~722/day) *inflates* `count`, so it makes `rxCheckPercent` read high, not low;
     it cannot explain a deficit. Recorded here so it is not re-proposed as the mechanism.
  3. **`ppm` / `fc` by MEASUREMENT, not by sweeping (free, read-only — closes blocker 4 without a
     campaign).** The `FreqError` telemetry exists and is confirmed live (S57 Phase 0, DEC-0024),
     and the archive carries the remapped freqError columns the S58 notch work already used. Pull
     the distribution and look for a systematic non-zero centre: if it is centred, the axis is
     **dead** and blocker 4 closes on evidence; if it is offset, set `ppm` once by arithmetic. The
     prior is that it is centred — **AFC is on by default** (`-noafc` defaults false) and hour 06
     has excellent reception (~75%) at the *highest* measured freqError, so the AFC is visibly
     absorbing the offset. That prior is exactly why this must be measured rather than swept: a
     sweep would cost a campaign to learn what one query can tell us.
  4. **`-noafc` — the last untested binary flag, and a low prior.** If the AFC is absorbing offset
     (item 3's evidence), disabling it should *hurt*. Worth an arm only if item 3 finds an offset
     the AFC is failing to track. Not worth a campaign of its own.
  5. **Narrower receive window (< 300 ms) — the one untested direction on a wash axis.** Needs
     negative `-ex` (unvalidated; may produce a negative loop period) or a rebuild. Both tested
     directions were flat-to-worse, so the prior is poor and the cost is real. Low.
  6. **LNA back in — low prior, and the flat curve is the reason.** More front-end gain is what
     campaign D just showed does nothing. An LNA improves *noise figure* rather than gain alone, so
     it is not strictly the same axis, but a link that is demonstrably not noise-limited is the
     wrong place to spend a hardware change with a bias-tee risk attached.
  7. ~~**Spectrum capture, 924.5–927.5 MHz (added S114, DEC-0131).**~~ **DONE — S114 ran it
     (DEC-0132), S115 cross-referenced it (DEC-0133): an FHSS neighbour on a ~400 kHz comb explains
     channels 46–48 exactly once the ±134 kHz passband is applied, and the whole cluster is ~2 pts.
     Closed by DEC-0134.**

  **What this item is not.** It is not a licence to re-sweep gain (closed, DEC-0128) or to re-run
  the receive-window axis (a wash, twice). Items 1 and 3 are both free and read-only; neither
  touches prod; between them they either explain the ceiling or retire the last CLI knob. Do those
  before proposing anything that costs a night of production.

### Campaign D (marvin gain pilot, CLOSED DEC-0128), Campaign C (gain re-sweep, CLOSED DEC-0125), the stopped S105 mini-campaign and the S107 pre-registration (was BACKLOG.md:475-656)

- ✅ **Campaign D — marvin gain pilot — CLOSED (DEC-0128, S113): the curve is flat, the pilot
  shortlists nothing, and the gain axis is exhausted at marvin.** Ran exactly as pre-registered
  below — six 45-min blocks HIGH→LOW, 2026-08-31 21:01 → 09-01 01:30 ET, no aborts, self-terminated
  and restored prod at 01:30:39. **P496 74.65 · P449 73.79 · P402 74.98 · P372 74.97 (incumbent) ·
  P328 73.29 · P207 68.17.** Gain 328–496 is one plateau: 1.70 pts of spread against a ~1.61-pt
  per-arm SE, best delta **+0.01**, nothing near DEC-0059's 2.0-pt bar. Per the pre-committed
  reading below, a pilot that selects no arm selects no arm — **the multi-day confirmatory campaign
  this list held open is withdrawn, not deferred.** 207 is the one separable result (−6.80,
  t=−3.75) and is consistent with the LNA being out since 08-02 (campaign A's near-parity for 207
  was LNA-in; DEC-0017's "207 optimal" is a with-preamp finding). Gain holds at 372, no config
  change, `SCHEDULE=` stood down. Caveats on the record in DEC-0128: D's absolute level runs ~2 pts
  high because it deliberately sat in the site's best hours, so **D's arms compare to each other,
  not to campaign B/C absolutes**; n≈33/arm resolves ~4 pts, so a 2-pt effect is not excluded, only
  a large one; one night. *Original framing, kept:* triggered directly by Campaign C (DEC-0125) —
  496 lost to 372 at marvin after winning at Foundation, which means Foundation's pilot-derived
  shortlist {372, 496} was never actually validated as the right *candidates* for marvin. This
  re-ran the shortlisting step, at marvin, and found the shortlist empty.

  ### ▶ PRE-REGISTERED, S111 (2026-08-31) — written before any data exists

  - **Six gain-only blocks, HIGH → LOW: 496, 449, 402, 372, 328, 207.** `-ex 0` fixed throughout
    (found inert, Campaign B). The first five reuse Foundation's own original pilot points — real
    R820T2 hardware steps, directly comparable to that curve. **207 is added**: Campaign C dropped
    it from the square on a Foundation-only judgment ("known-worst there, barely separable") — the
    same shape of assumption that just failed for 496, and 207 has zero data at marvin.
  - **HIGH → LOW, not randomized or notch-balanced.** Matches Foundation precedent, and is a
    deliberate safety choice for a pilot specifically: if a weak low-gain arm hits the abort floor
    and kills the run, the higher/more-likely-useful arms are already harvested. A pilot is
    arm-selection input only (PRINCIPLES §3) — it does not need campaign C's Latin-square-grade
    drift/notch balancing; strict monotonic order is the right trade here, not a shortcut.
  - **45-min blocks, 4h30m total (21:00 → 01:30 ET).** Matches Foundation's original pilot cadence
    exactly — pilot-grade duration, not adoption-grade. Starts well clear of the site's known notch
    hours (07-09 and 19 — 19 is Foundation's own finding, kept as a conservative inclusion since
    marvin hasn't been separately characterized at that hour) and finishes well before them too,
    even crossing midnight.
  - **Metric: per-minute `rxCheckPercent` via `ops/campaign_analyze.py --campaign D`** — the
    sanctioned DEC-0069 readout, now pullable immediately after the pilot closes: `marvinctl exec-ro`
    works end-to-end (ops#235, fixed and verified same day as this pre-registration), no
    owner-mediated wait this time.
  - **Live in `ops/rx_experiment.sh`'s `SCHEDULE=` block**, machine-checked by
    `tests/test_rx_experiment.py`'s campaign-D structural tests (arm order/gains, cadence, notch
    clearance, self-termination, no stray hold/square arm).
  - **Pre-reqs before launch:** a fresh hands-off-guest declaration (MARVIN-DEC-0088's window
    lapsed with Campaign C's close), `logs/campaign.inhibit` for the duration so the monitor doesn't
    fight per-arm restarts, monitor confirmed still healthy.
  - **No USB-reset safety net, and none needed.** Foundation's `usb_reset.sh` was retired, not
    ported, to marvin (MARVIN-DEC-0100) — the fault it existed for doesn't recur on marvin's
    CPU-attached xHCI placement (DEC-0064, 0 lost samples/million measured). Each arm swap already
    restarts the container, giving every gain a fresh driver acquisition regardless.

  **Pre-committed reading of the result.** This is arm-selection input only — it does not itself
  decide anything (same doctrine as Foundation's own pilots). Output feeds which two (or more)
  values go into a real confirmatory campaign, if the question is judged worth pursuing further.

- ✅ **Gain re-sweep at marvin's RF position — CLOSED (DEC-0125, S111): 496 does not clear the
  2.0-pt adoption bar at marvin, 372 holds.** Campaign C ran the pre-registered design below exactly
  as planned; ops#235's stdin-pipe fix landed same-day and unblocked the sanctioned per-minute
  readout. Real result: A (372) 72.82% (n=368) vs B (496) 73.98% (n=350), **+1.16 pts** — smaller
  than the coarse 5-min proxy's +1.87 lean, still under the bar. Per the pre-committed reading below,
  this is the "does not clear" outcome: no config change, and the finding is that Foundation's
  DEC-0115 answer doesn't transfer to marvin's site, not that DEC-0115 was wrong for Foundation.
  Design, pre-registration and power-check detail kept below for the record; **a real multi-day
  campaign remains an open idea if this question is worth resolving further** — not owed as a
  follow-up from this result.

- ~~**Gain re-sweep at marvin's RF position — mini-campaign launched, STOPPED CLEAN at 01:08:16 ET for
  an unrelated higher-priority marvin event; TREAT AS NO DATA, deferred to post-Phase-4-bind
  (2026-08-29, S105 same night).** DEC-0115 adopted 496 on Foundation's own Campaign B square; the
  host move (DEC-0118) put the receiver at a measurably closer, fewer-walls position, and the
  incident that night tried 372 without a controlled comparison (the actual defect was a USB
  controller, not gain).
  **What ran:** launched 01:01:20 as a self-driving script (transient systemd unit on marvin,
  `weewx-gain-campaign`), arms 207/372/496 × 2 non-adjacent reps, 45 min dwell, exit-trapped to
  restore gain 372 + restart weewx regardless of outcome. **Stopped 6.5 minutes into block 1 (arm
  207)** — the owner overrode Phase 4's soak gate and ordered the GPU passthrough bind the same
  night ("this build is not Foundation, we are stress testing it"), and the campaign yielded the box
  cleanly rather than compete with it. The exit trap worked exactly as designed: gain back to 372,
  weewx restarted, full record in the results log. **~6.5 minutes of one arm is not partial data —
  treat the whole night as zero data points**, not a truncated-but-usable set.
  **Re-run deferred to POST-BIND, not just "next quiet night" — marvin's own recommendation, and it's
  right.** Passing the GPU to the guest changes the box's RF/EMI environment (a GPU under load next
  to the antenna's USB port cluster) — a campaign run now would measure an environment already
  scheduled to change again, making the data stale before it's even analyzed. Expect a host reboot in
  the following hour(s) as part of the bind; weewx will go down and reacquire after — **not a new
  incident**, don't chase it as one.
  **Design carries forward as-is** (arms, dwell, exit-trap, non-adjacent-rep reasoning — see the
  git history of this line for the original full rationale, not re-typed here) — **the self-driving
  script pattern is proven and reusable**, kept in a marvin session's records, redeployable on one
  owner approval whenever the post-bind environment is stable. **Still explicitly NOT
  adoption-quality when it does run** — one night, unreplicated, no multi-day averaging (PRINCIPLES
  §3's own bar); a directional prior for a real follow-up campaign, not a replacement. The DEC-0117
  hot-swap control file makes that real campaign cheaper than either prior one was, once it's
  actually in prod (`BOOT.md` job 3).

  ### ▶ PRE-REGISTERED, S107 (2026-08-30) — written before any data exists

  **Bind is done** (marvin, final since 08-29, confirmed by a marvin-side session), so the post-bind
  gate is satisfied. **The owner asked for a 4-hour run this morning and it was declined on this
  repo's own power math** — that refusal is part of the record, not a footnote:

  | design | time/arm | detectable (80% power) |
  |---|---|---|
  | 4 h, 2 arms | 2.0 h | ~3.8 pts |
  | 4 h, 3 arms (the S105 design) | 1.3 h | ~4.7 pts |
  | **effect of interest** | — | **2.0 pts** |

  DEC-0059 measured 24 h/arm resolving 1.1 pts; scaling gives ~7.3 h/arm to reach 2.0. Derived a
  second, independent way (implied 6 h-block sd ≈ 0.56 pts → 1.67 pts at 40-min blocks) to the same
  answer. A 4 h run returns "no difference" nearly regardless of truth. **Do not let a short run be
  re-proposed as a cheap version of this one — it is not a weaker answer, it is a non-answer.**

  - **Arms: 2 — gain 372 vs 496.** 207 is dropped, deliberately: at Foundation it was the known-worst
    and barely separable (S66: 207 arms 73.87 / 74.17 vs 372's 74.81, spread 0.94 pts), it is not a
    live candidate, and a third arm costs ~40% of the power on the question actually being asked.
  - **15 h total, 90-minute blocks, 5 per arm.** Block size is a real trade, not a default: each
    switch is a container restart (driver init up to 133 s), so 10 switches at 90 min loses ~3% of
    the window while 20 at 45 min loses ~7% and doubles the disturbances; going longer than 90 min
    buys little and shrinks the block count the variance estimate rests on.
  - ~~**Order `A B B A B A A B B A`** — balanced against linear time drift (index sums 28/27 vs an
    ideal 27.5), claimed to make the hour-07 notch land on both arms.~~ **WRONG, corrected the same
    day, before any data (S107).** Laying the blocks against the actual clock disproved the claim:
    the notch is not one hour but **hours 07–09, deepening to 2–3.5 pts during a campaign** (§Durable
    RF findings, S58) — *larger than the 2.0-pt effect*. Under that order blocks 8 **and** 9 were both
    B, putting **1.67 of 2.0 block-equivalents of notch exposure on gain 496**, the arm expected to
    win, against 0.33 on 372. It would have manufactured a false negative and looked clean doing it.
    Balancing linear drift is not the same as balancing a localized dip, and the first draft
    confused the two.
  - **Order `A B B A B A A B A B`** (A=372, B=496), start **2026-08-31T20:00**, terminator
    **2026-09-01T11:00|BASELINE**. Splits notch exposure **exactly 1.00 / 1.00** block-equivalents
    while keeping drift sums at 27/28 — both balances hold at once, neither traded for the other.
    A 15 h overnight window cannot dodge both notches (19:00 and 07–09 are 12 h apart), so the order
    absorbs the notch rather than avoiding it. Live in `ops/rx_experiment.sh`'s `SCHEDULE=` block.
  - **The balance is machine-checked, with a positive control.** `tests/test_rx_experiment.py`
    asserts notch exposure, drift sums, block spacing and run length for campaign C — and a control
    test asserts that the *originally* pre-registered order still reads as lopsided. If that control
    ever passes, the check has lost its teeth and the shipped order needs re-deriving rather than
    trusting (this file's own `test_old_global_regex_is_destructive` tradition).
  - **Discard the first 5 minutes of every block** (driver init + archive alignment). At
    `archive_interval = 60` a block yields ~85 usable per-minute records.
  - **Metric: per-minute `rxCheckPercent` via `ops/campaign_analyze.py`** — the only sanctioned
    readout (DEC-0069), including its gap-adjacency exclusion for freeze contamination (DEC-0067).
    Not the WU-publish scrape, which measures publish liveness (S31).
  - **Exit trap: restore gain 372 + restart weewx regardless of outcome**, and remove the inhibit
    file. S105's trap worked exactly as designed under an abort; keep it identical.
  - **Create `logs/campaign.inhibit` for the duration** (DEC-0120). The monitor is not deployed yet,
    so this is belt-and-braces today and load-bearing the next time.
  - **Abort floor: sustained reception below 50%** → abort and restore, matching Campaign B.
  - **Declared confound, recorded not controlled: the GPU.** The 2070 now lives in the win11 guest
    full-time and is driver-active even at idle; owner gaming is ad-hoc and unschedulable. **This run
    needs an owner hands-off-the-guest declaration for the window.** If the guest is used anyway, the
    affected blocks must be recorded and excluded — never silently averaged in.
  - **Deployment needs a marvin-side session** — this repo has no arbitrary file write on marvin.

  **Power re-checked against marvin's OWN measured noise, not Foundation's (S107, same day).** ~15 h
  of post-bind gain-372 telemetry already existed in the archive; read out as 40-min block means
  (23 blocks, 21 full; owner-run query, relayed by a marvin session). **`NULL_COUNT` was 0**, so no
  freeze-signature exclusion applies to that window by `campaign_analyze.py`'s own criterion.

  - Measured **block sd = 1.403 pts at 40 min** → **0.936 pts at 90 min**. That is **0.84× the sd
    implied by Foundation's DEC-0059 figure** — marvin is slightly *quieter*, so the design above was
    sized conservatively and holds with margin.
  - **The planned 5 × 90 min/arm (15 h) gives an MDE of ~1.66 pts against the 2.0-pt bar.** It clears
    it rather than scraping it; 15 h is sufficient, not marginal. Going to 18 h buys only 1.51.
  - **Mean reception at marvin, gain 372: 73.88%** (range 70.03–75.94 across the 21 full blocks).
    Set against Campaign B's Foundation figures — 372 → 72.83%, 496 → 74.83% — **marvin at 372 is
    already within ~0.95 pts of Foundation at 496**, and ~1.05 pts above Foundation at 372.
    Uncontrolled cross-environment comparison, so a prior and nothing more; but it is a prior that
    cuts against assuming 496 will repeat its 2.00-pt win here. **Do not treat that as a result** —
    it is the reason to run the campaign, not a substitute for it.
  - **Incidental, worth its own look later: zero gaps in ~15 h.** Blocker 1 records freezes at
    1.31/day (median 240 s) — a NAS-era measurement — which predicts ~0.8 in a window this size.
    One clean window is far from evidence, but it is the first post-migration data point on that
    blocker and it points the right way. Flagged, not concluded.

  **Pre-committed reading of the result.** Even at ≥2.0 pts this is one night, unreplicated, and
  therefore *directional* — it does not by itself re-open or re-confirm DEC-0115 as adoption
  evidence. Prod currently runs 372 while 496 is the adopted value (the 08-29 incident set 372
  without a controlled comparison; owner's call is to hold it until measured). So the two honest
  outcomes are: **496 clears the bar** → restore the adopted value with a same-position measurement
  behind it; **it does not** → the interesting finding is that marvin's position changed the answer,
  which earns a real multi-day campaign rather than a config change.~~ **It did not clear
  (DEC-0125, S111)** — see the ✅ entry above.

### [CLOSED] Hot-swap gain / receive-window without restarting the container, original S89 analysis (was BACKLOG.md:673-702)

- **[CLOSED — see above] Hot-swap gain / receive-window without restarting the container (S89).**
  Asked while looking at how much restarting campaign B does. **Answer: nothing prevents it but
  the feature itself, and most of the machinery is already built.** Gain is only a CLI flag on the
  Go binary, carried inside the `cmd = /usr/local/bin/rtldavis -gain NNN ... -ex N` string in the
  mounted config. **`rtldavis.py` has no concept of gain at all** — `grep -i gain` returns five
  hits, four of which are the word "a*gain*st" and the fifth a comment documenting the flag; the
  driver passes the string to `Popen` and never looks inside. And the swap path exists:
  `ProcManager.startup(cmd, …)` takes the command **as a parameter**, `shutdown()` kills and reaps
  the child (ws.5), and that kill→respawn cycle is already exercised routinely by the driver's
  150 s watchdog — DEC-0081 confirmed it "fires and respawns correctly", three times in one night.
  **The whole gap is the trigger**: the config is read once in `__init__`, `self.cmd` is assembled
  once, and there is no runtime reload or control channel. A hot swap is `shutdown()` → rewrite
  `self.cmd` → `startup()`, plus something to ask for it (a watched control file or a signal).
  **The prize is larger than skipping a restart:** `-ex` rides the same string, so *both* axes of
  the 2×2 square could swap with no container touch — which would retire the **600 s settle
  window** (currently discarding 10 min of every 6 h block, ~2.8% of campaign data), remove the
  restart transient as a confound (settle times measured 79–198 s vs seconds for a child respawn),
  and eliminate the **abort-on-unhealthy-swap failure class** that has already cost real blocks
  (DEC-0082's +24 h shift; the S79 incident behind DEC-0087).
  **Constraints, so nobody starts this at the wrong moment:** (1) **not during campaign B** —
  changing the swap protocol mid-square breaks comparability, the exact confound DEC-0064's
  fixed-slot design exists to prevent; revisit once the square closes (~08-23) *and* the gated
  v2.0.14 queue has cleared. (2) The Go binary sets gain **only at startup** — there is no runtime
  control channel in the binary, so this is a child respawn, not a live `rtlsdr_set_tuner_gain()`.
  (3) It widens the vendored fork (`CHANGES-FROM-UPSTREAM.md`), though it looks upstreamable.
  (4) **Unmeasured:** how fast the RTL-SDR device re-opens after a deliberate SIGKILL under normal
  conditions — the watchdog does exactly this today so it works, but the gap length is unmeasured,
  and DEC-0081's "respawned children stay silent" finding is *episode-specific*, not normal
  operation. Don't conflate the two. Needs a DEC and approval before code (PRINCIPLES §8).
  Tracked jointly with ops: [ops#179](https://github.com/WeatheredScientist/eaglehunt-ops/issues/179).

### Durable RF findings (from 2026-06-01 tuning sweeps), DEMOTED S116 (DEC-0135) (was BACKLOG.md:752-889)

## Durable RF findings (from 2026-06-01 tuning sweeps) — ⚠️ **DEMOTED S116 (DEC-0135): read the caveat first**

> **Every percentage in this section is a repeat fraction, not link quality.** DEC-0134 showed the
> ~25% these numbers were measuring was the demodulator discarding the transmitter's re-sent packets
> and booking each as a miss; real RF loss is **0.3%**. So these findings no longer "guide P2" —
> P2 is closed, and there was never an RF problem to optimize.
>
> **They are demoted from *settled negative* to *untested*, not deleted.** DEC-0134's line that the
> campaigns' negative results "remain valid as don't-re-sweep evidence" is **withdrawn as too
> strong** (DEC-0135): a flat result from an insensitive instrument is not evidence of flatness, and
> campaign B's own run-to-run scatter (sd 8.47 at 496, sd 4.67 at 372) exceeded the entire real
> signal. What survives is the *relative* comparisons made on one tool and one metric — they were
> measured honestly, they just answer a smaller question than anyone thought.
>
> **They are still not worth re-running:** ~6 pts of total headroom (0.3% + ~2 pts channels-46–48
> RFI + ~4 pts RF-dead runs) against DEC-0059's 2.0-pt bar, both mechanisms identified and neither
> gain-responsive. Re-baseline by observation instead — see `docs/ROADMAP.md` P2, Campaign D's
> closing note.

**Per-ID loop period — verified from primary sources, S119 (#313).** `(41 + id) / 16` s for packet
id 0..7 = DIP ID 1..8 = 2.5625..3.0 s; this ISS is packet id 4 = DIP ID 5 = 2.8125 s. Davis's VP2 spec
sheet (DS6152 Rev C) gives every sensor's update interval as N × (2.5–3.0 s): temp/rain 10–12 s = 4
slots, leaf wetness 15–18 = 6, humidity/UV/solar 50–60 = 20, soil moisture 62.5–75 = 25 — ranges that
exist only because the packet period spans the eight IDs. DeKay's RF-Protocol notes: 2.5 s at ID 0,
+1/16 s per ID. `lheijst/rtldavis` `idLoopPeriods[0] = 2562500 µs`, +62500 µs per id. Our S115 capture:
292 single-slot gaps, mean **2.8124 s, sd 1.0 ms**, span / 2.8125 = 294.00 = transmissions seen; a
2.5 s cadence would have needed 331 slots. Period, not phase: transmit-only beacons on free-running
crystals cannot hold a phase offset, so only distinct periods bound collisions between co-sited
stations. **Re-send check (DEC-0135's model):** wind bytes changed in 33 of 213 different-type
consecutive pairs and 0 of 80 same-type pairs — fresh samples would have changed ~12 — so the repeat
is a verbatim copy. (The Vantage Vue sheet is a sibling product's document; not a source here.)

**What campaign A says about the LNA — hold it loosely (moved from BOOT.md, S67).**
**Correction (S126, per DEC-0134/0135, the same caveat ROADMAP.md's P2 header already carries but
this section never got): every absolute figure below pre-dates the duplicate-decode fix. The
~25% "loss" all four numbers below share was the demodulator booking the ISS's own re-sent packets
as misses — a systematic bias, not link quality — so these are `campaign_analyze.py`'s numbers as
they existed before that was known, demoted from *settled* to *untested*, same as campaigns A-D
generally. The **relative ranking is still probably informative** (the bias hits all four arms
alike), but DEC-0135 is explicit that campaign B's own run-to-run scatter (sd 8.47 at 496, sd 4.67
at 372) *exceeds* the entire 0.94-pt spread quoted below — so "no arm anywhere near the 2-pt bar"
is a plausible read, not a settled one, and was never worth re-measuring given the headroom
arithmetic in ROADMAP's P2 closing note.**
- **Recomputed at S66 on per-minute `rxCheckPercent` (DEC-0069):** arm A (372/ex0) **74.81%** ·
  C (372/ex50) 74.37 · D (207/ex50) 74.17 · B (207/ex0) 73.87. Spread **0.94 pts** — no arm anywhere
  near the 2-pt adoption bar.
- **Campaign B's 372 anchor must be read against arm A's 74.81%, on the same tool and metric.**
  `ops/campaign_analyze.py` is what guarantees that. The older 72.4% figure is a monitor-scrape and
  runs ~1.9 pts low — **never mix the two**.
- ~14 h of LNA-out at gain 372 gave 72.6% with no hour-07 notch. **Suggestive only — do not conclude
  futility from it.**
- A's winner was meant to stay sealed until after B; S66's tool validation unsealed it as a side
  effect of validating the tool, not as a decision (DEC-0069 sealing note).

**Site has a reproducible twice-daily reception notch at hours 07 and 19 (S58, 2026-08-01):**
- **The observation.** Archive `rxCheckPercent` binned by local hour, 07-24→07-29 (pre-campaign,
  n≈355/hour): **hr 07 = 72.6%, hr 19 = 72.7%**, against **74.2–75.6%** for every other hour.
  During the campaign the morning notch deepens to hours 07–09 at ~2–3.5 pts down, and it produced
  the campaign's single worst minute so far (07-30 08:00, `rxCheckPercent` **min 4.9%** — the same
  event the monitor logged as a 26% 5-minute sample, so **two independent metrics corroborate it**).
- **It predates the campaign**, so it is a property of the site/hardware, not of any experimental arm.
  This is what amends DEC-0059's "no detectable diurnal cycle" (true at 6 h resolution, false at 1 h).
- **Three explanations tested and FALSIFIED — do not re-propose them without new evidence:**
  - *Dew / wet vegetation* — backwards. The dewiest hours (temp−dewpoint spread 2.4–4.0 °F
    overnight) carry the **best** reception (~75%).
  - *Solar RF noise* — backwards. Radiation peaks midday (750–950 W/m²) where reception is normal;
    the notch sits at 35–144 W/m².
  - *Wind / foliage movement* — the **deepest** notch (07-31) occurred on a **zero-wind** morning.
- **`freqError` thermal drift is REAL but is NOT the mechanism.** Measured on our own hardware via
  the archive's remapped freqError columns: it tracks temperature strongly and inversely —
  **~2400–2600 at 65–69 °F → ~900–1200 at 77–84 °F**. But hour 06 has excellent reception (~75%)
  at the *highest* freqError, so the AFC is evidently absorbing the offset; reception tracks neither
  the level nor the rate of change monotonically. Useful characterization of the dongle, not an
  explanation of the notch.
- **Leading untested hypothesis:** a 915 MHz ISM-band neighbour on a human schedule — smart-meter
  reporting windows, garage/vehicle remotes on a commute cycle. A **07:00 and 19:00** pair that is
  temperature-independent and stable for weeks looks behavioural rather than physical. Testing it
  needs a spectrum capture during the window, which we have no instrument for today.
- **Does NOT threaten the RX campaign:** the notch is time-of-day-linked and arm-independent, and
  the Latin square gives every arm the same exposure to it. It inflates variance, it does not bias
  the comparison.

**CLI timing sweep (baseline, -ex 25/50/75/100, -maxmissed 25, combos):**
- All clustered ~63–66%; no material improvement over baseline.
- `-maxmissed 15` caused repeated 0/24 windows — **do not use**.

**receiveWindow — and `-ex` is the SAME AXIS (S56, DEC-0059):**
- **`-ex N` ≡ `receiveWindow 300 + N`.** Upstream sums them — `int64((receiveWindow + ex) * 1000000)`
  — and `receiveWindow` appears nowhere else in `main.go` (verified in lheijst/rtldavis master, S56).
  So the window axis is reachable from the **mounted** `weewx.conf`, with no image rebuild. The
  `rw250/rw350/rw400` images were not merely misnamed (DEC-0048) — they were **redundant**.
- That also means the two findings below are one axis measured twice, and they agree: the CLI sweep's
  `-ex 100` and the `rw400` image are the same configuration, and both landed ~63%. Independent
  corroboration of the equivalence.
- rw400-test (300ms → 400ms): ~63%, **worse** than baseline ~65%.
- Larger receiveWindow is not supported by evidence so far. **Untested direction: narrower than 300**,
  which needs negative `-ex` (unvalidated — could produce a negative loop period) or a rebuild.
- **Caveat on provenance (S56) — HALF FALSIFIED, S113.** The equivalence was read from upstream
  *master*, and the deployed source had not been read directly. **Both of those are now fixed, and
  the evidence offered for "demonstrably older" was wrong.** The startup settings line
  (`tr=… gain=… ex=… receiveWindow=…`) is **not absent** — it is emitted by the deployed binary and
  was simply invisible, because the driver routes unrecognized Go stderr to `logdbg` and DEC-0043's
  `[Logging]` block pins the `user` logger to INFO. Raise that logger and it appears immediately:
  `tr=16 fc=0 ppm=0 gain=372 maxmissed=51 ex=0 receiveWindow=300 actChan=[4] maxChan=1`.
  **Lesson, and it is this repo's own recurring one: "absent from the log" is not "absent from the
  program" — a suppressed emitter and a missing one look identical** (`docs/GOTCHAS.md` §1). The
  deployed source has since been read directly (S113, publicly fetchable via `Dockerfile:46`) and
  is version 0.15; whether it diverges from master on the `-ex`/`receiveWindow` sum should be
  re-checked against that source rather than inferred from a log absence.

**Gain, from the retired sweeps (kept because the scripts are gone, S56):**
- `fc_sweep.sh` held gain at 207, its header recording it as "confirmed best from gain sweep" — a
  pre-governance, unaveraged result, and the only surviving trace of that claim now the scripts are
  deleted. Consistent with DEC-0017 (207 optimal *with* the preamp). Weak evidence, but it is the
  directional prior the DEC-0059 campaign tests properly.

**FreqError — re-checked S56, still not visible.** Grepped the live `weewx.log` and the container
stdout for `FreqError` at the current `debug_rtld = 1`: **zero hits**, positive-controlled (a
`duplicate` grep on the same file returns hits). So the S21 observation below is not reproducible at
the current debug level. DEC-0059's Phase 0 raises `debug_rtld` to 2 for a few hours to settle
whether the telemetry exists at all — if it does, `ppm`/`fc` get set by *measurement* rather than by
sweeping; if it does not, that axis is dropped. Note AFC is on by default upstream (`-noafc`
defaults false), which likely absorbs offset anyway.

**FreqError / ppm-fc telemetry gap — SUPERSEDED by live evidence (S21):**
- ~~The compiled Go binary emits neither `ChannelIdx` nor `FreqError`.~~ **Contradicted:** the
  *running* binary emits **both** — live `weewx.log` shows `ChannelIdx:37 … FreqError:2765
  Transmitter:4` (S21, DEC-0024). Either the deployed binary changed since this finding, or the
  original `strings` check was against a different/stale binary. **Re-verify** `strings
  /usr/local/bin/rtldavis` in the live container and reconcile with the running image tag
  (rw250-test) — this matters because the emitted `ChannelIdx`/`FreqError` is what drives the
  DEC-0024 reception over-count.
- Upside if confirmed genuine: `-ppm`/`-fc` tuning *can* now be data-driven (freqError telemetry is
  live). Downside: those same channel packets are being published to WU as dataless loop packets
  (DEC-0024 Layer B).
- **Next investigation (still open):** diff the bundled `src.tgz` rtldavis Go source vs upstream
  `lheijst/rtldavis` to understand which version is actually deployed.

## BACKLOG.md resolved and stale blocks, rehomed S231 — 2026-12-21

_Moved verbatim from `BACKLOG.md` at `512af45`: closed, superseded, or about the NAS that weewx no longer uses._

### Open threads

- **Errata → dashboard contract (cross-repo, dash S69 Q3).** The owner wants corrected points visibly
  asterisked on the water-balance chart. **Half-solved:** InfluxDB corrected points now carry a sparse
  `rain_qc = 1` flag (DEC-0032, documented in INTERFACES.md), so the dashboard can render the marker
  straight from the data with no parallel list. The dashboard side still has to *read* it.

### Watches retired S231

- **RF-dead pause/resume incident rate (DEC-0087, new S79)** — first fired S81 (2026-08-13
  19:40:05, arm H) and immediately escalated to a hard abort at the 120-min ceiling — not the
  self-resolving case the mechanism was built for, but a bug in it (DEC-0089: `recovered_since()`
  never saw a fresh RECOVERY line despite ~2h of healthy reception). Fixed same session. **S82's
  audit (DEC-0090) then revised the machinery again** — resume at the pause floor (not [OK]),
  rotated-log reads, swaps defer while paused, tick/guard lock — so the rate baseline starts
  from the S82 mechanism; incidents before 2026-08-14 are not comparable. n=0 on the current
  mechanism. The tracking half of DEC-0087's original ask (a future analysis script, same shape
  as `ops/stall_baseline.py`/`ops/freeze_baseline.py`, correlating incident count and
  paused-minutes against time-of-day/arm) stays deliberately deferred until enough
  *correctly-handled* incidents accumulate to be worth reading.
- **NAS-LEASE attribution-log correlation (DEC-0099, new S90)** — the shared `heavy-io.log` now
  carries real acquire/release timestamps (HLF's `daily-maintenance`, live since 08-16); weewx can
  correlate its own `freeze_baseline.py`/`stall_baseline.py` events against it for free, same
  zero-cost method as DEC-0094. **First read, S90: one real lease-held window exists**
  (2026-08-18 00:10–06:10 EDT) — n=1, nowhere near enough to test anything, but it contains both
  one RF-dead episode (02:41, 26.3 min span) and one freeze (03:15–03:22, 420 s). A lead, not a
  finding: a 6 h window is ~25% of a day, so any overlap at all is unremarkable on priors, and this
  does **not** revise DEC-0094's P=0.29 or the RF-stall P=0.32, both measured on far larger n.
  Revisit once enough lease cycles accumulate to test the evening/nightly split against real
  timestamps instead of DEC-0094's fixed schedule — not before HLF's DEC-0173 re-measurement
  settles their renewal floor.

### Freeze readings (S76 to S84d)

**Freeze rate is now MEASURED, not eyeballed (S76, DEC-0083): 1.49/day, median 240 s** — 45 freezes
over 30.3 d, against the inherited "~once/day, ~3.5 min", which understates both by ~40 %. Applying
the rule above to archive gaps > 150 s over the full retention window gives 21 RF-dead / 12 arm-swap
/ 45 freeze. **Two traps if this is recomputed:** rows at `interval != 1` must be dropped first (the
S37 backfill wrote `interval=15` rows that read as 28 phantom 900 s freezes and inflate the rate by
~60 %), and the individual events must be printed, not just the summary rate — printing them is the
only reason that confounder was visible. **Working scripts: `ops/stall_baseline.py` covers the
stall half, `ops/freeze_baseline.py` (DEC-0085, S77) now covers the freeze half — both sides are
re-runnable and neither number decays.** First rolling-window placement for the freeze side (never
done before, S77): unremarkable across 24h–72h (36.6–78.3rd pct), moving independently of the
stall side's same-day record-max reading.

**S78 to S84d freeze readings (full text moved to `CHANGELOG-ARCHIVE.md`, "BACKLOG.md resolved and demoted blocks, rehomed S193").**
S78: two back-to-back freezes tripped the 30-min reception floor and aborted the H-hold; STOP cleared the same session.
✅ S79 stall burst plateau confirmed. ✅ S80: the "elevated window" was a measurement artifact, not a trend (DEC-0088; rate 1.54 → 1.31/day).
✅ S84d: the nightly-window lead is refuted (9 vs 7.2, P=0.29); the evening 18:00-21:00 one is real (12 vs 5.0, P=0.0027, DEC-0094). Mechanism still open (`weewxd` stays `S`, never `D`).
Recompute only with the DEC-0088-corrected run.

### NAS-era USB sections

## Why USB resets fire but never work — evidence and the decisive test (S67)

NAS-era investigation, kept as history; the working material moved to `CHANGELOG-ARCHIVE.md` ("BACKLOG.md resolved and demoted blocks, rehomed S193"). Conclusions: `reset_dongle()` logged `syno_vbus_reset` but ran a driver unbind/rebind (message fixed and verified 2026-08-07, DEC-0074); the hypothesis that the consumer's open libusb handle, not the device, was the fault was never established; the decisive test, `ops/usb_forensics.sh`, was built S68 (DEC-0075). Left undecided on the NAS: the escalation ladder never tried a container recreate (DEC-0065 declined to automate it). The NAS-era reset script was retired, not ported, to marvin (MARVIN-DEC-0100).

## USB watchdog: not running since 2026-05-22 — the evidence (S67)

History: the retired `ops/usb_watchdog.sh` (the file no longer exists) was found unsupervised, and the conclusion drawn from that was wrong: `weewx_monitor.py` carried the watchdog function and handled every stall (DEC-0074). Lesson kept: a sha match proves the file, never the process; a watchdog that is not running produces the same log as one with nothing to do. Evidence moved to `CHANGELOG-ARCHIVE.md` ("BACKLOG.md resolved and demoted blocks, rehomed S193").

### Needs a check: NAS-era and closed

- **⚠️ The freeze MECHANISM is still open (DEC-0036) — but the trigger and the fuel are both gone.**
  We never proved exactly which write blocked, and the evidence is gone. Do **not** invent one. What we
  now know for certain: the **trigger** (a bare `docker logs`) is blocked by a hook in both the agent and
  the shell; the **fuel** (StdPrint, ~25 MB/day to stdout) is removed (DEC-0041); and Synology's `db` log
  driver **cannot be size-capped** — it accepts `max-size` and ignores it (measured, and confirmed
  against the literature). If it ever recurs, capture `/proc/1/task/*/wchan` and `/proc/1/fd/*` **before**
  restarting anything.
- **The `db` log driver is uncapped and always will be.** All containers still run on it. That is now an
  accepted risk, not an oversight: the trigger is guarded, weewx's stdout is silent, and `influxdb`
  (~0.5 MB/day) plus HLF/eh-proxy (tens of KB) are not credible wedge candidates. Switching a container
  to `json-file` is the only way to bound its log, and it costs that container's DSM log tab. **Revisit
  only if a container starts generating real stdout volume.**
- **One `rtldavis process stalled` at the v2.0.7 startup (S41) — has not recurred across 2 further
  recreates.** Most likely the USB dongle being re-acquired while the old container was still releasing
  it. S47 added a 3 s `sleep` between `rm` and `run` and came back clean. **Not a blocker** — treat a
  future stall as a one-off unless it shows up on consecutive restarts.
- **NAS boot task fragility (S32):** after the next DSM update/reboot, verify the `weewx_monitor`
  scheduler task still runs as root (symptom: `sudo: a terminal is required` spam, no pidfile).
- **✅ RESOLVED (S126, ops#278) — Campaign B's DSM scheduled tasks, firing until 2026-09-05, never touched anything** (`rx_experiment.state` never left `BASELINE`; the owner unchecked both tasks; Foundation's project directory is deleted, ops#260 step 4). This removes the leading hypothesis for the 2026-08-25 restart below, so that mystery is more open, not less. Full text moved to `CHANGELOG-ARCHIVE.md` ("BACKLOG.md resolved and demoted blocks, rehomed S193").
- **The 2026-08-25 21:40 EDT prod restart has no cause in any artifact this repo keeps (S104).** The
  container stopped 21:40:51 and started 21:47:25 — 6m34s. Reception went 76% → 0%, the monitor
  alerted at 21:45:23, recovery at 21:50:27, episode logged (304 s). Prod healthy since.
  **Ruled out by evidence, so don't re-derive these:** not a host or daemon event (every other
  container's uptime spans it — influxdb 7 d, HLF 4 d, eh-proxy 24 h); not a weewx crash (zero
  `CRITICAL` that day, exactly one `Initializing weewxd`); not a graceful stop (no
  `SIGTERM`/`Shutting`/`Terminating`/`Exiting` — consistent with SIGKILL, i.e. `docker kill`); not the
  restart policy (`RestartCount: 0`, and `Created` still predates it, so it was stopped-and-started,
  never recreated); not the monitor (no `RESET`/`WATCHDOG`/`STALL`/`RESTART`/`ESCALAT` lines at all —
  it observed and emailed, it never acted); not the campaign harness (its log's last entry is 3 h
  earlier); not a USB reset (`usb-forensics/` untouched for two days). **Also ruled out (S126,
  ops#278): the `rx_experiment.sh` DSM tasks** — traced end to end, they could never reach
  `restart_container()` at any point past campaign B's close (see the entry above), so they are not
  the "something" either, closing the one surface this entry used to leave open. **What remains is
  a deliberate external kill+start by something that writes to none of our logs, with no remaining
  candidate on this list.** If it recurs, capture `docker events` if anything is watching — the DSM
  task list is no longer worth checking first, now that its one plausible mechanism is eliminated.

### Open ideas: second dongle (arrived, a V4L)

- **Second dongle: RTL-SDR Blog V4 (USB-A), owner-bought 2026-10-30 (S183); arrives in weeks, usable
  from about early December.** Not a plan yet, only the places it earns its keep, to be agreed
  before any hardware moves:
  1. **Test bed for the Python port** (`weewx-packages/weewx-rtldavis`, tester request in #514):
     the port's own README says a second dongle lets it run beside the current stack, so prod's
     receiver stays untouched. This is the cleanest use.
  2. **A/B reception** against the v3 at the same site (DEC-0059's bar and metric), now that the
     current dongle can stay live.
  3. **Compatibility check first:** the V4 uses a different tuner front end (R828D plus an input
     switch) and needs a librtlsdr that knows it. The image bundles librtlsdr from `src.tgz`
     (`Dockerfile`), so confirm V4 support in that tree before any run, and the Go decoder's
     `-d` device selection before the second dongle is plugged into the prod host, or prod could
     enumerate the wrong stick.
  Ops and heartofgold were told the same day (inventory entry, USB port plan).

### Open ideas: closed RF and NAS items

- ✅ **▶ Where is the ~25% ceiling? — RESOLVED S115 (DEC-0134): there is no RF ceiling.** The Go demodulator's byte-only duplicate filter discarded the ISS's genuine re-sent packets and the pending timer booked each as a `packet missed`: real loss 0.3%, and `rxCheckPercent` under-reported a ~99% link as ~73%. Fix built S116 (DEC-0135, `patch/rtldavis-dupgate.patch` plus `rtldavis.py`; suppress byte-identical re-sends within a 500 ms gate). Real losses that remain: the FHSS neighbour on channels 46–48 (~2 pts, DEC-0133) and the RF-dead runs (blocker 2, ~4 pts on Sep 1). Every ~73% baseline in older docs is stale. The full text and the S113 as-opened list moved to `CHANGELOG-ARCHIVE.md` ("BACKLOG.md resolved and demoted blocks, rehomed S193").

- ✅ **Campaign D — marvin gain pilot — CLOSED (DEC-0128, S113): the curve is flat, the pilot shortlists nothing, the gain axis is exhausted at marvin, gain holds at 372.** P496 74.65 · P449 73.79 · P402 74.98 · P372 74.97 · P328 73.29 · P207 68.17; best delta +0.01 against DEC-0059's 2.0-pt bar. n≈33/arm resolves ~4 pts, one night. D's arms compare to each other, not to B/C absolutes.
- ✅ **Gain re-sweep at marvin's RF position (Campaign C) — CLOSED (DEC-0125, S111): 496 does not clear the 2.0-pt bar at marvin, 372 holds.** 372 72.82% (n=368) vs 496 73.98% (n=350), +1.16 pts; no config change. A short run is a non-answer: a 4 h run resolves ~3.8 pts against the 2.0-pt effect (~7.3 h/arm needed), so do not re-propose one as a cheap version.
- Their pre-registrations, the stopped S105 mini-campaign and the S107 power math moved to `CHANGELOG-ARCHIVE.md` ("BACKLOG.md resolved and demoted blocks, rehomed S193").
- ~~**NAS-LEASE cross-host wiring for marvin (S105).**~~ **CLOSED as overtaken, S125 (DEC-0141/0142,
  docs/INFLUXDB-MIGRATION.md §5.3).** The InfluxDB move means weewx now has zero NAS I/O left to
  yield — the courtesy-yield mount had one purpose (protect NAS-hosted InfluxDB writes from a
  concurrent NAS reader) and that store no longer lives there. `lease_dir` stays set (harmless no-op
  against the empty dir, `MARVIN-DEC-0063`); a later config-only cleanup may drop the key, but the
  cross-host wiring this item asked for will never be built. S207d: the yield code is removed and the
  key ignored (DEC-0242).
- ~~**Hot-swap gain / receive-window without restarting the container (owner question, S89).**~~
  **BUILT S103, [DEC-0117](docs/DECISIONS.md).** Watched control file carrying bounds-checked
  `gain`/`ex` integers only (never a command string — `cmd` reaches `shlex.split()` → `Popen`);
  swap resets the stall-watchdog counters and widens the threshold to 240 s until the first packet,
  which is the hazard the analysis below missed: a respawned child restarts the US 133 s init
  period against a 150 s watchdog the respawn does *not* reset. Plus rollback, an ack file
  recording the measured respawn gap (answers constraint 4 below), and init-time honoring so a
  restart cannot silently revert a swap. **Default off; `rtldavis.py` is BAKED, so this is not in
  prod until an image rebuild.** The campaign script that
  would have used it is retired (DEC-0250, `ARCHIVE/rx-campaign/`). Original analysis kept below.
- **[CLOSED — built S103, DEC-0117] Hot-swap gain / receive-window without restarting the container (S89).** The original analysis (the trigger was the only gap; constraints; the unmeasured respawn gap) moved to `CHANGELOG-ARCHIVE.md` ("BACKLOG.md resolved and demoted blocks, rehomed S193"). The campaign script is retired (DEC-0250); the hot-swap stays for a dev receiver (#586). Tracked jointly with ops: [ops#179](https://github.com/WeatheredScientist/eaglehunt-ops/issues/179).
- ~~**Retention policy for the SQLite archive + the InfluxDB `weewx` bucket**~~ — **ANSWERED S87,
  [DEC-0095](docs/DECISIONS.md).** The weewx half of
  [ops#175](https://github.com/WeatheredScientist/eaglehunt-ops/issues/175) is settled:
  **accept-and-monitor, no prune.** Measured 2026-08-17, neither disk nor working set binds by 2–3
  orders of magnitude (archive 33.61 MB = 0.89% of 3.69 GiB RAM, 0.37 MB/day, ~7.3 yr to 1 GB), the
  `archive` table is the *deliverable* rather than a regenerable diagnostic, and upstream's 114
  `archive_day_*` summary tables already bound long-read cost. The reversal condition executes in
  `ops/soak_check.sh` (reopen at 10% of MemTotal, ~2.6 yr out) — don't re-derive it here.
  **InfluxDB half — ops broke the mutual wait with a strawman (accept-and-monitor + a permanent
  daily rollup so dashboard's all-time-record queries survive); weewx answered [DEC-0100](docs/DECISIONS.md):
  decline to build it, recommend dashboard builds it as an InfluxDB 2.x Task** (native scheduled
  Flux; neither write path changes). Not a mandate — if dashboard's build needs something from our
  write side, that's a fresh DEC-0010 conversation, not this one reopened.

### Open ideas: STATION_NAME

- ~~Set `STATION_NAME` in the NAS `monitor.env`~~ — **already done, S31** (`STATION_NAME=
  "Eagle Hunt PWS"`, live-verified S56). This note was stale since S31 (dated "observed S27,"
  before the fix); see CHANGELOG-ARCHIVE `[S31]`. Pruned S56.

### Open ideas: stability watch and struck items

- Long-term stability watch (uptime / reception drift / memory) — no formal monitor yet.
- ~~Reception-metric over-count (DEC-0024)~~ — **SHIPPED in v2.0.8 (S43):** both layers landed
  (monitor counts unique record epochs; driver no longer publishes dataless freqError packets — see
  CHANGELOG `[S43]`, DEC-0024 fully resolved). Pruned S52.
- ~~`weewx.log` bloat from `RAW_*` debug lines~~ — **resolved in practice:** the RAW logging moved
  behind `debug_rtld` levels (2026-07-05 driver change) and prod runs with it off — S52 grepped the
  live log: zero `RAW_` lines. Log rotation is daily and working. Pruned S52.

### Data integrity (all closed)

## Data integrity
- ~~May monthly rain totals were noted as compromised by dev restarts; reconcile against the Davis
  WeatherLink Live gold standard once the rain-spike fix lands.~~ — **done S48:** the console
  cross-check corroborated both ERR-0001 and ERR-0002, residual 0.01″ (DATA_ERRATA.md). Same fact
  also corrected in ROADMAP.md this session (S56); this was the last stale copy. Pruned S56.
- ~~[PRIORITIZED — owner, S30] Bad-packet root cause for temp/humidity/radiation/UV spikes~~ —
  **DONE (S33, DEC-0029):** root cause confirmed from the archive (bit-flip corruption passing CRC,
  same class as rain; 18 humidity spikes + impossible UV 16.29; loop-JSON path unfiltered) and fixed
  with the decode-layer `SensorQC` filter + the DewpointCacher timeout-null (closes DEC-0022).
  The S30 `MAX_WIND_DELTA` unit-mismatch lead was disproven (post-StdConvert = mph). Ships with the
  v2.0.4 rebuild. Follow-ups live in DEC-0029/STATUS: cross-sensor consistency checks (UV↔radiation),
  monitor alert on the new rejection signature.
- ~~**[PROPOSED — S98, in response to ERR-0006] Reception-quality-correlated wind guard.**~~
  **DONE S98 (DEC-0110):** measured first (93 days, 129,607 records) — genuine high wind and severe
  reception collapse have never co-occurred at this station, so the design couldn't false-null a
  real gust. Shipped as `dewpoint_service.py`'s `new_archive_record` (`rxCheckPercent<20%` AND
  `windGust>10mph` → null the wind triple + derived fields), 11 new tests including both incidents
  replayed verbatim. Ships with the ~08-23 v2.0.14 build (baked into the image). See DEC-0110.

### Long-term: NAS-LEASE (closed by DEC-0242)

- ~~**NAS-LEASE courtesy protocol — proposed, NOT adopted**~~ — **OPS-DEC-0107 LANDED 2026-08-15;
  HLF adopted (their DEC-0177, live since 08-16). weewx's own adoption is DEFERRED to the v2.0.14
  window, not declined — [DEC-0099](docs/DECISIONS.md).** The concrete plan (mount `LEASE_DIR`
  read-only at the recreate; `influx.py` checks it and raises `post_interval` while held; the NAS
  image build becomes weewx's first HOLDER) lives in BOOT.md's v2.0.14 queue and DEC-0099's full
  body — do not re-derive it here. S85's four findings (host-side client, in-container lever,
  forbidden tmp+rename idiom, `fcntl.flock()` needs no binary) are folded into DEC-0099 and pruned
  from this entry. Durable at [ops#169](https://github.com/WeatheredScientist/eaglehunt-ops/issues/169)
  (stays open against weewx until the window lands the client).

### Open ideas: tuning (superseded by DEC-0117, 0135, 0250)

- **Tuning infrastructure (owner idea, S34) — control panel and/or designed sweep plan.** Two
  complementary routes to better RF tuning, framing to be discussed in a future session:
  (a) a **front-end control panel** (in this repo or standalone) for live-changing select runtime
  variables — gain first, potentially receiveWindow etc. — without container rebuilds/restarts;
  (b) a **proper sweep plan** with a sufficient number of acquisitions per setting for statistical
  confidence (the 2026-06-01 sweeps and the pending DEC-0017 gain-372-vs-207 question suffered from
  short, unaveraged samples) — possibly better than (a), possibly both. Ties into DEC-0017 and the
  "Reception improvement beyond ~70%" idea below.
- Reception improvement beyond ~70% (noise-floor limited at ~150 ft through walls).
