# A Raspberry Pi test bed: the Davis station, then a 433 MHz station, then the whole stack

**Status:** Accepted (DEC-0260, owner's yes in chat, 2026-12-23; §11 added by DEC-0261, 2026-12-25; the port
comparison moved ahead of stage 2 by DEC-0262, 2026-12-25; its tooling and readout by DEC-0263, S240; §11's purpose and timing changed by DEC-0266, S244). The Pi was set up 2026-12-30 (S259). Replaces
`docs/ZAPHOD-DEV-RECEIVER-DESIGN.md` and #586, which planned the same stick for a Windows PC.
**Date:** 2026-12-21 (S231), rewritten to the owner's goals 2026-12-23 (S236) · **Applies:** DEC-0011,
DEC-0012, DEC-0225, DEC-0227, DEC-0228, DEC-0235, DEC-0236 (its method), DEC-0238

## 1. What it is for

The owner's goals, 2026-12-23:

- **Short and medium term:** the RTL-SDR Blog V4L working on a Raspberry Pi 400 and reading the current Davis
  station (the ISS); then a small test station, no anemometer required, using a Bosch BME680; then the same setup
  fed by a 433 MHz station of the kind other vendors sell, as proof that the stack carries over.
- **Long term:** one suitably sized Pi that does the reception, the database and a web-hosted dashboard.

It also gives this repo a place to run decoder patches, librtlsdr bumps and release candidates on live radio before
prod sees them.

**Rules, for as long as it exists:** it never touches prod, uploads nothing, holds no production credential, and is
not reachable from the internet. Prod reads nothing from it. It is not a standby: the outage plan is
`docs/LIFEBOAT-RUNBOOK.md`.

## 2. What changes between stations, and what must not

| Part of the chain | Davis ISS (stage 1) | 433 MHz station (stage 2) |
|---|---|---|
| Decoder: radio to raw packets | `rtldavis` | `rtl_433` |
| Driver: raw packets to WeeWX readings | `rtldavis.py` | an `rtl_433` driver such as `weewx-sdr` |
| WeeWX: calibration, checks, derived values, SQLite | the same | the same |
| Live output: the loop-JSON file, optional InfluxDB | the same extensions | the same extensions |
| Dashboard | the same | the same |

**So stage 2 runs stock WeeWX 5 with our two extensions, not our Docker image.** The image's first start accepts only
the Davis driver or the simulator, and it carries no `rtl_433`. Growing it into a WeeWX for every station would be a
separate decision.

**What stages 1 and 2 must not rule out:**

- A reader depends only on the SQLite database and the loop file (`docs/INTERFACES.md`), never on anything Davis.
- Each station has its own database and its own WeeWX folder. Readings from two stations never share an archive.
- InfluxDB stays optional.
- Missing readings (no wind, no rain, no UV) are left out, never filled with zeros.
- What is installed by hand is written down as it happens, because it becomes the install guide.

## 3. The plan

One Pi and one stick. The stick cannot receive 915 and 433 MHz at once, so the stages take turns.

| Stage | What | Done when |
|---|---|---|
| **1. The ISS** | Raspberry Pi OS 64-bit, `docs/QUICKSTART.md` and our image, timed; then a 60 s archive interval, 24 h to settle and 72 h scored | §4's bars. Then README and ROADMAP can stop saying "smoke-tested" for arm64 |
| **Port comparison** | The #514 promise, right after stage 1 (DEC-0262) | §5: one readout, posted on #514, good or bad |
| **Heltec board comparison** | A $30 radio board as a second way in (DEC-0266): its WeeWX half as soon as a board is in hand, its radio half during the port comparison | §11 |
| **2. A 433 MHz station** | A cheap bought station, stock WeeWX, `rtl_433`, our extensions, the BME680, and the dashboard | §6 |
| **3. The whole stack on one Pi** | Reception, database and dashboard together, then web hosting | §7 |

Stage 1 changes only the computer and the stick, against a signal known to be good. Stage 2 then changes only the
station side. The stages do not touch prod; the port comparison needs two short prod restarts, on the owner's go.

**Before stage 1:** nothing is left to build. The two defects this design first listed (the arm64 image loading a
librtlsdr that lacks the V4L, and `host-setup.sh` installing v2.4.0) were fixed in v2.8.0 (#686). The port
comparison's adapter, readout, swap script and the board's capture script are written and tested (S240, §5 "Tooling").

## 4. Stage 1: the bars

**Acceptance, run as a new user would.** The tester has only `docs/QUICKSTART.md`: no repo, no chat, no
help from us. The owner runs it, so the result is recorded as a rehearsal: the ROADMAP asks for a tester
who has not read the repo, and that line stays open. Every pause, wrong turn and question is written
down with its time.

- PASS: a first `Added record` line holding real readings within 30 minutes of the first command
  (flashing the OS excluded), with no step that is missing from the page.
- PASS: `doctor` exits 0 and names the stick as a V4L.
- PASS: after pulling the power and restoring it, records resume with no human step.
- Reported: the measured time against the page's "ten minutes".

The maintainer's ISS is not on the factory channel, so the tester is told its channel number. That is
something a real owner would know.

**Before the soak,** prove the library inside the container: `ldd /usr/local/bin/rtldavis` resolves to
`/usr/local/lib`, and the log has no `PLL not locked`.

**Soak PASS, over the 72 h:** zero `rtldavis process stalled`, zero container restarts, zero steps over
90 s between archive records, mean `rxCheckPercent` ≥ 90. Reported: peak memory, CPU, temperature. A miss on
reception alone means moving the antenna and starting the soak again; it says nothing about arm64.

## 5. The Python port comparison, pre-registered

### What was promised, and what is already known

On #514 we said: from about early December, the port beside our Go decoder on the same transmitter, the
same antenna if possible, over a few days, reporting `rxCheckPercent`, the log, dropped and doubled frames
and CPU, good or bad; and a decision about co-maintaining only after the test. A status reply went out on
2026-12-21, with this plan and no start date.

Two others have since run the port on real hardware
([#15](https://github.com/weewx-packages/weewx-rtldavis/issues/15),
[#18](https://github.com/weewx-packages/weewx-rtldavis/issues/18)):

- **cdavis289** (x86, two sticks): routine misses followed the stick and its antenna, not the software.
  The stock port lost sync several times, dropping a five-minute record to between 11% and 40%. With a
  300 ms early-frame guard added: 99.91% against Go's 99.85% over six days, and no sync loss.
- **jbonzey** (x86, two V4s, one antenna through a splitter): 99.92% against Go's 99.86% over 72 h, with a
  local retry fix. Their open reports: failed tunes never retried (#19), an off-schedule frame costing
  about 50 (#21), `rxCheckPercent` miscounted at record edges (#22, #23), debug logging costing frames (#24).

**What only this run adds:** a Pi 4, a V4L, the current release unmodified, and a Go decoder that has a
schedule gate (DEC-0229).

### Setup

- **Port:** `v0.23.0` (2026-11-17), the current release as of 2026-12-21, unmodified. Its changelog lists
  no option changes from 0.22.2. If a newer one is out when the comparison starts, use that; then it is fixed for
  the run.
- **librtlsdr for the port:** the thread's advice, Debian trixie, is right for a V4 but not enough for our
  V4L. Trixie ships **2.0.2-2**; only v2.0.3 drives the V4L, and Debian has that in forky and sid only
  (2.0.3-1). So build osmocom v2.0.3 on the Pi at the Dockerfile's pinned commit and point WeeWX's service
  at it with `LD_LIBRARY_PATH=/usr/local/lib`. Installing to `/usr/local` alone is not enough on arm64 if
  the distribution's package is also present (#686). Confirm it in `/proc/<pid>/maps`, and state it in the
  results as a departure from the port's own instructions.
- **Go arm:** our image, the current release.
- **One stick, so the arms take turns** on the same Pi, stick, antenna and position. That removes the
  stick and antenna difference that confounded the first x86 run. Weather and interference still change
  by the day, so each day is scored against prod, the common reference, over the same hours.
- **Both arms:** the same WeeWX version, automatic gain (each side's default; it won DEC-0236's sweep on
  this stick), 60 s records, no uploads, no reports, frame logging to a local file.
- **Prod:** frame logging on for the run and off after it, with `ops/dec0236_logging.py prod-on` and
  `prod-off`. Each is a live-config edit and a restart, on the owner's go; v2.7.0's restart missed two
  one-minute records.

### Schedule

A 24 h burn-in on the Go arm; if its coverage is under 0.90, move the antenna and repeat. Then **eight
scored days, midnight to midnight ET, in the order Go, port, port, Go, port, Go, Go, port.** A script on the
Pi swaps the arms at midnight. The first 30 minutes of each day are not scored, because the port's US
frequency search alone can take 13. The readout runs once, at the end.

### Measures and bars

Frames are paired with prod's by `ops/ab_frames.py` (DEC-0236). It reads our driver's `data:` lines;
`ops/ab_adapt.py port` turns the port's `frame <hex> from channel …` debug lines into the same form, using the log
time. `ops/ab_compare.py` computes every figure below from the four logs (S240, merged before the run).

| Measure | PASS bar for the port |
|---|---|
| **Coverage** (share of prod's frames also decoded): mean of the four neighboring-day differences, port minus Go | ≥ −2.0 percentage points |
| Frames that disagree with prod's bytes | ≤ 1 per 10,000 paired |
| Same payload published twice within 2 s | 0 |
| Crashes or human restarts | 0 |
| Recovery from a lost sync | unaided, within 10 minutes, every time |
| `Processing fell behind` lines (lost sample blocks) | 0 |

- **Inconclusive, not a fail:** the four Go days differ from each other by more than 4 points of coverage.
  DEC-0236's days ranged from 0.859 to 0.962 on this stick in a basement, so a poor antenna spot can hide
  the answer.
- **Reported for both arms, no bar:** sync losses and minutes lost, the worst five minutes, CPU as a share
  of one core, peak memory, and `rxCheckPercent` (no bar because of #22 and #23).
- **Void, run that pair of days again:** an antenna move, a Pi reboot, or a prod outage over an hour. Prod
  record gaps over 90 s are cut from both sides.
- **Known handicap:** #24 says per-frame logging can cost the port frames. If the port misses only the
  coverage bar, repeat one pair of days without it, compare `rxCheckPercent`, and report both.

**A PASS means** the port is a sound receiver on this hardware. It does not move prod to the port, judge
the V4L against the V3, or commit us to co-maintaining; each is a separate decision.

**If the owner declines the prod restarts:** the same eight days, scored on `rxCheckPercent` and record gaps
alone, reported as weaker evidence with no PASS or FAIL.

### Tooling (S240, DEC-0263)

| Tool | Where it runs | What it does |
|---|---|---|
| `ops/pi_arm_swap.py`, `ops/pi-arm-swap.timer` | the Pi, as root | `plan <first scored day>`, then at midnight ET and after every boot it stops the other arm and starts the day's. It records each run, with each receiver's CPU time and peak memory |
| `ops/ab_adapt.py port` | the Mac | the port's log as `data:` lines |
| `ops/ab_compare.py` | the Mac | the readout: both verdicts, the per-day table and the reported figures |

**The port arm's WeeWX must log to a file** in our format (`%(asctime)s %(name)s %(levelname)s %(message)s`, the
`[Logging]` block of `weewx.conf.example`), with `debug_rtld = 1` and the logger `user.rtldavis_receiver` at DEBUG.
Its systemd unit is disabled, so a boot starts nothing before the swap script decides.

**Logging its frames may cost the port frames.** weewx-packages#24 reports 45 to 150 missed packets a day with debug
logging on and about 5 with it off, on a station whose log went to the systemd journal: the port retunes in the
thread that writes the log. The comparison needs the port's frame lines, so it keeps them on, in a local file and
not the journal. On that report's worst figure the cost is under half a point, against a bar of 2.0. The results
post states it. Packet logging costs our own decoder nothing measurable (DEC-0264).

**How the readout reads the bars** (fixed with the code, before any data):

- A day is scored from 00:30 to midnight, and each arm's clock offset against prod is measured per day.
- **Silence** is more than 60 s with no frame from an arm while prod decoded 10 or more. "Recovery within
  10 minutes" means no silence is longer than that. It is counted the same way for Go, the port and the board.
- **Crashes or restarts** are the port's receiver-start and dongle-error lines inside scored time. The midnight swap
  falls in the unscored half hour.
- **Prod gaps** are read from prod's frames, not its archive: more than 90 s with no frame is cut from every arm.
- **Void:** more than an hour of prod silence or of lost board capture in a day, or a Pi reboot, which the swap
  record shows. An antenna move is declared by hand.
- **Worst five minutes** needs 50 or more prod frames in the bin.

## 6. Stage 2: the 433 MHz station

- **The station:** the AcuRite Iris 5-in-1 with display, model 01528, bought by the owner. It sends temperature,
  humidity, wind speed, wind direction and rain at 433 MHz, `rtl_433` decodes it (protocol 40, `Acurite-5n1`) and
  `weewx-sdr` parses that name; the display gives a reference to compare against. All of this is from manuals and source
  code, not from a run. The alternatives, and what users in other regions have, are in
  `docs/STATION-LANDSCAPE-RESEARCH.md`.
- **The V4L needs librtlsdr v2.0.3,** and Raspberry Pi OS (trixie) ships 2.0.2. Build v2.0.3, then `rtl_433` against
  it. Both pins and checksums are in the Dockerfile at the tag `record/s202-v4l-test`.
- **The driver:** `weewx-packages/weewx-sdr` (0.100.0, 2026-10-29) states WeeWX 5.2 or later; the original
  `matthewwall/weewx-sdr` has had no commit since January 2025. Neither has been run here. The fallback is `rtl_433`'s
  MQTT output with the MQTTSubscribe extension.
- **The BME680** is wired to the Pi's header and supplies pressure, which cheap stations usually do not send. Its
  temperature and humidity are recorded as indoor values, so they never compete with the station's own. No WeeWX extension for the
  BME680 was found, so we write a small data service; `weewx-packages/bme280wx` is the nearest model. Mount it off the
  board: the Pi and the chip's own gas heater both warm it.
- **The antenna** is reset for 433 MHz. The port comparison has already run by then (DEC-0262), so it stays there.
- **Neighbors' sensors share the band.** The driver is set to this station's ID, and an ID can change with the
  batteries.

**Done when** the dashboard, opened from another machine on the LAN, shows live and stored readings from this station
with no Davis part in the chain, and the loop file passes `contract/check_contract.py`. The reception bar and the run
length are set when the station is chosen, before the run.

**Not in this stage:** a homemade 433 MHz transmitter for the BME680. It can be done, but it adds parts and soldering and
does not test a real vendor's signal.

## 7. Stage 3: the whole stack on one Pi

This is the long-term goal, and it gets its own design once stage 2 has produced numbers. Fixed now:

- **The Pi is chosen by measurement.** Stages 1 and 2 record peak memory, CPU, temperature and database growth. If the Pi
  400 (4 GB) is short, those numbers say by how much.
- **Web hosting is a separate decision.** Anything reachable from the internet needs its own security design, and the
  rule in §1 stands until that is accepted.
- The dashboard repo owns the dashboard's install and its pass criteria; this repo owns reception, WeeWX and the data
  contract.

## 8. The Zaphod design and #586

**Retired by DEC-0260.** Close #586 with a comment pointing here, and keep the document as a record. A Pi runs Linux
directly, so most of that design (the Windows USB bridge, its firewall rule, the WSL walls) solves problems this box
does not have. If the Pi fails, any small Linux box is the simpler next step.

**Carried over:** no uploads and no production identity; the config is seeded, never copied from prod; latitude and
longitude rounded to one decimal; `BIAS_TEE=0`; the ≥ 90 reception bar; wipe at teardown.

## 9. Owner-only steps, in order

| # | Step | Hands-on, rough |
|---|---|---|
| 1 | Check the spare SSD's health, flash Raspberry Pi OS 64-bit, first boot, network, an ssh key for the agent | 30 min |
| 2 | Place the Pi, the stick and the antenna (§10) | 15 min |
| 3 | Stage 1: run the quick start, timed | 30 min |
| 4 | Port comparison: say go for prod's frame logging on, and later off | 20 min |
| 5 | Stage 2: buy the station (AcuRite 01528); set it up outdoors, wire the BME680, reset the antenna | 1 h |
| 6 | Approve the results post on #514 | 5 min |
| 7 | Heltec board (§11), any time, before the Pi if you like: buy it (902-928 MHz, not the V4-R8), screw or clip on the antenna, plug it into the Pi, or another computer, for flashing, type the Wi-Fi password, put its admin password in a root-only file on the Pi (`/etc/heltec-capture.pass`), then place it on its own charger | 20 min |

Unattended running: at least 4 days for stage 1 and 9 for the port comparison.

## 10. Settled questions

| Question | Answer (owner, 2026-12-23) |
|---|---|
| Which Pi? | The Raspberry Pi 400, 4 GB: a Pi 4-class board with the 40-pin header. It is only a test bed until the stages finish |
| SD card or SSD? | A spare 256 GB SSD, in a USB 3 port (12-30: health passed, uncorrectable-error counter 167). If the counter climbs, a microSD card will do for stages 1 and 2 |
| Where on the network? | The home LAN, on Wi-Fi since 12-30 (it was to be wired), reached by ssh key only. This replaces the earlier "no route to prod" advice; what protects prod is that the Pi holds no production credential |
| Which antenna, and where? | The small dipole already used with this stick, vertical, upstairs by a window facing the station, on a 1 to 3 m extension in the USB 2 port. If stage 1 reads under 90%, move it |
| Who runs the acceptance test? | The owner, as a rehearsal (§4) |
| When does the port comparison run? | Right after stage 1, before stage 2 (owner, 2026-12-25, DEC-0262; it was "after stage 2" on 12-23) |
| Does the Heltec test need another prod restart? | No. Its radio half shares the port comparison's days (DEC-0261) |
| How do the BME680 and 433 MHz fit together? | A bought station sends at 433 MHz; the BME680 is wired to the Pi |

## 11. The Heltec board comparison, pre-registered

Added 2026-12-25 (S238, DEC-0261), before a board was bought or any data existed. **Changed the same day by DEC-0266
(S244), still before any data:** the board is a second way in, not a rival. No pass mark changed. What changed is when
Part A runs, and what each result means.

### The question

[Universal Weather Node](https://github.com/franzenhof/universal-weather-node) (UWN) is open-source firmware that
receives a Davis ISS on a Heltec WiFi LoRa 32 V4, a finished board of about $30 with USB-C, a screen and an antenna
socket. Reading the ISS needs no soldering, PCB or breadboard; four jumper wires are needed only for an optional
pressure sensor.

**Our stack is an RTL-SDR stick plugged into a Pi or another low-cost computer that is always on** (owner, 2026-12-25).
WeeWX and the dashboard need that computer whichever receiver is used. So the board can only replace **the stick**, and it
adds a second powered device and a Wi-Fi link. The test asks whether our stack works behind it, and tells a user what
that trade costs.

1. **Radio:** in the same room, over the same hours, does the board receive as well as a Pi, an RTL-SDR stick and our
   decoder?
2. **WeeWX:** do our loop-JSON and InfluxDB extensions work on stock WeeWX with UWN's driver (`user.uwn`), and does
   its refill after an outage work?
3. **Setup:** on the same Pi, is it less work than the stick?

**Known already, from their code, documents and users (2026-12-25), not from a run of ours:**

- Reception reported by users: 96 to 98% (US, two transmitters, 3.6 h) and 99.8 to 100% (Australia, two transmitters).
- WeeWX gets a loop packet once per measurement cycle, 30 s by default and 10 s at the least. Ours arrive with every
  transmission, 2.8 s apart here.
- `windGust` is the highest sample received. The station's own stored gust is decoded but not sent to WeeWX, and the
  Davis wind-speed correction is not applied.
- The rain bucket defaults to 0.2 mm. A US station needs 0.01 in, or rain reads 21% low.
- Frequency tracking is off by default, and their documents say the transmitter drifts with temperature.

### Setup

- **Board:** Heltec WiFi LoRa 32 V4, the newest V4.3 with the 902-928 MHz SAW filter if it can be chosen, with its supplied
  antenna. The R2 version (ESP32-S3R2), **not the V4-R8**, which the firmware refuses to run on; on 2026-12-25 Heltec's
  main V4 page sold only the R8. No BME280.
- **Firmware:** the newest 4.x release on the day it is installed, then fixed for the run, with its version and
  checksum recorded. Flashed from the Pi, or another computer, with `esptool`, the `-factory` file at address `0x0`; their browser installer
  wants Chrome or Edge. The antenna is always connected before power, on the LoRa socket and not the 2.4 GHz one.
- **Settings:** US band, Davis mode, our transmitter ID, 0.01 in bucket, vane type Pro2. Everything else about the
  radio stays at its default, frequency tracking included, because that is what a new user gets. Uploads, LoRaWAN,
  virtual sensors, MQTT and the update check are off, and an admin password is set. It gets no location.
- **Network:** the home Wi-Fi, reachable from the Pi, never from the internet.
- **Placement:** the same room as the stick's antenna, at least 1 m from it and from the Pi, on its own USB charger.
- **Before scoring:** a 24 h burn-in. If its coverage is under 0.90, move it once and repeat.

### Without waiting for the board: a simulated one

Stock WeeWX 5, `user.uwn` at a pinned version and our two extensions, fed by a stand-in we write from UWN's published
API (`/api/weewx`, `/api/weewx/records`, `/api/weewx/live`). It checks that the loop file meets the contract, that
refilled records are neither missing nor doubled, and that missing fields stay absent. It finds our bugs early; it has
no pass mark here and does not replace Part A.

#### Simulated results, 2026-12-25 (S247). Not Part A: no board, no radio, no Wi-Fi

`tests/test_simulated_board.py` runs it again in about 15 seconds, on a clock it moves itself. WeeWX 5.6.0, 5.5.2 and
5.0.0 on a Mac gave the same result, with driver `user.uwn` 1.0.1 (firmware 4.1.17), a 5-minute interval and the
database in US units. The stand-in is written from UWN's documents and source; the InfluxDB end is a stand-in too.

| Looked at | Seen in the simulation |
|---|---|
| Loop file against the contract | valid for every packet, 10 s cycle, `max_age` 30 s |
| Records after 2 h without WeeWX, 40 min without network, and 2 h of board history before the first start | 74 of 74 in the database once, none doubled |
| The same records in InfluxDB, while it answers | 74 of 74 once, each at its own time, with the right day's rain across midnight |
| Units | right against conversions worked out separately, for a US and a METRICWX database; the loop file stays US |
| Fields the board does not send | absent, never zero: `windGust10`, `rxCheckPercent`. A sensor that goes silent leaves the loop file after 300 s |

**Found, ours:**

- **Fixed in `0.20+ws.5`:** `influx.py` could send a point with no fields, which InfluxDB refuses. It needs unusual
  settings: loop packets uploaded, and only chosen fields. Such a point is now skipped.
- **Fixed in `0.20+ws.5` (#727, DEC-0271):** if InfluxDB did not answer while records were being refilled, each point was
  dropped after three tries. 3 of 23 were lost in a 32 s failure; the database still had them. The uploader now waits
  for InfluxDB, and all arrive. Older versions need `max_tries = 100000` under `[[Influx]]`. Stopping WeeWX while
  points are still waiting loses them from InfluxDB in either version.

**For Part A and the README:**

- With the default 30 s cycle the driver also sends packets that hold only the time. WeeWX then works out its own rain
  rate for that packet, so in rain the loop file switches between two rates. `rainRate = hardware` under
  `[StdWXCalculate] [[Calculations]]` stops it. The 10 s cycle did not show it.
- By reading the firmware, not a run: each record's rain is rounded to 0.01 mm, so a single 0.01 in tip is stored as
  0.25 mm, up to 1.6% low.

**Not shown:** a real board, its timing or its Wi-Fi; a real InfluxDB server; days of running.

### Part A: WeeWX, as soon as a board is in hand

It needs the board and an always-on computer on the same network, no USB radio. The Pi is the first choice, outside
stage 1's scored hours, whose CPU figures it would change. If the Pi is not built yet, another always-on computer, never
inside prod's WeeWX and with that host's owner agreeing first.

Its own WeeWX folder and database: stock WeeWX 5, `user.uwn`, our two extensions, a 5-minute interval, a 10 s
measurement cycle, `record_generation = hardware`. It never touches prod, and does not run during the port comparison,
whose CPU figures it would change. 72 h, then one 2 h stop of WeeWX.

| Check | PASS |
|---|---|
| The loop file, read by `contract/check_contract.py loop --max-age 30` every 5 minutes | valid every time |
| Archive records over the 72 h | none missing |
| After the 2 h stop | every record filled in, none doubled |
| Rain total against prod over the same hours | within 0.01 in, if it rains; else unread |

**Setup, timed like stage 1:** from the first step to the first `Added record` line with real readings, using only UWN's
own documents, with every wrong turn written down. Reported beside stage 1's time, with the price of each receiver, no
bar: whichever is set up second is favored, because the owner has done the other first. If the two ran on different
computers, the times are not compared.

Reported, no bar: which contract fields are absent (`windGust10` and `rxCheckPercent` are expected to be), how far
`windGust` falls below prod's, and how old the live wind is.

**Added 2026-12-25 for the dashboard (ops#576). No pass mark changes.**

- **Where Part A lives (intended, fixed when the Pi is built):** its WeeWX root is `/home/pi/weewx-uwn/` (on another
  computer, `weewx-uwn/` in that user's home), with the
  loop file (`loop-data.txt`, `current.json`) and `archive/weewx.sdb` under it. The InfluxDB extension needs a server:
  InfluxDB 2 in a container on the Pi, port 8086 on loopback, bucket `weewx`.
- **The database stays US,** stock WeeWX's default. The board's packets are METRICWX and WeeWX converts them, so the
  metric path is still used. A 24 h run on a METRICWX database is possible after the port comparison, not promised.
- **Also reported, no bar:** after the 2 h stop, the archive records in the stop window against the archive points in
  the bucket. By the code every refilled record is uploaded with its own time; no run has shown it.
- **A dashboard install may read the loop file and the bucket,** read only, starting after the timed setup ends and
  stopped before the port comparison. weewx posts on ops#576 when Part A starts.

### Part B: the radio, during the port comparison

It runs through the same eight scored days as §5, so prod's frame logging goes on and off once for both and prod needs
**no extra restart**. The stick swaps between Go and the port; the board just keeps running.

- **Capture:** in Davis mode the board keeps its newest 256 KB of packet lines, by estimate a little under an hour.
  They are at `/api/rf/trace` since the firmware of 2026-12-24 (`/api/davis/log` before; the script tries both) and
  need the board's admin password. `ops/heltec_capture.py`, run by `ops/heltec-capture.timer`, saves them every
  15 minutes with the board's uptime and the Pi's clock. The saved files hold neighbors' sensor readings too, so they
  stay on the Pi.
- **Scoring:** `ops/ab_frames.py` pairs those frames with prod's. An adapter keeps only the lines the board accepted
  (`ok`), takes the first 8 of the 10 bytes, which are the bytes our driver logs, turns uptime into
  clock time and drops the overlap between saves (`ops/ab_adapt.py heltec`). It also checks each frame's CRC: if more
  than 1 in 100 accepted frames fail, the firmware's byte order has changed and the readout stops. The adapter, the
  capture script and their tests are merged (S240). The readout runs once, at the end, with §5's
  (`ops/ab_compare.py --board`).

| Measure | PASS bar for the board |
|---|---|
| **Coverage** (share of prod's frames also received), mean over the **four Go days**, board minus Go | ≥ −2.0 percentage points |
| Coverage over all eight days | ≥ 0.90 |
| Frames that disagree with prod's bytes | ≤ 1 per 10,000 paired |
| Restarts, freezes or human help | 0 |
| Recovery from a lost signal | unaided, within 10 minutes, every time |

- **Better, not only as good:** board minus Go is +2.0 points or more.
- **Inconclusive, not a fail:** §5's rule about the Go days applies here too.
- **Void:** lost capture is cut from every arm. A day with more than an hour lost is run again.
- **Reported, no bar:** the worst five minutes; misses and frequency offset against outdoor temperature, which tests
  the drift concern; frames rejected for their last two bytes, which our decoder does not read.

### What the result means

The stick stays the default receiver. Part A decides whether the board is supported; Part B only what we say about its
radio (DEC-0266).

- **Part A passes:** the README lists the board as a second way in, with our extensions as what to add, the firmware and
  driver versions tested, and what it lacks (the list above). It is marked experimental until Part B is read.
- **Part B passes:** "experimental" comes off.
- **Part B fails:** the board stays listed as experimental, with the measured numbers beside it.
- **Part A fails:** the board is not listed until it passes. The fix is ours if the fault is in our extensions,
  otherwise a report to its developer, on the owner's go.
- **In no case** does it move prod, retire our decoder, or judge the board with a better antenna. One board at one site
  against one station is a small sample, and the write-up says so.
