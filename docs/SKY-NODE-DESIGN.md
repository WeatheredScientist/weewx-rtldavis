# Design: the sky and lightning node (winter 2027)

**Status:** Accepted (owner, 2027-01-01) as DEC-0283 (S259, Opus 5.6). Nothing is built or tested. One sky sensor is ordered; the acceptance
approves no other purchase.
**Settled before this page:** the sky sensor, and that it gets no heater (DEC-0282, as amended).
**Tracker:** eaglehunt-ops#110. The dashboard's half is its `docs/reference/sky-state-instrumentation-2027.md`.

**Recommendation:** one plastic box on its own short pole, run from a rechargeable battery that is swapped by hand a few times a year. No solar
panel, no heater, no wire to the house. A small Wi-Fi board inside reads the sky every minute and sends every ten minutes. It sends a lightning
strike at once. For the bench test the Pi 400 only receives and stores the readings; the box itself stands outside from the first day.

**How sure this is:** chip and board facts come from datasheets, schematics and maker pages read on 2027-01-01 (§11). The battery life is
arithmetic, not a measurement. Distances, pass marks and the box are our judgment.

## 1. What it must do

| | Need |
|---|---|
| Sky | one raw reading a minute of the sky overhead, day and night; good enough to tell clear from overcast |
| Lightning | each strike with the chip's distance estimate, within about a minute; few false strikes |
| When it cannot tell | "no reading", never a guess (`docs/PRINCIPLES.md` §2) |
| Power | no house power; no battery visit more often than every three months |
| Production | nothing added to the WeeWX that runs the station, and no change to the station's mast |

