# The 2026-12-14 prod restart (runbook)

**One command, one `ssh marvin-sudo` touch.** Built S223; untested against marvin until the day.

## Why one restart, and why not before 12-13

DEC-0236 scores the V4L against prod over 12-06 00:00 to 12-13 00:00 ET with prod's arm fixed. A new
image, a conf change or the restart's own frame gap changes prod's side, so no prod restart ran before the window
closed. Planned for 12-14; moved to 12-13 by the owner once the readout was posted. The restart carries every change that only a restart loads:

| Change | Where it lives |
|---|---|
| DEC-0249 confirm-on-reject (cap 45) and weewx 5.6.0 (#625) | the new image (`:vX.Y.Z`, the first built after 12-13) |
| `[StdQC]` rain 0.3 to 0.6 | live `weewx.conf` and `weewx.conf.rx-baseline` (`ops/rain_cap_conf.py`) |
| DEC-0236 prod-off: `debug_rtld` 1, logger removed | live `weewx.conf` (`ops/dec0236_logging.py`) |
| `RTLSDR_DEVICE` pin (DEC-0235) | `weewx.service`, heartofgold's unit |
| `weewx-influxdb` `--memory 1536m --memory-reservation 768m` (#650) | `weewx-influxdb.service`, heartofgold's unit |

## Before the day (all must be true; `--check` reads them)

1. DEC-0236's readout is posted (12-13) and marvin is back from HoG's UPS plug-pull.
2. **The release PR is merged to `dev`:** version bump (a minor, DEC-0222), the Dockerfile stamp,
   CHANGELOG, BOOT. The script reads the stamp.
3. **heartofgold's PR is merged to its `origin/main`:** `RTLSDR_DEVICE=<the v3's serial, from the last
   start log's dongle: line>` in `weewx.service`, and the two memory flags in `weewx-influxdb.service`.
   The serial stays in that private repo, never here. Ring the HoG session with the issue number.
4. This checkout is at `origin/dev`'s tip and clean.

## The command

    bash ops/restart_1214.sh vX.Y.Z --check
    bash ops/restart_1214.sh vX.Y.Z --go

`--go` order: pull and build, baked-driver sha check, rollback tag, the root hop
(`ops/restart_1214_root.sh`: heartofgold's `install-tenant-units.sh --only` the two units, config
backups to `conf-archive/`, prod-off, rain 0.6), tag `:marvin-live`, restart `weewx-influxdb.service`
then `weewx.service`, verify (`dongle:` line, archive records, no ` data:` frames, `:marvin-live` id,
influx cgroup, rain limit). Red prints the rollback line.

## After green (agent, on the owner's yes in chat)

`docker kill weewx-v4lab` on the NAS (Class C). Then BOOT, CONSTANTS (rollback chain, live-config
deviation row for rain 0.6), CHANGELOG, a heartofgold CHANGELOG line, retire `s202-v4l-test` to
`record/s202-v4l-test` on `3834fb2`, and ask about #586.

## Rollback

    marvinctl --tenant weewx tag weatheredscientist/weewx-rtldavis:vPREV-prod-pre-vX.Y.Z weatheredscientist/weewx-rtldavis:marvin-live
    marvinctl --tenant weewx restart weewx.service

The rain limit can stay at 0.6 with the old driver (nothing books over 16 tips); to put it back, run
`ops/rain_cap_conf.py revert` on both confs (an owner step). The influx cap and the pin are unit
reverts in heartofgold. Backups: `weewx-data/conf-archive/*.pre-1214`.

## Not tested

The root hop, the `marvinctl` verb spellings and the verify loop have never run against marvin. The
date gate, the editors and the shell syntax are tested here. Read the first `--go` as a rehearsal of
its own preflight: `--check` runs everything read-only that can be run without changing marvin.
