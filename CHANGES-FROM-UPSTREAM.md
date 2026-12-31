# Changes from upstream

**Status:** Source of truth for what this project changed in code it did not write.
**Last updated:** 2026-11-08 (S193) — `rtldavis.py` line counts recounted; rows through 2026-11-03 (DEC-0229)

This project is a Docker distribution of a **modified** Davis/rtldavis receiver stack. It is not
stock upstream, and several of the files it ships are other people's work with our patches on top.
This file records every one of those divergences: what we changed, when, why, and whether it belongs
upstream.

It exists for three reasons:

1. **GPLv3 section 5(a)** requires a modified work to "carry prominent notices stating that you
   modified it, and giving a relevant date." Each patched file now carries that notice in its header;
   this file is the long-form version.
2. **Honesty.** Until S37 the driver logged `driver version is 0.20` — the stock upstream version —
   while carrying a rain filter, a sensor plausibility filter and five bug fixes that do not exist
   upstream. Anyone debugging from our logs (including us, and including anyone we try to help on an
   upstream issue) was being misled. It now logs `0.20+ws.5`.
3. **It is the checklist for shrinking the fork.** Every row below is either something to upstream or
   something to justify keeping. A fork with no inventory only grows.

## Provenance

We build from Vince Skahan's repackage, not from Luc Heijst's repository directly. The chain is
verified from `Dockerfile` (which fetches `weewx-contrib/weewx-rtldavis/src.tgz`, pinned to one commit and checked
against a sha256 since S156, DEC-0214, and installs the uploader from this repo's own root copy
since S165, DEC-0219; the pin is the `ARG` lines in the base stage):

