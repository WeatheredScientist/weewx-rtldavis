#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# The lifeboat on Foundation (docs/LIFEBOAT-RUNBOOK.md): weewx on the NAS while marvin is down.
# Runs ON the NAS as root under one sudo, started by ops/lifeboat.sh; never run it by hand.
#
#     lifeboat_nas.sh stage    STAGE TAG    # pull the image, take a kit left in STAGE; starts nothing
#     lifeboat_nas.sh start    STAGE TAG    # the real lifeboat: the prod stick on the front port, uploads on
#     lifeboat_nas.sh rehearse STAGE TAG    # the same shape with no network, in its own directory
#     lifeboat_nas.sh stop     STAGE        # kill it and export its archive to STAGE for the way back
#     lifeboat_nas.sh rehearse-stop STAGE   # kill the rehearsal; its data stays for reading
#     lifeboat_nas.sh done     STAGE        # after the merge is verified: retire the run directory
#
# STAGE is the directory in the admin's home that ops/lifeboat.sh filled (this script, the two
# Python tools, and a kit tar when one was just made). Every mode stops at the first failure, is
# safe to re-run, and prints a readback. Nothing here prints a config value.
#
# The container is MARVIN-DEC-0229's confined shape (no --privileged, --cap-drop ALL,
# no-new-privileges, ONE device node, a memory cap, the capped json-file log, `docker kill`) with
# two departures the real lifeboat needs: the default bridge network, because the uploaders and the
# barometer fetch reach the internet, and --restart unless-stopped, because the driver exits on a
# lost decoder and expects to be restarted (DEC-0237). The rehearsal keeps --network none, so it
# cannot post anywhere while prod is live.
set -euo pipefail

[ "$(id -u)" -eq 0 ] || { echo "run as root" >&2; exit 1; }
[ "$#" -ge 2 ] || { echo "usage: $0 stage|start|rehearse|stop|rehearse-stop|done STAGE [TAG]" >&2; exit 2; }
MODE=$1
STAGE=$2
TAG=${3:-}

D=/usr/local/bin/docker                 # DSM's sudo does not search /usr/local/bin
REPO=weatheredscientist/weewx-rtldavis
BASE=/volume1/docker/weewx-lifeboat
KIT=$BASE/kit                           # the standing kit: config (0600) + archive seed + mounts
RUN=$BASE/run                           # the real lifeboat's data; exists = records not yet retired
REH=$BASE/rehearsal
OPS=$BASE/ops                           # root-owned copies of the tools (STAGE is the admin's, 0700)
NAME=weewx-lifeboat
RNAME=weewx-lifeboat-rehearsal
PORT=${LIFEBOAT_PORT:-1-3}              # Foundation's front USB port
GAIN=${LIFEBOAT_GAIN:-496}              # the v3's gain at Foundation's antenna position (DEC-0115)
VENV=/opt/weewx-venv/lib/python3.14/site-packages
CONFINE=(--user 0 --cap-drop ALL --security-opt no-new-privileges)

say() { printf '\n== %s\n' "$*"; }
fail() { echo "ABORT: $*" >&2; exit 1; }
need_tag() {
    case "$TAG" in v[0-9]*.[0-9]*.[0-9]*) ;; *) fail "give the image tag, e.g. v2.6.0-amd64" ;; esac
    IMG=$REPO:$TAG
}
running() { [ "$($D inspect --format '{{.State.Running}}' "$1" 2>/dev/null || echo false)" = true ]; }
exists() { $D inspect "$1" > /dev/null 2>&1; }

[ -x "$D" ] || fail "no $D: Container Manager is not installed"
[ -d "$STAGE" ] || fail "no stage directory $STAGE"

take_tools() {
    install -d -m 0755 "$BASE" "$OPS"
    for f in lifeboat_conf.py lifeboat_merge.py; do
        [ -f "$STAGE/$f" ] || fail "$STAGE/$f missing from the stage"
        install -m 0644 "$STAGE/$f" "$OPS/$f"
    done
}

pull_image() {
    say "image $IMG"
    $D image inspect "$IMG" > /dev/null 2>&1 || $D pull "$IMG"
    $D image inspect --format '  digest: {{join .RepoDigests " "}}' "$IMG"
    $D run --rm "${CONFINE[@]}" --network none "$IMG" test -d "$VENV/user" \
        || fail "$IMG has no $VENV/user: the mount targets below would be wrong"
}

