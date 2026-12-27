# Design: MQTT output with Home Assistant discovery

**Status:** Accepted (owner, 2026-12-26) as DEC-0274 (S250, Opus 5.6). Built in S251 (DEC-0275): what the tests found is in §11.
**Plan:** `docs/ROADMAP.md`, the S239 plan, row 12 (DEC-0262).

**Recommendation:** build a small fourth extension, `loopmqtt`. It publishes the loop file to an MQTT broker and tells Home Assistant
what the values are. It is not installed in our image or in prod. The image gains one library, `paho-mqtt`, so that a user can add it.

**How sure this is:** everything said here about other projects, Home Assistant and WeeWX was read in their source on 2026-12-26. None of it was
run at the time. §11 says what has been run since. The other two extensions still have not.

## 1. Two extensions already do this. Why a third?

| | [weewx-home-assistant](https://github.com/felddy/weewx-home-assistant) 1.3.5 (MIT) | [MQTTPublish](https://github.com/weewx-mqtt/publish) 1.3.0 (GPL-3.0) | `loopmqtt` |
|---|---|---|---|
| Last change | 2026-12-24 | 2026-12-25; 2.0 is a release candidate | - |
| **A sensor dies** | Home Assistant shows its last value with no time limit | The same with the default JSON topic. Avoidable: one topic per value, plus `expire_after` | "unknown" within 5 minutes |
| **The broker is down** | skips the packets, logs a warning for each one | **WeeWX stops** after about two minutes, by default. The 2.0 candidate keeps reconnecting | nothing happens to WeeWX |
| Day's rain total | only if the driver sends `dayRain` | through its aggregates plugin | yes, from the database |
| Our driver's radio diagnostics, stored under names like `heatingTemp` | shown as "Heating Temperature" | shown, unless fields are listed | never shown |
| Install | `pip`, needs `pydantic`; a user and password are required | `weectl`; its Home Assistant part is marked beta | `weectl` |

The two bold rows are the reason. Our contract says a missing value means "no current value" (`docs/INTERFACES.md` §0), and an optional output must
not be able to stop the station.

- **The dead sensor:** Home Assistant restarts a value's expiry on *any* message to its topic, before it looks for the value (`mqtt/sensor.py`,
  `_update_state`). With all values in one JSON message, one live sensor keeps every dead one looking alive. MQTTPublish's template
  also puts the old value back (`default(this.state)`).
- **The stop:** when MQTTPublish's thread has died three times it raises `weewx.StopNow` in WeeWX's packet loop. `weewxd` calls that
  unrecoverable and exits. A service manager starts it again, and here each restart costs two to six records.

**The runner-up is no code at all:** a tested settings page for MQTTPublish. By its source it can be made to behave: one topic per value,
`expire_after`, no unit labels in names, a field list, and very high retry limits. It loses because leaving out the retry setting can stop the user's
station, its Home Assistant part is beta, and 2.0 changes its settings.

**Against building:** nobody has asked us for MQTT, and neither we nor our siblings run a broker or Home Assistant. It would be tested by machine, not lived with.

## 2. What it does

```
loop packet -> loop file (loopjson, as today) -> loopmqtt -> broker -> Home Assistant, Node-RED, anything
```

After each packet it reads the loop file and, if the file is new, sends it. It reads the file rather than the packet because the file already
has the rules we want: US units, strict JSON, a value left out once it is older than 5 minutes. `loopjson` 1.2.0 or newer must be installed, and does not change.

| Topic | Content | Kept by the broker? |
|---|---|---|
| `weewx/<id>/loop` | the loop file, byte for byte | no |
| `weewx/<id>/day` | `{"dateTime": ..., "dayRain_in": ...}`, after each archive record | no |
| `weewx/<id>/status` | `online` or `offline`; the broker itself sends `offline` if we vanish | yes |
| `homeassistant/device/<id>/config` | the discovery message | no |

- **At most one loop message every 10 s** (`interval`; 0 sends every file). Wind changes in every packet, and Home Assistant stores each change:
  about 34,000 rows a day at 2.5 s, 8,600 at 10 s. The station's own gust, `windGust10`, still arrives if the loop file has it.
