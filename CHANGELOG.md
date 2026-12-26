# Changelog — weewx-rtldavis

Most recent first. Governance-era entries are session-tagged (`[S16]`, `[S17]`, …). Release tags
(`v2.0.1`, `prod-baseline-20260704`, …) are called out inline. Pre-governance history is summarized
under [Pre-S16].

---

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
- Backlog closed by reading: off-site backups keep versions; a value the driver refuses is refilled for at most 300 s, as the contract allows.

## [S250] — 2026-12-26 — MQTT output for Home Assistant: design (DEC-0274). No code or prod change

- `docs/MQTT-OUTPUT-DESIGN.md`: a fourth extension, `loopmqtt`, sends the loop file and the day's rain to the user's own broker, with Home Assistant discovery. Not in the image; the image gains only the `paho-mqtt` library.
- Two maintained extensions already do this. Read in their source, not run: by default both leave a dead sensor's last value on screen, and MQTTPublish 1.3.0 stops WeeWX after about two minutes without a broker. The build tests both claims before we say them in public.
- Found: Home Assistant restarts a value's expiry on any message to its topic, so one live sensor keeps the dead ones in the same message looking alive. `loopmqtt` sends "unknown" instead.
- Found: stock WeeWX puts no day's rain total in loop packets, so it comes from the database.

## [S249] — 2026-12-26 — Bad-reading checks for any driver: built as `readingqc` 1.0.0 (DEC-0273). No prod change

- `extensions/readingqc/`: the service, an installer that puts it after `StdQC`, a build script, an install proof and a workflow. Not in the image.
- In real WeeWX 5.0.0 and 5.6.0 behind the simulated board, a live 116 mph gust, a refilled 298 mph gust, a temperature 23 °F high and 0.8 in of rain in one packet no longer reach the loop file, InfluxDB or the database. Nothing else changed.
- Six clean hours are identical with the service and without. The 11 logged days lose no real reading (238,558 wind, 59,520 temperature, 12,194 humidity).
- Added to the design: wind chill and apparent temperature go with refused wind, and a false low wind does not cost a record its wind (`docs/PORTABLE-QC-DESIGN.md` §13).
- The stand-in board now repeats its slow sensors as the real one does, and takes false readings.
- The board tests wait until WeeWX has finished a packet before they move the clock. They moved it on seeing the loop file, and CI measured a 15 s loop interval once.
- A stop of WeeWX that arrives while `readingqc` reads its settings is passed on, not logged as a bad setting (the fault S247 found in the loop writer).
- 12-26: released as `readingqc-v1.0.0`, on the owner's yes. The tracked ask list no longer stops a commit (ops#582); pushes still ask.
