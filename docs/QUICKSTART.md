# Quick start

Needs image v2.3.0 or newer (DEC-0225/0227/0228).

Get a Davis Vantage weather station into WeeWX with a $35 USB radio instead of the console. Allow
an hour the first time; the console, if you have one, keeps working.

## What you need

- A Davis Vantage Pro2, Pro2 Plus or Vue outdoor sensor suite (the ISS), within radio range.
  The factory setting (transmitter ID 1, DIP switches all off) is what this expects. Nothing on the
  ISS changes.
- An RTL-SDR Blog V3 or V4 dongle and a 915 MHz antenna, vertical, on a 1 to 3 m USB extension away
  from the computer. EU stations use 868 MHz, New Zealand 921 MHz; the antenna has to match. The V3
  is what this project runs. The image's librtlsdr also supports the V4; its first live run here is
  planned for December 2026. The V4L needs image v2.5.0 or newer on amd64, and v2.8.0
  or newer on a Raspberry Pi or other arm64 computer: up to v2.7.0 the arm64 image
  loads an older librtlsdr that does not know the V4L. Test a V4 with `doctor` below, not with the
  host's own `rtl_test`: Debian 12 and Raspberry Pi OS 12 ship a librtlsdr too old for the V4.
- A Linux computer that stays on, with a free USB port: a Raspberry Pi 4 or 5 running the 64-bit
  OS, a mini PC, a home server, or a NAS that runs Docker. amd64 and arm64 both work. Windows and
  macOS do not: USB through a virtual machine adds timing jitter the radio cannot follow.

## Where to type the commands

Every command on this page runs on the computer the dongle is plugged into, not on the laptop you
may be reading this on. Either:

- use its own keyboard and screen, and open a terminal, or
- log in to it from another computer. Open a terminal there (Terminal on a Mac, PowerShell on
  Windows) and run `ssh`, with your own user name and that computer's name or address:

  ```bash
  ssh yourname@raspberrypi.local
  ```

The start of the line shows where you are: `yourname@raspberrypi` means you are on the Pi. Check it
before you paste a command. Run the commands one at a time, and wait for each to finish.

## 1. Prepare the computer

Plug in the dongle. Then download the setup script from the release page. It prints nothing when it
works:

```bash
curl -fsSLO https://github.com/WeatheredScientist/weewx-rtldavis/releases/download/v2.10.0/host-setup.sh
```

Read it before you run it. Space scrolls down, and **`q` closes it**:

```bash
less host-setup.sh
```

Run it. It may ask for your password, which does not show as you type:

```bash
bash host-setup.sh
```

