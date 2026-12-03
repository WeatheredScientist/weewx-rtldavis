#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Start DEC-0236's NAS receiver run on Foundation in one pass, under one sudo.
#
# WHY THIS EXISTS: the setup is seven docker/file steps, each needing root on DSM. Run one at a
# time over ssh, each asks for the owner's password again (S216: that cost far more than the run).
# This does them all, in order, stopping at the first failure, and prints a readback at the end.
#
# RUN (owner, from the Mac; one password):
#   ssh -t nas-admin 'curl -fsSL -o /tmp/dec0236.sh https://raw.githubusercontent.com/WeatheredScientist/weewx-rtldavis/<sha>/ops/dec0236_nas_start.sh && sudo bash /tmp/dec0236.sh <sha>'
#
# The <sha> argument pins which commit's ops/dec0236_logging.py it fetches. Safe to re-run: it
# skips what is already done and refuses to start a second weewx-v4lab.
set -euo pipefail

SHA="${1:?usage: dec0236_nas_start.sh <commit sha>}"
D=/usr/local/bin/docker            # DSM's sudo does not search /usr/local/bin
IMG=weatheredscientist/weewx-rtldavis:v2.4.0-v4l-test
DIR=/volume1/docker/weewx-v4lab
OLD=weewx-v4ltest
NEW=weewx-v4lab
CONFINE=(--user 0 --cap-drop ALL --security-opt no-new-privileges --network none)

say() { printf '\n== %s\n' "$*"; }

say "1/7 the V4L's USB node (from $OLD)"
NODE=$($D inspect --format '{{range .HostConfig.Devices}}{{.PathOnHost}}{{end}}' "$OLD" 2>/dev/null || true)
NODE=${NODE:-/dev/bus/usb/001/003}
[ -e "$NODE" ] || { echo "no device node $NODE"; exit 1; }
echo "$NODE"

say "2/7 stop the shakedown ($OLD; container and data kept)"
if [ "$($D inspect --format '{{.State.Running}}' "$OLD" 2>/dev/null || echo false)" = true ]; then
    $D kill "$OLD"
else
    echo "already stopped"
fi

say "3/7 data directory $DIR"
mkdir -p "$DIR/logs"
ls -ld "$DIR" "$DIR/logs"

say "4/7 seed the config (first start only)"
if [ -f "$DIR/weewx.conf" ]; then
    echo "weewx.conf exists, not reseeded"
else
    $D run --rm "${CONFINE[@]}" --memory 256m -v "$DIR:/opt/weewx-data" \
        -e TZ=America/New_York -e WEEWX_LATITUDE=0 -e WEEWX_LONGITUDE=0 \
        -e RTLDAVIS_BAND=US -e RTLDAVIS_ISS_CHANNEL=5 -e RTLDAVIS_RAIN_BUCKET=0 -e BIAS_TEE=0 \
        "$IMG" /opt/weewx-venv/bin/python3 /opt/seed_config.py
fi

say "5/7 DEC-0236's edits: interval 60, gain 372, debug_rtld 2, the DEBUG logger"
curl -fsSL -o "$DIR/dec0236_logging.py" \
    "https://raw.githubusercontent.com/WeatheredScientist/weewx-rtldavis/$SHA/ops/dec0236_logging.py"
sha256sum "$DIR/dec0236_logging.py"
$D run --rm "${CONFINE[@]}" -v "$DIR:/opt/weewx-data" "$IMG" \
    /opt/weewx-venv/bin/python3 /opt/weewx-data/dec0236_logging.py nas /opt/weewx-data/weewx.conf

say "6/7 start $NEW"
if $D inspect "$NEW" >/dev/null 2>&1; then
    echo "$NEW already exists; not starting a second one"
    $D ps -a --filter "name=$NEW"
    exit 1
fi
$D run -d --name "$NEW" --restart no "${CONFINE[@]}" --memory 256m \
    --log-driver json-file --log-opt max-size=10m --log-opt max-file=3 \
    --device "$NODE" -v "$DIR:/opt/weewx-data" -v "$DIR/logs:/var/log/weewx" \
    -e TZ=America/New_York -e BIAS_TEE=0 "$IMG"
echo "started $(date '+%Y-%m-%d %H:%M:%S %Z')"

say "7/7 readback after 90 s"
sleep 90
$D ps --filter "name=$NEW" --format '{{.Names}} {{.Status}}'
grep -m1 'rain bucket' "$DIR/logs/weewx.log" || echo "no start line yet"
echo "data: lines so far: $(grep -c 'data:' "$DIR/logs/weewx.log" || true)"
echo "done; the burn-in runs 24 h from the start time above"
