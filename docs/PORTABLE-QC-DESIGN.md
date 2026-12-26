# Design: bad-reading checks for any WeeWX driver

**Status:** Accepted (owner, 2026-12-25) as DEC-0272 (S248, Opus 5.6). Built S249 as `extensions/readingqc/`, version 1.0.0
(DEC-0273, §13). Released 2026-12-26 as `readingqc-v1.0.0`. Not in our image, not in prod.
**Issue:** #475. **Why now:** DEC-0266, the Heltec board has no wind check that we could find.

**Recommendation:** ship a third extension, `readingqc`, beside `loopjson` and `influx`. It refuses single readings that jump
too far, and gives an archive record made by the station the same verdict as the live packets it covers. It is not added to our image, and it stands
down behind our own driver, so prod does not change.

## 1. What happens today, simulated

False readings were put into the simulated Heltec board (`tests/uwn_sim/`, S247), with stock WeeWX 5.6.0 and our two
extensions. All went through:

| False reading | Loop file | Archive record |
|---|---|---|
| Live gust, +52 m/s for one cycle | 116 mph | 116 mph |
| Gust in a refilled record, +130 m/s | - | 298 mph |
| Temperature +12.8 °C for 30 s | 57.0 °F, really 34 | 36.5 °F, about 2 °F high |
| Rain +20 mm in one packet | not shown there | 0.82 in |

Stock WeeWX has one check, `StdQC`: a lowest and highest value per field. It has no line for `windGust`, `UV` or
`radiation`, and allows 10 in of rain per packet (`weewx.conf` in 5.6.0).

## 2. Which checks go in

| Check | Goes in? | Why |
|---|---|---|
| Lowest and highest value | Yes, only for what stock `StdQC` lacks: `windGust`, `UV`, `radiation` | `StdQC` already does the rest, and the user already knows where to change it |
| Step size | Yes, with a changed rule (§3) | WeeWX has nothing like it |
| Rain per packet or record | Yes, as a limit that grows with time (§5) | WeeWX's own limit is 10 in, whatever the time |
| Record against its live packets | Yes, new (§4) | a station that makes its own records does not know what we refused |
| Gust lower than speed | **No** | It does not prove an error elsewhere. WeeWX's own WMR9x8 driver says that station "sometimes" sends it. The board raises its gust to the mean, so it cannot happen there. None in our 310,906 records |
| A rain counter that drops | **No** | WeeWX packets carry rain since the last packet, not the counter. The driver already turned a drop into "no value": WeeWX's `calculate_rain` does, and most stock drivers call it |

**Stays in the Davis driver:**

| Check | Why |
|---|---|
| One impossible value condemns the whole frame (DEC-0054) | a WeeWX packet is not a radio frame |
| Gust against the station's own stored gust (DEC-0245, DEC-0257, DEC-0259) | needs Davis message 9, and holds a reading back, which a WeeWX service cannot do |
| Rain counter confirm and catch-up (DEC-0218, DEC-0249) | needs the counter |
| Wind during a reception collapse (`rxCheckPercent`) | a Davis signal; stays in `dewpoint_service.py` |

## 3. The step rule

A reading is compared with the last **accepted** one. If it is further away than the limit, it is refused and
remembered. The next reading decides:

- **Back near the accepted value:** the refused one was false. The good reading passes at once.
- **Near the refused value:** the change is real, and readings pass from here on. This is how a real fast change gets through.
- **Near neither:** refused too, and it becomes the one remembered.

After 300 s with nothing accepted, the next reading is taken as it is. So the check can never lock up. A packet without the
field changes nothing, which covers the board's time-only packets.

**For temperature, humidity and UV, the same number again does not count as "near the refused value"** until 120 s have
passed. The board needs this. By its source and documents, it repeats the last temperature every cycle until a new one arrives,
10 to 50 s later. Under our driver's rule that repeat would confirm a false reading. (Our driver drops repeats before its checks,
so it does not have this problem.)

Wind is exempt. Each cycle has fresh wind, and the owner's guidance is to keep a gust when in doubt (DEC-0259).

**Measured** on 11 logged days of our packets (12-04 to 12-13 and the windy 12-23/24), as sent and reshaped into what a
board would send. One false reading at a time was added; the counts are the same at every size of 7.1 °C, 12.8 % and 30 m/s or more:

