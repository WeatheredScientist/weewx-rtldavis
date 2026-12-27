#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Prove DEC-0276 on a built image: a stop signal ends the container.
#
#   scripts/stop_image.sh <image>
#
# A stub stands in for the Go decoder and stays silent, as the real one does while it waits for the
# station. Two containers run side by side from the same seeded config:
#   - as the image starts it, with tini as process 1: it must be gone 5 s after SIGTERM;
#   - with /entrypoint.sh as process 1, as up to v2.9.0: it must still run then, and have started a
#     second engine. This is the control: without it the first half could pass for another reason.
# Runs containers, so it is for CI runners (image.yml), not marvin or a workstation.
# `docker kill --signal TERM` sends what `docker stop` sends, without its SIGKILL after 10 s.
set -euo pipefail

[ $# -eq 1 ] || { echo "usage: $0 <image>" >&2; exit 2; }
image="$1"
tag="stop$$"
work="$(mktemp -d)"
cleanup() {
  docker kill "$tag-tini" "$tag-bare" >/dev/null 2>&1 || true
  docker rm -f "$tag-tini" "$tag-bare" >/dev/null 2>&1 || true
  rm -rf "$work" || true
}
trap cleanup EXIT

mkdir -p "$work/stub" "$work/tini" "$work/bare" "$work/logs-tini" "$work/logs-bare"
uid="$(id -u):$(id -g)"
printf '#!/bin/sh\necho "stub decoder: silent" >&2\nexec sleep 100000\n' > "$work/stub/decoder.sh"
chmod 0755 "$work/stub" "$work/stub/decoder.sh"

echo "== seed one starter config and point its decoder at the stub"
docker run --rm --user "$uid" -v "$work/tini:/opt/weewx-data" "$image" /opt/weewx-venv/bin/python3 /opt/seed_config.py
[ -s "$work/tini/weewx.conf" ] || { echo "the seed wrote no weewx.conf" >&2; exit 1; }
sed -i.bak 's|^\([[:space:]]*cmd = \).*|\1/stub/decoder.sh|' "$work/tini/weewx.conf"
grep -Eq '^[[:space:]]*cmd = /stub/decoder.sh$' "$work/tini/weewx.conf" || { echo "the stub did not land in weewx.conf" >&2; exit 1; }
cp -R "$work/tini/." "$work/bare/"

echo "== start both containers"
docker run -d --name "$tag-tini" --user "$uid" -v "$work/tini:/opt/weewx-data" -v "$work/logs-tini:/var/log/weewx" -v "$work/stub:/stub:ro" "$image" >/dev/null
docker run -d --name "$tag-bare" --entrypoint /entrypoint.sh --user "$uid" -v "$work/bare:/opt/weewx-data" -v "$work/logs-bare:/var/log/weewx" -v "$work/stub:/stub:ro" "$image" weewxd >/dev/null
first="$(docker exec "$tag-tini" cat /proc/1/comm)"
[ "$first" = "tini" ] || { echo "process 1 is $first, want tini" >&2; exit 1; }

started() { grep -c 'Starting main packet loop' "$work/logs-$1/weewx.log" 2>/dev/null || true; }
for one in tini bare; do
  for _ in $(seq 60); do [ "$(started $one)" = "1" ] && break; sleep 1; done
  [ "$(started $one)" = "1" ] || { echo "weewxd did not reach its main loop ($one)" >&2; docker logs --tail 40 "$tag-$one" >&2 || true; exit 1; }
done

echo "== SIGTERM"
docker kill --signal TERM "$tag-tini" "$tag-bare" >/dev/null
sleep 5
state="$(docker inspect -f '{{.State.Status}} {{.State.ExitCode}}' "$tag-tini")"
[ "$state" = "exited 143" ] || { echo "5 s after SIGTERM the container is '$state', want 'exited 143'" >&2; tail -n 40 "$work/logs-tini/weewx.log" >&2; exit 1; }

echo "== the control, without tini, does not end"
for _ in $(seq 30); do [ "$(started bare)" -ge 2 ] && break; sleep 1; done
[ "$(docker inspect -f '{{.State.Status}}' "$tag-bare")" = "running" ] && [ "$(started bare)" -ge 2 ] || {
  echo "the container without tini ended too: this test proves nothing about tini" >&2; tail -n 40 "$work/logs-bare/weewx.log" >&2; exit 1; }
echo "ok: with tini the container ended within 5 s; without it weewxd started again"