| Component | Chain |
|-----------|-------|
| Go decoder | [bemasher/rtldavis](https://github.com/bemasher/rtldavis) → [lheijst/rtldavis](https://github.com/lheijst/rtldavis) → bundled in `weewx-contrib` `src.tgz` → **patched by us** ([`patch/rtldavis-dupgate.patch`](patch/rtldavis-dupgate.patch), [DEC-0135](docs/DECISIONS.md); [`rtldavis-crcstats.patch`](patch/rtldavis-crcstats.patch), DEC-0216; [`rtldavis-burstgate.patch`](patch/rtldavis-burstgate.patch), DEC-0223; [`rtldavis-timegate.patch`](patch/rtldavis-timegate.patch), DEC-0229; [`rtldavis-devsel.patch`](patch/rtldavis-devsel.patch), DEC-0235) |
| Driver | [matthewwall/weewx-sdr](https://github.com/matthewwall/weewx-sdr) + [weewx-meteostick](https://github.com/matthewwall/weewx-meteostick) → merged by **Luc Heijst** into [weewx-rtldavis](https://github.com/lheijst/weewx-rtldavis) v0.20 → repackaged by **Vince Skahan** ([weewx-contrib/weewx-rtldavis](https://github.com/weewx-contrib/weewx-rtldavis)) → **patched by us** |
| InfluxDB uploader | [matthewwall/weewx-influx](https://github.com/matthewwall/weewx-influx) → [david-lutz/weewx-influx2](https://github.com/david-lutz/weewx-influx2) (InfluxDB 2.x port) → **patched by us** |
| WeatherCloud uploader | [matthewwall/weewx-wcloud](https://github.com/matthewwall/weewx-wcloud) → us (unmodified except an SPDX tag) |
| OgoXe uploader | weewx 5.2 `restx.py` (Tom Keffer) → smeisens/weewx-wundergroundlike → OgoXe developers / Sigi Meisenbichler / Vince Skahan → **patched by us** |
| USB / SDR | [steve-m/librtlsdr](https://github.com/steve-m/librtlsdr), [jpoirier/gortlsdr](https://github.com/jpoirier/gortlsdr) → us (unmodified; from osmocom v2.0.3, commit `797f814`, in place of the v2.0.2+2 copy bundled in `src.tgz`, DEC-0238) |
| Wind EC table | **kobuki** (`calc_wind_speed_ec`), via Luc's driver |

Everything above is GPLv3 or compatible, and every original copyright notice is intact. We are
downstream of a lot of people's unpaid work, and this project would not exist without it.

**We are not a GitHub fork of the driver, deliberately.** This repository is a *distribution* — a
Docker image, a compose file, uploaders, services and ops tooling — that happens to carry a patched
driver. To contribute upstream we fork `lheijst/weewx-rtldavis` separately and send one focused pull
request, rather than asking anyone to swallow our whole divergence.

## Versioning

Patched upstream files carry a [PEP 440 local version](https://peps.python.org/pep-0440/#local-version-identifiers)
suffix: upstream's base version, `+ws`, our revision.

| File | Upstream version | Ours |
|------|------------------|------|
| `rtldavis.py` | `0.20` | `0.20+ws.17` from v2.10.1 (`ws.16` v2.10.0; `ws.15` v2.9.0; `ws.14` v2.8.0; `ws.13` v2.7.0; `ws.12` v2.6.0; `ws.11` v2.5.0; `ws.10` v2.4.0; `ws.9` v2.2.0 and v2.3.0; `ws.8` v2.1.0; `ws.7` v2.0.21; `ws.6` v2.0.18 to v2.0.20; v2.0.13 through v2.0.17 report `0.20+ws.5`) |
| `influx.py` | `0.20` | `0.20+ws.5` (items 10 and 11; `ws.4` item 9; `ws.3` removed item 6, DEC-0242) |

The suffix sorts after the base version and is unambiguous about its parent. `rtldavis.py` also logs
`(fork of lheijst 0.20, patched by WeatheredScientist -- not stock upstream)` at startup, which
doubles as the canary for [DEC-0031](docs/DECISIONS.md) (stock upstream cannot print that line, so if
you see it, the baked driver is the one running).

---

## `rtldavis.py`

Base: `weewx-contrib/weewx-rtldavis` `src.tgz` (Luc Heijst v0.20, plus Skahan's 2025-12-20
`re.compile` deprecation patch). Delta: **+1457 / −176 lines** (1422 → 2703 lines, `wc -l`), recounted
2026-11-08 (S193) at `ec454e7` with the recipe below. The S158 count at `c57a964` was +1316 / −167
(1422 → 2571). The S145 count at `7d06cbf` was +1239 / −167 (1422 → 2494); the 77 added lines between
those two are #402's off-by-one fix with the ws.6 bump and its header entries, and #458's CRC-failure
counters (DEC-0216). Before that, S97 counted +815 / −149 (1422 → 2088).

The baseline is not vendored here — the Dockerfile fetches it at build time, pinned to
`RTLDAVIS_SRC_COMMIT` (DEC-0214) — so recount it rather than trusting this number:

```sh
curl -sL -o /tmp/src.tgz https://github.com/weewx-contrib/weewx-rtldavis/raw/bfa9e3d9e1a9fc198fcf81124b709d63d8c30a1f/src.tgz
tar -C /tmp -zxf /tmp/src.tgz src/weewx-rtldavis/bin/user/rtldavis.py
git diff --numstat --no-index /tmp/src/weewx-rtldavis/bin/user/rtldavis.py rtldavis.py
```

Diff `bin/user/rtldavis.py`, **not** the sibling `rtldavis.py.dist` — the `.dist` is Skahan's
pre-patch copy, so it reports a delta that includes his `re.compile` fix as if it were ours. The
figure this replaces (**+263 / −51**, S37) was already one commit stale when written: it is the
count at `cd49214`, and the S37 commit that recorded it added the fork-identity header itself.

### Bug fixes (these belong upstream)

| # | Change | Date | Why |
|---|--------|------|-----|
| 1 | **Rain-counter wraparound** — `rain_delta_tips()` | 2026-07-04 | Upstream treats *any* negative counter delta as a 127→0 wraparound and adds 128. A corrupt reading that produces a small negative delta (e.g. −64) therefore becomes **+64 tips of phantom rain**. Three confirmed events on this station, one of them a phantom 1.28 in — larger than the world 1-minute rainfall record. Only a large negative delta (near −128) is a real wraparound; anything else is rejected as a glitch and returns NULL. [DEC-0021] |
| 2 | **windDir never populated in one branch** | 2026-07-04 | In `parse_raw`, `wind_dir_vue` / `wind_speed_ec` / the `data['wind_*']` assignments are indented *inside* the `else:` of the direction decode. When the other branch is taken, wind speed and direction are simply never written to the packet. De-indented so both branches populate them. |
| 3 | **`NameError` on unknown channel** | 2026-07-05 | The unknown-station handler logs `raw`, which is not defined in that scope — so the error path meant to report a bad packet crashes instead. Now logs `pkt`. |
| 4 | **`rxCheckPercent` was permanently dead** | 2026-07-05 | `pct_good_all` is only computed `if total_max_count > 0 and self.stats['pct_good_all'] is not None`, but `_init_stats()`/`_reset_stats()` set `pct_good_all = None` every archive period — so the guard can never pass and the driver's own reception metric is never populated. Separately, `self.stats['pct_good']` (a list) was compared against `None` instead of `pct_good[i]`, which is always truthy. |
| 5 | **Per-packet logging at INFO** | 2026-07-05 | `RAW_CHANNEL_PAYLOAD`, `Hop:` and `ChannelIdx:` lines were logged at INFO on every frequency hop, flooding `weewx.log`. Moved behind `debug_rtld` levels. |
| 10 | **Outside temperature decoded UNSIGNED** — `parse_raw`, message type 8 | 2026-07-28 | Davis encodes the 12-bit digital temperature as **two's complement**; upstream divides the raw value by 10 with no sign handling, so every sub-0 °F reading decodes to ~+400 °F. On this station that trips the SensorQC bounds and (since DEC-0054) co-rejects the whole frame, i.e. real winter reads as RF corruption. Upstream also lacks the second no-sensor sentinel `0xFF8` that the sibling weewx-meteostick driver checks; both are fixed here. We use `temp_raw - 0x1000`, **not** meteostick's `-(temp_raw ^ 0xFFF)` — the latter is one's complement and is 0.1 °F warm on every negative reading. [DEC-0055] |

| 12 | **Killed child processes are never reaped** — `ProcManager` | 2026-08-11 | `startup()` and `shutdown()` kill rtldavis by `pidof` + `SIGKILL` and never `wait()`; the engine builds a fresh `ProcManager` on every `WeeWxIOError` retry, so no instance holds a handle to its predecessor's corpse. Every stall-respawn cycle therefore leaks one zombie — three stacked under a single weewxd were forensically captured on 2026-08-11. Spawned children are now registered module-wide and reaped (`poll()`) on shutdown and before each startup. Any user of the stock driver whose RF drops long enough to trip the 150 s stall watchdog accumulates zombies the same way. |
| 14 | **Four public-facing CLI/config bugs** — `default_stanza`, `ProcManager.startup()`, the weewx-version gate, `--action show-packets` | 2026-08-20 | The shipped config template's `cmd =` line carried a literal, unsubstituted `[options]` token; a new user accepting it as-is ships that token into `weewx.conf`, and Go's `flag.Parse()` stops at the first non-flag argument, silently discarding the auto-appended `-tf`/`-tr` and falling back to 868MHz EU instead of 915MHz US. `startup()` split the command line on `cmd.split(' ')`, breaking on a double space or a quoted, space-containing path. The weewx-version gate compared `weewx.__version__ < "3"` as a bare string — lexicographic, not numeric; `"10.0.0" < "3"` is `True` in Python. `--action show-packets` crashed on first use: `get_stderr()`'s expected empty-list queue-timeout yield raised `IndexError`, and `get_stdout()`'s flat list of decoded strings was indexed like `get_stderr()`'s list-of-lists, raising `AttributeError`. |
| 15 | **Three more decode-path bugs** — `transm_to_store` rotation, legacy v12 `freqError`, `pct_good` storage | 2026-08-20 | `transm_to_store` (which transmitter's `freqError` gets stored, meant to rotate every 2 days) was computed once before `genLoopPackets`'s `while` loop and never recomputed inside it — the rotation only ever happened across a process restart. The legacy v12 `freqError` decode (older rtldavis binaries) has no `Transmitter` field to gate storage on, unlike v13 — with more than one active transmitter it silently mixed transmitters' data into the same fields; now refused when `tr_count > 1`. Per-transmitter `pct_good` storage tested `self.sensor_map[k] in data` where `data` had been rebound from the packet dict to a plain string (`'pct_good_%s' % tr`) — substring containment, not the intended equality; harmless with the shipped default `sensor_map` but silently wrong on a plausible user typo or an empty-string value. |
| 19 | **`ProcManager` shutdown and reader hardening** (#219) | 2026-08-19 | `shutdown()` called `get_pid()` without the guard `startup()` has, so when the child had already exited, `pidof` found nothing, the call raised, and `shutdown()` aborted before it reaped the child (a zombie, swallowed by weewx's bare `except`). Also fixed in the same issue: `AsyncReader` busy-spun at EOF, and `get_stderr()` now gives up after 10 s. Complements 12. |
| 20 | **Every battery-low frame was dropped whole** — `DATAPacket.IDENTIFIER` (#220) | 2026-08-19 | The dispatch regex required the low nibble of byte 0 to be `0`–`7`, but bit 3 of that byte is the battery-low flag. A set flag made the nibble `8`–`F`, `IDENTIFIER` failed, and the **whole frame** (wind, temperature, humidity, rain) was discarded, logged only at `debug_rtld=1`. The five `bat_*` fields were assigned but could never be reached. Any station with a weak ISS battery loses its data at exactly the moment the flag is set. |
| 21 | **Four decode-path crashes guarded** (#221) | 2026-08-19 | `calculate_thermistor_temp(0)` raised `ZeroDivisionError` on a shorted-sensor frame; the rain-rate decode divided by a raw `time_between_tips` of 0; `iss_channel = 0` (documented as "not present") raised `ValueError: negative shift count` in `__init__`; a CRC mismatch raised a bare `ValueError` that exits the whole daemon. Each now logs and degrades, like the file's other malformed-input paths. The CRC case is unreachable with the shipped binary, which checksums first. Amended by DEC-0247: the thermistor case now returns no reading, not a 24 C default. |
| 22 | **Channel gating made consistent** (#222) | 2026-08-19 | Wind bytes were decoded from any configured channel, so a station with a separate anemometer transport kit got fabricated wind on every humidity frame; `rain_count` was accepted from any channel, unlike `rain_rate`; and two roles could be given the same channel number. Wind and rain count now gate on their owning channel and duplicate channels are refused. Dormant on a single-ISS station. |
| 23 | **`shutdown()` also kills through its own `Popen` handle** (#233) | 2026-08-21 | The only thing that ended the child was the `pidof` name sweep, so a name mismatch left a live orphan holding the RTL-SDR device. A direct kill via the handle `ProcManager` already holds is now the fallback, alongside the sweep, not a replacement. |
Numbers 1–4, 10, 12, 14, 15 and 19–23 are real defects in upstream that any US Davis user hits
(22 only matters with a separate anemometer kit) — 10 bites any cold-climate user of the stock
driver, and 20 any station whose ISS battery flag sets. They are the intended content of an upstream
contribution (see [Upstreaming](#upstreaming) below).

### Behavior changes (ours; would need discussion upstream)

| # | Change | Date | Why |
|---|--------|------|-----|
| 6 | **SensorQC** — decode-layer plausibility filter | 2026-07-08 | Same failure class as the rain glitch, applied to temperature / humidity / wind / UV / radiation: sensor-spec bounds plus a per-reading delta check, at the single choke point (`_data_to_packet`) so every consumer sees vetted data. Rejected values become NULL and log `rejecting implausible value`. Configurable (`sensor_qc`, `qc_<field>_max_delta`). [DEC-0029] |
| 7 | **Calm-air wind gate** | 2026-07-04 | Raw wind speed ≤ 2 with direction 0 is the 6410 hall-sensor floor, not wind. Record 0 speed and a **null** direction instead of a false "2 mph from due north" that pollutes wind roses. |
| 8 | **freqError stored for US and NZ** | 2026-07-04 | Upstream stores frequency-error statistics only when `frequency == 'EU'`. We store for `EU`, `US` and `NZ` — the data is just as useful on 915 MHz, and this is a 915 MHz station. |
| 9 | Lint / dead code | 2026-07-08 | Dropped unused imports (`timegm`, `fnmatch`, `string`), the dead `_fmt()`, and the unused `parse_readings()`. Bare `except:` → `except Exception:`. [DEC-0027] |
| 11 | **Frame-level co-rejection** — a bounds failure condemns the whole frame | 2026-07-27 | Extends 6, which vetted each field independently — so a frame carrying *positive proof* of corruption could still have its other fields trusted. On 2026-07-27 one CRC-valid frame decoded humidity to 144.9 %RH (out of spec, rejected) and a wind byte to 39 mph from dead calm (in spec, under the delta cap, accepted) — the phantom became the archive interval's gust max and went out to ten external networks (ERR-0004). Every weather field rides the same 8-byte frame, so a **bounds** failure on any one of them now nulls all of them (`FRAME_WEATHER_KEYS`), skips the rain counter *without* resyncing `last_rain_count`, and moves no delta baselines. Link diagnostics (freqError, `pct_good`) deliberately survive: the receiver measures them, so they describe the link, not the frame. (The frame's own battery flags survived too until #18, and supercap/solar power still do.) A **delta** trip never co-rejects — a large step can be genuine weather; an impossible value cannot. Zero fitted parameters, so nothing can drift. Shipped in v2.0.9 (S52). [DEC-0054] |

| 13 | **Stall/drought self-classification** — `STALL DIAGNOSIS` + `DATA DROUGHT` log lines | 2026-08-11 | Seven sessions (S67–S73) could not tell outage classes apart after the fact: a mute child (process/USB fault), a child emitting but decoding nothing (RF-quiet), and genuine reception collapse all looked identical in the logs, and USB resets were fired blind at all three. The driver now counts raw stderr lines and hop-only packets since the last real data packet: the 150 s stall raise is preceded by a `STALL DIAGNOSIS` line (raw count 0 = mute; >0 = emitting), and a paced `DATA DROUGHT` line covers the RF-quiet case, which never trips the stall watchdog because hop packets reset it. Plus a 10-line stderr tail via `drain_stderr()` at every stall. Since DEC-0267 the label comes from the decoder's own `rx_stats` line (item 37), not from the raw count. |
| 17 | **Hot swap of `-gain` / `-ex` via a watched control file** — no weewx or container restart | 2026-08-26 | Both are startup-only CLI flags on the Go binary, so upstream's only way to change them is a full restart; campaign work paid a 600 s settle window and a restart transient per swap. Opt-in via `hotswap_control_file` (unset = off, so stock behavior is unchanged). The driver polls that path about every 10 s at the top of `genLoopPackets`, and on an mtime change respawns the child with the new flags via the `shutdown()`/`startup(cmd, …)` path that already existed. **The control file accepts only bounds-checked `gain` (0–496) and `ex` (0–1000) integers, never a command string** — `cmd` reaches `shlex.split()` → `Popen`, so a raw-command channel would be arbitrary code execution for anything able to write that path. A swap resets the stall-watchdog counters and widens the threshold to 240 s until the first packet, because a respawned child restarts its radio init period (US: 133 s) and the normal 150 s watchdog — whose timer a respawn does *not* reset — would otherwise tear the driver down mid-init. Plus rollback to the last known-good command on a failed startup, an atomic ack file recording the measured respawn gap, and the control file honored at init so a restart cannot silently revert a swapped value. [DEC-0117] |
| 16 | **SensorQC bounds extended to the extra-sensor fields and `rain_rate`** | 2026-08-20 | `temp_1`/`temp_2`/`humid_1`/`humid_2` and `rain_rate` were listed in `FRAME_WEATHER_KEYS` (co-rejected when a frame is corrupt) but absent from `SENSOR_QC_DEFAULTS` — a corrupted reading on any of them could never trigger its own bounds rejection, only ride along on some other field's. Extended to match `temperature`/`humidity`'s bounds (`temp_1`/`temp_2`/`humid_1`/`humid_2` share the identical decode expression as those fields) and `weewx.conf.example`'s existing `StdQC` `rainRate` backstop (0–16 in/h) for `rain_rate`. Dormant on this station (single ISS, no `temp_hum` channel), but a real gap for other users' multi-transmitter or temp/humidity-extension configs. |
| 18 | **Co-rejection widened: the frame's battery flags go with it, and an impossible message type is proof** | 2026-09-28 | Extends 11 on two axes, both from #394's audit of the ISS low-battery flag. **(a)** The battery-low bit is bit 3 of the frame's own byte 0, so a condemned frame's flag is as corrupt as its weather: all 10 archived ISS low-battery flips (2026-08-30 to 09-25) were lone minutes at a freeze or reception-collapse onset, not a battery. `FRAME_BATTERY_KEYS` are now nulled with `FRAME_WEATHER_KEYS`; a clean frame's flag flows untouched. **(b)** A message type no Davis transmitter sends (0x0, 0x1, 0xB, 0xD, 0xF; every type they do send has its own branch, including the undecoded 0x3 and 0xC) is the same positive proof as an out-of-spec value, so it now condemns the frame too. All 8 such frames in the station's 31 days of logs were glitches carrying a 39 to 111 mph wind, one of which slipped under the delta cap as a phantom 11 mph gust. Before this, a delta-rejected corrupt wind also became the delta baseline, costing the next genuine reading. Together, 9 of the 10 flips now drop at the source. Still zero fitted parameters. Supercap/solar power are decoded from the frame too and still survive (recorded, not changed). Shipped in v2.0.17 (S144). [DEC-0203] |
| 24 | **`MAX_PLAUSIBLE_TIPS` 60 → 16** | 2026-07-28 | A 70-day archive pass found the worst real minute at 7 tips and the worst real 3-minute window at exactly 16, with gaps during rain never over 60 s, so a larger delta is physically impossible at the observed gaps. Halves the phantom a corrupt in-bounds counter reading can book (0.30 → 0.16 in). Our evidence, our threshold: another station would need its own pass. [DEC-0056] |
| 25 | **`freqError` rides the next real DATA packet** (Layer B) | 2026-07-04 | Upstream yields each frequency-error channel packet as its own dataless loop packet, which inflated the reception metric to about 150% (~1.66× the publish-line count). The values are cached and merged onto the next real DATA packet instead, so none is published standalone. Related to 8. [DEC-0024] |
| 26 | **A re-sent unchanged payload is counted and suppressed** — `dup_count`, `repeat_count` | 2026-09-03 | Driver side of the Go duplicate-filter patch below. The Go decoder can double-decode one RF burst, and a transmitter can re-send an identical payload one loop period later. Duplicates are counted per archive period (`dup_count`, logged as `duplicate frames this period`), and a re-sent unchanged payload is suppressed and counted in the driver, so neither inflates reception nor books a miss. [DEC-0035, DEC-0135] |
| 27 | **A rain reading after a rejected one is judged against the last accepted count** — `rain_tips_with_anchor()` (#465) | 2026-10-21 | Refines 1. The driver resyncs its rain baseline to every reading, even a rejected one, so a rejected step can never freeze it. The cost was a phantom on recovery: a counter that dipped and came back (115 → 114 → 115) booked the climb back as rain, up to 16 tips (0.16 in) on a clean frame, with nothing logged. A reading is now judged first against the last accepted count, and only then against the resync baseline as before, so everything the old check accepted is still accepted. An exhaustive check over every counter triple: all 241,536 glitch-and-recover cases now book the true tips (the old check got every one wrong), storm jumps are unchanged, and the only cost is an undercount after a counter reset from a count of 18 or less. Credit: the observation came from the weewx-packages continuation of lheijst#22. [DEC-0218] |
| 28 | **`RTLSDR_DEVICE` picks the dongle; a disagreeing `-d` stops the start** — `apply_device()` | 2026-11-12 | Driver side of the Go device-selection patch below. The image's one dongle setting, from the environment, becomes the decoder's `-d`. A `-d` already in `cmd` that names a different dongle is refused rather than resolved silently. Go's `dongle:` lines (which stick it opened, a warning that the choice could change, or why it could not open one) are logged at INFO. Unset means unchanged. [DEC-0235] |
| 29 | **A jump rejected for size is booked in full once the next reading confirms it** — `rain_catch_up_tips()` | 2026-11-25 | Refines 24 and 27. A jump over 16 tips is still rejected. If the next reading continues from it, at least 2 s later (one burst can be decoded twice), the whole step since the last accepted count is booked, provided it is at most 45 tips, the bucket could have tipped that much in the elapsed time (4 s per tip, plus one), and the rejected count was not 0 (an ISS reset lands there and persists). Otherwise exactly as before. An exhaustive check over 1,818,624 triples: no reading accepted or rejected differently, all 241,536 glitch-then-true-count cases still correct, 10,668 of 10,752 real 17-to-45-tip jumps now booked exactly (none before). [DEC-0249] |
| 30 | **Message 9's 10-minute gust is corrected at its own direction** (#668) | 2026-12-15 | Upstream decodes the gust and only logs it. Here it is published as `windGust10` with the Envoy speed correction. The angle is the gust's own, from byte 5's low nibble (16 sectors, raw direction >> 4), because the ISS repeats a gust for up to ten minutes while the vane moves on. [DEC-0224, DEC-0251, DEC-0254] |
| 31 | **`anemometer_type` picks the Pro or the Vue wind handling** | 2026-12-15 | Upstream applies the Pro formulas to every ISS and computes the Vue direction without using it. `vp2` (default) keeps that. `vue` publishes the raw speed and gust (Davis's console applies no correction to a Vue: cup setting OTHER) and the Vue vane direction `raw * 1.40625 + 0.3`. Not checked against a Vue console. [DEC-0255] |
| 32 | **Message 9's gust is nulled when received wind cannot support it** — `GustSupport` (#584) | 2026-12-21 | Extends 6 and 30. The ISS can take a bad reading and repeat it as its 10-minute gust: an adopter saw 58 and then 117 mph held for ten minutes of calm, inside the sensor's bounds. A gust that beats the strongest accepted wind of the last 11 minutes by more than 10 mph or half the gust, whichever is larger, becomes NULL and logs `rejecting implausible value`; the frame's other fields stay. Any doubt passes the gust: under 10 minutes of samples, under 90% of the expected frames, or a hole over 15 s in the window. Replayed on ten days of our own frames (gusts to 22 mph): 0 of 9,689 judged gusts rejected, largest difference 4 mph. A received spike of 44 mph or less from calm passes the step limit and so supports its own gust. `qc_wind_gust_10_margin` (m/s) sets the floor. [DEC-0245] |
| 33 | **A dead sample stream ends the decoder** — `STREAM_LOST_MARK`, `ProcManager.end_child()` | 2026-12-21 | When the dongle's USB stream dies, librtlsdr prints `cb transfer status:` and the Go decoder stays alive and silent, so the driver waited 150 s and logged a stall as RF. The driver now logs the line as an error and ends the decoder, which counts as a decoder exit. Each decoder also gets its own stderr queue, so a line left by the one before a hot swap cannot end the new one. [DEC-0258] |
| 34 | **A sharp rise in wind waits for message 9 and is dropped only if the station's own gust is lower** — `WindHold` (#584) | 2026-12-22 | Extends 32. A damaged packet that passes the CRC can carry a false wind speed, and the step limit misses it below about 45 mph, or at any speed when two arrive in a row. The station's own strongest wind of the last ten minutes cannot be below a wind it sent, so a lower one proves the reading bad. A lone spike the station confirms is published and logged, never dropped (DEC-0259) |
| 35 | **`rxCheckPercent` is cut at the record's own end** — `_asof()` | 2026-12-25 | Refines 4 and the slot count of #317. WeeWX raises the archive event about 15 s after the record it closes, and the counters were read at that event, so a slot missed in those seconds was booked one record early: one record showed a miss it did not have and the next hid one (4 and 4 in 1,298 records here; reported for the Python port as weewx-packages#23). Each packet's arrival time is now kept until a record books it, and the count is cut at the record's `dateTime`. Totals were always right and are unchanged; a minute with no packet still writes no value (DEC-0264). |
| 36 | **Go's `reanchor packet:` line is logged** | 2026-12-25 | Driver side of the sixth decoder patch below (DEC-0265). When the time gate moves the schedule to two off-schedule frames that agree, the driver logs `Go time gate moved the schedule:` with the frame's bytes and offset. Log only; no counter. |
| 37 | **Each missed packet gets a cause, and a silence gets a reason** — `miss_cause()`, `silence_label()` | 2026-12-25 | Driver side of the seventh decoder patch below (DEC-0267, DEC-0269). One INFO line a miss, `Missed a packet: <cause>`: nothing heard, weak, overlap, garbled, another device only, samples lost or not measured. `STALL DIAGNOSIS` and `DATA DROUGHT` now say whether samples kept arriving, were short, or the process was stopped; a stall used to be called "RF class" whenever the decoder had printed anything. Log only: no change to what is accepted or published. |
| 38 | **A restart loses as little as possible** — `FrameLog`, `resume_hint()`, `genStartupRecords()` | 2026-12-27 | DEC-0276, DEC-0277. A restart lost WeeWX's unfinished minute, up to 2.5 minutes of waiting for the station's channel, and any rain in between. The driver now keeps the last ten minutes of raw frames in a file (`frame_log`, on by default). At a start it puts them through its checks at their own times, sends WeeWX the ones it had not archived, and counts rain from the last reading if that is under an hour old. It also tells the decoder where the station is in its hop sequence (`RTLDAVIS_RESUME`, the eighth decoder patch below; a stock decoder ignores it). Rain that another driver recorded since the last frame, for example after going back to an older image for a while, is not counted again (DEC-0278). From v2.10.0. |
| 39 | **The driver loads on WeeWX 5.0.0 again** | 2026-12-27 | WeeWX 5.0.0 has its `schemas` package at the top level, not under `weewx`, so the import that came with the `windGust10` archive column (DEC-0232) failed there. |
| 40 | **The default config fits a US station** — `default_stanza` | 2026-12-28 | `weectl` writes it into a new `weewx.conf`. Upstream's named a Raspberry Pi path, the EU band and a 0.2 mm rain bucket; ours has the image's decoder path, US and 0.01 inch, like `weewx.conf.example`. The driver's built-in values for a setting left out are still upstream's (EU, 0.2 mm), so no existing config changes meaning. From v2.10.1. |
| 41 | **Setting the host's clock is not taken for silence** | 2026-12-30 | The waits for a silent decoder (the stall and drought checks, the 10 s read, the age of the last `rx_stats:` line) run on the monotonic clock. Upstream measures them on the wall clock. A Raspberry Pi has no battery-backed clock: it starts with the time of its last shutdown and jumps forward when a time server answers, which the driver took for a stall and ended itself. A clock set back hid a real stall for as long as the step (DEC-0280). From v2.10.1. |

### Why these filters exist: the corruption mechanism

Items 1 and 6 both exist because **corrupt sensor readings arrive with a valid CRC**. The cause is now
confirmed on this station (S37, [DEC-0035]) and it is a receiver artifact, not weather and not the
transmitter:

**The Go demodulator sometimes decodes a single RF burst twice.** A 2-hour census found **61 frames
that arrived 1.4–10 ms (median 2.0 ms) after a byte-identical frame** — roughly **722 per day**. A Davis
ISS transmits every ~2.8 s and physically cannot transmit twice 2 ms apart, so the receiver
manufactured the second copy. This reproduces the fingerprint LloydR reported in upstream issue
[#15](https://github.com/lheijst/weewx-rtldavis/issues/15) (his gap was 262 µs; ours is ~2 ms — same
class, different SDR timing).

The path from there to a bad reading:

1. The demodulator double-decodes. Observed ~722/day, and that is a **lower bound**.
2. The second decode is a marginal re-detection, and sometimes carries bit errors.
3. A **corrupted** copy is no longer byte-identical, so Go's exact-equality dedup
   (`seen == lastRecMsg`, `main.go` ~L394) does not catch it.
4. It must pass CRC to be emitted. Most fail and are dropped **silently and invisibly** inside the Go
   binary (`protocol.go` ~L218, *"If the checksum fails, bail"*) — which is why the observed count only
   includes copies clean enough to be byte-identical.
5. The ~1-in-65536 that passes CRC by chance reaches the driver as a **valid-looking packet full of
   garbage**. That is the phantom rain, the 25.6 %RH humidity steps, the UV 16.29 under overcast.

So CRC is not a defense, the dedup is not a defense, and a decode-layer plausibility check is the only
one available at this layer. That is the standing justification for both filters. Anyone proposing
"just trust the CRC" should be pointed here.

Run the census yourself: `ops/find_duplicate_frames.py` (needs `debug_rtld >= 1` and the `user` logger
at DEBUG). Note the warning in its docstring — an earlier version of that script reported a confident
**zero** because it read the driver's post-dedup `data:` lines, from which Go had already removed every
duplicate. Do not trust a null from an instrument you have not proven can see a positive.

---

## `rtldavis` (the Go demodulator) — `patch/rtldavis-dupgate.patch`

**A new kind of divergence for this repo: a fork of the Go binary's source, not of a Python file.**
The demodulator is not vendored here — `Dockerfile` fetches `src.tgz` from
`weewx-contrib/weewx-rtldavis` and builds it. The fetch was an unpinned `refs/heads/main` until
S156; it is now pinned to one commit with a sha256 check (DEC-0214). Our change ships
as a tracked patch applied during the build, so the divergence stays one reviewable file.

**What it changes (DEC-0135):** the duplicate-packet filter compared payload bytes with no time
bound, so a payload the transmitter **re-sent one loop period later** was dropped without hopping,
and the pending timer booked the received packet as `packet missed`. Measured live: ~27% of all
transmissions, holding `rxCheckPercent` at ~73% on a ~99% link. The patch gates the drop on
`-dupwindow` (default 500 ms — above the same-burst re-decode cluster at ~2 ms, below the shortest
loop period of 2.5625 s) and logs the survivors as `repeat packet:`.

**Belongs upstream** — it is not station-specific: any Davis station whose transmitter re-sends
unchanged payloads has been mis-reporting reception the same way. **Posted 2026-09-06** as
[lheijst/rtldavis#7](https://github.com/lheijst/rtldavis/pull/7); see `docs/UPSTREAM-THREADS.md`.

**Maintenance note:** because the tarball is unpinned, the patch is also a tripwire. It is applied
with `--batch --forward` and followed by a `grep -c dupwindow` assertion, so a build **fails loud**
rather than silently producing an unpatched binary if upstream's source moves.

**GPLv3 §5(a) notice: added to `main.go` itself** ([#327](https://github.com/WeatheredScientist/weewx-rtldavis/issues/327)).
A new hunk in `patch/rtldavis-dupgate.patch` inserts a `//`-comment block right after the import
block (before `const maxTr = 8`) stating the file was modified, by whom, and on what date, with
pointers to DEC-0135 and the patch file for the actual diff — so the patched binary now states
outright that it carries a modification, matching what `rtldavis.py`'s startup fork-identity line
already does for the driver side. Verified applying cleanly against the live `src.tgz` bundle with
the same `patch -p1 --batch --forward` recipe the Dockerfile uses.

**A second patch, `patch/rtldavis-crcstats.patch` (DEC-0216, #458, 2026-10-18):** counts the frames
the decoder drops on a CRC failure, which upstream discards silently, and reports the counts each
archive period. Measurement only: it changes no decoded output. Applied and asserted like the first.

**A third patch, `patch/rtldavis-burstgate.patch` (DEC-0223, #459, 2026-10-27):** drops a second
decode of one RF burst. A burst whose run of matching preamble offsets crosses a 512-sample block
boundary is decoded from both blocks, and a copy sliced at an edge offset can carry bit errors that
the byte-equality duplicate filter cannot see. The gate keys on each frame's position in the sample
stream: a CRC-valid frame that starts within one packet's airtime (1,344 samples) of the last
accepted frame is dropped without a hop, and two distinct CRC-valid frames inside that window in one
block are both dropped. Its own package (`burstgate/`), applied after crcstats, asserted like the
others. Prior art: [lheijst/rtldavis#2](https://github.com/lheijst/rtldavis/pull/2), a 2 s
wall-clock gate keyed on the frame's transmitter id. Not yet offered upstream (owner's go).

**A fourth patch, `patch/rtldavis-timegate.patch` (DEC-0229, #536, 2026-11-03):** drops a frame that
is off its transmitter's schedule. Upstream hops on any CRC-valid frame from an active ID, so a noise
decode that passes the CRC by chance puts the hop clock on a random phase and loses the station for
2 to 5 minutes. Once synced, a frame more than `-tolerance` ms (default 100; 0 turns it off) from the
nearest slot of its transmitter's schedule is dropped before anything is booked, logged as
`offschedule packet:`, and counted as `offsched=N` in the `crc_stats` line. Init, re-init and
undefined IDs are unchanged. It also resets the `crc_stats` slot label on re-init. Its own package
(`timegate/`), applied after the burst gate, asserted like the others. Not offered upstream.

**A fifth patch, `patch/rtldavis-devsel.patch` (DEC-0235, eaglehunt-ops#440, 2026-11-12): `-d` picks
the dongle.** This is a real upstream bug. `main.go` resolves `-d` (serial, then index) into
`sdrIndex` and then calls `rtlsdr.Open(0)`, so `-d` was silently ignored and the decoder opened
whatever librtlsdr listed first. libusb lists the last device it scanned first, so a second stick
can take the first one's place at a restart. Duplicate factory serials hide behind librtlsdr's own
lookup, which returns the first match.

The patch adds a `devsel/` package with this rule:
- an empty `-d` is an error;
- a serial matching exactly one dongle wins;
- a serial matching several is an error that names them;
- otherwise plain decimal digits in range are an index;
- anything else is an error.

With more than one dongle, an index, or no `-d` (which still opens index 0), logs a warning. Every
start logs `dongle: using <i> of <n>: <maker> <product> SN <serial>`. The patch replaces upstream's
ignored lookup and touches nothing in the demodulator, hop loop or packet path; the test audits
every line. `doctor.select_dongle` implements the same rule, and both run against one case table
(`tests/go/devsel_cases.json`). Applied after the time gate. **Belongs upstream** (owner's go).

**A sixth patch, `patch/rtldavis-reanchor.patch` (DEC-0265, 2026-12-25): the gate follows a schedule
that moved.** The time gate kept its schedule on the host's clock, and only an accepted frame could
move it. When the host's clock moved (2026-12-06, up to 0.9 s in 17 minutes), every real frame was
off the schedule: 51 were dropped in a row and the decoder re-synced twice. The patch reads every
schedule time from `timegate.Now()`, a monotonic clock started at the host's time, and adds one rule:
an off-schedule frame is dropped and remembered, and a second one 1 to 3 whole loop periods after it,
within the tolerance, is accepted, which re-anchors the schedule (`reanchor packet:` in the log). A
lone noise frame is still dropped. The two-frame rule is jbonzey's, from the Python port
([weewx-packages#21](https://github.com/weewx-packages/weewx-rtldavis/issues/21)). Upstream
has no gate, so there is nothing to offer upstream.

**A seventh patch, `patch/rtldavis-missdiag.patch` (DEC-0267 to DEC-0269, 2026-12-25): the decoder
measures why a packet was missed, and the time gate loses a hole.** Two parts:
- **Measurement only.** Its own package (`missdiag/`) keeps the signal power of the last second and
  prints `miss_diag:` after each `packet missed`, `rx_stats:` once a minute and `chan_stats:` once an
  hour. `rx_stats` comes from its own goroutine, so it goes on when the samples stop. The idea is
  jbonzey's, from [weewx-rxprobe](https://github.com/jbonzey/weewx-rxprobe); no code was taken.
- **The gate.** For 100 ms after a real frame, the nearest slot is the one just used, so a noise frame
  there passed and cost 3 to 4 minutes. `timegate.JudgeSince` drops a frame that comes less than half a
  loop period after the last accepted one. `-tolerance 0` turns it off with the rest of the gate.

The gate part has nothing to offer upstream; the measurement could be offered (owner's go).

**An eighth patch, `patch/rtldavis-resume.patch` (DEC-0276, 2026-12-27): a new decoder starts on the
schedule the last one was on.** Upstream's decoder parks on one channel until every transmitter has
come round to it, up to 153 s in the US. A transmitter's last frame gives its channel for hours, so
with `RTLDAVIS_RESUME=<id>:<channel>:<age in ms>` in the environment the decoder skips the wait.
Every active transmitter needs a frame under an hour old. The first frame may be 350 ms off schedule,
and after eight missed slots in a row the decoder parks as before. Applied last. Could be offered
upstream (owner's go).

## `influx.py`

Base: `david-lutz/weewx-influx2` (itself a fork of `matthewwall/weewx-influx` for InfluxDB 2.x).
Delta through item 5: **+33 / −14 lines**; item 6 (2026-08-21) added roughly 64 more and was removed again (DEC-0242), not
re-measured against true upstream here — the number above predates it and is left as historical
rather than guessed at. The image and the `influx-v*` releases (DEC-0219) both install this repo's
root copy as the `influx` extension; the image no longer downloads upstream's.

| # | Change | Date | Why |
|---|--------|------|-----|
| 1 | **`e.read.decode()` → `e.read().decode()`** | 2026-07-04 | Missing parentheses. `handle_exception` raises `AttributeError` on the bound method instead of reporting the HTTP error body — so the code that exists to explain an upload failure fails itself. Real bug, one character class. |
| 2 | **TLS verification on by default** | 2026-07-04 | `post_request` unconditionally used `ssl._create_unverified_context()` for any `https` server_url — certificate verification silently off, upstream's own comment calling it a hack. Now verifies by default; `verify_ssl = false` restores the old behavior for self-signed or internal endpoints. |
| 3 | **CLI `KeyError` when env vars unset** | 2026-07-04 | `os.environ['INFLUX_HOST']` (and `_ORG`, `_TOKEN`) are read at option-parse time, so `--help` crashes with `KeyError` unless all three are exported. Now `os.environ.get()`. Also fixed the `InluxDfB` help-text typos. |
| 4 | **Per-record logging at INFO** | 2026-07-05 | `loginf("Add Bindding Tag = ...")` and `loginf("tags = ...")` fire on every record. Demoted to `logdbg`. |
| 5 | **`distutils.StrictVersion` removed** | 2026-07-04 | `distutils` is gone in Python 3.12+; this image runs 3.14. Replaced with a tuple compare. |
| 6 | ~~NAS-LEASE courtesy yield (opt-in)~~ **removed 2026-11-18** | 2026-08-21 | Added an opt-in `lease_dir` that raised `post_interval` to 1800s while another tenant's NAS-LEASE lease was held (DEC-0099/0104/0111). A no-op once InfluxDB left the NAS (DEC-0141), so `0.20+ws.3` removes it; `lease_dir` is still accepted and ignored with one INFO line, so an existing config keeps starting (DEC-0242). |

| 7 | Type-checker annotations and CLI test-block cleanup | 2026-07-26 | S49, so the mypy gate passes: `# type: ignore[...]` comments on the Python 2/3 import shims, the `__main__` test block's local `queue` renamed to `q` so it no longer shadows the module, and trailing whitespace stripped. No behavior change in the uploader. |
| 8 | License tag | 2026-10-29 | `SPDX-License-Identifier` is `GPL-3.0-only`, not `-or-later` (DEC-0226): upstream's header says GPLv3 and its license file is the plain GPLv3 text. A notice line in the header says so. No code change. |
| 9 | **Loop packets in the same second no longer overwrite each other** | 2026-12-22 | Points are stamped to the whole second, and InfluxDB keeps only the last write of a field at one time in one series. With `binding = loop`, each later packet in a second now goes one nanosecond after the one before it, so a wind reading cleared late (driver item 34, DEC-0259) survives the packet that follows it. Archive points are unchanged. |
| 10 | **A point with no fields is skipped, not sent** | 2026-12-25 | With `obs_to_upload = none` and a list of `inputs`, a packet or record holding none of them became a line with no fields. InfluxDB answers 400, and the uploader tried three times, 5 s apart, while newer data waited. The Heltec board's driver sends such a packet every archive interval (a time and nothing else); a Davis packet carries one sensor, so most of them qualify too. Found by `tests/test_simulated_board.py` (S247). Not released yet. |
| 11 | **An archive record waits while InfluxDB does not answer** | 2026-12-25 | It was dropped after `max_tries` (3 tries, 5 s apart), so a computer that restarted and refilled its records before InfluxDB was ready lost some of them for good. Now "no answer" (no connection, a timeout, or 502, 503 or 504) is tried again until InfluxDB answers or WeeWX stops. A refused point (400, 422) and a 500 are still dropped, because holding a bad point would block the queue, and loop packets keep three tries. One log line when it starts to hold and one when it ends. #727, DEC-0271; tests in `tests/test_influx_hold_archive.py` and `tests/test_simulated_board.py`. Not released yet. |

Items 1, 2, 3 and 5 are unambiguous upstream bugs. Item 2 is a security fix. Item 6 was original functionality and is gone.

---

## `ogoxeUploader.py`

Base: OgoXe uploader v1.0.1 (OgoXe developers / Sigi Meisenbichler / Vince Skahan, derived from
weewx 5.2 `restx.py`).

| # | Change | Date | Why |
|---|--------|------|-----|
| 1 | Misleading debug log | 2026-07-05 | `log.debug` reported `_ambient_dict.get('server_url')`, a key that is never set — the URL is the hardcoded `OGOXE_API_URL` constant — so it always logged `None`. Now logs the URL actually used. |
| 2 | SPDX tag | 2026-07-05 | Added `SPDX-License-Identifier`. |
| 3 | `__init__` calls `StdService.__init__`, not `super().__init__` | 2026-07-04 | Upstream's constructor (`ogoxe/weewx-ogoxe`, checked at `f69b103`) calls `super(OgoxeUploader, self).__init__`, which reaches `StdWunderground.__init__`. Ours calls `weewx.engine.StdService.__init__` directly, so that step never runs. `StdWunderground.__init__` reads `[StdRESTful][[Wunderground]]` and, when it is configured, starts Wunderground archive and RapidFire threads (weewx 5.5.0 `restx.py`); skipping it means this class starts none of its own. The line was already in the file when it entered this repo (first commit `253cbcf`, which captured the production copy), so the date is when it was first recorded, not necessarily when it was made. **Deliberate, reason derived S146 ([#408](https://github.com/WeatheredScientist/weewx-rtldavis/issues/408)):** with `[[Wunderground]]` configured, as it is in this deployment, `StdWunderground.__init__` starts its own Wunderground-PWS and -RF threads and binds the same events. Calling it from this service would run a second set of Wunderground threads next to the real `StdWunderground` service and bind `new_archive_record` twice. This class builds the one `AmbientThread` it needs itself. Read from weewx 5.5.0 `restx.py` and this file, not tested by running the alternative; the original author's own reason is still unrecorded. |
| 4 | Two comments rewritten | 2026-07-05 | The comments above the debug log and above `self.archive_queue` contradicted each other about where `server_url` comes from (`get_site_dict` versus the hardcoded `OGOXE_API_URL`). Both now say the constant. Comments only; no code changed. |
| 5 | License tag | 2026-10-29 | `SPDX-License-Identifier` is `GPL-3.0-only`, not `-or-later` (DEC-0226): the upstream chain ships the plain GPLv3 text and no "or any later version" grant. A notice line in the header says so. No code change. |
| 5 | Trailing whitespace | 2026-09-29 | Removed from two upstream lines (the comment ending `restx.py` in the header and the `log.info` call for the loaded configuration), because the repo's pre-commit hook strips it from any file it touches. No behavior change. |

## `wcloud.py`

Base: `matthewwall/weewx-wcloud`. Two edits, neither changing behavior: an `SPDX-License-Identifier`
line (2026-07-05) and three `# type: ignore[...]` comments on the Python 2/3 import shims
(2026-07-26, S49, so the mypy gate passes). Recorded here because both are technically modifications.
Since 2026-10-29 the SPDX line reads `NOASSERTION` (DEC-0226): upstream ships no license file and no
license wording, so there is no grant to repeat. It changes when the author states one.

---

## Not forks — our own work

These are original to this project (GPLv3, same as the stack they plug into) and are not derived from
an upstream file: `dewpoint_service.py`, `pressure_service.py`, `loop_json_writer.py`, `owm.py`,
`windy.py`, `rest_site.py`, `weewx_monitor.py`, everything in `ops/` and `tests/`, the `Dockerfile`,
`entrypoint.sh` and the compose file. `owm.py` and `windy.py` follow the weewx `RESTThread` pattern
([DEC-0007](docs/DECISIONS.md)) but were written here.

| File | Date | Change |
|------|------|--------|
| `owm.py` | 2026-10-29 | The service and thread boilerplate moved to a shared base, `rest_site.py`; `owm.py` keeps its field map, URL and JSON body. The payload is byte-for-byte unchanged, pinned by `tests/test_owm_post_body.py` (S180a, audit 23). |
| `windy.py` | 2026-10-29 | The same move to `rest_site.py`; `windy.py` keeps its field map and GET URL. The dead `weewx.restx.get_queue` branch is gone (weewx has no such function, so it always fell back to `queue.Queue()`). The payload is byte-for-byte unchanged, pinned by `tests/test_windy_post_body.py` (S180a, audit 23). |

---

## Upstreaming

The goal is for this list to get **shorter**. Standing policy:

- **Fork `lheijst/weewx-rtldavis` separately** for contributions. This repository stays a normal repo
  (a distribution), not a GitHub fork of the driver.
- **One focused pull request per fix**, not one that dumps our whole divergence on a maintainer.
- Start with the rain-counter wraparound (`rtldavis.py` #1). It is the highest-impact defect, it has
  three confirmed events and a unit test behind it, and upstream issue #15 has three users reporting
  the same symptom class since 2022.

| Candidate | Where | Status |
|-----------|-------|--------|
| Rain-counter wraparound | `lheijst/weewx-rtldavis` | **[PR #22](https://github.com/lheijst/weewx-rtldavis/pull/22) OPEN** since 2026-07-13 (S38); the [issue #15 comment](https://github.com/lheijst/weewx-rtldavis/issues/15#issuecomment-4960224128) went up the same day, owner-approved |
| windDir branch bug | `lheijst/weewx-rtldavis` | Not yet offered |
| `NameError` on unknown channel | `lheijst/weewx-rtldavis` | Not yet offered |
| `rxCheckPercent` dead metric | `lheijst/weewx-rtldavis` | Not yet offered |
| Zombie reaping (12, 19, 23) | `lheijst/weewx-rtldavis` | Not yet offered; one PR, the three interact |
| CLI and config bugs (14) and decode-path bugs (15) | `lheijst/weewx-rtldavis` | Not yet offered |
| Battery-low frames dropped (20), decode crashes (21), channel gating (22) | `lheijst/weewx-rtldavis` | Not yet offered; 20 is the highest-impact of the three |
| Outside-temperature sign + `0xFF8` sentinel | `lheijst/weewx-rtldavis` | [PR #23](https://github.com/lheijst/weewx-rtldavis/pull/23) OPEN since 2026-07-28 (S55), the companion to [#22](https://github.com/lheijst/weewx-rtldavis/pull/22); bites every cold-climate user |
| `e.read()` / TLS / `KeyError` fixes | `david-lutz/weewx-influx2` | **[PR #1](https://github.com/david-lutz/weewx-influx2/pull/1) OPEN** since 2026-07-13 (S38) — that repo's first-ever PR, and it has been quiet since 2023 |

Whatever is not upstreamed stays here, with a reason. That is the point of the inventory.
