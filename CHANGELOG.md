# Changelog — weewx-rtldavis

Most recent first. Governance-era entries are session-tagged (`[S16]`, `[S17]`, …). Release tags
(`v2.0.1`, `prod-baseline-20260704`, …) are called out inline. Pre-governance history is summarized
under [Pre-S16].

---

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
