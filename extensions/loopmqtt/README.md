# weewx-loopmqtt

A WeeWX service that sends your station's live values to your own MQTT broker, and tells Home
Assistant what they are. It works with any WeeWX driver. It does not need the rtldavis driver or
this repository's Docker image.

It is built around two rules:

- A value that is not current is never shown as if it were. If one sensor dies, its entity in Home
  Assistant turns to "unknown" within about 5 minutes, while the others go on.
- Nothing about MQTT can stop or slow WeeWX. If the broker is away for a month, WeeWX does not
  notice, and the values are back soon after the broker is.

## What it has and has not been tested on

- Real WeeWX 5.0.0 to 5.6.0 behind a simulated station, with a real Mosquitto broker that was away
  at the start and again for 40 minutes; `paho-mqtt` 1.6 and 2.x.
- The MQTT code of Home Assistant 2026.10, fed what that WeeWX had sent.
- Nobody has lived with it yet. We run no broker and no Home Assistant ourselves. If something
  looks wrong on yours, please open an issue.

## Install

You need three things:

1. An MQTT broker, such as Mosquitto. In Home Assistant that is the Mosquitto broker app with the
   MQTT integration. Home Assistant has to be 2024.12 or newer.
2. The [loopjson](../loopjson/README.md) extension, 1.2.0 or newer. It writes the file this one
   sends.
3. The Python library `paho-mqtt`, 1.6 or newer, where WeeWX runs. With a pip install of WeeWX,
   use the same virtual environment: `pip install paho-mqtt`. With the Debian package:
   `sudo apt install python3-paho-mqtt`.

Then:

```
weectl extension install https://github.com/WeatheredScientist/weewx-rtldavis/releases/download/loopmqtt-v1.0.0/weewx-loopmqtt-1.0.0.zip
```

Put your broker's address in the `[LoopMQTT]` section of `weewx.conf`, as `host`, and restart
WeeWX. Until `host` is set, the service does nothing. WeeWX 5.0 or newer is needed.

From a checkout of this repository instead: `scripts/build_loopmqtt_zip.sh`, then
`weectl extension install dist/weewx-loopmqtt-1.0.0.zip`.

Uninstalling (`weectl extension uninstall loopmqtt`) removes the file, the service and the whole
`[LoopMQTT]` section. Home Assistant keeps the device, as unavailable, until you delete it there.

## Configuration

```
[LoopMQTT]
    host =                      # your broker; empty: the service does nothing
    port = 1883                 # 8883 is usual with TLS
    username =                  # empty: no sign-in
    password =                  # in quotes if it has a comma or a # in it
    station_id = weewx          # used in topics and entity ids; keep it once set
    name = Weather station      # the device's name in Home Assistant
    interval = 10               # seconds between loop messages; 0 sends every one
    expire_after = 300          # raise it if your station reports less often than every 100 s
    discovery = true            # false: no Home Assistant messages
    [[tls]]
        enable = false
        ca_certs =              # a file; empty: the system's own certificates
```

- Without TLS, your user name, password and readings cross the network in the clear. That is common
  inside a home. Do not do it over the internet.
- With TLS on, the broker's certificate is always checked. There is no setting to skip that.
- Two stations on one broker need two values of `station_id`.
- WeeWX's `location`, latitude and longitude are never sent.

## What it sends

| Topic | Content |
|---|---|
| `weewx/weewx/loop` | the loop file, byte for byte |
| `weewx/weewx/day` | `{"dateTime": 1798308000, "dayRain_in": 0.12}`, after each archive record |
| `weewx/weewx/status` | `online` or `offline` |
| `homeassistant/device/weewx/config` | the description for Home Assistant |

The second `weewx` in each topic is `station_id`. The keys, their units and the rules for a missing
value are in [INTERFACES.md](https://github.com/WeatheredScientist/weewx-rtldavis/blob/dev/docs/INTERFACES.md), section 1. Units are always US; Home
Assistant converts them to yours.

Only `status` is retained. A program that connects later sees the values with the next message. What
could not be sent is dropped and never sent later: your database is the record.

`dayRain_in` is the rain since local midnight, added up from WeeWX's archive. It is at most one
archive record behind.

## In Home Assistant

One device appears, with one entity for each value your station has sent since WeeWX started: the
temperatures, humidities, wind, barometer, rain rate, rain today, solar radiation, UV, cloud base
and the time of the last packet. Extra sensors (`extraTemp1` to `8`, `extraHumid1` to `8`,
`inTemp`, `inHumidity`, `windGust10`) appear if you list them in loopjson's `extra_fields`. Any
other key is in the JSON, but gets no entity.

| What happened | You see |
|---|---|
| One sensor is silent for 5 minutes | that entity is "unknown" |
| The wind is calm | the direction is "unknown": there is none |
| No packets, WeeWX still running | everything is "unavailable" 5 minutes after the last message |
| WeeWX stopped | everything is "unavailable" at once |
| The computer lost power | the same, when the broker notices, after about 90 s |

## The log

One line when it starts, one when the broker is connected, one when the connection is lost and one
when it is back. If a setting cannot be used, one line says which, and the service does nothing.

The design is in [MQTT-OUTPUT-DESIGN.md](https://github.com/WeatheredScientist/weewx-rtldavis/blob/dev/docs/MQTT-OUTPUT-DESIGN.md).

## License

GPL-3.0-or-later, the same as the rest of this repository.
