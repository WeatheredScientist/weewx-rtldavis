# Changelog — weewx-rtldavis

Most recent first. Governance-era entries are session-tagged (`[S16]`, `[S17]`, …). Release tags
(`v2.0.1`, `prod-baseline-20260704`, …) are called out inline. Pre-governance history is summarized
under [Pre-S16].

---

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
