# A Raspberry Pi 4 reception test bed with the RTL-SDR Blog V4L

**Status:** Proposed. Nothing is built. The owner decided on 2026-12-21 that the V4L goes to a Pi 4 as
a reception test bed. This replaces the premise of `docs/ZAPHOD-DEV-RECEIVER-DESIGN.md` and #586, which
planned the same stick for a Windows PC. The DEC number is assigned at acceptance.
**Date:** 2026-12-21 (S231) · **Applies:** DEC-0011, DEC-0012, DEC-0225, DEC-0227, DEC-0228, DEC-0235,
DEC-0236 (its method), DEC-0238

## 1. What it is for

One box, three jobs, in this order:

1. **The install, as a new user meets it:** P0.8 phase 6's acceptance test and the first arm64 run of our
   image against a live radio.
2. **The Python port test promised in #514.**
3. **A standing dev receiver:** decoder patches, librtlsdr bumps and release candidates run on live RF
   before prod sees them.

**Rules, for as long as it exists:** it never touches prod, uploads nothing, holds no production
credential, and publishes no port. Nothing reads its data. It is not a standby: the outage plan is
`docs/LIFEBOAT-RUNBOOK.md`.

## 2. Two defects to fix first (found writing this)

Both are in the published v2.7.0, and either one stops a V4L on a Pi.

| Defect | Evidence | Effect |
|---|---|---|
| **The arm64 image loads the wrong librtlsdr.** The build puts v2.0.3 in `/usr/local/lib`, and the final stage's `rtl-sdr` apt package adds 2.0.2 under the same library name. amd64 finds ours first, arm64 finds Ubuntu's. | The smoke test's `ldd`, 2026-12-21: amd64 `librtlsdr.so.0 => /usr/local/lib/…`; arm64 `=> /usr/lib/aarch64-linux-gnu/…`, in both the CI build and the v2.7.0 publish run | 2.0.2 does not support the V4L (`docs/RTLSDR-V4-AND-PINNING.md`). A V3 or V4 still works. QUICKSTART's "from v2.5.0 also support the V4L" is true on amd64 only |
| **`host-setup.sh` installs v2.4.0.** Its `RELEASE` line was last changed for v2.4.0, so the copy on the v2.7.0 release page downloads v2.4.0's compose file. | `RELEASE="v2.4.0"` in the v2.7.0 asset; v2.4.0's compose file names the v2.4.0 image | A new user on any platform gets v2.4.0: no V4L, no live JSON feed |

**Fix, its own PR and a patch release:** make the image load only v2.0.3 on both platforms, and have the
smoke test fail unless `ldd` resolves to `/usr/local/lib`; take `RELEASE` to the current version, with a
test that it matches the compose file's tag.

**Likely cause of the first:** the loader reads `/etc/ld.so.conf.d` in name order, and
`aarch64-linux-gnu.conf` sorts before `libc.conf` (which lists `/usr/local/lib`), while
`x86_64-linux-gnu.conf` sorts after it. The `ldd` result is measured; this explanation is inferred.

## 3. The plan

| Phase | What | Done when |
|---|---|---|
| **0. Repo work** (no hardware) | §2's fixes and a patch release; §5's readout adapter and swap script, merged before any data | The arm64 smoke test shows v2.0.3; the release is on Hub |
| **1. Hardware** (owner) | Stick out of its current host; Pi, storage and antenna in place; Raspberry Pi OS 64-bit, trixie based | The Pi boots and is on the network |
| **2. Acceptance test** (§4) | A stock OS plus `docs/QUICKSTART.md`, timed | §4's bars |
| **3. arm64 soak** | The same install at a 60 s archive interval, 24 h to settle, then 72 h | §4's bars; then README and ROADMAP can stop saying "smoke-tested" |
| **4. Port comparison** (§5) | 24 h burn-in, then eight days | One readout, posted on #514, good or bad |
| **5. Standing use** | One named build under test at a time | Until the owner retires it: wipe the storage, return the stick to the inventory |

Phases 2 and 3 do not touch prod. Phase 4 needs two short prod restarts, on the owner's go (§5).

