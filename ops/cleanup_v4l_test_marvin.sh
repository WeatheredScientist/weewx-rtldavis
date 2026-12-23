#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Remove the finished V4L radio test's leftovers from marvin (ops#440). Run on the owner's Mac:
#
#     bash ops/cleanup_v4l_test_marvin.sh --go      (without --go: checks only, removes nothing)
#
# Removes exactly three things: /srv/docker/weewx/builds-v4l-test/, and the local images
# v2.4.0-v4l-test and v2.4.0-v4l-rtl433-test. None is the only copy: the folder equals the git tag
# record/s202-v4l-test (compared 2026-12-23, 201 files), and both images are on Docker Hub.
#
# One `ssh marvin-sudo` (one Secretive touch). It checks everything first and stops before removing
# anything if an image is not the expected one or a container uses it. The folder is removed as the
# tenant user, not root. No restart, no force. Safe to re-run: what is already gone is reported.
set -euo pipefail

mode=check
case "${1:-}" in
  "") ;;
  --go) mode=go ;;
  *) echo "usage: bash ops/cleanup_v4l_test_marvin.sh [--go]" >&2; exit 2 ;;
esac

# shellcheck disable=SC2029  # $mode is one of two fixed words, expanded here on purpose
ssh marvin-sudo "bash -s -- $mode" <<'REMOTE'
set -euo pipefail
mode="$1"
ROOT=/srv/docker/weewx
DIR="$ROOT/builds-v4l-test"
REPO=weatheredscientist/weewx-rtldavis
PROD=weewx-rtldavis-v2
declare -A WANT=(
  [v2.4.0-v4l-test]=sha256:b599bf27ca5ea8876be90e806724d775bd8da1a82348309d57837fae6c77cbd7
  [v2.4.0-v4l-rtl433-test]=sha256:ac19bbe2e65da9d8aeb2d7d05228113a0c453e2913047f2ca98f9d48ab834eed
)
die() { echo "ABORT: $*" >&2; exit 1; }
prod_state() { docker container inspect --format '{{.Image}} {{.State.Status}} since {{.State.StartedAt}}' "$PROD"; }

prod_before="$(prod_state)" || die "cannot read $PROD"
echo "prod: $prod_before"

[ ! -L "$DIR" ] || die "$DIR is a symlink"
if [ -d "$DIR" ]; then
  [ "$(realpath "$DIR")" = "$DIR" ] || die "$DIR resolves elsewhere"
  ! mountpoint -q "$DIR" || die "$DIR is a mount point"
  echo "folder: $DIR, $(find "$DIR" -type f | wc -l) files"
else
  echo "folder: already gone"
fi

used="$(docker ps -aq | xargs -r docker container inspect --format '{{.Image}} {{.Name}}')"
present=()
for tag in "${!WANT[@]}"; do
  if ! id="$(docker image inspect --format '{{.Id}}' "$REPO:$tag" 2>/dev/null)"; then
    echo "image $tag: already gone"; continue
  fi
  [ "$id" = "${WANT[$tag]}" ] || die "$REPO:$tag is $id, not the test image"
  ! grep -F "$id" <<<"$used" || die "a container uses $tag"
  echo "image $tag: present, unused"
  present+=("$tag")
done

if [ "$mode" != go ]; then echo "Checks passed. Nothing removed; re-run with --go."; exit 0; fi

if [ -d "$DIR" ]; then runuser -u t-weewx -- rm -rf --one-file-system -- "$DIR"; fi
for tag in "${present[@]}"; do docker image rm "$REPO:$tag" >/dev/null; done

[ ! -e "$DIR" ] || die "$DIR is still there"
for tag in "${!WANT[@]}"; do
  ! docker image inspect "$REPO:$tag" >/dev/null 2>&1 || die "$tag is still there"
done
[ "$(prod_state)" = "$prod_before" ] || die "prod changed: $(prod_state)"
echo "DONE: the folder and both images are gone; prod is unchanged."
df -h --output=avail,pcent "$ROOT"
REMOTE
