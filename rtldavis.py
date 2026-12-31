#!/usr/bin/env python
# coding: utf-8
# SPDX-License-Identifier: GPL-3.0-or-later
#
# This driver is a merge of modified versions of both
# the weewx-sdr driver and the weewx_meteostick driver.
# This program also use a modified version of the rtldavis package.
# See: https://github.com/matthewwall/weewx-sdr
#      https://github.com/matthewwall/weewx-meteostick
#      https://github.com/bemasher/rtldavis
#
# Copyright 2019 Matthew Wall, Luc Heijst
# Thanks to kobuki for the calc_wind_speed_ec logic.
#
# Distributed under the terms of the GNU Public License (GPLv3)
#
# This program is free software: you can redistribute it and/or modify it under
# the terms of the GNU General Public License as published by the Free Software
# Foundation, either version 3 of the License, or any later version.
#
# This program is distributed in the hope that it will be useful, but WITHOUT
# ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS
# FOR A PARTICULAR PURPOSE.
#
# See http://www.gnu.org/licenses/
#
# 27-04-2020 release note:
# This version of rtldavis.py works best with version 0.13 of main.go or higher.
# For EU frequencies the freqError values are stored in the database in
# time slots of two days per transmitter (when activated).
#
#-------
# 20-12-2025 patched by vinceskahan@gmail.com
#   minor edit to re.compile( ) lines due to python3 deprecation warnings
#   see https://groups.google.com/g/weewx-user/c/-KOh89ur7Y8/m/qbIFacJeCQAJ for details
#
#-------
# 2026 patched by WeatheredScientist
#   github.com/WeatheredScientist/weewx-rtldavis
#
#   GPLv3 section 5(a) modification notice. THIS IS A MODIFIED VERSION of Luc
#   Heijst's rtldavis driver v0.20 (as repackaged in weewx-contrib/weewx-rtldavis
#   src.tgz), not the original. It reports itself as DRIVER_VERSION '0.20+ws.10'
#   (the live value of DRIVER_VERSION below) so the difference is visible in the
#   logs. Bugs here are ours, not upstream's.
#
#   Changes, with the date each was recorded in git. Entries dated 2026-07-04
#   include work done earlier (May-June 2026) and first committed on that date.
#
#   2026-07-04  windDir fix: upstream assigns wind_speed/wind_dir only inside one
#               branch of the direction decode; the other branch leaves them unset.
#   2026-07-04  calm-air gate: raw wind speed <= 2 with direction 0 is the 6410
#               hall-sensor floor. Record 0 speed and a NULL direction rather than
#               a false 2 mph out of due north.
#   2026-07-04  freqError values are stored for the US and NZ bands too, not EU only.
#   2026-07-04  rain_delta_tips(): reject implausible rain-counter deltas. Upstream
#               treats ANY negative delta as a 127->0 wraparound and adds 128, which
#               turns a single RF decode glitch into phantom rain. (DEC-0021)
#   2026-07-05  unknown-channel handler logged an undefined name `raw` (NameError).
#   2026-07-05  pct_good_all was gated on a field that _init_stats/_reset_stats set
#               back to None every archive period, so the guard could never pass and
#               the driver's own rxCheckPercent was never populated. pct_good (a
#               list) was also compared against None rather than pct_good[i].
#   2026-07-05  per-packet RAW/Hop logging moved behind debug_rtld levels; it was
#               flooding weewx.log at INFO.
#   2026-07-08  lint: dropped unused imports and the dead _fmt()/parse_readings().
#   2026-07-08  SensorQC: decode-layer plausibility filter for temperature, humidity,
#               wind, UV and radiation -- sensor-spec bounds plus a per-reading delta
#               check. Rejected values become NULL, never a substituted reading.
#               (DEC-0029)
#   2026-07-27  frame-level co-rejection: a bounds failure on ANY field proves the
#               whole 8-byte frame corrupt, so every weather field it carries is
#               nulled and the rain counter is not resynced to it. Motivated by the
#               phantom 39 mph gust whose frame's own humidity decoded to 144.9%.
#               (DEC-0054, ERR-0004)
#   2026-07-28  outside temperature decoded as SIGNED two's complement; upstream
#               decodes the 12-bit field unsigned, so every sub-0 F reading came
#               out ~+400 F and (with DEC-0054) co-rejected the whole frame.
#               Also adopts the 0xFF8 no-sensor sentinel from weewx-meteostick.
#               (DEC-0055)
#   2026-07-28  MAX_PLAUSIBLE_TIPS 60 -> 16 (DEC-0056): evidence pass over the
#               full 70-day archive -- worst real minute 7 tips, worst real
#               3-min window exactly 16, in-service gaps during rain never
#               over 60 s, so a genuine delta > 16 is physically impossible at
#               observed gaps (~4 s/tip ceiling). Halves the residual phantom
#               a corrupt in-bounds counter reading can book (0.30 -> 0.16 in).
#   2026-08-02  post-mortem stderr drain (ERR-0005): the "process is not
#               running" branch formatted a GENERATOR's repr, logging
#               "<generator object ProcManager.get_stderr at 0x...>" instead of
#               the error. Iterating it would not have helped either -- that
#               generator is gated on running(), so once the process is dead it
#               yields nothing. New drain_stderr() reads the queue with no gate.
#               Cost us the root cause during a 105-minute outage. (ws.3 -> ws.4)
#   2026-08-11  child reaping + stall self-classification (ws.4 -> ws.5).
#               ProcManager killed children by pid and never wait()ed, so every
#               respawn cycle left an unreaped zombie (three stacked under one
#               weewxd on 2026-08-11, forensically captured). Spawned children
#               are now registered and reaped on shutdown and before each
#               startup. genLoopPackets also self-classifies every outage at
#               the source: a 'STALL DIAGNOSIS' line at the 150s raise (raw
#               stderr count 0 = child mute -> process/USB class; >0 = child
#               emitting -> RF class) plus a periodic 'DATA DROUGHT' line when
#               hop packets flow but nothing decodes >=300s (RF-quiet class,
#               which never trips the 150s watchdog because hop packets reset
#               it). Ends the effective-vs-ineffective USB-reset ambiguity that
#               consumed S67-S73.
#   2026-08-19  #219: shutdown reap, AsyncReader EOF spin, get_stderr 10 s cap.
#   2026-08-19  #220: every battery-low frame was dropped whole at dispatch.
#   2026-08-19  #221: four divide-by-zero/negative-shift crashes guarded.
#   2026-08-19  #222: wind and rain_count channel gates; duplicate channels refused.
#   2026-08-20  #226: default stanza, cmd split, version gate, show-packets fixes.
#   2026-08-20  #225: freqError rotation, v12 freqError, pct_good storage fixes.
#   2026-08-20  #225: SensorQC bounds extended to temp_1/2, humid_1/2, rain_rate.
#   2026-08-21  #233: shutdown() also kills the child via its own Popen handle.
#   2026-08-26  opt-in -gain/-ex hot swap via a validated control file (DEC-0117).
#   2026-09-03  a re-sent unchanged payload is suppressed and counted (DEC-0135).
#   2026-09-03  rxCheckPercent counts ISS slots, not wall-clock periods (#317).
#   2026-09-28  co-rejection: battery flags, impossible message types (DEC-0203).
#   2026-09-29  #402: first rxCheckPercent after a start or reset was off by one.
#   2026-09-29  #406: ws.5 -> ws.6; the 2026-08-19 to 09-28 entries shipped as ws.5.
#   2026-10-21  #465: a rain reading after a rejected one is judged first against the
#               last ACCEPTED count, so a counter that dips and comes back books 0
#               tips, not the dip. Today's resync stays as the fallback. (DEC-0218)
#   2026-10-22  ws.6 -> ws.7 for the v2.0.21 release.
#   2026-10-27  #459: counts and logs the frames Go's burst gate drops, and reports
#               the largest duplicate gap in samples per period (DEC-0223). Log only.
#   2026-10-28  #481: ws.7 -> ws.8. Message 9's 10-minute gust is stored as wind_gust_10
#               (m/s), mapped to windGust10 (never windGust), bounds-checked and
#               nulled with a condemned frame (DEC-0224).
#   2026-10-31  ws.8 -> ws.9 for the v2.2.0 release: the startup summary line (DEC-0225). The
#               other changes since v2.1.0 are log or QC refactors with no new behavior.
#   2026-11-03  #536: counts and logs the frames Go's time gate drops (DEC-0229). Log only.
#   2026-11-04  ws.9 -> ws.10 for the v2.4.0 release.
#   2026-11-10  `schema`: wview_extended plus a windGust10 column and its daily summary,
#               for the archive a new install of the image creates (DEC-0232). The driver
#               itself does nothing new; the image's starter config points at it.
#   2026-11-12  ops#440: RTLSDR_DEVICE (the environment, e.g. the image's .env) becomes the
#               decoder's -d, a -d in cmd that disagrees stops the start, and Go's `dongle:`
#               lines (which stick it opened, or why not) are logged (DEC-0235).
#   2026-11-18  #579: RTLDAVIS_EXIT_AFTER (default 3, 0 off) consecutive decoder exits raise
#               RtldavisDecoderFatal so weewxd exits and the supervisor recreates the
#               container; stalls are not counted (DEC-0237).
#   2026-11-24  DEC-0247 (no version bump until the next release): the process sweep guards each
#               PID; message 9's gust is published only from the wind channel; a failed
#               thermistor decode is no reading, not 24 C.
#   2026-11-30  #620: message 9's gust takes the Envoy speed correction with pkt[2] as the
#               angle, like message 1's speed (DEC-0251).
#   2026-12-02  ws.10 -> ws.11 for the v2.5.0 release.
#   2026-12-04  DEC-0249 (built S212, landed S218; no version bump until the next release): a counter jump rejected
#               for size is booked in full (up to 45 tips) once the next independent reading
#               continues from it and the elapsed time allows that much rain. No reading is
#               accepted or rejected differently.
#   2026-12-09  ws.11 -> ws.12 for the v2.6.0 release.
#   2026-12-15  anemometer_type = vp2|vue (default vp2, output unchanged): a Vue gets raw speed
#               and gust and the Vue vane formula (DEC-0255).
#   2026-12-15  #668 (no version bump until the next release): message 9's gust is corrected at
#               its own direction (pkt[5]'s low nibble, one of 16 sectors), not at the vane's
#               current one, so a held gust keeps one value (DEC-0254).
#   2026-12-20  ws.12 -> ws.13 for the v2.7.0 release.
#   2026-12-21  #584 (no version bump until the next release): message 9's gust is nulled
#               when the wind received over the last 11 minutes cannot support it (DEC-0245).
#   2026-12-21  DEC-0258: librtlsdr's `cb transfer status:` line ends the decoder at once, so a
#               lost dongle counts as a decoder exit and is logged as USB, not as an RF stall.
#               Each decoder gets its own stderr queue.
#   2026-12-21  ws.13 -> ws.14 for the v2.8.0 release.
#   2026-12-22  #584 (no version bump until the next release): a sharp rise in wind is held
#               for message 9 and dropped only if the station's own gust is lower; a lone
#               spike the station confirms is published and logged (DEC-0259).
#   2026-12-25  DEC-0264 (no version bump until the next release): rxCheckPercent is cut
#               at the record's own end, not at the archive event about 15 s later, so a
#               missed slot is counted in the record it falls in.
#   2026-12-25  DEC-0265: logs Go's `reanchor packet:` line, written when the time gate
#               moves the schedule to two off-schedule frames that agree. Log only.
#   2026-12-25  ws.14 -> ws.15 for the v2.9.0 release.
#   2026-12-25  DEC-0267/0269: names the cause of
#               each missed packet from Go's `miss_diag:` line, and labels a stall or
#               drought from Go's `rx_stats:` line. The ws.5 labels were wrong: a decoder
#               that prints and then goes silent has lost its samples or was stopped; a
#               deaf one prints a hop every 149 s (transmitter IDs 1 to 5, US).
#   2026-12-27  DEC-0276: the last ten minutes of raw
#               frames are kept in a file (frame_log). After a restart the checks and the rain
#               counter start from them, the frames WeeWX had not archived are sent again with
#               their own times, and the decoder is told where the station is in its hop
#               sequence (RTLDAVIS_RESUME) instead of waiting for it.
#   2026-12-27  ws.15 -> ws.16 for the v2.10.0 release. DEC-0278: rain that another driver
#               recorded after the file's last frame is not counted a second time.
#   2026-12-30  DEC-0280: the waits for a silent decoder run on the monotonic clock. A
#               Raspberry Pi sets its clock minutes forward after a boot, which was taken
#               for a stall.
#   2026-12-31  ws.16 -> ws.17 for the v2.10.1 release.
#
#   Full narrative, rationale and upstreaming status: CHANGES-FROM-UPSTREAM.md.
#   Some of these fixes are offered upstream; this fork ships them in the meantime.
#
#-------

"""
Collect data from rtldavis
see: https://github.com/bemasher/rtldavis

Run rtld on a thread and push the output onto a queue.

....

The example below is for this project's Docker image in the US, and matches
weewx.conf.example (see docs/QUICKSTART.md). Where a key is left out, the driver's
own defaults differ from it:

    cmd                    /home/pi/work/bin/rtldavis -tf EU   (upstream's path;
                           the image has /usr/local/bin/rtldavis, so set cmd)
    transceiver_frequency  EU
    rain_bucket_type       1 (0.2 mm)
    debug_rtld             0

The driver adds -tf and -tr to cmd itself, from transceiver_frequency and the
channel keys.

[Rtldavis]
    # This section is for the rtldavis sdr-rtl USB receiver.
    cmd = /usr/local/bin/rtldavis -gain 0 -v -fc 0 -ppm 0

    # Radio frequency to use between USB transceiver and console: US, NZ or EU
    # US uses 915 MHz, NZ uses 921 MHz and EU uses 868.3 MHz.  Default is EU.
    transceiver_frequency = US

    # Used channels: 0=not present, 1-8)
    # The channel of the Vantage Vue ISS or Vantage Pro or Pro2 ISS
    iss_channel = 1
    # The anemometer behind the wind channel: vp2 (default) for a Vantage Pro or Pro2, or an
    # Anemometer Transmitter Kit; vue for a Vantage Vue ISS (raw speed, the Vue vane formula).
    # A Vue's speed and direction differ from vp2's: set this before you trust them.
    anemometer_type = vp2
    # The values below only apply for Vantage Pro or Pro2
    anemometer_channel = 0
    leaf_soil_channel  = 0
    temp_hum_1_channel = 0
    temp_hum_2_channel = 0
    # rain bucket type (0: 0.01 inch, 1: 0.2 mm)
    rain_bucket_type = 0

    # Print debug messages
    # 0=no logging; 1=minimum logging; 2=normal logging; 3=detailed logging
    debug_parse = 0
    debug_rain  = 0
    debug_rtld  = 1    # rtldavis logging: 1=inf; 2=(1)+data+chan; 3=(2)+pkt

    # The pct_good per transmitter can be saved to the database
    # This has only effect with 2 transmitters or more
    save_pct_good_per_transmitter = False

    # Hot-swap of -gain / -ex without restarting weewx or the container.
    # Unset (the default) disables the feature entirely. When set, the driver
    # polls this file about every 10s; on an mtime change it validates the
    # contents, respawns the rtldavis child with the new flags, and writes the
    # outcome to <hotswap_control_file>.ack (override with hotswap_ack_file).
    # The file accepts ONLY these integer keys -- never a command string:
    #     gain = 0..496     tuner gain in tenths of a dB (0 = auto)
    #     ex   = 0..1000    extra loopTime in ms
    # hotswap_control_file = /path/to/rtldavis-hotswap.conf

    # The last ten minutes of raw frames, kept so that a restart loses as little as
    # possible. The default is rtldavis-frames.log in the archive directory (about
    # 30 KB). Leave the value empty to switch it off.
    # frame_log = archive/rtldavis-frames.log

    # The driver to use:
    driver = user.rtldavis

"""
from __future__ import print_function  # Python 2/3 compatiblity
from __future__ import with_statement

from collections import deque
from subprocess import check_output
import contextlib
import signal
import os
import re
import shlex
import subprocess
import math
import threading
import time

# Python 2/3 compatiblity
try:
    import Queue as queue   # python 2
except ImportError:
    import queue            # python 3

import weewx.drivers
import weewx.engine
import weewx.units
try:
    from weewx.schemas import wview_extended
except ImportError:
    from schemas import wview_extended      # WeeWX 5.0.0
from weewx.crc16 import crc16
from weewx.units import obs_group_dict
from weeutil.weeutil import startOfInterval, tobool

# Use new-style weewx logging
import weeutil.logger
import logging
log = logging.getLogger(__name__)

# True while frames from before a restart go through the checks again (DEC-0276): what the
# checks have to say about them was logged when they were heard.
_quiet = False

def logdbg(msg):
    if not _quiet:
        log.debug(msg)

def loginf(msg):
    if not _quiet:
        log.info(msg)

def logerr(msg):
    if not _quiet:
        log.error(msg)

DRIVER_NAME = 'Rtldavis'
# Fork of Luc Heijst's rtldavis v0.20. The '+ws.N' suffix is a PEP 440 local
# version identifier: upstream base 0.20, WeatheredScientist revision N. N goes
# up with every behavior change to this file (README rule 1, #406). Never
# report a bare '0.20' from this file -- it is not stock upstream and must not
# claim to be (see the modification notice above and CHANGES-FROM-UPSTREAM.md).
DRIVER_VERSION = '0.20+ws.17'
DRIVER_UPSTREAM = 'lheijst 0.20'

weewx.units.obs_group_dict['frequency'] = 'group_frequency'
# WeeWX ships windGust10 (accumulator extractor "last") with no unit group. Without
# one, to_US() leaves the m/s value alone and weewx-influx2 names it bare (#481, DEC-0224).
weewx.units.obs_group_dict['windGust10'] = 'group_speed'

# The archive schema the image's starter config names (`[DataBindings]` `schema =
# user.rtldavis.schema`, DEC-0232): WeeWX's wview_extended plus a column for the ISS's own
# 10-minute gust, so the archive keeps the one wind value a corrupted frame cannot move
# (ERR-0012). WeeWX reads it only when it creates the database. An existing archive takes
# the column with `weectl database add-column windGust10`, which adds the same column and
# daily summary.
schema = {
    'table': wview_extended.table + [('windGust10', 'REAL')],
    'day_summaries': wview_extended.day_summaries + [('windGust10', 'scalar')],
}
weewx.units.USUnits['group_frequency'] = 'hertz'
weewx.units.MetricUnits['group_frequency'] = 'hertz'
weewx.units.MetricWXUnits['group_frequency'] = 'hertz'
weewx.units.default_unit_format_dict['hertz'] = '%.0f'
weewx.units.default_unit_label_dict['hertz'] = ' Hz'

def check_weewx_version(version_string, minimum_major=3):
    """A bare string compare (version_string < "3") is lexicographic, not
    numeric -- "10.0.0" < "3" is True in Python, which would reject a
    genuinely newer weewx 10.x (issue #226 item 3)."""
    if int(version_string.split('.')[0]) < minimum_major:
        raise weewx.UnsupportedFeature("weewx %d is required, found %s" %
                                       (minimum_major, version_string))

check_weewx_version(weewx.__version__)

# Rtldavis Usage
#
# For 868MHz the usually supplied 10cm DVB-T antenna stick is well suited. Make
# sure that it is placed on a small metallic ground plane. Avoid near WLAN, DECT
# or other RF stuff that may disturb the SDR stick.
#
# To reduce other disturbances, place a sensor in about 2m distance for the first
# test.
#
# Call with:  /usr/local/bin/rtldavis -tf [transceiver-frequency: US, NZ or EU] -tr [transmitters]
#
# /usr/local/bin is where this project's Docker image puts the decoder. The default
# below keeps upstream's path and EU: it applies only when [Rtldavis] has no cmd (or
# this file is run by hand without --cmd), so set cmd (see weewx.conf.example). The
# band comes from transceiver_frequency, whose default is also EU.
#
DEFAULT_CMD = '/home/pi/work/bin/rtldavis -tf EU'
DEBUG_RAIN = 0
DEBUG_PARSE = 0
DEBUG_RTLD = 0
MPH_TO_MPS = 1609.34 / 3600.0 # meter/mile * hour/second

# --- Rain-counter glitch filter (S18 false-rain fix, DEC-0021; cap 60 -> 16 at S55, DEC-0056) ---
# The Davis rain counter is 7-bit (0..127) and wraps at 128. A genuine 127->0
# wraparound is a large negative delta (near -128); a *small* negative delta is
# a single-bit RF-decode glitch, not a wraparound. The original driver treated
# ANY negative delta as a wraparound and added 128, which turned a glitch into
# phantom rain (the false-rain bug). MAX_PLAUSIBLE_TIPS additionally caps
# implausibly large positive deltas (a high bit flipping on directly).
# Physical basis for 16 (DEC-0056 evidence pass over the full 70-day archive,
# 95,901 minutes, 2026-07-28): the bucket's ~4 s/tip rate ceiling means a
# GENUINE delta can exceed 16 tips only across a reading gap > ~64 s, and the
# worst in-service gap observed during rain here is 60 s (two 1-minute events
# in 70 days; reception during rain never below 50%). Worst-ever real minute:
# 7 tips. Worst-ever real 3-min accumulation: exactly 16 (2026-06-14 storm) --
# which still PASSES, because the check is `delta > max_tips`. Note weewx's
# [StdQC] 0.3 in/min cap (0.6 since DEC-0249) already rejected anything over 30
# tips system-wide, so the band this tightening newly exposes is only 17-30
# tips -- never once occupied in the record. The "safe at any observed gap"
# reading of this was withdrawn (DEC-0248); DEC-0249 below recovers a confirmed
# jump. A false reject logs loudly (weewx_monitor emails on
# the rejection line) and is reconcilable against the co-located WeatherLink
# console -- playbook in DEC-0056. Rejected deltas yield None
# (null-on-rejection, DEC-0006) rather than phantom rain.
MAX_PLAUSIBLE_TIPS = 16
RAIN_WRAPAROUND_THRESHOLD = -100

# --- Confirm-on-reject (DEC-0249; design and model: docs/RAIN-CAP-DESIGN.md section 6) ---
# A jump rejected for size is booked in full when the next reading continues from it.
# 45 tips plus the wettest minute on record (10) is 0.55 in, inside weewx.conf.example's
# [StdQC] 0.6 in. One corrupt reading alone can still book no more than MAX_PLAUSIBLE_TIPS.
MAX_CATCH_UP_TIPS = 45
RAIN_SECONDS_PER_TIP = 4.0      # the bucket's ceiling (DEC-0056)
RAIN_CONFIRM_MIN_GAP_S = 2.0    # one burst can be decoded twice, ms apart (DEC-0035)
# DEC-0264: packets kept per transmitter until an archive record books them.
# One record holds about 21; 256 is 12 minutes with no archive event at all.
RECENT_MAX = 256

