# Changelog — weewx-rtldavis

Most recent first. Governance-era entries are session-tagged (`[S16]`, `[S17]`, …). Release tags
(`v2.0.1`, `prod-baseline-20260704`, …) are called out inline. Pre-governance history is summarized
under [Pre-S16].

---

## [S232] — 2026-12-21 — v2.8.0 in prod

- `ops/restart_release.sh v2.8.0 --go` at 8:54 PM ET, GREEN on its first run: image `eaaa5e4a…`, driver `0.20+ws.14` (sha `561d0300…`), one archive record missed (20:55). Rollback `:v2.7.0-prod-pre-v2.8.0`. DEC-0257 and DEC-0258 are live.

## [S232] — 2026-12-21 — v2.8.0 release PR

- DEC-0258 built: librtlsdr's `cb transfer status:` line ends the decoder at once and is logged as USB, not RF; each decoder gets its own stderr queue; the Dockerfile checks that the library still holds the string. Tested against a real child process, not a real dongle.
- Bump to v2.8.0, driver `0.20+ws.14`. *Why 2.8.0:* `windGust10` can now be null (DEC-0257); no edit needed for an image-created config. Also carries the arm64 librtlsdr fix (#686). `docs/RELEASE-NOTES-NEXT.md` drafted.

## [S231] — 2026-12-21 — Docket cleared by child sessions; `:latest` = v2.7.0. No prod change

- #584: the driver nulls `windGust10` when the wind received over the last 11 minutes cannot support it (DEC-0257, #687); ships in the next image.
- The arm64 image loads our librtlsdr v2.0.3 instead of Ubuntu's 2.0.2 (apt `rtl-sdr` dropped, checked in the build and the smoke test); `host-setup.sh` installs the current release instead of v2.4.0, and a test compares every version pin (#686). Not released.
- `ops/rotate_influx_token.sh`, a one-command InfluxDB write-token rotation (#685): prepared, not run.
- The monitor units (ops and public example) drop `Wants=`, so starting the monitor no longer starts weewx (ops#558, #681).
- `docs/DECODER-EXIT-DESIGN.md`: the Go exit-on-`ReadAsync` patch is dropped for a small driver change (DEC-0258, #684). `docs/PI4-TESTBED-DESIGN.md` proposes a Pi 4 test bed for the V4L (#682). ROADMAP reconciled, next check S242; BACKLOG watches swept (#683).
- Docker Hub `:latest` moved to v2.7.0 (owner). The first try hit a zsh modifier (`$R:latest`) and created a stray public repo, `weewx-rtldavisatest`; the owner deletes it. Closed #579 and #650; replies posted on #514, #584 and #673. 13 merged branches cleared.

## [S230] — 2026-12-21 — v2.7.0 published

- Promoted to `main` (#679), tags `v2.7.0` and `prod-baseline-20261221`, GitHub release, Hub `:v2.7.0` joined multi-arch (`9a3e72c3…`). Closed #668. Answered `eaglehunt-ops#558` (nothing needs the monitor's `Wants=weewx.service`). `:latest` not moved (owner's).

## [S230] — 2026-12-21 — v2.7.0 in prod

- `ops/restart_release.sh v2.7.0 --go` at 12:24 PM ET, GREEN on its first run: image `bac0bb8d…`, driver `0.20+ws.13` (sha `cb191ae2…`), two archive records missed (12:24, 12:25). Rollback `:v2.6.0-prod-pre-v2.7.0`. DEC-0254 and DEC-0255 are live. Promotion PR opened; tags, release and Docker Hub are still to do.

## [S230] — 2026-12-20 — v2.7.0 release PR drafted (not released)

- Bump to v2.7.0, driver `0.20+ws.13`: Dockerfile, compose, DEPLOY, README, QUICKSTART, the systemd example, the driver ledger, CHANGES-FROM-UPSTREAM; `docs/RELEASE-NOTES-NEXT.md` drafted (DEC-0254 held-gust fix, DEC-0255 `anemometer_type`). *Why 2.7.0:* emitted `windGust10` values change; no edit needed for an image-created config. `ops/restart_release.sh` (no root hop; deploy-hold check first; verifies from `logs/weewx.log`) builds and ships it. Syntax-checked and `--check` read-only to the preflight; never run with `--go`.
- Answered `eaglehunt-ops#482`: nothing needs the V4L on Foundation's port `1-3`; cleanup and the stick's next home are the owner's call.

## [S229] — 2026-12-18 — The Foundation lifeboat for a marvin outage (DEC-0256), not run

- `docs/LIFEBOAT-RUNBOOK.md` answers `eaglehunt-ops#553`: for a marvin outage the prod stick moves to Foundation's front port and `:vX.Y.Z-amd64` runs there confined, with a copy of prod's config and archive. Uploads continue; InfluxDB, the dashboard, HLF and the monitor are dark.
- `ops/lifeboat.sh` is every owner step as one command (`check`, `kit`, `rehearse`, `leave`, `start`, `status`, `stop`, `return`, `done`). `ops/lifeboat_merge.py` merges only rows newer than marvin's last record; `ops/lifeboat_conf.py` sets gain 496 and InfluxDB off on Foundation's copy. Nothing has run on either box; the rehearsal is next.
- heartofgold's review of the two marvin root hops (`ops#553`), fixed before any live run: the kit step reads the tenant's tree as the tenant, with size caps, and both boxes refuse a kit entry that is not a regular file or a directory; `leave` also disables `weewx-monitor.service` (it wants prod) and `return` enables it last; "prod is stopped" means `inactive` or `failed` and is checked three times; the merge holds its checks inside one `BEGIN IMMEDIATE` transaction, with an `integrity_check` of both files. A failed refill ends `RED`, with `bash ops/lifeboat.sh refill` to retry: `ops/backfill_container.py` now exits 1 when a write fails (it always exited 0), and with `--require-records` when the range is empty.