## 4. Phases 2 and 3: the bars

**Acceptance, run as a new user would.** The tester has only `docs/QUICKSTART.md`: no repo, no chat, no
help from us. A tester who has not read the repo is what the ROADMAP asks for; if the owner runs it, the
result is recorded as a rehearsal and the line stays open. Every pause, wrong turn and question is written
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

## 5. Phase 4: the port comparison, pre-registered

### What was promised, and what is already known

On #514 we said: from about early December, the port beside our Go decoder on the same transmitter, the
same antenna if possible, over a few days, reporting `rxCheckPercent`, the log, dropped and doubled frames
and CPU, good or bad; and a decision about co-maintaining only after the test. **It is late, and a short
status reply is owed.**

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
  no option changes from 0.22.2. If a newer one is out when phase 4 starts, use that; then it is fixed for
  the run.
- **librtlsdr for the port:** the thread's advice, Debian trixie, is right for a V4 but not enough for our
  V4L. Trixie ships **2.0.2-2**; only v2.0.3 drives the V4L, and Debian has that in forky and sid only
  (2.0.3-1). So build osmocom v2.0.3 on the Pi at the Dockerfile's pinned commit and point WeeWX's service
  at it with `LD_LIBRARY_PATH=/usr/local/lib`. Installing to `/usr/local` alone is not enough on arm64 if
  the distribution's package is also present (§2). Confirm it in `/proc/<pid>/maps`, and state it in the
  results as a departure from the port's own instructions.
- **Go arm:** our image, the release from phase 0.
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

Frames are paired with prod's by `ops/ab_frames.py` (DEC-0236). It reads our driver's `data:` lines; a
small adapter turns the port's `frame <hex> from channel …` debug lines into the same form, using the log
time, with tests, merged before the run.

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

## 6. The Zaphod design and #586

**Recommendation: retire both when this is accepted.** Close #586 with a comment pointing here, and keep
the document as a record. A Pi runs the image on Linux directly, so most of that design (the Windows USB
bridge, its firewall rule, the WSL walls, the campaign runner) solves problems this box does not have, and
QUICKSTART already tells users Windows is unsupported. It is not worth holding as a fallback: if the Pi
fails, any small Linux box is the simpler next step.

**Carried over:** no uploads and no production identity; the config is seeded, never copied from prod;
latitude and longitude rounded to one decimal; `BIAS_TEE=0`; the ≥ 90 reception bar; no published ports;
wipe at teardown. **No longer needed:** seeding first to switch the uploaders off (DEC-0240 ships them
off), and a unique serial, unless a second stick joins the box.

## 7. Owner-only steps, in order

| # | Step | Hands-on, rough |
|---|---|---|
| 1 | Accept this design; answer §8 | 10 min |
| 2 | Approve the merge and the patch release (phase 0) | 10 min |
| 3 | Take the stick out of its current host | 5 min |
| 4 | Flash Raspberry Pi OS 64-bit, first boot, network, an ssh key for the agent | 20 min |
| 5 | Place the antenna, vertical, with the stick on a 1 to 3 m extension in a USB 2 port | 15 min |
| 6 | The acceptance test, or finding someone to run it | 30 min |
| 7 | Say go for prod's frame logging on, and later off | 5 min each |
| 8 | Approve the results post on #514 | 5 min |

Under two hours in all. By the calendar, phases 3 and 4 are at least 13 days of unattended running.

## 8. Open questions for the owner

1. **Which Pi?** Any Pi 4-class board with 2 GB or more. It is committed for at least two weeks.
2. **SD card or SSD?** Recommended: SSD, because phase 4 writes every frame to a log and a database record
   every minute. An SD card is fine for phases 2 and 3.
3. **Where on the network?** Recommended: a segment with internet and NTP but no route to prod, reachable
   from the maintainer's laptop by ssh.
4. **Which antenna, and where?** Recommended: a 915 MHz vertical above ground level, not the basement
   dipole. It decides whether phase 4 can give a clear answer.
5. **Who runs the acceptance test?** Recommended: someone who has not read the repo.
