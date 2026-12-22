# Should this driver match a Davis console, or beat it?

**Status:** Evaluation for the owner. Nothing is decided or built, and no driver change is proposed yet.
**Date:** 2026-12-21 · **Prompted by:** #584 · **Touches:** DEC-0029, DEC-0245, DEC-0251, DEC-0254,
DEC-0255, DEC-0257, `docs/INTERFACES.md`

## 1. Answer

**Match Davis on what a reading means. Do not make the console the target for rejecting bad readings.**

- **Match** the conversions: the wind speed correction, direction, temperature, humidity, rain counts and
  rain rate. Davis knows its sensors, and we have no better source.
- **Aim higher** where the right answer is known without a console: false readings, missed packets and
  damaged packets. A console that shows a false 58 mph gust is not worth copying.
- **Do not claim to be closer to the real weather.** We and the console hear the same sensors. Nothing we do
  can fix a worn anemometer or a sheltered site. The claim we can earn is "fewer false readings, and no real
  ones lost."

For `windGust10`, keep today's check. If the console's own rule becomes known, treat it as evidence to test,
not as a replacement. That is weaker than what we wrote on #584, where we said we would rather match the
console than keep our margin.

## 2. "Match" and "better" are different tests

| | Match | Better |
|---|---|---|
| Question | Would a Davis console show this number? | Is this number closer to the real weather? |
| Referee | A Davis console on the same station | Something that is not a Davis receiver |
| Fails when | The console is wrong and we copy it | We cannot tell a rare real event from a fault |

They part ways in four places:

1. **The station sends a false reading.** Matching may mean repeating it.
2. **The receiver damages a packet.** The console never saw our damage, so here matching and better agree.
3. **Definitions.** Davis computes wind chill from a 10-minute average wind [1]. WeeWX uses the wind in the
   packet or record. Neither is a fault.
4. **Sensor bias.** Both inherit it.

"The console" is also not one thing. The Vantage Pro2 console, the Envoy and the WeatherLink Console (6313)
are different products, and we found no published statement that they treat gusts alike.

## 3. Field by field

Evidence for console behavior: **documented** (Davis says so), **observed** (someone measured a Davis
receiver), **reported** (one user, method not known) or **unknown**.

| Output | What we do now | What the console does | Do |
|---|---|---|---|
| Wind speed correction | A table by raw speed and direction (`calc_wind_speed_ec`); none for `anemometer_type = vue` | Documented: a cup setting of small, large or other, where "other" applies no correction [2][3]. Observed: our table was read out of a Davis Envoy. Unknown: that Envoy's cup setting, and whether a 6313 applies the same table | **Match** |
| Wind direction | VP2: 9 to 351 degrees, skipping the vane's dead band. Vue: full circle. None when calm | Reported by protocol researchers [4], not by Davis. Archive direction is one of 16 points [2]; ours is a vector average in degrees | **Match** the conversion, **leave** the finer average |
| Average wind | WeeWX's average of received samples, 1-minute records here | Documented: average over the archive interval, in whole mph [2] | **Leave alone** |
| Archive gust `windGust` | Highest received sample in the record. The station's own gust is not used | Documented: "highest wind speed over the archive interval" [2], with no word on the source. Reported (#584): the station's stored gust can raise it, after a qualification test | **Leave alone**; see 3.1 |
| 10-minute gust `windGust10` | The station's stored gust, corrected at its own direction, nulled when received wind cannot support it | Documented: a 10-minute gust and its direction exist in the live data [2]. Unknown: whether it is filtered, and what happens to 58 or 117 mph | **Improve**; see 3.2 |
| Rain | Counter steps of 0.01 in or 0.2 mm; damaged steps rejected, real jumps recovered once confirmed | Documented: clicks per interval [2]. Unknown: its handling of damaged counts | **Match** the total, **improve** the rejection |
| Rain rate | The station's own rate; the record holds the average | Documented: the station computes it from the time between tips and resets it after about 15 minutes [1]. The archive holds the **highest** rate, not the average [2] | **Match** the live value, **document** the archive difference |
| Temperature, humidity | Decoded as sent; the record holds the average | Documented: archive temperature is the average or the final value, by a setting; humidity is the final value [2]. Offsets are set by the user | **Match** the decoding, **leave** the averaging |
| Wind chill | WeeWX, from current wind | Documented: 10-minute average wind [1] | **Offer a setting** if anyone asks. It belongs to WeeWX, not the driver |
| Heat index, dew point, ET | WeeWX's formulas | Documented: Davis's own formulas [1] | **Leave alone** |
| Archive interval | Any; 60 s here | Documented: 1, 5, 10, 15, 30, 60 or 120 minutes on a VP2 [2] | **Leave alone** |
| Missed packets | No value; the live file keeps the last one for up to 5 minutes, then drops it | Documented: a VP2 console dashes out missing readings after 10 minutes without packets [3] | **Improve** (already done) |
| Bad readings | Sensor limits, step limits, whole-packet rejection, gust check; each logged | Unknown. Davis's protocol manual describes no rejection rule | **Improve**, judged by known faults |

