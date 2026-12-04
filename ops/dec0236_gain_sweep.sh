#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# DEC-0236 amendment (S216): pick the NAS V4L's tuner gain by a pre-registered sweep inside the
# unscored burn-in, then restart weewx-v4lab at the winner. One owner command, one password.
#
# WHY THIS EXISTS: at prod's gain 372 the V4L decoded ~18% of frames against prod's ~92% (S216,
# first 15 min, flat), while both logged the same ~250 CRC failures a minute. The shakedown ran
# at automatic gain. Gain is the cheapest suspect, and the burn-in is the only time to test it.
#
# RUN (owner, from the Mac; one password; returns at once, the sweep runs detached ~95 min):
#   ssh -t nas-admin 'curl -fsSL -o /tmp/dec0236s.sh https://raw.githubusercontent.com/WeatheredScientist/weewx-rtldavis/<sha>/ops/dec0236_gain_sweep.sh && sudo bash /tmp/dec0236s.sh <sha>'
#
# THE PRE-REGISTERED RULE (DEC-0236 amendment, written before any sweep data):
#   arms 0 (automatic), 207, 297, 372, 445; three rounds, order forward, reverse, forward; each
#   block runs the bare decoder 360 s and scores the frames logged from 150 s on (the decoder's
#   init waits up to 143 s for ISS ID 5). Per arm, the median of its three scores. The winner is
#   the highest median; any arm within 5% of it counts as tied, and a tie goes to the gain
#   closest to 372. The winner is used whatever its rate; the readout judges it.
set -euo pipefail

SHA="${1:?usage: dec0236_gain_sweep.sh <commit sha>}"
D=/usr/local/bin/docker            # DSM's sudo does not search /usr/local/bin
IMG=weatheredscientist/weewx-rtldavis:v2.4.0-v4l-test
DIR=/volume1/docker/weewx-v4lab
NEW=weewx-v4lab
OUT=$DIR/sweep
LOG=$DIR/sweep.log
CONFINE=(--user 0 --cap-drop ALL --security-opt no-new-privileges --network none)
ARMS=(0 207 297 372 445)
BLOCK=360
SETTLE=150

if [ "${DEC0236_DETACHED:-}" != 1 ]; then
    # Detach so a closed laptop or a dropped ssh cannot cut the sweep off half-way.
    mkdir -p "$OUT"
    DEC0236_DETACHED=1 setsid nohup bash "$0" "$@" > "$LOG" 2>&1 < /dev/null &
    pid=$!
    # Stay until the child has written its first line: by then it is in its own session. Exiting
    # at once let sudo's teardown kill it before setsid ran (S216, first attempt: empty log).
    for _ in $(seq 1 30); do [ -s "$LOG" ] && break; sleep 1; done
    sleep 2
    cat "$LOG"
    # $pid may be setsid's own pid if it had to fork, so the log decides, not kill -0 alone.
    if ! grep -q 'SWEEP FAILED' "$LOG" && { kill -0 "$pid" 2>/dev/null || grep -q preflight "$LOG"; }; then
        echo "sweep running detached (pid $pid); log $LOG; about 95 min"
    else
        echo "SWEEP DID NOT START: the detached process is gone (log above)"; exit 1
    fi
    exit 0
fi

say() { printf '\n== %s  [%s]\n' "$*" "$(date '+%H:%M:%S %Z')"; }
trap 'echo "SWEEP FAILED at line $LINENO"' ERR

say "0/5 preflight (nothing touched yet)"
NODE=$($D inspect --format '{{range .HostConfig.Devices}}{{.PathOnHost}}{{end}}' "$NEW" 2>/dev/null || true)
NODE=${NODE:-/dev/bus/usb/001/003}
[ -e "$NODE" ] || { echo "no device node '$NODE'"; exit 1; }
[ -f "$DIR/weewx.conf" ] || { echo "no $DIR/weewx.conf"; exit 1; }
$D run --rm "${CONFINE[@]}" --log-driver none "$IMG" ls /usr/bin/timeout
curl -fsSL -o "$DIR/dec0236_logging.py" \
    "https://raw.githubusercontent.com/WeatheredScientist/weewx-rtldavis/$SHA/ops/dec0236_logging.py"
