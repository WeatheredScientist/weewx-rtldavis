#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Turn raw packet logging on prod on or off, as one owner command on the Mac:
#
#     bash ops/packet_logging.sh check     # read-only: is it on, and are packets arriving (the default)
#     bash ops/packet_logging.sh on        # one Secretive touch, then a weewx restart
#     bash ops/packet_logging.sh off       # the same, back to normal
#
# On: `debug_rtld` 2 plus a DEBUG logger for user.rtldavis, so weewx.log keeps every decoded frame
# (about 29 MB a day instead of 5; logs rotate at midnight and 30 days are kept). The edit is made by
# ops/dec0236_logging.py, as the tenant user, after a backup in weewx-data/conf-archive/. Each
# change needs one restart, which misses about 1 to 3 archive records.
#
# No config value but the touched keys is printed. Safe to re-run: if the config is already right,
# nothing is edited or restarted. Do not start it from 11:45 PM to 12:15 AM ET (the log rolls over)
# or from 3:10 to 3:40 AM ET (the nightly backups); it refuses then.
set -euo pipefail

T=/srv/docker/weewx
CONF=$T/weewx-data/weewx.conf
LOG=$T/logs/weewx.log
UNIT=weewx.service
MC=(marvinctl --tenant weewx)
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
cd "$HERE"

usage() { echo "usage: bash ops/packet_logging.sh [check|on|off]" >&2; exit 2; }
fail() { echo "ABORT: $*" >&2; exit 1; }
now_et() { TZ=America/New_York date '+%Y-%m-%d %H:%M:%S'; }

[ "$#" -le 1 ] || usage
MODE=${1:-check}
case "$MODE" in
    check) ;;
    on) EDIT=prod-on; WANT=2 ;;
    off) EDIT=prod-off; WANT=1 ;;
    *) usage ;;
esac

level() { "${MC[@]}" conf "$CONF" Rtldavis </dev/null | awk '$1 == "debug_rtld" { print $3; exit }'; }
# restarted_since T: what the new weewx logged, from its last startup line stamped at or after T.
# The old process can still log a packet between T and its exit, so T alone is not enough.
restarted_since() {
    "${MC[@]}" tail "$LOG" 900 </dev/null | awk -v t="$1" '
        substr($0, 1, 19) < t { next }
        / Starting up weewx version / { up = 1; out = "" }
        up { out = out $0 "\n" }
        END { printf "%s", out }'
}

now=$(level)
case "$now" in 1|2) ;; *) fail "could not read debug_rtld (got '$now')" ;; esac
echo "debug_rtld = $now"

if [ "$MODE" = check ]; then
    n=$("${MC[@]}" tail "$LOG" 200 </dev/null | grep -c ' data: ' || true)
    echo "packet lines in the last 200 log lines: $n"
    exit 0
fi

if [ "$now" = "$WANT" ]; then echo "Already $MODE. Nothing was changed."; exit 0; fi

hm=$((10#$(TZ=America/New_York date +%H%M)))
if [ "$hm" -ge 2345 ] || [ "$hm" -lt 15 ] || { [ "$hm" -ge 310 ] && [ "$hm" -lt 340 ]; }; then
    fail "not at this time of night (log rollover or backups); see the header"
fi

rc=0
"${MC[@]}" unit marvin-hold-deploy.service </dev/null >/dev/null 2>&1 || rc=$?
[ "$rc" -eq 4 ] || fail "marvin's deploy hold is set or unreadable (exit $rc; 4 means no hold)"

echo "== edit the config on marvin (one touch)"
stamp=$(TZ=America/New_York date +%Y%m%d-%H%M%S)
bak=$T/weewx-data/conf-archive/weewx.conf.$stamp.pre-packet-logging-$MODE
# shellcheck disable=SC2029  # the paths and the mode are fixed words, expanded here on purpose
ssh marvin-sudo "set -e; runuser -u t-weewx -- cp -p $CONF $bak; runuser -u t-weewx -- cmp $CONF $bak; runuser -u t-weewx -- /usr/bin/python3 -I - $EDIT $CONF" \
    < ops/dec0236_logging.py || fail "the edit failed; weewx was not restarted. Backup, if made: $bak"
[ "$(level)" = "$WANT" ] || fail "the config does not read back as $WANT; weewx was not restarted. Backup: $bak"

echo "== restart weewx"
start=$(now_et)
"${MC[@]}" restart "$UNIT" </dev/null || fail "the restart failed: check weewx now. Backup: $bak"

echo "== wait for 2 new records (up to 5 minutes)"
for _ in $(seq 1 30); do
    sleep 10
    new=$(restarted_since "$start" 2>/dev/null || true)
    records=$(printf '%s\n' "$new" | grep -c 'Added record.*to database' || true)
    packets=$(printf '%s\n' "$new" | grep -c ' data: ' || true)
    [ "$records" -ge 2 ] && break
done
echo "  since $start ET: $records records, $packets packet lines"
[ "$records" -ge 2 ] || fail "weewx has not recorded twice since the restart: check it now. Backup: $bak"
if [ "$MODE" = on ]; then
    [ "$packets" -gt 0 ] || fail "weewx records, but no packet lines: logging is not on"
else
    [ "$packets" -eq 0 ] || fail "weewx records, but packet lines still arrive: logging is not off"
fi
echo
echo "DONE: packet logging is $MODE, and weewx is recording."
