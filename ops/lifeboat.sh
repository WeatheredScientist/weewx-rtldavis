#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# weewx on Foundation while marvin is down: every owner step as one command
# (docs/LIFEBOAT-RUNBOOK.md has the why, the order, and what stays unverified).
# Run on the owner's Mac, from this repo:
#
#     bash ops/lifeboat.sh check                  # read-only: both boxes, the image on Docker Hub
#     bash ops/lifeboat.sh kit                    # copy config + archive + mounts, marvin -> Foundation
#     bash ops/lifeboat.sh rehearse vX.Y.Z        # Foundation, whatever stick is on the front port, no network
#     bash ops/lifeboat.sh rehearse-stop
#     bash ops/lifeboat.sh leave [--past-hold]    # the day: stop prod on marvin, then a final kit
#     bash ops/lifeboat.sh start vX.Y.Z           # after the stick moved: the real lifeboat
#     bash ops/lifeboat.sh status                 # read-only
#     bash ops/lifeboat.sh stop                   # before the stick moves back: kill + export the archive
#     bash ops/lifeboat.sh return [--dry-run] [--past-hold]
#                                                 # merge into marvin's archive, start prod, refill InfluxDB
#     bash ops/lifeboat.sh refill                 # only after a failed refill: InfluxDB for the merged window, again
#     bash ops/lifeboat.sh done                   # after the merge is verified: retire Foundation's run directory
#
# Privilege: a marvin step is one `ssh marvin-sudo` hop (one Secretive touch); a Foundation step is
# one `ssh -t nas-admin sudo` (one password). No step needs both. Everything else is the tenant's
# own `marvinctl --tenant weewx` and the read-only `nasctl`. Each command stops at the first
# failure, is safe to re-run, and prints a readback, never a config value.
#
# The config and the archive travel as a stream through this Mac: marvin -> ssh -> Foundation.
# Only `return` puts a file on this Mac's disk (a temporary archive copy, which holds no credentials).
set -euo pipefail

REPO=weatheredscientist/weewx-rtldavis
UNIT=weewx.service
MONITOR=weewx-monitor.service
CONTAINER=weewx-rtldavis-v2
MC=(marvinctl --tenant weewx)
TROOT=/srv/docker/weewx
RSTAGE=/root/weewx-lifeboat
NBASE=/volume1/docker/weewx-lifeboat
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)

usage() { sed -n '6,18p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//' >&2; exit 2; }
fail() { echo "ABORT: $*" >&2; exit 1; }
step() { echo; echo "== $*"; }
has() { case " $ARGS " in *" $1 "*) return 0 ;; *) return 1 ;; esac; }

[ "$#" -ge 1 ] || usage
MODE=$1
shift
ARGS="$*"
VERSION=
for a in "$@"; do
    case "$a" in
        v[0-9]*.[0-9]*.[0-9]*) VERSION=$a ;;
        --dry-run|--past-hold) ;;
        *) usage ;;
    esac
done
cd "$HERE"

need_version() { [ -n "$VERSION" ] || fail "give the release prod runs, e.g. v2.6.0 (the image pulled is :vX.Y.Z-amd64)"; }

# CONSTANTS.md "Deploy hold": only exit 4 means no hold. A planned stop or start of prod past a
# hold needs the owner's explicit yes, which is what --past-hold records.
hold_check() {
    local rc=0 hold
    hold="$("${MC[@]}" unit marvin-hold-deploy.service </dev/null 2>&1)" || rc=$?
    case "$rc" in
        4) echo "  no deploy hold" ;;
        0) printf '  %s\n' "$(printf '%s\n' "$hold" | sed -n 1p)"
           has --past-hold || fail "marvin's deploy hold is on: re-run with --past-hold if this step is part of the held maintenance (the owner's yes, recorded on the change's issue)"
           echo "  deploy hold is on; continuing past it (--past-hold)" ;;
        *) fail "could not read marvin's deploy hold (exit $rc)" ;;
    esac
}

prod_runs() { "${MC[@]}" ps 2>/dev/null | grep "$CONTAINER" | grep -q ' Up '; }