| | False readings published: driver's rule | New rule | Good readings lost: driver's rule | New rule |
|---|---|---|---|---|
| Temperature, our packets | 0 of 138 | 0 | 138 | 0 |
| Temperature, board at 10 s | **61 of 138** | 1 | 138 | 5 |
| Humidity, board at 10 s | **21 of 21** | 1 | 21 | 11 |
| Humidity, board at 30 s | **19 of 21** | 1 | 21 | 4 |
| Gust, board at 10 s or 30 s | 0 of 585 | 0 | 585 | 0 |

- **No real reading was refused** in those days by either rule: 238,558 wind, 59,520 temperature, 12,194 humidity.
- **The price:** a real, lasting jump in temperature or humidity on a board shows after at most about 2 minutes, not
  after one cycle. A real wind jump costs one or two readings, as today.

**Limits**, the driver's own numbers, against the largest change in our archive (one-minute records, 05-19 to 12-25):

| Field | Limit | Largest in 1 min | Largest in 5 min |
|---|---|---|---|
| `outTemp` | 4 °C | 0.8 | 3.2 |
| `outHumidity` | 10 % | 12.4 | 16.0 |
| `windSpeed`, `windGust` | 20 m/s (45 mph) | 4.3, 12.5 | 7.7, 12.5 |
| `UV` | 8 | 12.5 | 12.4 |

The 12.5 m/s gust is ERR-0012, a false one. The two UV changes over 8 are the impossible reading of 05-30. Humidity went over 10 % in
10 one-minute pairs of 307,449, all before our driver had its humidity check (DEC-0029, July). Over 5 minutes it does so more often (68 pairs), so
after a gap a real reading can be refused once.

Pressure gets no step limit: our driver has none, and we have no fault to set one by. Radiation gets none because clouds really do that (DEC-0029).

## 4. Archive records

Records come from two places, and WeeWX says which (`event.origin`).

- **Made by WeeWX from live packets (`software`):** left alone. They are built from packets already checked. Our driver works this way.
- **Made by the station (`hardware`):** checked as below. The board works this way.

| Check on a station's record | Live | Refilled after an outage |
|---|---|---|
| Lowest and highest value | yes | yes |
| Rain limit for the record's own length | yes | yes |
| Agreement with the live packets of its own period | yes | nothing to compare with |
| Step from another record or a live value | no | **no** |

**Agreement with live packets:** if a reading was refused inside the record's own period, and the next readings showed it was
false, the record loses that field.

- **Wind and rain:** only if the record's gust or rain is at least as large as the refused value. If it is smaller, the station
  left the bad reading out itself. When wind goes, speed, gust and direction go together.
- **Averaged fields** (temperature, humidity, UV): always, because an average does not show whether the bad reading is in it.
- **Still undecided when the record arrives:** the record is kept. At the board's 30 s cycle that is the last of a record's
  10 cycles, so a false reading there gets through.

**No step check between records.** A false reading is diluted in a five-minute average, and real five-minute changes are large.
A refilled record is never compared with a live value: refusals are looked up by the record's own time.

**A refilled gust more than 45 mph above its record's average wind is logged and kept.** It may be a thunderstorm. In our archive the largest
real gap was 18 mph and the false gust of 10-31 made 27, so we have nothing that says where to draw a line.

## 5. Rain

A packet or record may hold at most **5 mm plus 400 mm/h times the time it covers**. For a packet that is the time since the last packet with a rain value, or
300 s if there is none. That is 11.7 mm for one minute and 38 mm for five.

