# Should this driver match a Davis console, or beat it?

**Status:** Evaluation. The owner has settled one point: we keep our own false-gust check. §3.3's rule for
bad wind readings is agreed, built (DEC-0259) and tested on a windier night (S237), in prod with v2.9.0. The rest is open.
**Date:** 2026-12-21, updated 2026-12-22 with two console lookups (§6) and an injected-fault test (§5.2) · **Prompted by:** #584
**Touches:** DEC-0029, DEC-0245, DEC-0251, DEC-0254, DEC-0255, DEC-0257, DEC-0259, `docs/INTERFACES.md`

## 1. Answer

**Match Davis on what a reading means. Do not make the console the target for rejecting bad readings.**

- **Match** the conversions: the wind speed correction, direction, temperature, humidity, rain counts and
  rain rate. Davis knows its sensors, and we have no better source. Our own Davis console does correct wind
  speed, and our table is closer to it than raw wind is, though not identical (§6).
- **Aim higher** where the right answer is known without a console: false readings, missed packets and
  damaged packets. Our own Davis console recorded a false gust as real, so copying it would copy the fault.
- **Do not claim to be closer to the real weather.** We and the console hear the same sensors. Nothing we do
  can fix a worn anemometer or a sheltered site. The claim we can earn is "fewer false readings, and no real
  ones lost."

