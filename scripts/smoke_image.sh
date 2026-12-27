#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Smoke-test a built weewx-rtldavis image on the architecture it was built for (DEC-0214).
#
#   scripts/smoke_image.sh <image> <expected `uname -m`> <requirements.txt>
#
# Shared by .github/workflows/image.yml (proves every PR) and image-publish.yml (checks the arm64
# image before it is pushed, DEC-0215). Runs containers, so it is for CI runners, not for marvin
# or a workstation. Exits non-zero on the first failed check.
set -euo pipefail

[ $# -eq 3 ] || { echo "usage: $0 <image> <uname -m> <requirements.txt>" >&2; exit 2; }
image="$1"; want_arch="$2"; reqs="$3"

echo "== the image runs on this architecture"
got_arch="$(docker run --rm "$image" uname -m)"
[ "$got_arch" = "$want_arch" ] || { echo "uname -m is $got_arch, want $want_arch" >&2; exit 1; }

echo "== the rtldavis binary links"
ldd_out="$(docker run --rm "$image" ldd /usr/local/bin/rtldavis)"
echo "$ldd_out"
if grep -q "not found" <<<"$ldd_out"; then echo "rtldavis has an unresolved library" >&2; exit 1; fi

echo "== every radio program loads our librtlsdr, not a distribution copy (DEC-0238)"
# "It links" is not enough: with Ubuntu's librtlsdr0 also installed, arm64 loaded that 2.0.2 and
# amd64 loaded ours. The decoder and the rtl_* tools are asked through ldd; doctor.py loads the
# library through ctypes, so it is asked which file it really mapped.
want_lib="/usr/local/lib/librtlsdr.so.2.0.3"
lib_out="$(docker run --rm -i "$image" bash -s <<'PROBE'
for b in rtldavis rtl_biast rtl_eeprom rtl_test; do
  p="$(command -v "$b")" || { echo "$b missing"; continue; }
  lib="$(ldd "$p" | awk '$1 == "librtlsdr.so.0" {print $3}')"
  echo "$b $(readlink -f "$lib")"
done
/opt/weewx-venv/bin/python3 - <<'PY'
import sys
sys.path.insert(0, '/opt')
import doctor
doctor.librtlsdr_dongles()
with open('/proc/self/maps') as f:
    libs = sorted({line.split()[-1] for line in f if 'librtlsdr' in line})
print('doctor.py', ' '.join(libs) or 'none')
PY
PROBE
)"
echo "$lib_out"
for b in rtldavis rtl_biast rtl_eeprom rtl_test doctor.py; do
  grep -qxF "$b $want_lib" <<<"$lib_out" || { echo "$b does not load $want_lib" >&2; exit 1; }
done

echo "== WeeWX is the pinned version"
want_weewx="$(sed -n 's/^weewx==//p' "$reqs")"
[ -n "$want_weewx" ] || { echo "no weewx== pin in $reqs" >&2; exit 1; }
version_out="$(docker run --rm "$image" /opt/weewx-venv/bin/weectl --version)"
echo "$version_out"
grep -qF "$want_weewx" <<<"$version_out" || { echo "weectl is not $want_weewx" >&2; exit 1; }

echo "== paho-mqtt is the pinned version, for the MQTT output (DEC-0275)"
want_paho="$(sed -n 's/^paho-mqtt==//p' "$reqs")"
[ -n "$want_paho" ] || { echo "no paho-mqtt== pin in $reqs" >&2; exit 1; }
got_paho="$(docker run --rm "$image" /opt/weewx-venv/bin/python3 -c \
  "import paho.mqtt.client, paho.mqtt; print(paho.mqtt.__version__)")"
[ "$got_paho" = "$want_paho" ] || { echo "paho-mqtt is $got_paho, want $want_paho" >&2; exit 1; }

echo "== the patched driver imports"
docker run --rm "$image" /opt/weewx-venv/bin/python3 -c \
  "import user.rtldavis as d; print('driver', d.DRIVER_VERSION)"

echo "== the uploader the baked config names imports (weewxd cannot start without it)"
docker run --rm "$image" /opt/weewx-venv/bin/python3 -c \
  "import user.influx as i; print('influx', i.VERSION)"

echo "== the OWM and Windy uploaders import, with their shared base from the user package"
docker run --rm "$image" /opt/weewx-venv/bin/python3 -c \
  "import user.owm as o, user.windy as w; b = o.OWMThread.__mro__[1].__module__; print('owm', b, 'windy', w.WindyThread.__mro__[1].__module__); assert b == 'user.rest_site'"

