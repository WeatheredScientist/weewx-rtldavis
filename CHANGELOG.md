# Changelog — weewx-rtldavis

Most recent first. Governance-era entries are session-tagged (`[S16]`, `[S17]`, …). Release tags
(`v2.0.1`, `prod-baseline-20260704`, …) are called out inline. Pre-governance history is summarized
under [Pre-S16].

---

## [S223b] — 2026-12-09 — v2.6.0 release PR drafted (not released)

- Bump to v2.6.0, driver `0.20+ws.12`: Dockerfile, compose, DEPLOY, README, QUICKSTART, the systemd example, the driver ledger, CHANGES-FROM-UPSTREAM; `docs/RELEASE-NOTES-NEXT.md` drafted (DEC-0249 rain recovery, weewx 5.6.0). *Why 2.6.0:* emitted rain values change; no edit needed for an image-created config. Builds and ships on 12-14 via `ops/restart_1214.sh`.

## [S223] — 2026-12-09 — #650 agreed; the 12-14 restart built as one command

- `ops/restart_1214.sh` (+ `restart_1214_root.sh`, `rain_cap_conf.py`, `docs/RESTART-1214-RUNBOOK.md`): preflight, build, one root hop (heartofgold's unit installer, conf backups, DEC-0236 prod-off, `[StdQC]` rain 0.6), restarts, verify. Date-gated to 12-14; tested for syntax and the editors only, never run on marvin (PR #652).
- #650: agreed `--memory 1536m --memory-reservation 768m` for `weewx-influxdb`, deployed with that restart (#651). V4L vs v3 status poll, frame counts only: 96.9% to 91.9% of prod's frames over 12-06 to 12-09 (partial); the readout stays 12-13.

## [S222] — 2026-12-08 — #646: the 12-07 gap backfill built and rehearsed; DEC-0253 (when no session is owed)

- `ops/err0015_backfill.py` puts the 35 missing records (00:30 to 01:04 ET, 0.11 in of rain) from `weewx-v4lab` into the archive and InfluxDB and raises the later rain totals; ERR-0015, **applied 12-08**. Rehearsed on a copy of prod's archive with weewx 5.3.1 (apply, re-run, revert) and dry-run against InfluxDB. Applied to prod's weewx 5.5.2 and InfluxDB on the owner's yes, with no restart. DEC-0253 adopts ops#510. CONSTANTS: `:latest` and `lease_dir` rows brought up to S217's state. S219 rolled to the archive.
- `docs/ROADMAP.md`: the scheduled full reconciliation, on time; six stale lines fixed (confirm-on-reject built as DEC-0249, the upstream job pointer, P1's header, the retired apparatus, `influx.py` ws.3 in prod, the ops issue filed as ops#488); S212's entry moved to `docs/ROADMAP-ARCHIVE.md` Block 8. Next check S232.

## [S221] — 2026-12-07 — Cross-repo answers: ops#489 reader check, the 12-07 outage measured

- ops#489 item 3: nothing in weewx reads the tenant-path `monitor.env` symlink (repo grep, tenant-root listing); heartofgold removed it 12-06 10:47 AM ET, no restart, and the two comments describing it (`docs/ARCHITECTURE.md`, `ops/weewx-monitor.service`) now say so. ops#440: marvin's 12-07 NVMe dropout and power cycle cost 35 archive records (00:30 to 01:04 ET, 36 min), under DEC-0236's 1 h line, so the window stands; no other gap through 22:09. No objection to ops#504's two dashboard units (installed 12-07 3:34 PM ET, no weewx unit touched). BOOT drops the closed ops#449/#488/#498/#500. No weewx prod change. S218 rolled to the archive.

## [S220] — 2026-12-05 — Cross-repo answers; `s202-v4l-test`'s end condition set

- ops#440: answered heartofgold S138, prod-off and its restart move to 12-14, so the UPS plug-pull on marvin stays 12-13 (HoG recorded it in `RB-post-soak` `99f466a`). dash#1488: after the 12-05 00:15 ET nightly run, 12-03's `eh_rollup` `daily` `windGust_mph` max reads 9 (maxtime 12:36 PM ET), healed with no replay. BOOT now says when `s202-v4l-test` becomes a tag. HoG's marvin reboot (12-05, 2:06 PM ET, cleared by weewx) cost 4 archive records (14:07 to 14:10); prod verified back on `099c1dbe…`, every minute recorded since 14:11. No weewx prod change. S217 rolled to the archive.