take_kit() {
    say "kit"
    if [ -f "$STAGE/lifeboat-kit.tar" ]; then
        rm -rf "$BASE/kit.new"
        install -d -m 0700 "$BASE/kit.new"
        # Only regular files and directories may arrive: anything else in the kit would be
        # followed here, by root and then by a container with network.
        odd=$(tar -tvf "$STAGE/lifeboat-kit.tar" | cut -c1 | grep -v -e '^-$' -e '^d$' | sed -n 1p || true)
        [ -z "$odd" ] || fail "the kit tar holds an entry of type '$odd'; the old kit is untouched"
        tar -C "$BASE/kit.new" --no-same-owner -xf "$STAGE/lifeboat-kit.tar"
        odd=$(find "$BASE/kit.new" ! -type f ! -type d -print | sed -n 1p)
        [ -z "$odd" ] || fail "the kit holds something that is not a regular file or a directory; the old kit is untouched"
        for f in weewx.conf archive/weewx.sdb mounts/influx.py mounts/loop_json_writer.py \
                 mounts/ogoxeUploader.py mounts/sortedcontainers KIT-INFO; do
            [ -e "$BASE/kit.new/kit/$f" ] || fail "the kit tar has no $f (a cut-off transfer?); the old kit is untouched"
        done
        rm -rf "$KIT"
        mv "$BASE/kit.new/kit" "$KIT"
        rm -rf "$BASE/kit.new" "$STAGE/lifeboat-kit.tar"
        chown -R 0:0 "$KIT"
        chmod 0700 "$KIT"
        chmod 0600 "$KIT/weewx.conf"
        echo "  new kit installed"
    else
        echo "  no new kit in the stage; using the standing one"
    fi
    [ -f "$KIT/weewx.conf" ] || fail "no kit at $KIT: run 'bash ops/lifeboat.sh kit' first"
    odd=$(find "$KIT" ! -type f ! -type d -print | sed -n 1p)
    [ -z "$odd" ] || fail "the standing kit holds something that is not a regular file or a directory"
    sed 's/^/  /' "$KIT/KIT-INFO"
    stat -c '  archive seed: %s bytes, %y' "$KIT/archive/weewx.sdb"
    # The kit names the image prod ran when it was made. A different image is allowed (a release
    # may have landed since), but it is said out loud.
    want=$(sed -n 's/^image: sha256:\([0-9a-f]\{12\}\).*/\1/p' "$KIT/KIT-INFO")
    if [ -n "$want" ] && ! $D image inspect --format '{{join .RepoDigests " "}}' "$IMG" | grep -q "sha256:$want"; then
        echo "  NOTE: $IMG is not the image prod ran when the kit was made (sha256:$want…)."
    fi
}

