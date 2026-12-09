#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# The 12-14 prod restart as ONE owner command (docs/RESTART-1214.md has the why and the rollback).
# Run on the owner's Mac, from this repo:
#
#     bash ops/restart_1214.sh v2.6.0 --check      # read-only preflight and the plan (the default)
#     bash ops/restart_1214.sh v2.6.0 --go         # the restart
#
# One privileged hop (`ssh marvin-sudo`, one Secretive touch, one tar stream); everything else is the
# tenant's own self-service `marvinctl --tenant weewx`. Stops at the first failure and is safe to
# re-run. Prints a readback and never a config value. Nothing here touches the NAS: killing
# `weewx-v4lab` is the one Class C step left, run by the agent after the owner's yes in chat.
#
# What it does, in order:
#   preflight  date >= 2026-12-14 00:00 ET (DEC-0236's window closed); this checkout is on
#              origin/dev, clean, with the release stamp = VERSION; heartofgold's origin/main carries
#              the RTLSDR_DEVICE pin and the influx memory cap in its units; marvin answers.
#   build      marvinctl pull + build -t :VERSION; the baked driver's sha must equal this checkout's
#              rtldavis.py; the running image is tagged :PREV-prod-pre-VERSION (the rollback) unless
#              :marvin-live already is VERSION.
#   root hop   ops/restart_1214_root.sh: units from heartofgold's installer, config backups, prod-off,
#              [StdQC] rain 0.6 (live conf and rx-baseline). Restarts nothing.
#   restart    tag :VERSION as :marvin-live, restart weewx-influxdb.service (picks up the cap), then
#              weewx.service (picks up the image, the pin, the conf).
#   verify     the new image is live, the log shows `dongle:`, no ` data:` frames (prod-off), archive
#              records stepping, the influx cgroup cap. Red = prints the rollback line and exits 1.
set -euo pipefail

REPO=weatheredscientist/weewx-rtldavis
HOG=${HOG_REPO:-$HOME/Projects/heartofgold}
VENV_USER=/opt/weewx-venv/lib/python3.14/site-packages/user
UNIT=weewx-rtldavis-v2
MC=(marvinctl --tenant weewx)
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)

usage() { echo "usage: bash ops/restart_1214.sh vX.Y.Z [--check|--go]" >&2; exit 2; }
[ "$#" -ge 1 ] && [ "$#" -le 2 ] || usage
VERSION=$1
MODE=${2:---check}
case "$VERSION" in v[0-9]*.[0-9]*.[0-9]*) ;; *) usage ;; esac
case "$MODE" in --check|--go) ;; *) usage ;; esac

fail() { echo "ABORT: $*" >&2; exit 1; }
step() { echo; echo "== $*"; }

cd "$HERE"

step "preflight"
now=$(TZ=America/New_York date +%Y%m%d%H%M)
[ "$now" -ge 202612140000 ] || fail "it is $(TZ=America/New_York date '+%Y-%m-%d %I:%M %p ET'); DEC-0236's scored window runs to 12-13 00:00 and BOOT bars a prod restart before 12-14"
echo "  date ok: $(TZ=America/New_York date '+%Y-%m-%d %I:%M %p ET')"

git fetch -q origin
[ "$(git rev-parse HEAD)" = "$(git rev-parse origin/dev)" ] || fail "this checkout is not at origin/dev's tip (the tenant tree pulls dev)"
[ -z "$(git status --porcelain)" ] || fail "the working tree is not clean"
stamp=$(sed -n '3p' Dockerfile | sed -n 's/^# weewx-rtldavis \(v[0-9.]*\).*/\1/p')
[ "$stamp" = "$VERSION" ] || fail "Dockerfile's release stamp is '$stamp', not $VERSION: land the release PR (version bump) first"
PREV=$(git show origin/main:Dockerfile | sed -n '3p' | sed -n 's/^# weewx-rtldavis \(v[0-9.]*\).*/\1/p')
[ -n "$PREV" ] && [ "$PREV" != "$VERSION" ] || fail "cannot read the running release from origin/main's Dockerfile ('$PREV')"
echo "  checkout: origin/dev $(git rev-parse --short HEAD), stamp $stamp; running release $PREV"

