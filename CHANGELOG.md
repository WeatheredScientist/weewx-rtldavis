# Changelog — weewx-rtldavis

Most recent first. Governance-era entries are session-tagged (`[S16]`, `[S17]`, …). Release tags
(`v2.0.1`, `prod-baseline-20260704`, …) are called out inline. Pre-governance history is summarized
under [Pre-S16].

---

## [S225] — 2026-12-09 — The S224 leftovers closed out; BOOT leads with the 12-14 restart (#655, #657)

- ops#513 closed with a comment; its fog trigger (the owner's 2026-12-09 decision: no sensor swap, a thick-fog reading that stays low is the warranty case) is a standing watch in `BACKLOG.md` (#655). ops#519 answered and left open for the other two repos; #654 and the other session's S224 closeout (#656) merged.
- `BOOT.md` rewritten around the restart: preconditions met (#653, heartofgold `b5f099d`), the 12-13 readout, `ops/restart_1214.sh v2.6.0 --check` then `--go`, what follows on green (#657). The restart is S226. Branch cleanup: ten merged remote branches and two local ones deleted, `s202-v4l-test` kept. Numbered S225 by the owner's call; DEC-0253 alone would not have claimed it (no code, DEC or prod change).

## [S224] — 2026-12-09 — ops#513 and ops#519 answered; closeout names the tier-cap test (#654)

- ops#513: the rain-dropout ask answered from the archive (287,483 records, 05-19 to 12-09, read through the dashboard's series proxy) and 31 days of prod logs. No rain-linked humidity dropouts; 4 `rejecting implausible` lines, all `wind_speed`. 07-04's console "--" has no gap in our archive (flat 80.6, 20:40 to 20:48); prod logs start 11-09, so the raw packets are unseen. The owner's decision stands: no swap, the fog case is the trigger.
- ops#519: weewx already runs the caps as `tests/test_tier_caps.py` (DEC-0239), in CI and in the local green gate; `CLAUDE.md` closeout step 1 now names it (#654). `**Answered:** weewx` posted.

## [S223b] — 2026-12-09 — v2.6.0 release PR drafted (not released)

- Bump to v2.6.0, driver `0.20+ws.12`: Dockerfile, compose, DEPLOY, README, QUICKSTART, the systemd example, the driver ledger, CHANGES-FROM-UPSTREAM; `docs/RELEASE-NOTES-NEXT.md` drafted (DEC-0249 rain recovery, weewx 5.6.0). *Why 2.6.0:* emitted rain values change; no edit needed for an image-created config. Builds and ships on 12-14 via `ops/restart_1214.sh`.

## [S223] — 2026-12-09 — #650 agreed; the 12-14 restart built as one command

- `ops/restart_1214.sh` (+ `restart_1214_root.sh`, `rain_cap_conf.py`, `docs/RESTART-1214-RUNBOOK.md`): preflight, build, one root hop (heartofgold's unit installer, conf backups, DEC-0236 prod-off, `[StdQC]` rain 0.6), restarts, verify. Date-gated to 12-14; tested for syntax and the editors only, never run on marvin (PR #652).
- #650: agreed `--memory 1536m --memory-reservation 768m` for `weewx-influxdb`, deployed with that restart (#651). V4L vs v3 status poll, frame counts only: 96.9% to 91.9% of prod's frames over 12-06 to 12-09 (partial); the readout stays 12-13.