echo "== the services the starter runs import (DEC-0244)"
docker run --rm "$image" /opt/weewx-venv/bin/python3 -c \
  "import user.loop_json_writer as l, user.dewpoint_service as d; print('loopjson', l.__version__, d.DewpointCacher.__name__)"

echo "== an empty data mount is seeded once, and a second start leaves it alone (DEC-0225)"
seed_dir="$(mktemp -d)"
trap 'rm -rf "$seed_dir"' EXIT
run_seed() {
  docker run --rm --user "$(id -u):$(id -g)" -v "$seed_dir:/opt/weewx-data" \
    -e WEEWX_LATITUDE=40.7 -e WEEWX_LONGITUDE=-74.0 -e RTLDAVIS_BAND=EU \
    "$image" /opt/weewx-venv/bin/python3 /opt/seed_config.py
}
run_seed
[ -s "$seed_dir/weewx.conf" ] || { echo "the first start wrote no weewx.conf" >&2; exit 1; }
grep -Eq '^[[:space:]]*transceiver_frequency = EU$' "$seed_dir/weewx.conf" || { echo "RTLDAVIS_BAND did not land in weewx.conf" >&2; exit 1; }
grep -Eq '^[[:space:]]*latitude = 40.7$' "$seed_dir/weewx.conf" || { echo "WEEWX_LATITUDE did not land in weewx.conf" >&2; exit 1; }
test -d "$seed_dir/bin/user" || { echo "the starter tree is incomplete" >&2; exit 1; }
before="$(sha256sum "$seed_dir/weewx.conf")"
run_seed
[ "$before" = "$(sha256sum "$seed_dir/weewx.conf")" ] || { echo "a second start changed weewx.conf" >&2; exit 1; }
bad_dir="$(mktemp -d)"
if docker run --rm --user "$(id -u):$(id -g)" -v "$bad_dir:/opt/weewx-data" -e RTLDAVIS_BAND=AU \
    "$image" /opt/weewx-venv/bin/python3 /opt/seed_config.py; then
  echo "a bad RTLDAVIS_BAND did not stop the start" >&2; exit 1
fi
[ -z "$(ls -A "$bad_dir")" ] || { echo "a bad value left files behind" >&2; exit 1; }
rm -rf "$bad_dir"

echo "== the seeded starter: this repo's services run, and no uploader would post (DEC-0244, #596, #597)"
# Checked on the seeded copy, the file a new user really gets, with WeeWX's own get_site_dict.
docker run --rm --user "$(id -u):$(id -g)" -v "$seed_dir:/opt/weewx-data" "$image" \
  /opt/weewx-venv/bin/python3 -c "
import configobj, weewx.restx
c = configobj.ConfigObj('/opt/weewx-data/weewx.conf')
svc = c['Engine']['Services']['process_services']
svc = [svc] if isinstance(svc, str) else list(svc)
print('process_services:', svc)
assert svc[-2:] == ['user.dewpoint_service.DewpointCacher', 'user.loop_json_writer.LoopJsonWriter'], svc
assert 'LoopJsonWriter' in c.sections, 'no [LoopJsonWriter] section'
posting = []
for name in c['StdRESTful'].sections:
    if name == 'StationRegistry':
        if c['StdRESTful'][name].as_bool('register_this_station'):
            posting.append(name)
        continue
    args = ('org', 'bucket', 'token') if name == 'Influx' else ()
    if weewx.restx.get_site_dict(c, name, *args) is not None:
        posting.append(name)
print('sections that would post:', posting)
assert not posting, posting
"

echo "== a module installed into the mount's bin/user imports, and the baked driver still wins (DEC-0244)"
echo "WHERE = 'mount'" > "$seed_dir/bin/user/smoke_mount_ext.py"
test -f "$seed_dir/bin/user/rtldavis.py" || { echo "the seeded bin/user has no stock rtldavis.py to shadow" >&2; exit 1; }
docker run --rm --user "$(id -u):$(id -g)" -v "$seed_dir:/opt/weewx-data" "$image" \
  /opt/weewx-venv/bin/python3 -c \
  "import user.smoke_mount_ext as m, user.rtldavis as d; print(m.WHERE, d.__file__); assert m.WHERE == 'mount'; assert d.__file__.startswith('/opt/weewx-venv/'), d.__file__"
rm -f "$seed_dir/bin/user/smoke_mount_ext.py"

