#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# The two owner steps that need no restart (S217 job 00 b and c). Run on the owner's Mac:
#
#     bash ops/owner_lease_dir_and_latest.sh
#
# (c) Docker Hub `:latest` -> `:v2.5.0` (DEC-0078, the owner's move after prod proof). A registry-side
#     retag of the multi-arch index, no bytes pushed: `docker buildx imagetools create`. It needs
#     the Docker Hub login that can push to the repo (`docker login`, an access token with
#     Read & Write; the credential store supplies it, nothing here reads or prints it). Digests are
#     read before and after; `:latest` must start as `:v2.4.0`'s index (or already be `:v2.5.0`'s)
#     and must end with `:v2.5.0`'s per-platform manifests (the index digest is reported too).
# (b) `lease_dir` deleted from the live weewx.conf and its rx-baseline copy (DEC-0242), by
#     ops/drop_lease_dir.sh, sent over `ssh marvin-sudo` and run as the tenant user t-weewx. It
#     restarts nothing: weewxd reads its config only at start, and influx.py 0.20+ws.3 starts the
#     same with or without the key (the next restart just stops logging the "ignored" line).
#
# One command, no restart, safe to re-run, stops at the first failure, prints a readback and never
# a config value. ssh marvin-sudo uses the Secretive key (one touch). Nothing else is asked.
set -euo pipefail

REPO=weatheredscientist/weewx-rtldavis
OLD_INDEX=sha256:2b146586810fd0ae469ea83896651aa8e7a9e72091f057259b426e9fec5f3f09   # :v2.4.0
NEW_INDEX=sha256:5b884cfa0a832d46bfaa10c98f5f11882878cb1f013dd09f000e980fbf500a62   # :v2.5.0
LIVE_CONF=/srv/docker/weewx/weewx-data/weewx.conf
BASELINE=/srv/docker/weewx/weewx.conf.rx-baseline
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

imgdigest() { command docker buildx imagetools inspect --format '{{.Manifest.Digest}}' "$REPO:$1"; }
platforms() {
    command docker buildx imagetools inspect \
        --format '{{range .Manifest.Manifests}}{{.Platform.OS}}/{{.Platform.Architecture}}={{.Digest}} {{end}}' "$REPO:$1"
}

echo "== (c) Docker Hub :latest -> :v2.5.0"
new=$(imgdigest v2.5.0)
[ "$new" = "$NEW_INDEX" ] || { echo "ABORT: :v2.5.0 is $new, expected $NEW_INDEX"; exit 1; }
before=$(imgdigest latest)
echo "  before: :latest=$before"
echo "          :v2.5.0=$new"
if [ "$before" = "$NEW_INDEX" ]; then
    echo "  :latest is already :v2.5.0; nothing to do"
elif [ "$before" = "$OLD_INDEX" ]; then
    command docker buildx imagetools create -t "$REPO:latest" "$REPO:v2.5.0" || {
        echo "ABORT: the retag failed; if it says unauthorized, run 'docker login' as the Hub owner and re-run"; exit 1; }
else
    echo "ABORT: :latest is $before, neither :v2.4.0 nor :v2.5.0; someone moved it. Nothing changed."; exit 1
fi
after=$(imgdigest latest)
# The platform manifests are the image's identity; the index digest should match too (a registry-side
# copy keeps the bytes) but a re-serialized index with the same manifests is still the same image.
[ "$(platforms latest)" = "$(platforms v2.5.0)" ] || { echo "ABORT: after the retag :latest's platform manifests differ from :v2.5.0's"; exit 1; }
if [ "$after" = "$NEW_INDEX" ]; then echo "  after:  :latest=$after (identical index to :v2.5.0)"
else echo "  after:  :latest=$after (a re-serialized index; every platform manifest identical to :v2.5.0's)"; fi
echo "  platforms: $(platforms latest)"

echo "== (b) lease_dir out of the live conf and the rx-baseline copy (no restart)"
# shellcheck disable=SC2029  # the paths are meant to expand here, on the client
ssh marvin-sudo "runuser -u t-weewx -- sh -s -- $LIVE_CONF $BASELINE" < "$HERE/drop_lease_dir.sh"

echo "== done. Not touched: the container, weewx.service, RTLSDR_DEVICE (a restart; blocked until 2026-12-13, DEC-0236)."
