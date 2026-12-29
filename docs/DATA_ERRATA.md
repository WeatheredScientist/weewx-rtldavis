# Data Errata — weewx-rtldavis

**Status:** Source of truth for *known-bad observations* · Append-only · Governed by
[DEC-0025](DECISIONS-0001-0099.md#dec-0025--known-bad-data-preserve-and-flag-never-delete)

This log records observations we *know* are wrong (sensor/RF glitches, decode faults) — what the
value was, why it's wrong, what the corrected value is, and how far the bad value propagated. We
**never delete** a bad observation; we preserve it and flag it. This mirrors how observational
networks (WMO, NOAA MADIS) handle suspect data: keep the raw value, attach a quality assessment.

## Why a bad reading has more than one "correct" answer

A single glitch can be the right answer to one question and the wrong answer to another. Reconciliation
is not about picking a winner — it's about **preserving the mapping** so each question still resolves:

| Question | Honest answer | Where it lives |
|---|---|---|
| What did the receiver decode? | the bad value | our raw `weewx.log` — an immutable fact about the *system* |
| What did we broadcast? | the bad value | downstream networks (Weather Underground, CWOP→MADIS) — **immutable, external** |
| How much *actually* happened? | corrected value | physical reality |
| What is our *best estimate*? | corrected value | our WeeWX archive + InfluxDB (the dashboard's source) |

## Three layers

1. **As-transmitted** — never mutated. Our raw log + the copies already sent to external networks.
2. **This errata log** — the reconciliation bridge: the bad value, cause, correction, and how far it spread.
3. **Corrected best-estimate** — what our archive / InfluxDB / totals should read. Corrected = raw with
   errata applied. We **never fabricate** a value. Per [DEC-0032](DECISIONS.md) the corrected value is
   the *known* one where we have positive evidence (e.g. rain bracketed by zeros → `0.0`, a fact), and
   **NULL** wherever the true value is genuinely unknown (an honest gap). [DEC-0006](DECISIONS.md)'s
   null-on-rejection rule governs the **runtime filter** — what the driver emits when it rejects a live
   reading — and is not a constraint on retrospective correction. In InfluxDB a corrected point also
   carries a sparse **`rain_qc`** flag, so the correction is visible in the data itself, not only here.

## Correction status legend

- **local-archive:** the WeeWX SQLite archive (`weewx.sdb`) — our editable source of truth.
- **influxdb:** the line-protocol series the dashboard reads — editable, separate from the archive.
- **external:** copies already sent to Weather Underground / CWOP → NOAA MADIS — **immutable** (we cannot
  retract them; this log is the only reconciliation).

---

## Entries

### ERR-0001 — 2026-07-04 phantom rain (+1.28")

| Field | Value |
|---|---|
| **Observed (bad)** | `rain = 0.64"` at 07:04 UTC **and** 07:05 UTC (03:04 + 03:05 EDT) — a **+1.28" phantom** at ~3 AM. July 4's recorded day total was **1.84"** (= 1.28" phantom + 0.56" genuine evening rain). |
| **Corrected** | `rain = 0.0` for the two 3 AM records. Corrected July-4 day total = **0.56"** (the genuine rain is untouched). *(Amended S36: was `NULL` from 2026-07-05 to 2026-07-12. Now `0.0` per DEC-0032 — the records are bracketed by zeros, so "no rain" is a **known fact**, not a guess, and `NULL` understated our knowledge. Day total is identical either way.)* |
| **Actual weather** | No rain at 3 AM (the two records are bracketed by zeros). The day's **real** rain — **0.56"**, distributed in ≤0.05" increments over ~20:31–22:39 EDT — is genuine and preserved. |
| **Root cause** | [DEC-0021](DECISIONS-0001-0099.md#dec-0021--rain-counter-glitch-filter-the-false-rain-fix) rain-counter RF glitch. The driver logged `rain counter wraparound detected rain_count=-64`; the **old** wraparound handler unconditionally added 128 → +64 tips → +0.64" per record, recorded across two archive intervals. |
| **Why the filter didn't catch it** | This event is what **inspired** the DEC-0021 fix — the fix was written and deployed *after* 2026-07-04. The buggy handler was live at 03:04. The filter now nulls any such delta going forward (verified live; 0 further glitches to date). |

**Propagation & correction status:**

- **local-archive:** ✅ **applied 2026-07-05, amended 2026-07-12 (S36)** — originally
  `UPDATE archive SET rain=NULL WHERE dateTime IN (1783148640, 1783148700)`; S36 re-applied as
  `rain=0.0` (DEC-0032), then `weectl database rebuild-daily --date=2026-07-04`. Verified: July-4
  daily rain 1.84" → **0.56"** (unchanged by the NULL→0.0 amendment; both sum identically). Backups:
  `weewx.sdb.bak-err0001-20260705-165813`, `weewx.sdb.bak-err0002-20260712-160724`.
- **influxdb:** ✅ **applied 2026-07-12 (S36)** — `rain_in = 0.0` written at both timestamps on series
  `record,binding=archive`, plus a sparse **`rain_qc = 1`** flag at each corrected point (DEC-0032).
  Verified: InfluxDB's July-4 total 1.84" → **0.56"**, now matching the archive exactly; no `rain_in`
  point anywhere in history exceeds 0.3". *(The earlier "no `influx` CLI on the NAS" blocker was
  false — there is one inside the `influxdb` container, and the HTTP API works with the `proxy.env`
  token.)*
- **external:** ⛔ immutable — **confirmed present** in the Weather Underground record (the PWS history
  for 2026-07-04 shows 0.64" @ 03:04 → 1.28" @ 03:09, then flat, day total **1.84"**; our archive now
  reads 0.56" — the 1.28" divergence is exactly this phantom). Almost certainly also
  ingested by **NOAA MADIS** via CWOP: MADIS/CWOP QC concentrates its consistency/buddy checks on
  temperature, dew point, pressure and wind — **precipitation is barely quality-controlled** (rain is
  genuinely patchy and hard to spatially validate), and 0.64"/5-min, while extreme, is not *grossly*
  impossible, so a jump-then-flat accumulation reads as legitimate rain. Treat as in the external record.

**rainRate — corrected 2026-07-12 (S36), a SECOND pass.** The first S36 correction fixed `rain` and
missed `rainRate`: they are **separate fields decoded from separate ISS messages** (rain counter =
type 0xE; rain rate = type 0x5, from `time_between_tips`), so nulling the accumulation left the rate
standing. 17 archive rows (07:04–07:20 UTC) carried a phantom rate peaking at **4.736 in/hr** with
`rain = 0.0` throughout — a rate that, sustained, implies ~1.15" that never accumulated. All set to
`0.0` in the archive (+ `weectl rebuild-daily`) and in InfluxDB (+ sparse `rainRate_qc = 1`). Daily max
rainRate for 2026-07-04 is now **1.482 in/hr**, which is the genuine evening rain. *Found by the owner
looking at the public dashboard — the fix had to be checked at the consumer, not just at the source.*

**⚠️ OPEN — the rate's 15-minute hold is NOT yet explained (S37).** A single corrupt packet explains one
bad reading. It does **not** explain ~16 minutes of a *stable* rate (raw tip-interval drifting only
~7.6 s → 9.6 s). Random per-packet corruption would scatter; this holds steady, then stops. That shape
resembles the **Davis rain-rate timeout** (the ISS holds a computed rate ~15 min after tips, then
resets), which would imply the ISS itself held a non-zero rate state — something our
spurious-frame model (DEC-0033) does not account for. It happened at the *exact* timestamps as the
counter corruption, twice, so the two almost certainly share a cause. **Do not guess it; investigate.**
The `debug_rtld = 2` capture now running will record the raw type-0x5 frames if it recurs.

**Lesson (2026 is a learning year):** the rain counter is the highest-risk field for RF glitches, and
downstream rain QC will not save us — our own filter is the only guard. Watch for the same pattern in
cold-weather failure modes (sensor freeze / stuck counters) we have not yet designed for.

---

### ERR-0002 — 2026-05-25 phantom rain (+1.28")

| Field | Value |
|---|---|
| **Observed (bad)** | `rain = 1.28"` in the single archive record at **2026-05-26 03:22 UTC** (= **2026-05-25 23:22 EDT**, epoch `1779765720`). |
| **Corrected** | `rain = 0.0` (DEC-0032). Corrected local-day (2026-05-25) total = **0.06"**; was **1.34"**. |
| **Actual weather** | No rain. The phantom is **completely isolated**: every archive minute for ±20 min around it reads exactly `0.0`. The day's genuine rain was **0.06"** of trace, elsewhere in the day. |
| **Root cause** | Same RF failure class as ERR-0001 — a rain-counter bit-flip that **passes CRC**. 1.28" = 0.01" × **128** → a clean **bit-7** flip (ERR-0001 was 0.64" = 0.01" × 64, a bit-6 flip). |
| **Why the filter didn't catch it** | **It predates every guard we have.** Verified in git: the driver's `rain_delta_tips` filter *and* the StdQC `rain = 0, 1.0` backstop were introduced in the **same** commit (`be72832`, S18/DEC-0021, 2026-07-04) — over five weeks *after* this event. On 2026-05-25 the rain field had **no decode filter and no StdQC bound at all**, so a 128-tip bit-flip had nothing standing between it and the archive. (The later 1.0" bound would have caught this 1.28" flip had it existed; it was ERR-0001's 0.64" bit-6 flip that exposed 1.0" as too loose, which is why S36 tightened it to 0.3".) |

**Provenance:** found 2026-07-12 by an InfluxDB full-history sweep during dashboard session S69, which
flagged it as an unlogged third phantom. Independently re-verified in weewx S36 against both InfluxDB
and the SQLite archive before any correction was applied. A full-history sweep of **both** stores finds
**exactly three** implausible rain points ever: this one, plus ERR-0001's two.

**Propagation & correction status:**

- **local-archive:** ✅ **applied 2026-07-12 (S36)** — `UPDATE archive SET rain=0.0 WHERE dateTime =
  1779765720`, then `weectl database rebuild-daily --date=2026-05-25` (**note the LOCAL date** — the
  record is 03:22 *UTC*, which is the previous evening in EDT; rebuilding 2026-05-26 would have left
  the daily summary stale). Verified: local-day total 1.34" → **0.06"**. Backup:
  `weewx-data/archive/weewx.sdb.bak-err0002-20260712-160724`.
- **influxdb:** ✅ **applied 2026-07-12 (S36)** — `rain_in = 0.0` + sparse `rain_qc = 1` flag on series
  `record,binding=archive`. Verified against the daily aggregate.
- **external:** ⛔ **immutable** — almost certainly present in the Weather Underground and CWOP → NOAA
  MADIS record, on the same reasoning as ERR-0001 (MADIS barely quality-controls precipitation). Not
  retractable; this entry is the only reconciliation. **This is the harm the v2.0.4 deploy exists to
  stop:** every glitch that reached an external network before 2026-07-12 is permanent.

**rainRate — corrected 2026-07-12 (S36), same second pass as ERR-0001.** 16 archive rows
(03:22–03:37 UTC) carried a phantom rate peaking at **4.216 in/hr** with `rain = 0.0` throughout
(~0.98" implied, never accumulated). Set to `0.0` in the archive (+ `weectl rebuild-daily --date=2026-05-25`,
the LOCAL date) and in InfluxDB (+ sparse `rainRate_qc = 1`). Daily max rainRate for 2026-05-25 is now
**0.039 in/hr**. Same open question as ERR-0001 about the 15-minute hold. Backup:
`weewx.sdb.bak-rainrate-*`.

**Lesson:** two of the three phantoms fired in the small hours (03:04 and 23:22 local) — consistent
with the nocturnal clustering noted for the humidity glitches (DEC-0029). Nothing about the rain
counter is special; it is simply the field where a single bit-flip is most *visible*, because rain is
a monotonic accumulator and a bad tip never averages out.

---

## ERR-0003 — 7h18m data gap (weewx froze), backfilled from the WeatherLink→WU path

**Window:** 2026-07-12 23:54 → 2026-07-13 07:11 EDT (7 h 18 m) · **Logged:** 2026-07-13 (S37)
**Cause:** not a sensor or decode fault — a **software freeze**. See [DEC-0036](DECISIONS.md).

| | |
|---|---|
| **What happened** | weewx's main thread blocked on a pipe at 23:53:45 and never resumed. Both processes stayed alive, the container still reported "Up", no error and no traceback was ever written. The last archive record is `2026-07-12 23:53:00`; the next is `2026-07-13 07:12:00`. **Zero** records in between (~438 one-minute records missing). |
| **Detected** | `weewx_monitor.py` emailed at **00:15** — 22 min after the freeze. The monitor worked. The outage ran long only because it was overnight. |
| **Was anything cached?** | **No.** weewx never read a loop packet during the window, so nothing was buffered and nothing was lost in the restart — the data was never captured at all. Uploads (WU rapidfire, CWOP, Influx) did not run either. |

**Correction applied — backfilled, with different provenance.** The same ISS was also being received by
the co-located **Davis WeatherLink Live** console, which uploads to Weather Underground independently of
us. We pulled that window back from the WU PWS history API and inserted it:

- **weewx archive DB:** 29 records, `interval = 15` (**not** our usual 1 — recorded honestly, because
  these are 15-minute observations, not our 1-minute cadence). Daily summaries rebuilt for 2026-07-13.
- **InfluxDB:** 29 points, each carrying an in-band **`backfill = 1`** flag (the [DEC-0032](DECISIONS.md)
  `rain_qc` pattern), so the dashboard can mark them without keeping a parallel list.
- DB backed up first: `weewx.sdb.bak-S37-preBackfill-*`.

**What the backfilled data is, precisely:** the same physical ISS, seen by a **different receiver**, at a
**coarser cadence**. It is not our RTL-SDR path. Anyone analyzing this window must know the resolution
differs — hence the flag and this entry.

**Conditions during the gap (why the loss is small):** dry (`precipTotal` flat at 0.0 across the whole
window, owner-confirmed no rain), dead calm (`windSpeed = 0` on all 29), overcast-free nocturnal cooling
66 °F → 61 °F with humidity 82 % → 91 %. A smooth, featureless night — the 15-minute cadence loses very
little. CWOP/NOAA-MADIS will not accept retroactive data, so that gap is permanent and external.

---

## ERR-0001 (amendment) — the correction did not propagate to the derived cumulative fields

**Logged:** 2026-07-13 (S37) · **Found by:** eaglehunt-dashboard S70 handoff (they verified it and
correctly declined to patch our store themselves)

ERR-0001 corrected the *primary* rain fields (`rain`, `rainRate`) for the 2026-07-04 phantom. It did
**not** recompute the fields **derived** from them. Cumulative fields do not self-heal — a running total
absorbs a bad tip permanently.

| local day 2026-07-04 | before | after |
|---|---|---|
| `sum(rain_in)` (primary) | 0.56″ | 0.56″ — was always right |
| `max(dayRain_in)` | **1.84″** | **0.56″** |
| `max(rain24_in)` | **1.84″** | **0.56″** |
| `max(hourRain_in)` | **1.28″** | **0.47″** |

`1.84 − 0.56 = 1.28` — precisely the phantom, carried to local midnight. The dashboard flagged
`dayRain_in`; auditing the rest found **`rain24_in` and `hourRain_in` were wrong too** — and
`hourRain_in`'s entire 1.28″ *was* the phantom. The corrected `hourRain_in` peak of 0.47″ is the real
evening storm (20:31–22:39), which is physically sensible; 1.28″ in one hour was not.

**Fix applied (S37):** all three fields recomputed from the corrected `rain` series in the **SQLite
archive** (the system of record, verified to agree with InfluxDB at 0.56″) and rewritten in InfluxDB for
every existing point across 2026-07-04 00:00 → 2026-07-05 06:00 local — a window wide enough to cover
all three rolling lookbacks (daily, 24 h, 1 h). 5,394 points rewritten in place (same measurement, same
`binding=archive` tag, same timestamps), so no duplicate series was created. The operation is idempotent.

These fields are **not** in our archive schema and are **not** produced by our driver — weewx derives
them via XTypes by summing `rain` over a trailing window, and the influx uploader froze those
computations into the bucket. `rain` in SQLite is now correct, so they compute correctly going forward;
only the historical InfluxDB snapshots were stale.

**The general rule this earns — see [DEC-0037](DECISIONS.md):** *a retrospective correction to a primary
field must be propagated to every field derived from it.* Correcting `rain` and stopping there left
wrong data in an infinite-retention bucket for eight days, in the field a reader would most naturally
reach for as "the daily total."

---

## ERR-0001 + ERR-0002 — independently corroborated by the WeatherLink console (S48)

**Logged:** 2026-07-25 (S48) · **Source:** dashboard S76 reconciliation, filed here as issue #48

An external cross-check confirms both corrections were **right**. Reconciling the WeatherLink Live
console's install-to-date total (7.26″ since May 1, owner-confirmed) against the corrected archive
(6.11″ since May 19) leaves 1.15″, which decomposes to ≈0.79″ of real May 1–18 rain (ERA5 at station
coords) plus ≈0.35″ lost to early-archive capture gaps — **residual 0.01″**.

The books balance *only* if the console excludes the 2.56″ we corrected (ERR-0002's 1.28″ +
ERR-0001's 2 × 0.64″). Had the console logged the same tips, implied May 1–18 rainfall would be
**−1.41″** — impossible. This is what both root causes predict: ERR-0001 was our own wraparound
handler adding 128 to a logged `rain_count=-64`, ERR-0002 a bit-7 flip passing CRC — faults strictly
downstream of the shared RF broadcast, which a console decoding its own copy could never reproduce.

**Does not bear on [DEC-0042](DECISIONS.md)** (the phantom *rainRate*), which is a separate class:
33 `rainRate_qc` points carrying `rain = 0.0` throughout, contributing 0″ to any total. See DEC-0042's
"Challenged and upheld (S48)" note — the two flags are independent by design (INTERFACES §2).

---

## ERR-0004 — 2026-07-27 phantom 39 mph wind gust (calm afternoon)

| Field | Value |
|---|---|
| **Observed (bad)** | `windGust = 39 mph` (windGustDir 209°) in the single archive record at **2026-07-27 18:56:00 UTC** (14:56 EDT, epoch `1785178560`); `windSpeed = 2.87 mph` (the interval mean, contaminated by the same ~1 sample at 39). New all-time max on record at the time (prior real peak: 24.0 mph, 2026-07-04). |
| **Corrected** | `windSpeed`, `windDir`, `windGust`, `windGustDir` → **NULL**, plus the derived `ET`, `appTemp`, `windrun` (DEC-0037). NULL, not a substituted value: calm brackets don't *prove* a max/mean the way zero brackets prove rain (DEC-0032 — never fabricate). The true gust that minute was ~2–3 mph, but that is inference. |
| **Actual weather** | Dead calm. Every surrounding minute 18:30–19:30Z: gust 0–5 mph, mean ≤ 2.9 mph. KMQS (~12 mi reference): 6 kt, no gusts flagged anywhere 17:15–21:15Z. A 39 mph sheltered gust implies ≈105 mph in the open per the dashboard's DEC-0095 shelter factor — nothing remotely near it occurred. |
| **Root cause** | The DEC-0033 failure class, caught red-handed at frame level: during an `rxCheckPercent` collapse to **13.2%**, one multi-bit-corrupt-but-CRC-valid frame carried `humidity_raw 2b32 → 59a9` (56.2% → 144.9 %RH, **rejected by SensorQC bounds**) *and* the wind byte that decoded to 39 mph. Same 8-byte frame: the humidity rejection was positive proof of corruption, and the wind field of that proven-corrupt frame was still trusted. The frame was also the last decode before a ~3.7-min outage (14:55:51–14:59:34). |
| **Why the filter didn't catch it** | SensorQC checked fields independently. 39 mph = 17.4 m/s is inside the 6410's 0–200 mph spec (bounds pass), and +16.5 m/s from a calm baseline is under the 20 m/s delta cap that was calibrated against high-bit flips (the 201 mph class). Mid-magnitude corruption threads that needle — and a genuine 25–35 mph first squall gust from calm is routine, so tightening the cap can't close the gap. **Fixed properly in v2.0.9: frame-level co-rejection (DEC-0054)** — a bounds failure now nulls every weather field of its frame. A verbatim replay of this frame is in the test suite. |

**Provenance:** found by the owner on the public dashboard hours after publication (like ERR-0001's
rainRate pass — the consumer surface is where these get seen). Externally diagnosed in parallel by
dashboard S149 ([weewx-rtldavis#76](https://github.com/WeatheredScientist/weewx-rtldavis/issues/76),
InfluxDB + KMQS evidence) and an eaglehunt-ops intermediary session (ops#103, log forensics + code-level
cause). Independently re-verified in weewx S52 against `weewx.log` and the driver source before any
correction: every load-bearing claim held.

**Propagation & correction status:**

- **local-archive:** ✅ **applied 2026-07-27 (S52)** — guarded
  `UPDATE archive SET windSpeed=NULL, windDir=NULL, windGust=NULL, windGustDir=NULL, ET=NULL WHERE
  dateTime=1785178560 AND windGust>38` (rows_changed=1), follow-up `appTemp=NULL, windrun=NULL`
  (the archive is the **wview-extended** schema — the derived fields live in the row, DEC-0037),
  then `weectl database rebuild-daily --date=2026-07-27` (local date). Verified: row reads all-NULL;
  day-max gust now **12 mph** (22:55Z, genuine). Backup: `weewx.sdb.bak-err0004-20260727`.
- **influxdb:** ✅ **applied 2026-07-27 (S52)** — point at `record,binding=archive` 18:56:00Z deleted
  (fields can't be deleted individually) and rewritten minus `windGust_mph`, `windGustDir`,
  `windSpeed_mph`, `windDir`, `appTemp_F`, `ET_in`, `windrun_mile`, with sparse **`windGust_qc = 1`**
  and **`windSpeed_qc = 1`** flags (the DEC-0032/DEC-0099 contract). `windchill_F` kept — at 84.8 °F
  it is wind-independent (weewx returns temperature above 50 °F). Verified via the public `/query`
  proxy: 24 fields, both flags present, `max(windGust_mph)` for the local day = 12.
- **external:** ⛔ immutable — published 14:59:34 EDT to **all ten sinks**: Wunderground (PWS *and*
  the 14:55:51 RapidFire packet at the corrupt frame's own timestamp), InfluxDB (now corrected),
  PWSWeather, OWM, CWOP → NOAA MADIS, AWEKAS, Windy, WOW, WOW-BE, Ogoxe. **Unlike precipitation,
  MADIS does buddy-check wind** (temperature/dew point/pressure/wind get the consistency checks), so
  CWOP's copy stands a real chance of being auto-flagged downstream — the first errata event where
  the external network may partially self-correct. The WU/RapidFire and other copies stand.

**Lesson:** the phantom's magnitude sat in the blind spot *between* the bounds check and the delta
cap — and the proof that would have caught it was already computed, in the same function, for a
different field of the same frame. Evidence available at the choke point must be applied to the whole
frame, not per-field (DEC-0054). Also: 14:57–14:59 have no archive rows (the decode outage) — an
honest 3-minute gap, no backfill warranted.

---

## ERR-0005 — 2026-08-02 receiver outage, ~1h45m gap (two segments)

**Window:** 2026-08-02 00:05:05 → 01:50:13 EDT (1 h 45 m 08 s) · **Logged:** 2026-08-02 (S62)
**Cause:** not a sensor or decode fault — an **RF/receiver outage of unestablished origin**, compounded
mid-incident by the monitor's own USB watchdog. Resolved by a full container recreate.

### Structure — not one gap, but two, with brief islands of life

| Segment | Span | Duration |
|---|---|---|
| Gap 1 | 00:05:05 → 00:07:26 | 2 m 21 s |
| *island* | 00:07:26 → 00:08:22 | ~56 s — reception **71%** |
| **Gap 2 (the main one)** | 00:08:22 → 01:23:56 | **1 h 15 m 34 s** |
| *island* | 01:23:56 → 01:24:32 | ~36 s — reception **43%**; PWSWeather, CWOP, AWEKAS and WOW all recovered, so an archive record landed |
| Gap 3 | 01:24:32 → 01:50:13 | **25 m 41 s** |

Approximately **102 one-minute archive records missing**. Reception was `0/21` on every window across
both gaps — a total loss on all channels, not a degradation.

### Timeline of causes

| Time | Event |
|---|---|
| 00:05:03 | Campaign A ticks `swapping B -> D` (gain 207, `-ex 50`); container restarts. Reception → 0 |
| 00:07:26–00:08:22 | Loop data flows again at **71%** — arm D *was* working |
| 00:08:21 | Apparatus declares `ABORT: container did not produce records after swapping to arm D`; restores baseline, drops STOP sentinel |
| 00:08:33 | Restore restarts the container. Reception → 0 and stays there for 75 minutes |
| 00:11–01:10 | Monitor watchdog fires **9 USB unbind/rebind resets**. None restore reception |
| ~01:23 | Owner physically reseats the dongle → ~36 s of reception, then dead again |
| 01:27:17 | Watchdog reset **#10** |
| 01:28:03 | Failure mode **changes**: `rtldavis process is not running` — the binary now exits immediately, retrying every 60 s |
| ~01:33 | Owner removes the LNA (bypass). Reception stays 0 — the LNA was **not** the blocker |
| 01:48:41 | **Full container recreate** (`kill` → `rm` → `run`, v2.0.11, config derived from `docker inspect`) |
| 01:50:13 | Data flows. Stable since — 468 windows, zero faults, through 09:40 |

**Was anything cached?** **No** — same as ERR-0003. weewx read no loop packets during the gaps, so
nothing was buffered and nothing was lost in the restarts; the data was never captured at all. Uploads
(WU RapidFire, CWOP, InfluxDB, and the other seven sinks) did not run either.

### Two findings this incident earns

**1. The abort was CORRECT — checked and cleared (S62).** It first looked like a near-miss of the
DEC-0061 class: the apparatus declared "did not produce records" at 00:08:21 while loop data was
flowing at 71% and a RapidFire record published at 00:08:22. It was not. The health check waits for a
new **archive** record (`Added record` in `weewx.log`), and the log is unambiguous:

| Last archive record before the abort | Next archive record |
|---|---|
| **00:04:20** | **01:24:24** (80 minutes later) |

`HEALTH_TRIES=36` (~180 s) ran its full budget against a genuine absence. RapidFire loop publications
are **not** archive records — the ~56 s reception island was both too short and too late to close a
60 s archive interval and clear the write lag. The DEC-0061 budget arithmetic holds. **The check is
sound and will not spuriously abort campaign B.**

**2. The auto-remediation made things worse.** Nine USB unbind/rebind resets accomplished nothing
across 75 minutes, and reset #10 at 01:27:17 preceded, by 46 seconds, a *new and worse* failure mode in
which the RTL-SDR still enumerated for `rtl_biast` (device found, R820T tuner found, bias-tee command
returning success) while `rtldavis` could no longer claim it for streaming. The stall-recovery loop had
also killed and respawned `rtldavis` ~18 times to no effect. What resolved it was the container
recreate — a strictly larger hammer than anything the watchdog can swing.
**Addressed in [DEC-0065](DECISIONS.md)**: the watchdog now verifies its own remedy, stops after
3 ineffective attempts, and escalates to a human rather than acquiring a bigger hammer. Auto-recreate
was deliberately *not* built — see that decision for why n=1 does not meet the "proven fix" bar.

### Correction status

- **local-archive:** ✅ **applied 2026-08-10 (S71)** — 7 records inserted at `interval = 15`
  (`dateTime` 1785644100–1785649500, i.e. 00:15–01:45 EDT), backed up first:
  `weewx.sdb.bak-S71-preBackfill-20260810-124656`. `weectl database rebuild-daily --date=2026-08-02`
  (local date) run immediately after. **Source: read manually off the WeatherLink/WU history table
  for the station** (owner-supplied) — **both machine paths failed first**: WU's
  `v2/pws/history/all` returned `401 Unauthorized` with the station's own upload key (the same key
  `wxcheck.sh`'s *current-conditions* query uses successfully), and WeatherLink v2's
  `v2/historic/{id}` — tried next, using the `[DavisPressure]` credentials `pressure_service.py`
  itself uses hourly in prod — returned an empty `{}` with a 200 status. Neither credential carries
  historical-read entitlement on this account, even though both work for current-conditions reads;
  the website UI does (a common API-tier split). **A future backfill should expect the same and go
  straight to a manual read** rather than re-trying either API.
- **influxdb:** ✅ **applied 2026-08-10 (S71)** — same 7 points, `record,binding=archive`, each
  carrying the in-band **`backfill = 1.0`** flag (the DEC-0032 `rain_qc` pattern), written via the
  `proxy.env` InfluxDB token (the same token weewx's own uploader writes with — `POST
  /api/v2/write`, HTTP 204).
- **external:** ⛔ unchanged — immaterial, nothing was ever published for this window.

**Conditions during the gap, now characterized:** calm and dry throughout — 76.1°F cooling to
75.5°F, dewpoint 68–70°F, humidity 77–82%, wind ≤1 mph from W/SW, pressure steady 29.97–29.98 inHg,
zero rain, zero solar (fully overnight). A featureless night, same character as ERR-0003's gap.

**Lesson:** the two failure modes were distinguishable in the logs the whole time — `stalled` means the
process runs and yields nothing; `not running` means it dies on start — and telling them apart was what
finally pointed at the container rather than the hardware. But the driver **swallowed the one piece of
evidence that would have shortened this**: `user.rtldavis ERROR err: <generator object
ProcManager.get_stderr at 0x...>` logs the *repr of a generator* instead of iterating it, discarding
rtldavis's actual stderr at the exact moment it was needed. **Fixed S62** (`drain_stderr()`); the
fix is baked into the image, so it lands with the v2.0.12 rebuild, not before.

### Addendum (S63, 2026-08-03) — ERR-0005 is confirmed a GENUINE RF loss, and is a single incident

[DEC-0067](DECISIONS.md) established a log-level discriminator between a real receiver outage and a
freeze of the weewx process: `genLoopPackets()` raises `rtldavis process stalled` at 150 s **only if
the main thread is executing**. Applied to ERR-0005 it fires **21 times on 2026-08-02** — so the main
thread was running throughout and genuinely heard nothing. **This erratum is correctly filed as an RF
outage.**

Applied to every other day measured (07-30, 07-31, 08-01, 08-03): **zero** detections. ERR-0005 is
therefore a *single incident*, not the first of a series — which is a materially different thing to
carry forward than "the receiver is intermittently unreliable". Its root cause is still
unestablished.

**The 3-minute event at 13:47 the same day is NOT of this kind** and should not be read as a smaller
ERR-0005. Its 209 s gap raised no stall exception, so the receiver was fine and the *process* was
frozen. That class is recurring (~1/day), pre-dates the LNA removal, and is not an RF fault at all.

**Data-integrity note for anyone analyzing a freeze window.** Packets are stamped at *parse* time,
not receive time, so packets buffered during a freeze all collapse onto the resume instant. The
minutes inside a freeze have **no records at all**, and the first record after it absorbs the whole
backlog — its packet counts and `rxCheckPercent` are inflated. Both artifacts are software, not
weather, and neither is corrected in the archive. Treat freeze-adjacent records as suspect rather
than nulling them: the underlying observations are real, only their timestamps are wrong. Known
freezes so far: **2026-07-30 08:04 (218 s), 2026-08-02 13:46 (209 s), 2026-08-03 02:59 (208 s)**.

---

## ERR-0006 — 2026-08-20 phantom 37 mph wind gust (calm, light rain)

| Field | Value |
|---|---|
| **Observed (bad)** | `windGust = 37 mph` (windGustDir 175.3°) in the single archive record at **2026-08-20 11:12:00 EDT** (epoch `1787238720`); `windSpeed = 3.64 mph` (the interval mean, contaminated by the same ~1 sample at 37). Surrounding minutes both sides: 1–2 mph. |
| **Corrected** | `windSpeed`, `windDir`, `windGust`, `windGustDir` → **NULL**, plus the derived `ET`, `appTemp`, `windrun` (DEC-0037). Day-max `windGust` for 2026-08-20 now **19 mph**, genuine. |
| **Actual weather** | Light, continuous rain throughout (rainRate 0.2–0.4 in/h, `rain` accumulating 0.01–0.02 in/min) — a real shower, but **rainRate itself shows no corruption signature**: no absurd spike, no gap, no StdQC nulling. Wind baseline 0–2 mph both sides of the event; no supporting pressure jump or temperature drop in the same record — the signature of an isolated corrupt sample, not a squall front (a genuine gust front usually perturbs at least one other field). |
| **Root cause** | Same class as `ERR-0004`: `rxCheckPercent` for this one minute collapsed to **9.2%** (vs. 60–90% every surrounding minute) — a reception collapse. `weewx.log` is silent 11:11:35→11:15:22 (3 min 47 s), confirmed RF-dead (no restart banner anywhere near the window — checked directly, this is not a container/process restart). Among the few packets that passed CRC that minute, at least one carried a corrupted wind byte; every *other* field in the archive row (temp, humidity, pressure, rainRate) reads normally, so nothing else in the frame tripped a bounds check for DEC-0054's frame co-rejection to catch. |
| **Why the filter didn't catch it** | Identical gap to `ERR-0004`, confirmed still open: 37 mph is inside the 6410's 0–200 mph spec (bounds pass), and the ~35 mph delta from a calm baseline is under `dewpoint_service.py`'s 75 mph/packet delta cap (deliberately loose so a genuine squall gust is never false-rejected). **Investigated and ruled out as the mechanism here:** issue `#225` item 2 (rain-rate corruption failing to co-reject sibling wind fields, fixed same-day in PR #260/dev, not yet deployed to prod) — checked `rainRate` directly for this exact window and it's clean, so that specific gap is not what happened this time. This is `ERR-0004`'s already-documented residual risk (mid-magnitude, single-field corruption during a reception collapse) recurring independently — not a new bug, and tightening thresholds still can't close it without risking false rejection of real squall gusts. |

**Provenance:** found by the owner directly on the dashboard, ~5 h after publication. Cross-checked independently in parallel by an eaglehunt-weather-dashboard session (InfluxDB via its own query path — exact same 37.0/3.64 values, confirming two independent read paths agree) and an eaglehunt-ops session (raised issue `#225` item 2 as a candidate mechanism and a possible container-restart confound; both checked directly and ruled out for this specific incident — see cross-repo thread, ops issue `#192`). No new code shipped; this is a straight data correction against an already-understood, already-accepted gap.

**Propagation & correction status:**

- **local-archive:** ✅ **applied 2026-08-20 (S98)** — guarded `UPDATE archive SET windSpeed=NULL,
  windDir=NULL, windGust=NULL, windGustDir=NULL, ET=NULL, appTemp=NULL, windrun=NULL WHERE
  dateTime=1787238720 AND windGust>30` (rows_changed=1), then `weectl database rebuild-daily
  --date=2026-08-20`. Verified: row reads all-NULL; day-max gust now 19 mph. Backup:
  `weewx.sdb.bak-err0006-20260820`.
- **influxdb:** ✅ **applied 2026-08-20 (S98)** — point at `record,binding=archive` 15:12:00Z deleted
  and rewritten minus `windGust_mph`, `windGustDir`, `windSpeed_mph`, `windDir`, `appTemp_F`, `ET_in`,
  `windrun_mile`, with sparse **`windGust_qc = 1`** and **`windSpeed_qc = 1`** flags (the
  DEC-0032/DEC-0099 contract). `windchill_F` kept — at 70.1 °F it is wind-independent (weewx returns
  temperature above 50 °F). **Note:** the dashboard's own read-only proxy token cannot write/delete
  (403, confirmed) — the correction used `weewx.conf`'s `[[Influx]]` uploader token instead. Verified
  via direct query: 24 fields, both flags present, matches `ERR-0004`'s own field count exactly.
- **external:** ⛔ immutable — published within minutes to all configured sinks: Wunderground (PWS
  *and* RapidFire, at the corrupt frame's own near-instant cadence — RapidFire is a live ticker, not
  an archive of record, so it isn't reachable by this correction regardless), PWSWeather, OWM,
  CWOP → NOAA MADIS, AWEKAS, Windy, WOW, WOW-BE, Ogoxe. As with `ERR-0004`, MADIS's buddy-check on
  wind gives CWOP's copy a real chance of being auto-flagged downstream; every other external copy
  stands permanently.

**Lesson:** the exact same blind spot as `ERR-0004` — bounds-and-delta-only wind QC cannot
distinguish a genuine sudden gust from a corrupted single sample of similar magnitude, and no other
field happened to co-fail this time either. The one signal that WOULD discriminate the two cases and
isn't yet used: `rxCheckPercent` collapsed to 9.2% (`ERR-0004`: 13.2%) in the exact same minute as
the bad reading, against a 60–90% baseline every other minute — reception quality is an independent,
already-computed corroborating signal that neither the driver's frame co-rejection nor
`dewpoint_service.py`'s delta filter currently consults. See `BACKLOG.md` for a proposed
reception-quality-correlated wind guard raised in response to this incident.

---

## ERR-0007 — 2026-09-04 22:40–22:42 ET, 3-minute gap from the InfluxDB cutover restart

**Window:** 2026-09-04 22:40:00 → 22:43:00 EDT (3 archive records, ~3 min) · **Logged:** 2026-09-05 (S125)
**Cause:** not a sensor or decode fault — `weewx.service` was restarted at 22:40:42 ET (DEC-0141/0142's
InfluxDB cutover, `docs/INFLUXDB-MIGRATION.md` stage 2 step 7b) to repoint the writer at marvin's new
InfluxDB host. The daemon was down/reinitializing through the interval boundaries for :40, :41 and
:42, so no archive record was ever generated for those three minutes — an absence, not a discard.

**Discovered:** while executing the deferred backfill (`BOOT.md` job 1a, S125). The as-run record
(`docs/INFLUXDB-MIGRATION.md` §8) had assumed all 29 minutes missing from InfluxDB (22:14–22:42)
existed intact in SQLite and could simply be replayed. A direct query of the archive for that window
instead showed consecutive minutes 22:13–22:39, then a jump straight to 22:43 — confirmed
independently via `influx query` against the live store after the backfill ran (`_value: 28`, matching
the corrected expectation exactly, not the originally assumed 29).

**Correction status:**

- **local-archive:** ⛔ not correctable — the observations were never taken; there is nothing to
  insert. 26 of the original 29 minutes (22:14–22:39) existed all along and needed no correction.
- **influxdb:** ⛔ same gap, same reason — `ops/backfill_influx.py` posted the 26 recoverable minutes
  plus the two already-present boundary records (22:13, 22:43, an idempotent overwrite), 28 total, 0
  errors. Minutes 22:40–22:42 are absent from both stores identically.
- **external:** ⛔ immaterial — nothing was published for this window regardless; the writer was
  already mid-restart for the cutover before this point.

**Lesson:** a deferred backfill's expected-count assumption should be checked against the archive
itself, not carried forward from the as-run gap measurement — "how much is missing from InfluxDB" (29
min) is not the same question as "how much can actually be recovered from SQLite" (26 min). The
difference is this incident's own 3-minute sub-gap, caused by the very restart that fixed the larger
problem.

---

## ERR-0008 — 2026-09-07 22:29–23:45 EDT, 76-minute reception gap, backfilled from the WeatherLink→WU path

**Window:** 2026-09-07 22:29:00 → 23:45:00 EDT (76 min) · **Logged:** 2026-09-08 (S132)
**Cause:** not a sensor or decode fault. `#370`: marvin's post-case-work re-enumeration
put the RTL2838 on a chipset-xHCI port (`MARVIN-DEC-0064` — every such port on this board breaks
hop-tracking), degrading reception from ~19:51 ET. The owner's physical fix (moving the dongle back
to the CPU-attached cluster) caused a harder failure while in flight — `#373`: the
container's `/dev/bus/usb` view went stale and `rtldavis` crash-looped with **zero** archive records
for the full window, confirmed against the archive itself (last real record 22:29:00 — already
`outTemp = NULL`, the tail of the degradation — next real record 23:45:00, cleanly bracketing the gap
with no partial rows on either side).

**Correction applied — backfilled, with different provenance, same method as ERR-0003/ERR-0005.**
The co-located Davis WeatherLink Live console uploads to the same Wunderground station identity as
our own weewx uploader, independently of our RTL-SDR path, so WU's own history for that station
carries whatever the WLL relayed during our outage. **Both machine-readable history APIs were tried
first and failed exactly as ERR-0005 documented they would** — WU's `v2/pws/history/all` 401'd with
the station's own upload key (this account has no historical-read entitlement, confirmed a second
time) — so this went straight to the public WU history table (`wunderground.com/dashboard/pws/...`,
no login required) per that erratum's own recommendation.

- **local-archive:** ✅ **applied 2026-09-08 (S132)** — 5 records inserted at `interval = 15`
  (`dateTime` 1788834600–1788838200, i.e. 22:30–23:30 EDT), backed up first:
  `weewx.sdb.bak-S132-preBackfill-20260908-084528`. `weectl database rebuild-daily --date=2026-09-07`
  (local date) run immediately after — 1,117 records reprocessed. Only 5 of the possible ~6 fifteen-
  minute slots were booked: the 11:44 PM WU row nearest the gap's own boundary was dropped for
  missing dewpoint/humidity/gust (the DEC-0069 lesson — a boundary-adjacent record is the one most
  likely contaminated, and the real archive's own 23:45:00 resumption already covers that minute).
  Fields booked: `outTemp`, `dewpoint`, `outHumidity`, `windDir`, `windSpeed`, `windGust`,
  `windGustDir`, `barometer`, `rain`, `rainRate`, `radiation`, `UV` — all directly read off the WU
  table, nothing derived. Wind direction is coarse (WU's table gives compass words, not degrees;
  booked as North=0°/West=270°) — immaterial at the near-zero speeds throughout. Cross-checked
  against the real archive at both boundaries: WU's 62.0 °F/55.0 °F-dewpoint neighborhood at
  10:18–10:29 PM matches our own last-good 62.0 °F at 22:18; WU's 60.0 °F at 11:44 PM matches our
  own first-resumed 59.9 °F at 23:45.
- **influxdb:** ✅ **applied 2026-09-08 (S132)** — same 5 points, `record,binding=archive`, each
  carrying the in-band **`backfill = 1`** flag (the DEC-0032 `rain_qc` pattern), written via the
  weewx Influx uploader's own write-scoped token read out of the live `weewx.conf` (never touched
  this session's transcript, same technique as DEC-0151's S130 backfill) — `POST /api/v2/write`,
  HTTP 204. Read-verified via the InfluxDB `operator` CLI profile (the weewx write token cannot read
  its own bucket back, confirmed as expected — see CONSTANTS §5).
- **external:** ⛔ immaterial — nothing was ever published for this window from our own path; the WU
  record for it already exists, sourced from the WLL relay, not us.

**Conditions during the gap:** calm and dry throughout — 62.0 °F cooling to 60.4 °F, dewpoint
54–55 °F, humidity 76–82%, wind ≤2 mph gust from N/W, pressure steady 30.24–30.25 inHg, zero rain,
zero solar (fully overnight). Same featureless-night character as ERR-0003 and ERR-0005's gaps.

**Not addressed here, left to `#373`:** whether `weewx_monitor.py` should escalate its
alert class when a fully-down condition is distinguishable from partial degradation — that's a
design decision on the monitor itself, orthogonal to this backfill, and still open on the tracker.

---

## ERR-0009 — 2026-09-07 14:15–14:26 EDT, 11-minute gap from the DEC-0150 tree-swap, not recoverable

**Window:** 2026-09-07 14:15:00 → 14:26:00 EDT (11 min) · **Logged:** 2026-09-08 (S133, ops S42
coordination round) · **Cause:** not a sensor or decode fault. `weewx.service` was down for
DEC-0150's tenant-tree swap (`ops#257` limb 1, the git-checkout cutover) — archive-confirmed
14:15:00→14:26:00 EDT, close to but not identical to the tracker's own contemporaneous estimate of
~14:15:36–14:24:48 (the same log-estimate-vs-archive-ground-truth discrepancy shape as `#373`'s own
22:31–23:42 estimate against ERR-0008's confirmed 22:29–23:45 boundaries).

**Correction attempted — declined, genuinely unrecoverable.** Same method as ERR-0003/ERR-0005/
ERR-0008: checked Weather Underground's public history table for the co-located WeatherLink Live
console's independent upload (same WU station identity as our own weewx uploader). **No recovery
source exists this time** — WU's own table has no reading between 2:15 PM and 2:29 PM local that
day, a ~14-minute gap on their side landing almost exactly over ours (verified directly against the
table, not taken on report: the last WU row before the gap is 2:15 PM, the next is 2:29 PM).
Whether this is a real correlated event (a shared network/power blip during the swap) or an
unrelated coincidence in WU's own reporting cadence is not established and not investigated further
here — either way there is nothing to pull back.

- **local-archive:** ⛔ not correctable — no source has the observations.
- **influxdb:** ⛔ same reason.
- **external:** ⛔ immaterial — nothing was published for this window from our own path.

**Lesson:** the WeatherLink→WU path is not a universal safety net — it depends on the console's own
independent upload actually having data for the window, and this is the first incident where it
didn't. ERR-0003/ERR-0005/ERR-0008 all succeeded; this one is the null result that proves the method
has a real failure mode, not just a theoretical one.

**Provenance note:** this gap was found and the recovery attempt run by a concurrent `eaglehunt-ops`
coordination session (S42) enumerating every historical archive gap since 2026-05-19 at the owner's
request — 684 gaps checked, only 4 infrastructure-caused (the rest routine RF-dead noise per
DEC-0081), this being the second of those four (the first, the 09-04 cutover gap, already closed via
ERR-0007; the third, ERR-0008's 09-07 reception outage, closed this session; the fourth is the
09-07 hardware-install incident, already backfilled per DEC-0151). Both the archive boundary and the
WU-side gap were independently re-verified in this repo before writing this entry, per this repo's
own standing rule not to accept a peer session's report unchecked.

## ERR-0010 — 2026-05-21 → 2026-09-29 16:37 EDT, OpenWeatherMap and Windy rain sent in the wrong unit (Windy also the wrong window)

**Window:** from the day `owm.py` and `windy.py` were first written (2026-05-21, per git; the first
live post is not established) to the v2.0.18 cutover at 2026-09-29 16:37:37 EDT (DEC-0206) ·
**Logged:** 2026-09-29 (S146) · **Found by** the S145 code audit (#405, DEC-0205), by reading the
code. No consumer reported it.

**What was wrong.** Both uploaders convert the record with `weewx.units.to_METRIC`, whose rain group
is centimeters, and sent that number where the service wants millimeters.

- **OpenWeatherMap** `rain_1h` (the last hour, in mm) carried the hour's rain in cm: **10× low**.
- **Windy** `precip` (the last hour, in mm) carried `rain`, one archive interval's accumulation
  (one minute), in cm: the wrong window on top of the wrong unit. A steady 6 mm/h shower sent 0.01
  where 6 was correct.

**Correction attempted — none possible.** Both series live at the third parties, and the rewrite
that would matter is theirs to make, not ours.

- **local-archive:** ✅ never affected. The uploaders convert a copy of the record for their own wire
  format; `rain` in `weewx.sdb` was never touched.
- **influxdb:** ✅ never affected (`influx.py` is a separate uploader that shares no code with these two).
- **external:** ⛔ not correctable. What we sent is what OpenWeatherMap and Windy hold, for the whole
  window. Their rain history for this station should be read as unusable.

**Lesson:** `test_owm_post_body.py` stubbed `to_METRIC` as the identity function, so the conversion
the bug lived in was never exercised, and `windy.py` had no tests at all. A stubbed unit conversion
cannot catch a unit error. #414 converts `hourRain` × 10 in both uploaders and the tests now use the
real conversion.

**Fixed:** #414, live in v2.0.18 since 2026-09-29 16:37 ET. **Not yet observed live:** the first
rain after the cutover should read in millimeters at both services. A dry day proves nothing
(0 × 10 = 0); the real-conversion tests are the evidence until then.

---

## ERR-0011 — 2026-10-22 10:17–11:18 EDT, 62-minute gap from marvin's host outage, recovery not attempted

**Window:** 2026-10-22 10:17:00 → 11:18:00 EDT (62 archive records absent; last record 10:16, next
11:19) · **Logged:** 2026-10-23 (S164, from the ops S83 ring about `eaglehunt-ops#429`) ·
**Cause:** not a sensor or decode fault. marvin itself was down 10:16–11:20 AM ET (`#429`, found
by heartofgold's own tool), so `weewx.service` and the receiver went with it. The gap was read from
`weewx.log.2026-10-22` (`Added record … to database` lines for hours 10 and 11: 58 records, one
gap), not from the archive file; `marvinctl exec-ro` could not carry the SQL query.

- **local-archive:** ✅ **applied 2026-10-23 (S164), 3 of ~62 minutes.** Backup first:
  `weewx.sdb.bak-S164-preBackfill-20261023`. Three INSERTs at `interval = 15` (`dateTime`
  1792679400, 1792680300, 1792681200 = 10:30, 10:45, 11:00 EDT; outTemp, dewpoint, outHumidity,
  windDir (N = 0), windSpeed, windGust, windGustDir, barometer, rain, rainRate, radiation, UV, read
  off the table, nothing derived), then `weectl database rebuild-daily --date=2026-10-22` (1,381
  records reprocessed). The other ~59 minutes stay empty. Source: Checked 2026-10-23 (S164) against
  Weather Underground's public history table for our station identity, the same method as
  ERR-0003/ERR-0005/ERR-0008. It carries three rows inside the gap, 10:30, 10:45 and 11:00 AM
  (the co-located WeatherLink Live console's own 15-minute upload; temperature 55.6, 56.1 and
  57.1 °F, wind north 2–3 mph, pressure 30.10–30.09 inHg, no rain, solar 640–715 W/m²). The
  rows at 10:16 and 11:19 are our own. Daylight, so solar is real and nothing is booked as
  zero. The Davis cloud archive (the WeatherLink API) has not been checked.
- **influxdb:** ✅ **applied 2026-10-23 (S164)**, the same 3 points on `record,binding=archive`
  with the in-band `backfill = 1` flag, posted with the weewx uploader's own token from the
  container's config (HTTP 204). Not read back: the write token cannot read its bucket.
- **external:** nothing was published for the window from our own path.

---

## ERR-0012 — 2026-10-31 phantom 30 mph wind gust (2 mph breeze), recorded, not corrected

| Field | Value |
|---|---|
| **Observed (bad)** | `windGust = 30 mph` at `windGustDir` 149.6° in the archive record at **2026-10-31 10:04:00 EDT** (epoch `1793455440`). The same sample contaminates the minute's `windSpeed` (3.1 mph mean), `windDir` (76.6°, the vector mean pulled off 355°) and `windrun`. Minutes on both sides: 1–2 mph from 355°. |
| **Corrected** | Nothing. The owner's call (S187): record it, leave the data. |
| **Actual weather** | A 1–2 mph north breeze. The ISS's own 10-minute gust (`windGust10`, message 9, computed on the sensor and not reachable by a radio error) read **4 mph** from 09:56 through 10:05 EDT. |
| **Root cause** | One corrupted frame that passed the CRC by chance (the class in `CHANGES-FROM-UPSTREAM.md`'s "1-in-65536" note). The minute's mean fits one 30 mph sample among about 23 at 2 mph, and the sample's direction (150°) disagrees with every neighbor (355°). The decoder logged **288 CRC failures** that minute (`near an accepted frame: 31`) against about 24 accepted frames, so chance passes are expected every few days. Unlike `ERR-0004`/`ERR-0006` there was no reception collapse: `rxCheckPercent` read 100 for the minute, and no outage followed. Not provable from the log: prod runs `debug_rtld = 1`, and per-frame data lines need 2. |
| **Why the filter didn't catch it** | 30 mph is inside the 6410's spec (bounds pass), and the jump from about 2 mph is 12.5 m/s, under the driver's 20 m/s `wind_speed` delta (DEC-0029). The message type was a valid one (DEC-0203's proof passed), and no other field in the frame failed. This is the `ERR-0004` residual risk again, and `ERR-0006`'s proposed reception-quality guard would not have caught it either, since reception was perfect. |

**Provenance:** found by the dashboard (S430, dash#1132, DEC-0427), which now spike-guards every
archive gust it shows. Confirmed in S187 from InfluxDB (the archive point beside `windGust10_mph`)
and `weewx.log.2026-10-31`. Across 2026-10-28 17:00Z to 2026-11-02, it is the only minute where the
per-minute peak beat the ISS's own gust by more than 8 mph.

**Propagation & correction status:**

- **local-archive:** ⛔ not corrected, by decision. Day-max `windGust` for 2026-10-31 likely reads
  30 mph.
- **influxdb:** ⛔ not corrected, by decision. No `*_qc` flag written. The dashboard's read-time guard
  (DEC-0427, a delta over 25 mph dropped) hides it on its charts.
- **external:** ⛔ immutable. Published to every configured sink within the minute.

## ERR-0013 — 2026-10-28 → v2.5.0's prod start, `windGust10` stored without the speed correction (~1 mph low)

| Field | Value |
|---|---|
| **Observed (bad)** | `windGust10` (message 9) stored as the raw ISS value, while every published speed goes through the Envoy correction table. Raw 6 to 19 mph reads 1 mph low at almost every angle; above raw 19, 1 to 5 mph low depending on the angle. |
| **Corrected** | **Yes, 2026-12-04 12:03 PM ET (S217, DEC-0252).** Each stored value is now the estimate of what v2.5.0 would have stored: `round(table(raw, angle))`, the angle taken from the strongest gust's direction in the ten minutes up to the record. Within 1 mph for 98% of rows and within 2 mph for all but one. 10,669 of 33,788 rows changed (+1 on 10,286, +2 on 382, +3 on 1); 23,119 needed no change (raw under 6 mph, or an angle where the table adds 0). The eight `windGust10` cells ERR-0014 nulled stay NULL. Originals: `weewx-data/corrections/err0013/` on the box (`archive_windgust10_original.csv` and `weewx.sdb.pre-err0013`, a full archive copy). |
| **Actual weather** | The table's value: `round(calc_wind_speed_ec(raw, angle))`. Below raw 20 mph that is raw + 1 from raw 6 up, so a rule on the stored value alone corrects it; above that it needs the angle, which the archive holds only as a 1-minute vector mean. |
| **Root cause** | DEC-0224 (#481) began storing message 9's gust as `gust_raw * MPH_TO_MPS`, skipping the correction message 1's speed has always had. Found by the dashboard (S470, #620): over 1,440 rows to 2026-11-26 11:38 ET, the 10-minute max of `windGust` beat `windGust10` in 83 % of minutes, by about +1.0 mph in every bin from raw 6 to 20. |
| **Why the filter didn't catch it** | A constant offset inside the sensor's range; no bound or delta check can see it. |

**Propagation & correction status:**

- **local-archive:** ✅ corrected 2026-12-04 (`windGust10`, 10,669 of 33,788 rows; `archive_day_windGust10`
  rebuilt for 2026-10-28 to 2026-12-02). Read back: all 33,788 at target, 36 day maximums equal to the
  archive's.
- **influxdb:** ✅ corrected 2026-12-04 (`windGust10_mph`, the same 10,669 points, written with a float
  `windGust10_ec_qc = 1`). Read back in full through the dashboard proxy: all 33,786 points present at
  target (2 unchanged archive rows were never in InfluxDB). Not read back: the `windGust10_ec_qc` flag
  itself, and whether a failed attempt left integer `windGust10_qc = 1` points (the proxy serves
  canonical fields only).
- **loop feed:** ⛔ immutable (`windGust10_mph`, DEC-0224).
- **external:** no uploader in this repo sends `windGust10`.

## ERR-0014 — 2026-12-03 08:37 ET bad 28 mph gust sample (calm), manually nulled; `windGust10` carried it to 08:46

| Field | Value |
|---|---|
| **Observed (bad)** | `windGust = 28 mph` (windGustDir 203.7°) in the archive record at **2026-12-03 08:37:00 EST** (epoch `1796305020`). The same sample contaminates the minute's `windSpeed` (1.68 mph mean: one ~28 mph sample among about 19 near zero), `windDir`, and the in-row `appTemp`, `windrun`, `ET`. `windGust10 = 28 mph` in the eight records **08:39 to 08:46 EST** (`1796305140` to `1796305560`); 2 mph at 08:37 and again from 08:47. Minutes on both sides: 0 to 2 mph. |
| **Corrected** | **Manually adjusted, owner's request (S217): bad gust read.** 08:37: `windSpeed`, `windDir`, `windGust`, `windGustDir`, `appTemp`, `windrun`, `ET` → **NULL** (`ERR-0006`'s set). 08:39 to 08:46: `windGust10` → **NULL**. NULL, not a value: the true peak of those ten minutes is unknown, though the neighbors read 2 mph. `windchill` kept: at 38 °F with wind under 3 mph it equals `outTemp` either way. Day-max `windGust` and `windGust10` for 2026-12-03 now read **9 mph** (12:36 and 12:37 PM EST), genuine. |
| **Actual weather** | Calm to 2 mph, 38 °F, no rain; no pressure or temperature step in the record. |
| **Root cause** | The sample came from the ISS itself, not the radio chain. Message 9 is the transmitter's own 10-minute max: it reported 28 in every record from 08:39 and dropped at 08:47, exactly ten minutes after 08:37. Eight separate CRC-valid frames cannot share one RF corruption, and a frame corrupted on our side could not enter the ISS's max. The decoder log for the minute is normal: 0 off-schedule frames, 0 burst conflicts, 275 CRC failures (the usual count), no rejects. Raw frames were not logged (prod went to `debug_rtld = 2` on 12-04 00:49). Something moved the cups (a bird, a person, ice) or the anemometer glitched for one sample. DEC-0251's Envoy correction adds 3 mph here (raw 25 at 203.7° becomes 28) and did not cause the spike. |
| **Why the filter didn't catch it** | 28 mph is inside the 6410's spec, the jump from calm is under the driver's 20 m/s delta (DEC-0029), and message 1 and message 9 agree, because the ISS reported both. No driver check can tell this sample from a real gust; `ERR-0012`'s note applies. The dashboard's read-time guard (DEC-0427: gust minus same-minute sustained over 25 mph) hid the 08:37 gust (28 − 1.68 = 26.3) but does not cover `windGust10`, so its 10-minute line spiked; dash#1488 extends the guard. |

**Provenance:** found by the owner on the dashboard's Last 24h wind chart, about 2:44 PM ET the same
day. Traced in S217 from InfluxDB (through the dashboard proxy) and `weewx.log.2026-12-03`. Across
2026-11-01 to 2026-12-04, it is the only minute where the gust beat the same minute's sustained wind
by 12 mph or more in calm air, and `windGust10` never otherwise exceeded the gust by more than 4 mph.

**Propagation & correction status:**

- **local-archive:** ✅ **applied 2026-12-04 09:31 ET (S217)** by `ops/err0014_correct.py --apply`
  (guarded on the bad value; rows changed 1 + 8), then `weectl database rebuild-daily
  --date=2026-12-03` (1,440 records). Backup: `archive/weewx.sdb.bak-err0014-20261204`. A re-run reads
  "already corrected". **`ERR-0013`'s backfill must leave these eight NULL `windGust10` cells NULL.**
- **influxdb:** ✅ **applied 2026-12-04 (S217)**, same script: each point at `record,binding=archive`
  13:37:00Z and 13:39:00Z to 13:46:00Z read, deleted and rewritten without the fields above, with
  sparse **`windGust_qc = 1`** and **`windSpeed_qc = 1`** (13:37) and **`windGust10_qc = 1`** (13:39 to
  13:46), floats like every existing `*_qc` flag. Readback matched field for field. Pre-correction
  points: `archive/err0014-influx-before.csv`.
- **dashboard rollup:** ⛔ not ours. The `eh_rollup` bucket's `daily` row for 2026-12-03 still reads
  `windGust_mph` max 28 (maxtime 08:37); raised on dash#1488.
- **loop feed:** ⛔ immutable (`windGust10_mph` read 28 from 08:39 to 08:46).
- **external:** ⛔ immutable. The 28 mph gust went to every configured sink within the minute;
  no uploader in this repo sends `windGust10`.

---

## DISC-0001 — `rxCheckPercent` steps ~73% → ~99% at the DEC-0135 deploy (not an error)

**Not an `ERR-####`.** No observation is wrong, before or after. This is a **metric-definition
discontinuity**, recorded here because it is the file anyone consults when a stored series does
something abrupt, and because a step of ~26 points in a field that is written into **every archive
record** will otherwise be re-discovered later as a real event.

**What changed.** Until the DEC-0135 deploy, the Go demodulator discarded the transmitter's
byte-identical re-sent packets and the pending timer booked each as `packet missed` (DEC-0134).
`rxCheckPercent` is derived from those counters, so it under-reported a ~99% link as ~73% —
**for the entire life of the receiver**, across both hosts and every gain setting. After the fix
the repeats are counted as the receptions they always were.

- **Boundary timestamp (S117, DEC-0136):** **2026-09-03 07:17:53 EDT** (`2026-09-03T11:17:53Z`) —
  the `v2.0.15` cutover. Records before that instant are pre-fix, after it post-fix. The receiver
  was down 07:01:44 → 07:17:53 EDT (16m09s), so that gap carries no records at all.
- **Direction:** a step **up**, at the deploy timestamp. Not a reception improvement — the RF link
  did not change, and no weather value in any record before or after this point is affected.
- **Scope:** `rxCheckPercent` only. Sensor fields, rain, wind and every derived quantity are
  untouched — the discarded packets were byte-identical, so nothing was ever lost.
- **Correction status:** ⛔ **not corrected, deliberately.** Historical values are honest reports
  of what the driver measured at the time; rewriting them would destroy the record of a real
  instrument fault. Compare across the boundary only with the offset in mind.

**Consumers whose thresholds are keyed to the old baseline** and go stale at the same instant:
`BACKLOG.md` and `docs/ROADMAP.md`'s stated figures, the
dashboard's (via eaglehunt-ops#256, DEC-0010) — **and the proposed reception-quality-correlated
wind guard raised under `ERR-0004`/`ERR-0006` below**, whose "collapsed to 9.2% / 13.2% against a
60–90% baseline" discriminator is stated in the pre-fix scale. That guard is not yet built; when it
is, its thresholds must be derived from post-fix data, and the *pre*-fix incident figures it cites
must be read against the pre-fix baseline, not the new one. The signal itself survives — a
reception collapse during a corrupt frame is still a collapse — but every number in it moves.

**`weewx_monitor.py` is NOT on that list, and was removed from it at S117 after being measured**
(DEC-0136). Its `WINDOW` metric is not `rxCheckPercent`: it counts `len(set(epochs))` — distinct
one-second epochs of publish lines against `WU_RF_EXPECTED = 21` — and already includes freqError
hop packets, so the dedup saturates and the metric is substantially **insensitive** to this change.
Measured across the boundary: mean **15.38/21 (73.2%)** over the eight windows before, **15.86/21
(75.5%)** over the seven after. A real jump would have shown as ~19.7/21 and been unmissable.
**Its thresholds, including `WU_RF_MIN_PCT = 60`, remain valid and must not be re-keyed to ~99%** —
doing so would manufacture permanent false alarms. Only a consumer reading `rxCheckPercent` itself
needs re-keying.

**Second boundary (S121→S122, DEC-0137/DEC-0138): `rxCheckPercent`'s > 100% ceiling artifact
removed.** Also not an `ERR-####` — no observation was ever wrong; this is the metric's *divisor*
correcting, not the link.

- **Boundary timestamp:** **2026-09-03 20:29:06 EDT** (`2026-09-04T00:29:06Z`) — the `v2.0.16`
  cutover (31 s outage, same-host container recreate; #317).
- **What changed.** Before this fix, the driver denominated `rxCheckPercent` by
  `floor(wall-clock archive period / loop period)` — 60 s // 2.8125 s = 21 — against 21.33 real
  transmissions/min, so a fully-received minute still floor-divided low and read 101–105%
  (~103% mean). Not a reception change, a divisor artifact present since the metric existed.
  `v2.0.16` replaced it with `round((last − prev) / loop_time)`, the ISS's own inter-arrival slot
  count per transmitter, so `count <= max_count` holds by construction and 100% is now a true
  ceiling.
- **Direction:** a step **down** in over-100% incidence, at the deploy timestamp. The RF link did
  not move.
- **Scope:** `rxCheckPercent`'s over-100% readings and the monitor's `dropped` lower-bound only. No
  sensor field, rain, wind, or derived quantity is affected — this is purely how the existing
  counters are denominated.
- **Measured:** pre-fix window (2026-09-03 12:00–18:00 ET): 197 of 360 records (55%) read over
  100% (clamped, PR #315's stopgap). First window entirely after cutover (2026-09-04 00:00–06:00
  ET): 0 of 360 records over 100% — every hour reads exactly 100%, mean reception 100%. Closed
  #317 on this number.
- **Correction status:** ⛔ not corrected, deliberately — same rationale as the first boundary:
  historical `rxCheckPercent` values reflect what the driver computed at the time.

## DISC-0002 — `pressure` and `altimeter` change source at the v2.0.20 deploy: measured, not reversed (not an error)

**Not an `ERR-####`.** No stored value is a bad decode on either side. This is a **source change** in
two archive columns and their InfluxDB fields, recorded here because it is the file anyone consults
when a stored series moves, and because both series show a level shift at one timestamp that would
otherwise be re-discovered as weather.

**What changed.** Until the v2.0.20 deploy the driver left `pressure` and `altimeter` null and weewx
derived both: `pressure` by running WeatherLink's sea-level `barometer` backward through a
temperature-dependent reduction (station altitude, current temperature, the temperature 12 h earlier
from the archive, humidity), and `altimeter` from that (`docs/INTERFACES.md` §1). From the deploy,
`pressure` is WeatherLink's `bar_absolute` — the console's raw barometer reading — injected by
`pressure_service.py` (DEC-0209, `eaglehunt-ops#357`); `altimeter` is still weewx-derived, but from
the measurement.

- **Boundary timestamp (S150, DEC-0209):** **2026-10-06 22:18:00 EDT** (`2026-10-07T02:18:00Z`),
  the first archive record after the `v2.0.20` restart (22:15:14 EDT; the first post-restart
  WeatherLink fetch logged `station pressure 29.534` at 22:17:19). Records at or after that instant
  carry the measured value; the last derived record is 22:14:00 EDT. The three minutes between
  (22:15, 22:16, 22:17) carry no records at all: the restart's acquisition gap.
- **Direction and size, measured across the boundary:** a step **up of 0.008 inHg** in both
  columns — `pressure` 29.526 → 29.534, `altimeter` 30.122 → 30.130 — with `barometer` unchanged
  at 30.127 on both sides (the same passthrough). The first measured value equals the API's
  `bar_absolute` to the thousandth, so the reversed reduction had been running ~0.008 inHg low at
  that hour; the offset is temperature-dependent and will not be constant across the record.
- **Scope:** archive `pressure` and `altimeter`; InfluxDB `pressure_inHg` and `altimeter_inHg` (same
  field names — a meaning change, not a schema change); and CWOP's posted barometer, which weewx
  sends from `altimeter` (`restx.py:1316`). **Not** `barometer`/`barometer_inHg`; not the loop JSON
  (neither key was ever in it); not WU, PWSweather, Windy or OWM (they send `barometer`).
- **Consumers:** HLF reads only the archive's `barometer` today and wants the new `pressure` for
  hlf#593's verification frame; the dashboard reads neither field (both answered on
  `eaglehunt-ops#357`). Nothing re-keys.
- **Correction status:** ⛔ not corrected, deliberately. Pre-boundary rows are honest records of what
  weewx computed at the time; no measured value exists for them.

## ERR-0015 — 2026-12-07 00:30 to 01:04 ET: 35 missing records (host outage), backfill from a second receiver

| Field | Value |
|---|---|
| **Observed (bad)** | No archive record or InfluxDB point for the 35 minutes **2026-12-07 00:30 to 01:04 EST** (epochs `1796621400` to `1796623440`). **0.11 in** of rain fell in them and was never booked: after the restart prod had no earlier bucket count to compare with. The day reads 0.19 in; InfluxDB's `dayRain_in`, `rain24_in` and `hourRain_in` on later points are short by the same rain. |
| **Corrected** | **Applied 2026-12-08** (S222), no restart; read back from both stores. `ops/err0015_backfill.py` (owner's request, #646) inserted the 35 records from `weewx-v4lab`, a second receiver of the same ISS, into the archive and InfluxDB (flag `err0015_backfill_qc = 1`), and raised the running totals on 1,435 later points. 12-07 reads **0.30 in** from 1,440 records. Undo: `--revert --apply`; the pre-change archive and totals are in `/opt/weewx-data/corrections/err0015/`. |
| **Filled** | What the ISS transmits and what derives from it alone. Prod's radiation and UV floors (DEC-0080, DEC-0200) are applied in the script. |
| **Left NULL** | `barometer`, `pressure`, `altimeter`, `inTemp`, `windGust10` (the second receiver has none); `ET`, `maxSolarRad`, `cloudbase` (it runs with placeholder coordinates); `rxCheckPercent` (its reception, not prod's). |
| **Evidence it is the same station** | 6,413 shared minutes from 12-04 to 12-08: mean outdoor temperature difference 0.03 °F, mean wind speed difference 0.02 mph, rain totals 0.98 in and 0.98 in. |
| **Root cause** | The host's NVMe drive dropped off the bus and the box needed a power cycle. Not a receiver or driver fault. |
| **Limits** | The values are a second receiver's, with its own sampling minute by minute. Copies already sent to external networks have the gap and stay that way. |

**Provenance:** reported by the host's maintainer in #646 on 2026-12-07; measured in S222 from copies
of both archives. Prod's archive passed `PRAGMA integrity_check`.
