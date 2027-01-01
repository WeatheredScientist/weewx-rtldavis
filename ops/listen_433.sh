#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Borrow the Pi's only dongle for a short listen on 433 MHz, then give it back to WeeWX.
# Run on the Pi:
#
#     bash listen_433.sh                # 15 minutes, highest fixed gain
#     bash listen_433.sh 5 38.6         # 5 minutes at gain 38.6
#
# WeeWX records nothing while this runs. It is started again however the listen ends: on time, on an
# error, on Ctrl-C or when the ssh connection drops. Only a power cut or `kill -9` can prevent that; then
# run `docker start weewx-rtldavis`.
# Set the antenna for 433 MHz first, and back for the Davis station afterwards.
# The image comes from ops/rtl433/Dockerfile. Nothing is sent anywhere: the listening container has no
# network. The output holds the IDs of other people's sensors, so it stays on the Pi.
set -euo pipefail

MINUTES=${1:-15}
GAIN=${2:-49.6}
IMAGE=${LISTEN_IMAGE:-rtl433-listen:25.12}
STATION=${LISTEN_STATION:-weewx-rtldavis}
OUT=${LISTEN_DIR:-$HOME/listen-433}
NAME=listen-433

fail() { echo "ABORT: $*" >&2; exit 1; }
case "$MINUTES" in ''|*[!0-9]*) fail "minutes must be a whole number, got '$MINUTES'" ;; esac
[ "$MINUTES" -ge 1 ] && [ "$MINUTES" -le 60 ] || fail "minutes must be 1 to 60"
case "$GAIN" in ''|*[!0-9.]*) fail "gain must be a number, got '$GAIN'" ;; esac

docker image inspect "$IMAGE" >/dev/null 2>&1 || fail "the image $IMAGE is not on this computer"
[ "$(docker inspect -f '{{.State.Running}}' "$STATION" 2>/dev/null)" = true ] || fail "$STATION is not running; not touching anything"

mkdir -p "$OUT"
stamp=$(date +%Y%m%d-%H%M%S)
json="$OUT/$stamp.json"; log="$OUT/$stamp.log"

# shellcheck disable=SC2329  # called by the trap
give_back() {
    trap '' INT TERM HUP
    docker rm -f "$NAME" >/dev/null 2>&1 || true
    if docker start "$STATION" >/dev/null; then
        echo "$(date '+%H:%M:%S') $STATION is started again"
    else
        echo "RED: $STATION did not start. Run: docker start $STATION" >&2
        exit 1
    fi
}
trap give_back EXIT
trap 'exit 130' INT TERM HUP

echo "$(date '+%H:%M:%S') stopping $STATION, then listening for $MINUTES min at gain $GAIN"
docker kill "$STATION" >/dev/null
rc=0
# autolevel hears signals about 6 dB weaker than the default; a lower minsnr adds nothing (S259, recordings in noise).
# In the background, so that a signal is handled at once and not when the listen ends.
docker run --rm --name "$NAME" --user "$(id -u):$(id -g)" --cap-drop ALL \
    --security-opt no-new-privileges --network none --memory 256m \
    --device /dev/bus/usb:/dev/bus/usb -v "$OUT:/data" "$IMAGE" \
    -f 433.92M -g "$GAIN" -Y autolevel -M level -M noise:30 -M time:iso:tz \
    -F "json:/data/$stamp.json" -F log -T "$((MINUTES * 60))" >"$log" 2>&1 &
wait $! || rc=$?
[ "$rc" -eq 0 ] || echo "the listen ended with code $rc; its last lines:" >&2
[ "$rc" -eq 0 ] || tail -n 5 "$log" >&2

python3 - "$json" "$log" <<'P'
import json, re, statistics, sys
seen = {}
try:
    for line in open(sys.argv[1]):
        try:
            m = json.loads(line)
        except ValueError:
            continue
        if 'model' in m:
            seen.setdefault((m['model'], str(m.get('id', '-'))), []).append(m)
except FileNotFoundError:
    pass
text = open(sys.argv[2], errors='replace').read()
# The timed lines ("..., estimated noise -25.1 dB"); failing those, the last value it settled on.
noise = [float(x) for x in re.findall(r', estimated noise (-?[\d.]+) dB', text)] \
    or [float(x) for x in re.findall(r'Estimated noise level is (-?[\d.]+) dB', text)[-1:]]
print('dongle: %s' % ('V4 Lite found' if 'V4 Lite' in text else 'NOT recognized as a V4L, read the log'))
print('noise: %s' % ('%.1f dB (median of %d)' % (statistics.median(noise), len(noise)) if noise else 'not reported'))
print('messages: %d from %d sensors' % (sum(map(len, seen.values())), len(seen)))
for (model, ident), ms in sorted(seen.items(), key=lambda kv: -len(kv[1])):
    snr = [m['snr'] for m in ms if 'snr' in m]
    print('  %-24s id %-8s %4d messages, snr %s dB' % (
        model, ident, len(ms), '%.1f' % statistics.median(snr) if snr else '?'))
if not any(k[0].startswith('Acurite') for k in seen):
    print('no AcuRite sensor heard')
P
echo "files: $json and $log"
exit "$rc"
