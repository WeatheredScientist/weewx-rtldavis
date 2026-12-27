#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Build dist/weewx-loopmqtt-X.Y.Z.zip (DEC-0274). One root directory, as
# `weectl extension install` requires. Fails if the version in loop_mqtt.py,
# extensions/loopmqtt/install.py and (when given) the release tag disagree.
# Usage: scripts/build_loopmqtt_zip.sh [loopmqtt-vX.Y.Z]
set -euo pipefail
cd "$(dirname "$0")/.."
src=extensions/loopmqtt

module_ver=$(sed -n "s/^__version__ = '\(.*\)'/\1/p" "$src/loop_mqtt.py")
install_ver=$(sed -n "s/^VERSION = '\(.*\)'/\1/p" "$src/install.py")
[ -n "$module_ver" ] || { echo "no __version__ in loop_mqtt.py" >&2; exit 1; }
if [ "$module_ver" != "$install_ver" ]; then
  echo "version mismatch: loop_mqtt.py=$module_ver install.py=$install_ver" >&2
  exit 1
fi
if [ $# -ge 1 ]; then
  tag_ver=${1#loopmqtt-v}
  if [ "$tag_ver" != "$module_ver" ]; then
    echo "version mismatch: tag=$1 module=$module_ver" >&2
    exit 1
  fi
fi

stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
root="$stage/weewx-loopmqtt"
mkdir -p "$root/bin/user" dist
cp "$src/install.py" "$src/README.md" "$root/"
cp "$src/loop_mqtt.py" "$root/bin/user/"
out="dist/weewx-loopmqtt-$module_ver.zip"
rm -f "$out"
(cd "$stage" && zip -qr "$OLDPWD/$out" weewx-loopmqtt)
echo "$out"