echo "== the entrypoint dispatches: doctor, passthrough, weectl, and an informational health check (DEC-0228)"
set +e
doctor_out="$(docker run --rm "$image" doctor 2>&1)"; doctor_rc=$?
set -e
echo "$doctor_out"
[ "$doctor_rc" -eq 10 ] || { echo "doctor without a dongle exited $doctor_rc, want 10" >&2; exit 1; }
grep -qF 'not a device node' <<<"$doctor_out" || { echo "doctor did not name the no-device row" >&2; exit 1; }
# DEC-0235: doctor --resolve loads the image's librtlsdr through ctypes. With no dongle it must say
# so (exit 15). "cannot be loaded" would mean the bias tee could never be pinned to RTLSDR_DEVICE.
set +e
resolve_out="$(docker run --rm -e RTLSDR_DEVICE=SMOKE "$image" /opt/weewx-venv/bin/python3 /opt/doctor.py --resolve 2>&1)"; resolve_rc=$?
set -e
echo "$resolve_out"
[ "$resolve_rc" -eq 15 ] || { echo "doctor --resolve without a dongle exited $resolve_rc, want 15" >&2; exit 1; }
grep -qF 'no RTL-SDR dongle found' <<<"$resolve_out" || { echo "doctor --resolve did not load librtlsdr" >&2; exit 1; }
[ "$(docker run --rm "$image" uname -m)" = "$want_arch" ] || { echo "passthrough of uname -m broke" >&2; exit 1; }
weectl_out="$(docker run --rm "$image" weectl --version)"
echo "$weectl_out"
grep -qF "$want_weewx" <<<"$weectl_out" || { echo "the weectl dispatch is not $want_weewx" >&2; exit 1; }
health="$(docker inspect --format '{{json .Config.Healthcheck}}' "$image")"
echo "$health"
if [ "$health" = "null" ] || ! grep -qF 'weewx.log' <<<"$health"; then
  echo "no HEALTHCHECK on weewx.log" >&2; exit 1
fi

echo "== WEEWX_DRIVER=simulator seeds a config that runs weewxd with no radio (DEC-0225)"
sim_dir="$(mktemp -d)"
sim_log="$(mktemp -d)"
trap 'rm -rf "$seed_dir" "$sim_dir" "$sim_log"' EXIT
docker run --rm --user "$(id -u):$(id -g)" -v "$sim_dir:/opt/weewx-data" \
  -e WEEWX_DRIVER=simulator -e TZ=UTC \
  "$image" /opt/weewx-venv/bin/python3 /opt/seed_config.py
grep -Eq '^[[:space:]]*station_type = Simulator$' "$sim_dir/weewx.conf" || { echo "WEEWX_DRIVER=simulator did not land in weewx.conf" >&2; exit 1; }
docker run -d --name "smoke-sim-$$" --user "$(id -u):$(id -g)" -v "$sim_dir:/opt/weewx-data" \
  -v "$sim_log:/var/log/weewx" -e TZ=UTC \
  "$image" /opt/weewx-venv/bin/weewxd /opt/weewx-data/weewx.conf >/dev/null
sleep 40
docker kill "smoke-sim-$$" >/dev/null 2>&1 || true
docker rm -f "smoke-sim-$$" >/dev/null 2>&1 || true
[ -s "$sim_log/weewx.log" ] || { echo "weewxd wrote no weewx.log" >&2; exit 1; }
grep -qi 'simulator' "$sim_log/weewx.log" || { echo "the Simulator driver did not load" >&2; tail -n 40 "$sim_log/weewx.log" >&2; exit 1; }
if grep -q 'Traceback' "$sim_log/weewx.log"; then
  echo "traceback in weewx.log under the Simulator" >&2; tail -n 60 "$sim_log/weewx.log" >&2; exit 1
fi
[ -s "$sim_dir/archive/weewx.sdb" ] || { echo "the Simulator run created no archive/weewx.sdb" >&2; exit 1; }
[ -s "$sim_dir/feed/loop-data.txt" ] || { echo "the starter wrote no feed/loop-data.txt (DEC-0244)" >&2; tail -n 40 "$sim_log/weewx.log" >&2; exit 1; }
if grep -qiE 'influx.*(fail|error)' "$sim_log/weewx.log"; then
  echo "the unconfigured Influx uploader ran (DEC-0244)" >&2; grep -iE 'influx' "$sim_log/weewx.log" | tail -n 10 >&2; exit 1
fi
