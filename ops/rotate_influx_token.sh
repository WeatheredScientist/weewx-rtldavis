#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Replace weewx's InfluxDB write token as ONE owner command.
# Run on the owner's Mac, from this repo:
#
#     bash ops/rotate_influx_token.sh --check        # read-only preflight and the plan (the default)
#     bash ops/rotate_influx_token.sh --go           # the rotation (one Touch ID, no password)
#     bash ops/rotate_influx_token.sh --rollback     # put the old token back (one Touch ID)
#     bash ops/rotate_influx_token.sh --delete-old   # a day later: delete the deactivated old token
#
# Privilege: --go and --rollback each make one `ssh marvin-sudo` hop, which feeds
# ops/rotate_influx_token_root.py to python3 on stdin (nothing is staged on the box). Everything
# else is the tenant's own `marvinctl --tenant weewx`. No token reaches this Mac, a command line or
# a log: the output carries fingerprints and authorization IDs only.
#
# --go, in order:
#   hold       marvin's deploy hold (CONSTANTS.md, Deploy hold): only exit 4 means no hold.
#   preflight  no antenna or gain campaign running; the live conf and weewx.conf.rx-baseline hold the
#              same token; the InfluxDB CLI answers; weewx is publishing.
#   root hop   sweep the box for any other holder of the old token (one unlisted hit stops here), mint
#              a token that can only write the weewx bucket, probe it, back up and edit both configs.
#   restart    marvinctl restart weewx.service. Expect about 2 missed archive records.
#   prove      3 new records published after the restart, no Influx error, and the newest point in the
#              bucket is younger than the restart.
#   revoke     deactivate the old token, then need 2 more published records. If they do not come, the
#              old token is reactivated and the run ends red. Deactivated = refused by InfluxDB, but
#              one command brings it back, which a delete does not. --delete-old finishes the job.
#
# A failure before `revoke` leaves the old token working. Safe to re-run: --go picks up where an
# interrupted run stopped. Do not start it between 11:45 PM and 12:15 AM ET (the log it reads rolls
# over at midnight) or between 3:10 and 3:40 AM ET (the nightly backups).
#
# Afterward: a config restored from conf-archive/ holds a dead token, so fix its token line; an
# InfluxDB restored from a backup older than the rotation brings the old token back and lacks the new
# one, so rotate again; and any lifeboat use needs a fresh kit (docs/LIFEBOAT-RUNBOOK.md).
set -euo pipefail

T=/srv/docker/weewx
LIVE=$T/weewx-data/weewx.conf
BASE=$T/weewx.conf.rx-baseline
STATE=weewx-data/conf-archive/influx-rotation.json
LOG=$T/logs/weewx.log
UNIT=weewx.service
WEEWX=weewx-rtldavis-v2
INFLUX=weewx-influxdb
ROOT_HALF=ops/rotate_influx_token_root.py
MC=(marvinctl --tenant weewx)
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)

usage() { echo "usage: bash ops/rotate_influx_token.sh [--check|--go|--rollback|--delete-old]" >&2; exit 2; }
[ "$#" -le 1 ] || usage
MODE=${1:---check}
case "$MODE" in --check|--go|--rollback|--delete-old) ;; *) usage ;; esac

fail() { echo "ABORT: $*" >&2; exit 1; }
step() { echo; echo "== $*"; }
cd "$HERE"

hold_check() {
    step "deploy hold"
    local rc=0 hold
    hold="$("${MC[@]}" unit marvin-hold-deploy.service </dev/null 2>&1)" || rc=$?
    case "$rc" in
        4) echo "  no hold (exit 4)" ;;
        0) printf '%s\n' "$hold" | sed -n 1p >&2; fail "marvin's deploy hold is set: a restart past it needs the owner's explicit yes, recorded on the change's issue" ;;
        *) fail "could not read marvin's deploy hold (exit $rc)" ;;
    esac
}

