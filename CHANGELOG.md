# Changelog — weewx-rtldavis

Most recent first. Governance-era entries are session-tagged (`[S16]`, `[S17]`, …). Release tags
(`v2.0.1`, `prod-baseline-20260704`, …) are called out inline. Pre-governance history is summarized
under [Pre-S16].

---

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