- **Nothing old is ever replayed.** Values are not kept by the broker, and what could not be sent is dropped. The database is the record.
- A loop file of a contract version we do not know (2.x) is not sent, and logged once.

## 3. The day's rain

Stock WeeWX puts no day total in loop packets, and rain per packet cannot go through a file that is overwritten (DEC-0220). So `loopmqtt` adds up today's rain from
the archive at start and after each new record. It is at most one record late, and always agrees with the database. It resets at local midnight, by WeeWX's own
rule that the 00:00 record belongs to the day before.

## 4. What Home Assistant shows

One device, with one entity for each value the station has sent since WeeWX started. A station without a solar sensor gets no solar entity.

| Key | Type | Unit |
|---|---|---|
| `outTemp_F`, `dewpoint_F`, `heatindex_F`, `windchill_F`, `inTemp_F`, `extraTemp1_F` to `8` | `temperature` | °F |
| `outHumidity`, `inHumidity`, `extraHumid1` to `8` | `humidity` | % |
| `windSpeed_mph`, `windGust_mph`, `windGust10_mph` | `wind_speed` | mph |
| `windDir` | `wind_direction`, `measurement_angle` | ° |
| `barometer_inHg` | `atmospheric_pressure` | inHg |
| `rainRate_inch_per_hour` | `precipitation_intensity` | in/h |
| `dayRain_in` | `precipitation`, `total_increasing` | in |
| `radiation_Wpm2` | `irradiance` | W/m² |
| `UV` | none exists; a plain number | - |
| `cloudbase_foot` | `distance` | ft |
| `dateTime` | `timestamp`, a diagnostic: "Last packet" | - |

Home Assistant converts to the user's own units. Any other key is still in the JSON, but gets no entity.

**When something is wrong:**

| What happened | Home Assistant shows |
|---|---|
| One sensor is silent for 5 minutes | that entity "unknown" (`default(none)` in its template) |
| Wind is calm | direction "unknown", as the contract asks of a reader |
| No packets at all, WeeWX still running | everything "unavailable" after another 5 minutes (`expire_after`) |
| WeeWX stops or loses power | everything "unavailable" at once, or when the broker notices, about 90 s |
| Home Assistant restarts | it announces itself, we send discovery and the current values again |

`dayRain_in` expires after three archive intervals, and never under 15 minutes.

## 5. It must never harm WeeWX

- The network belongs to `paho-mqtt`'s own thread, which reconnects for ever, waiting from 1 s up to 2 minutes. The packet loop never waits for it.
- Every fault in our own code is caught and logged once until it clears. WeeWX's own stop signal is passed on, the fault S247 found in the loop writer.
- No `paho-mqtt`, no broker address, a bad setting: one log line, and the service does nothing.
- It logs when the connection is lost and when it is back, not once per packet.
- It runs among the uploaders (`restful_services`), after the database has the record. A wrong place in the list costs one packet of delay, no more.

## 6. Settings

```ini
[LoopMQTT]
    host =                      # empty: the service does nothing
    port = 1883
    username =                  # empty: no sign-in
    password =
    station_id = weewx          # used in topics and entity ids; keep it once set
    name = Weather station      # the device's name in Home Assistant
    interval = 10               # seconds between loop messages; 0 sends every one
    expire_after = 300          # raise it if the station reports less often than every 100 s
    discovery = true
    [[tls]]
        enable = false          # certificates are always checked when on
        ca_certs =              # empty: the system's own
```

The loop file's path is taken from `[LoopJsonWriter]`.

**Private data:** the device name comes from this section, never from WeeWX's `location`, which can be a street address. No coordinates are sent. The password is never logged.
Without TLS it crosses the network in the clear, and the README says so. The broker is the user's own; no paid service is involved (OPS-DEC-0254).

## 7. How it ships

- `extensions/loopmqtt/`: `loop_mqtt.py`, `install.py`, README, build script and workflow, in the pattern of `readingqc`. Tag `loopmqtt-v1.0.0`. Publishing is a separate yes.
- **Image:** `paho-mqtt` goes into `requirements.txt` for the next release (77 KB, no required dependencies). An extension installed into the data folder already loads
  (DEC-0244), so that library is all an image user lacks. It also serves the other two extensions. Prod gets an unused library.
