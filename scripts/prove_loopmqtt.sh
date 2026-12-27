#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Install a built weewx-loopmqtt zip into a fresh WeeWX, before the loopjson extension and after
# it, and prove that it loads, does nothing until a broker is named, runs on without the broker,
# reinstalls and uninstalls cleanly, and never logs the password (DEC-0274). What it sends is
# tested in tests/test_loop_mqtt_weewx.py, with a real broker.
# Needs `weectl` and `weewxd` on PATH, with paho-mqtt (pip install weewx paho-mqtt).
# Usage: scripts/prove_loopmqtt.sh dist/weewx-loopmqtt-X.Y.Z.zip dist/weewx-loopjson-X.Y.Z.zip
set -euo pipefail
zip=$(realpath "$1")
loopjson=$(realpath "$2")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
want=$(unzip -p "$zip" weewx-loopmqtt/bin/user/loop_mqtt.py | sed -n "s/^__version__ = '\(.*\)'/\1/p")
service=user.loop_mqtt.LoopMQTT
fail() { echo "FAIL: $*" >&2; exit 1; }
services() { sed -n 's/^ *restful_services *= *//p' "$1"; }
times() { grep -c -- "$1" "$2" || true; }

for order in before after; do
  st="$work/$order"
  conf="$st/weewx.conf"
  log="$work/$order.log"
  weectl station create "$st" --no-prompt --driver=weewx.drivers.simulator >/dev/null
  before=$(services "$conf")
  first=$zip second=$loopjson
  [ "$order" = before ] || { first=$loopjson; second=$zip; }
  weectl extension install "$first" --config "$conf" --yes >/dev/null
  weectl extension install "$second" --config "$conf" --yes >/dev/null
  [ "$(services "$conf")" = "$before, $service" ] || fail "restful_services is '$(services "$conf")'"

  # weewxd logs to syslog, which a CI runner does not keep: send the log to a file.
  python3 - "$conf" "$log" <<'PY'
import sys
import configobj
conf = configobj.ConfigObj(sys.argv[1], file_error=True)
conf['Engine']['Services']['report_services'] = []
conf['Logging'] = {
    'root': {'level': 'INFO', 'handlers': ['file']},
    'handlers': {'file': {'class': 'logging.FileHandler', 'formatter': 'plain',
                          'filename': sys.argv[2]}},
    'formatters': {'plain': {'format': '%(levelname)s %(name)s: %(message)s'}}}
conf.write()
PY
  # As installed it has no broker, and says so once.
  timeout 6 weewxd --config "$conf" >"$work/out" 2>&1 || true
  [ "$(times "LoopMQTT $want: no host" "$log")" = 1 ] || { cat "$log" "$work/out" >&2; fail "no start line"; }

  # A user's settings. Port 1 of this computer answers nobody.
  python3 - "$conf" <<'PY'
import sys
import configobj
conf = configobj.ConfigObj(sys.argv[1], file_error=True)
conf['LoopMQTT'].update(
    {'host': '127.0.0.1', 'port': '1', 'username': 'me', 'password': 'hush, hush'})
conf.write()
PY
  # A reinstall keeps them and adds no second copy of the service.
  weectl extension install "$zip" --config "$conf" --yes >/dev/null
  [ "$(services "$conf")" = "$before, $service" ] || fail "reinstall: '$(services "$conf")'"
  grep -q 'hush, hush' "$conf" || fail "the reinstall lost a setting"
  : >"$log"
  timeout 12 weewxd --config "$conf" >"$work/out" 2>&1 || true
  [ "$(times "LoopMQTT $want: sending" "$log")" = 1 ] || { cat "$log" "$work/out" >&2; fail "did not start"; }
  [ "$(times 'LoopMQTT: cannot connect' "$log")" = 1 ] || { cat "$log" >&2; fail "not one line for a broker that is away"; }
  [ -s "$st/feed/loop-data.txt" ] || fail "no loop file, so WeeWX did not run on"
  if grep -E '^(ERROR|CRITICAL)|Traceback' "$log" "$work/out"; then fail "an error in the log"; fi
  if grep hush "$log" "$work/out"; then fail "the password is in the log"; fi

  weectl extension uninstall loopmqtt --config "$conf" --yes >/dev/null
  [ "$(services "$conf")" = "$before" ] || fail "uninstall left restful_services changed"
  if grep -qi 'loopmqtt\|loop_mqtt' "$conf" || [ -e "$st/bin/user/loop_mqtt.py" ]; then
    fail "uninstall left something behind"
  fi
  echo "ok: loop_mqtt $want, installed $order loopjson"
done
