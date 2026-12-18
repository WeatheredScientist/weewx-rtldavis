#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# The root half of the lifeboat on the prod host (docs/LIFEBOAT-RUNBOOK.md). Runs ON marvin as
# root, fed over one `ssh marvin-sudo` by ops/lifeboat.sh; never run it by hand.
#
#     lifeboat_marvin_root.sh kit   STAGE [--require-stopped]  # writes the kit as a tar on STDOUT
#     lifeboat_marvin_root.sh merge STAGE [--dry-run]          # merges STAGE/lifeboat.sdb into prod's archive
#
# STAGE is always /root/weewx-lifeboat; any other path is refused before anything is touched.
#
# kit: the live weewx.conf, a consistent archive copy and the files prod bind-mounts over the
# image. While prod runs, the archive copy is the nightly `weewx.sdb.bak` (SQLite Online Backup,
# 03:15): prod's live database is not opened. With prod stopped it is an export of the live file;
# --require-stopped refuses the nightly copy (the day's `leave` uses it). Every file under the
# tenant's tree is READ AS THE TENANT, with a size cap, and the kit may hold only regular files
# and directories. Every message goes to STDERR, because STDOUT is the tar.
#
# merge: refuses unless prod and its monitor are stopped (checked before the dry run, again just
# before the write, and after it). Backs the archive up, then inserts only the rows newer than its
# last record (ops/lifeboat_merge.py). Safe to re-run: a second run finds nothing. Its last STDOUT
# line is `refill-window: FIRST LAST` (epoch seconds) or `refill-window: none`.
#
# The config holds credentials: it leaves this box only inside the tar stream, and nothing here
# prints a config value.
set -euo pipefail

[ "$(id -u)" -eq 0 ] || { echo "run as root" >&2; exit 1; }
usage() { echo "usage: $0 kit STAGE [--require-stopped] | merge STAGE [--dry-run]" >&2; exit 2; }
[ "$#" -ge 2 ] || usage
MODE=$1
STAGE=$2
OPT=${3:-}
# The one allowed stage. Checked before the cleanup trap exists: the trap removes STAGE as root.
[ "$STAGE" = /root/weewx-lifeboat ] || { echo "ABORT: the stage must be /root/weewx-lifeboat, not '$STAGE'" >&2; exit 2; }
[ -d "$STAGE" ] && [ ! -L "$STAGE" ] || { echo "ABORT: $STAGE is not a directory" >&2; exit 2; }
trap 'rm -rf "$STAGE"' EXIT
cd /

T=/srv/docker/weewx
ARCH=$T/weewx-data/archive
IMG=weatheredscientist/weewx-rtldavis:marvin-live
UNIT=weewx.service
MONITOR=weewx-monitor.service
PROD=weewx-rtldavis-v2
TUSER=t-weewx
CONFINE=(--rm --pull=never --user 996:986 --network none --cap-drop ALL --security-opt no-new-privileges
         --entrypoint /opt/weewx-venv/bin/python3)
CAP_TEXT=$((4 * 1024 * 1024))             # weewx.conf and each mounted .py
CAP_TREE=$((32 * 1024 * 1024))            # the sortedcontainers package, as a tar
CAP_ARCHIVE=$((1024 * 1024 * 1024))       # the archive (84 MB at S229)

say() { echo "$*" >&2; }
fail() { echo "ABORT: $*" >&2; exit 1; }
as_tenant() { timeout 900 runuser -u "$TUSER" -- "$@"; }

# unit_stopped UNIT: only `inactive` and `failed` count. `activating` (a crash loop between two
# starts) is not stopped, and neither is a state that could not be read.
unit_stopped() {
    local st
    st=$(systemctl show -p ActiveState --value "$1") || return 1
    case "$st" in inactive|failed) return 0 ;; *) return 1 ;; esac
}

# prod_stopped: the unit is stopped AND docker, asked successfully, shows no prod container.
prod_stopped() {
    local ids
    unit_stopped "$UNIT" || return 1
    ids=$(docker ps -q --filter "name=^${PROD}\$") || return 1
    [ -z "$ids" ]
}

# take SRC DST CAP: copy one regular file out of the tenant's tree, read as the tenant, so root
# never follows a link there to a file the tenant could not read itself.
take() {
    local src=$1 dst=$2 cap=$3 n
    [ "$(stat -c %F -- "$src" 2>/dev/null)" = "regular file" ] || fail "$src is not a regular file"
    as_tenant head -c "$((cap + 1))" -- "$src" > "$dst" || fail "could not read $src as $TUSER"
    n=$(stat -c %s -- "$dst")
    [ "$n" -le "$cap" ] || fail "$src is larger than its cap of $cap bytes"
    chmod 0600 "$dst"
}

