# Release notes, v2.10.0: DRAFT

Delete this file once the text is in the GitHub release. `TODO` marks what only release day can fill.

## Release text

**An ordinary restart no longer loses records or rain, a stop signal really stops the container, and the log says why a packet was missed.**

**Why 2.10.0:** a minor release. There is one new setting, `frame_log`, and the loop file behaves differently for a moment after a restart. Nothing in an existing `weewx.conf` needs an edit.

**Changes for existing installs**
- **A restart keeps its records** (DEC-0276, DEC-0277). Until now a restart lost the minute in progress, then up to two and a half minutes of waiting for the station's channel, and any rain that fell meanwhile was never counted. Three things change:
  - **A new file, `rtldavis-frames.log`, in the archive directory** (`weewx-data/archive`). It holds the last 10 to 20 minutes of raw packets and stays under about 30 KB. After a restart the driver gives WeeWX the packets it had not archived, at their own times. To put the file elsewhere, set `frame_log` in `[Rtldavis]` to a path; to switch it off, leave the value empty (`frame_log =`). If the file cannot be written, the log says so once and a restart behaves as before.
  - **The decoder goes on where the station is.** It starts on the channel the station uses next. If it hears nothing there for about 23 seconds, it waits for the station as before.
  - **Rain in a gap of up to an hour is counted**, with the first reading after it.
  - **If you read the loop file:** right after a restart, `loop-data.txt` steps back for a fraction of a second. It runs again through packets up to about 75 seconds old and ends on the newest. A program that expects `dateTime` never to go back should ignore an older packet. The contract is still 1.2.
  - Minutes when nothing was listening, such as a long reboot, are still lost. So are this upgrade's own: v2.9.0 leaves no file to go on from.
  - Tested in real WeeWX 5.0.0 and 5.6.0, killed 18 times in 51 minutes: no record missing or doubled. TODO: what the first restarts on our own station showed.
- **A stop signal stops the container** (DEC-0276). WeeWX ignored it inside the container and started again, so `docker compose stop` waited ten seconds and then killed it. [`tini`](https://github.com/krallin/tini), a very small init program, is now process 1. You do not need `--init`; if you use it, it does no harm. If you replace the image's entrypoint with `/entrypoint.sh`, change it to `/usr/bin/tini -s -- /entrypoint.sh`, or remove the override.
- **The log says why a packet was missed** (DEC-0267, DEC-0269). Each miss gets one line, `Missed a packet:` and a cause: nothing heard, weak, overlap (something else was on the channel), garbled, another device only, samples lost, or not measured. When reception stops, the log also says whether the dongle still delivered samples.
- **A noise packet can no longer pull the decoder off the station's schedule** (DEC-0268). One that came within a tenth of a second after a real packet passed the check and cost three to four minutes of reception. It is now dropped.
- **InfluxDB: records wait while the server is away** (#727, DEC-0271). An archive record was dropped after three tries, so a server that started more slowly than WeeWX lost records. It now waits until InfluxDB answers. Records still waiting when WeeWX stops are not uploaded; WeeWX's own database has them. A packet with none of the values you chose is skipped, not sent empty. `influx.py` reports `0.20+ws.5`.
- **A stop during the loop file's write is no longer ignored.** The writer reports `loop_json_writer/1.2.1`.

**Also new**
- **Two optional extensions, not in the image:** [`loopmqtt`](https://github.com/WeatheredScientist/weewx-rtldavis/tree/main/extensions/loopmqtt) sends the live readings to your MQTT broker, with Home Assistant discovery. [`readingqc`](https://github.com/WeatheredScientist/weewx-rtldavis/tree/main/extensions/readingqc) checks readings from other WeeWX drivers; you do not need it with this one. The image now carries the `paho-mqtt` library that an MQTT extension needs.
- **The driver loads on WeeWX 5.0.0 again.** It had not since v2.5.0. This matters only if you run the driver outside the image.

**Not changed:** the radio settings, the wind checks and the rain limits. Driver banner `0.20+ws.16`. The image runs Ubuntu 26.04, Python 3.14 and WeeWX 5.6.

**Assets:** `host-setup.sh` (sha256 TODO), `docker-compose.yml`, `env.example` (save it as `.env.example`; GitHub renames dotfile assets).

**Docker Hub:** `weatheredscientist/weewx-rtldavis:v2.10.0`, multi-arch (amd64 and arm64). The arm64 image is smoke-tested, not yet run against a live radio.

Running v2.9.0? Change the image tag to `v2.10.0` and recreate the container. An existing `weewx.conf` is left alone.
