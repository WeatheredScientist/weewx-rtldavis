# Changelog — weewx-rtldavis

Most recent first. Governance-era entries are session-tagged (`[S16]`, `[S17]`, …). Release tags
(`v2.0.1`, `prod-baseline-20260704`, …) are called out inline. Pre-governance history is summarized
under [Pre-S16].

---

## [S253] — 2026-12-26 — The live check DEC-0264 still owes (#737). Prod: packet logging on for one day

- `ops/rxcheck_check.py` finds the packets each archive record really missed and compares them with the driver's own figure. On the v2.8.0 logs it reproduces DEC-0264's table.
- Packet logging in prod is on since 12-26 1:58 PM ET (one restart, one record lost, 1:59 PM). Readout after 12-27 2:00 PM ET, then off.

## [S252] — 2026-12-26 — What outside users of the repo see, cleaned up (#735). No behavior or prod change

- The driver's example config in `rtldavis.py` matches `weewx.conf.example`.
- The monitor's emails and log lines carry no internal IDs, and a test keeps it so. The monitor on marvin picks up the new text at its next restart.
- Issue templates added. `SECURITY.md` no longer says the documented setup runs `--privileged`. The pre-commit mypy is 2.3.0, as in CI.

## [S251] — 2026-12-26 — MQTT output for Home Assistant: built as `loopmqtt` 1.0.0 (DEC-0275). No prod change

- `extensions/loopmqtt/`: the service, an installer, a build script, an install proof and a workflow. Released 12-26 as `loopmqtt-v1.0.0`, on the owner's yes. Not in the image.
- With real WeeWX 5.0.0 and 5.6.0 and a real Mosquitto broker that was down at the start and gone for 40 minutes, all 74 records were archived and WeeWX never stopped.
- Home Assistant 2026.10.4's own MQTT code, fed what that WeeWX sent, shows a dead sensor as "unknown" and a stopped station as "unavailable". Home Assistant 2026.12 could not be tested yet.
- For the image's next release: `paho-mqtt` 2.2.0 in `requirements.txt`, checked by the image's smoke test. Nothing in the image uses it.
- The other two MQTT extensions have not been run through our test, so nothing about them is said in public (DEC-0274).
- `docs/INTERFACES.md` §1: the same JSON may also arrive by MQTT. The contract stays 1.2.
- 12-26, after the release: the broker tests now wait for the last message. `dev`'s own run failed once because a test cut the broker off with that message still on its way; the extension was not at fault.
- Backlog closed by reading: off-site backups keep versions; a value the driver refuses is refilled for at most 300 s, as the contract allows.

## [S250] — 2026-12-26 — MQTT output for Home Assistant: design (DEC-0274). No code or prod change

- `docs/MQTT-OUTPUT-DESIGN.md`: a fourth extension, `loopmqtt`, sends the loop file and the day's rain to the user's own broker, with Home Assistant discovery. Not in the image; the image gains only the `paho-mqtt` library.
- Two maintained extensions already do this. Read in their source, not run: by default both leave a dead sensor's last value on screen, and MQTTPublish 1.3.0 stops WeeWX after about two minutes without a broker. The build tests both claims before we say them in public.
- Found: Home Assistant restarts a value's expiry on any message to its topic, so one live sensor keeps the dead ones in the same message looking alive. `loopmqtt` sends "unknown" instead.
- Found: stock WeeWX puts no day's rain total in loop packets, so it comes from the database.
