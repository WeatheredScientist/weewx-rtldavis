# Design: why was a packet missed?

**Status:** Accepted (owner, 2026-12-25) as DEC-0267 and DEC-0268 (S245, Opus 5.6). Built S246, in prod with v2.10.0 since 2026-12-27, with two
rules added on the way (DEC-0269). §3 and §4 show what was built.
**Idea from:** jbonzey's [weewx-rxprobe](https://github.com/jbonzey/weewx-rxprobe), a GPLv3 add-on for the Python port.

**Recommendation:** build a small version. The decoder measures the signal power it already computes and prints numbers; the
driver names the cause. Build the time-gate fix in §5 with it.

## 1. What the logs we have already say

Nine days with packet logging (12-05, 12-07 to 12-12, 12-23, 12-24): 241,935 hops, 124 missed packets, every one a single miss.

| Question | Answer | How |
|---|---|---|
| Are the misses spread evenly? | No. 70 of 124 are on 2 of the 51 channels: 38 (921.49 MHz) and 40 (922.49 MHz). An even spread gives 5. Channel 39, between them, has 1 | the hop line before each miss |
| Is the signal weak there? | No. Every channel sits at about 18 to 19 dB signal to noise, within about 1.5 dB of each other. Decoding starts to fail near 3 dB | spread of the steady tone after each frame, in the verbose log, set against the same figure from a synthetic tone |
| Was the station fading around a miss? | No. The visits to the same channel before and after a miss are as clean as usual | same figure |
| Is it our stick or decoder? | No. The V4L on the NAS, another stick on another computer, missed 92 of prod's 105 misses at the same moment. Chance gives about 9. On channels 38 and 40 it missed 63 of 63 | 12-05 and 12-07 to 12-12, both logs, matched within 1.2 s |

So nearly all our misses come from the air or from the transmitter. The logs cannot say which: another device may be
covering the packet, or the station may not be sending it. That needs signal power at the moment of the miss.

**This will not improve our reception.** We lose 0.05% of packets. The build is worth it for users with poor reception, and
because it settles what a long silence is.

## 2. The two open P2 questions need less than we thought

**A 150 s stall is not a deaf receiver.** The decoder has one loop. While samples arrive, it prints a hop for each of
51 misses, and then at least one every 149.07 s. That is under the driver's 150 s limit. When samples stop, the
loop blocks and prints nothing. Run on the real decoder with a stand-in for the dongle:

| Case | What the decoder prints |
|---|---|
| Samples flow, no station, US timing | a hop every 149.07 s |
| Samples stop (short EU pattern) | nothing more, from that moment |

This holds for transmitter IDs 1 to 5 on the US band. IDs 6 to 8 have longer periods, so there a deaf receiver can also reach 150 s.

**The seven stall lines that survive from 08-11 to 10-22** show 1 or 2 hops since the last packet in five cases. A deaf
receiver would show 51. So in those five the samples stopped, or the host did. The other two are fresh decoders
with no packet yet, and the line cannot tell. One `DATA DROUGHT` line (08-12, 52 hops in 304 s) does look deaf, and also fits the
noise-frame loss that DEC-0229 fixed.

**Known causes since the move to marvin:**