# only_plain DIR: refuse anything under DIR that is not a regular file or a directory.
only_plain() {
    local odd
    odd=$(find "$1" ! -type f ! -type d -print -quit)
    [ -z "$odd" ] || fail "the kit holds something that is not a regular file or a directory: ${odd#"$1"/}"
}

[ -f "$STAGE/lifeboat_merge.py" ] && [ ! -L "$STAGE/lifeboat_merge.py" ] || fail "$STAGE/lifeboat_merge.py missing from the stage"
[ "$(stat -c %F -- "$ARCH/weewx.sdb" 2>/dev/null)" = "regular file" ] || fail "no regular file $ARCH/weewx.sdb"
docker image inspect "$IMG" > /dev/null 2>&1 || fail "$IMG is not in the local store"
install -d -m 0755 "$STAGE/in"
install -m 0644 "$STAGE/lifeboat_merge.py" "$STAGE/in/lifeboat_merge.py"

case "$MODE" in
kit)
    [ -z "$OPT" ] || [ "$OPT" = "--require-stopped" ] || fail "unknown argument $OPT"
    K=$STAGE/out/kit
    install -d -m 0700 "$STAGE/out" "$K" "$K/archive" "$K/mounts"
    say "== kit: config and the mounted files (read as $TUSER)"
    take "$T/weewx-data/weewx.conf" "$K/weewx.conf" "$CAP_TEXT"
    take "$T/influx.py" "$K/mounts/influx.py" "$CAP_TEXT"
    take "$T/loop_json_writer.py" "$K/mounts/loop_json_writer.py" "$CAP_TEXT"
    take "$T/weewx-data/bin/user/ogoxeUploader.py" "$K/mounts/ogoxeUploader.py" "$CAP_TEXT"
    [ "$(stat -c %F -- "$T/sortedcontainers" 2>/dev/null)" = "directory" ] || fail "$T/sortedcontainers is not a directory"
    as_tenant tar -C "$T" -cf - sortedcontainers | head -c "$((CAP_TREE + 1))" > "$STAGE/out/tree.tar" \
        || fail "could not read $T/sortedcontainers as $TUSER"
    [ "$(stat -c %s "$STAGE/out/tree.tar")" -le "$CAP_TREE" ] || fail "$T/sortedcontainers is larger than its cap"
    odd=$(tar -tvf "$STAGE/out/tree.tar" | cut -c1 | grep -v -e '^-$' -e '^d$' | sed -n 1p || true)
    [ -z "$odd" ] || fail "$T/sortedcontainers holds an entry of type '$odd'; only regular files and directories are taken"
    tar -C "$K/mounts" --no-same-owner --no-same-permissions -xf "$STAGE/out/tree.tar"
    rm -f "$STAGE/out/tree.tar"
    if prod_stopped; then
        src=live-export
        say "== kit: archive exported from the stopped live database"
        as_tenant rm -f "$ARCH/lifeboat-kit.sdb"
        docker run "${CONFINE[@]}" -e TZ=America/New_York -v "$ARCH:/a" -v "$STAGE/in:/in:ro" "$IMG" \
            /in/lifeboat_merge.py export /a/weewx.sdb /a/lifeboat-kit.sdb >&2
        take "$ARCH/lifeboat-kit.sdb" "$K/archive/weewx.sdb" "$CAP_ARCHIVE"
        as_tenant rm -f "$ARCH/lifeboat-kit.sdb"
        prod_stopped || fail "prod started while the archive was being exported"
    else
        [ "$OPT" != "--require-stopped" ] || fail "prod is not stopped ($UNIT must be inactive or failed, with no $PROD container): the nightly copy is not taken on the day"
        src=nightly-dump
        [ "$(stat -c %F -- "$ARCH/weewx.sdb.bak" 2>/dev/null)" = "regular file" ] \
            || fail "prod is running and there is no regular file $ARCH/weewx.sdb.bak to copy"
        say "== kit: archive from the nightly dump ($(date -r "$ARCH/weewx.sdb.bak" '+%Y-%m-%d %H:%M %Z')); prod's live database is not opened"
        take "$ARCH/weewx.sdb.bak" "$K/archive/weewx.sdb" "$CAP_ARCHIVE"
    fi
    {
        echo "made: $(date '+%Y-%m-%d %H:%M:%S %Z')"
        echo "archive: $src"
        echo "image: $(docker image inspect --format '{{.Id}}' "$IMG")"
        echo "tags: $(docker image inspect --format '{{join .RepoTags " "}}' "$IMG")"
    } > "$K/KIT-INFO"
    only_plain "$STAGE/out"
    sed 's/^/  /' "$K/KIT-INFO" >&2
    tar -C "$STAGE/out" -cf - kit
    say "OK: kit written to the stream. Nothing on this box was changed."
    ;;
