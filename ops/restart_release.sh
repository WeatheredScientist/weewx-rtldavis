#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# A prod image release as ONE owner command: build, rollback tag, move :marvin-live, restart, verify.
# Run on the owner's Mac, from this repo:
#
#     bash ops/restart_release.sh v2.7.0 --check      # read-only preflight and the plan (the default)
#     bash ops/restart_release.sh v2.7.0 --go         # the release
#
# Derived from ops/restart_1214.sh minus its one-time work (the root hop: units, conf backups, prod-off,
# rain 0.6 are all live since 12-13/12-14), so there is no privileged hop and no password. Everything is
# the tenant's own self-service `marvinctl --tenant weewx`. Stops at the first failure and is safe to
# re-run. Prints a readback and never a config value. Nothing here touches the NAS or Docker Hub.
#
# What it does, in order:
#   hold       marvin's deploy hold (CONSTANTS.md, Deploy hold; ops#539): only exit 4 means no hold.
#              Runs before the first command that changes anything, `marvinctl pull` included.
#   preflight  this checkout is on origin/dev, clean, with the Dockerfile stamp = VERSION; marvin answers.
#   build      marvinctl pull + build -t :VERSION; the baked driver's sha must equal this checkout's
#              rtldavis.py; the running image is tagged :PREV-prod-pre-VERSION (the rollback) unless
#              :marvin-live already is VERSION.
#   restart    tag :VERSION as :marvin-live, restart weewx.service.
#   verify     reads <tenant root>/logs/weewx.log (NOT container stdout: that gave a false RED at the
#              12-13 restart). Needs, after the restart's own timestamp: the driver banner for VERSION's
#              driver, the startup lines of the two mounted files (influx.py, loop_json_writer.py) in
#              this checkout's versions, a `dongle:` line and 3 archive records. ` data:` frame lines
#              must be there if packet logging was on before (ops/packet_logging.sh), else absent.
#              Red = prints the rollback line and exits 1.
set -euo pipefail

REPO=weatheredscientist/weewx-rtldavis
VENV_USER=/opt/weewx-venv/lib/python3.14/site-packages/user
LOG=/srv/docker/weewx/logs/weewx.log
CONF=/srv/docker/weewx/weewx-data/weewx.conf
MC=(marvinctl --tenant weewx)
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)

usage() { echo "usage: bash ops/restart_release.sh vX.Y.Z [--check|--go]" >&2; exit 2; }
[ "$#" -ge 1 ] && [ "$#" -le 2 ] || usage
VERSION=$1
MODE=${2:---check}
case "$VERSION" in v[0-9]*.[0-9]*.[0-9]*) ;; *) usage ;; esac
case "$MODE" in --check|--go) ;; *) usage ;; esac

fail() { echo "ABORT: $*" >&2; exit 1; }
step() { echo; echo "== $*"; }

cd "$HERE"

step "deploy hold"
rc=0; hold="$("${MC[@]}" unit marvin-hold-deploy.service </dev/null 2>&1)" || rc=$?
case "$rc" in
  4) echo "  no hold (exit 4)" ;;
  0) printf '%s\n' "$hold" | sed -n 1p >&2; fail "marvin's deploy hold is set: a deploy past it needs the owner's explicit yes, recorded on the change's issue" ;;
  *) fail "could not read marvin's deploy hold (exit $rc)" ;;
esac

step "preflight"
git fetch -q origin
[ "$(git rev-parse HEAD)" = "$(git rev-parse origin/dev)" ] || fail "this checkout is not at origin/dev's tip (the tenant tree pulls dev)"
[ -z "$(git status --porcelain)" ] || fail "the working tree is not clean"
stamp=$(sed -n '3p' Dockerfile | sed -n 's/^# weewx-rtldavis \(v[0-9.]*\).*/\1/p')
[ "$stamp" = "$VERSION" ] || fail "Dockerfile's release stamp is '$stamp', not $VERSION: land the release PR (version bump) first"
PREV=$(git show origin/main:Dockerfile | sed -n '3p' | sed -n 's/^# weewx-rtldavis \(v[0-9.]*\).*/\1/p')
[ -n "$PREV" ] && [ "$PREV" != "$VERSION" ] || fail "cannot read the running release from origin/main's Dockerfile ('$PREV')"
DRIVER=$(sed -n "s/^DRIVER_VERSION = '\(.*\)'$/\1/p" rtldavis.py)
[ -n "$DRIVER" ] || fail "cannot read DRIVER_VERSION from rtldavis.py"
INFLUX=$(sed -n 's/^VERSION = "\(.*\)"$/\1/p' influx.py)
WRITER=$(sed -n "s/^__version__ = '\(.*\)'$/\1/p" loop_json_writer.py)
[ -n "$INFLUX" ] && [ -n "$WRITER" ] || fail "cannot read the versions of influx.py and loop_json_writer.py"
echo "  checkout: origin/dev $(git rev-parse --short HEAD), stamp $stamp, driver $DRIVER; running release $PREV"

