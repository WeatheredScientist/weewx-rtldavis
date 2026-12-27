# Design: keep the records a restart loses

**Status:** Accepted as DEC-0276 (S254, owner's yes, 2026-12-27). Built in S255, in prod with v2.10.0 since 2026-12-27; what the build changed and what was tested is in §9 (DEC-0277).
**Plan:** `docs/ROADMAP.md`, the S239 plan ("first after this plan", DEC-0262), moved ahead of the rows that wait for the Pi.

**Recommendation:** three small changes, in one session, for the next release.
1. **Resume the hop schedule.** The decoder starts on the channel the station will use next, instead of waiting for it to come round.
2. **Replay the last minutes.** The driver keeps its last ten minutes of raw frames in a file and, after a restart, gives WeeWX the ones it had not archived.
3. **Obey a stop.** Today WeeWX in our container ignores a stop signal and starts a new decoder instead.

An ordinary restart would then lose no record, and rain that fell during any gap of up to an hour would be counted.

**How sure this is:** the losses and the schedule test are measured on prod's logs. WeeWX 5.6.0 and the decoder were read, not run. The savings
in §1 are a model.

## 1. What a restart costs today

31 days of prod logs (11-26 to 12-26): 18 restarts, 75 one-minute records lost.

| | Restarts | Lost today | With part 1 | With parts 1 and 2 |
|---|---|---|---|---|
| Ordinary (release, setting, crash) | 11 | 15 | 4 | **0** |
| Host reboot | 6 | 25 | 20 | 13 |
| One 32-minute outage | 1 | 35 | 33 | 31 |
| **Total** | **18** | **75** | **57** | **44** |

The last 44 are minutes when nothing was listening. No software on the same computer can recover them (§7).

The model assumes the worst case, a first packet 3.4 s after the decoder starts (0.6 s to open the stick, then one 2.8 s slot), and a stop 1.5 s before the start
where the log does not show the last packet. Three of the six reboots are in the host's own change log; the other three have the same log pattern.

Three separate causes:

- **The wait for the hop.** A new decoder parks on one channel until the station lands on it, up to 143 s here. In the seven restarts with packet logging on, the
  first packet came 27 to 137 s after the start, median 54 s.
- **The unfinished minute.** WeeWX holds the current minute in memory and writes a record about 15 s after its minute ends. A stop throws away the current
  minute, and in those 15 s the one before it too. If the new decoder hears something before the minute ends, a record is written from that part
  alone, and nothing marks it.
- **The rain counter.** The first reading after a start only sets the baseline. Rain that fell in the gap, or in the part of a minute that was thrown away, is never counted.
  This is the only loss that makes a daily total wrong.

## 2. The schedule survives a restart

The station visits 51 channels in a fixed order, one every 2.8125 s. Its last frame therefore gives every later slot.

| Silent for | Pairs tested | Wrong channel | Timing error, median | 99% | Largest |
|---|---|---|---|---|---|
| 1 min | 26,192 | 0 | 1 ms | 3 ms | 166 ms |
| 10 min | 25,943 | 0 | 7 ms | 25 ms | 175 ms |
| 1 h | 24,767 | 0 | 44 ms | 102 ms | 218 ms |
| 2 h | 23,306 | 0 | 88 ms | 159 ms | 291 ms |

Pairs of frames from eight logged days, treated as if nothing had been heard between them. The decoder listens until 362 ms after a slot is due, so one hour is safe.

Across real restarts it held too: the channel was right in all three that could be checked, 58, 74 and 100 slots after the last frame. On 12-13 the host's clock moved 123 ms
over a reboot, still inside the 362 ms.

## 3. Part 1: resume

- The driver already sees every frame and hop. It hands a new decoder the last frame's transmitter, channel and age in the environment variable
  `RTLDAVIS_RESUME`. A decoder that does not know the variable ignores it, so the driver still works with a stock one.
- The decoder (an eighth patch) sets its last visit and last channel from that and skips the park. Its own `HandleNextHopChannel` then steps the schedule
  forward to now, as it does after a miss.
- **Every active transmitter needs a frame less than an hour old.** Otherwise it parks as today.
- **The first frame may be up to 350 ms off schedule.** After that the time gate (DEC-0229, DEC-0265) is back at 100 ms.
- **Eight missed slots in a row before the first frame, and it parks as today.** A wrong resume costs 23 s.
- It also serves the driver's own restart after a stall and the gain hot swap (DEC-0117), which wait for the hop today as well.

## 4. Part 2: replay

- **The file:** one line per frame (host time, time since boot, channel, the eight bytes), in the archive directory, which every install already keeps. Ten minutes is about
  15 KB. It is appended at each frame, because prod is stopped with `docker kill`, which gives no warning, and trimmed by rename. A torn last line is skipped.
- **What to replay:** at start WeeWX asks the driver for records newer than the last one in the database (`genStartupRecords`). The driver takes that time, returns
  nothing, and splits the file there:
  - frames up to it go through the driver's checks silently, so the rain baseline, the wind hold and the gust check start warm;
  - frames after it become ordinary loop packets with their own times, sent before the first live one.
- **WeeWX does the rest.** 5.6.0 files each packet by its own time and can hold several open minutes. The database is asked first, so no minute is written twice.
- **Rain in the gap** is booked with the first live reading, under today's limits (16 tips at once, up to 45 when a second reading confirms it, DEC-0249), for a gap of up to an hour.
  After that the baseline is set fresh, as today.
- **The driver needs one clock.** Its checks call `time.time()` and `time.monotonic()` directly in about 15 places. During a replay they must see the frame's time.
- **`rxCheckPercent` stays absent** from the first record after a start, as today.
- **Setting:** `[Rtldavis] frame_log`, on by default, empty to switch off. If the file cannot be written, one log line and today's behavior.

**What readers will see:** for a fraction of a second the loop file runs again through packets up to about 75 s old, and ends on the newest. InfluxDB gets the same
points again under the same times. Uploads use archive records, or only the newest packet.

## 5. Part 3: a stop that stops

On a stop signal `weewxd` shuts its engine down, restores the default action and signals itself (`weewxd.py`, `os.kill(0, SIGTERM)`). In our container `weewxd` is process 1, and Linux
does not deliver a default-action signal to process 1 from inside its own container. The call does nothing, the main loop goes round, and a new engine and decoder start.

All six reboots show it, for example 12-13: "Terminating weewx version 5.5.2" at 11:47:20.334, "startup process" at 11:47:20.335. The container then lives until something kills it. By
Docker's documented default a user's `docker compose stop` waits 10 s and then kills WeeWX without warning. This is probably also what DEC-0008 saw when it banned
`docker stop`; that was not tested.

**Fix:** `tini`, a very small init program, as process 1 in the image. Prod keeps `docker kill` (DEC-0008) until a stop has been tested on the real stick.

## 6. Tests

**Before the release:**
1. The decoder with the fake dongle: resume after 3 s to 1 h, two transmitters, a stale or wrong hint that must fall back within 25 s.
2. The logged days cut at many points, with gaps of 3 s to 1 h: the same records as the uncut day except for the slots in the gap, and the same rain total.
3. Real WeeWX 5.0.0 and 5.6.0, killed at different seconds of the minute, the 15 s after a minute included: no record missing, none doubled.
4. The loop file ends on the newest packet and passes `contract/check_contract.py`.
5. The container exits within 5 s of a stop signal.

**In prod, over the first three ordinary restarts:** first packet within 10 s of the decoder's start, no record missing, no rain booked that the counter did not show.
How each is read: §10.

## 7. What it does not fix

- **Minutes when nothing listened.** Only a second receiver can fill those. The Heltec board on order keeps days of records (DEC-0266) and is the natural one.
- **A failed stick or a lost station.** The decoder parks and waits, as today.
- **A sensor battery change or counter reset during a gap** can look like rain, as it can today in a reception gap. It needs a jump of at most 45 tips that a second reading confirms.
- **WeeWX 5.0.0** keeps fewer open minutes than 5.6.0. That was not read; test 3 decides it. The image has 5.6.0.

## 8. Alternatives

- **Resume only.** The cheapest part, and it leaves the rain error and the half-empty records.
- **The decoder in its own container,** running on while WeeWX restarts. It would lose nothing when only WeeWX restarts, but a release replaces both, a reboot stops both, and every user would have two services to run.
- **Refill from WeatherLink or Weather Underground,** as done by hand for ERR-0008. It needs an account, depends on a cloud service, and that refill came back as 15-minute records.
- **Write the unfinished minute at the stop.** Prod's stop gives no warning, and neither does a crash.
- **Do nothing.** About 15 records a month from ordinary restarts is 0.03% of the month. The rain error and the ignored stop are the better reasons to build this.

## 9. As built (S255, DEC-0277)

**Added to the design:**
- **During a replay the driver closes each record itself** (`BreakLoop`, WeeWX's own way to end the packet loop). WeeWX 5.0.0 holds only two records open and
  loses the older one when a third begins, so §4's "WeeWX does the rest" was true for 5.6.0 only.
- **The driver did not load on WeeWX 5.0.0** since the archive schema of DEC-0232, because 5.0.0 keeps its schemas elsewhere. Fixed, since test 3 needs it.

**Different from the design:**
- `rxCheckPercent` is absent from every replayed record, not only the first one after a start.
- The file holds 10 to 20 minutes, up to 30 KB: it is trimmed once in ten minutes.
- The decoder gives up per transmitter, so one that is silent does not send the others back to the park.

**Limits the build showed:**
- Replayed packets have no radio frequency errors (`freqError`; they come from lines the file does not keep) and no barometer (the pressure service fetches it after the start).
- With `[StdArchive] no_catchup = True` WeeWX does not ask for old records, and the driver replays nothing.
- WeeWX's own rain rate, where it computes one, can be a tip or two off for 15 minutes after any restart. It rebuilds its list from the archive, by the minute.
- A station half a slot late against the hint is never heard, and the decoder parks after 23 s, as designed.

**Found while preparing the release (S256, DEC-0278), and fixed:** going back to an image without the frame file for a while, and forward again within the hour, counted the rain
of the time between twice. In a test, 11 tips were booked where 1 was new. Now the driver takes no rain baseline from the file when the database has records newer than the file's last frame.

**Tests of §6:**

| Test | Result |
|---|---|
| 1. Fake dongle | Passed: 16 whole-decoder runs, 3 s to 1 h, two transmitters, stale and wrong hints |
| 2. Logged days | Passed: 479 cuts in 8 days, gaps of 3 s to 58 min. Every record at a cut and the rain total match a driver that was never stopped. In 5 cuts the comparison lost the very first record of its two-hour window, before any restart: WeeWX 5.0.0's rule again |
| 3. Real WeeWX | Passed on 5.0.0 and 5.6.0: 18 kills in 51 minutes, twelve of them in the first 15 s of a minute. No record missing or doubled |
| 4. Loop file | Passed: ends on the newest packet, and the contract checker accepts it |
| 5. Stop signal | `scripts/stop_image.sh`, in CI only: no container was run on the workstation |

**Not tested, because it needs the real stick:** the first packet within 10 s of the decoder's start, the timing error over a real restart, and a stop with a real decoder.

## 10. Prod checks

Fixed in S256, before v2.10.0 ran on the real stick. Read `weewx.log` with a filter on `user.rtldavis` and `weewx.manager`: the other lines around a start
carry station IDs.

**The deploy itself does not count.** v2.9.0 leaves no frame file, so that restart loses records as before. It only has to show:
- `frame_log /opt/weewx-data/archive/rtldavis-frames.log`, no `frame_log: cannot write`, and a file that grows by a line per packet, at most about 30 KB;
- `tini` as the container's process 1 (`ps` in the container).

**Then the first three ordinary restarts** (a setting, a release, a crash; not a host reboot). Turning packet logging off after the deploy is the first (DEC-0278).

| Mark | How it is read | Fails when |
|---|---|---|
| First packet within 10 s | from the last `startup process` line to `Go … resume: ID:4 heard`, in log time | over 10 s, `resume: not used`, `back to the init`, or no `RTLDAVIS_RESUME` line |
| No record missing | `Added record` stamps from 5 min before the stop to 5 min after the start | a minute is absent or there twice |
| No false rain | rain in those records against the rain counter in the frame file (message type E, last value before the stop and first after) | the rain is not the counter's step times 0.01 in |

Also note, without a mark: the `ms off` in the `resume:` line (§2 expects a few ms after a minute) and the counts in the `replay:` line.

**Results**

| Restart | First packet | Records | Rain |
|---|---|---|---|
| The deploy, 12-27 2:27 PM ET (does not count) | no hint, as expected | 2:27 PM missing | dry |
| 1: packet logging off, 12-27 2:50 PM ET | **pass**, 1.8 s; -1.8 ms off, 0 missed | **pass**, 2:44 to 2:56 PM each there once; 271 frames read, 19 packets replayed | **pass**, but dry: the counter stood at 52 before and after |

**If one fails:** an empty `frame_log` in `[Rtldavis]` and a restart turn off the replay, the rain baseline and the hint. If records are still wrong after that, go back to the
rollback tag. A slow first packet alone is only the old behavior and can wait for a session.
