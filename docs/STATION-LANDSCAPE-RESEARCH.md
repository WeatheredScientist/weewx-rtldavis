# Which weather stations people use, and what our stack should expect

Research only, read on 2026-12-23. Nothing was bought, installed or tested on hardware. Prices and
stock are as seen that day.

How sure each statement is:

- Confirmed: read on the linked page or in the linked source code.
- Inferred: my conclusion from confirmed facts. Marked "inferred".
- Unknown: looked for and not found. Marked "unknown".

## 1. Summary

### What to buy

| | Station | Price | Why |
|---|---|---|---|
| Pick | AcuRite Iris 5-in-1 with color display, model 01528 | [$94.99 at Walmart](https://www.walmart.com/ip/55303645), sold and shipped by AcuRite, in stock | 433 MHz; temperature, humidity, wind speed, wind direction and rain; rtl_433 decodes it and weewx-sdr reads it; the display gives a reference to compare against |
| Runner-up | AcuRite Atlas sensor alone, 06059M | [$129.99 at AcuRite](https://www.acurite.com/products/acurite-atlas-weather-sensor), in stock | Adds UV and light. Also decoded and read, but UV is currently lost on the way (section 6) and its rain counter is short |
| Fallback | AcuRite temperature and humidity sensor, 06002M | [$19.79 at AcuRite](https://www.acurite.com/products/indoor-outdoor-temperature-humidity-sensor) (choose Sensor #1) | Cheapest way to prove the radio path. No wind or rain |

The Iris needs four AA batteries, not included. Details and what can go wrong are in section 6.

### Main findings

1. The assumption that users are mostly at 915 MHz or 433 MHz holds for the US and fails for Europe.
   Full stations sold in Europe mostly use 868 MHz, and 52% of the stations on the WeeWX map are in
   Europe. In Europe, 433 MHz is mainly cheap thermometers and older stations. Japan and Korea use
   920 MHz for Ecowitt. Australia is a mix.
2. For most users the frequency does not matter, because they do not need a radio stick. An Ecowitt
   gateway, a Tempest hub or a USB console gives WeeWX the readings directly. A stick is needed only for
   a Davis without a WeatherLink device, an AcuRite without a USB console, or a station that has only a
   display.
3. The largest families are Davis and Fine Offset. Fine Offset is the maker behind Ecowitt, Ambient
   Weather, Froggit and many other names. AcuRite and Tempest matter in the US and hardly elsewhere.
4. A sensor needs two pieces of software to reach WeeWX by radio: an rtl_433 decoder and a weewx-sdr
   parser. Several common products have the first and not the second, including AcuRite's newest station
   (Optimus) and the transmitter family of the best-selling thermometer at a large Swiss shop.
5. Our own Davis driver accepts only `US`, `NZ` and `EU`. Australia uses a different Davis band, and
   Davis is 27% of the Australia and New Zealand stations on the WeeWX map.
6. "95% of stations" cannot be supported for any region. Section 2 says what can be.

## 2. How much of each region this covers

I found no published market-share data. One
[statistics page](https://gitnux.org/home-weather-industry-statistics/) says itself that no defensible
shares exist. Amazon's rankings could not be read, so they were not checked. Weather Underground claims
[more than 250,000 stations](https://www.wunderground.com/wunderstation/) but I found no breakdown by
hardware or country, and none for CWOP either.

The best evidence is the [WeeWX station map](https://weewx.com/stations.html), read through its
[public API](https://weewx.com/api/v2/stations/?limit=3000&slim=1): 1,991 stations seen between
2026-11-24 and 2026-12-23. I assigned countries from the map position using
[Natural Earth](https://www.naturalearthdata.com) borders.

Its bias matters. It lists only WeeWX users who opted in. It over-counts Davis and older USB stations,
and under-counts Netatmo and plain thermometers. It is the right group for "who might use our stack" and
the wrong one for "what do households own".

| Region | Stations on map | My estimate of common multi-sensor stations covered by the families below | Strength |
|---|---|---|---|
| US | 711 | about 80 to 90% | Moderate |
| Europe | 1,030 | about 70 to 85% | Moderate |
| Australia and New Zealand | 98 (72 and 26) | about 70 to 85% | Weak to moderate |
| East Asia | 17 | no figure | Very weak |
| Africa | 8 | no figure | Very weak |
| Middle East | 4 | no figure | Very weak |

The estimates are judgment, not measurement. They start from the share of map stations in a named family
(about 82% US, 87% Europe, 80% Australia and New Zealand) and are lowered for the bias above. Plain
thermometers are left out of them. Another 69 stations are in Canada, 42 elsewhere and 12 could not be
placed.

### Station families on the WeeWX map

Count, then share of the region.

| Family | US | Canada | Europe | Australia/NZ | East Asia | Africa | Middle East |
|---|---|---|---|---|---|---|---|
| Davis | 305 (43%) | 19 | 378 (37%) | 26 (27%) | 9 | 3 | 1 |
| Fine Offset, Ecowitt, Ambient (own drivers) | 68 (10%) | 8 | 271 (26%) | 34 (35%) | 4 | 1 | 0 |
| Interceptor driver (mostly the same makers, inferred from model names) | 30 (4%) | 4 | 147 (14%) | 16 (16%) | 0 | 3 | 1 |
| AcuRite USB console | 106 (15%) | 8 | 1 | 0 | 2 | 0 | 0 |
| Tempest | 76 (11%) | 9 | 15 (1%) | 2 | 0 | 0 | 1 |
| Radio stick through weewx-sdr, brand not shown | 55 (8%) | 8 | 29 (3%) | 3 | 0 | 0 | 1 |
| Oregon Scientific, Hideki, TFA Nexus | 8 | 0 | 63 (6%) | 1 | 0 | 1 | 0 |
| Netatmo | 2 | 0 | 21 (2%) | 0 | 0 | 0 | 0 |
| La Crosse console | 5 | 0 | 14 (1%) | 1 | 0 | 0 | 0 |
| Peet Bros | 12 | 0 | 6 | 0 | 0 | 0 | 0 |
| Generic or unknown feed | 25 | 8 | 43 | 13 | 1 | 0 | 0 |
| Everything else | 19 | 5 | 42 | 2 | 1 | 0 | 0 |

### Second source: Home Assistant

[Home Assistant's analytics](https://analytics.home-assistant.io/current_data.json) count opted-in
installs. 612,842 report which integrations they use. This group is far larger but is home-automation
users, and the counts are worldwide.

| Integration | Installs | Note |
|---|---|---|
| Netatmo | 25,192 | Includes Netatmo thermostats and cameras, so not all are weather stations |
| Ecowitt | 16,815 | |
| Ambient Weather (two integrations) | 3,624 and 2,410 | May overlap |
| Tempest (local and cloud) | 2,557 and 1,090 | May overlap |
| La Crosse View | 374 | |

[Add-on integrations](https://analytics.home-assistant.io/custom_integrations.json) add 851 for a local
Ecowitt one and 347 for WeatherLink. The lesson: Ecowitt leads among connected full stations, and Davis
is a WeeWX habit more than a household one.

## 3. Region by region

### United States

- Common: Davis, AcuRite, Ambient Weather and Ecowitt (both Fine Offset hardware), Tempest, La Crosse.
  Evidence: the map (moderate). Walmart marks the
  [AcuRite Iris station](https://www.walmart.com/ip/55303645) a best seller (one shop, one day).
- Frequencies: AcuRite 433 MHz. Davis, Ambient, Ecowitt, Tempest and current La Crosse in the 902 to
  928 MHz band.
- The 915/433 assumption is right here.

### Europe

- Common full stations: Davis, Ecowitt under many names (Froggit, some Sainlogic, Misol, Waldbeck per
  [this Spanish overview](https://snowy.es/mejores-estaciones-meteorologicas/que-es-fine-offset)),
  Bresser, Alecto, Netatmo, TFA Dostmann, and older Oregon Scientific and La Crosse units. Models reported
  on the map also include Ventus, Renkforce, Aercus, PCE, Watson and Rosenborg.
- Common in shops: cheap thermometers and mid-range stations. Coolblue's
  [Dutch top 10](https://www.coolblue.nl/en/weather-stations/top-10) is Alecto, Netatmo and Bresser.
  Galaxus's [Swiss best-seller list](https://www.galaxus.ch/en/s2/producttype/toplist/weather-stations-169)
  is mostly TFA, with an Ecowitt sensor and two Netatmo entries.
- Frequencies: 868 MHz for most full stations, 433 MHz for thermometers and older stations.
- The 915/433 assumption is wrong here.

### Australia and New Zealand

- Common: Ecowitt and other Fine Offset stations first, then Davis. Hardware shops sell
  [Holman](https://www.bunnings.com.au/holman-zephyr-wi-fi-weather-station_p0646280), Nylex and La Crosse,
  and Jaycar sells [Digitech](https://jaycar.com.au/p/XC0434). The older Digitech XC0348 is a Fine Offset
  WH1080, according to the [rtl_433 source](https://github.com/merbanan/rtl_433/blob/master/src/devices/fineoffset_wh1080.c).
- Frequencies: a mix. Ecowitt listings pair the Australian power plug with 433 MHz, Holman's WS5029 is
  at 917 MHz (433 MHz in older units), and Davis hops across its own Australian or New Zealand band.

### East Asia

- Evidence is very weak: 17 map stations (China 10, Taiwan 3, Hong Kong 2, Japan 2), about half Davis.
  Netatmo [relaunched in Japan in early 2024](https://www.excite.co.jp/news/article/StraightpressNews_202402191073108/).
- Frequencies: Ecowitt sells [920 MHz units for Japan and Korea](https://oss.ecowitt.net/uploads/20251226/WS90%20Manual.pdf)
  and 433 MHz elsewhere. Which stations households use there is unknown.

### Africa

- Evidence is very weak: 8 map stations. One South African
  [specialist shop](https://weathershop.co.za) sells Ecowitt, Davis and Bresser, and states that
  [433 MHz is the legal band there](https://weathershop.co.za/product/ecowitt-weather/ws3800-minimalist-7-in-1-weather-station/).
  Nothing usable was found for the rest of the continent.

### Middle East

- Evidence is very weak: 4 map stations. Otherwise I found only reseller listings of imported AcuRite and
  La Crosse/Technoline units, which says what can be ordered and not what is used. Expect imports at 433
  or 868 MHz (inferred).

## 4. Station families: radio and readings

### Frequency by region

| Family | Americas | Europe | Australia/NZ | Elsewhere |
|---|---|---|---|---|
| Davis | [902 to 928, hopping](https://github.com/lheijst/rtldavis) | 868, hopping | own bands, different from the US | varies |
| Ecowitt / Fine Offset | [915](https://shop.ecowitt.com/blogs/must-read/how-to-choose-the-right-radio-frequency-for-your-first-or-existing-ecowitt-device) | 868 | 433 | 920 Japan/Korea, 433 most others |
| Ambient Weather | [915](https://ambientweather.com/amws2902.html) (seen through search; the page refused our browser) | not checked | not checked | |
| AcuRite | [433](https://www.acurite.com/cdn/shop/files/06014M-instructions.pdf) | rare | rare | 433 imports |
| Tempest | [902 to 912 channels, per a staff forum post](https://community.tempest.earth/t/radio-frequency-used-via-udp/8985) | unknown | unknown | |
| La Crosse | 915 current, 433 older ([rtl_433 sources](https://github.com/merbanan/rtl_433/tree/master/src/devices)) | 433 or 868 | unknown | |
| Netatmo | 915 or 868 | [868](https://www.multitronic.fi/en/products/142334) | unknown | |
| Bresser | not checked | [868](https://github.com/merbanan/rtl_433/blob/master/src/devices/bresser_6in1.c) | unknown | |
| Alecto WS-4700/4800 | | [868](https://www.mediamarkt.be/nl/product/_alecto-ws-4800-weerstation-90894707.html) | | |
| TFA Season 2 | | [433](https://www.tfa-dostmann.de/en/product/wireless-weather-station-season-2-35-1118/) | | |
| Vevor 7-in-1 | [915](https://github.com/merbanan/rtl_433/blob/master/src/devices/vevor_7in1.c) | 868 | unknown | |

A stick can listen to one band at a time. rtl_433 starts at 433.92 MHz unless told otherwise. It can hop
between bands, but it then misses whatever is sent on the band it has left. Two bands need two sticks.

### Decoders and parsers

Protocol numbers are from the [rtl_433 list](https://github.com/merbanan/rtl_433#supported-device-protocols)
(latest numbered release 25.12, 2025-12-12). Parsers were checked in the source of
[weewx-packages/weewx-sdr](https://github.com/weewx-packages/weewx-sdr) 0.100.0. "Yes" means a parser
exists, not that it was tested on hardware.

| Station or sensor | rtl_433 | weewx-sdr | Readings | Sends every |
|---|---|---|---|---|
| AcuRite Iris 5-in-1 | 40 | yes | temp, humidity, wind, direction, rain | [18 s wind, 30 s direction, 36 s temp/humidity](https://www.acurite.com/cdn/shop/files/06014M-instructions.pdf) |
| AcuRite Atlas | 40 | yes, UV lost | adds UV, light, optional lightning | 10 s wind, 30 s rest |
| AcuRite Notos 3-in-1 | 40 | yes | temp, humidity, wind speed | 18 s |
| AcuRite Optimus | 40, added 2026-07 | no | [temp/humidity reported wrong](https://github.com/merbanan/rtl_433/issues/3729) | not checked |
| AcuRite tower 06002M/592TXR | 40 | yes | temp, humidity | 16 s |
| AcuRite 609TXC | 11 | [no](https://github.com/matthewwall/weewx-sdr/issues/155) | temp, humidity | not checked |
| AcuRite 606TX | 55 | yes | temp only | not checked |
| AcuRite 899 rain | 40 | yes | rain | 60 s |
| Fine Offset WH1080/WH3080 | 32, 155 | yes | temp, humidity, wind, rain (light and UV on 3080) | 48 s |
| Fine Offset WH24/WH65/WS69 | 78 | yes | temp, humidity, wind, gust, rain, light, UV | about 16 s |
| Ecowitt WS80 | 213 | yes | temp, humidity, wind, gust, light, UV | [about 5 s](https://oss.ecowitt.net/uploads/20250320/GW2000.pdf) |
| Ecowitt WS90 | 244 | yes | the same plus rain | about 9 s |
| Ecowitt WS85 | 287 | no | wind, gust, rain | about 9 s |
| Bresser 5-in-1 | 119 | yes | temp, humidity, wind, gust, rain | 12 s |
| Bresser 6-in-1 | 172 | yes | adds UV | 12 s wind, 24 s rest |
| Bresser 7-in-1 | 173 | yes | adds light | not checked |
| Cotech 36-7959, Sainlogic WS019T/FT0300 | 153 | yes, UV lost | temp, humidity, wind, gust, rain, light, UV | not checked |
| Sainlogic SA8 | 293, added 2026-02 | no | full set | not checked |
| Vevor 7-in-1 | 263 | yes, UV lost | full set | 20 s |
| La Crosse LTV series (US, 915) | 166, 170, 171, 175 | partly: Breeze Pro and R3 yes, WR1 no | varies | 30 to 31 s |
| La Crosse TX141 | 73 | yes | temp, humidity | 50 s |
| TFA 30.3221.02/30.3249.02 | 165 | no | temp, humidity | not checked |
| EMOS E6016 | 214, 217 | no | full set | about 61 s |
| Oregon Scientific | 12 (WMR500: 363) | yes (WMR500: no) | varies | varies |
| Holman WS5029 | 134, 143, 340 | only under an old name (inferred: will not match) | full set | not checked |
| Netatmo | 336 | no | temp, humidity, wind, rain by module | [5 min records in its cloud](https://gowifi.co.nz/specs/EN_weatherstation_PS-US.pdf) |
| Tempest, Davis | none usable | no | use their own routes | |

Intervals without a link are from comments in the rtl_433 or weewx-sdr source or the maker's manual.

### ID and channel quirks

- weewx-sdr finds a sensor by its ID, written as upper-case hex. rtl_433 prints many of the same IDs in
  decimal: 858 becomes `035A`, as in `temperature.035A.Acurite5n1PacketV2`.
- The ID changes with a battery change on the WH65/WS69, AcuRite 606TX and 986, La Crosse TX, Nexus-type,
  Bresser 3-channel and several other cheap sensors, per rtl_433 source comments. WeeWX then silently
  receives nothing until the map is edited.
- For the AcuRite 5-in-1 it is not documented either way: unknown. Our test can answer it.
- AcuRite's A/B/C switch is reported as a separate field and cannot be used to select a sensor in the
  weewx-sdr map.

## 5. How each station reaches WeeWX

[WeeWX 5.6.0](https://weewx.com/docs/5.6/) is current (2026-11-21). On the map, 5.x is by far the most
common major version among stations that report one, so WeeWX 5 is the right target.

| Family | Easiest route | Stick needed? | Driver state |
|---|---|---|---|
| Ecowitt and rebadges with a gateway or Wi-Fi console | Local network | No | [weewx-ecowittGateway](https://github.com/Millardiang/weewx-ecowittGateway) v2.3.0, 2026-12-08; catalog says WeeWX 5.5+. Alternative: weewx-ecowitt_local_http, still a prerelease |
| Ambient Weather Wi-Fi consoles | Console sends to WeeWX | No | [Interceptor](https://github.com/matthewwall/weewx-interceptor) last changed 2024-05-14; a maintained fork is in the [catalog](https://github.com/weewx-packages/catalog) (1.0.2, 5.5+) |
| Tempest | Hub broadcasts on the [local network](https://weatherflow.github.io/Tempest/api/udp/v171/) | No | The [usual driver](https://github.com/captain-coredump/weatherflow-udp) has not changed since 2024 and has two open reports of unsafe `eval`; the replacement is a prerelease (5.5+) |
| AcuRite with a USB console | USB cable | No | [Built into WeeWX](https://weewx.com/docs/5.6/hardware/acurite/) (01025, 01035, 01036, 01525, 02032, 02064, 01536). Gives pressure, no gusts |
| AcuRite, display only | Stick, rtl_433, weewx-sdr | Yes | weewx-sdr below |
| Older Fine Offset with USB | USB cable | No | Built in (`fousb`); newer USB models use wh23xx 0.15.1 (5.2+) |
| Davis with WeatherLink Live or console | Local network, serial or USB | No | Built in (`vantage`), or wll 0.2.3 (5.2+) |
| Davis without one | Stick and our driver | Yes | This repo. A second package, weewx-packages `rtldavis` 0.23.0, does the same job inside WeeWX |
| Netatmo | Netatmo's cloud | No | netatmo 0.17 (5.5+). Needs the internet and an account |
| Oregon, TE923, Peet, La Crosse WS23xx/WS28xx | USB or serial | No | Built in |
| Bresser, Alecto, TFA, Vevor, Holman | Stick, where a parser exists; some Wi-Fi models can send through Interceptor (inferred, varies by model) | Usually | weewx-sdr below |

Two driver facts to know:

- weewx-sdr has two versions. The [original](https://github.com/matthewwall/weewx-sdr) last changed on
  2025-01-13. The [weewx-packages one](https://github.com/weewx-packages/catalog/blob/main/packages/sdr.md)
  is 0.100.0 (2026-10-29), needs WeeWX 5.2 or later and Python 3.10 or later, and is tested on recorded
  packets only. Use the second.
- The original GW1000 driver (`gjr80/weewx-gw1000`) and its author's account both returned "not found" on
  2026-12-23. It is the third most used driver on the map (190 stations). A
  [2025 thread](https://groups.google.com/g/weewx-user/c/kM3dSHulejE/m/8UgNRjx6AQAJ) discusses the
  author's absence. Install guides that point there are broken; the Ecowitt gateway driver above is its
  successor.

For a normal user the order is: network gateway first, USB console second, radio stick last.

## 6. The buy, in detail

### Pick: AcuRite Iris 5-in-1, model 01528, $94.99

| Fact | Status |
|---|---|
| Price, stock, seller | Confirmed on the [Walmart page](https://www.walmart.com/ip/55303645). AcuRite's own site asks $148.49 for the same station |
| Reads temperature, humidity, wind speed and direction, rain | Confirmed on the page |
| 433 MHz | Confirmed in the [sensor manual](https://www.acurite.com/cdn/shop/files/06014M-instructions.pdf) and in a [third-party copy of the 01528 manual](https://www.manualslib.com/manual/1006927/Acurite-01528.html); not printed on the 01528 page |
| rtl_433 decodes it | Confirmed in source, protocol 40 |
| weewx-sdr reads it | Confirmed in source, as `Acurite5n1PacketV2`; its test data includes a June 2026 packet |
| Which sensor revision is in the box | Unconfirmed |
| It works with our V4L stick | Unconfirmed until tested |

Other ways to buy it: the
[station with a small display](https://www.acurite.com/products/acurite-irisr-weather-station-with-mini-wireless-display-for-temperature-humidity-wind-speed-direction-and-rainfall-with-built-in-barometer)
at $109.99, or the [sensor alone](https://www.walmart.com/ip/17349111449) at $89.99. For $5 more than the
sensor alone, the pick includes a display to check our numbers against.

What the readings look like:

- Two kinds of message alternate. One has wind speed, direction and rain. The other has wind speed,
  temperature and humidity. No single packet has everything.
- Wind speed moves in steps of about 0.5 mph, and the lowest non-zero value is about 1.1 mph. Direction
  has 16 points. There is no gust reading.
- Rain is a running total in 0.01 inch steps. WeeWX turns it into rain per interval.
- No pressure, UV or light. The display has its own barometer, which is not sent by radio. The wired
  BME680 fills that gap.

What is likely to go wrong:

1. Old software. Linux packages of rtl_433 can be well behind. The V4L stick also needs a recent radio
   library, and rtl_433 must actually load it (see `docs/RTLSDR-V4-AND-PINNING.md` and
   `docs/PI4-TESTBED-DESIGN.md`).
2. The hex and decimal ID mix-up in section 4.
3. A neighbor's AcuRite. These are common in the US. Map the exact ID and never use `*`.
4. The ID may change with the batteries (unknown).
5. Rain that falls while WeeWX is restarting, or when the counter resets, is not counted.
6. Alkaline batteries fade below about -4 °F; AcuRite advises lithium.
7. One stick cannot hear a 915 MHz Davis and a 433 MHz AcuRite at the same time. The test bed takes them in
   turns; running both at once would need a second stick.

### Runner-up: AcuRite Atlas sensor, 06059M, $129.99

It adds UV and light, with an optional lightning detector at $34.99. The page does not state the
frequency; 433 MHz is inferred from rtl_433. Three drawbacks:

- UV is lost today. Current rtl_433 names the field `uvi`
  ([source](https://github.com/merbanan/rtl_433/blob/master/src/devices/acurite.c)), and weewx-sdr's
  Atlas parser still looks for `uv`. The same mismatch affects its Cotech and Vevor parsers. Found by
  reading both sources, not by running them. An older rtl_433 release may still use `uv`; not checked.
- Its rain counter restarts after 5.11 inches. The interval in which it restarts is lost.
- There is an old [phantom rain report](https://github.com/matthewwall/weewx-sdr/issues/127).

### Fallback: AcuRite 06002M, $19.79

Temperature and humidity every 16 seconds. The page does not state the frequency; 433 MHz is inferred
from rtl_433 protocol 40. Do not substitute the 609TXC (no parser) or the 606TX (no humidity).

A middle option is the Notos wind sensor (06008M, $54.99) plus the rain collector (06034M, $27.49):
$82.48, but no wind direction and two IDs to map. The full Iris is better value.

### What to avoid for this test

- AcuRite Optimus: wrong temperature and humidity in rtl_433, no weewx-sdr parser.
- Sainlogic SA8: no parser. Cheap Sainlogic SA6 and SA68 units: protocol unknown.
- Vevor, Ambient, Ecowitt and current La Crosse as sold in the US: 915 MHz, so they do not test 433 MHz.

### What this purchase does and does not prove

It proves the radio-stick path for a US 433 MHz user. It does not cover the most common non-Davis user,
who has an Ecowitt-type station on the network. No stick or band is involved there, so an inexpensive
Ecowitt gateway would be the more useful second test (inferred from sections 2 and 5).

## 7. What our stack must tolerate

- Missing readings. Many stations have no pressure, gust, UV or solar. A thermometer has two readings in
  total. The page must hide what is absent and not show zero.
- Slow and uneven arrival. Send intervals run from 5 seconds to 5 minutes and more, and different
  readings from one station arrive at different times.
- Units. European stations report metric. WeeWX converts, provided each packet states its unit system,
  as weewx-sdr's do.
- IDs that change with a battery. The symptom is silence and not an error, so the stale-data warning
  must be clear.
- Neighbors' stations, on any stick with a loose sensor map.
- Counters that restart. AcuRite Atlas wraps at 5.11 inches, the 5-in-1 at about 164 inches.

### Points in `docs/INTERFACES.md` that a common station would strain

Reported only; that file was not changed.

| # | What the contract says | What a common station does | Effect |
|---|---|---|---|
| 1 | A station is live if data is newer than `max(30, 3 x loop_interval_s)` | The Iris sends every 18 s, so the limit is 54 s | About three missed bursts read as "offline" |
| 2 | Consumers are tested at a 60 s archive interval only | WH1080 (48 s), AcuRite 899 (60 s) and EMOS (61 s) barely fit in a minute | Some records lack fields, or are missing altogether (inferred). Slow stations need 300 s, which consumers are not tested at |
| 3 | `ttl_default` is 300 s | Netatmo data is 5 minutes old by design, and an Ecowitt air-quality sensor sends every 10 minutes | Values flicker in and out unless the per-key `[[ttl]]` is raised |
| 4 | `radiation` is solar irradiance and never lux | Fine Offset and Ecowitt sensors measure light; the W/m² figure is a conversion. Atlas gives only lux | Strictly read, the most common non-Davis family breaks this line. It needs a wording decision |
| 5 | `rainRate` is instantaneous | Many stations send no rate, and WeeWX derives it from the last 15 minutes of rain | Rate rises and falls late |
| 6 | `windGust10` | In practice Davis only | Must stay optional |
| 7 | `barometer` | Absent on most radio sensors. A BME680 gives station pressure | WeeWX can derive sea-level pressure if the altitude is set |
| 8 | Clock right to about 1 s | A Raspberry Pi 4 or 400 has no battery-backed clock | Wrong times after a power cut until the network is up (inferred) |

Wind direction at calm is not a problem: the 5-in-1 sends one with zero wind, and WeeWX blanks it by
default. Several sensors that make up one station also fit the contract.

## 8. Gaps and follow-ups

Not established:

- Household share in any region, and anything solid for East Asia, Africa and the Middle East.
- Amazon rankings, and Tempest's frequencies outside North America.
- Whether the AcuRite 5-in-1 keeps its ID after a battery change.
- Any of this on real hardware.

Possible follow-ups, none started:

1. Add Australia to our Davis driver. `rtldavis.py` accepts only `US`, `NZ` and `EU`. The
   [Go receiver's README](https://github.com/lheijst/rtldavis) covers what was known of the Australian and
   New Zealand hop lists in 2019, and the `nickr01/rtldavis` fork added Australia. It needs a tester there.
2. Report the `uv`/`uvi` mismatch to weewx-packages, after confirming it by running a packet through.
3. Decide the wording for `radiation` from light sensors (row 4 above).
4. Test an archive interval of 300 seconds with the dashboard.