# Send the Foundation-side script and tools to the admin's home (key auth, no password, no sudo).
nas_tools() {
    tar -C ops -cf - lifeboat_nas.sh lifeboat_conf.py lifeboat_merge.py \
        | ssh nas-admin 'umask 077 && mkdir -p lifeboat && tar -C lifeboat -xf -'
}

# One sudo on Foundation: `nas_root MODE [TAG]`.
nas_root() {
    nas_tools
    # shellcheck disable=SC2029  # $1 and $2 expand here; $PWD is meant for the remote shell
    ssh -t nas-admin "sudo bash \"\$PWD/lifeboat/lifeboat_nas.sh\" $1 \"\$PWD/lifeboat\" ${2:-}"
}

kit() {    # kit [--require-stopped]
    step "kit: marvin -> Foundation (one ssh marvin-sudo hop; the stream never lands on this Mac)"
    nas_tools
    # shellcheck disable=SC2029  # the paths are meant to expand here, on the client
    if ! tar -C ops -cf - lifeboat_marvin_root.sh lifeboat_merge.py \
        | ssh marvin-sudo "rm -rf $RSTAGE && mkdir -m 0700 $RSTAGE && tar -C $RSTAGE --no-same-owner -xf - && bash $RSTAGE/lifeboat_marvin_root.sh kit $RSTAGE ${1:-}" \
        | ssh nas-admin 'umask 077 && cat > lifeboat/lifeboat-kit.tar.part && mv lifeboat/lifeboat-kit.tar.part lifeboat/lifeboat-kit.tar'
    then
        ssh nas-admin 'rm -f lifeboat/lifeboat-kit.tar lifeboat/lifeboat-kit.tar.part' || true
        fail "the kit transfer failed; Foundation's standing kit is untouched"
    fi
    echo "  the kit is in the admin's home on Foundation; the next Foundation step installs it root-only"
}

# The way back when nothing was recorded on Foundation: there is nothing to merge, so `return`
# has no part in it. Prod first, the monitor last.
call_off() {
    echo "  marvinctl --tenant weewx enable --now $UNIT"
    echo "  marvinctl --tenant weewx enable --now $MONITOR"
}

leave_failed() {
    {
        echo
        echo "STATE: 'leave' did not finish. On marvin, $MONITOR is disabled and stopped, and $UNIT is"
        echo "disabled and stopped or about to be: PROD IS NOT RECORDING, and nothing will restart it."
        echo "Two ways out:"
        echo "  1. Fix what the lines above name and run 'bash ops/lifeboat.sh leave' again (safe to re-run)."
        echo "  2. Call the day off and bring prod back, in this order:"
        call_off
    } >&2
}

monitor_runs() { "${MC[@]}" unit "$MONITOR" </dev/null 2>/dev/null | grep -q 'Active: active (running)'; }

# InfluxDB for the merged window, read from the file the merge wrote on marvin. Sets S and E.
refill() {
    step "refill InfluxDB for the outage window (ops/backfill_container.py, dry run first)"
    local w mode
    w=$("${MC[@]}" cat "$TROOT/weewx-data/archive/lifeboat-backfill-window" 2>/dev/null | sed -n 1p || true)
    case "$w" in
        [0-9]*" "[0-9]*) ;;
        *) fail "no refill window on marvin (archive/lifeboat-backfill-window). Prod is up and the archive is merged; InfluxDB was NOT refilled" ;;
    esac
    iso() { TZ=America/New_York date -r "$1" '+%Y-%m-%dT%H:%M:%S' 2>/dev/null || TZ=America/New_York date -d "@$1" '+%Y-%m-%dT%H:%M:%S'; }
    S=$(iso "${w%% *}")
    E=$(iso "${w##* }")
    echo "  window $S -> $E ET"
    for mode in --dry-run ""; do
        # shellcheck disable=SC2086  # $mode is one flag or nothing
        if ! "${MC[@]}" exec "$CONTAINER" -- /opt/weewx-venv/bin/python3 - --start "$S" --end "$E" --require-records $mode < ops/backfill_container.py | sed 's/^/  /'; then
            echo >&2
            echo "RED: the InfluxDB refill failed. Prod is up and the archive is merged; only InfluxDB lacks $S -> $E ET." >&2
            echo "Nothing needs undoing (the refill is idempotent). Fix what the lines above name, then: bash ops/lifeboat.sh refill" >&2
            exit 1
        fi
    done
}

