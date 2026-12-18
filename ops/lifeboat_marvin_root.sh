#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# The root half of the lifeboat on the prod host (docs/LIFEBOAT-RUNBOOK.md). Runs ON marvin as
# root, fed over one `ssh marvin-sudo` by ops/lifeboat.sh; never run it by hand.
#
#     lifeboat_marvin_root.sh kit   STAGE              # writes the kit as a tar on STDOUT
#     lifeboat_marvin_root.sh merge STAGE [--dry-run]  # merges STAGE/in/lifeboat.sdb into prod's archive
#
# kit: the live weewx.conf, a consistent archive copy and the files prod bind-mounts over the
# image. While weewx.service runs, the archive copy is the nightly `weewx.sdb.bak` (SQLite Online
# Backup, 03:15): prod's live database is not opened. With the unit stopped it is an export of the
# live file. Every message goes to STDERR, because STDOUT is the tar.
#
# merge: refuses while weewx.service is active. Backs the archive up, then inserts only the rows
# newer than its last record (ops/lifeboat_merge.py). Safe to re-run: a second run finds nothing.
#
# The config holds credentials: it leaves this box only inside the tar stream, and nothing here
# prints a config value.
set -euo pipefail

[ "$(id -u)" -eq 0 ] || { echo "run as root" >&2; exit 1; }
[ "$#" -ge 2 ] || { echo "usage: $0 kit|merge STAGE [--dry-run]" >&2; exit 2; }
MODE=$1
STAGE=$2
DRY=${3:-}
T=/srv/docker/weewx
ARCH=$T/weewx-data/archive
IMG=weatheredscientist/weewx-rtldavis:marvin-live
UNIT=weewx.service
CONFINE=(--rm --pull=never --user 996:986 --network none --cap-drop ALL --security-opt no-new-privileges
         --entrypoint /opt/weewx-venv/bin/python3)
trap 'rm -rf "$STAGE"' EXIT

say() { echo "$*" >&2; }
fail() { echo "ABORT: $*" >&2; exit 1; }

[ -f "$STAGE/lifeboat_merge.py" ] || fail "$STAGE/lifeboat_merge.py missing from the stage"
[ -f "$ARCH/weewx.sdb" ] || fail "no $ARCH/weewx.sdb"
docker image inspect "$IMG" > /dev/null 2>&1 || fail "$IMG is not in the local store"
install -d -m 0755 "$STAGE/in"
install -m 0644 "$STAGE/lifeboat_merge.py" "$STAGE/in/lifeboat_merge.py"

active=0
systemctl is-active --quiet "$UNIT" && active=1

case "$MODE" in
kit)
    K=$STAGE/out/kit
    install -d -m 0700 "$STAGE/out" "$K" "$K/archive" "$K/mounts"
    say "== kit: config and the mounted files"
    install -m 0600 "$T/weewx-data/weewx.conf" "$K/weewx.conf"
    cp -p "$T/influx.py" "$T/loop_json_writer.py" "$T/weewx-data/bin/user/ogoxeUploader.py" "$K/mounts/"
    cp -rp "$T/sortedcontainers" "$K/mounts/sortedcontainers"
    if [ "$active" -eq 1 ]; then
        src=nightly-dump
        [ -f "$ARCH/weewx.sdb.bak" ] || fail "weewx.service is running and there is no $ARCH/weewx.sdb.bak to copy"
        say "== kit: archive from the nightly dump ($(date -r "$ARCH/weewx.sdb.bak" '+%Y-%m-%d %H:%M %Z')); prod's live database is not opened"
        cp -p "$ARCH/weewx.sdb.bak" "$K/archive/weewx.sdb"
    else
        src=live-export
        [ -z "$(docker ps -q --filter name='^weewx-rtldavis-v2$')" ] || fail "weewx.service is inactive but the container still runs"
        say "== kit: archive exported from the stopped live database"
        rm -f "$ARCH/lifeboat-kit.sdb"
        docker run "${CONFINE[@]}" -e TZ=America/New_York -v "$ARCH:/a" -v "$STAGE/in:/in:ro" "$IMG" \
            /in/lifeboat_merge.py export /a/weewx.sdb /a/lifeboat-kit.sdb >&2
        mv "$ARCH/lifeboat-kit.sdb" "$K/archive/weewx.sdb"
    fi
    {
        echo "made: $(date '+%Y-%m-%d %H:%M:%S %Z')"
        echo "archive: $src"
        echo "image: $(docker image inspect --format '{{.Id}}' "$IMG")"
        echo "tags: $(docker image inspect --format '{{join .RepoTags " "}}' "$IMG")"
    } > "$K/KIT-INFO"
    sed 's/^/  /' "$K/KIT-INFO" >&2
    tar -C "$STAGE/out" -cf - kit
    say "OK: kit written to the stream. Nothing on this box was changed."
    ;;
merge)
    [ -z "$DRY" ] || [ "$DRY" = "--dry-run" ] || fail "unknown argument $DRY"
    [ -f "$STAGE/lifeboat.sdb" ] || fail "$STAGE/lifeboat.sdb missing from the stage"
    [ "$active" -eq 0 ] || fail "$UNIT is active: stop it first (marvinctl --tenant weewx disable --now $UNIT)"
    [ -z "$(docker ps -q --filter name='^weewx-rtldavis-v2$')" ] || fail "the prod container still runs"
    install -m 0644 "$STAGE/lifeboat.sdb" "$STAGE/in/lifeboat.sdb"
    run_merge() {
        docker run "${CONFINE[@]}" -e TZ=America/New_York -v "$ARCH:/a" -v "$STAGE/in:/in:ro" "$IMG" \
            /in/lifeboat_merge.py merge /a/weewx.sdb /in/lifeboat.sdb "$@"
    }
    echo "== merge: dry run"
    out=$(run_merge --dry-run) || { printf '%s\n' "$out"; fail "the dry run refused (see docs/LIFEBOAT-RUNBOOK.md, 'If the merge refuses')"; }
    printf '%s\n' "$out" | sed 's/^/  /'
    n=$(printf '%s\n' "$out" | sed -n 's/^rows to merge: \([0-9]*\)$/\1/p')
    [ -n "$n" ] || fail "could not read the row count from the dry run"
    if [ "$n" -eq 0 ] || [ "$DRY" = "--dry-run" ]; then
        echo "OK: nothing written."
        exit 0
    fi
    bak="$ARCH/weewx.sdb.bak-lifeboat-$(date +%Y%m%d-%H%M%S)"
    runuser -u t-weewx -- cp -p "$ARCH/weewx.sdb" "$bak"
    cmp -s "$ARCH/weewx.sdb" "$bak" || fail "the backup $bak differs from the archive"
    echo "== merge: backup $bak"
    echo "== merge: writing"
    run_merge --window /a/lifeboat-backfill-window | sed 's/^/  /'
    stat -c '  %n %a %U:%G' "$ARCH/weewx.sdb"
    echo "OK: merged. Daily summaries fill at the next weewx start; nothing was started."
    ;;
*)
    echo "usage: $0 kit|merge STAGE [--dry-run]" >&2
    exit 2
    ;;
esac