### 3.1 The archive gust

In ten days of our packets, 36 of 328 gusts of 7 mph or more with nothing missed had a stored gust 1 to 4 mph
above any sample we received. So `windGust` misses some real peaks that the station itself caught, and a
console that uses the stored gust would read higher.

Do not fold it into `windGust`. The data contract defines `windGust` as the peak of received samples and says
`windGust10` is never an alias for it. Changing that is a break for every reader, and it would let a false
stored gust into the archive's main gust. A reader who wants the station's peak already has `windGust10`.

A stored gust also repeats for ten minutes, so it can appear in records after the one it happened in. The
packet carries the gust's age, which we decode but do not publish. That would allow a correctly timed
station gust as a new optional field, if someone needs it. The console may use the age the same way; that is
our guess, not something #584 says.

### 3.2 The 10-minute gust

Our check handles one kind of fault and not the other. These are synthetic packets run through the shipped
driver on 2026-12-21, from calm air at one wind direction:

| False reading | Result |
|---|---|
| Stored gust only, no matching sample, 10 to 117 mph raw | Nulled every time |
| Sample and stored gust agree, 10 to 40 mph raw | **Both published** |
| Sample and stored gust agree, 43 mph raw and up | Both nulled |

The middle row has happened here. On 2026-12-03 the station reported a false 28 mph in calm air, in both the
sample and the stored gust (ERR-0014), and it was corrected by hand. Matching a console would probably not
help, because the two readings support each other. A better rule might: one high sample with calm on both
sides, about 2.5 s apart, is suspicious. But a rule like that can also delete a real gust, which is why §5
sets the pass mark first.

## 4. Who gains and who loses

| Who | If we only match | If we aim higher |
|---|---|---|
| People comparing us with a console | Fewer questions | Differences appear exactly when a reading is false. The log line explains each one |
| Vantage Vue owners | Raw wind is what Davis documents for a Vue; still unchecked against a real one | Same |
| People moving from another WeeWX driver | The Vantage driver stores the console's own high wind. The Meteostick driver uses the same kind of wind table and does not publish the stored gust [5][6] | Same, plus `windGust10` |
| Readers of the data contract | A console rule we cannot explain would become part of `windGust10`'s meaning | No change. A rejected value is already "absent" |
| Storm records | Whatever Davis does, at any speed | Risk: a wrong rule could hide a real extreme. Ours is untested above 26 mph |

The last row is the strongest argument for the console. Davis has presumably seen many storms; we have seen
none above 26 mph. So any rule of ours must pass the value through when in doubt, as today's does.

## 5. How to verify each claim

### 5.1 Matching

A side-by-side test needs a Davis receiver on the same station, its records at a known interval, our raw
packets for the same period, and clocks within a few seconds.

