# Changelog — weewx-rtldavis

Most recent first. Governance-era entries are session-tagged (`[S16]`, `[S17]`, …). Release tags
(`v2.0.1`, `prod-baseline-20260704`, …) are called out inline. Pre-governance history is summarized
under [Pre-S16].

---

## [S224] — 2026-12-09 — ops#513 and ops#519 answered; closeout names the tier-cap test (#654)

- ops#513: the rain-dropout ask answered from the archive (287,483 records, 05-19 to 12-09, read through the dashboard's series proxy) and 31 days of prod logs. No rain-linked humidity dropouts; 4 `rejecting implausible` lines, all `wind_speed`. 07-04's console "--" has no gap in our archive (flat 80.6, 20:40 to 20:48); prod logs start 11-09, so the raw packets are unseen. The owner's decision stands: no swap, the fog case is the trigger.
- ops#519: weewx already runs the caps as `tests/test_tier_caps.py` (DEC-0239), in CI and in the local green gate; `CLAUDE.md` closeout step 1 now names it (#654). `**Answered:** weewx` posted.

## [S223b] — 2026-12-09 — v2.6.0 release PR drafted (not released)

- Bump to v2.6.0, driver `0.20+ws.12`: Dockerfile, compose, DEPLOY, README, QUICKSTART, the systemd example, the driver ledger, CHANGES-FROM-UPSTREAM; `docs/RELEASE-NOTES-NEXT.md` drafted (DEC-0249 rain recovery, weewx 5.6.0). *Why 2.6.0:* emitted rain values change; no edit needed for an image-created config. Builds and ships on 12-14 via `ops/restart_1214.sh`.

## [S223] — 2026-12-09 — #650 agreed; the 12-14 restart built as one command

- `ops/restart_1214.sh` (+ `restart_1214_root.sh`, `rain_cap_conf.py`, `docs/RESTART-1214-RUNBOOK.md`): preflight, build, one root hop (heartofgold's unit installer, conf backups, DEC-0236 prod-off, `[StdQC]` rain 0.6), restarts, verify. Date-gated to 12-14; tested for syntax and the editors only, never run on marvin (PR #652).
- #650: agreed `--memory 1536m --memory-reservation 768m` for `weewx-influxdb`, deployed with that restart (#651). V4L vs v3 status poll, frame counts only: 96.9% to 91.9% of prod's frames over 12-06 to 12-09 (partial); the readout stays 12-13.

## [S222] — 2026-12-08 — #646: the 12-07 gap backfill built and rehearsed; DEC-0253 (when no session is owed)

- `ops/err0015_backfill.py` puts the 35 missing records (00:30 to 01:04 ET, 0.11 in of rain) from `weewx-v4lab` into the archive and InfluxDB and raises the later rain totals; ERR-0015, **applied 12-08**. Rehearsed on a copy of prod's archive with weewx 5.3.1 (apply, re-run, revert) and dry-run against InfluxDB. Applied to prod's weewx 5.5.2 and InfluxDB on the owner's yes, with no restart. DEC-0253 adopts ops#510. CONSTANTS: `:latest` and `lease_dir` rows brought up to S217's state. S219 rolled to the archive.
- `docs/ROADMAP.md`: the scheduled full reconciliation, on time; six stale lines fixed (confirm-on-reject built as DEC-0249, the upstream job pointer, P1's header, the retired apparatus, `influx.py` ws.3 in prod, the ops issue filed as ops#488); S212's entry moved to `docs/ROADMAP-ARCHIVE.md` Block 8. Next check S232.