merge)
    [ -z "$OPT" ] || [ "$OPT" = "--dry-run" ] || fail "unknown argument $OPT"
    [ -f "$STAGE/lifeboat.sdb" ] && [ ! -L "$STAGE/lifeboat.sdb" ] || fail "$STAGE/lifeboat.sdb missing from the stage"
    need_stopped() {    # need_stopped WHEN
        unit_stopped "$MONITOR" || fail "$1: $MONITOR is not stopped; it starts prod (marvinctl --tenant weewx disable --now $MONITOR)"
        prod_stopped || fail "$1: prod is not stopped ($UNIT must be inactive or failed, with no $PROD container): marvinctl --tenant weewx disable --now $UNIT"
    }
    need_stopped "before the merge"
    install -m 0644 "$STAGE/lifeboat.sdb" "$STAGE/in/lifeboat.sdb"
    run_merge() {
        docker run "${CONFINE[@]}" -e TZ=America/New_York -v "$ARCH:/a" -v "$STAGE/in:/in:ro" "$IMG" \
            /in/lifeboat_merge.py merge /a/weewx.sdb /in/lifeboat.sdb "$@"
    }
    WIN=$ARCH/lifeboat-backfill-window
    echo "== merge: dry run"
    out=$(run_merge --dry-run) || { printf '%s\n' "$out"; fail "the dry run refused; nothing was written and prod is still stopped (docs/LIFEBOAT-RUNBOOK.md, 'If the merge refuses')"; }
    printf '%s\n' "$out" | sed 's/^/  /'
    n=$(printf '%s\n' "$out" | sed -n 's/^rows to merge: \([0-9]*\)$/\1/p')
    [ -n "$n" ] || fail "could not read the row count from the dry run"
    lb_last=$(printf '%s\n' "$out" | sed -n 's/^lifeboat last record: .*(\([0-9]*\))$/\1/p')
    if [ "$OPT" = "--dry-run" ]; then
        echo "OK: dry run, nothing written."
        echo "refill-window: none"
        exit 0
    fi
    if [ "$n" -eq 0 ]; then
        # A re-run after a finished merge: the window on disk counts only if it ends at this
        # lifeboat's last record. Anything else is left over from an earlier outage.
        win=$(as_tenant head -c 64 -- "$WIN" 2>/dev/null | sed -n 1p || true)
        case "$win" in
            [0-9]*" $lb_last")
                echo "OK: nothing left to merge; the refill window of the earlier run stands."
                echo "refill-window: $win" ;;
            *)
                as_tenant rm -f "$WIN"
                echo "OK: nothing to merge and no refill window for this lifeboat."
                echo "refill-window: none" ;;
        esac
        exit 0
    fi
    bak="$ARCH/weewx.sdb.bak-lifeboat-$(date +%Y%m%d-%H%M%S)"
    as_tenant cp -p "$ARCH/weewx.sdb" "$bak"
    cmp -s "$ARCH/weewx.sdb" "$bak" || fail "the backup $bak differs from the archive; nothing was merged"
    echo "== merge: backup $bak"
    need_stopped "just before the write"
    echo "== merge: writing"
    as_tenant rm -f "$WIN"
    if ! out=$(run_merge --window /a/lifeboat-backfill-window); then
        printf '%s\n' "$out"
        fail "the merge failed and its transaction was rolled back: the archive is as it was (backup: $bak). Prod is still stopped; do NOT start it by hand. Read the lines above, then docs/LIFEBOAT-RUNBOOK.md, 'If the merge refuses'"
    fi
    printf '%s\n' "$out" | sed 's/^/  /'
    stat -c '  %n %a %U:%G' "$ARCH/weewx.sdb"
    if ! prod_stopped || ! unit_stopped "$MONITOR"; then
        fail "prod or its monitor started DURING the merge, which is committed. Stop both. If $ARCH/weewx.sdb-journal or $ARCH/weewx.sdb-wal exists, restore NOTHING and bring it to a session; otherwise restore $bak over $ARCH/weewx.sdb (runbook, 'Rollback of a merge') and run the return again"
    fi
    win=$(as_tenant head -c 64 -- "$WIN" | sed -n 1p || true)
    case "$win" in [0-9]*" "[0-9]*) ;; *) fail "the merge wrote no refill window; the archive is merged (backup: $bak), InfluxDB is not refilled" ;; esac
    echo "OK: merged. Daily summaries fill at the next weewx start; nothing was started."
    echo "refill-window: $win"
    ;;
*)
    usage
    ;;
esac