- Our wettest minute was 2.5 mm, and our wettest five minutes 9.7 mm.
- The limit would refuse the wettest minute the [WMO lists](https://wmo.int/asu-map?map=Rain_031), 31.2 mm. A user in such a climate raises it.
- Refused rain is lost from the total. There is no counter to recover it from.
- The board has its own rain check, which holds a jump until the next packet confirms it. This is a second line there.

## 6. What happens to a refused value

- It becomes null (DEC-0006). Never zero, never the last value.
- **What depends on it goes too:** any station-supplied dew point, heat index, wind chill, humidex and apparent temperature with temperature or humidity;
  the rest of the wind with wind; `rainRate` with rain.
- **In the loop file** a refused reading does not blank the field. `loopjson` keeps the last good value for up to 300 s, as it does
  for any field missing from a packet.
- **In a record** the null stays. WeeWX fills in only fields that are absent, not null ones (`augmentRecord`).
- **The log** gets one line when a run of refusals starts and one when it ends, with field, value and reason. The text differs from the driver's
  "rejecting implausible", which `weewx_monitor.py` reads.
- **No `_qc` flag.** Those mark values corrected later (`docs/INTERFACES.md`). The data contract does not change.

## 7. Units and settings

The service reads each packet's own `usUnits`, so US, METRIC and METRICWX all work. Limits carry their unit, as in `StdQC`. **A trap for S249:** a step of 4 °C is
7.2 °F, but WeeWX's converter, given 4 °C, answers 39.2 °F. Convert the step as a difference.

```ini
[ReadingQC]
    enable = true
    [[Limits]]                  # besides [StdQC]; the narrower of the two wins
        windGust  = 0, 200, mile_per_hour
        UV        = 0, 20, uv_index
        radiation = 0, 1800, watt_per_meter_squared
    [[MaxStep]]                 # `off` turns one off; another field can be added
        outTemp     = 4, degree_C
        outHumidity = 10, percent
        windSpeed   = 20, meter_per_second
        windGust    = 20, meter_per_second
        UV          = 8, uv_index
    [[Rain]]                    # max_rate = off turns it off
        max_rate  = 400, mm_per_hour
        allowance = 5, mm
```

`Limits` has its own section, not lines added to `[StdQC]`, because uninstalling an extension removes every setting it lists, even
one the user had written first (`weecfg/extension.py`).

## 8. Where it runs

`StdConvert`, `StdCalibrate`, `StdQC`, **`ReadingQC`**, `StdWXCalculate`, then the loop writer; `StdArchive` and the uploaders come later still.

- After `StdConvert` and `StdCalibrate`: it sees the units and values that will be stored.
- After `StdQC`: an impossible value is already null, so it never becomes the value others are compared with.
- Before `StdWXCalculate`: dew point and the rest are worked out from checked values.
- Before the loop writer, so the live file is checked.

**The installer must put it there itself.** WeeWX adds an extension's service at the end of the list. Tried: at the end, after the loop writer, the archive
was checked but the loop file still showed 116 mph. WeeWX 5 lets an installer edit the list (`configure()`), and that worked in
5.0.0 and 5.6.0. At start the service also reads the list and logs an error if it is in the wrong place.

## 9. With our own driver

**It stands down.** If the station's driver is `user.rtldavis` and `sensor_qc` is on (the default), the service logs one line and does
nothing. Otherwise one real jump would be refused twice: by the driver, then by the service, which never saw the
first reading. With `sensor_qc = false`, the service works.

It is not added to our image or to prod's config. Nothing there changes unless the owner installs it.

## 10. How it ships and how S249 tests it

**Ships** as `extensions/readingqc/` with `reading_qc.py`, a build script and a workflow, in the pattern of `loopjson`: tag `readingqc-v1.0.0`, one zip.
Publishing is a separate yes. Installing turns it on.

**S249's tests:**

1. The rules alone, without WeeWX: each case in §3 to §5, a clock that goes back, a first reading that is false, all three unit systems.
2. Real WeeWX with the simulated board, 5.0.0 to 5.6.0: every row of §1, live and refilled, in the database, loop file and InfluxDB. The stand-in must
   repeat temperature and humidity as the board does; today it sends a new value every cycle, which hides the repeat problem.
3. The same six hours without false readings: nothing refused, and output identical to a run without the service.
4. Install before and after `loopjson`, reinstall, uninstall: the order is right each time and the user's settings survive.
5. Behind `user.rtldavis`: packets unchanged. With `sensor_qc = false`: active.
6. The 11 logged days again, with the real code: no real reading refused.

**Already tried** with a scratch prototype, not kept, in 5.0.0 and 5.6.0: every false reading in §1 was refused, live and in its record; nothing else in the
47 records was touched. One extra case, a refilled gust of 116 mph, passed, as §4 expects.

## 11. What it cannot do

- **It would not have caught any of our own false gusts.** They were 28 to 39 mph (ERR-0004, ERR-0006, ERR-0012, ERR-0014), under the 45 mph step. A real squall can
  jump that far. Our driver has the station's stored gust to tell them apart; the board receives it but does not send it to WeeWX.
- **A false reading in a refilled record** passes unless it is outside the limits.
- **Averages from the board:** a small error inside one is invisible.
- **We have no hardware but Davis.** What is said here about the board comes from its source and documents (firmware 4.1.17) and a simulation. That AcuRite
  readings can be corrupt and still pass their check comes from source and issue reports (#475). Limits for those stations are our Davis
  numbers, not measurements.
- **Our 11 packet days are all from December.** The seven-month archive covers summer, but only as one-minute averages.

## 12. Considered and rejected

- **Use the driver's `SensorQC` as it is:** publishes repeated false readings (§3), and loses a good reading after each false one.
- **Run it first, in `data_services`:** WeeWX would place it correctly by itself, but it would see uncalibrated values in the driver's units, and `StdQC`'s
  limits would come too late to protect it.
- **Remove the refused field from a record, so WeeWX fills it from the good live packets:** it avoids the gap. But dew point
  is worked out before the fill and would stay empty, and a period only partly seen live would get a partial value.
- **A lower wind step, about 30 mph:** it would catch some false gusts like ours, and drop real squalls.
- **Hold a packet until the next one confirms it:** a WeeWX service cannot.

**Not decided:** whether the driver should take over the new step rule. It would save one good reading per false one. That is a prod change and needs its own decision.

## 13. As built (S249, DEC-0273)

`extensions/readingqc/reading_qc.py` 1.0.0, with `install.py`, `scripts/build_readingqc_zip.sh`, `scripts/prove_readingqc.sh` and
`.github/workflows/readingqc.yml`. Its README is the user's page.

**§10's tests, as run:**

| # | Test | Result |
|---|---|---|
| 1 | The rules alone (`tests/test_reading_qc.py`, 84 tests) | pass |
| 2 | Real WeeWX behind the simulated board (`tests/test_reading_qc_weewx.py`): every row of §1 | Each false reading is absent from the loop file, the loop and archive points and the database, and nothing else changed in 363 packets and 24 records. Run here on 5.0.0 and 5.6.0; CI runs 5.0.0 to 5.6.0 |
| 3 | The same six hours, clean, with the service and without | 74 records, every loop file and every InfluxDB point identical; nothing refused |
| 4 | Install before and after `loopjson`, reinstall over a broken order, uninstall | order right each time; the user's `[StdQC]` line and edited `[ReadingQC]` values survive |
| 5 | Behind `user.rtldavis` | binds nothing; with `sensor_qc = false` it is active (stand-in and real WeeWX) |
| 6 | The 11 logged days through the real code | no real reading refused: 238,558 wind, 59,520 temperature, 12,194 humidity, 11,907 UV, 59,610 rain as sent; none as a board would send them at 10 s (91,793 packets) or 30 s (30,592) |

The stand-in board now sends its last temperature, humidity, solar and UV reading again in every cycle, as §3 says the board does, and takes
false readings (`tests/uwn_sim/board.py`).

**Where the build differs from, or adds to, the text above:**

- **Wind chill and apparent temperature also go with refused wind** (§6 listed them only with temperature and humidity). A station's own wind chill
  from a false 116 mph wind would otherwise be published.
- **A live value outside `[[Limits]]` counts as false for its record,** like a step refusal that proved false (§4 named only the step).
- **Only a refused reading above the accepted one is compared with the record's gust** (§4). A false low wind cannot raise a record's highest.
- **`rainRate` after refused rain is not empty:** WeeWX works out its own rate from the rain that passed (stock `rainRate = prefer_hardware`). Measured:
  0.2 in/h where the board said 0.21.
- **The clock:** times are compared without their sign. A step back of more than 300 s starts a field again; a smaller one changes nothing.
- **Settings:** a deleted line gives its default back, and `off` turns one off. A field the user adds waits 120 s on a repeated number, like temperature.
- **"Refilled"** means no live packet fell inside the record's period.
- **Where the file lives:** `extensions/readingqc/reading_qc.py`, not the repository root, so the image's build never sees it.

**Still open:** a real board, a station other than Davis, and whether our driver should take over the step rule (§12).
