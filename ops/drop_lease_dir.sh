#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Delete the retired `lease_dir` key (DEC-0242) from weewx config files, in place, as their owner.
#
# Runs ON marvin as the tenant user, fed over stdin by ops/owner_lease_dir_and_latest.sh:
#
#     ssh marvin-sudo 'runuser -u t-weewx -- sh -s -- FILE [FILE...]' < ops/drop_lease_dir.sh
#
# The configs hold credentials, so nothing is copied off the box and this prints only counts,
# modes and key NAMES, never a value. POSIX sh + awk only (no python or configobj on the host).
#
# Per file, exactly one `lease_dir = ...` line must exist, inside [[Influx]]; the script
# backs the file up into conf-archive/ (0600), removes that one line, truncates the file in place
# (same inode, owner and mode) and reads back. 0 matches = already done, nothing written.
# Anything else (2+ matches, a match outside [[Influx]], a missing file) aborts that file with
# nothing written, and the script exits non-zero. Safe to re-run. It restarts nothing: weewxd reads
# its config only at start, and influx.py 0.20+ws.3 starts the same with or without the key.
set -eu
umask 077

[ "$#" -ge 1 ] || { echo "usage: sh -s -- FILE [FILE...]" >&2; exit 2; }
ts=$(date +%Y%m%d-%H%M%S)
rc=0

# Lines matching the key anywhere / matching it while the latest [[...]] header is [[Influx]].
count_all() { awk '/^[ \t]*lease_dir[ \t]*=/ {n++} END {print n+0}' "$1"; }
count_in_influx() {
    awk '/^[ \t]*\[\[[^]]*\]\][ \t]*$/ {s=$0; gsub(/[ \t\[\]]/, "", s); cur=s}
         /^[ \t]*\[[^\[]/ {cur=""}
         /^[ \t]*lease_dir[ \t]*=/ && cur == "Influx" {n++} END {print n+0}' "$1"
}
# Key names (never values) of the [[Influx]] section, for the readback.
influx_keys() {
    awk '/^[ \t]*\[\[[^]]*\]\][ \t]*$/ {s=$0; gsub(/[ \t\[\]]/, "", s); cur=s; next}
         /^[ \t]*\[[^\[]/ {cur=""; next}
         cur == "Influx" && /^[ \t]*[A-Za-z_][A-Za-z0-9_]*[ \t]*=/ {k=$0; sub(/[ \t]*=.*/, "", k); sub(/^[ \t]+/, "", k); printf "%s ", k}
         END {print ""}' "$1"
}

for f in "$@"; do
    echo "== $f"
    if [ ! -f "$f" ]; then echo "  MISSING: not a regular file; nothing written"; rc=1; continue; fi
    all=$(count_all "$f"); inf=$(count_in_influx "$f")
    echo "  before: lease_dir lines=$all (in [[Influx]]=$inf), $(wc -l < "$f" | tr -d ' ') lines"
    if [ "$all" -eq 0 ]; then echo "  already absent; nothing to do"; continue; fi
    if [ "$all" -ne 1 ] || [ "$inf" -ne 1 ]; then
        echo "  ABORT: expected exactly one lease_dir inside [[Influx]]; nothing written"; rc=1; continue
    fi

    dir=$(dirname "$f")
    case "$dir" in */weewx-data) arch="$dir/conf-archive" ;; *) arch="$dir/weewx-data/conf-archive" ;; esac
    [ -d "$arch" ] || { echo "  ABORT: no $arch; nothing written"; rc=1; continue; }
    bak="$arch/$(basename "$f").$ts.pre-lease-dir"
    cp -p "$f" "$bak"
    cmp -s "$f" "$bak" || { echo "  ABORT: backup differs; nothing written"; rc=1; continue; }

    tmp="$arch/.lease-dir-edit.$$"
    awk '/^[ \t]*lease_dir[ \t]*=/ {next} {print}' "$f" > "$tmp"
    if [ "$(count_all "$tmp")" -ne 0 ] || [ "$(wc -l < "$tmp")" -ne "$(( $(wc -l < "$f") - 1 ))" ]; then
        rm -f "$tmp"; echo "  ABORT: edited copy is not the original minus one line; nothing written"; rc=1; continue
    fi
    cat "$tmp" > "$f"      # truncate in place: same inode, owner and mode (0600)
    rm -f "$tmp"

    echo "  after:  lease_dir lines=$(count_all "$f"), $(wc -l < "$f" | tr -d ' ') lines, mode $(stat -c %a "$f" 2>/dev/null || stat -f %Lp "$f") owner $(stat -c %U:%G "$f" 2>/dev/null || stat -f %Su:%Sg "$f")"
    echo "  [[Influx]] keys now: $(influx_keys "$f")"
    echo "  backup: $bak"
done

[ "$rc" -eq 0 ] && echo "OK" || echo "FAILED (see above)"
exit "$rc"