**We already own a Davis receiver.** A WeatherLink Console (6313) hears the same station. It is not a
Vantage Pro2 console, so it can answer "do we match a 6313?", and only hint at the older one. Its guide says
it stores 1- to 60-minute records locally, 5 by default, and shows any past day on its Data tab [7].
We found no documented way to copy those records off the device. The WeatherLink service gives a free account
the latest 15-minute record and no history; paid tiers add both [8].

One weak result exists: in July the console's total since May 1 and ours balanced to 0.01 in, but only after
1.14 in of rain we had missed was estimated from other data (`docs/DATA_ERRATA.md`).

**Pass marks, set now.** At least 14 days, and at least 30 intervals with a gust of 15 mph or more:

| Field | Pass |
|---|---|
| Average wind | Within 1 mph in 95% of intervals; mean difference 0.2 mph or less |
| High wind | Within 1 mph in 95% of intervals; every miss of 3 mph or more explained from raw packets |
| Rain | Equal totals, to one tip |
| Temperature, humidity | Mean difference within 0.2 °F and 1% |

Console values are whole mph, so nothing tighter is meaningful for wind.

### 5.2 Fewer false readings

This needs no console and no reference instrument, because the right answer is known in advance.

1. **Injected faults.** Take recorded packets, add false readings of known size, and count how many get
   through. Report separately for sample only, stored gust only, and both.
2. **Real wind left alone.** Replay the untouched packets and count real gusts lost. Today: 0 of 9,689
   readings. A gust repeats for ten minutes, so that is really a few hundred separate gusts. Zero losses in
   328 gusts only shows the true rate is probably under 1%.

**Pass marks for any new rule:** it stops at least 90% of injected faults of 15 mph or more from calm, loses
no real gust in the recordings, and passes the value through whenever packets are missing. Tune it on half of
the days and judge it on the other half.

Do not scale up our light wind to imitate a storm and call it a test. It checks the arithmetic, not how real
gusts behave.

### 5.3 Closer to the real weather

| Reference | What it can show | Limits |
|---|---|---|
| Sonic anemometer beside ours, same height, sampled several times a second | Whether a rejected gust was real; whether the wind table helps | A purchase. Swap positions halfway, or a siting difference looks like a sensor difference |
| Second cup anemometer | Whether a lone spike was real | Cheaper. Same type, so it shares the same bias |
| Manual rain gauge | True rain totals | Cheap; needs daily reading |
| Nearby airport station | A widespread storm against a calm day | Cannot judge one gust. It stands in the open at 10 m, and airport gusts are 3- to 5-second averages [9]. Our station is sheltered and reads far lower |

The WMO defines a gust as the highest 3-second running average [10]. The station samples about every 2.5 s, so
even a perfect copy of its gust is not a WMO gust.

Published tests show how large the sensor's own error is. In a year beside Met Office equipment, two
Vantage Pro2 stations read 9.9% low and 11.3% high on rain [11]. In a Dutch multi-year test, aged Vantage Pro2
anemometers read low in a wind tunnel, and the two units aged differently, so no single correction would fix
them [12]. Neither study tests a console's rejection rules. Those errors are larger than most of the
processing differences in §3.

### 5.4 What each source can do

| Source | Settles |
|---|---|
| **On hand** | Injected faults, replay, the 6313's response to our known false gusts, rain totals |
| **Needs cdavis289** | The older console's gust rule, and its answer to 58 and 117 mph. We have asked how the firmware is run and read; no reply as of 2026-12-21. Their finding is one user's until we know that |
| **Needs a Vue owner** | Vue wind speed and direction |
| **Needs a purchase** | A Vantage Pro2 console with a data logger (its live data includes the 10-minute gust [2]); any reference instrument; a paid WeatherLink tier |
| **Cannot be verified here** | Gusts over 26 mph until we get some; whether one past spike was real; being closer to the real weather in general |

**A deadline:** the ten days of detailed packets behind these numbers (2026-12-04 to 12-13) are in log files
that rotate after 30 days. The first is deleted at midnight ending 2027-01-03, ET. We did not check whether
another copy exists.