# The fingerprint of the token in a config, from marvinctl's server-side redactor.
conf_fp() {
    local out
    out=$("${MC[@]}" conf "$1" Influx </dev/null) || fail "could not read $1"
    printf '%s\n' "$out" | sed -n 's/^ *token = <REDACTED:\(sha256-[0-9a-f]\{8\}\)>$/\1/p'
}

# One value from the rotation's state file (IDs and fingerprints only); empty when there is none.
load_state() { STATE_JSON=$("${MC[@]}" cat "$T/$STATE" </dev/null 2>/dev/null || true); }
state() { printf '%s\n' "$STATE_JSON" | sed -n "s/.*\"$1\": \"\([0-9a-z-]*\)\".*/\1/p"; }
need_id() { [[ "$1" =~ ^[0-9a-f]{16}$ ]] || fail "$T/$STATE does not name $2 authorization; bring it to a session"; }

# auth_api METHOD [ID [STATUS]]: one request to InfluxDB's authorizations API, made inside the container
# with the CLI's own operator login. Only the HTTP code comes out: the answer's body holds raw tokens,
# and the login goes from a shell builtin to curl's stdin, never onto a command line.
auth_api() {
    local body=
    [ -z "${3:-}" ] || body="-H 'Content-Type: application/json' -d '{\"status\":\"$3\"}'"
    {
        cat <<'EOF'
t=$(awk '/^[[:space:]]*\[/ { k = ""; a = 0 }
    /^[[:space:]]*token[[:space:]]*=/ { k = $0; sub(/^[^"]*"/, "", k); sub(/".*/, "", k) }
    /^[[:space:]]*active[[:space:]]*=[[:space:]]*true/ { a = 1 }
    a && k != "" { print k; exit }' "${INFLUX_CONFIGS_PATH:-/etc/influxdb2/influx-configs}")
EOF
        printf '%s\n' "printf 'header = \"Authorization: Token %s\"\\n' \"\$t\" | curl -s --max-time 15 -o /dev/null -w '%{http_code}' -K - -X $1 $body http://localhost:8086/api/v2/authorizations${2:+/$2} 2>/dev/null"
    } | "${MC[@]}" exec "$INFLUX" -- sh
}
# `influx auth active` and `influx auth inactive` send no login in the CLI prod has (they are defined
# without the login options, so the server answers "token required"): those two go through the API.
# `influx auth delete` works. Its output stays in the container, because it prints the raw token.
auth_do() {      # auth_do active|inactive|delete ID
    local code
    if [ "$1" = delete ]; then
        printf 'influx auth delete --id %s > /dev/null 2>&1\n' "$2" | "${MC[@]}" exec "$INFLUX" -- sh
        return
    fi
    code=$(auth_api PATCH "$2" "$1") || true
    [ "$code" = 200 ] || { echo "  InfluxDB answered HTTP ${code:-nothing} to setting $2 $1" >&2; return 1; }
}
# auth_status ID: active, inactive, or absent. Fails when InfluxDB cannot be asked, so that an outage
# is never read as "the token is gone".
auth_status() {
    # shellcheck disable=SC2016  # ${s} is for the shell inside the container
    printf '%s\n' "influx auth list --json > /dev/null 2>&1 || exit 1" \
        "s=\$(influx auth list --id $1 --json 2>/dev/null | sed -n 's/.*\"status\": *\"\\([a-z]*\\)\".*/\\1/p')" \
        'echo "${s:-absent}"' | "${MC[@]}" exec "$INFLUX" -- sh
}

# need_weewx_write ID WHAT: the state file sits where the weewx container can write, so before an
# authorization it names is deactivated or deleted, check it can do exactly one thing: write the weewx
# bucket. Only a yes or a no leaves the container.
need_weewx_write() {
    local answer
    # shellcheck disable=SC2016  # ${b} and $p are for the shell inside the container
    answer=$(printf '%s\n' \
        "b=\$(influx bucket list --org eaglehunt --name weewx --json 2>/dev/null | tr -d '[:space:]' | sed -n 's/.*[{,]\"id\":\"\([0-9a-f]\{16\}\)\".*/\1/p')" \
        "p=\$(influx auth list --id $1 --json 2>/dev/null | tr -d '[:space:]' | sed -n 's/.*\"permissions\":\[\([^]]*\)\].*/\1/p')" \
        'case "${b:-none} $p" in "$b \"write:orgs/"*"/buckets/$b\"") case "$p" in *,*) echo no ;; *) echo yes ;; esac ;; *) echo no ;; esac' \
        | "${MC[@]}" exec "$INFLUX" -- sh) || answer=
    [ "$answer" = yes ] || fail "$2 token ($1) did not prove to be a write-only token for the weewx bucket, so it was left alone. Bring it to a session"
}

now_et() { TZ=America/New_York date '+%Y-%m-%d %H:%M:%S'; }

# wait_published SINCE N: up to 5 minutes for N records published to InfluxDB after SINCE, no Influx
# error among the same lines. Reads the log file, not container stdout (restart_release.sh says why).
wait_published() {
    local since=$1 want=$2 new good bad
    for _ in $(seq 1 30); do
        sleep 10
        new=$("${MC[@]}" tail "$LOG" 800 </dev/null 2>/dev/null | awk -v t="$since" 'substr($0, 1, 19) >= t' || true)
        good=$(printf '%s\n' "$new" | grep -c 'Influx: Published record' || true)
        bad=$(printf '%s\n' "$new" | grep 'Influx' | grep -c -e ERROR -e CRITICAL -e 'Bad login' -e 'Failed to publish' || true)
        if [ "$bad" -gt 0 ]; then echo "  since $since ET: $good published, $bad Influx error lines"; return 1; fi
        if [ "$good" -ge "$want" ]; then echo "  since $since ET: $good published, no Influx error"; return 0; fi
    done
    echo "  since $since ET: only $good of $want published in 5 minutes"
    return 1
}

# The epoch of the newest point in the bucket, asked of InfluxDB itself.
newest_point() {
    printf '%s\n' 'from(bucket: "weewx") |> range(start: -15m) |> filter(fn: (r) => r._measurement == "record" and r._field == "outTemp_F") |> group() |> last() |> map(fn: (r) => ({_value: int(v: r._time) / 1000000000}))' \
        | "${MC[@]}" exec "$INFLUX" -- influx query --raw - 2>/dev/null | tr -d '\r' | sed -n 's/^,.*,\([0-9]\{10\}\)$/\1/p' | tail -n 1
}

root_half() {    # root_half place|rollback
    # shellcheck disable=SC2029  # $1 is one of two literals and is meant to expand here
    ssh marvin-sudo "/usr/bin/python3 -I - $1" < "$ROOT_HALF"
}

restart_weewx() {
    step "restart $UNIT"
    started_at=$(now_et)
    started=$(date +%s)
    "${MC[@]}" restart "$UNIT"
}

preflight() {
    step "preflight"
    if "${MC[@]}" stat "$T/logs/campaign.inhibit" </dev/null >/dev/null 2>&1; then
        fail "a campaign is running (logs/campaign.inhibit): it rewrites the live conf from the baseline. Wait for it to end"
    fi
    "${MC[@]}" exec "$INFLUX" -- influx bucket list --org eaglehunt --name weewx </dev/null >/dev/null 2>&1 \
        || fail "the InfluxDB CLI inside $INFLUX does not answer (its operator config is what mints and revokes)"
    code=$(auth_api GET) || true
    [ "$code" = 200 ] || fail "InfluxDB's authorizations API answered HTTP ${code:-nothing} to the operator login, so the old token could not be turned off"
    echo "  no campaign; the InfluxDB CLI and its authorizations API answer"
    live=$(conf_fp "$LIVE")
    base=$(conf_fp "$BASE")
    [ -n "$live" ] && [ -n "$base" ] || fail "could not read one token fingerprint from each config"
    echo "  live conf $live, rx-baseline $base"
    load_state
    old_id=$(state old_id)
    new_fp=$(state new_fp)
    if [ -z "$STATE_JSON" ]; then
        [ "$live" = "$base" ] || fail "the live conf and the rx-baseline hold different tokens"
        echo "  no rotation in progress"
    else
        need_id "$old_id" "the old"
        echo "  a rotation started $(state stamp) is not finished"
    fi
}

case "$MODE" in
--check)
    hold_check
    preflight
    echo "  last published: $("${MC[@]}" tail "$LOG" 400 </dev/null | grep 'Influx: Published record' | tail -n 1 | cut -c1-19) ET; newest point in the bucket is $(( $(date +%s) - $(newest_point) )) s old"
    if [ -n "$STATE_JSON" ]; then echo "  old authorization $old_id: $(auth_status "$old_id")"; fi
    echo
    echo "PREFLIGHT OK. Plan for --go: sweep marvin for other holders of $live, mint a write-only token, place it in"
    echo "both configs, restart $UNIT, prove records arrive, deactivate the old token, prove it again."
    echo "Not checked here: the sweep needs root, so it runs first inside --go. Nothing was changed."
    ;;
--go)
    git fetch -q origin
    git diff --quiet origin/dev -- ops/rotate_influx_token.sh "$ROOT_HALF" || fail "these two scripts differ from origin/dev: land them first"
    hold_check
    preflight
    if [ -n "$STATE_JSON" ] && [ "$(auth_status "$old_id")" = inactive ]; then
        echo
        echo "Already done: the old token is deactivated. Left: bash ops/rotate_influx_token.sh --delete-old"
        exit 0
    fi
    if [ -n "$new_fp" ] && [ "$live" = "$new_fp" ] && [ "$base" = "$new_fp" ]; then
        echo "  both configs already hold the new token; no root step needed"
    else
        step "root hop: sweep, mint, place (one ssh marvin-sudo)"
        root_half place || fail "the root hop stopped. The old token still works, and weewx was not restarted. If the lines above name a config that could not be put back, run: bash ops/rotate_influx_token.sh --rollback. Otherwise fix what they name and run --go again"
        load_state
        old_id=$(state old_id)
        new_fp=$(state new_fp)
    fi
    ROLLBACK="The old token still works. Rollback: bash ops/rotate_influx_token.sh --rollback"
    need_id "$old_id" "the old"
    need_id "$(state new_id)" "the new"
    [ -n "$new_fp" ] && [ "$(conf_fp "$LIVE")" = "$new_fp" ] && [ "$(conf_fp "$BASE")" = "$new_fp" ] \
        || fail "the configs do not both read back as the new token. $ROLLBACK"
    echo "  marvinctl reads $new_fp in both configs"

    trap 'rc=$?; [ "$rc" -eq 0 ] || echo "RED: stopped after the new token was placed. $ROLLBACK" >&2; exit "$rc"' EXIT
    restart_weewx
    step "prove: records arrive on the new token (up to 5 minutes)"
    wait_published "$started_at" 3
    point=$(newest_point)
    [ -n "$point" ] && [ "$point" -ge "$started" ] || { echo "  the newest point in the bucket is not newer than the restart" >&2; exit 1; }
    echo "  newest point in the bucket: $(( point - started )) s after the restart"

    step "revoke: deactivate the old token"
    trap - EXIT
    need_weewx_write "$old_id" "the old"
    reactivate() {
        auth_do active "$old_id" || true
        [ "$(auth_status "$old_id" || true)" = active ] && echo "The old token is active again." >&2 \
            || echo "The old token could NOT be reactivated: --rollback tries again." >&2
    }
    auth_do inactive "$old_id" || true
    if [ "$(auth_status "$old_id" || true)" != inactive ]; then
        reactivate
        fail "could not deactivate the old token. weewx publishes on the new one; run --go again"
    fi
    echo "  authorization $old_id is inactive"
    if ! wait_published "$(now_et)" 2; then
        reactivate
        echo "RED: records stopped after the old token was deactivated. $ROLLBACK" >&2
        exit 1
    fi

    echo
    echo "GREEN: weewx writes on $new_fp (authorization $(state new_id)); the old token is refused."
    echo "Tomorrow, once the other InfluxDB users have had a full day: bash ops/rotate_influx_token.sh --delete-old"
    echo "If something else turns out to need the old token before that: bash ops/rotate_influx_token.sh --rollback"
    ;;
--rollback)
    load_state
    [ -n "$STATE_JSON" ] || fail "no rotation is in progress, so there is nothing to roll back"
    old_id=$(state old_id)
    new_id=$(state new_id)
    need_id "$old_id" "the old"
    st=$(auth_status "$old_id") || fail "could not ask InfluxDB about the old token; nothing was changed"
    if [ "$st" = inactive ]; then
        step "reactivate the old token"
        need_weewx_write "$old_id" "the old"
        auth_do active "$old_id" || fail "the old token could not be reactivated; the configs were left alone"
    fi
    step "root hop: put the old token back in both configs (one ssh marvin-sudo)"
    root_half rollback
    [ "$(conf_fp "$LIVE")" = "$(state old_fp)" ] || fail "the live conf does not read back as the old token"
    restart_weewx
    step "prove: records arrive on the old token (up to 5 minutes)"
    wait_published "$started_at" 3 || fail "weewx is not publishing to InfluxDB. The archive is not affected; bring it to a session"
    if [ -n "$new_id" ]; then
        need_id "$new_id" "the new"
        [ "$new_id" != "$(state old_id)" ] || fail "rolled back, but the state file names one authorization as both old and new; nothing was deleted"
        st=$(auth_status "$new_id") || fail "rolled back, but could not ask InfluxDB about the new token; it was not deleted"
        if [ "$st" != absent ]; then
            need_weewx_write "$new_id" "the new"
            auth_do delete "$new_id" || true
        fi
        [ "$(auth_status "$new_id")" = absent ] || fail "rolled back, but the unused new token ($new_id) was not deleted. Run --rollback again"
        echo "  the unused new token is deleted"
    fi
    "${MC[@]}" exec "$WEEWX" -- rm -f "/opt/$STATE" </dev/null
    echo
    echo "ROLLED BACK: weewx writes on the old token again."
    ;;
--delete-old)
    load_state
    [ -n "$STATE_JSON" ] || fail "no rotation is waiting for its last step"
    old_id=$(state old_id)
    need_id "$old_id" "the old"
    step "the old token has been off, and weewx is publishing without it"
    st=$(auth_status "$old_id") || fail "could not ask InfluxDB about the old token; nothing was deleted"
    [ "$st" != active ] || fail "the old token is still active: finish --go first"
    [ "$(conf_fp "$LIVE")" = "$(state new_fp)" ] && [ "$(conf_fp "$BASE")" = "$(state new_fp)" ] || fail "a config does not hold the new token"
    wait_published "$(now_et)" 1 || fail "weewx is not publishing; nothing was deleted"
    if [ "$st" = inactive ]; then
        need_weewx_write "$old_id" "the old"
        step "delete authorization $old_id (cannot be undone)"
        auth_do delete "$old_id" || true
        [ "$(auth_status "$old_id")" = absent ] || fail "InfluxDB still lists it; run this again"
    fi
    "${MC[@]}" exec "$WEEWX" -- rm -f "/opt/$STATE" </dev/null
    echo
    echo "DONE: the old token is deleted. weewx writes on $(state new_fp)."
    ;;
esac
