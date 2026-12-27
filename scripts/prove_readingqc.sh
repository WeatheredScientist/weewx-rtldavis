#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Install a built weewx-readingqc zip into a fresh WeeWX and prove it loads, sits in its place
# in process_services and runs with the Simulator driver, then that it uninstalls cleanly
# (DEC-0272). What it refuses is tested in tests/test_reading_qc.py and, in real WeeWX behind a
# simulated station, in tests/test_reading_qc_weewx.py.
# Needs `weectl` and `weewxd` on PATH (pip install weewx).
# Usage: scripts/prove_readingqc.sh dist/weewx-readingqc-X.Y.Z.zip
set -euo pipefail
zip=$(realpath "$1")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
st="$work/station"
conf="$st/weewx.conf"

weectl station create "$st" --no-prompt --driver=weewx.drivers.simulator >/dev/null
before=$(sed -n 's/^ *process_services *= *//p' "$conf")
weectl extension install "$zip" --config "$conf" --yes >/dev/null

# WeeWX appends an extension's service; the installer has to move it.
after=$(sed -n 's/^ *process_services *= *//p' "$conf")
case "$after" in
  *"weewx.engine.StdQC, user.reading_qc.ReadingQC, weewx.wxservices.StdWXCalculate"*) ;;
  *) echo "FAIL: process_services is '$after'" >&2; exit 1 ;;
esac
grep -q '^\[ReadingQC\]' "$conf" || { echo "FAIL: no [ReadingQC] stanza" >&2; exit 1; }

# weewxd logs to syslog, which a CI runner does not keep: send the log to a file.
python3 - "$conf" "$work/weewx.log" <<'PY'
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

# A real run: the Simulator emits a LOOP packet every few seconds.
timeout 20 weewxd --config "$conf" >"$work/weewxd.out" 2>&1 || true
want=$(unzip -p "$zip" weewx-readingqc/bin/user/reading_qc.py | sed -n "s/^__version__ = '\(.*\)'/\1/p")
grep -q "ReadingQC $want: step check on " "$work/weewx.log" ||
  { echo "FAIL: the service did not start" >&2; cat "$work/weewx.log" "$work/weewxd.out" >&2; exit 1; }
if grep -E '^(ERROR|CRITICAL)|Traceback' "$work/weewx.log" "$work/weewxd.out"; then
  echo "FAIL: an error in the log" >&2; exit 1
fi
echo "ok: reading_qc $want, $(grep -c 'ReadingQC: ' "$work/weewx.log" || true) refusal lines with the Simulator"

weectl extension uninstall readingqc --config "$conf" --yes >/dev/null
[ "$(sed -n 's/^ *process_services *= *//p' "$conf")" = "$before" ] ||
  { echo "FAIL: uninstall left process_services changed" >&2; exit 1; }
if grep -q 'ReadingQC' "$conf" || [ -e "$st/bin/user/reading_qc.py" ]; then
  echo "FAIL: uninstall left something behind" >&2; exit 1
fi
echo "ok: uninstalled"
