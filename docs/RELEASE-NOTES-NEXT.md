# Release notes, next minor image (proposed v2.7.0): DRAFT

**In prod since 2026-12-21.** Waits on the promotion merge and the owner's yes to tag and publish. Delete this
file once the text is in the GitHub release.

## Release text

**A held wind gust now keeps one value, and a Vantage Vue can get raw wind.**

**Why 2.7.0:** a minor release. Emitted `windGust10` values change (a gust is corrected at its own direction); nothing needs an edit to an install the image created.

**Changes for existing installs**
- **`windGust10` no longer wobbles 1 to 2 mph inside one gust** (#668, DEC-0254). The gust's speed correction used the vane's current direction, which moves while the gust is held. It now uses the direction the gust itself carries (16 sectors). Replayed on 298,080 prod frames, 303 of 1,248 held gusts changed value before and none after. In two sectors the middle of a sector can read up to 4 mph high at a raw 20 mph.
- **New opt-in `[Rtldavis] anemometer_type = vp2|vue`** (DEC-0255). The default is `vp2` and its output is unchanged. `vue` gives a Vantage Vue raw speed and gust and the Vue vane formula. A Vue cannot be told from a VP2 in the radio stream, so this is a setting. It is unverified against a Vue console: a Vue owner's log and console readings would close that.

**Not changed:** the radio settings, the data contract the `loopjson` 1.2.0 extension writes (1.2), the rain handling and the dongle handling. Driver banner `0.20+ws.13`.

**Assets:** `host-setup.sh` (sha256 `ea6aa952b420d89864c0aae99fc5ec1dcf480abe5062373b377f708a33e440c8`), `docker-compose.yml`, `env.example` (save it as `.env.example`; GitHub renames dotfile assets).

**Docker Hub:** `weatheredscientist/weewx-rtldavis:v2.7.0`, multi-arch (amd64 and arm64).

Running v2.6.0? An existing `weewx.conf` is left alone; nothing to edit.

## Release-day checklist

1. The deploy-hold check passes (`CONSTANTS.md` §Deploy hold); this branch merged.
2. Build on marvin through `ops/restart_release.sh` (it also tags the rollback and restarts); the baked driver sha equals `dev`'s `rtldavis.py`, banner `0.20+ws.13`.
3. After it is in prod and verified: promote `dev` to `main`, `prod-baseline-YYYYMMDD`, `git tag -a v2.7.0`, `gh release create`, `image-publish.yml`, `scripts/join_multiarch.sh` (dry run, then `--apply` on the owner's go), as `docs/CONVENTIONS.md` says. `:latest` is the owner's.
4. Delete this file; CONSTANTS' prod-image and rollback rows move to v2.7.0; close #668; check whether #579 can close.