def rain_delta_tips(last_count, new_count, max_tips=MAX_PLAUSIBLE_TIPS):
    """Rain tips between two Davis 7-bit rain-counter readings (0..127, wraps at 128).

    WHY THIS FILTER EXISTS (the false-rain bug it fixes):
    ------------------------------------------------------
    Corrupt rain-counter readings DO arrive with a valid CRC. CRC-16 cannot miss
    a SINGLE-bit error (verified: 0 of 64 single-bit flips of a valid 8-byte
    message pass) -- but a MULTI-bit error pattern can be a valid codeword and
    slip through, and upstream issue #15 has the receipts: two frames 262 us
    apart (the ISS transmits every ~2.5 s), differing in 4 bits, BOTH passing
    CRC. The mechanism is CONFIRMED on this station (DEC-0035): the rtldavis Go
    demodulator sometimes decodes one RF burst TWICE, emitting a second frame a
    few ms later. Census: 61 frames arriving 1.4-10 ms (median 2.0 ms) after a
    byte-identical frame, in 2 hours -- ~722/day. The ISS transmits every ~2.8 s
    and cannot transmit twice 2 ms apart, so the receiver made the second copy.
    Most such copies pick up bit errors, fail CRC and are dropped silently inside
    the Go binary (protocol.go ~L218), but ~1 in 65536 passes by chance and
    delivers garbage. Neither dedup catches a CORRUPTED near-duplicate: Go's
    (`seen == lastRecMsg`, main.go) and the driver's own (`pkt_key !=
    self._last_pkt`, in genLoopPackets) are both EXACT-equality, so a corrupted
    copy is not a duplicate and sails past both. DEC-0135 (S116) narrowed the Go
    side to a 500 ms window, which is the double-decode population this filter
    was built for -- the identical payloads arriving one loop period later were
    the transmitter re-sending unchanged data, never a decode artifact, and are
    now forwarded and suppressed one layer up instead of booked as misses.
    So CRC is not a defense here, and a decode-layer plausibility check is the
    only one available at this layer. The ORIGINAL driver treated *any* negative
    counter delta as a 127->0 wraparound and unconditionally added 128 to
    recover the true count. That is correct for a genuine wraparound, but a
    corrupted reading can produce a SMALL negative delta (e.g. -64) -- and
    adding 128 to it manufactured phantom rain. Two confirmed events on this
    station:
        * 2026-05-25 23:22  counter glitch -> +128 tips -> a phantom 1.28"
          (which exceeds the WORLD 1-minute rainfall record of ~1.23")
        * 2026-07-04 03:04  logged "rain_count=-64" -> -64 + 128 = +64 tips
          -> a phantom 0.64", bracketed by zeros; no rain actually fell
          (verified against a co-located Davis WeatherLink Live console).
    Both were pure software artifacts, not weather.

    HOW IT DISTINGUISHES GLITCH FROM RAIN:
        * A GENUINE wraparound is a LARGE negative delta (near -128; every real
          one observed here was exactly -127). Only those get the +128 fix.
        * A small negative delta is a decode glitch -> rejected (None).
        * A delta above max_tips is a high-bit glitch flipping on directly
          (the +128 case) -> rejected (None). max_tips (16 = 0.16", DEC-0056)
          is above any accumulation physically possible between readings
          gapped up to ~64 s (the bucket's ~4 s/tip ceiling), and the worst
          in-service gap observed during rain on this station is 60 s -- while
          sitting far below the characteristic 64/128 glitch magnitudes.
    Rejected deltas return None (weewx treats it as missing, not zero) -- an
    honest gap is always preferable to fabricated rain. A backstop [StdQC] rain
    cap in weewx.conf catches anything that slips past this.

    Pure function (no I/O) so it is unit-testable against the recorded glitch
    signatures -- see tests/test_rain_filter.py. Full write-up: docs/DECISIONS.md
    DEC-0021 and CHANGELOG.md.
    """
    if last_count is None:
        return 0
    delta = new_count - last_count
    if delta < RAIN_WRAPAROUND_THRESHOLD:   # genuine 127->0 wraparound (real ones = -127)
        delta += 128
    if delta < 0 or delta > max_tips:       # small-negative glitch, or implausible spike
        return None
    return delta


def rain_tips_with_anchor(anchor, last_count, new_count, max_tips=MAX_PLAUSIBLE_TIPS):
    """Rain tips for a new reading, judged first against the last ACCEPTED count.

    WHY (#465, DEC-0218): the caller resyncs `last_count` to every reading, even
    a rejected one, so a rejected step can never freeze the baseline (DEC-0029,
    DEC-0103). The cost was a phantom on recovery: a counter that glitches DOWN
    and comes back (115 -> 114 -> 115) had the 114 rejected, then booked the
    climb back to 115 as 1 tip -- up to max_tips (0.16") for a 16-tip dip, on a
    clean frame, with nothing logged.

    `anchor` is the last count whose delta was accepted. When it differs from
    `last_count` (the previous reading was rejected) and the new reading is
    plausible against it, the rejected reading was the glitch: book against the
    anchor. Otherwise fall back to `rain_delta_tips(last_count, new_count)`,
    which is the old behavior exactly -- so every reading the old code accepted
    is still accepted, and no stall is possible.

    Exhaustive over every (anchor, rejected, next) counter triple: every
    glitch-and-recover case books the true tips (the old code got all 241,536
    wrong); real over-cap storm jumps book exactly as before. The one cost: a
    genuine counter RESET (ISS power cycle) from a count of 18 or less, with
    enough rain before the next reading to climb back within max_tips of the old
    count, is undercounted. See tests/test_rain_anchor_465.py.

    Returns (tips, recovered): tips as rain_delta_tips returns them (None =
    rejected), and recovered=True when the anchor path booked them.
    """
    if anchor is not None and anchor != last_count:
        tips = rain_delta_tips(anchor, new_count, max_tips)
        if tips is not None:
            return tips, True
    return rain_delta_tips(last_count, new_count, max_tips), False


def rain_catch_up_tips(anchor, rejected, new_count, elapsed_s, gap_s,
                       max_tips=MAX_CATCH_UP_TIPS):
    """Tips since the anchor when two readings agree the counter moved (DEC-0249).

    Call only for a reading accepted against `rejected`, the rejected reading just
    before it, and not against `anchor`. The counter is cumulative, so real rain is
    still there in the next transmission, and a random corruption almost never is.
    `elapsed_s` is the time since the anchor was accepted, `gap_s` the time since
    `rejected` arrived, both from time.monotonic().

    Returns `(new_count - anchor) mod 128`, or None when any condition fails and the
    caller books what it would have booked without this.
    """
    if gap_s < RAIN_CONFIRM_MIN_GAP_S:
        return None                 # maybe one burst decoded twice: not independent
    if rejected == 0:
        return None                 # an ISS reset lands on 0 and persists, like rain
    total = (new_count - anchor) % 128
    if total > max_tips:
        return None
    if total > elapsed_s / RAIN_SECONDS_PER_TIP + 1:
        return None                 # more rain than the bucket can tip in that time
    return total


_CRC_STATS = re.compile(
    r"crc_stats: crc_fail=(\d+) near=(\d+)(?: offsched=(\d+))? slots=(-|\d+:\d+(?:,\d+:\d+)*)\s*$")


def parse_crc_stats(line):
    """Parse Go's `crc_stats: crc_fail=N near=M offsched=K slots=S:N,...` summary (#458).

    Returns (crc_fail, near, offsched, {slot: n}) or None for any other line. Strict
    on purpose: a malformed or foreign line is ignored, never half-counted, and
    near > crc_fail (impossible from a correct Go) is refused rather than logged.
    `offsched` is the frames the time gate dropped (DEC-0229); a binary without the
    gate omits it, which reads as 0.
    Pure function (no I/O) so it is unit-testable -- tests/test_crc_stats.py.
    """
    m = _CRC_STATS.search(line)
    if m is None:
        return None
    fail, near = int(m.group(1)), int(m.group(2))
    if near > fail:
        return None
    slots = {}
    if m.group(4) != "-":
        for part in m.group(4).split(","):
            slot, n = part.split(":")
            slots[int(slot)] = int(n)
    return fail, near, int(m.group(3) or 0), slots


_BURST_LINE = re.compile(
    r"(duplicate packet|burst copy|burst conflict): [0-9A-F]+ (?:\(\d+\.\d+ s\) )?\(\+(\d+) smp\)\s*$")


def parse_burst_line(line):
    """Parse a Go line that carries a same-burst gap in samples (#459, DEC-0223).

    `burst copy: <hex> (+N smp)` and `burst conflict: <hex> (+N smp)` are frames
    the burst gate dropped; `duplicate packet: <hex> (T s) (+N smp)` is DEC-0135's
    identical copy, whose gap checks the gate's window against real copies.
    Returns ('copy'|'conflict'|'duplicate', N), or None for any other line,
    including a duplicate line from a binary without the gate. Pure function --
    tests/test_burst_gate_counter.py.
    """
    m = _BURST_LINE.search(line)
    if m is None:
        return None
    kind = {"duplicate packet": "duplicate", "burst copy": "copy",
            "burst conflict": "conflict"}[m.group(1)]
    return kind, int(m.group(2))


# Go's `miss_diag:` line, one per missed packet (DEC-0267). Levels are dB, `at` and `len`
# ms, `short` samples; "-" is a value Go could not measure.
_MISS_DIAG = re.compile(
    r"miss_diag: id=(\d+) ch=(\d+) "
    + " ".join(r"%s=(-|-?\d+(?:\.\d+)?)" % _f
               for _f in ("noise", "floor", "usual", "slot", "burst", "at", "len", "short"))
    + r"\s*$")

# Starting values from synthetic packets (docs/MISS-CAUSE-DESIGN.md), not from the air.
MISS_SHORT_SAMPLES = 1344   # one packet, 5 ms; the timing itself wanders by 1 to 2 ms
MISS_NOISE_RISE_DB = 6.0    # noise this far over the channel's usual noise is a signal
MISS_BURST_DB = 4.0         # a burst stands this far over the noise (Go's BurstDB)
MISS_LONG_MS = 7.7          # longer than any packet (a packet measures 5.7 to 6.7 ms)
MISS_STRONG_DB = 3.0        # this far over the transmitter's usual level is not our packet
MISS_FADE_DB = 10.0         # this far under the usual level is a fade
MISS_WEAK_DB = 12.0         # under this over the noise a packet may not decode at any time


def parse_miss_diag(line):
    """Parse Go's `miss_diag:` line into a dict (None for a value it could not measure),
    or return None for any other line. Pure function -- tests/test_miss_cause.py."""
    m = _MISS_DIAG.search(line)
    if m is None:
        return None
    d = {'id': int(m.group(1)), 'ch': int(m.group(2))}
    for i, key in enumerate(("noise", "floor", "usual", "slot", "burst", "at", "len", "short")):
        v = m.group(i + 3)
        d[key] = None if v == "-" else float(v)
    return d


def miss_cause(d):
    """Name the cause of one missed packet from parse_miss_diag's numbers (DEC-0267).

    The order matters: lost samples make every other number unsafe, and a raised noise
    hides any burst under it. "overlap" means something else was on the channel; it
    cannot tell whether our packet was there too.
    """
    if d['short'] is not None and d['short'] >= MISS_SHORT_SAMPLES:
        return "samples lost"
    if (d['noise'] is not None and d['floor'] is not None
            and d['noise'] - d['floor'] >= MISS_NOISE_RISE_DB):
        return "overlap"        # interference longer than half a second (DEC-0269)
    if None in (d['noise'], d['usual'], d['slot'], d['burst'], d['len']):
        return "not measured"
    if d['burst'] - d['noise'] < MISS_BURST_DB:
        return "nothing heard"
    if d['slot'] - d['noise'] < MISS_BURST_DB:
        return "another device only"
    if d['len'] > MISS_LONG_MS or d['burst'] > d['usual'] + MISS_STRONG_DB:
        return "overlap"
    if d['slot'] <= d['usual'] - MISS_FADE_DB or d['slot'] - d['noise'] < MISS_WEAK_DB:
        return "weak"           # the second half: a station always near the limit (DEC-0269)
    return "garbled"


_RX_STATS = re.compile(
    r"rx_stats: samples=(\d+) expected=(\d+) gap_ms=(\d+) late_ms=(-?\d+) clip=(\d+(?:\.\d+)?)%\s*$")

RX_STATS_MAX_AGE_S = 90     # Go prints one every 60 s
RX_LATE_MS = 1000           # its timer ran this late: the process or the host was stopped
RX_FULL_SHARE = 0.95        # under this share of the samples, some are being lost


def parse_rx_stats(line):
    """Parse Go's once-a-minute `rx_stats:` line (DEC-0267) into a dict, or return None."""
    m = _RX_STATS.search(line)
    if m is None:
        return None
    return {'samples': int(m.group(1)), 'expected': int(m.group(2)),
            'gap_ms': int(m.group(3)), 'late_ms': int(m.group(4)), 'clip': float(m.group(5))}


