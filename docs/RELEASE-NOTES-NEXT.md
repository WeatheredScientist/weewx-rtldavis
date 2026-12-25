# Release notes, v2.9.0: DRAFT

Delete this file once the text is in the GitHub release. `TODO` marks what only release day can fill.

## Release text

**A damaged wind reading is dropped when the station itself contradicts it, reception survives a change of the computer's clock, and each missed packet is counted in the right record.**

**Why 2.9.0:** a minor release. The wind in a live packet can now be empty for a short time while a sharp rise is checked. Nothing in an existing `weewx.conf` needs an edit.

**Changes for existing installs**
- **A sharp rise in wind is checked against the station's own strongest gust** (#584, DEC-0259). The station keeps its strongest wind of about the last ten minutes and sends it separately. A reading of 8 mph or more that is far above the one before it now waits for that report, usually under a minute and about two minutes at most. If the station's own gust is lower, the reading was damaged on the way and is dropped. Otherwise it is published. While it waits, live displays keep showing the last wind. A gust confirmed after its record has closed counts in the next record.
  - Tested on our own saved packets, with real wind up to 26 mph: no real gust was dropped. We have not tested stronger wind.
  - A false gust that the station itself measured is still published. If it stands alone, the log says so (`lone spike`).
- **Reception survives a change of the computer's clock** (DEC-0265). The decoder drops packets that arrive off the station's schedule, and it kept that schedule on the computer's clock. When our own computer's clock was moved by up to 0.9 seconds, the decoder dropped 51 good packets in a row. It now keeps its own time, and it follows the station when two packets in a row agree on a new schedule. Replaying that day's times through the new rule loses 1 packet, not 51. This has not yet been seen working on a live radio. The idea of following two packets that agree is jbonzey's, from the [Python port](https://github.com/weewx-packages/weewx-rtldavis/issues/21).
- **`rxCheckPercent` counts a missed packet in the record it belongs to** (DEC-0264). A miss in the first 15 seconds or so of a record was counted in the record before it. The totals were always right. Also first reported by jbonzey, for the [Python port](https://github.com/weewx-packages/weewx-rtldavis/issues/23).
- **InfluxDB, with `binding = loop`:** two live packets in the same second no longer overwrite each other. Archive points are unchanged. `influx.py` reports `0.20+ws.4`.

**Not changed:** the radio settings, the rain handling, the loop file's contract (1.2) and the 10-minute gust check from v2.8.0. Driver banner `0.20+ws.15`.

**Assets:** `host-setup.sh` (sha256 TODO), `docker-compose.yml`, `env.example` (save it as `.env.example`; GitHub renames dotfile assets).

**Docker Hub:** `weatheredscientist/weewx-rtldavis:v2.9.0`, multi-arch (amd64 and arm64). The arm64 image is smoke-tested, not yet run against a live radio.

Running v2.8.0? Change the image tag to `v2.9.0` and recreate the container. An existing `weewx.conf` is left alone.