git -C "$HOG" fetch -q origin || fail "cannot fetch heartofgold at $HOG"
wsvc=$(git -C "$HOG" show origin/main:host/etc/systemd/system/weewx.service) || fail "no weewx.service in heartofgold's origin/main"
isvc=$(git -C "$HOG" show origin/main:host/etc/systemd/system/weewx-influxdb.service) || fail "no weewx-influxdb.service in heartofgold's origin/main"
case "$wsvc" in *RTLSDR_DEVICE=*) ;; *) fail "heartofgold's weewx.service has no RTLSDR_DEVICE yet: its PR must land first" ;; esac
case "$isvc" in *"--memory 1536m"*"--memory-reservation 768m"*|*"--memory-reservation 768m"*"--memory 1536m"*) ;; *) fail "heartofgold's weewx-influxdb.service has no --memory 1536m / --memory-reservation 768m yet: its PR must land first (#650)" ;; esac
echo "  heartofgold origin/main $(git -C "$HOG" rev-parse --short origin/main): RTLSDR_DEVICE and the influx cap present"

pre=$("${MC[@]}" check-image "$REPO:marvin-live") || fail "marvinctl cannot reach marvin or :marvin-live is missing"
echo "  marvin answers; :marvin-live is $pre"

if [ "$MODE" = "--check" ]; then
    echo
    echo "PREFLIGHT OK. Plan for --go: pull, build $REPO:$VERSION, tag the running image :$PREV-prod-pre-$VERSION,"
    echo "one ssh marvin-sudo hop (units, conf backups, prod-off, rain 0.6), tag :marvin-live, restart weewx-influxdb"
    echo "then weewx, verify. Nothing was changed."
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

step "root hop: units, conf backups, prod-off, rain 0.6 (one ssh marvin-sudo)"
STAGE=$(mktemp -d)
trap 'rm -rf "$STAGE"' EXIT
mkdir -p "$STAGE/host" "$STAGE/weewx"
git -C "$HOG" archive --format=tar origin/main:host | tar -x -C "$STAGE/host"
cp ops/restart_1214_root.sh ops/dec0236_logging.py ops/rain_cap_conf.py "$STAGE/weewx/"
RSTAGE=/root/weewx-1214
# shellcheck disable=SC2029  # the paths are meant to expand here, on the client
tar -C "$STAGE" -cf - host weewx | ssh marvin-sudo "rm -rf $RSTAGE && mkdir -m 0700 $RSTAGE && tar -C $RSTAGE -xf - && bash $RSTAGE/weewx/restart_1214_root.sh $RSTAGE $REPO:$VERSION"

step "restart"
"${MC[@]}" tag "$REPO:$VERSION" "$REPO:marvin-live"
[ "$("${MC[@]}" check-image "$REPO:marvin-live")" = "$newid" ] || fail ":marvin-live did not move to $VERSION"
"${MC[@]}" restart weewx-influxdb.service
sleep 20
"${MC[@]}" restart weewx.service
started=$(date +%s)

step "verify (up to 4 minutes)"
ROLLBACK="rollback: marvinctl --tenant weewx tag $REPO:$PREV-prod-pre-$VERSION $REPO:marvin-live && marvinctl --tenant weewx restart weewx.service  (rain back to 0.3: python3 ops/rain_cap_conf.py revert on both confs, an owner step)"
ok=0
for _ in $(seq 1 24); do
    sleep 10
    log=$("${MC[@]}" logs "$UNIT" 600 2>&1 || true)
    dongle=$(printf '%s\n' "$log" | grep -c 'dongle:' || true)
    recs=$(printf '%s\n' "$log" | grep -c 'Added record' || true)
    if [ "$recs" -ge 3 ] && [ "$dongle" -ge 1 ]; then ok=1; break; fi
done
frames=$(printf '%s\n' "$log" | grep -c ' data: ' || true)
echo "  dongle: lines $dongle, archive records $recs, ' data: ' frame lines $frames (0 = prod-off took) after $(( $(date +%s) - started )) s"
[ "$ok" -eq 1 ] || { echo "RED: no 'dongle:' line and 3 archive records within 4 minutes. $ROLLBACK" >&2; exit 1; }
[ "$frames" -eq 0 ] || { echo "RED: frame logging is still on (prod-off did not take). $ROLLBACK" >&2; exit 1; }
live=$("${MC[@]}" check-image "$REPO:marvin-live")
[ "$live" = "$newid" ] || { echo "RED: :marvin-live is $live, not $newid. $ROLLBACK" >&2; exit 1; }
echo "  :marvin-live = $newid"
echo "  influx cgroup:"
"${MC[@]}" cgroup weewx-influxdb | sed 's/^/    /'
echo "  StdQC rain limit (live conf):"
"${MC[@]}" conf /srv/docker/weewx/weewx-data/weewx.conf StdQC | sed 's/^/    /'

echo
echo "GREEN. Left for the agent, after the owner's yes in chat: docker kill weewx-v4lab on the NAS (Class C),"
echo "then BOOT/CONSTANTS/CHANGELOG, a heartofgold CHANGELOG line, and retiring s202-v4l-test to a tag."
echo "$ROLLBACK"
