# Release notes, v2.8.0: DRAFT

Delete this file once the text is in the GitHub release. `TODO` marks what only release day can fill.

## Release text

**A false wind gust from the station is dropped, a dead dongle is noticed at once, and a Raspberry Pi gets the right radio library.**

**Why 2.8.0:** a minor release. `windGust10` can now be null where it used to carry a value; nothing needs an edit to an install the image created.

**Changes for existing installs**
- **`windGust10` is null when the wind received over the last 11 minutes cannot support it** (#584, DEC-0245, DEC-0257). A station can take one bad reading and repeat it as its 10-minute gust: a user saw 58 and then 117 mph held through ten minutes of calm. A gust is dropped only when it beats the strongest wind received by more than 10 mph or half the gust, whichever is larger, and any gap in reception lets it pass. Replayed on ten days of our own data, 0 of 9,689 judged gusts were dropped. We have no real gusts above 26 mph to test against. `qc_wind_gust_10_margin` in `[Rtldavis]` changes the 10 mph.
- **A dongle that stops sending is noticed in seconds, not after 150** (DEC-0258). The log now says `the dongle's sample stream ended (USB, not RF)`. If the dongle is really gone, the container restarts itself about 3.5 minutes sooner (computed, not measured on a radio).
- **Raspberry Pi and other arm64 computers:** the image now loads the librtlsdr 2.0.3 it was built with. Up to v2.7.0 it loaded Ubuntu's 2.0.2, which does not know the RTL-SDR Blog V4L. The arm64 image is smoke-tested, not yet run against a live radio.

**New installs:** `host-setup.sh` installs this release. The copies attached to v2.5.0, v2.6.0 and v2.7.0 installed v2.4.0; if you used one, change the image tag in `docker-compose.yml` to `v2.8.0`, then run `docker compose up -d`.

**Not changed:** the radio settings, the data contract (1.2) and the rain handling. Driver banner `0.20+ws.14`.

**Assets:** `host-setup.sh` (sha256 TODO), `docker-compose.yml`, `env.example` (save it as `.env.example`; GitHub renames dotfile assets).

**Docker Hub:** `weatheredscientist/weewx-rtldavis:v2.8.0`, multi-arch (amd64 and arm64).

Running v2.7.0? An existing `weewx.conf` is left alone; nothing to edit.
