# Release notes, v2.10.0: DRAFT

Delete this file once the text is in the GitHub release. `TODO` marks what only release day can fill.

## Release text

**A restart keeps its records and its rain, the log says why a packet was missed, and a stop ends the container at once.**

**Why 2.10.0:** a minor release. A restart now fills in minutes it used to lose, and there is one new setting, `frame_log`. Nothing in an existing `weewx.conf` needs an edit.

**Changes for existing installs**
- **A restart no longer loses the minutes around it** (DEC-0276, DEC-0277). Until now WeeWX dropped its unfinished record, the decoder waited up to two and a half minutes for the station to come round, and rain that fell in between was never counted. Now:
  - The driver keeps the last 10 to 20 minutes of radio packets in a small file, `rtldavis-frames.log`, beside your database (about 30 KB). After a restart it gives WeeWX the packets it had not yet recorded.
  - The decoder starts on the channel the station will use next, instead of waiting for it.
  - Rain that fell while WeeWX was down is counted, if the gap was under an hour.
  - Minutes when nothing was listening stay empty. For a moment after a restart, the live file `loop-data.txt` runs again through the last minute or so and ends on the newest packet. A program that expects its `dateTime` never to go back should ignore the older ones.
  - To switch it off, set `frame_log =` (empty) in `[Rtldavis]`.
  - Tested with real WeeWX 5.0.0 and 5.6.0, stopped hard 18 times in 51 minutes: no record missing or doubled. TODO: what the first restarts on our own station showed.
- **A stop signal stops the container** (DEC-0276). `docker compose stop` used to wait 10 seconds and then kill WeeWX, because WeeWX ignored the signal and started again. It now ends within 5 seconds, because [`tini`](https://github.com/krallin/tini), a very small init program, is process 1. If you replace the image's entrypoint with `/entrypoint.sh`, change it to `/usr/bin/tini -s -- /entrypoint.sh` or remove the override.
- **The log says why a packet was missed** (DEC-0267, DEC-0269). Each miss gets one line, `Missed a packet:`, with a cause: nothing heard, weak, overlap (something else was on the channel), garbled, another device only, samples lost, or not measured. When reception stops for minutes, the log says whether the dongle still delivers samples. The idea is jbonzey's, from [weewx-rxprobe](https://github.com/jbonzey/weewx-rxprobe).
- **One cause of a 3 to 4 minute gap is gone** (DEC-0268). A noise packet right after a real one could put the decoder on the wrong schedule. It is now dropped.
- **InfluxDB:** archive records wait while InfluxDB is down, instead of being dropped after three tries (#727). A packet with nothing to upload is skipped. `influx.py` reports `0.20+ws.5`.
- **Live file:** a stop that arrived while the file was being written was ignored. Fixed; the writer reports `1.2.1`.
- **The image now has the `paho-mqtt` library,** which the new [loopmqtt](https://github.com/WeatheredScientist/weewx-rtldavis/blob/main/extensions/loopmqtt/README.md) extension needs. Nothing in the image uses it unless you install that extension.
- **Without Docker:** the driver loads on WeeWX 5.0.0 again. It had not since v2.5.0. The new decoder features need the patched decoder; with a stock one the driver works as before.

**Not changed:** the radio settings, the checks on wind, rain and the other readings, and the loop file's contract (1.2). Driver banner `0.20+ws.16`. Ubuntu 26.04, Python 3.14 and WeeWX 5.6.0, as before.

**Assets:** `host-setup.sh` (sha256 TODO), `docker-compose.yml`, `env.example` (save it as `.env.example`; GitHub renames dotfile assets).

**Docker Hub:** `weatheredscientist/weewx-rtldavis:v2.10.0`, multi-arch (amd64 and arm64). The arm64 image is smoke-tested, not yet run against a live radio.

Running v2.9.0? Change the image tag to `v2.10.0` and recreate the container. The first restart into v2.10.0 still loses a record or two, because the old version kept no file. An existing `weewx.conf` is left alone.

## Release day (maintainer; not part of the release text)

**Which layer each change is in, on the maintainer's station**

| Change | Layer that wins | Goes live by |
|---|---|---|
| Decoder patches 7 and 8, the driver (`ws.16`), `tini`, `paho-mqtt` | the image | build, tag, restart |
| `influx.py` `ws.5` (DEC-0271 and the empty point) | the mounted file | `marvinctl pull` (part of the release script), then the same restart |
| `loop_json_writer.py` 1.2.1 | the mounted file | the same |
| `weewx_monitor.py`, message text only | the host daemon | the same pull, then its own `restart weewx-monitor.service` |
| `frame_log` | code default, on | nothing: no config edit. The archive directory is mounted and writable |
| `readingqc`, `loopmqtt` | not in the image, not in prod | nothing |

**Order.** Each step waits for the owner's yes.
1. DEC-0264's readout is done and the owner has the result. Packet logging stays on.
2. `bash ops/restart_release.sh v2.10.0 --check`, then `--go`. It checks the deploy hold first, and that both mounted files start in the new version. One or two records are lost, as in every restart so far: v2.9.0 left no frame file.
3. `marvinctl --tenant weewx restart weewx-monitor.service`; check for `Remedy armed:`.
4. At least 20 minutes later, with `rtldavis-frames.log` in the archive directory growing: `bash ops/packet_logging.sh off` (the owner's touch). This is the first of the three restarts that judge DEC-0276. Fill the TODO above from it.
5. Promotion to `main`, `prod-baseline-YYYYMMDD`, tag `v2.10.0`, the GitHub release, Docker Hub's `-amd64` push and the joined tag (`docs/CONVENTIONS.md`), the extension tags `influx-v0.20+ws.5` and `loopjson-v1.2.1`. `:latest` last.

**What has never run on the real stick**
- the resume over a real restart, and its timing error;
- the replay with prod's own services and mounts;
- a stop with a real decoder. Prod keeps `docker kill` (DEC-0008), so this release does not test it;
- the CPU cost of patch 7.

**Bars, fixed before the release**
- `docs/RESTART-REFILL-DESIGN.md` §6 and §10, over the first three ordinary restarts **after** the deploy: first packet within 10 s of the decoder's start, no record missing, no rain that the counter did not show.
- `docs/MISS-CAUSE-DESIGN.md` §6, after one week: 90% of misses named other than "garbled", decoder CPU up by less than 10%, so under 1.80% of one core (v2.9.0 used 1.63%). What channels 38 and 40 mean is fixed there too.

**Rollback**
- **Records missing or doubled, or false rain after a restart:** set `frame_log =` (empty) in the live `[Rtldavis]` and restart. The rest of the release stays.
- **Anything else in the image:** `marvinctl --tenant weewx tag weatheredscientist/weewx-rtldavis:v2.9.0-prod-pre-v2.10.0 weatheredscientist/weewx-rtldavis:marvin-live`, then `restart weewx.service`.
- **The mounted files do not go back with the image.** Both work with the v2.9.0 driver. If one of them is at fault, the owner runs `git -C /srv/docker/weewx checkout 72425a4 -- influx.py loop_json_writer.py`, then restarts.
- Going forward again after a rollback is safe at any time since DEC-0278.
