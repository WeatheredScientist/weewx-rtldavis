#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Point Docker Hub's :latest at a published release (DEC-0078, DEC-0215).
#
#   scripts/move_latest.sh vX.Y.Z [--apply] [--amd64-only]
#
# Never type this step by hand. In zsh, "$R:latest" is not "<repo>:latest": zsh reads `:l` and then
# `a` as modifiers and gives "<repo>atest". That pushed to a new public repo, weewx-rtldavisatest,
# on 2026-12-14 and again on 2026-12-21. Here the repo is fixed, no option changes it, and the
# script runs under bash.
#
# Dry run by default: checks the release and prints what would move. --apply moves the tag, a
# registry-side copy, then re-reads Hub to confirm :latest is the release, byte for byte. Run it on
# the laptop, which holds the Docker Hub login; --apply publishes, so it runs only after prod proof
# and the owner's go in chat. To go back, run it with the older release.
#
#   --amd64-only      accept a release with no arm64 image. Without it such a release is refused,
#                     because arm64 users of :latest would lose their image.
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
readonly HUB=docker.io/weatheredscientist/weewx-rtldavis

die() { echo "move_latest: $*" >&2; exit 1; }
usage() { sed -n '2,18p' "$0" | sed 's/^# \{0,1\}//'; exit 2; }

[ $# -ge 1 ] || usage
version="$1"; shift
[[ "$version" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]] || die "not a release tag: $version"
apply=0; want="linux/amd64,linux/arm64"
while [ $# -gt 0 ]; do
  case "$1" in
    --apply) apply=1 ;;
    --amd64-only) want="linux/amd64" ;;
    *) usage ;;
  esac
  shift
done

# read_tag TAG -> "<digest> <platforms, comma separated>"
read_tag() {
  local out
  out="$(docker buildx imagetools inspect "${HUB}:$1" --format '{{json .}}')" || return 1
  python3 -I "$here/oci_platforms.py" <<<"$out" | python3 -I -c '
import json, sys
d = json.load(sys.stdin)
print(d["digest"], ",".join(sorted(d["platforms"])))'
}

release="$(read_tag "$version")" || die "cannot read ${HUB}:${version}; is it published?"
digest="${release%% *}"; platforms="${release#* }"
[ "$platforms" = "$want" ] || die ":${version} has platforms ${platforms}, expected ${want}"
before="$(read_tag latest)" || die "cannot read ${HUB}:latest; nothing changed"
echo "release ${HUB}:${version} = ${digest} [${platforms}]"
echo "before  ${HUB}:latest = ${before%% *} [${before#* }]"

if [ "${before%% *}" = "$digest" ]; then
  echo ":latest is already ${version}; nothing to do."
  exit 0
fi
# The source is the digest just checked, so a tag moved in between cannot slip in.
move=(docker buildx imagetools create -t "${HUB}:latest" "${HUB}@${digest}")
if [ "$apply" = 0 ]; then
  echo "dry run, would run: ${move[*]}"
  echo "dry run only; re-run with --apply after the go."
  exit 0
fi
"${move[@]}"
after="$(read_tag latest)" || die "moved, but cannot read ${HUB}:latest back; check Docker Hub"
[ "${after%% *}" = "$digest" ] || die ":latest reads ${after%% *} after the move, expected ${digest}"
echo "moved   ${HUB}:latest = ${digest} [${platforms}]"