case "$MODE" in
check)
    step "marvin"
    "${MC[@]}" check-image "$REPO:marvin-live" | sed 's/^/  :marvin-live = /'
    "${MC[@]}" usb | grep -i 2838 | sed 's/^/  /' || echo "  no RTL2832U on marvin"
    if prod_runs; then echo "  $CONTAINER is up"; else echo "  $CONTAINER is not running"; fi
    step "Foundation"
    nasctl ps 2>/dev/null | grep -i -e NAMES -e lifeboat | sed 's/^/  /' || true
    nasctl images 2>/dev/null | grep weewx-rtldavis | sed -n '1,4p' | sed 's/^/  /' || echo "  no weewx-rtldavis image"
    printf '  front port (1-3): '
    nasctl cat /sys/bus/usb/devices/1-3/product 2>/dev/null | sed -n 1p || echo "empty"
    nasctl ls "$NBASE" 2>/dev/null | grep -e kit -e run -e rehearsal -e returned | sed 's/^/  /' || echo "  no $NBASE yet"
    if [ -n "$VERSION" ]; then
        step "Docker Hub: $REPO:$VERSION-amd64"
        curl -fsS "https://hub.docker.com/v2/repositories/$REPO/tags/$VERSION-amd64" \
            | python3 -c 'import json, sys; print("  index digest:", json.load(sys.stdin).get("digest"), "(must equal :marvin-live above)")'
    fi
    echo
    echo "Nothing was changed."
    ;;
kit)
    kit
    if [ -z "$VERSION" ]; then
        echo "  (give a version to also pull the image and install the kit now: bash ops/lifeboat.sh kit vX.Y.Z)"
        exit 0
    fi
    step "Foundation: pull $REPO:$VERSION-amd64 and install the kit (one password)"
    nas_root stage "$VERSION-amd64"
    ;;
rehearse)
    need_version
    step "Foundation: rehearsal with $REPO:$VERSION-amd64, no network (one password)"
    nas_root rehearse "$VERSION-amd64"
    ;;
rehearse-stop)
    step "Foundation: stop the rehearsal (one password)"
    nas_root rehearse-stop
    ;;
leave)
    step "deploy hold"
    hold_check
    step "stop the monitor, then prod, on marvin and keep both from starting at boot"
    # The monitor goes first, so it is not left running to mail about prod being down on purpose.
    # Disabled, so a boot during the outage does not start it; the merge also wants it stopped.
    "${MC[@]}" disable --now "$MONITOR" \
        || fail "could not disable $MONITOR. Nothing else was changed: prod still runs on marvin"
    # From here a failure leaves marvin without its monitor, and soon without prod: say so.
    trap 'rc=$?; [ "$rc" -eq 0 ] || leave_failed; exit "$rc"' EXIT
    "${MC[@]}" disable --now "$UNIT"
    for _ in $(seq 1 12); do prod_runs || break; sleep 5; done
    prod_runs && fail "$CONTAINER still runs after 60 s"
    echo "  $MONITOR and $UNIT disabled and stopped at $(TZ=America/New_York date '+%Y-%m-%d %I:%M:%S %p ET')"
    kit --require-stopped
    echo
    echo "Next: move the v3 and its antenna to Foundation's front USB port (heartofgold's step), with no other"
    echo "RTL-SDR plugged into Foundation, then: bash ops/lifeboat.sh start vX.Y.Z"
    echo "The monitor is off too, so it sends no mail; expect one marvin-prod-freshness page instead."
    echo
    echo "If the day is called off before the lifeboat recorded anything (the stick never left marvin, or is back):"
    call_off
    ;;
start)
    need_version
    step "Foundation: the real lifeboat with $REPO:$VERSION-amd64 (one password)"
    nas_root start "$VERSION-amd64"
    ;;
