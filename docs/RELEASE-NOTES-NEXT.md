# Release notes, next minor image (proposed v2.6.0): DRAFT

**Not ready.** Waits on DEC-0236's window (closes 12-13) and the 12-14 restart (`docs/RESTART-1214-RUNBOOK.md`).
Delete this file in the promotion PR, once the text is in the GitHub release. `TODO` marks what only release day can fill.

## Release text

**Rain that falls during a reception gap is now recovered**, and WeeWX moves to 5.6.0.

**Why 2.6.0:** a minor release. Emitted rain values change (a recovered catch-up is booked where it used to be lost); nothing needs an edit to an install the image created.

**Changes for existing installs**
- **A rain jump the driver used to reject is now recovered** (DEC-0249). When the rain counter jumps further than one reading can be trusted for (over 16 tips), the driver still rejects that reading. If the next one, at least 2 seconds later, continues from it, and that much rain was possible in the time since the last good reading, the whole jump (up to 45 tips) is booked; before, it was lost. The rain is recorded in the minute it was confirmed, so totals are right and the per-minute shape is not. A jump to exactly 0 is never recovered (it looks like an ISS reset), and neither is rain that falls while the driver is stopped.
- **If your `weewx.conf` has `rain = 0, 0.3, inch` under `[StdQC]`** (copied from our example), change it to `0, 0.6, inch`, or WeeWX will discard larger recoveries. A config the image created has WeeWX's own limit and needs no edit.
- **WeeWX is 5.6.0** (#625).

**Not changed:** the radio settings, the data contract the `loopjson` 1.2.0 extension writes (1.2), and the dongle handling. Driver banner `0.20+ws.12`.

**Assets:** `host-setup.sh` (sha256 TODO), `docker-compose.yml`, `env.example` (save it as `.env.example`; GitHub renames dotfile assets).

**Docker Hub:** `weatheredscientist/weewx-rtldavis:v2.6.0`, multi-arch (amd64 and arm64).

Running v2.5.0? An existing `weewx.conf` is left alone. Check your `[StdQC]` rain limit as above.

## Release-day checklist

1. DEC-0236's readout posted on ops#440 (12-13); this branch merged.
2. Build on marvin through `ops/restart_1214.sh` (it also tags the rollback, applies the config and restarts); the baked driver sha equals `dev`'s `rtldavis.py`, banner `0.20+ws.12`.
3. After it is in prod and verified: promote `dev` to `main`, `prod-baseline-YYYYMMDD`, `git tag -a v2.6.0`, `gh release create`, `image-publish.yml`, `scripts/join_multiarch.sh` (dry run, then `--apply` on the owner's go), as `docs/CONVENTIONS.md` says. `:latest` is the owner's.
4. Delete this file; CONSTANTS' prod-image and rollback rows move to v2.6.0.
