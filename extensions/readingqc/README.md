# weewx-readingqc

A WeeWX service that refuses single weather readings that cannot be right: a temperature that
jumps 23 °F for one packet, a 116 mph gust between two calm readings, 0.8 in of rain in ten
seconds. It works with any WeeWX driver. It does not need the rtldavis driver or this
repository's Docker image.

WeeWX's own check, `StdQC`, knows a lowest and a highest value per field. A false reading inside
that range goes through, into the live data, the archive and every upload. This service adds a
step check, a rain check that grows with time, and limits for three fields `StdQC` has no line
for.

## What it has and has not been tested on

- Every rule is tested alone, and in real WeeWX 5.0.0 to 5.6.0 behind a simulated Heltec board
  running Universal Weather Node, with false readings added.
- The limits are measured on one station: a Davis Vantage Pro2 Plus, seven months of archive and
  11 days of single readings. On those days it refused no real reading.
- No other station has been tried. If it refuses real weather on yours, raise that limit and
  please open an issue with the log line.

## Install

```
weectl extension install https://github.com/WeatheredScientist/weewx-rtldavis/releases/download/readingqc-v1.0.0/weewx-readingqc-1.0.0.zip
```

Then restart WeeWX. It needs WeeWX 5.0 or later. Installing turns it on.

From a checkout of this repository instead: `scripts/build_readingqc_zip.sh`, then
`weectl extension install dist/weewx-readingqc-1.0.0.zip`.

The installer does three things:

- Copies `reading_qc.py` into WeeWX's `user` directory.
- Writes a `[ReadingQC]` section into `weewx.conf`.
- Puts `user.reading_qc.ReadingQC` into `process_services`, right after `weewx.engine.StdQC`.

The place matters. It has to run after `StdConvert`, `StdCalibrate` and `StdQC`, and before
`StdWXCalculate` and anything that writes live data, such as
[loopjson](../loopjson/README.md). WeeWX itself adds an extension's service at the end of the
list, which is too late, so the installer moves it. At every start the service checks its place
and logs an ERROR if it is wrong. Installing the extension again repairs the order.

Uninstalling (`weectl extension uninstall readingqc`) removes the file, the service and the
whole `[ReadingQC]` section. Your `[StdQC]` section is not touched.

## What it checks

### Step

A reading is compared with the last accepted one. If it is further away than the limit, it is
refused and remembered. The next reading decides:

- Back near the accepted value: the refused one was false. The good reading passes at once.
- Near the refused value: the change is real, and readings pass from here on.
- Near neither: refused too, and it becomes the one remembered.

After 300 s with nothing accepted, the next reading is taken as it is, so the check cannot lock
up. A packet without the field changes nothing.

For every field but wind, the same number again does not confirm a refused reading until 120 s
have passed. Some stations send their last temperature again in every packet until a new one
arrives, and that repeat would confirm a false reading. So a real, lasting jump shows after one
new reading, or after 2 minutes if the new reading is exactly the same number. Wind is new in
every packet: a real jump in wind costs one reading.

### Limits

A lowest and highest value for `windGust`, `UV` and `radiation`, which the stock `[StdQC]` has
no line for. Both sections apply, so the narrower limit wins.

### Rain

A packet may hold at most the allowance plus the rate times the seconds since the last packet
with a rain value (300 s if there was none). With the shipped numbers that is 11.7 mm for one
minute and 38 mm for five. Refused rain is lost from the total: WeeWX packets carry the rain
since the last packet, so there is no counter to recover it from. If you live where 400 mm/h
falls, raise `max_rate`.

### Archive records

- A record WeeWX builds from live packets (`record_generation = software`) is left alone. Those
  packets were checked.
- A record the station made itself (`hardware`) gets the limits and the rain check for its own
  length. It also loses a field when a live reading inside its own period was refused and the
  next readings showed it was false. For wind and rain that happens only if the record's gust or
  rain is at least as large as the refused value: if it is smaller, the station left the bad
  reading out itself.
- Records are never compared with each other, and a record refilled after an outage is never
  compared with a live value. A false reading inside a refilled record passes unless it is
  outside the limits. A refilled gust far above its record's mean wind is logged and kept.

## What happens to a refused value

- It becomes `None`. Never zero, never the last value.
- What the station worked out from it goes too: dew point, heat index, wind chill, humidex and
  apparent temperature with temperature or humidity; the rest of the wind, wind chill and
  apparent temperature with wind speed or gust; `rainRate` with rain. WeeWX then works these
  out again from the checked values where it can.
- The log gets one line when a run of refusals starts and one when it ends:

  ```
  ReadingQC: outTemp 53.96 degree_F refused: +23.04 from the last accepted 30.92, limit 7.2
  ReadingQC: outTemp 31.1 degree_F accepted after 3 refused: they were false
  ReadingQC: record 2026-12-26 09:35:00 EST (1798295700): outTemp 33.62 degree_F removed: a live reading of 53.96 degree_F in its period was refused
  ```

## Configuration

```
[ReadingQC]
    enable = true
    [[Limits]]
        windGust = 0, 200, mile_per_hour
        UV = 0, 20, uv_index
        radiation = 0, 1800, watt_per_meter_squared
    [[MaxStep]]
        outTemp = 4, degree_C
        outHumidity = 10, percent
        windSpeed = 20, meter_per_second
        windGust = 20, meter_per_second
        UV = 8, uv_index
    [[Rain]]
        max_rate = 400, mm_per_hour
        allowance = 5, mm
```

- Every value carries its unit, as in `[StdQC]`, and is converted to the unit system of each
  packet. US, METRIC and METRICWX databases all work. A step is converted as a difference: 4
  `degree_C` is 7.2 `degree_F`.
- `off` turns one line off: `outHumidity = off`, or `max_rate = off` for the whole rain check.
  A deleted line gives its default back.
- Another field can be added to `[[MaxStep]]` or `[[Limits]]` by its WeeWX name. An added field
  is treated like temperature: the same number again waits 120 s.
- Pressure and solar radiation have no step limit. Clouds really do change radiation that fast,
  and we have no false pressure reading to set a limit by.

## With the rtldavis driver

The rtldavis driver has its own checks, which see the radio frames and can do more. Behind it,
with its `sensor_qc` on (the default), this service logs one line and does nothing. Otherwise one
real jump would be refused twice.

## What it cannot do

- A false reading smaller than the step passes. A 30 mph false gust looks like a real squall.
- A false reading that arrives as two different numbers in a row looks like a real change.
- The first reading after a start, or after 300 s of silence, is taken as it is.
- A small error inside a record the station averaged is invisible.

The design, with the measurements behind each number, is in
[PORTABLE-QC-DESIGN.md](https://github.com/WeatheredScientist/weewx-rtldavis/blob/dev/docs/PORTABLE-QC-DESIGN.md).

## License

GPL-3.0-or-later, the same as the rest of this repository.