It checks that the dongle is plugged in, stops the kernel's TV driver from claiming it, lets your
user open it, installs Docker if you do not have it (it asks first), and creates the `weewx/`
folder with a `docker-compose.yml` and a `.env` file inside. It is finished when it prints a line
starting with `Done`. Debian, Ubuntu and Raspberry Pi OS are supported; on anything else do the two
manual steps in [docs/DEPLOY.md](DEPLOY.md#host-preparation).

Now restart the computer, even if the script only asked you to unplug the dongle. The restart makes
the TV driver let go of the dongle, and lets your user run Docker:

```bash
sudo reboot
```

If you were logged in with `ssh`, that disconnects you. Wait two minutes and log in again.

## 2. Tell it where you are

Open the settings file in a text editor:

```bash
nano weewx/.env
```

The script has already filled in `TZ`, your time zone. Use the arrow keys to reach the four
`WEEWX_` lines below. **Delete the `#` at the start of each one**, because a line that starts with
`#` is ignored, and put in your own values:

```
TZ=America/New_York
WEEWX_LOCATION="My Back Yard"
WEEWX_LATITUDE=40.7
WEEWX_LONGITUDE=-74.0
WEEWX_ALTITUDE=120,foot
```

Longitude is negative in the Americas. Leave the `#` on `WEEWX_DRIVER=simulator`, or you get made-up
weather. To save and close, press Ctrl+O, Enter, then Ctrl+X.

Outside the US, also set `RTLDAVIS_BAND=EU` (or `NZ`) and `RTLDAVIS_RAIN_BUCKET=1` for a 0.2 mm
bucket. If you moved the ISS off transmitter ID 1, set `RTLDAVIS_ISS_CHANNEL` to its ID. Each of
these lines needs its `#` deleted too. All of them are read once, on the first start, and written
into `weewx-data/weewx.conf`; edit that file for anything later.

**A Vantage Vue?** Set `RTLDAVIS_ANEMOMETER=vue`. Without it the driver treats the Vue's wind as a Vantage
Pro's, which adds about 1 mph to speed above 6 mph and shifts direction by up to 7 degrees. The Vue values
follow Davis's documentation and other decoders; they have not been checked against a Vue console. On an
existing install, set `anemometer_type = vue` in `[Rtldavis]` and restart.

## 3. Start it

```bash
cd weewx && docker compose up -d
```

The first time, this downloads the image, which can take a few minutes. It is done when it says
`Started` and you can type again.

The first start copies a complete `weewx.conf` into `weewx-data/` and applies your `.env`. Every
start after that uses the file as it is.

## 4. Check it

```bash
tail -f logs/weewx.log
```

This shows new lines as they arrive. Ctrl+C stops watching; the station keeps running. If it says
there is no such file, wait 30 seconds and try again.

You should see the driver line, `driver version is 0.20+ws.16 (fork of 0.20, patched by
WeatheredScientist -- not stock upstream)`, then `rtldavis: US band, ISS channel 1 …`, and within
about ten minutes the first `Added record` line: WeeWX saved its first archive record from real
readings. WeeWX does not log each reading. `docker compose logs` carries only the startup lines,
warnings and errors, so a short, quiet `docker compose logs` is normal. `docker compose ps` shows
`healthy` while WeeWX keeps writing its log and `unhealthy` after ten quiet minutes; nothing
restarts on it.

That is the install. WeeWX records to `weewx-data/archive/weewx.sdb` every five minutes.

## No hardware yet?

Set `WEEWX_DRIVER=simulator` in `.env` before the first start: made-up weather, so you can wire up
uploads or a dashboard now. With no USB device at all, also comment out the `devices:` lines in
`docker-compose.yml`. When the radio arrives, run `docker compose down`, remove the line, put back any
`devices:` lines you commented out, delete `weewx-data/weewx.conf` and `weewx-data/archive/weewx.sdb`
(the made-up records), and start again.

## Something wrong?

| You see | Do |
|---|---|
| `not a device node` and the container restarts | The container sees no RTL2832U. Plug the dongle in; with `docker run`, pass `--device /dev/bus/usb`; a VM needs a USB controller with the dongle attached |
| `logs/weewx.log` does not exist | WeeWX stopped before it could write it. `docker compose logs --tail 30` says why: a `seed: ERROR` line names a value in `.env` to fix, and `not writable` means `PUID`/`PGID` do not own `weewx-data/`. Then `docker compose up -d` again |
| `usb_claim_interface error -6` or `Device or resource busy` | The kernel TV driver has the dongle. Restart the computer. If it comes back, re-run the setup script and restart again. If `doctor` says another program holds it, stop that program |
| `permission denied` from `docker` | Your user is not in the `docker` group yet. Restart the computer, or log out and back in |
| `Permission denied` opening the dongle | The udev rule did not apply. Re-run the setup script, unplug and re-plug; check `PUID`/`PGID` in `.env` match `id -u` and `id -g` |
| Driver line appears, no `LOOP` after ten minutes (that is, no `Added record` line in `weewx.log`) | Radio, not software. Check the USB cable and re-plug; antenna vertical and away from the computer; band and channel match the ISS; try `-gain 0` (auto) in `[Rtldavis]` |
| `weewx.conf` not found | Rare now: the first start writes it, and `doctor` says `not seeded yet` until then |
| The container restarts every few minutes, and the log says the decoder exited several times in a row | The dongle is missing or cannot be opened; check the cable and `doctor`. After three decoder exits in a row with no packet, the container exits so it can come back with fresh USB device nodes. Needs v2.5.0 or newer. `RTLDAVIS_EXIT_AFTER` in `.env` changes the count; `0` turns it off |
| `more than one dongle`, or `dongle: ... matches the serial of 2 dongles` | Two RTL-SDRs are plugged in and the station cannot tell which is its own. See "More than one dongle" below |
| A V4 found as `R828D` with poor or no reception on the host's `rtl_test` | The host's librtlsdr predates the V4 (Debian 12, Pi OS 12). The container's does not: check with `doctor` |

Stop the station first (`docker compose stop`; one program can hold the dongle), then run:

```bash
docker compose run --rm weewx-rtldavis doctor
```

It lists every RTL-SDR it sees (USB port, maker, product, serial, and whether it is a Blog V4).
Then it checks the one the station uses: the kernel driver, permissions and the radio. It prints
band, channel and gain from `weewx.conf`, and on a failure names the row above that applies.

### More than one dongle

Needs v2.5.0 or newer. Say you plug in a second RTL-SDR, such as an ADS-B stick or a V4
next to a V3. Tell the station which one is its own. Otherwise it opens whichever dongle the USB
library lists first, and that can change at a reboot. Run `doctor`, copy the serial of the
station's dongle from its list, and put it in `.env`:

```
RTLSDR_DEVICE=<that serial>
```

On every start the decoder opens that dongle and logs `dongle: using …` with its serial. The bias
tee (`BIAS_TEE`) acts on the same dongle.

RTL-SDR dongles often leave the factory with the same serial, so two of them cannot be told apart.
`doctor` says so when that happens, and the station refuses to guess. Give one of them its own
serial:

1. Stop the station.
2. Plug in only that dongle.
3. Run this inside the container. On any other computer with a recent `rtl-sdr` installed, the
   part from `rtl_eeprom` on does the same.

   ```bash
   docker compose run --rm weewx-rtldavis rtl_eeprom -d 0 -s WX2
   ```

4. It prints the dongle's current settings and asks before writing. Check that it shows the dongle
   you meant, then answer `y`.
5. Unplug the dongle and plug it back in.

Put a letter in the serial: the `rtl_*` tools read a serial made only of digits as a position in
the list. On a Blog V4, change only the serial. Never pass `-m`, `-p` or `-g`: the V4 is recognized
by its maker and product strings.

## What next

- Uploads: nothing posts anywhere until you configure it. Weather Underground, CWOP, PWSweather,
  AWEKAS, WOW and WOW-BE each have a section under `[StdRESTful]` in `weewx-data/weewx.conf` with
  `enable = false`: register with the site, set `enable = true`, fill in its values, then
  `docker compose restart`. InfluxDB's `[[Influx]]` stays idle while `org`, `bucket` or `token` is
  `replace_me`; fill in all three and `server_url`. Windy, OpenWeatherMap and WeatherCloud are in
  the image but not in the starter: add `user.windy.Windy`, `user.owm.OWM` or
  `user.wcloud.WeatherCloud` to `restful_services` and copy its section from
  [weewx.conf.example](../weewx.conf.example).
- A dashboard: the live JSON feed is written to `weewx-data/feed/` from the first start, and with
  the InfluxDB uploader it is the data contract, described in [docs/INTERFACES.md](INTERFACES.md).
  This needs v2.5.0 or newer: v2.4.0's starter has no feed (#597), so a v2.4.0 install
  writes no `weewx-data/feed/` until you update. The feed also runs on any WeeWX without this
  image: see [extensions/loopjson](../extensions/loopjson/README.md).
  To stop the feed, remove `user.loop_json_writer.LoopJsonWriter` from `process_services`.
- Davis WeatherLink barometer (needs a WeatherLink v2 API key): add
  `user.pressure_service.DavisPressureFetcher` to `process_services` just before the loop writer,
  and copy the `[DavisPressure]` section from [weewx.conf.example](../weewx.conf.example).
- Run it as a system service with a dedicated user, or on a Synology: [docs/DEPLOY.md](DEPLOY.md).
- Update: change the tag in `docker-compose.yml`, then `docker compose pull && docker compose up -d`.
  Tags follow SemVer against the data you read from the image; a patch or minor never breaks a
  consumer.

## Not a Davis owner?

Four pieces of this repository work with any WeeWX driver and need no Docker: the live JSON feed
([extensions/loopjson](../extensions/loopjson/README.md)), the InfluxDB 2 uploader
([extensions/influx](../extensions/influx/README.md)), the bad-reading checks
([extensions/readingqc](../extensions/readingqc/README.md)) and the MQTT output for Home Assistant
([extensions/loopmqtt](../extensions/loopmqtt/README.md)). Install any of them with
`weectl extension install <release zip URL>`. For non-Davis radio stations (Acurite, Ecowitt,
LaCrosse and most 433 MHz brands) use `weewx-sdr` with `rtl_433`; this image only decodes Davis.
