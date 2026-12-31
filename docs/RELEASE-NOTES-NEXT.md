# Release notes, v2.10.1: DRAFT

Delete this file once the text is in the GitHub release. `TODO` marks what only release day can fill.

## Release text

**A Raspberry Pi no longer restarts its receiver after a boot, and setup tells you when to restart the computer.**

**Why 2.10.1:** a patch release. It fixes faults, and nothing changes in the data you read. Nothing in an existing `weewx.conf` needs an edit.

**Changes for existing installs**
- **Setting the computer's clock is no longer taken for lost reception** (DEC-0280). A Raspberry Pi has no battery-backed clock. It starts with the time it was switched off, and jumps forward when it gets the real time from the network. If that jump was more than about two and a half minutes, the driver logged `rtldavis process stalled`, and WeeWX waited a minute and started again. A clock set back did the opposite and could hide a real stall. The driver now measures silence with a clock that nobody sets. TODO: what the Raspberry Pi 400 showed.
- **Log lines no longer end in this project's internal numbers,** such as `(DEC-0209)`. If you search the log for one of them, search for the words instead.
- **Live file:** one log line changed, and the writer reports `1.2.2`. The file itself is the same.

**Changes for new installs**
- **The setup script asks for a restart when one is needed:** when the TV driver still holds the dongle, or when your user was just allowed to use Docker. Without it the station did not start.
- **The [quick start](https://github.com/WeatheredScientist/weewx-rtldavis/blob/main/docs/QUICKSTART.md) is clearer** where its first run on a Raspberry Pi got stuck.
- **Without Docker:** the settings `weectl` writes for a new station fit the US: the US band, a 0.01 inch rain bucket, and the decoder at `/usr/local/bin/rtldavis`. In Europe, or with a metric bucket, change them. An existing `weewx.conf` is left alone.

**Not fixed:** readings heard between a Raspberry Pi's boot and the moment it gets the real time are filed under the old time. On our Pi 400 that was 37 seconds.

**Not changed:** the radio settings, the decoder, the checks on the readings, and the loop file's contract (1.2). Driver banner `0.20+ws.17`; `influx.py` stays `0.20+ws.5`. Ubuntu 26.04, Python 3.14 and WeeWX 5.6.0, as before.

**Assets:** `host-setup.sh` (sha256 TODO), `docker-compose.yml`, `env.example` (save it as `.env.example`; GitHub renames dotfile assets).

**Docker Hub:** `weatheredscientist/weewx-rtldavis:v2.10.1`, multi-arch (amd64 and arm64). The arm64 image of v2.10.0 has received a live station on a Raspberry Pi 400 since 2026-12-30. TODO: its reception over the three scored days.

Running v2.10.0? Change the image tag to `v2.10.1` and recreate the container. The restart keeps its records.

## Release day (maintainer; not part of the release text)

**Which layer each change is in, on the maintainer's station**

| Change | Layer that wins | Goes live by |
|---|---|---|
| The driver (`ws.17`), text in `dewpoint_service.py` and `pressure_service.py` | the image (the unit mounts neither; read 12-31) | build, tag, restart |
| `loop_json_writer.py` 1.2.2 | the mounted file | `marvinctl pull` (part of the release script), then the same restart |
| `seed_config.py`, `host-setup.sh`, the default config | new installs only | the release assets and the image |

**Order.** Each step waits for the owner's yes.
1. **Not before 2027-01-03, 2:27 PM ET.** DEC-0267's week on v2.10.0 is read first; a restart into another version would cut it short.
2. **The Pi, after its scored days end (01-03, 10 PM ET) and are read:** build this tree there, run it, switch the Pi off for at least four minutes, switch it on. PASS: the clock jumps by more than 150 s after the first packet, and there is no `process stalled`. This is the fix's only run on real hardware.
3. `bash ops/restart_release.sh v2.10.1 --check`, then `--go`. It checks the deploy hold first. This is the second of the three restarts that judge DEC-0276, by `docs/RESTART-REFILL-DESIGN.md` §10.
4. Promotion to `main`, `prod-baseline-YYYYMMDD`, tag `v2.10.1`, the GitHub release, Docker Hub's `-amd64` push and the joined tag (`docs/CONVENTIONS.md`), the extension tag `loopjson-v1.2.2`. `:latest` last, after a clean night.

**Rollback**
- **The image:** `marvinctl --tenant weewx tag weatheredscientist/weewx-rtldavis:v2.10.0-prod-pre-v2.10.1 weatheredscientist/weewx-rtldavis:marvin-live`, then `restart weewx.service`.
- **The mounted loop writer** differs from 1.2.1 by one debug line and the version, and works with either driver. It can stay.
