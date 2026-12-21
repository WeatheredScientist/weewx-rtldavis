# Changelog — weewx-rtldavis

Most recent first. Governance-era entries are session-tagged (`[S16]`, `[S17]`, …). Release tags
(`v2.0.1`, `prod-baseline-20260704`, …) are called out inline. Pre-governance history is summarized
under [Pre-S16].

---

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

## [S228] — 2026-12-15 — #668: a held gust keeps one `windGust10` (DEC-0254), not released

- `[Rtldavis] anemometer_type = vp2 | vue` (DEC-0255; `RTLDAVIS_ANEMOMETER` on a first start). Default `vp2`: output unchanged. `vue`: raw speed and gust, the Vue vane formula. From Davis's documents and community decoders, not checked against a Vue.

- Message 9's gust is corrected at its own direction (`pkt[5]`'s low nibble, one of 16 sectors), not the vane's current one. Replayed on 298,080 prod frames: 303 of 1,248 held gusts changed value before, none after. No version bump until the next release. DEC-0245 is untouched; its margin needs a re-measure.

- The owner set v2.7.0 for around 2026-12-20, to carry both, with #650's memory reading in the same window (#669, #670 merged).

## [S227] — 2026-12-13 — v2.6.0 in prod (driver `0.20+ws.12`, weewx 5.6.0)

- Restart moved from 12-14 to 12-13 by the owner (#662); `:marvin-live` is `586d30c5…` since 6:44 PM ET, one record missed. DEC-0249 confirm-on-reject, `[StdQC]` rain 0.6, the `RTLSDR_DEVICE` pin, the influx cap and DEC-0236's prod-off are live. Rollback `:v2.5.0-prod-pre-v2.6.0`.
- The script printed RED on a good start: its verify step counted `marvinctl logs` (stdout), but weewx logs to `logs/weewx.log`. Verified by hand. A one-off script, not fixed.
- `weewx-v4lab` killed (owner); `s202-v4l-test` retired to tag `record/s202-v4l-test`.

## 2026-12-13 — DEC-0236 readout: PASS

- The NAS V4L stream decoded 91.2% of prod's frames over 12-06 to 12-13 ET, 0.15 byte disagreements per 10,000, no stalls or restarts, peak 119 MB (ops#440). Daily coverage was under 90% on the last three days.

## [S226] — 2026-12-11 — Sensor-box design round queued; 7b and the step 8 reboot read (#659)

- `BOOT.md` job 8: the ops#524 box (HLF-spec T/RH, barometer, mains plus wifi, calibrated beside the Davis; wind and a V4L link later) is designed with ops#110 after 12-14; BOOT trimmed under the tier cap (#659). ops#465 B5 hardware answer: a Pi 5 16 GB plus one more board, non-915 MHz preferred, after 12-14.
- ops#440 answers: step 8's reboot and step 7c each moved up to 12-11, no objection. heartofgold's 7b pin installed 11:10:58 AM ET, the reboot done 11:35 AM ET; prod recorded again with 11:32 to 11:34 missing (about 4 minutes, far under DEC-0236's 1 h bar: the window stands, the readout notes it). Next action: Mon 12-14, the v2.6.0 restart.

## [S225] — 2026-12-09 — The S224 leftovers closed out; BOOT leads with the 12-14 restart (#655, #657)

- ops#513 closed with a comment; its fog trigger (the owner's 2026-12-09 decision: no sensor swap, a thick-fog reading that stays low is the warranty case) is a standing watch in `BACKLOG.md` (#655). ops#519 answered and left open for the other two repos; #654 and the other session's S224 closeout (#656) merged.
- `BOOT.md` rewritten around the restart: preconditions met (#653, heartofgold `b5f099d`), the 12-13 readout, `ops/restart_1214.sh v2.6.0 --check` then `--go`, what follows on green (#657). The restart is S226. Branch cleanup: ten merged remote branches and two local ones deleted, `s202-v4l-test` kept. Numbered S225 by the owner's call; DEC-0253 alone would not have claimed it (no code, DEC or prod change).