## 6. Smallest useful first experiment

**Look up two known false gusts on the 6313.** It costs nothing, changes nothing and takes the owner about ten
minutes: open the console's Data tab, pick the day, and read the high wind around each time.

| When (ET) | What our archive had | What the console's answer means |
|---|---|---|
| **2026-12-03, 8:37 AM** (check 8:30 to 8:50) | 28 mph in calm air, sent by the station | **About 28:** the 6313 accepts a false station gust, so matching it means repeating it. **25 or 26:** it accepts it without our wind correction. **5 or less:** something kept it out, and the console's rule deserves real effort |
| **2026-10-31, 10:04 AM** (check 10:00 to 10:10) | 30 mph in a light breeze; the station's own stored gust said 4 | **5 or less:** the damage was on our side, as we recorded. **About 30:** our diagnosis was wrong |

It is two events on one console model, so it is a strong hint and not proof. On 12-03 the sample and the
stored gust were both false, so the console's number cannot show which of them it used. If the console was off or missed
packets then, the answer is "no result", not "rejected".

**Then, still free:** copy the ten days of logs somewhere safe, and run §5.2 on them. That gives the first
measured false-reading rate for the check we already ship.

## 7. Questions only the owner can answer

1. **Is the goal in §1 right:** Davis's meaning for each reading, our own standard for false ones?
2. **What does the 6313 show at the two times in §6?**
3. **When a lone spike could be real or false, which mistake is worse:** publishing a false gust or losing a
   real one? This sets any rule for the 10 to 40 mph gap.
4. **Should we correct what we told #584?** Suggested wording: we would like to know the console's rule and will
   test it, but we may not adopt it.
5. **Is any purchase worth it?** My recommendation is no until the lookup and the replay are done.

## Sources

Read 2026-12-21. Our own figures come from the driver code, the DEC entries above and `docs/DATA_ERRATA.md`.

1. Davis, [Application Note 28, Derived Variables, Rev G](https://shop.lambrecht.net/cdn/shop/files/App_Note_28_Rev_G_Derived_Variables.pdf) (reseller's copy).
2. Davis, [Serial Communication Reference Manual 2.6.1](https://www.davisinstruments.com/support/weather/download/VantageSerialProtocolDocs_v261.pdf), pp. 20, 26, 31 to 33, 42.
3. Davis, [Vantage Pro2 console manual](https://about.caricoos.org/wp-content/uploads/2022/01/Davis-Console_Manual.pdf) (user's copy): wind cup size, reception troubleshooting.
4. dekay, [DavisRFM69 message protocol](https://github.com/dekay/DavisRFM69/wiki/Message-Protocol): reverse-engineered, not from Davis.
5. WeeWX, [Vantage driver](https://raw.githubusercontent.com/weewx/weewx/master/src/weewx/drivers/vantage.py).
6. [weewx-meteostick driver](https://github.com/matthewwall/weewx-meteostick/blob/master/bin/user/meteostick.py).
7. Davis, [WeatherLink Console user guide](https://turbo.vernier.com/wp-content/uploads/2023/02/Davis_WeatherLink_Console_User_Manual.pdf), pp. 6, 11, 13. The guide's text gives both 50 and 60 minutes as the longest interval.
8. WeatherLink, [v2 API data permissions](https://weatherlink.github.io/v2-api/data-permissions).
9. National Weather Service, [wind gust memo, 2007](https://www.weather.gov/media/publications/coordination_memos/windgustcoordmemo0807.pdf).
10. WMO OSCAR, [wind gust](https://space.oscar.wmo.int/variables/view/wind_gust).
11. Bell, Cornford and Bastin, 2015, [How good are citizen weather stations?](https://publications.aston.ac.uk/id/eprint/25379), Table 2.
12. Brown and others, 2025 preprint, [Performance and longevity of compact all-in-one weather stations](https://egusphere.copernicus.org/preprints/2025/egusphere-2025-5194/egusphere-2025-5194-manuscript-version2.pdf), section 3.2.3.