pre=$("${MC[@]}" check-image "$REPO:marvin-live") || fail "marvinctl cannot reach marvin or :marvin-live is missing"
echo "  marvin answers; :marvin-live is $pre"
logging=$("${MC[@]}" conf "$CONF" Rtldavis </dev/null | awk '$1 == "debug_rtld" { print $3; exit }')
case "$logging" in 1|2) ;; *) fail "could not read debug_rtld (got '$logging')" ;; esac
echo "  mounted files to go live: influx.py $INFLUX, loop_json_writer.py $WRITER; packet logging is $([ "$logging" = 2 ] && echo on || echo off) and stays so"

if [ "$MODE" = "--check" ]; then
    echo
    echo "PREFLIGHT OK. Plan for --go: pull, build $REPO:$VERSION, tag the running image :$PREV-prod-pre-$VERSION,"
    echo "tag :marvin-live, restart weewx.service, verify from $LOG. Nothing was changed."
    exit 0
fi

step "build (no downtime)"
"${MC[@]}" pull
"${MC[@]}" build /srv/docker/weewx -t "$REPO:$VERSION"
newid=$("${MC[@]}" check-image "$REPO:$VERSION") || fail "$REPO:$VERSION is not in marvin's store after the build"
echo "  built: $newid"
localsha=$(shasum -a 256 rtldavis.py | cut -d' ' -f1)
bakedsha=$("${MC[@]}" exec-ro "$REPO:$VERSION" -- sha256sum "$VENV_USER/rtldavis.py" | cut -d' ' -f1)
[ "$localsha" = "$bakedsha" ] || fail "the baked rtldavis.py ($bakedsha) differs from this checkout's ($localsha): the tenant tree did not pull dev, or the build is stale"
echo "  baked driver sha = this checkout's: ${localsha:0:8}…"

step "rollback tag"
if [ "$pre" = "$newid" ]; then
    echo "  :marvin-live is already $VERSION; leaving the existing :$PREV-prod-pre-$VERSION alone"
else
    "${MC[@]}" tag "$REPO:marvin-live" "$REPO:$PREV-prod-pre-$VERSION"
    echo "  $REPO:marvin-live ($pre) is now also :$PREV-prod-pre-$VERSION"
fi

step "restart"
"${MC[@]}" tag "$REPO:$VERSION" "$REPO:marvin-live"
[ "$("${MC[@]}" check-image "$REPO:marvin-live")" = "$newid" ] || fail ":marvin-live did not move to $VERSION"
started_at=$(TZ=America/New_York date '+%Y-%m-%d %H:%M:%S')
started=$(date +%s)
"${MC[@]}" restart weewx.service

step "verify from $LOG (up to 4 minutes)"
ROLLBACK="rollback: marvinctl --tenant weewx tag $REPO:$PREV-prod-pre-$VERSION $REPO:marvin-live && marvinctl --tenant weewx restart weewx.service"
ok=0; banner=0; mounted=0; dongle=0; recs=0; frames=0
for _ in $(seq 1 24); do
    sleep 10
    # Only lines stamped at or after the restart (the log's stamps are ET, 'YYYY-MM-DD HH:MM:SS,mmm').
    # 3000 lines: with packet logging on, 800 are only four minutes, and the banner could scroll out.
    new=$("${MC[@]}" tail "$LOG" 3000 2>&1 | awk -v t="$started_at" 'substr($0,1,19) >= t' || true)
    banner=$(printf '%s\n' "$new" | grep -c "driver version is $DRIVER" || true)
    mounted=$(printf '%s\n' "$new" | grep -cF -e "service version is $INFLUX" -e "LoopJsonWriter $WRITER " || true)
    dongle=$(printf '%s\n' "$new" | grep -c 'dongle:' || true)
    recs=$(printf '%s\n' "$new" | grep -c 'Added record' || true)
    frames=$(printf '%s\n' "$new" | grep -c ' data: ' || true)
    if [ "$banner" -ge 1 ] && [ "$mounted" -ge 2 ] && [ "$dongle" -ge 1 ] && [ "$recs" -ge 3 ]; then ok=1; break; fi
done
echo "  after the restart (since $started_at ET): banner $banner, mounted files $mounted of 2, dongle: lines $dongle, archive records $recs, ' data: ' lines $frames, $(( $(date +%s) - started )) s"
[ "$ok" -eq 1 ] || { echo "RED: need the $DRIVER banner, influx.py $INFLUX and loop_json_writer.py $WRITER at their start, a 'dongle:' line and 3 archive records in $LOG within 4 minutes. $ROLLBACK" >&2; exit 1; }
if [ "$logging" = 2 ]; then
    [ "$frames" -ge 1 ] || { echo "RED: packet logging was on, and no frame lines arrive. $ROLLBACK" >&2; exit 1; }
else
    [ "$frames" -eq 0 ] || { echo "RED: frame logging is on (prod-off lost). $ROLLBACK" >&2; exit 1; }
fi
printf '%s\n' "$new" | grep -E 'user\.rtldavis.*(frame_log|replay:|RTLDAVIS_RESUME|resume:)' | cut -c1-200 || true
live=$("${MC[@]}" check-image "$REPO:marvin-live")
[ "$live" = "$newid" ] || { echo "RED: :marvin-live is $live, not $newid. $ROLLBACK" >&2; exit 1; }
echo "  :marvin-live = $newid"

echo
echo "GREEN. Left for the agent: BOOT/CONSTANTS/CHANGELOG, then promote dev to main, tag, release, Hub (the owner's go for each)."
echo "$ROLLBACK"
