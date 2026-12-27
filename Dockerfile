# SPDX-License-Identifier: GPL-3.0-or-later
#--------------------------------------------
# weewx-rtldavis v2.10.0
# Ubuntu 26.04 LTS / Python 3.14 / weewx 5.x
# Multistage build for minimal runtime image
#
# Credits:
# weewx: Tom Keffer and Matthew Wall (weewx.com)
# weewx-rtldavis weewx extension: Luc Heijst (github.com/lheijst/weewx-rtldavis)
# weewx-rtldavis installer wrapper: Vince Skahan (github.com/weewx-contrib/weewx-rtldavis)
# rtldavis Go binary: Luc Heijst (github.com/lheijst/rtldavis)
# gortlsdr Go wrapper: Joseph Poirier (github.com/jpoirier/gortlsdr)
# librtlsdr: Steve Markgraf (original), Kacper Ludwinski (current maintainer)
#   (github.com/steve-m/librtlsdr)
#--------------------------------------------

FROM ubuntu:26.04 AS base

ENV DEBIAN_FRONTEND=noninteractive

#--------------------------------------------
# Install build dependencies
# Never apt's rtl-sdr or librtlsdr0, in either stage: they bring a second librtlsdr.so.0 (2.0.2),
# and arm64 loads that one instead of ours (see the check in the runtime stage).
#--------------------------------------------
RUN apt-get update && apt-get install -y \
    cmake \
    curl \
    gcc \
    golang \
    libusb-1.0-0-dev \
    libusb-dev \
    make \
    patch \
    python3-pip \
    python3-venv \
    && rm -rf /var/lib/apt/lists/*

#--------------------------------------------
# Blacklist DVB kernel module that conflicts with RTL-SDR
#--------------------------------------------
RUN mkdir -p /etc/modprobe.d && \
    echo "blacklist dvb_usb_rtl28xxu" > /etc/modprobe.d/blacklist_rtlsdr.conf

#--------------------------------------------
# Upstream sources, pinned (DEC-0214). Each download names one commit and its sha256, so a public
# build gets the same bytes every time, and a changed or replaced upstream file stops the build
# instead of slipping in. Moving a pin is a deliberate change: new commit, new sha256, same PR.
#   src.tgz: the last commit that touched the file (2026-01-03). A raw file at a commit is a git
#     blob, so its bytes cannot change. v2.0.20 was built from these same bytes off `main`.
#--------------------------------------------
ARG RTLDAVIS_SRC_COMMIT=bfa9e3d9e1a9fc198fcf81124b709d63d8c30a1f
ARG RTLDAVIS_SRC_SHA256=7c1a7de1923d2c96844adfba51ec0497f5e8f0a629cc3a6ba64a86d62f26e368
#   librtlsdr: osmocom v2.0.3 (2026-08-12), which adds the RTL-SDR Blog V4L; it replaces the v2.0.2+2
#     copy bundled in src.tgz (DEC-0238). GitHub's archive of one commit, so its content is fixed; if
#     GitHub ever repacks the archive, the sha256 stops the build.
ARG LIBRTLSDR_COMMIT=797f8143266d983c56d8f35d2d442527529dd8a5
ARG LIBRTLSDR_SHA256=79ec37cf720277f1f69e167b776ad40d7c5ed6b6f643e265bbd74b5aca5578f8

#--------------------------------------------
# Build librtlsdr (the pin above, unpacked over src.tgz's bundled copy) and the rtldavis Go binary
# from src.tgz. GitHub answers 503 now and then: curl tries again for about a minute.
#--------------------------------------------
COPY patch/rtldavis-dupgate.patch /tmp/rtldavis-dupgate.patch
COPY patch/rtldavis-crcstats.patch /tmp/rtldavis-crcstats.patch
COPY patch/rtldavis-burstgate.patch /tmp/rtldavis-burstgate.patch
COPY patch/rtldavis-timegate.patch /tmp/rtldavis-timegate.patch
COPY patch/rtldavis-devsel.patch /tmp/rtldavis-devsel.patch
COPY patch/rtldavis-reanchor.patch /tmp/rtldavis-reanchor.patch
COPY patch/rtldavis-missdiag.patch /tmp/rtldavis-missdiag.patch
COPY patch/rtldavis-resume.patch /tmp/rtldavis-resume.patch

RUN curl -fsSL --retry 6 -o /tmp/src.tgz \
    "https://github.com/weewx-contrib/weewx-rtldavis/raw/${RTLDAVIS_SRC_COMMIT}/src.tgz" && \
    echo "${RTLDAVIS_SRC_SHA256}  /tmp/src.tgz" | sha256sum -c - && \
    cd /tmp && tar zxf src.tgz && \
    curl -fsSL --retry 6 -o /tmp/librtlsdr.tgz \
    "https://github.com/steve-m/librtlsdr/archive/${LIBRTLSDR_COMMIT}.tar.gz" && \
    echo "${LIBRTLSDR_SHA256}  /tmp/librtlsdr.tgz" | sha256sum -c - && \
    rm -rf /tmp/src/librtlsdr && mkdir /tmp/src/librtlsdr && \
    tar zxf /tmp/librtlsdr.tgz -C /tmp/src/librtlsdr --strip-components=1 && \
    cd /tmp/src/librtlsdr && \
    mkdir build && cd build && \
    cmake ../ -DINSTALL_UDEV_RULES=OFF -DDETACH_KERNEL_DRIVER=ON -DENABLE_ZEROCOPY=OFF && \
    make -j2 && make install && ldconfig && \
    echo "librtlsdr (DEC-0238): the installed library must be v2.0.3 and know the Blog V4L:" && \
    test -f /usr/local/lib/librtlsdr.so.2.0.3 && \
    grep -q "Blog V4L" /usr/local/lib/librtlsdr.so.2.0.3 && \
    echo "and still print the line the driver ends a dead decoder on (DEC-0258):" && \
    grep -q "cb transfer status:" /usr/local/lib/librtlsdr.so.2.0.3 && \
    cd /tmp/src/rtldavis/src/lheijst/rtldavis && \
    echo "receiveWindow (upstream default, unpatched — rw350 is an unproven experiment; 24h sweep backlogged, see ROADMAP/ARCHITECTURE §6):" && grep -R "receiveWindow" . && \
    patch -p1 --batch --forward < /tmp/rtldavis-dupgate.patch && \
    echo "dupgate (DEC-0135): the duplicate filter is time-gated; -dupwindow must appear twice below:" && \
    test "$(grep -c dupwindow main.go)" = "2" && \
    patch -p1 --batch --forward < /tmp/rtldavis-crcstats.patch && \
    echo "crcstats (#458): CRC failures are counted, measurement only; crc_stats must be built into main.go and crcstat/crcstat.go:" && \
    test "$(grep -c crcT main.go)" = "4" && test -f crcstat/crcstat.go && \
    patch -p1 --batch --forward < /tmp/rtldavis-burstgate.patch && \
    echo "burstgate (#459, DEC-0223): a second decode of one burst is dropped; burstG must appear 8 times in main.go:" && \
    test "$(grep -c burstG main.go)" = "8" && test -f burstgate/burstgate.go && \
    patch -p1 --batch --forward < /tmp/rtldavis-timegate.patch && \
    echo "timegate (#536, DEC-0229): a frame off its transmitter's schedule is dropped; timegate.Offset and timegate.Off must appear in main.go:" && \
    test "$(grep -c 'timegate\.O' main.go)" = "2" && test -f timegate/timegate.go && \
    patch -p1 --batch --forward < /tmp/rtldavis-devsel.patch && \
    echo "devsel (ops#440, DEC-0235): -d picks the dongle (upstream opened 0 regardless); main.go must open sdrIndex, never 0, and call devsel 3 times:" && \
    test "$(grep -c 'rtlsdr\.Open(sdrIndex)' main.go)" = "1" && test "$(grep -c 'rtlsdr\.Open(0)' main.go)" = "0" && \
    test "$(grep -c 'devsel\.' main.go)" = "3" && test -f devsel/devsel.go && \
    patch -p1 --batch --forward < /tmp/rtldavis-reanchor.patch && \
    echo "reanchor (DEC-0265): the schedule is kept on timegate.Now(), not the host's clock, and two off-schedule frames that agree move it; main.go must call timegate.Now 3 times and timegate.Judge once, and read the host's clock only to seed rand:" && \
    test "$(grep -c 'timegate\.Now()' main.go)" = "3" && test "$(grep -c 'timegate\.Judge(' main.go)" = "1" && \
    test "$(grep -c 'time\.Now()' main.go)" = "1" && test "$(grep -c 'timegate\.Off(' main.go)" = "0" && \
    patch -p1 --batch --forward < /tmp/rtldavis-missdiag.patch && \
    echo "missdiag (DEC-0267, DEC-0268): a missed slot is measured, and a frame too soon after a real one is dropped; main.go must have missT on 9 lines and rxH on 4, and ask timegate.JudgeSince once, never Judge:" && \
    test "$(grep -c 'missT' main.go)" = "9" && test "$(grep -c 'rxH' main.go)" = "4" && \
    test "$(grep -c 'timegate\.JudgeSince(' main.go)" = "1" && test "$(grep -c 'timegate\.Judge(' main.go)" = "0" && \
    test -f missdiag/missdiag.go && test -f missdiag/health.go && \
    patch -p1 --batch --forward < /tmp/rtldavis-resume.patch && \
    echo "resume (DEC-0276): a new decoder starts on the schedule in RTLDAVIS_RESUME; main.go must have chResumed on 8 lines, and ask resume.Tolerance and resume.GiveUp once each:" && \
    test "$(grep -c 'chResumed' main.go)" = "8" && test "$(grep -c 'RTLDAVIS_RESUME' main.go)" = "3" && \
    test "$(grep -c 'resume\.Tolerance(' main.go)" = "1" && test "$(grep -c 'resume\.GiveUp(' main.go)" = "1" && \
    test -f resume/resume.go && \
    GOBIN=/usr/local/bin go install -buildvcs=false -v .

#--------------------------------------------
# Install weewx and configure for rtldavis
#--------------------------------------------
COPY requirements.txt /tmp/requirements.txt
# The uploader installs as the extension this repo releases (DEC-0219): the root influx.py is the
# only copy, laid out here the way the release zip lays it out. No upstream download.
COPY extensions/influx/install.py /tmp/weewx-influx/install.py
COPY influx.py /tmp/weewx-influx/bin/user/influx.py
# The live JSON feed installs the same way, from this repo's loopjson extension (DEC-0244): the
# installer adds [LoopJsonWriter] and puts the writer last in process_services.
COPY extensions/loopjson/install.py /tmp/weewx-loopjson/install.py
COPY loop_json_writer.py /tmp/weewx-loopjson/bin/user/loop_json_writer.py
RUN python3 -m venv --copies /opt/weewx-venv && \
    /opt/weewx-venv/bin/pip install -q -r /tmp/requirements.txt && \
    /opt/weewx-venv/bin/weectl station create /opt/weewx-data --no-prompt && \
    /opt/weewx-venv/bin/weectl extension install /tmp/src/weewx-rtldavis \
        --yes --config=/opt/weewx-data/weewx.conf && \
    /opt/weewx-venv/bin/weectl extension install /tmp/weewx-influx --yes --config=/opt/weewx-data/weewx.conf && \
    /opt/weewx-venv/bin/weectl extension install /tmp/weewx-loopjson --yes --config=/opt/weewx-data/weewx.conf && \
    /opt/weewx-venv/bin/weectl station reconfigure \
        --driver=user.rtldavis --no-prompt --config=/opt/weewx-data/weewx.conf && \
    sed -i 's/frequency = EU/frequency = US/' /opt/weewx-data/weewx.conf && \
    sed -i 's/rain_bucket_type = 1/rain_bucket_type = 0/' /opt/weewx-data/weewx.conf && \
    sed -i 's|cmd = /home/pi/work/bin/rtldavis|cmd = /usr/local/bin/rtldavis|' \
        /opt/weewx-data/weewx.conf && \
    sed -i 's/cmd = \/usr\/local\/bin\/rtldavis \[options\]/cmd = \/usr\/local\/bin\/rtldavis/' \
        /opt/weewx-data/weewx.conf && \
    sed -i 's/debug = 0/debug = 0/' /opt/weewx-data/weewx.conf && \
    rm -f /opt/weewx-data/weewx.conf.[0-9]* && \
    rm -rf /tmp/*

#--------------------------------------------
# Add logging config (file + stdout)
#--------------------------------------------
COPY logging.additions /tmp/logging.additions
RUN cat /tmp/logging.additions >> /opt/weewx-data/weewx.conf && \
    rm /tmp/logging.additions
# The [[root]] override must survive into the baked config (DEC-0043). Without it
# weewx's default root logger keeps `handlers = syslog,` -> /dev/log, which does
# not exist in a container: ~15 tracebacks to stderr per start, and every
# weewxd/weeutil startup line silently lost instead of landing in weewx.log.
# Assert rather than assume -- the same reason DEC-0041's assertion exists.
RUN grep -q '^[[:space:]]*\[\[root\]\]$' /opt/weewx-data/weewx.conf || \
    (echo "FATAL: [[root]] logger override missing — the image would ship the syslog-traceback bug" && exit 1)

#--------------------------------------------
# Remove StdPrint from the baked default config (DEC-0041)
#--------------------------------------------
# weewx ships with StdPrint enabled by default. It print()s every LOOP packet
# straight to stdout, BYPASSING the logging handlers -- so the console handler
# level (set to WARNING in logging.additions) does NOT quiet it. That was the
# hole left open by v2.0.5.
#
# In a container, stdout is a pipe drained by the Docker daemon. On Synology the
# store behind it is a SQLite log.db that CANNOT be size-capped (the `db` driver
# accepts --log-opt max-size and silently ignores it -- measured). If that
# consumer stalls, the 64 KB pipe fills and weewx blocks FOREVER on its next
# print: no crash, no traceback, container still "Up". That is DEC-0036, a
# 7h18m outage. StdPrint was writing ~25 MB/day into that pipe.
#
# It buys nothing in a container: nothing reads stdout, and the full log already
# goes to the rotating FILE that we and weewx_monitor.py actually read.
RUN sed -i 's|^\([[:space:]]*\)report_services = weewx.engine.StdPrint, weewx.engine.StdReport|\1report_services = weewx.engine.StdReport|' /opt/weewx-data/weewx.conf && \
    grep -q '^[[:space:]]*report_services = weewx.engine.StdReport$' /opt/weewx-data/weewx.conf || \
    (echo "FATAL: StdPrint removal did not apply — the baked config would ship the freeze hazard" && exit 1)

#--------------------------------------------
# Archive schema: wview_extended plus windGust10 (DEC-0232)
#--------------------------------------------
# A new install's archive gets a column for the ISS's own 10-minute gust, which a corrupted wind
# frame cannot move (ERR-0012; a corrupted message-9 frame can, DEC-0245). WeeWX reads `schema` only when it creates the
# database, so an existing archive is untouched; it takes the column with
# `weectl database add-column windGust10`. The schema lives in the driver module.
RUN sed -i 's|^\([[:space:]]*\)schema = weewx\.schemas\.wview_extended\.schema$|\1schema = user.rtldavis.schema|' /opt/weewx-data/weewx.conf && \
    grep -q '^[[:space:]]*schema = user\.rtldavis\.schema$' /opt/weewx-data/weewx.conf || \
    (echo "FATAL: the archive schema line did not change — new installs would have no windGust10 column" && exit 1)

#--------------------------------------------
# The starter runs this repo's services (DEC-0244)
#--------------------------------------------
# DewpointCacher carries the wind filters and the dewpoint/heat-index cache; it needs no config
# and goes after StdWXCalculate. The loopjson install above already put the writer last, where it
# sees the final values. DavisPressureFetcher stays out: without WeatherLink credentials it only
# logs an error, and docs/QUICKSTART.md says how to add it.
RUN sed -i 's|^\([[:space:]]*process_services = .*weewx\.wxservices\.StdWXCalculate\), user\.loop_json_writer\.LoopJsonWriter$|\1, user.dewpoint_service.DewpointCacher, user.loop_json_writer.LoopJsonWriter|' /opt/weewx-data/weewx.conf && \
    grep -q '^[[:space:]]*process_services = weewx\.engine\.StdConvert, weewx\.engine\.StdCalibrate, weewx\.engine\.StdQC, weewx\.wxservices\.StdWXCalculate, user\.dewpoint_service\.DewpointCacher, user\.loop_json_writer\.LoopJsonWriter$' /opt/weewx-data/weewx.conf && \
    grep -q '^\[LoopJsonWriter\]$' /opt/weewx-data/weewx.conf || \
    (echo "FATAL: the starter's process_services is not the stock four plus DewpointCacher and LoopJsonWriter" && exit 1)

#--------------------------------------------
# Copy custom service files
#--------------------------------------------
COPY dewpoint_service.py /opt/weewx-venv/lib/python3.14/site-packages/user/dewpoint_service.py
COPY pressure_service.py /opt/weewx-venv/lib/python3.14/site-packages/user/pressure_service.py
COPY rest_site.py /opt/weewx-venv/lib/python3.14/site-packages/user/rest_site.py
COPY owm.py /opt/weewx-venv/lib/python3.14/site-packages/user/owm.py
COPY windy.py /opt/weewx-venv/lib/python3.14/site-packages/user/windy.py
COPY wcloud.py /opt/weewx-venv/lib/python3.14/site-packages/user/wcloud.py
# The extension install above puts influx.py in /opt/weewx-data/bin/user, which the venv's own
# `user` package shadows (weewx appends that directory to sys.path last), so `user.influx` must
# also live here or weewxd cannot import it. Same root file, no second copy in the repo.
COPY influx.py /opt/weewx-venv/lib/python3.14/site-packages/user/influx.py
COPY loop_json_writer.py /opt/weewx-venv/lib/python3.14/site-packages/user/loop_json_writer.py

#--------------------------------------------
# Copy the patched rtldavis.py — the driver weewx actually imports (user.* resolves
# to venv site-packages/user). The change ledger is in the file's own header and its
# live version is DRIVER_VERSION; this comment deliberately carries neither.
#--------------------------------------------
COPY rtldavis.py /opt/weewx-venv/lib/python3.14/site-packages/user/rtldavis.py

# NOTE: do NOT copy /opt/weewx-data/bin/user/rtldavis.py over the venv copy here.
# That path holds the STOCK driver from `weectl extension install` (upstream
# src.tgz) and would clobber the patched rtldavis.py COPY'd above — which is the
# file weewx actually imports (user.* resolves to the venv site-packages/user).
# The old `cp` silently shipped the stock driver (no rain filter, no H1/H2/M3).
# The package's __init__ also searches the data mount's bin/user after the baked modules, so a
# module installed there with `weectl extension install` imports (DEC-0244).
COPY user_init.py /opt/weewx-venv/lib/python3.14/site-packages/user/__init__.py
RUN touch /opt/weewx-venv/lib/python3.14/site-packages/user/extensions.py

COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh
# The pristine starter tree, kept a second time: an empty data mount hides /opt/weewx-data, and
# seed_config.py copies this into it on the first start (DEC-0225). Taken last, after every edit
# to the baked config above, so the two are identical.
COPY seed_config.py /opt/seed_config.py
COPY doctor.py /opt/doctor.py
RUN cp -a /opt/weewx-data /opt/weewx-dist

#--------------------------------------------
# Minimal runtime image
# Only copies what's needed to run weewx
#--------------------------------------------
FROM ubuntu:26.04 AS minimal

ENV DEBIAN_FRONTEND=noninteractive
# A non-root user has no home directory to write to; DEC-0147 set this on prod's unit, and it is
# the image's default now so a run line does not need it (DEC-0225).
ENV HOME=/tmp

COPY --from=base /opt/weewx-venv /opt/weewx-venv
COPY --from=base /opt/weewx-data /opt/weewx-data
COPY --from=base /opt/weewx-dist /opt/weewx-dist
COPY --from=base /opt/seed_config.py /opt/seed_config.py
COPY --from=base /opt/doctor.py /opt/doctor.py
COPY --from=base /usr/local /usr/local
COPY --from=base /entrypoint.sh /entrypoint.sh
COPY --from=base /etc/modprobe.d /etc/modprobe.d

RUN apt-get update && apt-get install -y \
    libusb-1.0-0 \
    python3 \
    python3-venv \
    tini \
    && apt-get clean autoclean \
    && apt-get autoremove --yes \
    && rm -rf /var/lib/apt/lists/* /usr/share/man /usr/share/info \
    && ln -sf /usr/bin/python3 /opt/weewx-venv/bin/python3 \
    && chmod +x /entrypoint.sh

# The decoder must load the librtlsdr built above, not a distribution copy. The loader takes the
# directories in /etc/ld.so.conf.d in file-name order, so `aarch64-linux-gnu.conf` comes before
# `libc.conf` (/usr/local/lib) and `x86_64-linux-gnu.conf` after it: with Ubuntu's librtlsdr0
# installed, arm64 images up to v2.7.0 ran 2.0.2 while amd64 ran v2.0.3. Checked here as well as in
# scripts/smoke_image.sh, because marvin's release build does not run the smoke test.
RUN ldconfig && \
    for b in rtldavis rtl_biast rtl_eeprom rtl_test; do \
        test "$(command -v $b)" = "/usr/local/bin/$b" && \
        test "$(readlink -f "$(ldd /usr/local/bin/$b | awk '$1 == "librtlsdr.so.0" {print $3}')")" = \
            /usr/local/lib/librtlsdr.so.2.0.3 || \
        { echo "FATAL: $b does not load our librtlsdr v2.0.3"; ldd /usr/local/bin/$b; exit 1; }; \
    done

# The entrypoint dispatches on its first argument (DEC-0228): no argument or `weewxd` starts the
# station exactly as before, `doctor` checks the dongle, `weectl ...` runs WeeWX's tool, and
# anything else runs as given, so `docker run <image> uname -m` keeps working.
#
# tini is process 1 (DEC-0276). At a stop signal weewxd shuts down and then sends the same signal
# to itself with its default action, which Linux does not deliver to process 1: weewxd stayed and
# started a new engine and decoder. As a child of tini it ends. -s keeps tini quiet when the
# container is run with Docker's own init in front of it. scripts/stop_image.sh tests it.
ENTRYPOINT ["/usr/bin/tini", "-s", "--", "/entrypoint.sh"]
CMD ["weewxd"]

# Healthy means weewx.log changed in the last 600 s, two archive intervals: weewxd logs every
# archive record. The log, not loop-data.txt: the starter runs the loop writer (DEC-0244), but a
# user may turn it off, and every install keeps a log.
# A missing log is unhealthy. Runs as the container's own user and needs no capability.
# Informational only (DEC-0225, DEC-0228): `docker ps` shows healthy or unhealthy. Docker itself
# never acts on the status, and nothing in this repository restarts on it; restarting a stale
# station touches the freeze blocker (DEC-0068/0094) and is its own decision.
HEALTHCHECK --interval=60s --timeout=10s --start-period=300s --retries=3 \
    CMD ["/opt/weewx-venv/bin/python3", "-c", "import os, sys, time; sys.exit(0 if time.time() - os.stat('/var/log/weewx/weewx.log').st_mtime < 600 else 1)"]