status)
    step "Foundation"
    nasctl ps 2>/dev/null | grep -i -e NAMES -e lifeboat | sed 's/^/  /' || true
    for t in run rehearsal; do
        log=$NBASE/$t/logs/weewx.log
        out=$(nasctl tail "$log" 600 2>/dev/null || true)
        [ -n "$out" ] || continue
        echo "  $t: archive records in the last 600 log lines: $(printf '%s\n' "$out" | grep -c 'Added record.*to database' || true)"
        printf '%s\n' "$out" | grep 'Added record.*to database' | tail -n 2 | sed 's/^/    /' || true
        echo "  $t: upload failures in the same lines: $(printf '%s\n' "$out" | grep -c -i 'restx.*fail' || true)"
    done
    ;;
stop)
    step "Foundation: kill the lifeboat and export its archive (one password)"
    nas_root stop
    echo
    echo "Next: move the v3 and its antenna back to marvin's port, then: bash ops/lifeboat.sh return"
    ;;
return)
    step "deploy hold"
    hold_check
    prod_runs && fail "$CONTAINER is running on marvin: the merge needs prod stopped"
    step "the lifeboat is stopped and its export is current"
    nps=$(nasctl ps) || fail "could not list Foundation's containers (nasctl ps)"
    if printf '%s\n' "$nps" | grep -v rehearsal | grep -q weewx-lifeboat; then
        fail "the lifeboat container still exists on Foundation: run 'bash ops/lifeboat.sh stop' first"
    fi
    # shellcheck disable=SC2029  # $NBASE is meant to expand here, on the client
    ages=$(ssh nas-admin "stat -c %Y lifeboat/lifeboat-return.sdb $NBASE/run/weewx-data/archive/weewx.sdb") \
        || fail "no export, or no lifeboat archive, on Foundation: run 'bash ops/lifeboat.sh stop' first"
    exp_t=$(printf '%s\n' "$ages" | sed -n 1p)
    arc_t=$(printf '%s\n' "$ages" | sed -n 2p)
    if [ -z "$exp_t" ] || [ -z "$arc_t" ] || [ "$exp_t" -lt "$arc_t" ]; then
        fail "the export is older than the lifeboat's archive: run 'bash ops/lifeboat.sh stop' again"
    fi
    echo "  stopped; the export is newer than the lifeboat's last write"
    step "fetch the lifeboat's archive from Foundation (a temporary copy on this Mac)"
    STAGE=$(mktemp -d)
    trap 'rm -rf "$STAGE"' EXIT
    ssh nas-admin 'cat lifeboat/lifeboat-return.sdb' > "$STAGE/lifeboat.sdb" \
        || fail "no lifeboat/lifeboat-return.sdb on Foundation: run 'bash ops/lifeboat.sh stop' first"
    cp ops/lifeboat_marvin_root.sh ops/lifeboat_merge.py "$STAGE/"
    echo "  $(wc -c < "$STAGE/lifeboat.sdb" | tr -d ' ') bytes"
    step "merge into marvin's archive (one ssh marvin-sudo hop)"
    DRY=
    has --dry-run && DRY=--dry-run
    mkdir "$STAGE/send"
    mv "$STAGE/lifeboat.sdb" "$STAGE/lifeboat_marvin_root.sh" "$STAGE/lifeboat_merge.py" "$STAGE/send/"
    # shellcheck disable=SC2029  # the paths are meant to expand here, on the client
    if ! tar -C "$STAGE/send" -cf - . \
        | ssh marvin-sudo "rm -rf $RSTAGE && mkdir -m 0700 $RSTAGE && tar -C $RSTAGE --no-same-owner -xf - && bash $RSTAGE/lifeboat_marvin_root.sh merge $RSTAGE $DRY" \
        | tee "$STAGE/merge.out"
    then
        echo >&2
        echo "ABORT: the merge hop stopped. Its own ABORT line above says whether anything was written and" >&2
        echo "whether prod is still stopped: follow that line. This script started neither prod nor its monitor." >&2
        echo "Do not start them by hand before reading 'If the merge refuses' in docs/LIFEBOAT-RUNBOOK.md." >&2
        echo "The lifeboat's records are safe on Foundation (run/ and the export) until 'done'." >&2
        exit 1
    fi
    if [ -n "$DRY" ]; then echo; echo "Dry run: prod was not started."; exit 0; fi
    win=$(sed -n 's/^refill-window: //p' "$STAGE/merge.out" | tail -n 1)
    [ -n "$win" ] || fail "the merge hop ended without a refill-window line; prod was not started"

    step "the stick is back on marvin"
    n=$("${MC[@]}" usb | grep -c -i '0bda:2838' || true)
    [ "$n" -eq 1 ] || fail "marvin shows $n RTL2832U dongles, not 1. The merge is done; plug the v3 back in and re-run 'bash ops/lifeboat.sh return' (it will find nothing left to merge)"
    "${MC[@]}" usb | grep -i '0bda:2838' | sed 's/^/  /'

    step "start prod (one start) and verify from logs/weewx.log (up to 5 minutes)"
    t0=$(TZ=America/New_York date '+%Y-%m-%d %H:%M:%S')
    "${MC[@]}" enable --now "$UNIT" \
        || fail "could not enable and start $UNIT. The merge is done and backed up; prod and $MONITOR are NOT running. Fix what the line above names, then: marvinctl --tenant weewx enable --now $UNIT, then marvinctl --tenant weewx enable --now $MONITOR, then: bash ops/lifeboat.sh refill"
    recs=0
    dongle=0
    for _ in $(seq 1 30); do
        sleep 10
        log=$("${MC[@]}" tail "$TROOT/logs/weewx.log" 800 2>/dev/null || true)
        # Log lines begin with their own local timestamp; keep the ones written after the start.
        new=$(printf '%s\n' "$log" | awk -v t0="$t0" 'substr($0, 1, 19) >= t0')
        recs=$(printf '%s\n' "$new" | grep -c 'Added record.*to database' || true)
        dongle=$(printf '%s\n' "$new" | grep -c 'dongle:' || true)
        if [ "$recs" -ge 2 ] && [ "$dongle" -ge 1 ]; then break; fi
    done
    echo "  since $t0 ET: dongle: lines $dongle, archive records $recs"
    printf '%s\n' "$new" | grep -e 'Daily summaries' -e 'backfill of daily' | tail -n 3 | sed 's/^/  /' || true
    if [ "$recs" -lt 2 ] || [ "$dongle" -lt 1 ]; then
        echo "RED: prod did not show a 'dongle:' line and two archive records within 5 minutes." >&2
        echo "The merge itself is done and backed up (archive/weewx.sdb.bak-lifeboat-*). Read: marvinctl --tenant weewx tail $TROOT/logs/weewx.log 100" >&2
        echo "$MONITOR is still disabled. Once prod is healthy: marvinctl --tenant weewx enable --now $MONITOR, then: bash ops/lifeboat.sh refill" >&2
        exit 1
    fi

    step "the monitor, last"
    "${MC[@]}" enable --now "$MONITOR" \
        || fail "could not enable and start $MONITOR. Prod is up and the archive is merged; the monitor is OFF and InfluxDB is not refilled. Then: marvinctl --tenant weewx enable --now $MONITOR, and: bash ops/lifeboat.sh refill"
    echo "  $MONITOR enabled and started"


    if [ "$win" = none ]; then
        echo
        echo "GREEN: prod is back on marvin. The lifeboat held no new records, so nothing was refilled."
        echo "Left: 'bash ops/lifeboat.sh done'."
        exit 0
    fi
    refill

    echo
    echo "GREEN: prod is back on marvin with the lifeboat's records merged and InfluxDB refilled."
    echo "The dashboard's nightly rollup (05:15 UTC) rebuilds the window ($S -> $E ET) by itself."
    echo "Left: 'bash ops/lifeboat.sh done' once the merge is verified."
    ;;
refill)
    prod_runs || fail "$CONTAINER is not running on marvin: the refill runs inside it"
    refill
    echo
    if ! monitor_runs; then
        echo "RED: InfluxDB is refilled for $S -> $E ET, but $MONITOR is not running: nobody is paged if prod stops." >&2
        echo "Then: marvinctl --tenant weewx enable --now $MONITOR" >&2
        exit 1
    fi
    echo "GREEN: InfluxDB refilled for $S -> $E ET, and $MONITOR is running."
    ;;
done)
    step "Foundation: retire the run directory (one password)"
    nas_root "done"
    ;;
*)
    usage
    ;;
esac