resolve_node() {    # resolve_node real|rehearse -> NODE, SERIAL
    say "the dongle on USB port $PORT"
    local s=/sys/bus/usb/devices/$PORT n=0 d
    [ -d "$s" ] || fail "nothing is plugged into USB port $PORT"
    [ "$(cat "$s/idVendor"):$(cat "$s/idProduct")" = "0bda:2838" ] || fail "the device on port $PORT is not an RTL2832U (0bda:2838)"
    for d in /sys/bus/usb/devices/*/idProduct; do
        [ "$(cat "$d")" = 2838 ] && [ "$(cat "${d%idProduct}idVendor")" = 0bda ] && n=$((n + 1))
    done
    [ "$n" -eq 1 ] || fail "$n RTL2832U dongles are plugged in; the lifeboat wants exactly one (unplug the other)"
    local product
    product=$(cat "$s/product" 2>/dev/null || echo unknown)
    echo "  $(cat "$s/manufacturer" 2>/dev/null || echo unknown) / $product"
    if [ "$1" = real ]; then
        [ "$product" = RTL2838UHIDIR ] || fail "port $PORT holds '$product', not the prod v3 (RTL2838UHIDIR): move the prod stick here first"
    fi
    NODE=$(printf '/dev/bus/usb/%03d/%03d' "$(cat "$s/busnum")" "$(cat "$s/devnum")")
    [ -c "$NODE" ] || fail "no device node $NODE"
    SERIAL=$(cat "$s/serial" 2>/dev/null || true)
    echo "  node $NODE"
}

seed_tree() {       # seed_tree DIR: a fresh data directory from the standing kit
    local t=$1
    install -d -m 0755 "$t" "$t/weewx-data" "$t/weewx-data/archive" "$t/weewx-data/feed" \
        "$t/logs" "$t/mounts" "$t/nas-lease"
    install -m 0600 "$KIT/weewx.conf" "$t/weewx-data/weewx.conf"
    cp "$KIT/archive/weewx.sdb" "$t/weewx-data/archive/weewx.sdb"
    cp -r "$KIT/mounts/." "$t/mounts/"
    $D run --rm "${CONFINE[@]}" --network none --entrypoint /opt/weewx-venv/bin/python3 \
        -v "$t/weewx-data/weewx.conf:/conf/weewx.conf" -v "$OPS:/ops:ro" "$IMG" \
        /ops/lifeboat_conf.py apply /conf/weewx.conf "$GAIN" | sed 's/^/  /'
    echo "$IMG" > "$t/IMAGE"
}

run_container() {   # run_container NAME DIR RESTART [extra docker args...]
    local name=$1 t=$2 restart=$3
    shift 3
    local dev=()
    [ -z "$SERIAL" ] || dev=(-e "RTLSDR_DEVICE=$SERIAL")
    $D run -d --name "$name" --restart "$restart" "${CONFINE[@]}" --memory 512m \
        --log-driver json-file --log-opt max-size=10m --log-opt max-file=3 \
        --device "$NODE" "$@" \
        -e HOME=/tmp -e TZ=America/New_York -e BIAS_TEE=0 ${dev[@]+"${dev[@]}"} \
        -v "$t/weewx-data:/opt/weewx-data" -v "$t/logs:/var/log/weewx" \
        -v "$t/mounts/influx.py:$VENV/user/influx.py:ro" \
        -v "$t/mounts/loop_json_writer.py:$VENV/user/loop_json_writer.py:ro" \
        -v "$t/mounts/ogoxeUploader.py:$VENV/user/ogoxeUploader.py:ro" \
        -v "$t/mounts/sortedcontainers:$VENV/sortedcontainers:ro" \
        -v "$t/nas-lease:/nas-lease:ro" \
        "$IMG" > /dev/null
    echo "  started $(date '+%Y-%m-%d %H:%M:%S %Z')"
}

readback() {        # readback NAME DIR: wait up to 5 minutes for the dongle line and two records
    local name=$1 log=$2/logs/weewx.log dongle=0 recs=0
    say "readback (up to 5 minutes)"
    for _ in $(seq 1 30); do
        sleep 10
        dongle=$(grep -c 'dongle:' "$log" 2>/dev/null || true)
        recs=$(grep -c 'Added record.*to database' "$log" 2>/dev/null || true)
        [ "${recs:-0}" -ge 2 ] && [ "${dongle:-0}" -ge 1 ] && break
    done
    $D ps -a --filter "name=^${name}$" --format '  {{.Names}}: {{.Status}}'
    echo "  dongle: lines ${dongle:-0}, archive records ${recs:-0}"
    grep 'Added record.*to database' "$log" 2>/dev/null | tail -n 2 | sed 's/^/  /' || true
    if [ "${recs:-0}" -ge 2 ] && [ "${dongle:-0}" -ge 1 ]; then
        echo "GREEN: decoding and archiving."
    else
        echo "RED: no 'dongle:' line and two archive records within 5 minutes. Read $log" >&2
        exit 1
    fi
}

remove() {          # remove NAME: no restart, kill, remove; each step tolerant of "already gone"
    if exists "$1"; then
        $D update --restart=no "$1" > /dev/null
        running "$1" && $D kill "$1" > /dev/null
        $D rm "$1" > /dev/null
        echo "  $1 killed and removed"
    else
        echo "  no container $1"
    fi
}

case "$MODE" in
stage)
    need_tag
    take_tools
    pull_image
    take_kit
    echo
    echo "OK: staged. Nothing was started."
    ;;
start)
    need_tag
    take_tools
    pull_image
    take_kit
    exists "$RNAME" && fail "the rehearsal container $RNAME exists: run 'bash ops/lifeboat.sh rehearse-stop' first"
    resolve_node real
    if running "$NAME" && [ "$($D inspect --format '{{range .HostConfig.Devices}}{{.PathOnHost}}{{end}}' "$NAME")" = "$NODE" ]; then
        say "$NAME already runs on $NODE; left alone"
        $D ps --filter "name=^${NAME}$" --format '  {{.Names}}: {{.Status}}'
        grep 'Added record.*to database' "$RUN/logs/weewx.log" 2>/dev/null | tail -n 2 | sed 's/^/  /' || true
        exit 0
    fi
    say "data directory $RUN"
    if [ -d "$RUN" ]; then
        echo "  exists (since $(date -r "$RUN/IMAGE" '+%Y-%m-%d %H:%M' 2>/dev/null || echo unknown)): reused as is, so the records in it are kept."
        echo "  If that outage was already merged back, run 'bash ops/lifeboat.sh done' and start again."
        echo "$IMG" > "$RUN/IMAGE"
    else
        seed_tree "$RUN"
    fi
    say "start $NAME"
    remove "$NAME"
    run_container "$NAME" "$RUN" unless-stopped
    readback "$NAME" "$RUN"
    ;;
rehearse)
    need_tag
    take_tools
    pull_image
    take_kit
    running "$NAME" && fail "the real lifeboat $NAME is running"
    resolve_node rehearse
    say "outbound check from the bridge network (a TLS handshake, no data sent)"
    $D run --rm "${CONFINE[@]}" "$IMG" /opt/weewx-venv/bin/python3 -c 'import socket, ssl; h = "rtupdate.wunderground.com"; s = ssl.create_default_context().wrap_socket(socket.create_connection((h, 443), 10), server_hostname=h); print("  egress ok:", s.version()); s.close()' \
        || echo "  RED: no outbound TLS from the bridge network; the real lifeboat's uploads would fail" >&2
    say "data directory $REH (wiped and reseeded)"
    remove "$RNAME"
    rm -rf "$REH"
    seed_tree "$REH"
    say "start $RNAME (--network none: it cannot post anywhere)"
    run_container "$RNAME" "$REH" no --network none
    readback "$RNAME" "$REH"
    ;;
stop)
    take_tools
    say "stop $NAME"
    remove "$NAME"
    [ -f "$RUN/weewx-data/archive/weewx.sdb" ] || fail "no lifeboat archive under $RUN"
    IMG=$(cat "$RUN/IMAGE")
    say "export the archive for the way back"
    rm -f "$RUN/weewx-data/archive/lifeboat-return.sdb"
    $D run --rm "${CONFINE[@]}" --network none -e TZ=America/New_York --entrypoint /opt/weewx-venv/bin/python3 \
        -v "$RUN/weewx-data/archive:/a" -v "$OPS:/ops:ro" "$IMG" \
        /ops/lifeboat_merge.py export /a/weewx.sdb /a/lifeboat-return.sdb | sed 's/^/  /'
    mv "$RUN/weewx-data/archive/lifeboat-return.sdb" "$STAGE/lifeboat-return.sdb"
    chown "${SUDO_UID:-0}:${SUDO_GID:-0}" "$STAGE/lifeboat-return.sdb"
    chmod 0600 "$STAGE/lifeboat-return.sdb"
    stat -c '  %n: %s bytes, mode %a' "$STAGE/lifeboat-return.sdb"
    echo
    echo "OK: stopped and exported. $RUN is kept until 'done'."
    ;;
rehearse-stop)
    say "stop $RNAME"
    remove "$RNAME"
    echo "OK: $REH is kept for reading; the next rehearsal wipes it."
    ;;
done)
    exists "$NAME" && fail "$NAME still exists: run 'bash ops/lifeboat.sh stop' first"
    [ -d "$RUN" ] || { echo "OK: no run directory; nothing to retire."; exit 0; }
    dst=$BASE/returned-$(date +%Y%m%d-%H%M%S)
    rm -f "$RUN/weewx-data/weewx.conf"      # the standing kit keeps the one config copy
    mv "$RUN" "$dst"
    rm -f "$STAGE/lifeboat-return.sdb"
    echo "OK: run directory retired to $dst (archive and logs, no config)."
    ;;
*)
    echo "usage: $0 stage|start|rehearse|stop|rehearse-stop|done STAGE [TAG]" >&2
    exit 2
    ;;
esac
