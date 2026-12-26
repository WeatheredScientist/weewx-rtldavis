#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Build dist/weewx-readingqc-X.Y.Z.zip (DEC-0272). One root directory, as
# `weectl extension install` requires. Fails if the version in reading_qc.py,
# extensions/readingqc/install.py and (when given) the release tag disagree.
# Usage: scripts/build_readingqc_zip.sh [readingqc-vX.Y.Z]
set -euo pipefail
cd "$(dirname "$0")/.."
src=extensions/readingqc

module_ver=$(sed -n "s/^__version__ = '\(.*\)'/\1/p" "$src/reading_qc.py")
install_ver=$(sed -n "s/^VERSION = '\(.*\)'/\1/p" "$src/install.py")
[ -n "$module_ver" ] || { echo "no __version__ in reading_qc.py" >&2; exit 1; }
if [ "$module_ver" != "$install_ver" ]; then
  echo "version mismatch: reading_qc.py=$module_ver install.py=$install_ver" >&2
  exit 1
fi
if [ $# -ge 1 ]; then
  tag_ver=${1#readingqc-v}
  if [ "$tag_ver" != "$module_ver" ]; then
    echo "version mismatch: tag=$1 module=$module_ver" >&2
    exit 1
  fi
fi

stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
root="$stage/weewx-readingqc"
mkdir -p "$root/bin/user" dist
cp "$src/install.py" "$src/README.md" "$root/"
cp "$src/reading_qc.py" "$root/bin/user/"
out="dist/weewx-readingqc-$module_ver.zip"
rm -f "$out"
(cd "$stage" && zip -qr "$OLDPWD/$out" weewx-readingqc)
echo "$out"