Not in it: pressure, air quality (its own node, eaglehunt-ops#470), a camera.

## 2. One box or two?

**One.** Two boxes were on the table because the lightning chip's datasheet names inductor-based DC-DC converters as a source of false strikes, and
many solar chargers and supplies are such converters. A plain battery with a linear regulator has none, and neither does a box with no heater.

Two noise sources are left: the Wi-Fi transmitter and the controller board.

- The lightning board sits at the far end of the box from the controller: at least 6 inches, a starting figure. No tested distance was found. One
  builder who packed the two close together called it a bad idea.
- Wi-Fi is off except for a few seconds every ten minutes. A strike reported while it is on is stored with that mark and not counted.
- **If the bench still shows false strikes,** the lightning board moves to its own small box on a cable of about 3 feet. Nothing else changes.

The box is plastic: metal would shield the lightning antenna and change its tuning. So the antenna is tuned inside the finished box, on its pole.

## 3. Power

### Why no solar panel

- The common charging boards contain the kind of converter we must avoid.
- Lithium-ion cells must not be charged below freezing (the pack in §10: 32 to 113 °F). A winter node would need a charger that knows that.
- It is another part outdoors that can fail, to save a few battery swaps a year.

### The budget

| Draw, averaged | mA | From |
|---|---|---|
| Controller asleep | 0.10 | maker: 0.07 measured, 0.10 as a guide |
| Lightning chip listening | 0.07 | datasheet, with its regulator on, as this board wires it |
| Waking each minute to read the sky | 0.15 | our estimate: 0.6 s awake or dozing |
| Sending every 10 minutes | 0.43 to 1.08 | our estimate: 2 to 5 s at 130 mA |
| **Total** | **0.76 to 1.41** | 18 to 34 mAh a day |

| Battery, counting only 70% of its label | Days |
|---|---|
| 6,600 mAh | 137 to 254 |
| 10,050 mAh | 208 to 387 |

**So: about 4 to 8 months, or 7 to 12.** The 30% held back is for cold, age and the last part of the charge the regulator cannot use.

### Three things would ruin it

| Mistake | Total | 6,600 mAh lasts |
|---|---|---|
| Leaving the lightning board's red power light on. It takes about 0.75 mA, ten times the chip. Remove the light or its resistor (R5) | 2.2 mA | 89 days |
| Leaving the sky sensor powered between readings | 3.4 mA | 57 days |
| Sending every minute | 11 mA | 17 days |

- The battery is charged indoors. With a second pack, a swap takes a minute and loses almost nothing.
- **Never put plain (non-rechargeable) batteries on the controller's battery plug:** its USB charger would try to charge them.
- The node reports its battery voltage with every send. An alert at 3.6 V leaves time to swap.

## 4. Electronics

| Part | Choice | Why |
|---|---|---|
| Controller | Adafruit ESP32 Feather V2, the version with an antenna plug (5438) | its regulator, AP2112K, is linear; the maker measured 0.07 mA asleep; it can switch off power to its sensor plug; it reads its own battery |
| Sky | Waveshare 13461 | ordered (DEC-0282) |
| Lightning | DFRobot SEN0290 | the same two-wire connection as the sky sensor, and it brings out the chip's interrupt pin |

- **Check the regulator on arrival.** Adafruit says parts shortages may put a different one on the board.
- **Cheaper boards were passed over for a reason.** DFRobot's $6.90 FireBeetle C6 lists a linear regulator on its first version and a DC-DC converter on a
  later one. Seeed does not say what its XIAO uses. The two Heltec boards on order have other jobs.
- **The two sensors use separate data lines.** The sky board ties its data lines to its own supply, so when it is switched off it would hold shared
  lines down and silence the lightning chip.
- **Power the sky board from 3.3 V.** It works from the switched sensor supply. At 3.3 V its regulator passes slightly less to the sensor, which
  accepts 2.6 to 3.6 V.
- **Wire the lightning board's interrupt pin.** It wakes the controller, and it is the only way to tune the antenna.

## 5. Box and pole

- **Box:** light-colored plastic, rain-tight, about 8 x 5 x 3 inches, with a second roof above it for shade. The second roof has a hole that keeps the
  sensor's view open.
- **Sky sensor:** its metal can goes through a small plastic cable gland in the lid, with no glue near the opening. The rim of the can stands a
  little above the gland, so that no cup of water forms around it. Nothing covers it.
- **Tilt:** the whole lid leans about 10 degrees north. This keeps the June sun out of view and lets water run off.
- **View:** nothing within 45 degrees of where it points: no branch, wire, roof or rim. Allow for summer leaves.
- **Water:** a drain hole at the lowest point and a breathing vent on the underside. One builder's box filled with water until he drilled a drain.
- **No coating on the sensor's opening.** A water repellent would change what it reads.
- **Pole:** its own, not the station's mast, at about 5 to 6 feet: easy to reach for a swap and to wipe, and above the snow. Height gains the sky sensor nothing.
- **Away from** the house wiring, motors, screens and power lines, for the lightning chip. Inside Wi-Fi reach, which decides more than anything else.

**The spot is the owner's choice, after two checks:** the controller's Wi-Fi signal read on the spot, and a photo taken there with the phone leaning
10 degrees north of straight up.

## 6. What the node does

1. **Every minute:** switch on the sky sensor, wait 0.4 s (the datasheet needs 0.25 s, plus 0.14 s to settle), read the sky and the sensor's own
   temperature, switch it off, keep both in memory, sleep.
2. **Every ten minutes:** join Wi-Fi, send everything not yet confirmed, sleep. Each reading carries a number and the node's own count of seconds.
   The receiver works out the time when it first arrives, so the node needs no clock, and a repeat is never stored twice.
3. **If a send fails:** keep the readings and try at the next one. Memory holds 12 hours; after that the oldest go first. After six failures in a
   row it tries once an hour, so that a stopped receiver does not empty the battery.
4. **On a strike:** wake, read the type and distance, send. At most one send a minute, and 20 an hour; the rest wait for the next one.
5. **On noise:** signals the chip itself calls man-made are counted during the bench test and masked afterwards, because each one wakes the controller. If noise
   wakes it more than 30 times in an hour, the node stops listening for an hour and says so. That hour counts as "not listening", not "no lightning".
6. **After every power-up:** tune the antenna first, then calibrate the chip's two clocks. The chip forgets both when it loses power.

The program is our own, small, and lives in this repo. ESPHome reads both chips, but we found no setting that keeps ten minutes of readings through
deep sleep, and sending every minute empties the battery in weeks.

The Wi-Fi password is stored in a box outdoors, where it can be stolen. So the node goes on the devices' network with a password of its own, and one
rule lets it reach its receiver's single port (heartofgold, ops#110). The password never enters this repo.

## 7. Where the readings go

**Bench:** a small receiver on the Pi 400 writes each message to a file there. It needs no WeeWX and no database, and nothing is connected to
the Pi's pins. It starts only after the Pi's reception test ends, and is not touched during a scored test.

**After the bench:** the same receiver, as its own small service next to the production database, with a key that can only write. It is not a part of
the station's WeeWX: a fault in a new sensor must not stop the weather record. It writes its own measurement and never touches the
station's. A deploy, and asked for as one.

| Stored | |
|---|---|
| Each minute | sky temperature, sensor temperature, the sensor's error mark, as read |
| Each strike | time, distance, strength, whether Wi-Fi was on |
| Each send | battery voltage, signal strength, restarts, noise counts, minutes not listening |
| Each change | part, view angle, emissivity setting, tilt, spot, lightning settings, date |

Air temperature and humidity are not measured again: the station records both every minute, and the two are matched by time. Field names and units
are the dashboard's, set on 2027-01-01 (ops#110). The bench file keeps the chips' raw values; the names apply when the database does.

**The rule for "no reading"** is the dashboard's too, and is never stored with the raw values. The bench tests this starting point, changed on the dashboard's
advice before any data. No reading when:

- the sensor reports an error, or the newest reading is over 25 minutes old (one missed send);
- it rains, and for 60 minutes after;
- the sensor is within 2 °F of the dew point, or of the frost point below freezing;
- the sky reading is within 2 °F of the sensor's own temperature and moves less than 0.5 °F in 10 minutes. These two numbers are a guess.

The report gives the cost of each part separately, so that a part which catches nothing can go.

## 8. Bench test and pass marks

Written before any data. Four weeks outside on battery, in the finished box, near the house. Changing a mark after data arrives needs the
owner's yes and a note here.

| # | Question | Pass |
|---|---|---|
| S1 | Does it read right? | held close above stirred ice water, seeing nothing else: within 3 °F of 32 °F |
| S2 | Does it tell clear from overcast? | over at least 3 clear and 3 low-overcast nights, by two airports' reports and a satellite check for high cloud: the middle clear reading, taken as sky minus air, is at least 18 °F (10 °C) colder than the middle overcast one |
| S3 | Does water leave? | five drops in the opening, above 40 °F, tilted: right again within 60 minutes |
| S4 | Does real weather leave? | after rain, dew, frost or ice: right again within 3 hours of the rain's end, or of sunrise above freezing, in 4 of 5 cases |
| S5 | Do we know when it is wrong? | the §7 rule catches at least 90% of the wet or iced minutes we can identify |
| S6 | Is enough left? | a usable reading in at least 60% of night minutes, and in at least 50% on clear and on overcast nights each. Also reported with rain left out |
| P1 | Battery | measured use gives at least 90 days |
| P2 | Delivery | at least 98% of minutes arrive |
| L1 | Antenna | tuned within 3.5% of 500 kHz, in the finished box |
| L2 | False strikes | at most 2 a week with no satellite-seen lightning within 50 miles |

- **S4 and S5 need dew, frost and ice, and the weather decides when.** If four weeks bring fewer than five cases, the test runs on until they do.
- **S6 is the mark the no-heater choice rests on.** Dew favors clear nights, but humid air comes with cloud: in the dashboard's
  check of 227 days, the dew and rain rules alone left 94% of clear night minutes and 74% of overcast ones. A sensor colder than the air leaves fewer.
- **Winter cannot show that it detects lightning,** because there is almost none. It is the best time to count false strikes. Detection (L3) is
  reported after the first spring storms and is not a mark until then: of the hours with satellite-seen lightning within 10 miles, in how many
  did the node report a strike?
- **The satellite check is free and has no bill:** NOAA's GOES-19 lightning files (`GLM-L2-LCFA`) are open to read without an account.

| If it fails | Then |
|---|---|
| S3 or S4 | a thin polyethylene film, tested the same way; then the 12 degree part (DEC-0282). Both can still collect dew |
| S5 or S6 | the owner decides: accept the gaps, or a better sensor as a replacement |
| P1 | send every 20 minutes, then the larger battery |
| P2 | the outside antenna, then another spot |
| L2 | the second small box (§2), then leave lightning out. The sky sensor goes on alone |

## 9. Order of work

| Step | What | Waits for |
|---|---|---|
| 1 | The owner accepts this page | done 2027-01-01 (DEC-0283) |
| 2 | The parts in §10 | the owner |
| 3 | The node's program and the receiver (`skynode/`), with tests on made-up readings | written; the board's part has never run |
| 4 | On a desk over USB: both sensors answer, S1, the sleep current | parts |
| 5 | Wi-Fi reading and photo at the spot; box closed and tuned | step 4 |
| 6 | The four-week bench test | step 5; the Pi 400 free of its reception test; heartofgold's word on the network |
| 7 | Field names with the dashboard | during step 6 |
| 8 | Its final spot, and the receiver beside the production database | the marks, and the owner's yes |
| 9 | Lightning detection reported | spring storms |

## 10. What it would cost

Prices on 2027-01-01, before shipping. **Nothing here is approved.**

| Part | Price |
|---|---|
| Adafruit ESP32 Feather V2 with antenna plug (5438), in stock | $19.95 |
| DFRobot SEN0290 lightning board | $21.90 |
| Battery: Adafruit 6,600 mAh (353) or 10,050 mAh (5035). **Both out of stock** | $24.50 or $29.95 |
| Box, gland, vent, antenna, pole and clamps. The antenna needs a w.FL plug, which is not the common u.FL | about $40, a guess |
| **Total** | **about $110** |

- The lightning board can wait. The sky test needs the other parts, and lightning can only be proven in spring.
- The larger battery's sheet allows use from -4 to 140 °F. Any substitute needs its own protection circuit, the same plug with the same polarity, and
  a cold limit at or below -4 °F.

## 11. Sources and limits

**Read for this page:** the AS3935 datasheet of 2026-08-07 (pages 17 and 30 to 36), DFRobot's SEN0290 schematic V1.0, the MLX90614 datasheet, Waveshare's 13461
schematic, Adafruit's pages for 5438, 353 and 5035 and its Feather V2 power and pinout guides, DFRobot's and Seeed's board pages, distributor listings for
the AP2112K, and NOAA's GOES listing on AWS (the lightning files were there for the same day).

**Not known:**

- How long water, dew or ice stays in the sensor's opening. No report was found either way; §8 is there to find out.
- How close a Wi-Fi board may sit to the lightning chip. Only one builder's remark was found.
- Real current of this set of parts. Step 4 measures it, before the box is closed.
- Whether Wi-Fi reaches a spot with a clear view.
- Whether the sky board's connector is low enough for the can to pass through the gland. Look when it arrives.
- Thin high cloud, and the gap between clear and overcast on a humid summer night (DEC-0282). A winter bench cannot answer either.
