#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# The root half of the 12-14 prod restart (docs/RESTART-1214.md). Runs ON marvin as root, fed over
# one `ssh marvin-sudo` by ops/restart_1214.sh; never run it by hand.
#
#     restart_1214_root.sh STAGE IMAGE      e.g. /root/weewx-1214  weatheredscientist/weewx-rtldavis:v2.6.0
#
# STAGE holds two trees: host/ (heartofgold's `git archive origin/main:host`, the units' repo of
# record) and weewx/ (this repo's ops files). It does four things, stops at the first failure, and is
# safe to re-run (every step is idempotent):
#
#   1. Installs weewx.service and weewx-influxdb.service from heartofgold's staged copy with ITS
#      installer (`--only` those two: any other drifted unit is reported and left alone). That
#      writes the RTLSDR_DEVICE pin and the influx memory cap and runs one daemon-reload. It never
#      starts or restarts anything.
#   2. Backs up the live weewx.conf and weewx.conf.rx-baseline into conf-archive/ (0600, t-weewx).
#   3. prod-off on the live conf (DEC-0236's debug_rtld 1, logger removed), via the NEW image's
#      Python in a throwaway confined container, editing the one file in place.
#   4. `[StdQC]` rain 0.3 -> 0.6 in the live conf AND the rx-baseline copy (DEC-0249, section 7 of
#      docs/RAIN-CAP-DESIGN.md), the same way.
#
# The configs hold credentials: nothing is copied off the box and this prints only counts and the two
# keys it touches, never another value.
set -euo pipefail

[ "$(id -u)" -eq 0 ] || { echo "run as root" >&2; exit 1; }
[ "$#" -eq 2 ] || { echo "usage: $0 STAGE IMAGE" >&2; exit 2; }
STAGE=$1
IMG=$2
LIVE=/srv/docker/weewx/weewx-data/weewx.conf
BASE=/srv/docker/weewx/weewx.conf.rx-baseline
ARCH=/srv/docker/weewx/weewx-data/conf-archive
UNIT_DIR=/etc/systemd/system
TS=$(date +%Y%m%d-%H%M%S)
trap 'rm -rf "$STAGE"' EXIT

for f in "$STAGE/host/install-tenant-units.sh" "$STAGE/weewx/dec0236_logging.py" "$STAGE/weewx/rain_cap_conf.py"; do
    [ -f "$f" ] || { echo "ABORT: $f missing from the stage" >&2; exit 1; }
done
[ -d "$ARCH" ] || { echo "ABORT: no $ARCH" >&2; exit 1; }
docker image inspect "$IMG" > /dev/null 2>&1 || { echo "ABORT: $IMG is not in the local store (build it first)" >&2; exit 1; }

echo "== 1. units: weewx.service and weewx-influxdb.service (heartofgold's installer, --only)"
bash "$STAGE/host/install-tenant-units.sh" weewx "$STAGE/host" --only weewx.service weewx-influxdb.service
echo "  readback: RTLSDR_DEVICE lines in weewx.service: $(grep -c 'RTLSDR_DEVICE=' "$UNIT_DIR/weewx.service" || true)"
echo "  readback: --memory 1536m in weewx-influxdb.service: $(grep -c -e '--memory 1536m' "$UNIT_DIR/weewx-influxdb.service" || true), reservation 768m: $(grep -c -e '--memory-reservation 768m' "$UNIT_DIR/weewx-influxdb.service" || true)"
grep -q 'RTLSDR_DEVICE=' "$UNIT_DIR/weewx.service" || { echo "ABORT: the installed weewx.service has no RTLSDR_DEVICE" >&2; exit 1; }
grep -q -e '--memory 1536m' "$UNIT_DIR/weewx-influxdb.service" || { echo "ABORT: the installed weewx-influxdb.service has no memory cap" >&2; exit 1; }

echo "== 2. config backups (conf-archive, 0600, as t-weewx)"
for f in "$LIVE" "$BASE"; do
    [ -f "$f" ] || { echo "ABORT: $f is not a file" >&2; exit 1; }
    bak="$ARCH/$(basename "$f").$TS.pre-1214"
    # shellcheck disable=SC2016  # $1 and $2 are for the inner sh
    runuser -u t-weewx -- sh -c 'umask 077; cp -p "$1" "$2"' sh "$f" "$bak"
    cmp -s "$f" "$bak" || { echo "ABORT: backup of $f differs" >&2; exit 1; }
    echo "  $bak"
done

# One editor run: the file bind-mounted alone (so only it is writable), the new image's Python,
# no network, no capabilities, the tenant's uid. The editors truncate in place (same inode, mode 0600).
edit() {   # edit FILE SCRIPT ARGS...
    local file=$1 script=$2
    shift 2
    docker run --rm --pull=never --user 996:986 --network none --cap-drop ALL \
        --security-opt no-new-privileges --entrypoint /opt/weewx-venv/bin/python3 \
        -v "$file:/conf/weewx.conf" -v "$STAGE/weewx:/ops:ro" "$IMG" "/ops/$script" "$@" /conf/weewx.conf
}

echo "== 3. DEC-0236 prod-off on the live conf (debug_rtld 1, logger removed)"
edit "$LIVE" dec0236_logging.py prod-off

echo "== 4. [StdQC] rain 0.3 -> 0.6 (live conf, then the rx-baseline copy)"
edit "$LIVE" rain_cap_conf.py apply
edit "$BASE" rain_cap_conf.py apply

echo "== modes after (live conf, baseline)"
stat -c '  %n %a %U:%G' "$LIVE" "$BASE"
echo "OK: nothing restarted. Next (Mac side): tag, restart weewx-influxdb.service, restart weewx.service."