| Event | Cause |
|---|---|
| 10-22, 62 min | marvin was down (ERR-0011, heartofgold's postmortem). `BOOT.md` and the ROADMAP still called it unexplained |
| 12-06, 7 records | marvin's clock was stepped (DEC-0265) |
| 12-07, 35 records | marvin's NVMe drive dropped off the bus (#646) |
| 12-14, 3 records | a noise frame the time gate let through (§5) |

From 11-25 to 12-24 there was no stall line, and every other gap over 90 s is a restart. The long freezes of July and August
were on the NAS, and stay unexplained.

## 3. What the decoder will print

Power is the mean of |filtered sample|² over 128 samples (0.48 ms), from the array `Demodulate` already fills. The
decoder keeps the last second of it.

| Line | When | Fields |
|---|---|---|
| `miss_diag:` | after each `packet missed` | transmitter, channel, noise, this channel's usual noise (`floor`) and usual level, level in the expected slot, strongest burst within 20 ms, its offset and length, samples short |
| `rx_stats:` | once a minute, from its own goroutine | samples read against expected, longest gap between blocks, how late the timer ran, share of clipped samples |
| `chan_stats:` | once an hour | per channel: usual level, noise |

- The expected slot is counted in samples from the last accepted frame, so no clock is involved.
- `rx_stats` has its own goroutine because the main loop stops when the samples do. A silence then explains itself:

| In the log | Meaning |
|---|---|
| `rx_stats` present, samples as expected | deaf: no station, or noise only |
| `rx_stats` present, samples short or zero | the dongle or USB |
| `rx_stats` late or absent | the process or the host was stopped |

**The driver** names the cause of each miss in one INFO line, at the normal log level. That is about 14 lines a day here. It also stops calling
every stall with output `RF class`: the label will come from `rx_stats`.

| Cause | Rule, starting values |
|---|---|
| nothing heard | no burst 4 dB over the noise within 20 ms |
| weak | a burst in the slot, 10 dB or more below the channel's usual level, or less than 12 dB over the noise (DEC-0269) |
| overlap | a burst over 7.7 ms long, or 3 dB over the usual level, or noise 6 dB over this channel's usual noise (DEC-0269) |
| garbled | usual level and length, still not decoded |
| another device only | a burst nearby, none in the slot |
| samples lost | 1,344 samples (5 ms, one packet) or more missing since the last accepted frame |
| not measured | the slot was not in the samples kept, or the channel has no usual level yet |

The decoder prints numbers and the driver names causes, so a rule can change without a new Go patch, and old logs can be read again.

**Not changed:** what is accepted, dropped or hopped on; the loop JSON, InfluxDB and archive contracts.

## 4. Does the measurement work?

Synthetic frames through the real `Demodulate` and `Parse`, 400 per row, station at 20 dB:

| Case | Missed | Named |
|---|---|---|
| Nothing sent | 400 | nothing heard 400 |
| Weak, -2 to 2 dB | 270 | weak 270 |
| Station always near the limit | 53 | weak 53 |
| Interferer 10 dB below the station | 0 | |
| Interferer 3 dB below | 198 | overlap 187, garbled 11 |
| Interferer equal | 362 | overlap 361, garbled 1 |
| Interferer 10 dB above | 368 | overlap 368 |
| Interferer longer than half a second, equal or 10 dB above (200 each) | 400 | overlap 400 |
| Interferer, and the station not sending | 400 | overlap 285, another device only 89, garbled 26 |

- **Limit:** under a strong burst it cannot tell whether our packet was also there. "Overlap" means "something else was on the channel".
- **Cost:** 0.32 µs on top of 2.8 µs per block, about 11% of the decoding work, measured on the Mac. The prototype said 6%. The mark in §6 is on the whole decoder in prod, and is not measured yet.
- The interferer is an invented signal. Real ones will move the thresholds.

## 5. The time gate has a hole (DEC-0268)

The gate measures a frame against the *nearest* slot of the schedule. For the first 100 ms after a real frame, the nearest slot is the one
just used, so a noise frame there passes. The decoder has already hopped, so it books the noise frame on
the next channel and is one hop ahead of the station from then on. It hears nothing for 51 misses, then re-syncs: 3 to 4 minutes.

| Run on the real decoder, short EU pattern | Frames heard | Missed |
|---|---|---|
| No noise frame, 52 s | 17 | 0 |
| Noise frame 60 ms before a real one, 52 s | 17 | 0 |
| Noise frame 60 ms after a real one, 34 s | 6 | 5, then a re-sync |
| The same, with the fix, 34 s | 11 | 0 |

- **The fix:** drop a frame that comes less than half a period after the last accepted frame from the same transmitter. No station sends that soon.
  None of 272,294 accepted frames in ten logged days did.
- **Seen in prod:** 12-14, 1:58:39 PM ET, a frame with an impossible message type, two wind reports 60 ms apart, then 3 records lost. The
  11-20 2:23 AM gap has the same shape, but its log does not show the timing.
- **Size:** about 3 records every month or two.

## 6. Proof for the build

Items 1 to 4 are done (S246): `tests/test_missdiag_patch.py`, `tests/test_miss_cause.py`, `tests/go/fakedongle.go`. Items 5 and 6 wait for the release.

1. The patched decoder accepts byte for byte what it accepts today, on the existing replay tests. The gate fix has its own test, and the case above is the positive control.
2. A stand-in dongle goes into `tests/go/`, so the whole program runs in CI. S231 and this session each wrote one and kept neither in the repo.
3. The table in §4 becomes a test, with these numbers as the floor.
4. `rx_stats` keeps printing after the samples stop.
5. **In prod, one week:** at least 90% of misses get a cause other than "garbled", and the decoder's CPU rises by less than 10%.
   **Baseline, v2.9.0 in prod (S256, 2026-12-27):** 1,184 s of CPU in 72,550 s, 1.63% of one core, with packet logging on (which costs the decoder nothing, DEC-0264). The mark is 1.80%.
   Read it as `ps -eo etimes,cputimes,comm` in the container, over at least a day.
   "Not measured" does not count as named either. The misses are the `Missed a packet:` lines of the seven days after the deploy, about 14 a day here.
6. **Channels 38 and 40, fixed in advance:** mostly "overlap" means another device near 921.5 and 922.5 MHz; mostly "nothing heard" means our transmitter skips them. Either way we record it and change nothing, at 0.05% lost.

## 7. Alternatives

- **Use rxprobe itself.** It hooks the Python port's receiver class, which we do not have. We take its idea and its three causes, not its code.
- **Work it out in the driver, from the verbose log.** Done above, for free. It sees only packets that decoded, so it can rule out "weak" but never see a miss.
- **Save the raw samples of every miss.** The best evidence, about 0.5 MB each. Not by default. Worth a switch later if "garbled" is common.
- **A web page like rxprobe's.** Later, if users ask. The lines come first.
- **Build nothing.** Defensible for our station alone. Rejected because a new user's first question is "why am I missing packets?", and today we cannot answer it.

## 8. Found on the way, not part of this

**The frequency correction reads the wrong part of the packet.** Upstream's `Parse` uses the preamble's index in a buffer of 2,048
samples to read one of 1,024, so it averages the last 7 bits and the tone after them, not the preamble. It
also corrects only part of what it measures. Here 3.2 kHz is applied, and at 18 to 19 dB nothing is lost. In the synthetic test a
3 kHz error costs a weak station about 2 dB. It needs its own measurement (`BACKLOG.md`).

The scripts, the prototype and the stand-in dongle are in the maintainer's local `ARCHIVE/s245-missprobe/`.