def silence_label(rx, age_s):
    """Say what a silence is, from the last rx_stats line and its age in seconds.

    RX is parse_rx_stats's dict, or None when this decoder has printed none. Go prints the
    line from its own goroutine, so it goes on when the samples stop. Pure function.
    """
    if rx is None:
        return "no rx_stats line from this decoder: stopped, or built without it"
    if age_s > RX_STATS_MAX_AGE_S:
        return "last rx_stats line is %d s old: decoder or host stopped" % age_s
    if rx['late_ms'] >= RX_LATE_MS:
        return "rx_stats ran %.1f s late: decoder or host was stopped" % (rx['late_ms'] / 1000.0)
    if rx['samples'] < RX_FULL_SHARE * rx['expected']:
        return ("%d%% of the samples arrive: dongle or USB"
                % (100 * rx['samples'] // rx['expected']))
    return "samples arrive in full: deaf, no station heard"


def dedup_key(data):
    """The identity of a reading, for deciding whether a packet repeats the last one.

    WHY THIS IS NOT JUST `data` (DEC-0135, S116):
    ---------------------------------------------
    `data` carries curr_cnt0..3 -- the Go binary's CUMULATIVE per-transmitter
    message counters, which advance on every accepted packet. Comparing whole
    dicts therefore always found a difference, so genLoopPackets' duplicate
    guard was unreachable from the day it was written and no test covered it.
    It went unnoticed because the Go demodulator was dropping repeats itself --
    and mis-booking each as `packet missed`, which is what held rxCheckPercent
    at ~73% on a ~99% link. With the Go side time-gated, repeats now reach the
    driver and this guard is what decides.

    The counters are consumed by _update_stats() before this is called, and
    rxCheckPercent is derived from them there, so dropping them here fixes the
    comparison without touching the metric. What remains is the sensor reading,
    which is what "the same packet" means.

    Pure function (no I/O) so it is unit-testable -- see tests/test_dup_time_gate.py.
    """
    return {k: v for k, v in data.items() if not k.startswith('curr_cnt')}


# --- Sensor plausibility filter (S33 bad-packet fix, DEC-0029) ---
# The same failure class as the rain glitch -- multi-bit corruption that passes
# CRC (see rain_delta_tips above and DEC-0033: upstream issue #15 shows two
# frames 262 us apart differing in 4 bits, both CRC-valid; CRC-16 catches every
# single-bit error but a multi-bit pattern can be a valid codeword). It hits the
# other sensor bit-fields too, with characteristic
# high-bit-flip magnitudes: humidity is raw %x10, so bit-7/bit-8 flips inject
# +/-12.8 / +/-25.6 %RH per reading (18 one-minute archive spikes confirmed
# 2026-05-19..07-08, deviations clustering at 25.6/3 and 12.8/2 as predicted
# by 2-3 readings/min averaging); plus a physically impossible UV 16.29 under
# overcast (2026-05-30) and a 201 mph loop-only wind spike (2026-07-05).
# Rain got a decode-layer filter in S18 (rain_delta_tips above); this extends
# the same idea to temperature/humidity/wind/UV/radiation at the same choke
# point (_data_to_packet), so ALL consumers are covered -- every sink reads a
# packet the driver has already vetted, whatever the service order happens to be.
#
# History (do not re-derive): when DEC-0029 was written the loop-JSON feed ran
# in data_services, i.e. BEFORE StdQC/StdConvert/DewpointCacher, and was
# reaching the live dashboard unfiltered -- that was this filter's original
# motivation. Since 2026-07-12 LoopJsonWriter runs at the END of
# process_services, so it now sees StdQC and the derived fields too. The two
# guards are complementary, not redundant: this filter catches decode errors at
# the source for every consumer; the service order is what gives the loop feed
# its derived fields (barometer/dewpoint/heatindex), which this filter cannot.
#
# Two layers (full rationale: docs/DECISIONS.md DEC-0029):
#   1. Davis sensor-spec bounds: a value the sensor cannot physically report
#      is by definition a decode error (site-agnostic, safe for any station).
#   2. Per-reading delta vs the last accepted value (temperature/humidity/
#      wind/UV only): glitch magnitudes sit far above any real change between
#      consecutive readings (~2.5-60 s apart). NO delta for radiation --
#      genuine cloud edges produce +/-900 W/m2 swings within a minute.
# Delta rejections RESYNC the baseline to the rejected value (the rain
# filter's trick): an isolated glitch costs 1-2 nulled readings, a genuine
# step is accepted on the very next reading, and the filter can never
# deadlock on a stale baseline. Bounds rejections do NOT move the baseline
# (an impossible value carries no information). After QC_RESEED_SECONDS
# without a check the baseline expires and the next in-bounds value reseeds
# it (cold start behaves the same way).
# Rejected values become None (honest null, DEC-0006) and log a
# "rejecting implausible" line, the same signature family as the rain filter,
# so rejections stay visible in weewx.log for alerting and forensics.
#
# Units are the driver-internal data-dict units (deg C, %, m/s, UV index,
# W/m2). Deltas are overridable via [Rtldavis] qc_<field>_max_delta, the gust
# check's margin (DEC-0245) via qc_wind_gust_10_margin; the
# whole filter via sensor_qc = false.

QC_RESEED_SECONDS = 300

# data-dict key: (min, max, max_delta or None), driver-internal units
SENSOR_QC_DEFAULTS = {
    'temperature':     (-40.0, 65.0, 4.0),    # spec -40..65 C; real <=~1 C/min, glitch >=7.1 C
    'humidity':        (0.0, 100.0, 10.0),    # glitch >=12.8 %RH/reading, real <=~5 %
    'wind_speed':      (0.0, 89.4, 20.0),     # 6410 spec 0..200 mph (89.4 m/s)
    'wind_gust_10':    (0.0, 89.4, None),     # message 9, same spec; no delta (a 10-min max)
    'uv':              (0.0, 16.0, 8.0),      # spec 0..16; real cloud flicker <=~5.5 observed
    'solar_radiation': (0.0, 1800.0, None),   # spec 0..1800; no delta (cloud edges genuine)
    'rain_rate':       (0.0, 406.4, None),    # matches weewx.conf.example's StdQC backstop
                                                # (0-16 in/h); no delta -- a downpour's onset is genuine
    'temp_1':          (-40.0, 65.0, 4.0),    # same decode/bounds as temperature
    'temp_2':          (-40.0, 65.0, 4.0),
    'humid_1':         (0.0, 100.0, 10.0),    # identical decode expression to humidity
    'humid_2':         (0.0, 100.0, 10.0),
}

# Frame-level co-rejection (DEC-0054): every weather-observation key a single
# iss/anemometer/temp_hum frame can carry. All of them ride the same 8-byte
# CRC-checked frame -- wind in pkt[1]/pkt[2] on EVERY such frame, plus one
# message-type payload in pkt[3..5] -- so when any field fails a BOUNDS check
# (positive proof of corruption: the sensor cannot report that value), none of
# its same-frame siblings can be trusted either. The 2026-07-27 phantom 39 mph
# gust (ERR-0004) rode a frame whose own humidity decoded to 144.9%: humidity
# was rejected, the wind byte sailed through and became the interval's gust
# max on every external network. Link diagnostics (freqError telemetry,
# pct_good) are deliberately NOT in this set -- the receiver measures them,
# so they describe the link, not the frame's contents.
FRAME_WEATHER_KEYS = (
    'temperature', 'humidity', 'wind_speed', 'wind_dir', 'wind_speed_ec',
    'wind_speed_raw', 'wind_gust_10', 'wind_gust_10_raw', 'uv', 'solar_radiation',
    'rain_rate', 'temp_1', 'temp_2', 'humid_1', 'humid_2',
)

# DEC-0203 (#394): the battery-low flag is bit 3 of the condemned frame's own
# byte 0, so it is exactly as corrupt as its weather siblings -- unlike
# pct_good/freqError above, it was decoded from the frame, not measured by
# the receiver. All 10 archived ISS low-battery flips (08-30 -> 09-25) were
# single minutes at a freeze or reception-collapse onset, 9 of them carrying
# a bounds or message-type proof. Nulled with the weather keys on
# co-rejection; a clean frame's flag flows untouched. (supercap_volt and
# solar_power are decoded from the frame too and still survive -- DEC-0203
# records that gap rather than widening this change.)
FRAME_BATTERY_KEYS = (
    'bat_iss', 'bat_anemometer', 'bat_th_1', 'bat_th_2', 'bat_leaf_soil',
)

# DEC-0203: set by parse_raw when the iss/anemometer/temp_hum dispatch meets a
# message type no Davis transmitter sends (0x0, 0x1, 0xB, 0xD, 0xF -- every
# type they do send has its own branch, including the undecoded 0x3 and 0xC).
# A CRC-valid frame carrying one is multi-bit corrupt: the same positive proof
# as an out-of-spec value, so _data_to_packet co-rejects on it. Every prod log
# marvin holds (08-29 -> 09-28) had 8 such frames, each one at a glitch.
# Driver-internal: no sensor_map entry reads it, so it never reaches a packet.
IMPOSSIBLE_MSG_TYPE_KEY = 'msg_type_impossible'

# DEC-0245 (#584): message 9's gust is the ISS's own 10-minute maximum, and the ISS can take
# a bad reading: an adopter's held 58 mph, later 117 mph, for ten minutes of calm. Bounds
# cannot see that, but the wind received over the same minutes can. Units: m/s and seconds.
GUST10_WINDOW_S = 660          # the ISS holds a gust for 10 minutes; one more for the edge
GUST10_COLD_S = 600            # no judgment until the window holds this much
GUST10_MAX_GAP_S = 15          # nor with a longer hole in it: a front can hide in one
GUST10_MIN_COVERAGE = 0.9      # of the frames the transmitter sends
GUST10_MARGIN = 10 * MPH_TO_MPS
GUST10_MARGIN_SHARE = 0.5      # of the gust; the larger margin applies


# DEC-0259 (#584): message 9 is the station's own record of its strongest wind, so a received
# reading above it was damaged on the way here. A sharp rise waits for that proof. Its shape
# alone never drops it: real gusts can be one packet long.
WIND_HOLD_MIN = 8 * MPH_TO_MPS      # slower readings are never held or flagged
WIND_HOLD_SHARE = 0.4               # sharp: the reading before is under this share of it
WIND_HOLD_S = 120                   # then it is published unconfirmed
WIND_GUST_ALIVE_S = 300             # no stored gust for this long: none to wait for
WIND_KEYS = ('wind_speed', 'wind_dir', 'wind_speed_ec', 'wind_speed_raw')


class WindHold(object):
    """Holds a sharp rise in wind until the station's next stored gust (DEC-0259). Pure logic,
    no I/O; the caller supplies a monotonic clock. Every doubt publishes the reading."""

    def __init__(self, period=3.0):
        self.period = period      # seconds between the wind transmitter's frames
        self._heard = None        # time of the last frame that carried wind
        self._last = None         # last published speed
        self._gust = None         # (time, raw speed) of the last stored gust
        self._held = []           # readings waiting: dicts of WIND_KEYS + time, lone
        self._newest = None       # the last reading taken
        self._runs = []           # the last three distinct readings, for the lone-spike flag

    def _missed(self, now):
        return self._heard is None or now - self._heard > 1.2 * self.period

    def heard(self, now):
        """A frame arrived with no new wind reading: a repeat, or one QC rejected."""
        self._heard = now

    def reading(self, data, now):
        """Take one reading that passed QC. Return (held, lone): whether to hold it, and the
        published lone spike this reading completes, or None."""
        speed, missed = data['wind_speed'], self._missed(now)
        self._heard = now
        entry = {k: data.get(k) for k in WIND_KEYS}
        entry.update(time=now, lone=False)
        age = None if self._gust is None else now - self._gust[0]
        held = (not missed and self._sharp(self._last, speed)
                and age is not None and age <= WIND_GUST_ALIVE_S
                and not (age <= WIND_HOLD_S and self._gust[1] >= data['wind_speed_raw']))
        entry['held'] = held
        self._newest = entry
        if held:
            self._held.append(entry)
        else:
            self._last = speed
        return held, self._lone(entry, missed)

    @staticmethod
    def _sharp(before, speed):
        # The epsilon keeps 8 mph itself in, despite float rounding.
        return (before is not None and speed >= WIND_HOLD_MIN - 1e-6
                and before < WIND_HOLD_SHARE * speed)

    def _lone(self, entry, missed):
        if missed:
            self._runs = []
        elif self._runs:
            run = self._runs[-1]
            # The transmitter can send one reading twice: still one spike.
            if len(run) == 1 and all(run[0][k] == entry[k]
                                     for k in ('wind_speed_raw', 'wind_dir')):
                run.append(entry)
                return None
        self._runs = self._runs[-2:] + [[entry]]
        if len(self._runs) < 3:
            return None
        before, spike, after = (run[0]['wind_speed'] for run in self._runs)
        if not (self._sharp(before, spike) and self._sharp(after, spike)):
            return None
        run = self._runs[1]
        if any(e['held'] for e in run):
            run[0]['lone'] = True       # logged if the station confirms it
            return None
        return run[0]

    def stored_gust(self, raw, now):
        """Message 9's gust. Return (confirmed, dropped) readings. Zero means ten calm
        minutes, but also a station that never fills the field in, so it counts only after
        a gust that was not zero."""
        if raw == 0 and self._gust is None:
            return [], []
        self._gust = (now, raw)
        confirmed = [e for e in self._held if e['wind_speed_raw'] <= raw]
        dropped = [e for e in self._held if e['wind_speed_raw'] > raw]
        self._release(confirmed)
        self._held = []
        return confirmed, dropped

    def expired(self, now):
        """Readings that waited too long; the caller publishes them."""
        out = [e for e in self._held if now - e['time'] > WIND_HOLD_S]
        self._held = [e for e in self._held if now - e['time'] <= WIND_HOLD_S]
        self._release(out)
        return out

    def _release(self, entries):
        for e in entries:
            e['held'] = False
        if entries and entries[-1] is self._newest:
            self._last = entries[-1]['wind_speed']


class GustSupport(object):
    """Can received wind support the ISS's 10-minute gust (DEC-0245)? Pure logic; the
    caller supplies a monotonic clock. Every doubt passes the gust: this only ever
    rejects on a window known to be complete."""

    def __init__(self, margin=GUST10_MARGIN, period=3.0):
        self.margin = margin
        self.period = period      # seconds between the wind transmitter's frames
        self._samples = deque()   # (time, accepted wind_speed)
        self._judge_from = None   # no judgment before this time
        self._last_accepted = False

    def note(self, speed, now):
        """Record one received wind_speed after QC; None is a rejected one."""
        self._last_accepted = speed is not None
        if speed is None:
            return
        if not self._samples:
            self._judge_from = now + GUST10_COLD_S
        elif now - self._samples[-1][0] > GUST10_MAX_GAP_S:
            self._judge_from = now + GUST10_WINDOW_S
        self._samples.append((now, speed))
        self._prune(now)

    def note_repeat(self, now):
        """The last reading arrived again, unchanged. The driver drops repeats before QC
        (DEC-0135); in calm air they are a large share of the frames."""
        if self._last_accepted:
            self.note(self._samples[-1][1], now)

    def _prune(self, now):
        # The newest sample stays, however old: it is what shows the gap after it.
        while len(self._samples) > 1 and self._samples[0][0] < now - GUST10_WINDOW_S:
            self._samples.popleft()

    def check(self, gust, now):
        """Return the reject reason, or None to accept."""
        if not self._samples or now < self._judge_from:
            return None
        self._prune(now)
        if now - self._samples[-1][0] > GUST10_MAX_GAP_S:
            return None
        expected = (now - self._samples[0][0]) / self.period + 1
        if len(self._samples) < GUST10_MIN_COVERAGE * expected:
            return None
        strongest = max(speed for _, speed in self._samples)
        # The epsilon keeps a gust exactly at the margin accepted despite float rounding.
        if gust - strongest <= max(self.margin, GUST10_MARGIN_SHARE * gust) + 1e-6:
            return None
        return "%.0f mph, but the strongest wind received in %d min is %.0f mph" % (
            gust / MPH_TO_MPS, GUST10_WINDOW_S // 60, strongest / MPH_TO_MPS)


class SensorQC(object):
    """Plausibility-filter state machine. Pure logic, no I/O -- unit-tested in
    tests/test_sensor_qc.py; the driver owns one instance and logs rejections."""

    def __init__(self, limits=None, reseed_seconds=QC_RESEED_SECONDS, gust_support=None):
        self.limits = dict(SENSOR_QC_DEFAULTS)
        if limits:
            self.limits.update(limits)
        self.reseed_seconds = reseed_seconds
        self.gust_support = gust_support or GustSupport()   # DEC-0245
        self.wind_hold = WindHold()                         # DEC-0259
        self._baseline = {}  # key -> (value, time of last accepted or resynced)

    def check_bounds(self, key, value):
        """Bounds-only test: return the reject reason if value is impossible
        per sensor spec, else None. Reads no state and never moves a
        baseline, so it is safe as a frame-level pre-pass (DEC-0054)."""
        if value is None or key not in self.limits:
            return None
        lo, hi, _max_delta = self.limits[key]
        if value < lo or value > hi:
            return "out of sensor range %g..%g" % (lo, hi)
        return None

    def check(self, key, value, now):
        """Return (value_or_None, reject_reason_or_None)."""
        if value is None or key not in self.limits:
            return value, None
        bounds_reason = self.check_bounds(key, value)
        if bounds_reason is not None:
            # impossible per sensor spec: reject, keep the old baseline
            return None, bounds_reason
        return self.check_delta(key, value, now)

    def check_delta(self, key, value, now):
        """The delta half of check(), for a value already known to be in
        bounds (the driver's pre-pass established that). Returns
        (value_or_None, reject_reason_or_None) and moves the baseline."""
        if value is None or key not in self.limits:
            return value, None
        _lo, _hi, max_delta = self.limits[key]
        if max_delta is not None:
            last = self._baseline.get(key)
            if last is not None and (now - last[1]) <= self.reseed_seconds:
                delta = value - last[0]
                # always resync, even on reject: a genuine step is accepted
                # on the next reading (no stale-baseline deadlock)
                self._baseline[key] = (value, now)
                if abs(delta) > max_delta:
                    return None, "delta %+g from %g exceeds %g" % (
                        delta, last[0], max_delta)
                return value, None
        self._baseline[key] = (value, now)
        return value, None


# --- What a restart loses (DEC-0276; design: docs/RESTART-REFILL-DESIGN.md) ---
FRAME_LOG_NAME = 'rtldavis-frames.log'
FRAME_LOG_KEEP_S = 600      # what a trim keeps; the file is trimmed this often
RESUME_MAX_AGE_S = 3600     # older frames give no hop schedule and no rain baseline
SAME_BOOT_S = 5             # see frame_age

# transmitter ID (0 to 7) -> (time, monotonic time, channel) of its last frame. Module-level
# like _decoder_exits: weewxd builds a fresh driver when it retries after a stall.
_last_frames: dict = {}


class FrameClock(object):
    """The one clock of the frame checks: the time of the frame in hand, or now."""

    def __init__(self):
        self._at = None

    def time(self):
        return time.time() if self._at is None else self._at[0]

    def monotonic(self):
        return time.monotonic() if self._at is None else self._at[1]

    @contextlib.contextmanager
    def at(self, wall, mono):
        self._at = (wall, mono)
        try:
            yield
        finally:
            self._at = None


def frame_age(frame_wall, frame_mono, wall, mono):
    """Seconds since a frame. The monotonic clock is right when the host's clock was set in
    between, but it starts again at a boot. Then the two ages differ by at least the uptime
    at which the frame was heard, and the host's clock is all there is."""
    by_wall, by_mono = wall - frame_wall, mono - frame_mono
    return by_mono if abs(by_wall - by_mono) < SAME_BOOT_S else by_wall


def resume_hint(frames, active, wall, mono):
    """RTLDAVIS_RESUME for a new decoder, "id:channel:age_ms,...", or None unless every active
    transmitter has a frame of known channel less than an hour old."""
    parts = []
    for tr_id in active:
        frame_wall, frame_mono, channel = frames.get(tr_id, (0, 0, None))
        age = frame_age(frame_wall, frame_mono, wall, mono)
        if channel is None or not 0 <= age < RESUME_MAX_AGE_S:
            return None
        parts.append('%d:%d:%d' % (tr_id, channel, age * 1000))
    return ','.join(parts) or None


def frame_log_path(stn_dict, config_dict):
    """Where the frame log goes, or None for none. `frame_log` may be empty (off) or a path,
    taken from WEEWX_ROOT when it is relative."""
    root = config_dict.get('WEEWX_ROOT')
    name = stn_dict.get('frame_log')
    if name is not None:
        name = str(name).strip()
        return os.path.join(root or '', os.path.expanduser(name)) if name else None
    if not root:
        return None
    try:
        archive = config_dict['DatabaseTypes']['SQLite']['SQLITE_ROOT']
    except KeyError:
        archive = 'archive'
    return os.path.join(root, archive, FRAME_LOG_NAME)


class FrameLog(object):
    """The last ten to twenty minutes of raw frames, one line each: time, time since boot,
    channel ("-" if not known) and the eight bytes. Written at every frame, because a killed
    process gets no chance to. The first error is logged and ends it."""

    LINE = re.compile(r'(\d+\.\d{3}) (\d+\.\d{3}) (\d+|-) ([0-9A-F]{16})')

    def __init__(self, path):
        self.path = path
        self._file = None
        self._trimmed = None        # monotonic time of the last trim
        self._recent = []           # (time, line) of what the file holds
        self.frames = []            # what the last run left: (time, monotonic, channel, bytes)
        try:
            os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
            if os.path.exists(path):
                with open(path, errors='replace') as f:
                    self._read(f.read())
            self._rewrite()         # without the torn line a kill may have left
        except OSError as e:
            self._fail(e)

    def _read(self, text):
        for line in text.split('\n')[:-1]:     # a last line with no newline is torn
            m = self.LINE.fullmatch(line)
            if m:
                self._recent.append((float(m.group(1)), line + '\n'))
                self.frames.append((float(m.group(1)), float(m.group(2)),
                                    None if m.group(3) == '-' else int(m.group(3)),
                                    bytes.fromhex(m.group(4))))

    def _fail(self, e):
        logerr("frame_log: cannot write %s (%s); the next restart will lose the minutes "
               "around it" % (self.path, e))
        self.close()
        self.path = None

    def _rewrite(self):
        self.close()
        tmp = self.path + '.tmp'
        with open(tmp, 'w') as f:
            f.writelines(line for _, line in self._recent)
        os.replace(tmp, self.path)
        self._file = open(self.path, 'a')

    def append(self, wall, mono, channel, payload):
        if self._file is None:
            return
        line = '%.3f %.3f %s %s\n' % (wall, mono, '-' if channel is None else channel, payload)
        self._recent.append((wall, line))
        try:
            self._file.write(line)
            self._file.flush()
            if self._trimmed is None:
                self._trimmed = mono        # the frames of the last run stay for one period
            elif mono - self._trimmed >= FRAME_LOG_KEEP_S:
                self._trimmed = mono
                self._recent = [e for e in self._recent if abs(wall - e[0]) <= FRAME_LOG_KEEP_S]
                self._rewrite()
        except OSError as e:
            self._fail(e)

    def close(self):
        if self._file is not None:
            try:
                self._file.close()
            except OSError:
                pass
            self._file = None


def log_qc_reject(key, value, reason):
    """The one reject line both QC passes write (weewx_monitor and the
    owner's greps read it, so the part up to the value is fixed). DEC-0029."""
    logerr("%s: rejecting implausible value %s (%s -- "
           "RF glitch, not weather)" % (key, value, reason))


def loader(config_dict, engine):
    return RtldavisDriver(engine, config_dict)

def confeditor_loader():
    return RtldavisConfigurationEditor()

def dbg_parse(verbosity, msg):
    if DEBUG_PARSE >= verbosity:
        logdbg(msg)

def dbg_rtld(verbosity, msg):
    if DEBUG_RTLD >= verbosity:
        logdbg(msg)

# default temperature for soil moisture and leaf wetness sensors that
# do not have a temperature sensor.
# Also used to normalize raw values for a standard temperature.
DEFAULT_SOIL_TEMP = 24 # C

RAW = 0  # indices of table with raw values
POT = 1  # indices of table with potentials

# Lookup table for soil_moisture_raw values to get a soil_moisture value based
# upon a linear formula.  Correction factor = 0.009
SM_MAP = {RAW: ( 99.2, 140.1, 218.7, 226.9, 266.8, 391.7, 475.6, 538.2, 596.1, 673.7, 720.1),
          POT: (  0.0,   1.0,   9.0,  10.0,  15.0,  35.0,  55.0,  75.0, 100.0, 150.0, 200.0)}

# Lookup table for leaf_wetness_raw values to get a leaf_wetness value based
# upon a linear formula.  Correction factor = 0.0
LW_MAP = {RAW: (857.0, 864.0, 895.0, 911.0, 940.0, 952.0, 991.0, 1013.0),
          POT: ( 15.0,  14.0,   5.0,   4.0,   3.0,   2.0,   1.0,    0.0)}


def calculate_thermistor_temp(temp_raw):
    """ Decode the raw thermistor temperature, then calculate the actual
    thermistor temperature and the leaf_soil potential, using Davis' formulas.
    see: https://github.com/cmatteri/CC1101-Weather-Receiver/wiki/Soil-Moisture-Station-Protocol
    :param temp_raw: raw value from sensor for leaf wetness and soil moisture
    """

    # Convert temp_raw to a resistance (R) in kiloOhms
    a = 18.81099
    b = 0.0009988027

    # Steinhart-Hart parameters
    s1 = 0.002783573
    s2 = 0.0002509406
    try:
        # temp_raw=0 (a real, in-range decode of a shorted/absent sensor,
        # not one of the driver's own sentinel values) divides by zero here
        # -- moved inside the try, alongside math.log()'s ValueError, so
        # both degrade the same way instead of one of them crashing the
        # driver (issue #221).
        r = a / (1.0 / temp_raw - b) / 1000 # k ohms
        thermistor_temp = 1 / (s1 + s2 * math.log(r)) - 273
        dbg_parse(3, 'r (k ohm) %s temp_raw %s thermistor_temp %s' %
                  (r, temp_raw, thermistor_temp))
        return thermistor_temp
    except (ValueError, ZeroDivisionError) as e:
        logerr('thermistor_temp failed for temp_raw %s: %s' % (temp_raw, e))
    # None, not DEFAULT_SOIL_TEMP (DEC-0247, amends #221): a published temperature
    # is never a made-up one. Callers skip the reading.
    return None


def lookup_potential(sensor_name, norm_fact, sensor_raw, sensor_temp, lookup):
    """Look up potential based upon a normalized raw value (i.e. temp corrected
    for DEFAULT_SOIL_TEMP) and a linear function between two points in the
    lookup table.
    :param lookup: a table with both sensor_raw_norm values and corresponding
                   potential values. the table is composed for a specific
                   norm-factor.
    :param sensor_temp: sensor temp in C
    :param sensor_raw: sensor raw potential value
    :param norm_fact: temp correction factor for normalizing sensor-raw values
    :param sensor_name: string used in debug messages
    """

    # normalize raw value for standard temperature (DEFAULT_SOIL_TEMP)
    sensor_raw_norm = sensor_raw * (1 + norm_fact * (sensor_temp - DEFAULT_SOIL_TEMP))

    numcols = len(lookup[RAW])
    if sensor_raw_norm >= lookup[RAW][numcols - 1]:
        potential = lookup[POT][numcols - 1] # preset potential to last value
        dbg_parse(2, "%s: temp=%s fact=%s raw=%s norm=%s potential=%s >= RAW=%s" %
                  (sensor_name, sensor_temp, norm_fact, sensor_raw,
                   sensor_raw_norm, potential, lookup[RAW][numcols - 1]))
    else:
        potential = lookup[POT][0] # preset potential to first value
        # lookup sensor_raw_norm value in table
        for x in range(0, numcols):
            if sensor_raw_norm < lookup[RAW][x]:
                if x == 0:
                    # 'pre zero' phase; potential = first value
                    dbg_parse(2, "%s: temp=%s fact=%s raw=%s norm=%s potential=%s < RAW=%s" %
                              (sensor_name, sensor_temp, norm_fact, sensor_raw,
                               sensor_raw_norm, potential, lookup[RAW][0]))
                    break
                else:
                    # determine the potential value
                    potential_per_raw = (lookup[POT][x] - lookup[POT][x - 1]) / (lookup[RAW][x] - lookup[RAW][x - 1])
                    potential_offset = (sensor_raw_norm - lookup[RAW][x - 1]) * potential_per_raw
                    potential = lookup[POT][x - 1] + potential_offset
                    dbg_parse(2, "%s: temp=%s fact=%s raw=%s norm=%s potential=%s RAW=%s to %s POT=%s to %s " %
                              (sensor_name, sensor_temp, norm_fact, sensor_raw,
                               sensor_raw_norm, potential,
                               lookup[RAW][x - 1], lookup[RAW][x],
                               lookup[POT][x - 1], lookup[POT][x]))
                    break
    return potential

# DEC-0255: the anemometer behind the wind channel. A Vue takes no speed correction (Davis's
# console applies none: wind cup setting OTHER) and its vane has no dead band.
ANEMOMETER_TYPES = ('vp2', 'vue')

# Normalize and interpolate raw wind values at raw angles
def calc_wind_speed_ec(raw_mph, raw_angle):

    # some sanitization: no corrections needed under 3 and no values exist
    # above 150 mph
    if raw_mph < 3 or raw_mph > 150:
        return raw_mph

    # Error correction values for
    #  [ 1..29 by 1, 30..150 by 5 raw mph ]
    #   x
    #  [ 1, 4, 8..124 by 4, 127, 128 raw degrees ]
    #
    # Extracted from a Davis Weather Envoy using a DIY transmitter to
    # transmit raw values and logging LOOP packets.
    # first row: raw angles;
    # first column: raw speed;
    # cells: values provided in response to raw data by the Envoy;
    # [0][0] is filler
    windtab = [
        [0, 1, 4, 8, 12, 16, 20, 24, 28, 32, 36, 40, 44, 48, 52, 56, 60, 64, 68, 72, 76, 80, 84, 88, 92, 96, 100, 104, 108, 112, 116, 120, 124, 127, 128],
        [1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        [2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        [3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 0, 0, 0],
        [4, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 0, 0, 0],
        [5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 0, 0],
        [6, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 1, 1, 1, 1, 1, 0, 0],
        [7, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 1, 0, 0],
        [8, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 1, 0, 0],
        [9, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 1, 0, 0],
        [10, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 2, 1, 0, 0],
        [11, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 2, 1, 0, 0],
        [12, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 2, 1, 0, 0],
        [13, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 3, 3, 1, 0, 0],
        [14, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 3, 3, 1, 0, 0],
        [15, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 3, 3, 1, 0, 0],
        [16, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 3, 3, 1, 0, 0],
        [17, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 3, 3, 1, 0, 0],
        [18, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 3, 3, 1, 0, 0],
        [19, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 3, 4, 4, 1, 0, 0],
        [20, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 1, 1, 1, 1, 1, 1, 1, 1, 3, 4, 4, 2, 0, 0],
        [21, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 2, 1, 1, 1, 1, 1, 1, 1, 1, 3, 4, 4, 2, 0, 0],
        [22, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 1, 1, 1, 1, 1, 1, 1, 3, 4, 4, 2, 0, 0],
        [23, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 1, 1, 1, 1, 1, 1, 1, 3, 4, 4, 2, 0, 0],
        [24, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 1, 1, 1, 1, 1, 1, 2, 3, 4, 4, 2, 0, 0],
        [25, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 2, 1, 1, 1, 1, 1, 2, 3, 4, 4, 2, 0, 0],
        [26, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 2, 1, 1, 1, 1, 1, 2, 3, 5, 4, 2, 0, 0],
        [27, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 2, 1, 1, 1, 1, 1, 2, 3, 5, 5, 2, 0, 0],
        [28, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 2, 1, 1, 1, 1, 1, 2, 3, 5, 5, 2, 0, 0],
        [29, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 2, 2, 1, 1, 1, 1, 2, 3, 5, 5, 2, 0, 0],
        [30, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 2, 2, 1, 1, 1, 1, 2, 3, 5, 5, 2, 0, 0],
        [35, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 2, 2, 2, 1, 1, 1, 1, 2, 4, 6, 5, 2, 0, -1],
        [40, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 2, 2, 2, 1, 1, 1, 1, 2, 4, 6, 6, 2, 0, -1],
        [45, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 2, 2, 1, 1, 1, 1, 2, 4, 7, 6, 2, -1, -1],
        [50, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 2, 1, 1, 1, 1, 1, 2, 5, 7, 7, 2, -1, -2],
        [55, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 2, 1, 1, 1, 1, 1, 2, 5, 8, 7, 2, -1, -2],
        [60, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 2, 1, 1, 1, 1, 1, 2, 5, 8, 8, 2, -1, -2],
        [65, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 2, 1, 1, 1, 1, 1, 2, 5, 9, 8, 2, -2, -3],
        [70, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 2, 2, 2, 2, 2, 2, 2, 1, 1, 1, 1, 0, 2, 5, 9, 9, 2, -2, -3],
        [75, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 2, 2, 2, 2, 2, 2, 2, 1, 1, 1, 1, 0, 2, 6, 10, 9, 2, -2, -3],
        [80, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 2, 2, 2, 2, 2, 2, 2, 1, 1, 1, 1, 0, 2, 6, 10, 10, 2, -2, -3],
        [85, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 2, 2, 2, 2, 2, 2, 2, 2, 1, 1, 1, 0, 2, 7, 11, 11, 2, -3, -4],
        [90, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 2, 2, 2, 2, 2, 2, 2, 2, 2, 1, 1, 1, 1, 2, 7, 12, 11, 2, -3, -4],
        [95, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 2, 2, 2, 2, 2, 3, 2, 2, 2, 1, 1, 1, 1, 2, 7, 12, 12, 3, -3, -4],
        [100, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 2, 2, 2, 2, 3, 3, 2, 2, 2, 1, 1, 1, 1, 2, 8, 13, 12, 3, -3, -4],
        [105, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 2, 2, 3, 3, 3, 3, 3, 2, 2, 2, 1, 1, 1, 2, 8, 13, 13, 3, -3, -4],
        [110, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 2, 2, 3, 3, 3, 3, 3, 2, 2, 2, 1, 1, 1, 2, 8, 14, 14, 3, -3, -5],
        [115, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 1, 1, 2, 2, 2, 3, 3, 3, 3, 3, 2, 2, 2, 1, 1, 1, 2, 9, 15, 14, 3, -3, -5],
        [120, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 1, 1, 2, 2, 2, 3, 3, 3, 3, 3, 2, 2, 2, 1, 1, 1, 3, 9, 15, 15, 3, -4, -5],
        [125, 1, 1, 2, 1, 1, 0, 0, 0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 3, 3, 3, 3, 3, 2, 2, 1, 1, 1, 3, 10, 16, 16, 3, -4, -5],
        [130, 1, 1, 2, 1, 1, 0, 0, 0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 3, 3, 3, 3, 3, 2, 2, 2, 1, 1, 3, 10, 17, 16, 3, -4, -6],
        [135, 1, 2, 2, 1, 1, 0, 0, 0, -1, 0, 0, 1, 1, 2, 2, 3, 3, 3, 3, 4, 3, 3, 2, 2, 2, 1, 1, 3, 10, 17, 17, 4, -4, -6],
        [140, 1, 2, 2, 1, 1, 0, 0, 0, -1, 0, 0, 1, 1, 2, 2, 3, 3, 3, 4, 4, 3, 3, 2, 2, 2, 1, 1, 3, 11, 18, 17, 4, -4, -6],
        [145, 2, 2, 2, 1, 1, 0, 0, 0, -1, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 4, 3, 3, 3, 2, 2, 1, 1, 3, 11, 19, 18, 4, -4, -6],
        [150, 2, 2, 2, 1, 1, 0, 0, -1, -1, 0, 0, 1, 1, 2, 3, 3, 4, 4, 4, 4, 4, 3, 3, 2, 2, 1, 1, 3, 12, 19, 19, 4, -4, -6]
    ]

    # EC is symmetric between W/E (90/270°) - probably a wrong assumption,
    # table needs to be redone for 0-360°
    if raw_angle > 128:
        raw_angle = 256 - raw_angle

    s0 = a0 = 1

    while windtab[s0][0] < raw_mph:
        s0 += 1
    while windtab[0][a0] < raw_angle:
        a0 += 1

    if windtab[s0][0] == raw_mph:
        s1 = s0
    else:
        if s0 > 1:
            s0 -= 1
        s1 = len(windtab) - 1 if s0 == len(windtab) - 1 else s0 + 1

    if windtab[0][a0] == raw_angle:
        a1 = a0
    else:
        if a0 > 1:
            a0 -= 1
        a1 = len(windtab[0]) - 2 if a0 == len(windtab) - 1 else a0 + 1

    if s0 == s1 and a0 == a1:
        return raw_mph + windtab[s0][a0]
    else:
        return interpolate(windtab[0][a0], windtab[0][a1],
                                      windtab[s0][0], windtab[s1][0],
                                      windtab[s0][a0], windtab[s0][a1],
                                      windtab[s1][a0], windtab[s1][a1],
                                      raw_angle, raw_mph)

# Simple bilinear interpolation
#
#  a0         a1 <-- fixed raw angles
#  x0---------x1 s0
#  |          |
#  |          |
#  |      * <-|-- raw input angle, raw speed value (x, y)
#  |          |
#  y0---------y1 s1
#                ^
#                \__ speed: measured raw / correction values
#
def interpolate(rx0, rx1,
                ry0, ry1,
                x0, x1,
                y0, y1,
                x, y):

    dbg_parse(2, "rx0=%s, rx1=%s, ry0=%s, ry1=%s, x0=%s, x1=%s, y0=%s, y1=%s, x=%s, y=%s" %
              (rx0, rx1, ry0, ry1, x0, x1, y0, y1, x, y))

    if rx0 == rx1:
        return y + x0 + (y - ry0) / float(ry1 - ry0) * (y1 - y0)

    if ry0 == ry1:
        return y + y0 + (x - rx0) / float(rx1 - rx0) * (x1 - x0)

    dy0 = x0 + (y - ry0) / float(ry1 - ry0) * (y0 - x0)
    dy1 = x1 + (y - ry0) / float(ry1 - ry0) * (y1 - x1)

    return y + dy0 + (x - rx0) / float(rx1 - rx0) * (dy1 - dy0)

class AsyncReader(threading.Thread):

    def __init__(self, fd, queue, label):
        threading.Thread.__init__(self)
        self._fd = fd
        self._queue = queue
        self._running = False
        self.setDaemon(True)
        self.setName(label)

    def run(self):
        logdbg("start async reader for %s" % self.getName())
        self._running = True
        # fd is opened in binary mode (Popen without text=True), so EOF is
        # b'', never the str '' this compared against -- readline() returns
        # b'' forever without blocking once the child exits, so the loop
        # busy-spun instead of stopping (issue #219).
        for line in iter(self._fd.readline, b''):
            self._queue.put(line)
            if not self._running:
                break

    def stop_running(self):
        self._running = False


# Every child this weewxd ever spawned, across ProcManager instances (S73).
# The engine builds a FRESH ProcManager on each WeeWxIOError retry, so a
# per-instance handle cannot reap the previous instance's child: kills went
# through pidof + os.kill with no wait(), and every respawn cycle left one
# more unreaped zombie (three stacked under one weewxd on 2026-08-11,
# forensically captured). Module-level so each new instance can reap its
# predecessors' corpses. poll() both detects and reaps; no waitpid(-1) --
# that could steal exits belonging to other weewx components.
_SPAWNED_CHILDREN: "list[subprocess.Popen]" = []


def reap_spawned_children():
    """poll() every child we ever spawned; drop the reaped. Returns count."""
    reaped = 0
    for p in list(_SPAWNED_CHILDREN):
        try:
            if p.poll() is not None:
                _SPAWNED_CHILDREN.remove(p)
                reaped += 1
        except Exception:
            _SPAWNED_CHILDREN.remove(p)
            reaped += 1
    return reaped


# --- Hot-swap of gain / receive-window (S103, DEC-0117) --------------------
# Gain and -ex are CLI flags on the Go binary, carried inside the `cmd` string
# and read by it only at startup -- there is no runtime control channel in the
# binary. So a "hot swap" is a child respawn: shutdown() -> rewrite cmd ->
# startup(). That path already existed (ProcManager.startup takes the command
# as a parameter, and the 150s watchdog exercises kill->respawn routinely);
# the only thing missing was a trigger.
#
# The trigger is a watched control file of VALIDATED INTEGER FIELDS -- never a
# command string. `cmd` flows to shlex.split() -> Popen, so a control file
# carrying raw command text would hand arbitrary code execution inside the
# container to anything able to write that path. Two bounded ints spliced into
# the existing command is a config knob; a command string is a shell. This
# repo is public and the file lives on a NAS share -- keep the boundary.
STALL_TIMEOUT_S = 150

# A freshly spawned child is legitimately silent for the radio's init period.
# Go's init listens on one channel for the transmitter to hop onto it, and caps
# the wait at (channels + 2) loop periods, where the loop period grows with the
# transmitter ID: 2.5625 s + 62.5 ms per ID step. US/AU/NZ have 51 channels, so
# the transmitter arrives within 51 periods: 131 s for ID 1, 143 s for ID 5
# (this station), 153 s for ID 8. Go's cap is 136-159 s; EU (5 channels) is
# about 16 s. Measured on this station across 9 starts (2026-09-27 to 10-14):
# first packet 10-134 s after start (#456, audit item 32).
#
# So the normal 150 s watchdog leaves about 5 s of margin for ID 5, none for
# IDs 7 and 8, and none for any ID if the one packet init waits for is lost.
# A slow init would raise WeeWxIOError and tear the driver down mid-init. The
# first packet after any start -- the driver's own start or a hot-swap respawn
# -- gets this longer deadline instead; the normal threshold returns as soon as
# anything is received. (Until #456 only the hot swap got it.)
INIT_GRACE_S = 240
HOTSWAP_GRACE_S = INIT_GRACE_S


# --- A lost dongle becomes an exit (DEC-0237, #579) ---------------------------
# Nothing in the stack used to exit when the RTL-SDR disappeared: the decoder
# hangs or dies, the driver raises WeeWxIOError, weewxd sleeps 60 s and rebuilds
# the engine, the new decoder cannot open the stick (a re-plugged one gets a new
# device node that this container does not have), and the loop repeats forever
# behind a healthy-looking container. So the driver counts CONSECUTIVE decoder
# exits ("rtldavis process is not running") and, at RTLDAVIS_EXIT_AFTER of them,
# raises RtldavisDecoderFatal. weewxd retries WeeWxIOError and IOError but treats
# any other Exception as unrecoverable, logs it and exits non-zero; the supervisor
# (compose, systemd) then recreates the container with fresh device nodes.
#
# Deliberately NOT counted: the stall raise. An RF-dead episode (DEC-0081) stalls
# with the decoder alive, and a restart cannot help it. A lost dongle shows one
# stall, then a decoder exit on every retry, and the exits are what is counted.
# The count is module-level because weewxd builds a fresh driver on each retry,
# and any received packet resets it.
EXIT_AFTER_DEFAULT = 3
_decoder_exits = 0

# librtlsdr prints this when it gives up on the sample stream (the stick is gone, or its
# USB transfers fail). The Go decoder ignores the return and sits silent, so the driver
# ends it on this line instead of waiting for the 150 s stall timer (DEC-0258). The
# Dockerfile checks that the library it builds still holds the string.
STREAM_LOST_MARK = 'cb transfer status:'


class RtldavisDecoderFatal(Exception):
    """The decoder keeps exiting and a restart of the whole container is the remedy.

    A plain Exception on purpose: weewx.WeeWxIOError subclasses IOError, which
    weewxd retries in-process, so this must not be one."""


def exit_after_limit(raw):
    """RTLDAVIS_EXIT_AFTER as an int: unset or empty is the default (3), 0 turns the
    behavior off. Anything else (text, negative) is logged and falls back to the
    default, so a typo leaves the protection on rather than killing the start."""
    if raw is None or not str(raw).strip():
        return EXIT_AFTER_DEFAULT
    try:
        n = int(str(raw).strip())
    except ValueError:
        n = -1
    if n < 0:
        logerr("RTLDAVIS_EXIT_AFTER=%r is not a whole number of 0 or more; using the "
               "default %d" % (raw, EXIT_AFTER_DEFAULT))
        return EXIT_AFTER_DEFAULT
    return n


def note_decoder_exit():
    """Count one decoder exit; return the consecutive total."""
    global _decoder_exits
    _decoder_exits += 1
    return _decoder_exits


def note_packet_received():
    """Any received packet shows the decoder works: the consecutive count restarts."""
    global _decoder_exits
    _decoder_exits = 0

# Accepted control-file keys and their inclusive bounds. gain is tuner gain in
# tenths of a dB (0 = the binary's "auto"; 496 = the R820T's 49.6 dB maximum);
# ex is extra loopTime in ms. Anything outside this table is rejected.
HOTSWAP_LIMITS = {
    'gain': (0, 496),
    'ex': (0, 1000),
}


def parse_hotswap_control(text, limits=None):
    """Parse a hot-swap control file into a validated {key: int} dict.

    Pure (no I/O) so the validation can be pinned by tests without a live
    process, same pattern as stall_diagnosis/drought_due. Raises ValueError
    with a human-readable reason on anything malformed, unknown or out of
    range -- the caller logs that reason and keeps the current command.
    """
    if limits is None:
        limits = HOTSWAP_LIMITS
    settings = {}
    for raw in text.splitlines():
        line = raw.split('#', 1)[0].strip()
        if not line:
            continue
        if '=' not in line:
            raise ValueError("malformed line (want 'key = value'): %r"
                             % raw.strip())
        # Named `name`, not `key`: `key = ...` trips the repo's secret scanner
        # (scripts/check_secrets.sh). Renaming the local is the right fix --
        # widening that allow-list to admit this line would weaken a control
        # that has already missed real secrets more than once (DEC-0084).
        name, _, value = line.partition('=')
        name = name.strip().lower()
        value = value.strip()
        if name not in limits:
            raise ValueError("unknown key %r (accepted: %s)"
                             % (name, ", ".join(sorted(limits))))
        try:
            number = int(value)
        except ValueError:
            raise ValueError("key %r wants an integer, got %r" % (name, value))
        low, high = limits[name]
        if not low <= number <= high:
            raise ValueError("key %r out of range: %d not in [%d, %d]"
                             % (name, number, low, high))
        settings[name] = number
    if not settings:
        raise ValueError("no settings found")
    return settings


def splice_cmd_flag(cmd, flag, value):
    """Return `cmd` with `flag`'s argument replaced by `value`, appending the
    flag if it is not present at all (DEFAULT_CMD carries neither -gain nor
    -ex). The lookaround guards stop `-ex` matching inside a longer token.
    """
    pattern = re.compile(r'(?<!\S)' + re.escape(flag) + r'\s+\S+(?!\S)')
    replacement = '%s %d' % (flag, value)
    spliced, count = pattern.subn(replacement, cmd)
    if count == 0:
        return cmd + ' ' + replacement
    return spliced


def apply_hotswap_settings(cmd, settings):
    """Splice every validated setting into `cmd`, in a fixed order."""
    for key in sorted(settings):
        cmd = splice_cmd_flag(cmd, '-' + key, settings[key])
    return cmd


def cmd_device(cmd):
    """Return the value of every -d flag in `cmd` (`-d X`, `-d=X`, `--d X`, `--d=X`)."""
    tokens = shlex.split(cmd)
    found = []
    for i, tok in enumerate(tokens):
        if tok in ('-d', '--d'):
            found.append(tokens[i + 1] if i + 1 < len(tokens) else '')
        elif tok.startswith(('-d=', '--d=')):
            found.append(tok.split('=', 1)[1])
    return found


def apply_device(cmd, device):
    """Return `cmd` with the decoder's dongle set to `device` (DEC-0235).

    `device` is RTLSDR_DEVICE from the environment: the image's one setting for
    which dongle to use, which entrypoint.sh also hands to rtl_biast so the bias tee
    acts on the same stick. Unset or blank leaves `cmd` alone. A cmd with no -d gets
    one; a cmd whose -d already says the same is left alone; a cmd whose -d says
    something else is refused, because two settings that disagree about which radio
    to open must never be resolved silently.
    """
    device = (device or '').strip()
    if not device:
        return cmd
    if any(c.isspace() for c in device):
        raise ValueError("RTLSDR_DEVICE %r contains whitespace; give one serial or index"
                         % device)
    present = cmd_device(cmd)
    if len(present) > 1:
        raise ValueError("[Rtldavis] cmd has %d -d flags (%s); keep one, or remove them "
                         "and use RTLSDR_DEVICE" % (len(present), ', '.join(present)))
    if present:
        if present[0] != device:
            raise ValueError("RTLSDR_DEVICE=%s but [Rtldavis] cmd has -d %s: they name "
                             "different dongles. Set one of them, or make them agree"
                             % (device, present[0]))
        return cmd
    return cmd + ' -d ' + shlex.quote(device)


class ProcManager():

    resume_hint = None      # called at every start for RTLDAVIS_RESUME (DEC-0276)

    def __init__(self):
        self._cmd = None
        self._process = None
        self.stderr_queue = queue.Queue()
        self.stderr_reader = None
        self.stdout_queue = queue.Queue()
        self.stdout_reader = None

    def get_pid(self, name):
        return map(int,check_output(["pidof",name]).split())

    def startup(self, cmd, path=None, ld_library_path=None):
        # kill existiing rtld processes
        try:
            pid_list = list(self.get_pid("rtldavis"))
        except Exception:
            pid_list = []
        for pid in pid_list:
            # Per PID (DEC-0247): one that exited between pidof and kill must not
            # skip the rest.
            try:
                os.kill(int(pid), signal.SIGKILL)
                loginf("rtldavis with pid %s killed" % pid)
            except OSError:
                pass
        # Reap anything the kills above (or a prior instance) left behind --
        # SIGKILL without wait() is where the zombies came from (S73, ws.5).
        n = reap_spawned_children()
        if n:
            loginf("reaped %d prior rtldavis child process(es)" % n)

        # A queue per decoder: after a hot swap, a line the old decoder left behind
        # must not end the new one (DEC-0258).
        self.stderr_queue = queue.Queue()

        self._cmd = cmd
        loginf("startup process '%s'" % self._cmd)
        env = os.environ.copy()
        if path:
            env['PATH'] = path + ':' + env['PATH']
        if ld_library_path:
            env['LD_LIBRARY_PATH'] = ld_library_path
        # Asked last: the hint holds the age of a frame (DEC-0276).
        env.pop('RTLDAVIS_RESUME', None)
        hint = self.resume_hint() if self.resume_hint else None
        if hint:
            env['RTLDAVIS_RESUME'] = hint
            loginf("the decoder can go on from the last frames (RTLDAVIS_RESUME=%s)" % hint)
        try:
            self._process = subprocess.Popen(shlex.split(cmd),
                                             env=env,
                                             stderr=subprocess.PIPE,
                                             stdout=subprocess.PIPE)
            _SPAWNED_CHILDREN.append(self._process)
            self.stderr_reader = AsyncReader(
                self._process.stderr, self.stderr_queue, 'stderr-thread')
            self.stderr_reader.start()
            self.stdout_reader = AsyncReader(
                self._process.stdout, self.stdout_queue, 'stdout-thread')
            self.stdout_reader.start()
        except (OSError, ValueError) as e:
            raise weewx.WeeWxIOError("failed to start process: %s" % e)

    def shutdown(self):
        loginf('shutdown process %s' % self._cmd)
        self.stderr_reader.stop_running()
        self.stdout_reader.stop_running()
        # kill existiing rtldavis processes. Guarded like startup()'s
        # identical call (issue #219): the common path here is the child
        # already exited on its own (a stall/reset triggered this shutdown),
        # so pidof finds nothing and raises -- unguarded, that used to abort
        # shutdown() before the wait()+reap below ever ran, silently
        # skipping the S73/DEC-0081 zombie-reap fix for the case it is
        # actually most needed.
        try:
            pid_list = self.get_pid("rtldavis")
        except Exception:
            pid_list = []
        for pid in pid_list:
            # Per PID (DEC-0247): a PID that exited between pidof and kill raises
            # ProcessLookupError; unguarded it skipped the rest of the sweep and
            # the owned child's kill, wait and reap below.
            try:
                os.kill(int(pid), signal.SIGKILL)
                loginf("rtldavis with pid %s killed" % pid)
            except OSError:
                pass
        # Belt-and-braces direct kill via the Popen handle (#233): the sweep
        # above only ends the child if `pidof rtldavis` matches its name.
        # That has held across every DEC-0081 incident, but has no fallback
        # if it ever doesn't -- a name mismatch or pidof quirk would leave
        # shutdown() with nothing signaling the child, and the wait() below
        # would just time out over a still-running orphan holding the
        # RTL-SDR device. Signaling our own handle is independent of
        # whatever pidof does or doesn't find. Not a replacement for the
        # sweep above: that also catches strays from outside this instance
        # (e.g. startup()'s own kill of a prior leaked process), which a
        # handle-based kill alone would miss.
        if self._process is not None:
            try:
                self._process.kill()
            except Exception:
                pass
        # Reap our own child so the kill above does not strand a zombie
        # (S73, ws.5). wait() cannot hang >5s on a SIGKILLed process.
        if self._process is not None:
            try:
                self._process.wait(timeout=5)
            except Exception:
                pass
        reap_spawned_children()

    def running(self):
        return self._process.poll() is None

    def end_child(self):
        """Kill our own decoder and wait for it, so running() is False on return and
        genLoopPackets takes its decoder-exit branch (DEC-0258)."""
        try:
            self._process.kill()
            self._process.wait(timeout=5)
        except Exception as e:
            logerr("could not end the decoder: %s" % e)

    def get_stdout(self):
        # Only called from the standalone --action show-packets CLI, never
        # from genLoopPackets -- the bundled Go binary sends everything to
        # stderr, so stdout_queue stays empty in the live driver path. That
        # premise is external and unpinned (Dockerfile fetches Go source
        # from refs/heads/main, nothing vendored here): if it's ever
        # violated, this queue would grow unbounded for the life of a
        # long-running child, same shape as issue #219's AsyncReader finding
        # but from a live process feeding real data, not a dead one
        # busy-spinning -- AsyncReader's EOF fix does not cover this case.
        lines = []
        while not self.stdout_queue.empty():
            lines.append(self.stdout_queue.get().decode('utf-8'))
        return lines

    def get_stderr(self):
        lines = []
        # When a lot rtldavis packets are read, a hangup
        # will occur regularly, sometimes of more than a minute.
        # Therefor a maximum run-time of get_stderr of 10 seconds
        # is invoked to let genLoopPackets process the yielded lines.
        start_time = time.monotonic()
        while self.running():
            # Budget the blocking get() to what's left of the 10s cap, not a
            # fresh 10s every call (issue #219): the while guard above was
            # checked before this call, so a quick line arriving near the
            # 10s boundary let the old hardcoded get(True, 10) block a full
            # second 10s, doubling the cap genLoopPackets' 150s stall
            # watchdog and 300s drought log rely on for their own cadence.
            remaining = 10 - (time.monotonic() - start_time)
            if remaining <= 0:
                break
            try:
                line = self.stderr_queue.get(True, remaining).decode('utf-8')
                lines.append(line)
                yield lines
                lines = []
            except queue.Empty:
                yield lines
                lines = []

    # ── Stall/drought self-classification (S73, ws.5) ────────────────────────
    # Pure helpers so tests can pin the classification logic without a live
    # process. Two complementary signals, because the 150s stall watchdog is
    # reset by ANY parsed line including hop-only packets:
    #   - stall raise fires only on TOTAL child silence -> diagnose mute vs not
    #   - hop packets flowing while nothing decodes never trips it -> drought
    # The label comes from silence_label() (DEC-0267): output before the silence never
    # meant RF.
    @staticmethod
    def stall_diagnosis(raw_lines, hop_pkts, label):
        return ("STALL DIAGNOSIS: raw_stderr_lines=%d hop_packets=%d since "
                "last data packet -> %s" % (raw_lines, hop_pkts, label))

    DROUGHT_S = 300

    @staticmethod
    def drought_due(now, last_data_ts, last_logged_ts, threshold=300):
        """True when a DATA DROUGHT line is due: no decoded data packet for
        `threshold` seconds, and we have not logged one within `threshold`."""
        return (now - last_data_ts > threshold
                and now - last_logged_ts >= threshold)

    def drain_stderr(self, max_lines=50):
        # Post-mortem drain, for use AFTER the process has exited (S62).
        # get_stderr() above is gated on running(), so once the process is
        # dead it exits on the first condition check and yields nothing --
        # discarding the process's dying words at exactly the moment they
        # matter. That cost us the root cause during the 2026-08-02 outage
        # (ERR-0005). Shaped like get_stdout(): drain the queue, no gate.
        # Bounded so a dying process cannot dump an unbounded log.
        lines = []
        while not self.stderr_queue.empty() and len(lines) < max_lines:
            lines.append(self.stderr_queue.get().decode('utf-8').strip())
        return lines


class Packet:

    def __init__(self):
        pass

    @staticmethod
    def parse_text(ts, payload, lines):
        return None


class DATAPacket(Packet):
    # The 2nd hex digit used to be restricted to [0-7] -- that's the low
    # nibble of payload byte 0, whose bit 3 is the battery-low flag
    # (parse_raw's battery_low = (pkt[0] >> 3) & 0x1). Any transmitter
    # reporting low battery flipped that nibble into 8-F and failed this
    # dispatch gate, silently dropping the entire frame -- not just battery
    # status, but wind/temp/humidity/rain too (issue #220). PATTERN below
    # never had this restriction, so decoding was never actually at risk;
    # only dispatch was gated on it.
    IDENTIFIER = re.compile(r"^\d\d:\d\d:\d\d.[\d]{6} [0-9A-F]{16}")
    PAYLOAD = re.compile(r"^\d\d:\d\d:\d\d.[\d]{6} ([0-9A-F]{16}) \d")
    PATTERN = re.compile(r'([0-9A-F]{2})([0-9A-F]{2})([0-9A-F]{2})([0-9A-F]{2})([0-9A-F]{2})([0-9A-F]{2})([0-9A-F]{2})([0-9A-F]{2}) ([\d]+) ([\d]+) ([\d]+) ([\d]+)')

    @staticmethod
    def parse_text(self, payload, lines):
        pkt = dict()
        m = DATAPacket.PATTERN.search(lines[0])
        if m:
            dbg_rtld(2, "data: %s" % lines[0])
            raw_msg = [0] * 8
            for i in range(0, 8):
                raw_msg[i] = chr(int(m.group(i + 1), 16))
            try:
                PacketFactory._check_crc(raw_msg)
            except ValueError as e:
                # A CRC mismatch is a corrupted/malformed frame, not a
                # program bug -- log and skip it like the "unrecognized
                # data" case below, instead of letting it propagate
                # uncaught out of genLoopPackets and take the whole daemon
                # down (issue #221). The shipped Go binary already
                # checksums before emitting, so this is unreachable via the
                # real driver today; guarded anyway for defense-in-depth.
                dbg_rtld(1, "DATAPacket: CRC check failed: %s" % e)
                lines.pop(0)
                return None
            for i in range(0, 8):
                raw_msg[i] = m.group(i + 1)
            raw_pkt = bytearray([int(i, base=16) for i in raw_msg])
            pkt = self.parse_raw(self, raw_pkt)
            for i in range(0, 4):
                pkt['curr_cnt%d' % i] = int(m.group(i + 9))
            dbg_rtld(3, "data_pkt: %s" % pkt)
            lines.pop(0)
            return pkt
        else:
            dbg_rtld(1, "DATAPacket: unrecognized data: '%s'" % lines[0])
            lines.pop(0)


class CHANNELPacket(Packet):
    IDENTIFIER = re.compile("ChannelIdx:")
    # chan: 13:44:13.116046 Hop: {ChannelIdx:3 ChannelFreq:868437250 FreqError:431 Transmitter:1}
    PATTERNv13 = re.compile(r'ChannelIdx:([\d]+) ChannelFreq:([\d]+) FreqError:([\d-]+) Transmitter:([\d]+)')
    PATTERNv12 = re.compile(r'ChannelIdx:([\d]+) ChannelFreq:([\d]+) FreqError:([\d-]+)')

    @staticmethod
    def parse_text(self, payload, lines):
        pkt = dict()
        # check for channelpacket of rtldavis version 13 and higher
        m = CHANNELPacket.PATTERNv13.search(lines[0])
        if m:
            dbg_rtld(2, "chan: %s" % lines[0])

            if abs(int(m.group(3))) > 20000:
                raise weewx.WeeWxIOError("RESTART RTLDAVIS PROGRAM: abs freqOffset channel %s too big (> 20000): %s" % (m.group(1), m.group(3)))
            # freqErrors are stored for every band; __init__ accepts only EU, US, NZ
            # Store the FreqErrors only for one transmitter
            # The data for each transmitter is stored during 2 full days
            if int(m.group(4)) == self.transm_to_store:
                pkt['dateTime'] = int(time.time() + 0.5)
                pkt['usUnits'] = weewx.METRICWX
                for y in range(0, 5):
                    if int(m.group(1)) == y:
                        pkt['freqError%d' % y] = int(m.group(3))
                        dbg_rtld(3, "Store freqError%d: %s for transmitter: %s" % (y, int(m.group(3)), int(m.group(4))))
                dbg_rtld(3, "chan_pkt: %s" % pkt)
            else:
                dbg_rtld(3, "Don't store freqErr: %s for transm: %s" % (int(m.group(3)), int(m.group(4))))
            lines.pop(0)
            return pkt
        else:
            # check for channelpacket of rtldavis version 12 and lower
            m = CHANNELPacket.PATTERNv12.search(lines[0])
            if m:
                dbg_rtld(2, "chan: %s" % lines[0])

                if abs(int(m.group(3))) > 20000:
                    raise weewx.WeeWxIOError("RESTART RTLDAVIS PROGRAM: abs freqOffset channel %s too big (> 20000): %s" % (m.group(1), m.group(3)))
                # Unlike PATTERNv13 above, this protocol has no
                # Transmitter field to gate on -- with more than one
                # active transmitter there is no way to know which one
                # a v12 freqError came from, so storing it would
                # silently mix transmitters' data into the same
                # per-transmitter fields.
                if self.tr_count > 1:
                    dbg_rtld(1, "CHANNELPacket: v12 protocol has no "
                                "per-transmitter field; not storing "
                                "freqError with tr_count=%d" % self.tr_count)
                else:
                    pkt['dateTime'] = int(time.time() + 0.5)
                    pkt['usUnits'] = weewx.METRICWX
                    for y in range(0, 5):
                        if int(m.group(1)) == y:
                            pkt['freqError%d' % y] = int(m.group(3))
                    dbg_rtld(3, "chan_pkt: %s" % pkt)
                lines.pop(0)
                return pkt
            else:
                dbg_rtld(1, "CHANNELPacket: unrecognized data: '%s'" % lines[0])
                lines.pop(0)


class PacketFactory(object):

    # FIXME: do this with class introspection
    KNOWN_PACKETS = [
        DATAPacket,
        CHANNELPacket
    ]

    @staticmethod
    def _check_crc(msg):
        if crc16(msg) != 0:
            raise ValueError("CRC error")

    @staticmethod
    def create(self, lines):
        # return a list of packets from the specified lines
        while lines:
            pkt = PacketFactory.parse_text(self, lines)
            if pkt is not None:
                yield pkt

    @staticmethod
    def parse_text(self, lines):
        pkt = dict()
        payload = lines[0].strip()
        if "ChannelIdx:" in payload:
            # DEC-0024 investigation scaffolding: gated behind debug_rtld=3 so it
            # no longer floods weewx.log at INFO on every freq-hop (S24 M3).
            dbg_rtld(3, "RAW_CHANNEL_PAYLOAD: %s" % payload)
        if payload:
            for parser in PacketFactory.KNOWN_PACKETS:
                m = parser.IDENTIFIER.search(payload)
                if m:
                    pkt = parser.parse_text(self, payload, lines)
                    return pkt
            dbg_rtld(1, "info: %s" % payload)
        else:
            dbg_rtld(2, "blank line")
        lines.pop(0)
        return None



class RtldavisConfigurationEditor(weewx.drivers.AbstractConfEditor):
    @property
    def default_stanza(self):
        return """
[Rtldavis]
    # This section is for the rtldavis sdr-rtl USB receiver.

    # The decoder's path. The default is where this project's Docker image has it.
    cmd = /usr/local/bin/rtldavis
    # Options:
    # -ppm = frequency correction of rtl dongle in ppm; default = 0
    # -gain = tuner gain in tenths of Db; default = 0 means "auto gain"
    # -ex = extra loopTime in ms; default = 0
    # -fc = frequency correction for all channels; default = 0
    # -u  = log undefined signals
    #
    # The options below will automatically be set
    # -tf = transmitter frequencies, US, NZ or EU
    # -tr = transmitters: tr1=1,  tr2=2,  tr3=4,  tr4=8,
    #                     tr5=16, tr6=32, tr7=64, tr8=128

    # Radio frequency to use between USB transceiver and console: US, NZ or EU
    # US uses 915 MHz, NZ uses 921 MHz and EU uses 868.3 MHz. Set your station's band:
    # on the wrong one nothing is received. With this line left out, the driver uses EU.
    transceiver_frequency = US

    # Used channels: 0=not present, 1-8)
    # The channel of the Vantage Vue ISS or Vantage Pro or Pro2 ISS
    iss_channel = 1
    # The anemometer behind the wind channel: vp2 (default) for a Vantage Pro or Pro2, or an
    # Anemometer Transmitter Kit; vue for a Vantage Vue ISS (raw speed, the Vue vane formula).
    # A Vue's speed and direction differ from vp2's: set this before you trust them.
    anemometer_type = vp2
    # The values below only apply for Vantage Pro or Pro2
    anemometer_channel = 0
    leaf_soil_channel  = 0
    temp_hum_1_channel = 0
    temp_hum_2_channel = 0
    # rain bucket type (0: 0.01 inch, 1: 0.2 mm). With this line left out, the driver uses 1.
    rain_bucket_type = 0

    # Print debug messages
    # 0=no logging; 1=minimum logging; 2=normal logging; 3=detailed logging
    debug_parse = 0
    debug_rain  = 0
    debug_rtld  = 2     # rtldavis logging: 1=inf; 2=(1)+data+chan; 3=(2)+pkt

    # The pct_good per transmitter can be saved to the database
    # This has only effect with 2 transmitters or more
    save_pct_good_per_transmitter = False

    # Hot-swap of -gain / -ex without restarting weewx or the container.
    # Unset (the default) disables the feature entirely. When set, the driver
    # polls this file about every 10s; on an mtime change it validates the
    # contents, respawns the rtldavis child with the new flags, and writes the
    # outcome to <hotswap_control_file>.ack (override with hotswap_ack_file).
    # The file accepts ONLY these integer keys -- never a command string:
    #     gain = 0..496     tuner gain in tenths of a dB (0 = auto)
    #     ex   = 0..1000    extra loopTime in ms
    # hotswap_control_file = /path/to/rtldavis-hotswap.conf

    # The last ten minutes of raw frames, kept so that a restart loses as little as
    # possible. The default is rtldavis-frames.log in the archive directory (about
    # 30 KB). Leave the value empty to switch it off.
    # frame_log = archive/rtldavis-frames.log

    # The driver to use:
    driver = user.rtldavis

"""

class RtldavisDriver(weewx.drivers.AbstractDevice, weewx.engine.StdService):

    NUM_CHAN = 10 # 8 channels, one fake channel (9), one unused channel (0)
    DEFAULT_FREQUENCY = 'EU'
    DEFAULT_RAIN_BUCKET_TYPE = 1
    DEFAULT_SENSOR_MAP = {
        'pressure': 'pressure',
        'inTemp': 'temp_in',  # temperature of optional BMP280 module
        'windSpeed': 'wind_speed',
        'windDir': 'wind_dir',
        'windGust10': 'wind_gust_10',  # message 9's 10-minute max; never windGust (#481)
        'outTemp': 'temperature',
        'outHumidity': 'humidity',
        'inHumidity': 'humidity_in',
        # To use a rainRate calculation from this driver that closely matches
        # that of a Davis station, uncomment the rainRate field then specify
        # rainRate = hardware in section [StdWXCalculate] of weewx.conf
        'rainRate': 'rain_rate',
        'radiation': 'solar_radiation',
        'UV': 'uv',
        #'extraTemp1': 'temp_1',
        #'extraTemp2': 'temp_2',
        #'extraTemp3': 'temp_3',
        'soilTemp1': 'soil_temp_1',
        'soilTemp2': 'soil_temp_2',
        'soilTemp3': 'soil_temp_3',
        'soilTemp4': 'soil_temp_4',
        'leafTemp1': 'leaf_temp_1',
        #'leafTemp2': 'leaf_temp_2',
        'extraHumid1': 'humid_1',
        'extraHumid2': 'humid_2',
        'soilMoist1': 'soil_moisture_1',
        'soilMoist2': 'soil_moisture_2',
        'soilMoist3': 'soil_moisture_3',
        'soilMoist4': 'soil_moisture_4',
        'leafWet1': 'leaf_wetness_1',
        'leafWet2': 'leaf_wetness_2',
        'rxCheckPercent': 'pct_good_all', # updated in
        'txBatteryStatus': 'bat_iss',
        'supplyVoltage': 'supercap_volt',
        'referenceVoltage': 'solar_power',
        'windBatteryStatus': 'bat_anemometer',
        'rainBatteryStatus': 'bat_leaf_soil',
        'outTempBatteryStatus': 'bat_th_1',
        'inTempBatteryStatus': 'bat_th_2',
        'extraTemp1': 'pct_good_0',  # renamed
        'extraTemp2': 'pct_good_1',  # renamed
        'extraTemp3': 'pct_good_2',  # renamed
        'leafTemp2': 'pct_good_3',   # renamed
        'consBatteryVoltage': 'freqError0',
        'hail': 'freqError1',
        'hailRate': 'freqError2',
        'heatingTemp': 'freqError3',
        'heatingVoltage': 'freqError4'}


    def __init__(self, engine, config_dict):
        loginf('driver version is %s (fork of %s, patched by WeatheredScientist '
               '-- not stock upstream)' % (DRIVER_VERSION, DRIVER_UPSTREAM))
        self.setup_units_rtld_schema()

        if engine:
            weewx.engine.StdService.__init__(self, engine, config_dict)
        stn_dict = config_dict.get(DRIVER_NAME, {})

        global DEBUG_PARSE
        DEBUG_PARSE = int(stn_dict.get('debug_parse', DEBUG_PARSE))
        global DEBUG_RAIN
        DEBUG_RAIN = int(stn_dict.get('debug_rain', DEBUG_RAIN))
        global DEBUG_RTLD
        DEBUG_RTLD = int(stn_dict.get('debug_rtld', DEBUG_RTLD))

        # modification by Luc Heijst
        self.last_hum = None
        # end modification by Luc

        bucket_type = int(stn_dict.get('rain_bucket_type',
                                       self.DEFAULT_RAIN_BUCKET_TYPE))
        if bucket_type not in [0, 1]:
            raise ValueError("unsupported rain bucket type %s" % bucket_type)
        self.rain_per_tip = 0.254 if bucket_type == 0 else 0.2 # mm
        loginf('using rain_bucket_type %s' % bucket_type)
        self.sensor_map = dict(self.DEFAULT_SENSOR_MAP)
        if 'sensor_map' in stn_dict:
            self.sensor_map.update(stn_dict['sensor_map'])
        loginf('sensor map is: %s' % self.sensor_map)
        self._init_stats()
        self.last_rain_count = None
        self.last_accepted_rain_count = None    # anchor for recovery after a reject (DEC-0218)
        # time.monotonic() of each, None exactly when its count is (DEC-0249)
        self.last_rain_time = None
        self.last_accepted_rain_time = None
        # sensor plausibility filter (DEC-0029); deltas overridable per field
        self._sensor_qc_enabled = tobool(stn_dict.get('sensor_qc', True))
        qc_limits = {}
        for qc_key, qc_default in SENSOR_QC_DEFAULTS.items():
            opt = stn_dict.get('qc_%s_max_delta' % qc_key)
            if opt is not None:
                qc_limits[qc_key] = (qc_default[0], qc_default[1], float(opt))
        # DEC-0245: a new driver starts with an empty window, so weewxd's in-process
        # retry is a cold start. The period is a placeholder until the channels are known.
        gust_support = GustSupport(
            margin=float(stn_dict.get('qc_wind_gust_10_margin', GUST10_MARGIN)))
        self._sensor_qc = SensorQC(qc_limits, gust_support=gust_support)
        loginf('sensor_qc %s' % self._sensor_qc_enabled)
        self._log_humidity_raw = tobool(stn_dict.get('log_humidity_raw', False))
        self._save_pct_good_per_transmitter = tobool(stn_dict.get('save_pct_good_per_transmitter', False))
        self._sensor_map = stn_dict.get('sensor_map', {})
        loginf('sensor map is %s' % self._sensor_map)
        self.cmd = stn_dict.get('cmd', DEFAULT_CMD)
        # DEC-0235: which dongle. RTLSDR_DEVICE (the image's environment) becomes -d,
        # and a -d in cmd that disagrees with it stops the start here.
        self.cmd = apply_device(self.cmd, os.environ.get('RTLSDR_DEVICE'))
        self.path = stn_dict.get('path', None)
        self.ld_library_path = stn_dict.get('ld_library_path', None)

        freq = stn_dict.get('transceiver_frequency', self.DEFAULT_FREQUENCY)
        if freq not in ['US', 'NZ', 'EU']:
            raise ValueError("invalid frequency %s" % freq)
        self.frequency = freq
        loginf('using frequency %s' % self.frequency)
        channels = dict()
        channels['iss'] = int(stn_dict.get('iss_channel', 1))
        channels['anemometer'] = int(stn_dict.get('anemometer_channel', 0))
        channels['leaf_soil'] = int(stn_dict.get('leaf_soil_channel', 0))
        channels['temp_hum_1'] = int(stn_dict.get('temp_hum_1_channel', 0))
        channels['temp_hum_2'] = int(stn_dict.get('temp_hum_2_channel', 0))
        nonzero_channels = [c for c in (
            channels['iss'], channels['anemometer'], channels['leaf_soil'],
            channels['temp_hum_1'], channels['temp_hum_2']) if c != 0]
        if len(nonzero_channels) != len(set(nonzero_channels)):
            raise ValueError("duplicate channel number in station config: %s" %
                              sorted(nonzero_channels))
        if channels['anemometer'] == 0:
            channels['wind_channel'] = channels['iss']
        else:
            channels['wind_channel'] = channels['anemometer']
        self.channels = channels
        # 2.5625 s for channel 1, 62.5 ms more per channel
        gust_support.period = 2.5 + 0.0625 * channels['wind_channel']
        self._sensor_qc.wind_hold.period = gust_support.period
        # Which anemometer feeds the wind channel (DEC-0255). vp2, the default, keeps
        # the Envoy speed table and the Pro direction formula.
        anemometer_type = str(stn_dict.get('anemometer_type', 'vp2')).strip().lower()
        if anemometer_type not in ANEMOMETER_TYPES:
            raise ValueError("invalid anemometer_type %r: use one of %s" %
                             (anemometer_type, ', '.join(ANEMOMETER_TYPES)))
        if anemometer_type == 'vue' and channels['anemometer'] != 0:
            logerr("anemometer_type vue with anemometer_channel %s: that channel is "
                   "an Anemometer Transmitter Kit, which is a Pro anemometer"
                   % channels['anemometer'])
        self.anemometer_type = anemometer_type
        loginf('using anemometer_type %s' % anemometer_type)
        loginf('using iss_channel %s' % channels['iss'])
        loginf('using anemometer_channel %s' % channels['anemometer'])
        loginf('using leaf_soil_channel %s' % channels['leaf_soil'])
        loginf('using temp_hum_1_channel %s' % channels['temp_hum_1'])
        loginf('using temp_hum_2_channel %s' % channels['temp_hum_2'])

        self.transmitters, self.tr_count = RtldavisDriver.ch_to_xmit(self,
            channels['iss'], channels['anemometer'], channels['leaf_soil'],
            channels['temp_hum_1'], channels['temp_hum_2'])
        loginf('using transmitters %d' % self.transmitters)
        loginf('rtldavis: %s band, ISS channel %s, rain bucket %s, cmd %s'
               % (self.frequency, channels['iss'], bucket_type, self.cmd))
        loginf('log_humidity_raw %s' % self._log_humidity_raw)
        # (The old RTLDAVIS_DRIVER_MARKER canary lived here. It proved which
        # rtldavis.py was actually imported during the DEC-0031 hunt. The version
        # line in __init__ now does that job honestly: stock upstream logs
        # 'driver version is 0.20', this fork cannot.)

        self.cmd = self.cmd + " -tf " + str(self.frequency) + " -tr " + str(self.transmitters)

        self._last_pkt = None # avoid duplicate sequential packets
        self._stderr_sample_count = 0  # bounded startup RAW sample (S24 L6)
        # DEC-0024 Layer B (S43): freqError fields from the last channel-hop
        # packet, held here until the next real DATA packet rides them in --
        # never published as their own dataless loop packet.
        self._pending_freq_fields = {}
        # Hot-swap control channel (S103, DEC-0117). Absent config key = the
        # feature is off entirely, which is the stock/upstream behavior.
        self._hotswap_path = stn_dict.get('hotswap_control_file', None)
        self._hotswap_ack_path = stn_dict.get('hotswap_ack_file', None)
        if self._hotswap_path and not self._hotswap_ack_path:
            self._hotswap_ack_path = self._hotswap_path + '.ack'
        self._hotswap_mtime = None
        if self._hotswap_path:
            loginf('hotswap control file %s' % self._hotswap_path)
            # Apply a pre-existing control file BEFORE the first startup, so
            # the running command reflects it with no extra respawn -- and,
            # more importantly, so a container restart cannot silently revert
            # a swapped gain back to the config value while the ack file still
            # advertises the swapped one. That silent-revert shape is exactly
            # what DEC-0117 (the hot-swap control file) exists to prevent.
            settings, mtime = self._read_hotswap_settings()
            self._hotswap_mtime = mtime
            if settings:
                self.cmd = apply_hotswap_settings(self.cmd, settings)
                loginf('hotswap applied at init: %s' % settings)
        # DEC-0276: what the last run heard. WeeWX says later which of it is archived
        # (genStartupRecords); the decoder needs the last frame of each transmitter now.
        self._clock = FrameClock()
        self._archive_interval = int(config_dict.get('StdArchive', {}).get('archive_interval', 300))
        frame_log = frame_log_path(stn_dict, config_dict)
        loginf('frame_log %s' % (frame_log or 'off'))
        if frame_log:
            self._frame_log = FrameLog(frame_log)
            self._old_frames = self._frame_log.frames
            for wall, mono, channel, payload in self._old_frames:
                if self._frame_is_ours(payload):
                    _last_frames[payload[0] & 0x7] = (wall, mono, channel)
        self._mgr = ProcManager()
        self._mgr.resume_hint = self._resume_hint
        self._mgr.startup(self.cmd, self.path, self.ld_library_path)

        # bind to new archive record events so that we can update the rf
        # stats on each archive record.
        if engine:
            self.bind(weewx.NEW_ARCHIVE_RECORD, self.new_archive_record)

    @staticmethod
    def ch_to_xmit(self, iss_channel, anemometer_channel, leaf_soil_channel,
                   temp_hum_1_channel, temp_hum_2_channel):
        transmitters = 0
        # Unlike the other 4 channels below, this one had no `!= 0` guard,
        # even though 0="not present" is documented as valid for iss_channel
        # too -- 1 << -1 raises ValueError and crashes startup (issue #221).
        if iss_channel != 0:
            transmitters += 1 << (iss_channel - 1)
        if anemometer_channel != 0:
            transmitters += 1 << (anemometer_channel - 1)
        if leaf_soil_channel != 0:
            transmitters += 1 << (leaf_soil_channel - 1)
        if temp_hum_1_channel != 0:
            transmitters += 1 << (temp_hum_1_channel - 1)
        if temp_hum_2_channel != 0:
            transmitters += 1 << (temp_hum_2_channel - 1)
        # program main.go reports the current msg count for the first 4 active transmitters
        # table self.stats['activeTrIds'] contain the transmitter ID's (range 0-7) of
        # the active transmitters.
        # This is used as a pointer to self.stats['loop_times'] in _update_summaries.
        mask = 1
        trIdCount = 0
        for i in range(0, 8):
            if transmitters & mask != 0:
                self.stats['activeTrIds'][trIdCount] = i
                self.stats['activeTrIdPtrs'][i] = trIdCount
                trIdCount = trIdCount + 1
            mask = mask << 1
        return transmitters, trIdCount

    def _apply_sensor_qc(self, data):
        """Decode-layer plausibility filter (DEC-0029): null RF-glitch values
        in `data` at the source, so every consumer (including the pre-QC
        loop-JSON feed) sees an honest null instead of a corrupt reading.
        Returns True when the whole frame was co-rejected (DEC-0054)."""
        qc, now = self._sensor_qc, self._clock.time()
        # Frame-level co-rejection pre-pass (DEC-0054): a bounds failure is
        # positive proof the frame is corrupt, and every weather field rides
        # the same 8-byte frame -- so null them all and move no baselines. A
        # delta trip never triggers this: a large step can be genuine
        # weather; an impossible value cannot.
        proofs = []
        for key in qc.limits:
            reason = qc.check_bounds(key, data.get(key))
            if reason is not None:
                log_qc_reject(key, data[key], reason)
                if not proofs:
                    proofs.append('bounds')
        # DEC-0203: a message type no transmitter sends is the same kind of
        # proof -- parse_raw has already logged which type it was.
        if data.get(IMPOSSIBLE_MSG_TYPE_KEY) is not None:
            proofs.append('message-type')
        if proofs:
            # The frame's own battery bit goes with it (DEC-0203).
            nulled = [k for k in FRAME_WEATHER_KEYS + FRAME_BATTERY_KEYS
                      if data.get(k) is not None]
            for k in nulled:
                data[k] = None                 # null-on-rejection, DEC-0006
            logerr("frame failed %s proof -- co-rejecting same-frame "
                   "fields: %s" %
                   (' + '.join(proofs), ', '.join(sorted(nulled))))
            if 'wind_speed' in data:
                qc.gust_support.note(None, self._clock.monotonic())   # received, not accepted
                qc.wind_hold.heard(self._clock.monotonic())
            return True
        # Every value is in bounds, so only the delta test is left to run.
        for key in qc.limits:
            if data.get(key) is None:
                continue
            _, reason = qc.check_delta(key, data[key], now)
            if reason is not None:
                log_qc_reject(key, data[key], reason)
                data[key] = None               # null-on-rejection, DEC-0006
                if key == 'wind_speed':
                    # the same-packet direction byte is equally suspect
                    data['wind_dir'] = None
        # Message 9's gust against the wind received so far, this frame's included
        # (DEC-0245). Not proof against the frame: only the gust goes.
        mono = self._clock.monotonic()
        if 'wind_speed' in data:
            self._hold_wind(data, mono)
        if data.get('wind_gust_10') is not None:
            reason = qc.gust_support.check(data['wind_gust_10'], mono)
            if reason is not None:
                logerr("wind_gust_10: rejecting implausible value %s (%s -- "
                       "bad station reading, not weather)" %
                       (data['wind_gust_10'], reason))
                data['wind_gust_10'] = None    # null-on-rejection, DEC-0006
        return False

    _late_wind = ()       # held readings now cleared, to publish (DEC-0259)

    def _hold_wind(self, data, now):
        """DEC-0259: hold a sharp rise until the station's next stored gust confirms or
        contradicts it. Readings to publish late wait in _late_wind for genLoopPackets."""
        hold, support = self._sensor_qc.wind_hold, self._sensor_qc.gust_support
        late = hold.expired(now)
        if data['wind_speed'] is None:          # rejected above
            hold.heard(now)
            support.note(None, now)
        else:
            speed = data['wind_speed']
            held, lone = hold.reading(data, now)
            if held:
                support.note_repeat(now)        # received; its speed counts once confirmed
                for k in WIND_KEYS:
                    if k in data:
                        data[k] = None
            else:
                support.note(speed, now)
            if lone is not None:
                self._log_lone_spike(lone)
        if data.get('wind_gust_10_raw') is not None:
            confirmed, dropped = hold.stored_gust(data['wind_gust_10_raw'], now)
            late += confirmed
            for e in dropped:
                logerr("wind_speed: rejecting implausible value %s (%s mph raw, but the station's "
                       "own strongest wind is %s mph raw -- damaged reading, not weather)" %
                       (e['wind_speed'], e['wind_speed_raw'], data['wind_gust_10_raw']))
        for e in late:
            support.note(e['wind_speed'], now)
            if e['lone']:
                self._log_lone_spike(e)
        self._late_wind = (*self._late_wind, *late)

    @staticmethod
    def _log_lone_spike(entry):
        loginf("wind_speed: lone spike of %.0f mph published; the readings on both sides are "
               "under %d%% of it (a gust, or a bad station reading)" %
               (entry['wind_speed'] / MPH_TO_MPS, WIND_HOLD_SHARE * 100))

    def _late_wind_packets(self):
        """The held readings now cleared, as wind-only packets stamped now: one confirmed
        after its archive record closed goes into the next (DEC-0259)."""
        late, self._late_wind = self._late_wind, ()
        for e in late:
            packet = {k: e[v] for k, v in self.sensor_map.items() if v in WIND_KEYS}
            packet['dateTime'] = int(self._clock.time() + 0.5)
            packet['usUnits'] = weewx.METRICWX
            yield packet

    def _data_to_packet(self, data):
        frame_corrupt = self._sensor_qc_enabled and self._apply_sensor_qc(data)
        packet = dict()
        # map sensor observations to database field names
        for k in self.sensor_map:
            if self.sensor_map[k] in data:
                packet[k] = data[self.sensor_map[k]]
        # convert the rain count to a rain delta measure (glitch-filtered, DEC-0021)
        if 'rain_count' in data:
            if frame_corrupt:
                # DEC-0054: the counter byte shares the proven-corrupt frame.
                # Do NOT resync last_rain_count to it -- the counter is
                # cumulative, so genuine tips still land in the next clean
                # frame's delta; resyncing to garbage would swallow or
                # invent them.
                logerr("rain: skipping counter from co-rejected frame "
                       "last=%s new=%s" %
                       (self.last_rain_count, data['rain_count']))
                packet['rain'] = None               # null-on-rejection, DEC-0006
            else:
                prev = self.last_rain_count
                anchor = self.last_accepted_rain_count
                tips, recovered = rain_tips_with_anchor(anchor, prev, data['rain_count'])
                mono = self._clock.monotonic()
                if (tips is not None and not recovered
                        and anchor is not None and anchor != prev):
                    # prev was rejected and this reading continues from it (DEC-0249)
                    elapsed = mono - self.last_accepted_rain_time
                    catch_up = rain_catch_up_tips(anchor, prev, data['rain_count'],
                                                  elapsed, mono - self.last_rain_time)
                    if catch_up is not None:
                        tips = catch_up
                        loginf("rain: counter move confirmed at %s after %s; booked %s tips "
                               "since last accepted %s, %.0f s ago" %
                               (data['rain_count'], prev, tips, anchor, elapsed))
                self.last_rain_count = data['rain_count']   # always resync, even on reject
                self.last_rain_time = mono
                if tips is None:                            # DEC-0021
                    logerr("rain: rejecting implausible counter delta last=%s new=%s "
                           "(RF glitch, not rain)" %
                           (prev, data['rain_count']))
                    packet['rain'] = None               # null-on-rejection, DEC-0006
                else:
                    self.last_accepted_rain_count = data['rain_count']
                    self.last_accepted_rain_time = mono
                    if recovered:                           # DEC-0218
                        loginf("rain: counter recovered to %s after rejected %s; "
                               "booked %s tips against last accepted %s" %
                               (data['rain_count'], prev, tips, anchor))
                    packet['rain'] = float(tips) * self.rain_per_tip
                if DEBUG_RAIN:
                    logdbg("rain=%s tips=%s last=%s new=%s" %
                           (packet.get('rain'), tips, prev, data['rain_count']))
        packet['dateTime'] = int(self._clock.time() + 0.5)
        packet['usUnits'] = weewx.METRICWX
        return packet

    def _cache_pending_freq_fields(self, data):
        """DEC-0024 Layer B (S43): stash a channel-hop packet's freqError{n}
        fields (if any -- the hop may not match the transmitter being
        tracked) so the next real DATA packet can carry them, instead of
        this dataless packet ever being yielded as a loop packet."""
        freq_fields = {k: v for k, v in data.items() if k.startswith('freqError')}
        if freq_fields:
            self._pending_freq_fields.update(freq_fields)

    def _merge_pending_freq_fields(self, data):
        """DEC-0024 Layer B (S43): ride any freqError fields cached from the
        last channel-hop packet in on this real DATA packet, then clear the
        cache -- each cached value rides exactly once."""
        if self._pending_freq_fields:
            data.update(self._pending_freq_fields)
            self._pending_freq_fields = {}

    def _init_stats(self):
        self.stats = {
            # theoretical loop times for 8 transmitter channels (plus 100.0 as dummy)
            'loop_times': [2.5625, 2.625, 2.6875, 2.75, 2.8125, 2.875, 2.9375, 3, 100.0],
            'activeTrIds': [9] * 8,    # 9 means: sensor not active
            'activeTrIdPtrs': [0] * 8, # pointer to active transmitter
            'curr_ts': 0,              # time stamp of current archive
            'last_ts': 0,              # time stamp of previous archive
            'curr_cnt': [0] * 4,       # received messages since startup at current archive
            'last_cnt': [0] * 4,       # received messages since startup at previous archive
            'max_count': [0] * 4,      # max to receive messages per transmitter current archive period
            'count': [0] * 4,          # received messages per transmitter current archive period
            'missed': [0] * 4,         # missed messages per transmitter current archive period
            # S120/#317: slot-count denominator. last_pkt_ts is the epoch of
            # the most recent accepted packet per transmitter, updated on
            # every packet (not just archive boundaries); prev_pkt_ts is
            # last_pkt_ts as of the previous archive boundary -- the baseline
            # _update_summaries diffs against. Both 0.0 means "no packet seen
            # yet for this transmitter since startup or the last counter reset".
            'last_pkt_ts': [0.0] * 4,
            'prev_pkt_ts': [0.0] * 4,
            # DEC-0264 (S241): the archive event fires about 15 s after the
            # record it closes, so counters read at the event booked that
            # much of the NEXT record into this one. `recent` holds each
            # packet not yet booked, as (arrival time, Go's counter), so
            # _update_summaries can cut at the record's own end. `tail` is
            # the missed slots after the last booked packet that the previous
            # record already counted; `asof_cnt` is Go's counter at the cut,
            # which _reset_stats takes as the next baseline.
            'recent': [[] for _ in range(4)],
            'tail': [0] * 4,
            'asof_cnt': [None] * 4,
            'pct_good': [None] * 4,    # percentage of good messages per transmitter
            'pct_good_all': None,      # percentage of good messages for all transmitters
            'dup_count': 0,            # DEC-0035 (S43): Go demodulator double-decodes this period
            'repeat_count': 0,         # DEC-0135 (S116): transmitter re-sent an unchanged payload
            'crc_fail': 0,             # #458: CRC-failing frames Go dropped this period
            'crc_near': 0,             # #458: of those, within 100 ms of an accepted frame
            'crc_slots': {},           # #458: failures per receiver hop slot this period
            'burst_copy': 0,           # #459: frames Go's burst gate dropped as a copy of an accepted one
            'burst_conflict': 0,       # #459: frames dropped as one of two distinct decodes in a block
            'offsched': 0,             # #536: frames Go's time gate dropped as off the transmitter's schedule
            'dup_gap_max': None}       # #459: largest duplicate-to-original gap this period, in samples

    def _reset_stats(self):
        self.stats['last_ts'] = self.stats['curr_ts']
        for i in range(0, 4):
            # DEC-0264: the baseline is the counter at the record's end, so a
            # packet that arrived after it is counted in the next record.
            asof = self.stats['asof_cnt'][i]
            self.stats['last_cnt'][i] = self.stats['curr_cnt'][i] if asof is None else asof
            self.stats['asof_cnt'][i] = None
            self.stats['pct_good'][i] = None
        self.stats['pct_good_all'] = None
        self.stats['dup_count'] = 0
        self.stats['repeat_count'] = 0
        self.stats['crc_fail'] = 0
        self.stats['crc_near'] = 0
        self.stats['crc_slots'] = {}
        self.stats['burst_copy'] = 0
        self.stats['burst_conflict'] = 0
        self.stats['offsched'] = 0
        self.stats['dup_gap_max'] = None

    def _update_stats(self, curr_cnt0, curr_cnt1, curr_cnt2, curr_cnt3):
        # update the statistics
        # save the message counts since startup
        new_cnt = [int(curr_cnt0), int(curr_cnt1), int(curr_cnt2), int(curr_cnt3)]
        # S120/#317: this packet belongs to whichever transmitter's
        # cumulative counter just changed -- compared, not just increased,
        # so a post-reset counter (which moves backward) is still detected.
        # The ISS clock is exact (S115), so recording the arrival wall-clock
        # time here is what lets _update_summaries count slots instead of
        # dividing by a jittery, floor-biased wall-clock period.
        now = self._clock.time()
        for i in range(0, 4):
            if new_cnt[i] != self.stats['curr_cnt'][i]:
                if self.stats['prev_pkt_ts'][i] == 0.0:
                    # first packet for this transmitter since startup or the
                    # last counter reset -- seed the baseline to this packet
                    # too, so the denominator starts counting from here.
                    self.stats['prev_pkt_ts'][i] = now
                    # #402: the count baseline starts at this packet too.
                    # Otherwise it sits in `count` while its slot never sits
                    # in the delta. At startup its count also includes
                    # packets Go counted but never emitted during init.
                    self.stats['last_cnt'][i] = new_cnt[i]
                self.stats['last_pkt_ts'][i] = now
                recent = self.stats['recent'][i]
                recent.append((now, new_cnt[i]))
                if len(recent) > RECENT_MAX:
                    # no archive event is draining the list: keep the newest
                    del recent[0]
            self.stats['curr_cnt'][i] = new_cnt[i]

    def _asof(self, i, record_ts):
        """Transmitter i as of the END of the record being closed (DEC-0264):
        the arrival time of its last packet, Go's counter at that packet, and
        the slots missed between that packet and the record's end.

        With no record time (an older caller, or a record with no dateTime)
        the cut is the archive event itself, which is what this driver did
        before S241."""
        st = self.stats
        recent = st['recent'][i]
        if record_ts is None:
            st['recent'][i] = []
            return st['last_pkt_ts'][i], st['curr_cnt'][i], 0
        # A loop packet's dateTime is its arrival time rounded to the second,
        # and WeeWX files it by that, so the record ending at T holds every
        # packet that arrived before T + 0.5 s.
        edge = record_ts + 0.5
        after = [e for e in recent if e[0] >= edge]
        before = [e for e in recent if e[0] < edge]
        st['recent'][i] = after
        if not after:
            last, cnt = st['last_pkt_ts'][i], st['curr_cnt'][i]
        elif before:
            last, cnt = before[-1]
        else:
            # every unbooked packet belongs to a later record
            last, cnt = st['prev_pkt_ts'][i], st['last_cnt'][i]
        tail = 0
        if 0.0 < last < edge:
            period = st['loop_times'][st['activeTrIds'][i]]
            tail = max(0, math.ceil((edge - last) / period) - 1)
            if after:
                # the slots between two packets are known exactly
                tail = min(tail, max(0, round((after[0][0] - last) / period) - 1))
        return last, cnt, tail

    def _update_summaries(self, record_ts=None):
        self.stats['curr_ts'] = int(time.time())
        asof = [self._asof(i, record_ts) for i in range(0, 4)]
        logdbg("ARCHIVE_STATS: last time: last_cnt[0-3]: %12d %8d %8d %8d %8d" % (self.stats['last_ts'], self.stats['last_cnt'][0], self.stats['last_cnt'][1], self.stats['last_cnt'][2], self.stats['last_cnt'][3]))
        logdbg("ARCHIVE_STATS: curr time: curr_cnt[0-3]: %12d %8d %8d %8d %8d" % (self.stats['curr_ts'], self.stats['curr_cnt'][0], self.stats['curr_cnt'][1], self.stats['curr_cnt'][2], self.stats['curr_cnt'][3]))
        # DEC-0035 (S43): a permanent, cheap counter, logged once per archive
        # period at INFO -- no debug mode required. Turns the S37 two-hour
        # debug expedition into a standing measurement of how often the Go
        # demodulator double-decodes a single RF burst.
        loginf("duplicate frames this period: %d" % self.stats['dup_count'])
        # DEC-0135 (S116): the other half of the pair. Before the Go time-gate,
        # these were counted as duplicates AND booked as misses; dup_count was
        # roughly 10x its true value and rxCheckPercent about 26 points under.
        loginf("repeat frames this period: %d" % self.stats['repeat_count'])
        # #458: the CRC failures Go used to drop uncounted. Measurement only --
        # nothing reads these to decide what is accepted. `near` is the share that
        # sits within 100 ms of an accepted frame: the corrupted-second-decode
        # signature of DEC-0033/DEC-0035.
        loginf("crc failures this period: %d (near an accepted frame: %d) slots: %s" % (
            self.stats['crc_fail'], self.stats['crc_near'],
            ",".join("%d:%d" % kv for kv in sorted(self.stats['crc_slots'].items())) or "-"))
        # #459 (DEC-0223): frames the burst gate dropped, and the largest gap
        # between an identical copy and its original -- the live check that real
        # copies sit far inside the gate's window (1,344 samples).
        loginf("burst copies this period: %d (conflicts: %d) largest duplicate gap: %s smp" % (
            self.stats['burst_copy'], self.stats['burst_conflict'],
            "-" if self.stats['dup_gap_max'] is None else self.stats['dup_gap_max']))
        # #536 (DEC-0229): frames the time gate dropped, each a noise decode that
        # would otherwise have cost 2 to 5 minutes of the station.
        loginf("off-schedule frames this period: %d" % self.stats['offsched'])
        # if not the first time since startup
        if self.stats['last_ts'] > 0:
            total_count = 0
            total_missed = 0
            total_max_count = 0
            # do for the first 4 active transmitters
            # Note: the stats of the 5th and more active transmitters are not calculated.
            for i in range(0, 4):
                # if this transmitter is active
                if self.stats['curr_cnt'][i] > 0:
                    # y is a pointer to the channel number of the active transmitters (9 means: not-active)
                    # the loop_time is different for each transmitter
                    x = self.stats['activeTrIds'][i]
                    last_pkt_ts, asof_cnt, tail = asof[i]
                    self.stats['asof_cnt'][i] = asof_cnt
                    self.stats['count'][i] = asof_cnt - self.stats['last_cnt'][i]
                    # test if not init (counters reset to zero)
                    if self.stats['count'][i] > 0:
                        # S120/#317: denominate by ISS slots between the
                        # first and last packet received THIS period, not by
                        # floor(wall-clock period / loop period) -- that
                        # floored a fractional slot count every period
                        # (+1.6 pts mean) and rode the archive event's 1 s
                        # jitter (up to +5 pts). The ISS clock is exact, so
                        # round() has no ambiguity, and count[i] <= max_count[i]
                        # holds by construction: one accepted packet per slot.
                        # That needs `count` and the delta to start from the
                        # same packet, which the seed and the skipped first
                        # boundary now keep (#402).
                        #
                        # DEC-0264: both ends are now the record's own. The
                        # slots after the last packet up to the record's end
                        # are missed slots of THIS record (`tail`), and the
                        # ones the previous record counted that way come off.
                        # A dead minute still writes no value and its slots
                        # still land on the record that hears the transmitter
                        # again, as before.
                        delta = last_pkt_ts - self.stats['prev_pkt_ts'][i]
                        slots = round(delta / self.stats['loop_times'][x])
                        owed = min(self.stats['tail'][i], max(0, slots - self.stats['count'][i]))
                        self.stats['max_count'][i] = slots - owed + tail
                        self.stats['prev_pkt_ts'][i] = last_pkt_ts
                        self.stats['tail'][i] = tail
                        if self.stats['max_count'][i] > 0:
                            self.stats['missed'][i] = self.stats['max_count'][i] - self.stats['count'][i]
                            self.stats['pct_good'][i] = 100.0 * self.stats['count'][i] / self.stats['max_count'][i]
                            # calculate the totals for all active transmitters
                            total_count = total_count + self.stats['count'][i]
                            total_missed = total_missed + self.stats['missed'][i]
                            total_max_count = total_max_count + self.stats['max_count'][i]
                    elif self.stats['count'][i] < 0:
                        # counter reset (child respawn, hot swap, stall
                        # restart): curr_cnt moved backward. This period is
                        # skipped (as before); also clear both timestamps so
                        # next period's baseline starts fresh at the first
                        # post-reset packet instead of spanning the reset.
                        self.stats['prev_pkt_ts'][i] = 0.0
                        self.stats['last_pkt_ts'][i] = 0.0
                        self.stats['recent'][i] = []
                        self.stats['tail'][i] = 0
                        self.stats['asof_cnt'][i] = None
                    # count[i] == 0: no packets past the baseline this period
                    # (RF-dead, or only the seed, #402), not a reset. Leave
                    # last_pkt_ts/prev_pkt_ts untouched so the next period's
                    # delta spans the full gap once reception resumes --
                    # max_count grows to match.
            # if there is a total
            # NOTE (S24, DEC-0024 review H2): this was previously also gated on
            # `self.stats['pct_good_all'] is not None`, but _init_stats and
            # _reset_stats set it to None every archive period, so that guard
            # could never pass -- pct_good_all stayed None forever and the
            # driver's own rxCheckPercent was never populated. total_max_count>0
            # already means real messages were received this period.
            if total_max_count > 0:
                self.stats['pct_good_all'] = 100.0 * total_count / total_max_count
                logdbg("ARCHIVE_STATS: total_max_count=%d total_count=%d total_missed=%d  pctGood=%6.2f" %
                    (total_max_count, total_count, total_missed, self.stats['pct_good_all']))
            # log the stats for each active transmitter and no-init-counters
            for i in range(0, 4):
                if self.stats['curr_cnt'][i] > 0 and self.stats['count'][i] > 0 and self.stats['pct_good'][i] is not None:
                    x = self.stats['activeTrIds'][i]
                    logdbg("ARCHIVE_STATS: station %d: max_count= %4d count=%4d missed=%4d pct_good=%6.2f" %
                        (i+1, self.stats['max_count'][i], self.stats['count'][i], self.stats['missed'][i], self.stats['pct_good'][i]))
        else:
            # #402: the first boundary after startup computes nothing, but
            # _reset_stats still moves last_cnt up to it. Move the slot
            # baseline with it, or the next delta spans two periods while
            # its count spans one.
            # DEC-0264: as of the record's end, like every later boundary.
            # The slots after that packet belong to the record skipped here.
            for i in range(0, 4):
                last_pkt_ts, asof_cnt, tail = asof[i]
                self.stats['prev_pkt_ts'][i] = last_pkt_ts
                self.stats['tail'][i] = tail
                if self.stats['curr_cnt'][i] > 0:
                    self.stats['asof_cnt'][i] = asof_cnt

    def new_archive_record(self, event):
        logdbg("new_archive_record")
        if self._live_from is not None:
            # DEC-0276: a record made of frames from before a restart says nothing about
            # reception. Nor does the one that holds the first live frame, as before.
            self.stats['last_ts'] = 0
            if event.record['dateTime'] + 0.5 > self._live_from:
                self._live_from = None
        # calculations per archive period
        self._update_summaries(event.record.get('dateTime'))  # calculate summaries
        # Store the summaries in the database
        # for the pct_good values in the DEFAULT_SENSOR_MAP
        if self.stats['pct_good_all'] is not None:
            # Store overal pct_good if value not None
            event.record['rxCheckPercent'] = self.stats['pct_good_all']
            # test if individual pct_good values have to be saved
            if self._save_pct_good_per_transmitter:
                for tr in range(0, 4):
                    data = 'pct_good_%s' % tr
                    for k in self.sensor_map:
                        # Test if sensor is in the sensor map. `data` is a
                        # plain string here ('pct_good_%s' % tr), not the
                        # packet dict -- equality, not substring containment,
                        # is what's meant (an empty-string or truncated
                        # sensor_map value would otherwise match every tr).
                        if self.sensor_map[k] == data:
                            if tr == 0 and self.tr_count > 1:
                                # When tr_count = 1 we don't store the pct_good of transmitter 1
                                # because the value is the same as in rxCheckPercent
                                event.record[k] = self.stats['pct_good'][tr]
                            if tr > 0 and tr <= self.tr_count:
                                # save pct_good for active transmitters (max=4)
                                event.record[k] = self.stats['pct_good'][tr]
        self._reset_stats()  # save current stats in last stats

    def closePort(self):
        self._mgr.shutdown()
        if self._frame_log:
            self._frame_log.close()

    @property
    def hardware_name(self):
        return 'Rtldavis'

    # ── Hot-swap control channel (S103, DEC-0117) ────────────────────────────
    def _read_hotswap_settings(self):
        """Read + validate the control file. Returns (settings_or_None, mtime).

        An absent file is the normal idle state, not an error: the feature can
        be configured on with nothing ever written to the path.
        """
        try:
            mtime = os.stat(self._hotswap_path).st_mtime
        except OSError:
            return None, None
        try:
            with open(self._hotswap_path, 'r') as f:
                return parse_hotswap_control(f.read()), mtime
        except (OSError, ValueError) as e:
            logerr("HOTSWAP rejected %s: %s" % (self._hotswap_path, e))
            self._write_hotswap_ack(None, "rejected: %s" % e)
            return None, mtime

    def _write_hotswap_ack(self, settings, status, gap=None):
        """Publish what actually happened, atomically.

        The harness must be able to CONFIRM a swap took rather than assume it
        (GOTCHAS §4). The respawn gap is recorded because how fast the RTL-SDR
        device re-opens after a deliberate SIGKILL has never been measured
        under normal conditions -- this makes the feature self-measuring in
        production instead of leaving that a known-unknown.
        """
        if not self._hotswap_ack_path:
            return
        lines = ["status = %s" % status, "at = %d" % int(time.time())]
        for key in sorted(settings or {}):
            lines.append("%s = %d" % (key, settings[key]))
        if gap is not None:
            lines.append("respawn_gap_s = %.2f" % gap)
        lines.append("cmd = %s" % self.cmd)
        tmp = self._hotswap_ack_path + '.tmp'
        try:
            with open(tmp, 'w') as f:
                f.write("\n".join(lines) + "\n")
            os.replace(tmp, self._hotswap_ack_path)
        except OSError as e:
            logerr("HOTSWAP ack write failed: %s" % e)

    def _maybe_hotswap(self):
        """Poll the control file; respawn the child if it asks for a change.

        Returns True if the child was respawned -- the caller MUST then reset
        its stall-watchdog state, because those counters are locals in
        genLoopPackets and a respawned child starts its init period from
        scratch. Returns True on a rolled-back swap too: the child was still
        replaced, so the reset is owed either way.
        """
        if not self._hotswap_path:
            return False
        try:
            mtime = os.stat(self._hotswap_path).st_mtime
        except OSError:
            return False
        if mtime == self._hotswap_mtime:
            return False
        self._hotswap_mtime = mtime
        settings, _ = self._read_hotswap_settings()
        if not settings:
            return False          # rejected; _read_hotswap_settings logged it
        new_cmd = apply_hotswap_settings(self.cmd, settings)
        if new_cmd == self.cmd:
            loginf("HOTSWAP no-op: %s already running" % settings)
            self._write_hotswap_ack(settings, "no-op")
            return False
        prev_cmd = self.cmd
        self._hop_channel = None
        loginf("HOTSWAP %s -- respawning child" % settings)
        started = time.monotonic()
        self._mgr.shutdown()
        try:
            self._mgr.startup(new_cmd, self.path, self.ld_library_path)
            self.cmd = new_cmd
        except Exception as e:
            # A bad value must not cost us the receiver. Put the last
            # known-good command back before giving up -- losing the child
            # over a rejected gain is the failure class this feature exists
            # to retire, not one to reintroduce. If the rollback ALSO fails,
            # its WeeWxIOError propagates, which is the pre-existing behavior.
            logerr("HOTSWAP startup failed (%s) -- rolling back to: %s"
                   % (e, prev_cmd))
            self._mgr.startup(prev_cmd, self.path, self.ld_library_path)
            self._write_hotswap_ack(settings, "rollback: %s" % e)
            return True
        gap = time.monotonic() - started
        loginf("HOTSWAP applied %s in %.2fs" % (settings, gap))
        self._write_hotswap_ack(settings, "applied", gap)
        return True

    # Go's last rx_stats line and when it was read, on the monotonic clock (DEC-0267);
    # None until this decoder prints one.
    _rx_stats = None
    _rx_stats_at = 0

    def _note_rx_stats(self, _line):
        _rx = parse_rx_stats(_line)
        if _rx is not None:
            self._rx_stats, self._rx_stats_at = _rx, time.monotonic()

    def _silence_label(self, now):
        return silence_label(self._rx_stats, now - self._rx_stats_at)

    def _tally_stderr_line(self, _line):
        """Book one raw Go stderr line into this archive period's counters
        and debug sample; summarized by _update_summaries()."""
        if self._stderr_sample_count < 20:
            # bounded startup sample; debug_rtld=2 (S24 M3)
            dbg_rtld(2, "RAW_RTL_STDERR_SAMPLE: %s" % _line.strip())
            self._stderr_sample_count += 1
        if "Hop:" in _line or "ChannelIdx:" in _line:
            # per-hop line -- gated at debug_rtld=3 so it no longer
            # floods weewx.log at INFO on every freq-hop (S24 M3).
            dbg_rtld(3, "RAW_RTL_HOP: %s" % _line.strip())
        if "duplicate packet:" in _line:
            # DEC-0035 (S43): Go's own dedup log -- the demodulator
            # double-decoded one RF burst. Counted unconditionally
            # (no debug gate).
            self.stats['dup_count'] += 1
        _crc = parse_crc_stats(_line)
        if _crc is not None:
            # #458: Go's once-a-minute CRC-failure summary, summed
            # into this archive period.
            self.stats['crc_fail'] += _crc[0]
            self.stats['crc_near'] += _crc[1]
            self.stats['offsched'] += _crc[2]
            for _slot, _n in _crc[3].items():
                self.stats['crc_slots'][_slot] = self.stats['crc_slots'].get(_slot, 0) + _n
        _burst = parse_burst_line(_line)
        if _burst is not None:
            # #459 (DEC-0223): the burst gate's drops are rare (about
            # one a week), so each is logged with its bytes; they show
            # which copy of a burst was the corrupt one.
            if _burst[0] == 'duplicate':
                if self.stats['dup_gap_max'] is None or _burst[1] > self.stats['dup_gap_max']:
                    self.stats['dup_gap_max'] = _burst[1]
            else:
                self.stats['burst_' + _burst[0]] += 1
                loginf("Go burst gate dropped a frame: %s" % _line.strip())
        self._note_rx_stats(_line)
        _miss = parse_miss_diag(_line)
        if _miss is not None:
            # DEC-0267: one line per missed packet, with Go's numbers so a cause can be
            # judged again later.
            loginf("Missed a packet: %s (%s)" % (miss_cause(_miss), _line[_line.index("id="):].strip()))
        if "dongle: " in _line:
            # DEC-0235: which dongle the decoder opened (once per start), a warning
            # when the choice could change, or why it could not open one.
            loginf("Go %s" % _line.strip())
        if STREAM_LOST_MARK in _line:
            # DEC-0258: the decoder is alive but will never send another sample.
            logerr("the dongle's sample stream ended (USB, not RF): %s; ending the decoder"
                   % _line.strip())
            self._mgr.end_child()
        if "offschedule packet:" in _line:
            # #536 (DEC-0229): rare, under one a day, so each is logged with its
            # bytes and offset. The count comes from the crc_stats line above.
            loginf("Go time gate dropped a frame: %s" % _line.strip())
        if "resume: " in _line:
            # DEC-0276: whether the decoder went on from the last run's frames, and how far
            # off the first one was.
            loginf("Go %s" % _line.strip())
        if "reanchor packet:" in _line:
            # DEC-0265: the gate saw two off-schedule frames one or more whole
            # periods apart and moved the schedule to them. Rare, and each one
            # means the decoder's clock or the station's timing moved, so it is
            # logged with its bytes and offset. The frame itself follows as an
            # ordinary data line.
            loginf("Go time gate moved the schedule: %s" % _line.strip())
        if "repeat packet:" in _line:
            # DEC-0135 (S116): Go accepted an identical payload that
            # arrived a full loop period later -- a real transmission
            # whose bytes happened not to change. Counted here so the
            # transmitter's repeat fraction stays a standing
            # measurement; genLoopPackets suppresses the packet itself.
            self.stats['repeat_count'] += 1

    # ── What a restart loses (DEC-0276) ──────────────────────────────────────
    _clock = FrameClock()
    _archive_interval = 300
    _frame_log = None
    _old_frames = ()            # the last run's frames, until genStartupRecords takes them
    _hop_channel = None         # the channel the decoder listens on
    _outbox = ()                # packets for WeeWX: (packet, whether it is live)
    _replay_record = None       # start of the record of the last replayed packet; 0 = none
                                # sent yet, None = no replay
    _live_from = None           # after a replay: time of the first live frame (inf = none yet)

    def _active_ids(self):
        return [i for i in self.stats['activeTrIds'] if i != 9]

    def _resume_hint(self):
        return resume_hint(_last_frames, self._active_ids(), time.time(), time.monotonic())

    def _frame_is_ours(self, payload):
        """Whether the eight bytes are a sound frame of an active transmitter."""
        try:
            PacketFactory._check_crc([chr(b) for b in payload])
        except ValueError:
            return False
        return payload[0] & 0x7 in self._active_ids()

    def _keep_frame(self, payload, wall, mono):
        """Remember a live frame for the next decoder and the next run. PAYLOAD is hex."""
        _last_frames[int(payload[1], 16) & 0x7] = (wall, mono, self._hop_channel)
        if self._frame_log:
            self._frame_log.append(wall, mono, self._hop_channel, payload)
        if self._live_from == float('inf'):
            self._live_from = wall

    def genStartupRecords(self, since_ts):
        """WeeWX asks at its start for the records after SINCE_TS, the last one it has. A Davis
        transmitter keeps none, so there are none to give. But this is where the driver learns
        which of the last run's frames were archived, and it sends the others as loop packets."""
        try:
            self._replay(since_ts or 0)
        except Exception as e:
            if type(e).__name__ == 'Terminate':     # weewxd's stop signal
                raise
            # The frames stay in the file, so an error here would come back at every start.
            logerr("replay: failed (%r); starting without the last run's frames" % e)
            self._outbox, self._replay_record, self._live_from = (), None, None
            self._forget_rain()
        return iter(())

    def _forget_rain(self):
        self.last_rain_count = self.last_accepted_rain_count = None
        self.last_rain_time = self.last_accepted_rain_time = None

    def _replay(self, since_ts):
        """Take the last run's frames through the checks, each at its own time, so that rain, wind
        and gust go on where they were. What belongs after SINCE_TS goes to the outbox."""
        global _quiet
        old, self._old_frames = self._old_frames, ()
        wall, mono = time.time(), time.monotonic()
        frames = []
        for f_wall, f_mono, _channel, payload in old:
            age = frame_age(f_wall, f_mono, wall, mono)
            # a time still to come means the host's clock was wrong then or is wrong now
            if age >= 0 and f_wall < wall + 1 and self._frame_is_ours(payload):
                frames.append((f_wall, mono - age, payload))
        if not frames:
            return
        packets = []
        _quiet = True
        try:
            for f_wall, f_mono, payload in frames:
                with self._clock.at(f_wall, f_mono):
                    packets += self._frame_to_packets(self.parse_raw(self, bytearray(payload)))
            last_wall, last_mono, _payload = frames[-1]
            if mono - last_mono > WIND_HOLD_S and self._sensor_qc_enabled:
                # Nobody will confirm a reading held at the end (DEC-0259). It belongs to the
                # minute it was heard in, not to the one after the gap.
                self._late_wind = self._sensor_qc.wind_hold.expired(float('inf'))
                with self._clock.at(last_wall, last_mono):
                    packets += self._late_wind_packets()
        finally:
            _quiet = False
        last_record = startOfInterval(int(last_wall + 0.5), self._archive_interval) + self._archive_interval
        if mono - last_mono > RESUME_MAX_AGE_S or since_ts > last_record:
            # Too old, or the database goes on after the last frame: another driver, or this one
            # without its file, was here since and has counted the rain (DEC-0278).
            self._forget_rain()
        packets = [p for p in packets if p['dateTime'] > since_ts]
        loginf("replay: %d frames of the last run, the newest %.0f s old; %d packets were not "
               "archived and are sent again" % (len(frames), mono - last_mono, len(packets)))
        if packets:
            self._outbox = tuple((p, False) for p in packets)
            self._replay_record, self._live_from = 0, float('inf')

    def _frame_to_packets(self, data):
        """The loop packets of one decoded frame, read at self._clock's time: none when it
        repeats the last reading."""
        # DEC-0135 (S116): the ISS re-sends unchanged data, and a repeat carries no
        # information: forwarding it would add ~37% loop packets, InfluxDB points and
        # loop-JSON writes for nothing. dedup_key leaves out Go's message counters,
        # which advance on every packet and made this comparison always true.
        # _update_stats has consumed them already, so the metric is not touched.
        pkt_key = dedup_key(data)
        if pkt_key == self._last_pkt:
            # Its wind still counts as received (DEC-0245).
            if 'wind_speed' in data and self._sensor_qc_enabled:
                self._sensor_qc.gust_support.note_repeat(self._clock.monotonic())
                self._sensor_qc.wind_hold.heard(self._clock.monotonic())
            dbg_parse(3, "ignoring repeat packet %s" % pkt_key)
            return []
        self._last_pkt = pkt_key
        packet = self._data_to_packet(data)
        return [*self._late_wind_packets(), packet]

    def _send(self):
        """Yield the outbox. Each packet leaves it first: WeeWX drops this generator at the end
        of a record, whatever is left, and asks for a new one.

        WeeWX 5.0 holds two records open and loses the older one when a third begins, so
        during a replay every record is closed as soon as a packet of the next one is in,
        up to the record that is not over yet. BreakLoop is how WeeWX's own services do that."""
        while self._outbox:
            (packet, live), self._outbox = self._outbox[0], self._outbox[1:]
            ended = False
            if self._replay_record is not None:
                record = startOfInterval(packet['dateTime'], self._archive_interval)
                ended = self._replay_record not in (0, record)
                over = record + self._archive_interval <= time.time()
                self._replay_record = record if over or not live else None
            dbg_parse(3, "pkt= %s" % packet)
            yield packet
            if ended:
                raise weewx.engine.BreakLoop()

    def genLoopPackets(self):
        yield from self._send()     # a replay, or what the last record's end left over
        # Self-classification state (S73, ws.5): raw stderr lines and hop-only
        # packets seen since the last real DATA packet, plus drought pacing.
        # Every wait here is measured on the monotonic clock (DEC-0280): a host that
        # sets its clock, as a Raspberry Pi does after each boot, has not been silent.
        time_last_received = time_last_data = time.monotonic()
        raw_since_data = hop_since_data = 0
        drought_logged = float('-inf')
        # change the presentation of the FrequencyErrors of the transmitters
        #  each period
        periodShowOneTransm = 2*24*3600  # 2 days
        self.transm_to_store = None  # forces the first loop pass to log below

        # INIT_GRACE_S until the first packet after a start or a hot swap, then
        # STALL_TIMEOUT_S once anything is received (#456; see INIT_GRACE_S).
        stall_timeout = INIT_GRACE_S

        while self._mgr.running():
            # Hot-swap poll (S103, DEC-0117). This runs about every 10s on its
            # own -- get_stderr() below budgets 10s per pass -- so no thread or
            # signal handler is needed. Resetting the watchdog state here is
            # not optional: a respawned child restarts its init period (US:
            # up to ~150s, INIT_GRACE_S) and would otherwise be judged against a time_last_received
            # inherited from before the swap.
            if self._maybe_hotswap():
                time_last_received = time_last_data = time.monotonic()
                raw_since_data = hop_since_data = 0
                self._rx_stats = None
                stall_timeout = HOTSWAP_GRACE_S
                continue
            # the stalled timeout must be greater than the init period, so it
            # starts at INIT_GRACE_S (see there for the measured init times)
            _now = time.monotonic()
            # Recomputed every iteration (a few integer ops -- the loop
            # already blocks up to 10s per get_stderr() call, so this is
            # not a meaningful cost) so the rotation actually happens
            # while the driver keeps running, not only across a process
            # restart.
            rel_transm_to_store = int(((int(time.time())-(3*3600)) % (periodShowOneTransm * self.tr_count)) / periodShowOneTransm)
            new_transm_to_store = self.stats['activeTrIds'][rel_transm_to_store]
            if new_transm_to_store != self.transm_to_store:
                dbg_parse(1, "Number of transmitters: %s, store freqError data for transmitter with ID=%s" % (self.tr_count, new_transm_to_store))
            self.transm_to_store = new_transm_to_store
            if _now - time_last_received > stall_timeout:
                # Classify before raising (S73, ws.5; the label is DEC-0267's).
                # The tail is read first: after a pause of the whole host it can
                # hold the rx_stats line that says so.
                _tail = self._mgr.drain_stderr(10)
                for _dw in _tail:
                    self._note_rx_stats(_dw)
                logerr(ProcManager.stall_diagnosis(raw_since_data, hop_since_data,
                                                   self._silence_label(_now)))
                for _dw in _tail:
                    loginf("STALL DIAGNOSIS stderr tail: %s" % _dw)
                raise weewx.WeeWxIOError("rtldavis process stalled")
            if ProcManager.drought_due(_now, time_last_data, drought_logged,
                                       ProcManager.DROUGHT_S):
                drought_logged = _now
                loginf("DATA DROUGHT: raw_stderr_lines=%d hop_packets=%d "
                       "since last data packet %ds ago -- decoder alive; %s"
                       % (raw_since_data, hop_since_data,
                          _now - time_last_data, self._silence_label(_now)))
            # program main.go writes its data to stderr
            for lines in self._mgr.get_stderr():
                payload = None
                for _line in lines:
                    raw_since_data += 1
                    self._tally_stderr_line(_line)
                    _hop = CHANNELPacket.PATTERNv12.search(_line)
                    if _hop:
                        self._hop_channel = int(_hop.group(1))
                    _frame = DATAPacket.PAYLOAD.search(_line)
                    if _frame:
                        payload = _frame.group(1)
                for data in PacketFactory.create(self, lines):
                    if data:
                        time_last_received = time.monotonic()
                        note_packet_received()    # DEC-0237
                        # The child is alive and emitting -- any post-swap
                        # grace has served its purpose (S103, DEC-0117).
                        stall_timeout = STALL_TIMEOUT_S
                        if 'curr_cnt0' not in data:
                            hop_since_data += 1
                            # DEC-0024 Layer B (S43): a channel-hop packet --
                            # dateTime + usUnits, and freqError{n} when this
                            # hop matches the transmitter being tracked.
                            # Publishing this as its own loop packet is what
                            # inflated reception/publish counts ~1.6x
                            # (measured S21). Cache it for the next real DATA
                            # packet instead of yielding a standalone one.
                            self._cache_pending_freq_fields(data)
                            continue
                        # A real DATA packet -- reset the classification
                        # counters (S73, ws.5).
                        time_last_data = time_last_received
                        raw_since_data = hop_since_data = 0
                        # One time for the file, the checks and the packet (DEC-0276):
                        # a replay must put the frame in the same record. So it is
                        # rounded as the file holds it.
                        wall, mono = round(time.time(), 3), time.monotonic()
                        if payload:
                            self._keep_frame(payload, wall, mono)
                        with self._clock.at(wall, mono):
                            self._update_stats(data['curr_cnt0'], data['curr_cnt1'], data['curr_cnt2'], data['curr_cnt3'])
                            self._merge_pending_freq_fields(data)
                            packets = self._frame_to_packets(data)
                        self._outbox = (*self._outbox, *((p, True) for p in packets))
                        yield from self._send()
                    elif lines:
                        # NOTE (S24 L6): effectively unreachable -- PacketFactory
                        # .create() drains `lines` to empty before this loop ends,
                        # so `lines` is falsy here. Kept as a defensive log.
                        loginf("missed (unparsed): %s" % lines)
        else:
            # S62: was `logerr("err: %s" % self._mgr.get_stderr())`, which
            # formatted the GENERATOR's repr -- the log line read
            # "<generator object ProcManager.get_stderr at 0x...>" and the
            # real stderr was never read. Iterating it would not have helped
            # either; see drain_stderr(). ERR-0005.
            _err = self._mgr.drain_stderr()
            if _err:
                logerr("rtldavis exited; last stderr: %s" % " | ".join(_err))
            else:
                logerr("rtldavis exited with no stderr captured")
            # DEC-0237: the Nth decoder exit with no packet between them is a lost
            # dongle, not a glitch. Exit the container; weewxd's retry cannot help.
            _exits = note_decoder_exit()
            _limit = exit_after_limit(os.environ.get('RTLDAVIS_EXIT_AFTER'))
            if _limit and _exits >= _limit:
                logerr("rtldavis exited %d times in a row with no packet between them "
                       "(RTLDAVIS_EXIT_AFTER=%d): the dongle is probably gone; exiting "
                       "so the container is recreated with fresh device nodes"
                       % (_exits, _limit))
                raise RtldavisDecoderFatal("rtldavis process exited %d times in a row"
                                           % _exits)
            raise weewx.WeeWxIOError("rtldavis process is not running")

    # NOTE (S24 L5): parse_raw, parse_text, and ch_to_xmit are declared
    # @staticmethod yet take `self` explicitly and are called X.parse_raw(self,
    # pkt). The driver instance is passed by hand -- misleading but intentional;
    # documented here rather than restructured (No-Rewrite, DEC-0014).
    @staticmethod
    def parse_raw(self, pkt):
        data = dict()
        data['channel'] = (pkt[0] & 0x7) + 1
        battery_low = (pkt[0] >> 3) & 0x1
        if data['channel'] == self.channels['iss']or data['channel'] == self.channels['anemometer'] \
                or data['channel'] == self.channels['temp_hum_1']or data['channel'] == self.channels['temp_hum_2']:
            if data['channel'] == self.channels['iss']:
                data['bat_iss'] = battery_low
            elif data['channel'] == self.channels['anemometer']:
                data['bat_anemometer'] = battery_low
            elif data['channel'] == self.channels['temp_hum_1']:
                data['bat_th_1'] = battery_low
            else:
                data['bat_th_2'] = battery_low
            # Each data packet of iss or anemometer contains wind info,
            # but it is only valid when received from the channel with
            # the anemometer connected
            # message examples:
            # 51 06 B2 FF 73 00 76 61
            # E0 00 00 4E 05 00 72 61 (no sensor)
            if data['channel'] == self.channels['wind_channel']:
                wind_speed_raw = pkt[1]
                wind_dir_raw = pkt[2]
                # Calm-air gate: raw speed <= 2 with dir == 0 is the 6410 hall
                # effect sensor floor (EC table has zero correction for raw 1-2;
                # calc_wind_speed_ec returns raw unchanged for raw_mph < 3).
                # Null both fields rather than recording a false 2 mph from north.
                if wind_speed_raw <= 2 and wind_dir_raw == 0:
                    # Calm air: sensor floor, not real wind. Write explicit 0 so
                    # charts stay continuous, but null direction (no direction when calm).
                    data['wind_speed'] = 0.0
                    data['wind_speed_ec'] = 0
                    data['wind_speed_raw'] = wind_speed_raw
                    data['wind_dir'] = None
                elif not(wind_speed_raw == 0 and wind_dir_raw == 0):
                    """ The elder Vantage Pro and Pro2 stations measured
                    the wind direction with a potentiometer. This type has
                    a fairly big dead band around the North. The Vantage
                    Vue station uses a hall effect device to measure the
                    wind direction. This type has a much smaller dead band,
                    so there are two different formulas for calculating
                    the wind direction. To be able to select the right
                    formula the Vantage type must be known.
                    anemometer_type picks the formula (DEC-0255): vp2, the
                    default, the traditional 'pro' one; vue, the Vue one.
                    """
                    dbg_parse(2, "wind_speed_raw=%03x wind_dir_raw=0x%03x" %
                              (wind_speed_raw, wind_dir_raw))

                    # Vantage Pro and Pro2
                    if wind_dir_raw == 0:
                        wind_dir_pro = 5.0
                    elif wind_dir_raw == 255:
                        wind_dir_pro = 355.0
                    else:
                        wind_dir_pro = 9.0 + (wind_dir_raw - 1) * 342.0 / 253.0

                    # Vantage Vue
                    wind_dir_vue = wind_dir_raw * 1.40625 + 0.3

                    if getattr(self, 'anemometer_type', 'vp2') == 'vue':
                        # no Envoy correction, and the Vue vane's own formula
                        wind_speed_ec = wind_speed_raw
                        wind_dir = wind_dir_vue
                    else:
                        # wind error correction is by raw byte values
                        wind_speed_ec = round(calc_wind_speed_ec(wind_speed_raw, wind_dir_raw))
                        wind_dir = wind_dir_pro

                    data['wind_speed_ec'] = wind_speed_ec
                    data['wind_speed_raw'] = wind_speed_raw
                    data['wind_dir'] = wind_dir
                    data['wind_speed'] = wind_speed_ec * MPH_TO_MPS
                    dbg_parse(2, "WS=%s WD=%s WS_raw=%s WS_ec=%s WD_raw=%s WD_pro=%s WD_vue=%s" %
                              (data['wind_speed'], data['wind_dir'],
                               wind_speed_raw, wind_speed_ec,
                               wind_dir_raw if wind_dir_raw <= 180 else 360 - wind_dir_raw,
                               wind_dir_pro, wind_dir_vue))

            # data from both iss sensors and extra sensors on
            # Anemometer Transport Kit
            message_type = (pkt[0] >> 4 & 0xF)
            if message_type == 2:
                # supercap voltage (Vue only) max: 0x3FF (1023)
                # message example:
                # 20 04 C3 D4 C1 81 89 EE
                """When the raw values are divided by 300 the maximum
                voltage of the super capacitor will be about 2.8 V. This
                is close to its maximum operating voltage of 2.7 V
                """
                supercap_volt_raw = ((pkt[3] << 2) + (pkt[4] >> 6)) & 0x3FF
                if supercap_volt_raw != 0x3FF:
                    data['supercap_volt'] = supercap_volt_raw / 300.0
                    dbg_parse(2, "supercap_volt_raw=0x%03x value=%s" %
                              (supercap_volt_raw, data['supercap_volt']))
            elif message_type == 3:
                # unknown message type
                # message examples:
                # TODO
                # TODO (no sensor)
                dbg_parse(1, "unknown message with type=0x03; "
                          "pkt[3]=0x%02x pkt[4]=0x%02x pkt[5]=0x%02x"
                          % (pkt[3], pkt[4], pkt[5]))
            elif message_type == 4:
                # uv
                # message examples:
                # 40 00 00 12 45 00 B5 2A
                # 41 00 DE FF C3 00 A9 8D (no sensor)
                uv_raw = ((pkt[3] << 2) + (pkt[4] >> 6)) & 0x3FF
                if uv_raw != 0x3FF:
                    data['uv'] = uv_raw / 50.0
                    dbg_parse(2, "uv_raw=%04x value=%s" %
                              (uv_raw, data['uv']))
            elif message_type == 5:
                # rain rate
                # message examples:
                # 50 00 00 FF 75 00 48 5B (no rain)
                # 50 00 00 FE 75 00 7F 6B (light_rain)
                # 50 00 00 1B 15 00 3F 80 (heavy_rain)
                # 51 00 DB FF 73 00 11 41 (no sensor)
                """ The published rain_rate formulas differ from each
                other. For both light and heavy rain we like to know a
                'time between tips' in s. The rain_rate then would be:
                3600 [s/h] / time_between_tips [s] * 0.2 [mm] = xxx [mm/h]
                """
                time_between_tips_raw = ((pkt[4] & 0x30) << 4) + pkt[3]  # typical: 64-1022
                dbg_parse(2, "time_between_tips_raw=%03x (%s)" %
                          (time_between_tips_raw, time_between_tips_raw))
                if data['channel'] == self.channels['iss']: # rain sensor is present
                    rain_rate = None
                    if time_between_tips_raw == 0x3FF:
                        # no rain
                        rain_rate = 0
                        dbg_parse(3, "no_rain=%s mm/h" % rain_rate)
                    elif time_between_tips_raw == 0:
                        # Distinct from the 0x3FF no-rain sentinel above --
                        # both the heavy- and light-rain branches below
                        # divide by this, which crashes the driver on a
                        # value 0 tip interval instead of degrading like
                        # every other malformed-input case (issue #221).
                        logerr("rain-rate decode: implausible "
                               "time_between_tips_raw=0, skipping rain_rate")
                    elif pkt[4] & 0x40 == 0:
                        # heavy rain. typical value:
                        # 64/16 - 1020/16 = 4 - 63.8 (180.0 - 11.1 mm/h)
                        time_between_tips = time_between_tips_raw / 16.0
                        rain_rate = 3600.0 / time_between_tips * self.rain_per_tip
                        dbg_parse(2, "heavy_rain=%s mm/h, time_between_tips=%s s" %
                                  (rain_rate, time_between_tips))
                    else:
                        # light rain. typical value:
                        # 64 - 1022 (11.1 - 0.8 mm/h)
                        time_between_tips = time_between_tips_raw
                        rain_rate = 3600.0 / time_between_tips * self.rain_per_tip
                        dbg_parse(2, "light_rain=%s mm/h, time_between_tips=%s s" %
                                  (rain_rate, time_between_tips))
                    data['rain_rate'] = rain_rate
            elif message_type == 6:
                # solar radiation
                # message examples
                # 61 00 DB 00 43 00 F4 3B
                # 60 00 00 FF C5 00 79 DA (no sensor)
                sr_raw = ((pkt[3] << 2) + (pkt[4] >> 6)) & 0x3FF
                if sr_raw < 0x3FE:
                    data['solar_radiation'] = sr_raw * 1.757936
                    dbg_parse(2, "solar_radiation_raw=0x%04x value=%s"
                              % (sr_raw, data['solar_radiation']))
            elif message_type == 7:
                # solar cell output / solar power (Vue only)
                # message example:
                # 70 01 F5 CE 43 86 58 E2
                """When the raw values are divided by 300 the voltage comes
                in the range of 2.8-3.3 V measured by the machine readable
                format
                """
                solar_power_raw = ((pkt[3] << 2) + (pkt[4] >> 6)) & 0x3FF
                if solar_power_raw != 0x3FF:
                    data['solar_power'] = solar_power_raw / 300.0
                    dbg_parse(2, "solar_power_raw=0x%03x solar_power=%s"
                              % (solar_power_raw, data['solar_power']))
            elif message_type == 8:
                # outside temperature
                # message examples:
                # 80 00 00 33 8D 00 25 11 (digital temp)

                # 81 00 00 59 45 00 A3 E6 (analog temp)
                # 81 00 DB FF C3 00 AB F8 (no sensor)
                temp_raw = (pkt[3] << 4) + (pkt[4] >> 4)  # 12-bits temp value
                if temp_raw not in (0xFFC, 0xFF8):
                    if pkt[4] & 0x8:
                        # digital temp sensor -- the 12-bit field is SIGNED
                        # (two's complement). Decoding it unsigned made every
                        # sub-0 F reading come back as ~+400 F, which trips the
                        # SensorQC -40..65 C bounds and (since DEC-0054) co-rejects
                        # the whole frame -- so a genuine cold snap would have
                        # blinded the station for its duration.
                        # NB: this deviates by one LSB from weewx-meteostick's
                        # -(temp_raw ^ 0xFFF), which is ONE's complement: it maps
                        # both 0xFFF and 0x000 to 0.0 F and cannot represent
                        # -0.1 F. Subtracting 4096 is the true two's complement
                        # and keeps the truncation bias uniform across zero.
                        if temp_raw & 0x800:
                            temp_f = (temp_raw - 0x1000) / 10.0
                        else:
                            temp_f = temp_raw / 10.0
                        temp_c = weewx.wxformulas.FtoC(temp_f) # C
                        dbg_parse(2, "digital temp_raw=0x%03x temp_f=%s temp_c=%s"
                                  % (temp_raw, temp_f, temp_c))
                    else:
                        # analog sensor (thermistor)
                        temp_raw /= 4  # 10-bits temp value
                        temp_c = calculate_thermistor_temp(temp_raw)
                        dbg_parse(2, "thermistor temp_raw=%s temp_c=%s"
                                  % (temp_raw, temp_c))
                    # A failed thermistor decode is no reading (DEC-0247), never a
                    # default temperature.
                    if temp_c is None:
                        pass
                    elif data['channel'] == self.channels['temp_hum_1']:
                        data['temp_1'] = temp_c
                    elif data['channel'] == self.channels['temp_hum_2']:
                        data['temp_2'] = temp_c
                    else:
                        data['temperature'] = temp_c
            elif message_type == 9:
                # 10-min average wind gust
                # message examples:
                # 91 00 DB 00 03 0E 89 85
                # 90 00 00 00 05 00 31 51 (no sensor)
                gust_raw = pkt[3]  # mph
                gust_index_raw = pkt[5] >> 4    # its age, in 20-packet periods
                gust_sector_raw = pkt[5] & 0xF  # its direction: raw byte >> 4
                if data['channel'] == self.channels['wind_channel']:
                    data['wind_gust_10_raw'] = gust_raw     # for WindHold (DEC-0259); not mapped
                # Only the channel that carries the wind (DEC-0247, like message 1
                # above): an ISS with a separate anemometer, or any other
                # transmitter, does not own this gust.
                if (data['channel'] == self.channels['wind_channel']
                        and not (gust_raw == 0 and gust_index_raw == 0)):
                    dbg_parse(2, "W10=%s gust_index_raw=%s gust_sector_raw=%s" %
                              (gust_raw, gust_index_raw, gust_sector_raw))
                    # A 10-minute maximum, so it goes to windGust10 and never to
                    # windGust (#481, DEC-0224). The index has no WeeWX field.
                    # Corrected by the same Envoy table as message 1's speed
                    # (DEC-0251, #620): stored raw it read ~1 mph below windGust.
                    # The angle is the middle of the gust's own sector, never
                    # pkt[2]: that is where the vane points now, up to ten
                    # minutes later, and made a held gust wobble (DEC-0254, #668).
                    if getattr(self, 'anemometer_type', 'vp2') == 'vue':
                        gust_ec = gust_raw        # a Vue takes no correction (DEC-0255)
                    else:
                        gust_ec = round(calc_wind_speed_ec(gust_raw, gust_sector_raw * 16 + 8))
                    data['wind_gust_10'] = gust_ec * MPH_TO_MPS
            elif message_type == 0xA:
                # outside humidity
                # message examples:
                # A0 00 00 C9 3D 00 2A 87 (digital sensor, variant a)
                # A0 01 3A 80 3B 00 ED 0E (digital sensor, variant b)
                # A0 01 41 7F 39 00 18 65 (digital sensor, variant c)
                # A0 00 00 22 85 00 ED E3 (analog sensor)
                # A1 00 DB 00 03 00 47 C7 (no sensor)
                humidity_raw = ((pkt[4] >> 4) << 8) + pkt[3]
                if humidity_raw != 0:
                    if pkt[4] & 0x08 == 0x8:
                        # digital sensor
                        humidity = humidity_raw / 10.0
                    else:
                        # analog sensor (pkt[4] & 0x0f == 0x5)
                        humidity = humidity_raw * -0.301 + 710.23
                    if data['channel'] == self.channels['temp_hum_1']:
                        data['humid_1'] = humidity
                    elif data['channel'] == self.channels['temp_hum_2']:
                        data['humid_2'] = humidity
                    elif data['channel'] == self.channels['anemometer']:
                        loginf("Warning: humidity sensor of Anemometer Transmitter Kit not in sensor map: %s" % humidity)
                    else:
                        data['humidity'] = humidity
                    dbg_parse(2, "humidity_raw=0x%03x value=%s" %
                              (humidity_raw, humidity))
                    # modification by Luc Heijst
                    if self._log_humidity_raw:
                        # we don't know which bits are used by the old humidity sensor
                        # so we log the full 16 bit code.
                        humidity_raw_full = (pkt[4] << 8) + pkt[3]
                        if self.last_hum is not None and humidity_raw_full != self.last_hum:
                            loginf("rtldavis-luc: humidity_raw= %04x" % humidity_raw_full)
                        self.last_hum = humidity_raw_full
                    # end modification by Luc
            elif message_type == 0xC:
                # unknown message
                # message example:
                # C1 04 D0 00 01 00 E9 A4
                # As we have seen after one day of received data
                # pkt[3] and pkt[5] are always zero;
                # pckt[4] has values 0-3 (ATK) or 5 (temp/hum)
                dbg_parse(3, "unknown pkt[3]=0x%02x pkt[4]=0x%02x pkt[5]=0x%02x" %
                          (pkt[3], pkt[4], pkt[5]))
            elif message_type == 0xE:
                # rain
                # message examples:
                # E0 00 00 05 05 00 9F 3D
                # E1 00 DB 80 03 00 16 8D (no sensor)
                if data['channel'] == self.channels['iss']:  # rain sensor is present
                    rain_count_raw = pkt[3]
                    """We have seen rain counters wrap around at 127 and
                    others wrap around at 255.  When we filter the highest
                    bit, both counter types will wrap at 127.
                    """
                    if rain_count_raw != 0x80:
                        rain_count = rain_count_raw & 0x7F  # skip high bit
                        data['rain_count'] = rain_count
                        dbg_parse(2, "rain_count_raw=0x%02x value=%s" %
                                  (rain_count_raw, rain_count))
            else:
                # A type no Davis transmitter sends: proof the frame is
                # corrupt, so _data_to_packet co-rejects it (DEC-0203).
                logerr("unknown message type 0x%01x" % message_type)
                data[IMPOSSIBLE_MSG_TYPE_KEY] = message_type

        elif data['channel'] == self.channels['leaf_soil']:
            # leaf and soil station
            data['bat_leaf_soil'] = battery_low
            data_type = pkt[0] >> 4
            if data_type == 0xF:
                data_subtype = pkt[1] & 0x3
                sensor_num = ((pkt[1] & 0xe0) >> 5) + 1
                temp_c = DEFAULT_SOIL_TEMP
                temp_raw = ((pkt[3] << 2) + (pkt[5] >> 6)) & 0x3FF
                potential_raw = ((pkt[2] << 2) + (pkt[4] >> 6)) & 0x3FF

                if data_subtype == 1:
                    # soil moisture
                    # message examples:
                    # F2 09 1A 55 C0 00 62 E6
                    # F2 29 FF FF C0 C0 F1 EC (no sensor)
                    if pkt[3] != 0xFF:
                        # soil temperature
                        temp_c = calculate_thermistor_temp(temp_raw)
                        if temp_c is not None:
                            data['soil_temp_%s' % sensor_num] = temp_c
                            dbg_parse(2, "soil_temp_%s=%s 0x%03x" %
                                      (sensor_num, temp_c, temp_raw))
                    # The moisture lookup is temperature-compensated (norm_fact
                    # 0.009). A thermistor that is present but failed to decode
                    # (temp_c None) leaves no honest compensation, so no moisture
                    # reading rather than one corrected for a guessed 24 C
                    # (DEC-0247). A sensor with no thermistor (pkt[3] == 0xFF)
                    # keeps temp_c at the default, as before.
                    if pkt[2] != 0xFF and temp_c is not None:
                        # soil moisture potential
                        # Lookup soil moisture potential in SM_MAP
                        norm_fact = 0.009  # Normalize potential_raw
                        soil_moisture = lookup_potential(
                            "soil_moisture", norm_fact,
                            potential_raw, temp_c, SM_MAP)
                        data['soil_moisture_%s' % sensor_num] = soil_moisture
                        dbg_parse(2, "soil_moisture_%s=%s 0x%03x" %
                                  (sensor_num, soil_moisture, potential_raw))
                elif data_subtype == 2:
                    # leaf wetness
                    # message examples:
                    # F2 0A D4 55 80 00 90 06
                    # F2 2A 00 FF 40 C0 4F 05 (no sensor)
                    if pkt[3] != 0xFF:
                        # leaf temperature
                        temp_c = calculate_thermistor_temp(temp_raw)
                        if temp_c is not None:
                            data['leaf_temp_%s' % sensor_num] = temp_c
                            dbg_parse(2, "leaf_temp_%s=%s 0x%03x" %
                                      (sensor_num, temp_c, temp_raw))
                    if pkt[2] != 0:
                        # leaf wetness potential
                        # Lookup leaf wetness potential in LW_MAP
                        norm_fact = 0.0  # Do not normalize potential_raw
                        # norm_fact 0.0 makes the temperature drop out of the
                        # compensation, so a failed thermistor costs only its own
                        # reading; the default stands in for the unused argument
                        # (DEC-0247).
                        leaf_wetness = lookup_potential(
                            "leaf_wetness", norm_fact, potential_raw,
                            DEFAULT_SOIL_TEMP if temp_c is None else temp_c,
                            LW_MAP)
                        data['leaf_wetness_%s' % sensor_num] = leaf_wetness
                        dbg_parse(2, "leaf_wetness_%s=%s 0x%03x" %
                                  (sensor_num, leaf_wetness, potential_raw))
                else:
                    logerr("unknown subtype '%s' in '%s'" % (data_subtype, temp_raw))

        else:
            logerr("unknown station with channel: %s, raw message: %s" %
                   (data['channel'], pkt))
        return data

    @staticmethod
    def setup_units_rtld_schema():
        obs_group_dict['extraTemp1']        = 'group_percent'
        obs_group_dict['extraTemp2']        = 'group_percent'
        obs_group_dict['extraTemp3']        = 'group_percent'
        obs_group_dict['leafTemp2']         = 'group_percent'
        obs_group_dict['consBatteryVoltage'] = 'group_frequency'
        obs_group_dict['hail']              = 'group_frequency'
        obs_group_dict['hailRate']          = 'group_frequency'
        obs_group_dict['heatingTemp']       = 'group_frequency'
        obs_group_dict['heatingVoltage']    = 'group_frequency'


def show_packets(mgr):
    """Drive the --action show-packets CLI: print each decoded stderr
    payload and stdout line as they arrive.

    get_stderr() yields possibly-EMPTY lists on every queue-read timeout --
    an expected, frequent event per its own docstring ("a hangup will occur
    regularly, sometimes of more than a minute"). get_stdout() returns a
    flat list of already-decoded line strings, not a list of 1-line lists
    like get_stderr() -- the two have different shapes on purpose (issue
    #226 item 4)."""
    while mgr.running():
        for lines in mgr.get_stderr():
            if not lines:
                continue
            payload = lines[0].strip()
            if payload:
                print(payload)
        for line in mgr.get_stdout():
            line = line.strip()
            if line:
                print(line)


############################## Conf Editor ##############################

if __name__ == '__main__':
    import optparse

    import weewx
    import weeutil.logger

    weewx.debug = 0

    weeutil.logger.setup('rtldavis', {})

    usage = """%prog [--debug] [--help] [--version]
        [--action=(show-packets] [--cmd=RTL_CMD]
        [--path=PATH] [--ld_library_path=LD_LIBRARY_PATH]

Actions:
  show-packets: display each packet (default)

"""

    parser = optparse.OptionParser(usage=usage)
    parser.add_option('--version', dest='version', action='store_true',
                      help='display driver version')
    parser.add_option('--debug', dest='debug', action='store_true',
                      help='display diagnostic information while running')
    parser.add_option('--cmd', dest='cmd', default=DEFAULT_CMD,
                      help='rtldavis command with options')
    parser.add_option('--path', dest='path',
                      help='value for PATH')
    parser.add_option('--ld_library_path', dest='ld_library_path',
                      help='value for LD_LIBRARY_PATH')
    parser.add_option('--action', dest='action', default='show-packets',
                      help='actions include show-packets')

    (options, args) = parser.parse_args()

    if options.version:
        print("sdr driver version %s" % DRIVER_VERSION)
        exit(1)

    if options.debug:
        weewx.debug = 1

    if options.action == 'show-packets':
        # display output and parsed/unparsed packets
        mgr = ProcManager()
        mgr.startup(options.cmd, path=options.path,
                    ld_library_path=options.ld_library_path)
        show_packets(mgr)
