# Changelog — weewx-rtldavis

Most recent first. Governance-era entries are session-tagged (`[S16]`, `[S17]`, …). Release tags
(`v2.0.1`, `prod-baseline-20260704`, …) are called out inline. Pre-governance history is summarized
under [Pre-S16].

---

## 2026-12-13 — DEC-0236 readout: PASS

- The NAS V4L stream decoded 91.2% of prod's frames over 12-06 to 12-13 ET, 0.15 byte disagreements per 10,000, no stalls or restarts, peak 119 MB (ops#440). Daily coverage was under 90% on the last three days.

## [S226] — 2026-12-11 — Sensor-box design round queued; 7b and the step 8 reboot read (#659)

- `BOOT.md` job 8: the ops#524 box (HLF-spec T/RH, barometer, mains plus wifi, calibrated beside the Davis; wind and a V4L link later) is designed with ops#110 after 12-14; BOOT trimmed under the tier cap (#659). ops#465 B5 hardware answer: a Pi 5 16 GB plus one more board, non-915 MHz preferred, after 12-14.
- ops#440 answers: step 8's reboot and step 7c each moved up to 12-11, no objection. heartofgold's 7b pin installed 11:10:58 AM ET, the reboot done 11:35 AM ET; prod recorded again with 11:32 to 11:34 missing (about 4 minutes, far under DEC-0236's 1 h bar: the window stands, the readout notes it). Next action: Mon 12-14, the v2.6.0 restart.

## [S225] — 2026-12-09 — The S224 leftovers closed out; BOOT leads with the 12-14 restart (#655, #657)

- ops#513 closed with a comment; its fog trigger (the owner's 2026-12-09 decision: no sensor swap, a thick-fog reading that stays low is the warranty case) is a standing watch in `BACKLOG.md` (#655). ops#519 answered and left open for the other two repos; #654 and the other session's S224 closeout (#656) merged.
- `BOOT.md` rewritten around the restart: preconditions met (#653, heartofgold `b5f099d`), the 12-13 readout, `ops/restart_1214.sh v2.6.0 --check` then `--go`, what follows on green (#657). The restart is S226. Branch cleanup: ten merged remote branches and two local ones deleted, `s202-v4l-test` kept. Numbered S225 by the owner's call; DEC-0253 alone would not have claimed it (no code, DEC or prod change).

## [S224] — 2026-12-09 — ops#513 and ops#519 answered; closeout names the tier-cap test (#654)

- ops#513: the rain-dropout ask answered from the archive (287,483 records, 05-19 to 12-09, read through the dashboard's series proxy) and 31 days of prod logs. No rain-linked humidity dropouts; 4 `rejecting implausible` lines, all `wind_speed`. 07-04's console "--" has no gap in our archive (flat 80.6, 20:40 to 20:48); prod logs start 11-09, so the raw packets are unseen. The owner's decision stands: no swap, the fog case is the trigger.
- ops#519: weewx already runs the caps as `tests/test_tier_caps.py` (DEC-0239), in CI and in the local green gate; `CLAUDE.md` closeout step 1 now names it (#654). `**Answered:** weewx` posted.