sha256sum "$DIR/dec0236_logging.py"
echo "node $NODE"

say "1/5 stop $NEW (its logs stay)"
$D kill "$NEW" >/dev/null 2>&1 || true
$D rm "$NEW" >/dev/null 2>&1 || true

say "2/5 sweep: ${#ARMS[@]} arms x 3 rounds x ${BLOCK} s"
: > "$OUT/scores.tsv"
REV=()
for ((i=${#ARMS[@]}-1; i>=0; i--)); do REV+=("${ARMS[i]}"); done
for r in 1 2 3; do
    if [ "$r" = 2 ]; then ORDER=("${REV[@]}"); else ORDER=("${ARMS[@]}"); fi
    for g in "${ORDER[@]}"; do
        f="$OUT/r${r}_g${g}.txt"
        t0=$(date -u +%H:%M:%S)
        $D run --rm --name dec0236-sweep "${CONFINE[@]}" --memory 256m --log-driver none \
            --device "$NODE" -e TZ=UTC "$IMG" \
            timeout -s INT "$BLOCK" /usr/local/bin/rtldavis -gain "$g" -v -fc 0 -ppm 0 -tf US -tr 16 \
            > "$f" 2>&1 || true
        # A frame line: "HH:MM:SS.uuuuuu <16 hex> ..." (UTC, from -e TZ=UTC).
        read -r all scored < <(awk -v t0="$t0" -v settle="$SETTLE" '
            function sod(s,  a) { split(s, a, ":"); return a[1]*3600 + a[2]*60 + a[3] }
            BEGIN { s0 = sod(t0) }
            $1 ~ /^[0-9][0-9]:[0-9][0-9]:[0-9][0-9]\.[0-9][0-9][0-9][0-9][0-9][0-9]$/ &&
            $2 ~ /^[0-9A-F]+$/ && length($2) == 16 {
                d = sod($1) - s0; if (d < -43200) d += 86400
                all++; if (d >= settle) sc++ }
            END { print all + 0, sc + 0 }' "$f")
        printf '%s\t%s\t%s\t%s\t%s\n' "$r" "$g" "$t0" "$all" "$scored" >> "$OUT/scores.tsv"
        echo "round $r gain $g start ${t0}Z frames $all scored $scored"
    done
done

say "3/5 pick (median of three; within 5% is a tie, tie -> nearest 372)"
BEST=$(awk -F'\t' '
    { s[$2] = s[$2] " " $5 }
    END {
        for (g in s) {
            n = split(s[g], v, " "); # three scores: sort and take the middle
            for (i = 1; i <= n; i++) for (j = i + 1; j <= n; j++) if (v[j] < v[i]) { t = v[i]; v[i] = v[j]; v[j] = t }
            med[g] = v[2]; if (med[g] > top) top = med[g]
            printf "gain %s median %s\n", g, med[g] > "/dev/stderr"
        }
        best = -1
        for (g in med) if (med[g] >= 0.95 * top) {
            d = g - 372; if (d < 0) d = -d
            if (best < 0 || d < bd) { best = g; bd = d }
        }
        print best
    }' "$OUT/scores.tsv")
echo "winner: gain $BEST"

say "4/5 set gain $BEST in $DIR/weewx.conf"
$D run --rm "${CONFINE[@]}" --log-driver none -v "$DIR:/opt/weewx-data" "$IMG" \
    /opt/weewx-venv/bin/python3 /opt/weewx-data/dec0236_logging.py nas /opt/weewx-data/weewx.conf "$BEST"

say "5/5 start $NEW at gain $BEST"
$D run -d --name "$NEW" --restart no "${CONFINE[@]}" --memory 256m \
    --log-driver json-file --log-opt max-size=10m --log-opt max-file=3 \
    --device "$NODE" -v "$DIR:/opt/weewx-data" -v "$DIR/logs:/var/log/weewx" \
    -e TZ=America/New_York -e BIAS_TEE=0 "$IMG"
echo "started $(date '+%Y-%m-%d %H:%M:%S %Z')"
sleep 180
$D ps --filter "name=$NEW" --format '{{.Names}} {{.Status}}'
echo "SWEEP DONE: gain $BEST; the burn-in restarts from the start time above"