For `windGust10`, we keep our own check. That is now our
[stated position on #584](https://github.com/WeatheredScientist/weewx-rtldavis/issues/584#issuecomment-7938698050),
replacing the earlier one that we would rather match the console. The older console's rule, if it becomes
known, is evidence to test, not a replacement.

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
| Wind speed correction | A table by raw speed and direction (`calc_wind_speed_ec`); none for `anemometer_type = vue` | Documented: a cup setting of small, large or other, where "other" applies no correction [2][3]. Observed: our table was read out of a Davis Envoy. Unknown: that Envoy's cup setting. Observed: our 6313 corrects too, close to our table but not the same (§6) | **Match**; keep the table |
| Wind direction | VP2: 9 to 351 degrees, skipping the vane's dead band. Vue: full circle. None when calm | Reported by protocol researchers [4], not by Davis. Archive direction is one of 16 points [2]; ours is a vector average in degrees | **Match** the conversion, **leave** the finer average |
| Average wind | WeeWX's average of received samples, 1-minute records here | Documented: average over the archive interval, in whole mph [2] | **Leave alone** |
| Archive gust `windGust` | Highest received sample in the record. The station's own gust is not used | Documented: "highest wind speed over the archive interval" [2], with no word on the source. Reported (#584, emulated firmware): the station's stored gust can raise it, after a qualification test | **Leave alone**; see 3.1 |
| 10-minute gust `windGust10` | The station's stored gust, corrected at its own direction, nulled when received wind cannot support it | Documented: a 10-minute gust and its direction exist in the live data [2]. Unknown: whether it is filtered, and what an older console does with 58 or 117 mph | **Improve**; see 3.2 |
| Rain | Counter steps of 0.01 in or 0.2 mm; damaged steps rejected, real jumps recovered once confirmed | Documented: clicks per interval [2]. Unknown: its handling of damaged counts | **Match** the total, **improve** the rejection |
| Rain rate | The station's own rate; the record holds the average | Documented: the station computes it from the time between tips and resets it after about 15 minutes [1]. The archive holds the **highest** rate, not the average [2] | **Match** the live value, **document** the archive difference |
| Temperature, humidity | Decoded as sent; the record holds the average | Documented: archive temperature is the average or the final value, by a setting; humidity is the final value [2]. Offsets are set by the user | **Match** the decoding, **leave** the averaging |
| Wind chill | WeeWX, from current wind | Documented: 10-minute average wind [1] | **Offer a setting** if anyone asks. It belongs to WeeWX, not the driver |
| Heat index, dew point, ET | WeeWX's formulas | Documented: Davis's own formulas [1] | **Leave alone** |
| Archive interval | Any; 60 s here | Documented: 1, 5, 10, 15, 30, 60 or 120 minutes on a VP2 [2] | **Leave alone** |
| Missed packets | No value; the live file keeps the last one for up to 5 minutes, then drops it | Documented: a VP2 console dashes out missing readings after 10 minutes without packets [3] | **Improve** (already done) |
| Bad readings | Sensor limits, step limits, whole-packet rejection, gust check; each logged | Observed: a 6313 recorded a false station gust as real (§6). Davis's protocol manual describes no rejection rule | **Improve**, judged by known faults |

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

Our check stops a false stored gust that no received wind supports. It does not stop one that a wind sample
agrees with: up to 30 mph, every one we injected got through (§5.2).

That has happened here. On 2026-12-03 the station reported a false 28 mph in calm air, in both the sample and the
stored gust (ERR-0014), and it was corrected by hand. Matching our 6313 would not have helped: it recorded a
false gust then too (§6).

### 3.3 The rule: drop what the station contradicts, flag what only looks odd

**A lone spike is not proof of a bad packet.** Wind does jump. One of the strongest gusts in the ten saved
days was one packet long: 6, 6, 7, **20**, 12, 5, 3 mph. A rule of "8 mph above both neighbors" would have deleted it.

**The station can prove a packet bad.** It keeps its own strongest gust of about the last ten minutes and sends it
in a separate packet. A real sample can never be higher than that.

| Case | Meaning | Action |
|---|---|---|
| We receive a spike; the station's next stored gust is lower | Our copy is bad. 2026-10-31: 30 mph against 4 | **Drop the sample** (new) |
| The stored gust is high; we received nothing near it and missed little | The stored value is bad | Drop it (today's check) |
| Both agree, but the spike stands alone | The station measured it: a gust, a bird or a sensor fault | **Publish it, and flag it** (new) |

**How it would run.** A reading is held only if all of these are true:
- it is 8 mph or more
- the last accepted reading is under 40% of it
- no packets were just missed
- no stored gust in the last two minutes already covers it

It waits for the next stored gust, then is published or dropped. After two minutes without one, it is
published. All other wind goes straight through.

Two conditions were added when it was built. If no stored gust has arrived for five minutes, nothing is
held, because there is nothing to wait for. A stored gust of zero counts only after one that was not
zero, because some stations may never fill that field in.

**The flag** marks a published reading of 8 mph or more when the readings on both sides are under 40% of it.

**What the saved packets show** (a prototype outside the driver, one packet at a time):

| Test | Result |
|---|---|
| Stored gust compared with samples from the last 500 s | 8,093 comparisons, never below one |
| Real readings dropped | 0 of 298,080 |
| Real readings held | 65, on 25 occasions; half waited 31 s or less, the longest about two minutes |
| False samples dropped, 12 to 117 mph raw, stored gust unaffected | At least 96% at every size, for one bad packet and for two in a row |
| Real readings of 8 mph or more that the flag would mark | 0 of 3,371 |
| False spikes from calm that the flag would mark | 99.9% or more, 12 to 40 mph raw |

**As built** (the driver itself, same packets): 44 real readings held and none dropped. Every wind and
`windGust10` value matches the old driver's. In 24 of 13986 minutes the peak differs, because a held
reading counts in the minute it is cleared. At least 95.6% of false samples were dropped at every size.

The false samples that still get through arrive beside missed packets or in stronger wind. That is on purpose:
when in doubt, publish.

**On a windier night** (S237: 27,724 new packets, 2026-12-23 7:53 PM to 12-24 5:34 PM ET, none of them used to set the
40%; the driver as built, unchanged):

| Test | Result |
|---|---|
| Strongest wind | 26 mph raw, 29 corrected |
| Stored gust compared with samples from the last 500 s | 1,370 comparisons, never below one |
| Real readings dropped | 0 |
| Real readings held | 27, all confirmed by the station; half waited 25 s or less, the longest 98 s |
| Sharpest rise, 7 to 26 mph raw in one packet | Held 48 s, then published |
| Wind and `windGust10` values against the old driver's | Identical. The peak moved to another minute in 17 of 1,301 |
| Real readings flagged as a lone spike | 5, all 8 to 10 mph |
| False samples dropped, stored gust unaffected | At least 90% at 12 to 20 mph raw, 96% at 30 and 40, 98% at 58 and 117. Some small ones may be real readings of the same speed |
| Same night with every speed multiplied, up to 78 mph raw | This rule dropped nothing. The 20 m/s step limit dropped one reading at 65 mph raw and seven at 78 |

The multiplied runs show how the rule scales, not how a real storm behaves.

**Limits**
- The 40% was chosen after seeing the ten saved days, which peaked at 21 mph. It has had one independent test, the
  windier night above. A sharp storm gust could fade faster. That is why the shape only flags, and never drops.
- The 12-03 gust would still be published, with a flag. The station confirmed it, and nothing we receive can
  show otherwise.
- The rule assumes the stored gust arrived undamaged. A damaged low value could drop a real gust. We have seen no
  case, and asking a second stored gust to agree would guard against it, at the cost of about 40 s more.

**Settled with the rule (DEC-0259)**
1. **Late readings** go into the next record. The archive record is never held open.
2. **The flag** is a log line. A data field waits until someone needs it.
3. **The step limit stays** until this rule is tested in stronger wind. It rejects any jump of about 45 mph or
   more, real or not, but it is the only thing stopping large false readings that the station confirms.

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
We have read it by hand twice (§6). We found no documented way to copy those records off the device. The WeatherLink
service gives a free account the latest 15-minute record and no history; paid tiers add both [8].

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

**1. Injected faults: how the shipped driver does.** On 2026-12-22 we replayed the ten saved days with false gusts
added at 457 moments, at 12 sizes. This is the share that got through when the wind had been 5 mph or less for
11 minutes, about 356 per size:

| False gust, raw | Stored gust only | One sample and stored gust agree |
|---|---|---|
| 15 mph | 7% | **100%** |
| 20 to 30 mph | under 1% | **100%** |
| 40 mph | under 1% | 87% |
| 45 mph | under 1% | 20% |
| 58 mph and up | under 1% | 1% |

- **Stored gust only** passes the mark below. The few that got through at 58 mph and up came with missed packets.
- **Both agree** fails it. The step limit does the stopping there, not the gust check.
- **`windGust` has the same gap:** one false sample up to 30 mph was published every time.
- **Two bad packets in a row defeat the step limit at any size.** The second matches the first and is accepted.
  All 339 pairs of 58 mph got through where the two packets differed in some other way. We have no record of
  this happening for real.

These are made-up faults in light wind. They show how the driver responds, not how often real faults happen.

**2. Real wind left alone.** Replaying the untouched packets rejects no real gust: 0 of 9,689 readings. A gust
repeats for ten minutes, so that is really a few hundred separate gusts. Zero losses in 328 gusts only shows the
true rate is probably under 1%.

**Pass marks for any new rule:** it stops at least 90% of injected faults of 15 mph or more from calm, loses
no real gust in the recordings, and passes the value through whenever packets are missing. Tune it on half of
the days and judge it on the other half. §3.3's rule meets the first three marks for samples the station
contradicts. It has not met the last one: we looked at all ten days while choosing it.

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
| **On hand** | Injected faults, replay, the 6313's wind correction and its response to known false gusts, rain totals |
| **Needs cdavis289** | The older console's gust rule, and its answer to 58 and 117 mph |
| **Needs a Vue owner** | Vue wind speed and direction |
| **Needs a purchase** | A Vantage Pro2 console with a data logger (its live data includes the 10-minute gust [2]); any reference instrument; a paid WeatherLink tier |
| **Cannot be verified here** | Gusts over 26 mph until we get some; whether one past spike was real; being closer to the real weather in general |

**What cdavis289 has.** They run the original Vantage Pro2 Wireless 3.88 console firmware in an emulator, feed it
live or recorded packets with their arrival times, and read the results from its memory
([their reply](https://github.com/WeatheredScientist/weewx-rtldavis/issues/584#issuecomment-7937934636)). So the
calculations are Davis's own, but the emulator has not been checked against a physical console, and results
from it stay "reported" until it is. They want to replay the 58 and 117 mph gusts, which needs the packets
before and after, because the rule depends on what came earlier. We have
[offered extracts](https://github.com/WeatheredScientist/weewx-rtldavis/issues/584#issuecomment-7938714216) of our
own packets.

**Our packets are saved.** The logs for 2026-12-03 to 12-13 are copied to the owner's NAS, in
`Projects/weewx-rtldavis/packet-logs-2026-12/`, so the originals can rotate away. Only 12-04 to 12-13 hold every
packet.

## 6. Experiments with the console we own

### Done: two known false gusts

The owner read the 6313's high wind for two false gusts on 2026-12-22:

| When (ET) | Our archive | 6313 | Meaning |
|---|---|---|---|
| 2026-12-03, 8:37 AM | 28 mph in calm air, sent by the station | 24 mph | It accepted the station's false gust |
| 2026-10-31, 10:04 AM | 30 mph in a light breeze; the station's own stored gust said 4 | 3 mph, from the north | Consistent with an error on our receiving side, as ERR-0012 recorded |

This is two events on one console model. On 12-03 the sample and the stored gust were both false, so the
reading cannot show which one the console used.

Working back from our 28 mph at 203.7 degrees gives a raw speed of 25 mph, so our table added 3. The console's
24 is below both, and the raw packet was not logged. That gap is unexplained.

### Done: does the 6313 correct wind speed?

**Yes, and our table is closer to it than raw wind is.** The owner read 26 one-minute records from 2026-12-06,
12-07 and 12-13, and we compared each with the packets we received in that minute:

| | Raw wind | Our corrected wind |
|---|---|---|
| Console's high wind, mean difference | 0.9 mph higher | 0.15 mph lower |
| Exact | 6 of 26 | 12 of 26 |
| Within 1 mph | 21 of 26 | 21 of 26 |
| Nearer, in the 20 records where the two differ | 6 | 14 |
| Average wind, mean size of the difference (20 records) | 0.5 mph | 0.4 mph |

The console was above our highest raw sample in 19 of 26 records and below it in one, so it is not showing raw
wind.

**It does not match our table exactly.** It read 2 to 3 mph below our corrected value four times and 2 mph above
it once. The two receivers may not catch the same packets, or the tables may differ. Only 81% of records are
within 1 mph, short of §5.1's 95%, though this sample is too small and too light for that test: the highest
reading is 15 mph.

**How far to trust it.** The test set in advance was five gusts, needing four nearer one column. It gave no
result:

| Console record (ET) | Raw | Ours | 6313 | Nearer |
|---|---|---|---|---|
| 2026-12-06, 9:33 PM | 11 mph | 13 mph | 10 mph | Raw |
| 2026-12-07, 1:18 AM | 10 mph | 12 mph | 10 mph | Raw |
| 2026-12-07, 3:45 AM | 11 mph | 13 mph | 13 mph | Ours |
| 2026-12-13, 12:42 PM | 12 mph | 14 mph | 12 mph | Raw |
| 2026-12-13, 1:14 PM | 13 mph | 16 mph | 15 mph | Ours |

The 26-record comparison came afterward, on all the readings we had, so it is good evidence but not a planned
test. We also shifted the minute by 5 seconds, which gave the best fit; with no shift the count is still 14
to 6.

**For anyone repeating this:** the console labels a record with the end of its minute, so a gust at 9:32:06 PM
is in the 9:33 PM record. Its Data tab shows only the values chosen with its data symbol, so turn on high wind
there first [7].

**What it means:** keep the table. Nothing here supports a driver change, and neither receiver can say which is
nearer the real wind.

### Next

§3.3's rule passed on a windier night (S237). Real wind above 26 mph raw is still untested, so the step limit stays.

## 7. Questions only the owner can answer

1. **Is the goal in §1 right:** Davis's meaning for each reading, our own standard for false ones? The second
   half is settled for gusts; the general rule is not.
2. **Is any purchase worth it?** The recommendation is no. §3.3 needs none.

## Sources

Read 2026-12-21 and 12-22. Our own figures come from the driver code, the DEC entries above and `docs/DATA_ERRATA.md`.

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