- **`paho-mqtt` 1.6 and 2.x both work.** I believe older Debian packages are 1.6 (not checked); the build session confirms it.
- **The contract stays 1.2.** `docs/INTERFACES.md` §1 gains a paragraph: the same JSON may also arrive by MQTT.

## 8. What it does not do

- Send archive history or fill gaps. InfluxDB and SQLite do that.
- Receive anything but Home Assistant's "I am back" message. No commands.
- Report battery or reception. They are not in the loop file. A later version could add them.
- Serve our dashboard, which reads the file through its proxy.

## 9. Tests for the build session

1. **The rules alone,** without WeeWX or a broker: each row of §4, midnight, a stale file, a foreign contract version, both `paho-mqtt` versions.
2. **Real WeeWX 5.0.0 and 5.6.0** behind the simulated board, with a real Mosquitto: the broker is down at start, then gone for 40 minutes.
   WeeWX never stops, all 74 records reach the database, and messages resume.
3. **The real Home Assistant MQTT code,** fed what test 2 sent: every row of both tables in §4.
4. **The other two extensions through the same test,** to confirm or correct §1. No public statement about them before that.
5. **Every loop message** passes `contract/check_contract.py`.
6. Install, reinstall and uninstall, before and after `loopjson`; no password in any log.

**Not released if test 2 or 3 fails.** The README will say "tested against Home Assistant version X", not "in use".

**After test 4, with the owner's go for each post:** tell both authors what we found.

## 10. Considered and rejected

- **One topic per value:** `expire_after` would then work alone, but it means about 13 messages for one, values that no longer belong together, and a second format beside the contract.
- **Publish the packet, not the file:** the age limit, unit and number rules would have to be written a second time.
- **A separate program beside WeeWX:** the safest for WeeWX, but one more thing to install and watch. Reading the file keeps this open.
- **Let the broker keep the values:** Home Assistant would show an old value as new after a restart.
- **Put it in our image, switched off:** nobody has asked, and DEC-0272 kept `readingqc` out for the same reason.

## 11. Results (S251, 2026-12-26)

| Test of §9 | Result |
|---|---|
| 1. The rules alone | 97 tests pass, each on both `paho-mqtt` interfaces where that matters. 30 deliberate faults put into the code one at a time: all are caught, 5 of them only after the tests were sharpened |
| 2. Real WeeWX, real Mosquitto 2.0.22 | Passes on WeeWX 5.0.0 with `paho-mqtt` 1.6.1 and on 5.6.0 with 2.2.0. The broker was down at start and then gone for 40 minutes: 74 of 74 records in the database, WeeWX never stopped, messages resumed |
| 3. Home Assistant's own MQTT code | Passes on 2026.10.4, fed what test 2 recorded: units, types, "unknown", "unavailable" and the return after a restart |
| 4. The other two extensions | **Not run.** §1 still says only what their source says |
| 5. The contract | Every loop message passes `contract/check_contract.py` |
| 6. Install, reinstall, uninstall | Passes on 5.0.0 and 5.6.0, before and after `loopjson`. No password in any log |

The WeeWX versions in between, and `paho-mqtt` 2.0.0, run in CI (`.github/workflows/loopmqtt.yml`).

**Home Assistant 2026.12 was not run:** the library that tests it outside its own repository has no release for it yet. Its MQTT sensor code
differs from 2026.10's only in which entity categories it accepts.

**What the tests found, all fixed:**

- `paho-mqtt` 1.6 cannot set up TLS itself on a current Python: it asks for a constant that is gone. `loopmqtt` makes the TLS settings and hands them over.
- Python 3.13 and newer refuse many home-made certificates on a point of form. That one check is off. Who signed the certificate, its
  host name and its dates are still checked, and a wrong authority or name is refused.
- A station with an empty database made the day's rain fail at start.
- Home Assistant hears nothing on a topic until it has set the entity up, so the first day's rain was lost until the next record. It is now
  repeated with the next two loop messages.
