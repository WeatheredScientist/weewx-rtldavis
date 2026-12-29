# Decisions in full: DEC-0100 to DEC-0199

**Maintainer's record, read on demand.** The complete decision texts. The one-row-per-decision index is
[DECISIONS.md](DECISIONS.md). A decision is never edited in place: a later one supersedes it.

<!-- verbatim text starts below this line -->
## DEC-0100 — The InfluxDB rollup is dashboard's to build — a Task, not a weewx write-path change

**Date:** 2026-08-18 (S90) · **Status:** Accepted · **completes** DEC-0095's open InfluxDB half ·
**answers** ops#175 · **applies** DEC-0010

### Context

DEC-0095 settled weewx's own SQLite retention (accept-and-monitor) but left the InfluxDB bucket's
horizon explicitly "against the dashboard, not us" — a cross-repo interface call under DEC-0010,
not a unilateral prune of a shared bucket. ops#175 subsequently logged a mutual wait: weewx's
DEC-0095 comment framed it as the dashboard's call, dashboard's reply said they'd declare a
consumer-contract DEC "once weewx picks a shape" — each side waiting on the other. ops broke the
stall with a strawman: accept-and-monitor for Influx too (its own measured tripwire, not SQLite's
number), plus a permanent daily rollup (hi/lo/mean + running record extremes per station/field) so
dashboard's `card-records` all-time-window queries (dash DEC-0111) survive whatever eventually
happens to raw instead of silently reporting wrong answers. "Who builds the rollup" was left open on
purpose.

### Decision

weewx declines to build it. Recommend dashboard builds it, as an **InfluxDB 2.x Task** — the native
scheduled-Flux mechanism (confirmed 2.x per `docs/INTERFACES.md` §2; Tasks are 2.x's replacement for
1.x continuous queries).

### Reasoning

1. **`docs/INTERFACES.md` already draws this exact boundary, unprompted by this thread**: *"The
   dashboard reads InfluxDB only through its own `eh-proxy`... this repo never sees the dashboard's
   read path. Our responsibility ends at writing the documented schema."* A derived rollup
   measurement is a new read-side artifact computed FROM the schema, not part of what we write.
2. **The rollup protects a dashboard-specific feature** — `card-records`'s all-time windows — that
   weewx doesn't consume and has no way to validate. We'd be building blind for a consumer's own
   correctness property.
3. **dashboard "already runs arbitrary Flux against this bucket"** (ops#175's own strawman, and
   independently true — INTERFACES §2 notes the dashboard's Flux queries are written against our
   field names). A Task is Flux-native. `influx.py` has never written a line of Flux; it's a Python
   `RESTThread` speaking line protocol (DEC-0007). Building this in weewx means this repo learning a
   query language it has no other use for, to solve a problem it doesn't have.
4. **A Task changes neither write path.** It reads the existing raw bucket on its own schedule and
   writes a new measurement, entirely inside InfluxDB. No schema change on our side, nothing for
   `docs/INTERFACES.md` to record, no DEC needed on the write-contract half.

### What this is not

Not a refusal to help, and not a mandate on dashboard. If dashboard's own investigation finds the
Task needs something from weewx's write side — a tag, a field, a schema change — that reopens as a
fresh cross-repo interface conversation under DEC-0010, the same path the still-open station-identity
tag question (BACKLOG.md) would take. This DEC settles only who builds the rollup as currently
scoped, not every future ask.

## DEC-0101 — SMTP TLS went unverified at both alert-mail call sites; the WeatherLink key could leak into weewx.log via exception text

**Date:** 2026-08-18 (S91) · **Status:** Accepted · **extends** DEC-0062's log-egress rule ·
**fixes an unverified-TLS regression** against the pattern `influx.py` already uses · **applies**
DEC-0045's positive-control rule

### Context

S91 ran the full-repo security audit BOOT job 7 scoped at S90 close: four Sonnet-tier finder agents,
each DEC-primed and each covering one file (`rtldavis.py`; `pressure_service.py` +
`dewpoint_service.py`; `weewx_monitor.py`; `ops/rx_experiment.sh`), followed by one Opus-tier
verification pass over everything the finders surfaced. Two files came back clean — `rtldavis.py`,
and `weewx_monitor.py`'s own privilege boundary (the sudo-gated USB reset call DEC-0075 governs).
Two independent findings survived verification at 9/10 confidence, both fixed on the same branch
this session.

### Decision

**1. TLS certificate verification, both SMTP call sites.** `weewx_monitor.py`'s `send_email()`
(`smtplib.SMTP_SSL('smtp.gmail.com', 465)`, the continuously-running production monitor) and
`ops/rx_experiment.sh`'s `send_mail()` (`s.starttls()`, the campaign abort-notification path) both
omitted `context=`. Verified directly against the installed CPython 3.14.5 stdlib, not recalled from
memory: smtplib's fallback (`ssl._create_stdlib_context()`) is an unconditional alias for
`ssl._create_unverified_context()` — `CERT_NONE`, `check_hostname=False`. An on-path attacker
(compromised router, ARP spoofing, DNS spoofing of `smtp.gmail.com`) can complete the handshake with
any certificate and either capture `GMAIL_PASS` (a full-mailbox app password, bypasses 2FA) or
silently swallow the message — for `rx_experiment.sh`, that message is the one channel designed to
reach a human independent of the monitor itself, the same "the alert path looked configured and was
never exercised" shape DEC-0061 already found once via a different bug (env-export, not TLS).
`influx.py`'s `post_request()` already passes `ssl.create_default_context()`; this is a regression
against a pattern this codebase already established, not a novel hardening ask. Fix: `context=
ssl.create_default_context()` at both sites (`import ssl` added to each), guarded by
`tests/test_smtp_tls_verification.py` — AST-checking the `.py` site, text-checking the bash-heredoc
site (the same split this repo already uses for `rx_experiment.sh` elsewhere) — each half
positive-controlled per DEC-0045.

**2. WeatherLink API key redacted before it can reach `weewx.log`.** `pressure_service.py`'s
`fetch_pressure()` builds its request URL with `api-key`/`api-signature` in the query string, then
its broad `except Exception as e:` logged `e` directly via `%s`. `requests`/`urllib3` embed the full
request URL in the string form of any connection-level failure (`ConnectionError`, `SSLError`,
`MaxRetryError`) — reproduced empirically in an isolated venv: DNS failure, connection-refused, TLS
failure, and connect-timeout all leaked the key, 4/4. **New gap, not a DEC-0062 regression**: that
decision fixed a different log line (the startup log) and shipped an AST-based regression test
(`tests/test_pressure_service_no_key_logging.py`) that structurally cannot see this one — the
credential exists only at runtime, inside the exception's `__str__()`, never as a source-level
`self.api_key`/`self.api_secret` reference the checker greps for. `weewx.log` also sits outside
DEC-0047's read-guard (configs only), and DEC-0062's own history records this exact log being tailed
into an agent transcript twice already, for the older, now-fixed leak. **Narrower than DEC-0062's
case, though:** only `api-key` and a timestamp-bound `api-signature` are ever in the URL —
`api_secret` (the HMAC key) never is — so a captured line permits replaying that one exact request,
not minting new ones; real but bounded. Fix: `_redact_secrets()`, a module-level regex scrubbing
`api-key=`/`api-signature=` values by query-param NAME rather than by a known local value
(`get_signature()` can itself raise before `sig` is bound, so no local variable is guaranteed in
scope at the failure point), applied to the exception string before it reaches `log.error`.
`tests/test_pressure_service_no_key_logging.py` gained a second rule: a raw exception object, or a
bare `str()` of one, reaching a log call is now flagged on its own, independent of whether it
mentions `api_key`/`api_secret` by name — positive-controlled against the exact pre-fix line.

### Why this needed a DEC and not just a commit

Both fixes establish a pattern future sessions should reuse rather than re-derive: **(a)** any new
`smtplib` call site in this repo must carry `context=`, now mechanically enforced; **(b)** an
exception object is credential-shaped whenever the code that can raise it built a credential-bearing
URL/command, which an attribute-name-based secret checker cannot see on its own — redact by shape
(query-param name) when the exact secret value may not be reliably in scope, not only by known
variable.

### What was checked and not flagged

`rtldavis.py` (subprocess construction, path/device handling, credential handling, deserialization,
crypto/randomness) and `weewx_monitor.py`'s sudo-gated USB-reset invocation and Gmail-credential
handling end-to-end (DEC-0075's grant, DEC-0076/0084's gate history) both came back clean under two
independent passes each — a finder plus the Opus verification agent — against the audit's
hard-exclusion list (no DOS, no theoretical/non-concrete findings, no re-litigating a settled DEC).
Recorded here rather than as their own DEC since nothing changed; the negative result lives in the
S91 session record.

---

## DEC-0102 — The overnight probe measures DEC-0092's flagged confound directly (11.80x iowait), but a minute-level stall cross-check is mixed, not confirmatory

**Date:** 2026-08-19 (S92) · **Status:** Accepted (measurement) · **extends** DEC-0092/DEC-0097's
flagged confound with a direct measurement · **corrects** a control-bucketing bug in
`ops/proc_probe.py` · **does NOT close** blocker 2 / DEC-0081 · **applies** DEC-0074's
process-evidence rule

### What was measured

Job 6's NAS-side probe (DEC-0098) ran its full scheduled window, 2026-08-19 00:00–05:00 EDT, and
exited cleanly on schedule — verified by process evidence, not computed: `/proc/28699` gone, its
pidfile removed, and the script's own `done pid=28699` line timestamped 05:00:25 against a last
sample at 04:59:49, both in the NAS's own local clock. That resolves DEC-0098's unrecorded-timezone
gap as EDT, not UTC. Harvested read-only (`nasctl cat`, byte-exact against the NAS's own `ls`),
ingested and analyzed with `ops/proc_probe.py`.

### The tool bug this ingest exposed

`--analyze`'s "evening window vs control" comparison bucketed control as *every hour not in 18–21*.
Correct as long as only the evening window had ever been sampled. This session's ingest put
00:00–04:00 data into the CSV for the first time — hours carrying massive iowait (03:00 alone:
1169.8s, vs. 25–48s on a normal daytime hour) — and control's own average absorbed the spike it was
supposed to be a clean baseline against. Printed result: evening ratio 0.43x, readable as a negative
result. Recomputed against a control that excludes both named windows: the evening ratio is actually
**1.82x**, not negative — modest but real, consistent with (not proof of) DEC-0094's original
hypothesis. Fixed in `ops/proc_probe.py`: both windows (`evening` 18–21 DEC-0094, `overnight` 00–05
DEC-0097/DEC-0092) are now named explicitly and excluded from each other's control, not just their
own; a `D hits/sample` ratio was added alongside iowait/runq since it's part of what this DEC
reports. 305/305 tests, ruff/mypy clean.

### The overnight number

Overnight (00:00–05:00) vs. that same clean control: **11.80x iowait ms/sample, 5.82x D-state-hit
ratio, 1.52x runq-wait** — the strongest signal anywhere in the dataset, far exceeding the evening
window's 1.82x. Hour 03:00 alone carries 60 D-state hits and 1169.8s of accumulated iowait against a
normal daytime hour's 1–6 hits and 25–48s.

### What this does and does not tell us

This is the first hard kernel-level measurement of the confound DEC-0092 already named (a sibling
tenant's recurring nightly maintenance, measured at S83 as 00:10→~03:00–05:10, median ~4h20m, over 6
nights) and DEC-0097 already flagged as unresolved against the RF-dead cluster ("not discriminated
against"). The overlap between this measured window and DEC-0092's already-documented span is close
enough to read as the same phenomenon, not a new one — job 6 was built for exactly this (DEC-0097
point 3: "a host starved on I/O could plausibly starve the driver's packet path into the 150s
watchdog... read as RF-dead while the RF is fine").

A second, separate event shares the same night: ops#169 (filed 2026-08-18) documents a coffee-radar
Stage D `--full-refresh` sweep ("live... tonight") that independently drove this NAS to ~41%
iowait, and already names weewx's own continuous InfluxDB writes as a suspected, unconfirmed
contributor. Per coffee-radar's own `BACKLOG.md`, that specific trial was stopped early ("clean at
4/230") and any relaunch is now explicitly held until Campaign B closes (2026-08-23T00:05), agreed at
an S186 working-level exchange — so unlike DEC-0092's window, it is not a recurring confound for
future nights. Its exact stop time isn't pinned down precisely enough here to confirm or rule out
overlap with this specific probe window; DEC-0092's routine window, ops#169's one-off event, or both
together all remain consistent with a single night's data.

**Minute-level cross-check, done and mixed, not confirmatory.** Last night's 4 stall lines in
`weewx.log` (02:55:32, 04:46:57, 05:08:24, 05:29:09) — 2 of 4 fall inside elevated-iowait hours
(02:00, 04:00), but the single highest-iowait hour in the whole dataset (03:00, 1169.8s/60 D-hits)
has zero stalls, and 2 of the 4 stalls fall after the probe's last sample (04:59:49), where no direct
iowait data exists to check them against. This neither confirms nor refutes DEC-0097's
I/O-starvation-trips-watchdog hypothesis on this single night's data.

### Root cause stays open

Blocker 2 is not closed. What changed: DEC-0092/0097's confound now has a real number (11.80x/5.82x)
instead of a qualitative flag, and the I/O-starvation mechanism DEC-0097 proposed is plausible and
un-refuted but not confirmed at minute resolution. A single clean re-run would not settle it either —
DEC-0092's window recurs every night, so isolating it needs multi-night minute-level stall-vs-iowait
correlation, not a one-off retry. Recorded here for the next session picking up blocker 2.

### Cross-repo

ops#169 comment posted with this measurement and a pointer to this DEC — informational, no action
requested from coffee-radar or ops; the existing hold already covers the only lever on their side.

---

## DEC-0103 — The bounds/delta split is the repo's QC convention, and it is ported, not imported

**Status:** Accepted · **Date:** 2026-08-19 (S94) · **Extends:** DEC-0054, DEC-0029 ·
**Applies:** DEC-0006 (honest nulls), DEC-0045 (positive controls) · **Closes:** issue #223 ·
**Part of:** issue #227's remediation sequence (5 of 8)

**Context.** Issue #223 (tier:frontier, from the S91 full-repo audit) bundled four defects in
`dewpoint_service.py`'s `_filter_wind` and argued they were one design gap, not four patches: the
filter never adopted the resync-on-reject and co-null behavior that `rtldavis.py`'s `SensorQC` had
already established as correct in this same repo. The issue left two calls open, and this DEC makes
both.

**Decision 1 — the two reject classes are different things, and the difference is the fix.**
`SensorQC.check()` and DEC-0054 already draw a line this filter did not:

| Class | Meaning | Baseline action |
|---|---|---|
| **Bounds** | the reading is impossible per sensor spec, or internally inconsistent (a gust below its own speed) — positive proof of corruption | leave the baseline **untouched**: the value carries no information |
| **Delta** | the reading is an implausibly large *step* — may be a genuine gust front | **always resync** the baseline, even when rejecting |

That single distinction is what fixes #223's item 1 at the root rather than by whack-a-mole. A delta
reject that does not resync freezes the baseline permanently: every later reading is then measured
against a value the weather has left behind, and real wind is nulled until the weewx process
restarts. `SensorQC.check()` says so in its own comment — *"always resync, even on reject... no
stale-baseline deadlock"* — and this filter simply never inherited it. A 300 s TTL
(`WIND_BASELINE_TTL_SECONDS`, deliberately the same number as `QC_RESEED_SECONDS` and this file's own
`CACHE_TIMEOUT_SECONDS`) adds the second, independent escape: a baseline older than the reception gap
that made it stale is reseeded rather than enforced.

**Decision 2 — port the pattern locally; do NOT import `SensorQC` from `rtldavis.py`.**
The cheaper move is `from rtldavis import SensorQC`: one source of truth, less code. Rejected.
`dewpoint_service.py` today has **zero** imports from the driver, and `docs/INTERFACES.md` states the
repo's contract is the data it emits, not any one consumer or producer — the service is meant to
survive being re-pointed at non-Davis WeeWX, and eventually CumulusMX (PRINCIPLES §1). Importing
would couple a driver-agnostic LOOP-packet service to a vendored fork carrying USB and subprocess
concerns, to reuse ~20 lines of pure logic, for a single field where `SensorQC`'s multi-key
generality is not needed. **The duplication is the cheaper of the two costs, and it is deliberate.**
Recorded here because the reasoning is invisible from the code: a later reader seeing two similar
filters should know the second is a considered port, not drift.

**Consequences — one is consumer-visible.** `windDir` is now nulled in every branch that nulls
`windSpeed` (#223 item 2). Previously a rejected speed left a bare heading to reach loop-JSON,
InfluxDB and every uploader, where it reads downstream as real wind. This follows the driver's own
convention in both places it appears (`_data_to_packet`'s *"the same-packet direction byte is equally
suspect"*, and the calm-air gate's *"no direction when calm"*), and it is narrower than DEC-0054's
frame-level co-rejection — which delta rejects correctly still never trigger. Also fixed: the
cold-start warmup buffer is bounds-checked before it can seed a wrong baseline (item 3), and
`windGust` is bounds-checked independently of `windSpeed`'s presence (item 4) — confirmed unreachable
with today's driver, included anyway because the driver-agnostic goal in decision 2 is the entire
reason this file does not import from the driver.

**Evidence.** 10 tests; 6 of 8 behavioral checks confirmed to fail against the pre-fix file via
`git stash`. **The first attempt at that proof was worthless and looked fine**: all 10 tests failed
pre-fix with `TypeError: unexpected keyword argument 'now'` — the signature change, not the defects.
Re-run with a shim giving the old `_filter_wind` the new signature, so only behavior was under test:
6 fail pre-fix with the exact predicted symptom, 0 after, and the 2 convention locks pass on both
sides by design. Full suite 339/339, ruff/mypy clean (57 files, up from 56 — the count is the only
proof the new file was not silently skipped), secret gate positive-controlled.

**Deploy.** `dewpoint_service.py` is **BAKED into the image**, not mounted — established by
`nasctl inspect` and positive-controlled against a known-mounted file rather than assumed from its
sibling `pressure_service.py`. It ships on an image rebuild, gated behind v2.0.14; an `scp` would be
a silent no-op (DEC-0031). `CONSTANTS.md`'s deploy-layer table did not list this file at all — the
same omission S85 found for `loop_json_writer.py` — and gains a row in this session.

*Rationale:* the repo already had the right pattern and the right reasons; #223 was the cost of not
applying them consistently across two files that do the same kind of work. Porting rather than
importing accepts a small, documented duplication to protect a stated architectural goal — the
alternative trades an invisible coupling for twenty lines saved.

---

## DEC-0104 — DEC-0099's gating premise was wrong: weewx's NAS-LEASE client is host-side and unblocked

**Status:** Accepted (correction of record) · **Date:** 2026-08-19 (S94) ·
**Corrects:** DEC-0099's framing (not its plan's content) · **Applies:** DEC-0074 (verify, don't
recall) · **Answers:** the weewx half of ops#169 · **Does NOT adopt** — the adopting DEC is S95's

**Context.** The owner raised ops#169's priority at S94 close: act within the next few sessions.
DEC-0099 (S90) had recorded weewx's adoption as "deferred to the v2.0.14 window", on the grounds that
the one committed-unbuilt lever — InfluxDB `post_interval` deferral — needs `influx.py`, a RESTThread
*inside* the container, to see `LEASE_DIR`, which the container's fixed mount set excludes. That
reasoning is correct **for that lever** and was over-generalized into a gate on the whole client. A
first S94 attempt to act on it amplified the error into `BOOT.md` as a hard deadline ("ship the mount
in the v2.0.14 cut or lose a recreate cycle").

**What re-reading the actual spec establishes.** `eaglehunt-ops/NAS-LEASE.md` §9 had already settled
this, before either framing was written: weewx's client's **"natural home is host-side"**, chosen
precisely so adoption does not cost a release-class recreate.

| Half | Where it runs | Container change? |
|---|---|---|
| **Holder** — wrap the NAS image build (DEC-0078) | the NAS **host** (`docker build`) | **none** |
| **Observer** — read the lease, append `heavy-io.log` | `weewx_monitor.py`, already host-resident, 30 s poll, sees the volume natively | **none** |
| **Yield** — InfluxDB `post_interval` downshift | inside the container | **yes** — the only thing the v2.0.14 mount buys |

So adoption is **not** gated on v2.0.14. The mount remains worth taking opportunistically while the
container is being recreated anyway, but skipping it costs one optional lever, not the client.

**Two further findings from the same read.**

1. **The "two strands" on ops#169 are one strand.** coffee-radar's disk-contention handshake **is**
   this lease: their DEC-0181 Stage 2 landed *as* OPS-DEC-0107. Stage 1 (`--blkio-weight` caps) is
   coffee-radar-unilateral and requires nothing from weewx. There is no second protocol pending, and
   the question S94 nearly posted to ops#169 was already answered in coffee-radar's own `BACKLOG.md`.
2. **★ weewx's adoption is the event that LOCKS the protocol's constants for every tenant.** §5 holds
   them UNLOCKED "until the second adopting DEC lands"; HLF's DEC-0177 was the first. This arrives
   disguised as a merge-order side effect and should be taken deliberately — any amendment weewx
   wants raised on ops#169 *before* its own client DEC lands.

**Pre-flight, verified rather than assumed (DEC-0074).** `LEASE_DIR` exists at
`/volume1/docker/nas-lease/`, mode `drwxrwxrwt` (1777, as §5 specifies) — the one-time owner step is
already done; `heavy-io.log` is live and HLF is renewing against it in production (held ~8.7 h on
2026-08-19, 04:56Z→13:39Z on an 8 h TTL, released `outcome: step-failures`). A weewx client is Python
`fcntl.flock()`, no binary (§9). **Still unverified, and owed before any client ships:** that weewx's
runtime user can create/rename in `LEASE_DIR`; `O_CREAT|O_EXCL` atomicity on the btrfs mount; a
cross-tenant-visible log append. **weewx has no declared renewal floor** (§5: "none declared") —
wrapping the build requires declaring one. §8 already ranks that build, ~08-23, as the protocol's
first cross-tenant exercise.

**Red lines the spec already records for us, restated so they are not re-derived:** the SQLite
archive commit is **never** deferred (the engine restarts after a 120 s busy wait; this station runs
a non-stock `timeout=30` because a 6 s reader lock once cost a 5–10 min outage), and `loop-data.txt`
carries a **hard 30 s ceiling** — the eh-proxy 503s past it and the dashboard treats that as
authoritative station-down. Any lease write is in-place (seek+write+truncate), **never**
`loop_json_writer.py`'s tmp+`os.replace` idiom, which the spec names as silently stranding a flock on
an unlinked inode (DEC-0051).

*Rationale:* DEC-0099 reached the right plan through a premise that would have cost a session waiting
on a recreate it never needed, and the correction is only visible by reading the shared spec rather
than this repo's own record of it. Logged as its own entry because `BOOT.md` is rewritten every
session and a finding left only there evaporates at the next close — while DEC-0099 would have stayed
greppable and wrong.

---

## DEC-0105 — `docs/GOTCHAS.md`: traps are durable, so they leave the always-load tier

**Status:** Accepted · **Date:** 2026-08-19 (S94) · **Follows:** DEC-0072 (standing watches →
`BACKLOG.md`, S67) · **Serves:** DEC-0063's tiering · **Applies:** STANDARD rules 1 and 5 ·
**Answers:** ops#173 (weewx half)

**Context.** `BOOT.md` reached **4,866 tok against a 2,500 cap — 195%**, worse than the 4,427 ops#173
last recorded, because S94 itself added ~1,000 (two DECs and an owner-raised cross-repo item). Four
prior trimming passes (S84) had applied rule 1 as written and moved the number ~50 tok net: deleting
resolved items cannot keep pace with a file that absorbs a session's state every close.

**Decision.** The gotchas block — ~1,700 tok, **41% of the file** — moves to `docs/GOTCHAS.md`, an
on-demand artifact with a `MANIFEST.md` row. The test that justifies it: **BOOT holds what expires at
a session close; a trap in reading a signal never expires.** Nothing in that block was session state,
so none of it belonged in the always-load tier — the same reasoning DEC-0072 used for standing
watches, applied to the other large durable block BOOT had accumulated.

Organized into four sections (false signals · git/PR/handoff · NAS and campaign · liveness and
deployment) so the MANIFEST row can name a **trigger** rather than a topic. An index entry that says
"read this sometimes" is not lazily loaded, it is unread.

**The structural claim, and its one condition.** The cap holds only if **new traps are appended to
`GOTCHAS.md`, never to `BOOT.md`**. That instruction is stated in both files, but `BOOT.md` is
rewritten every session and cannot carry a durable rule — so `MANIFEST.md`'s row is the load-bearing
copy. If a future session appends traps to BOOT again, this decision has failed and the file will
re-cross the cap within a few sessions at S94's observed growth rate.

**Rejected: distributing the entries into the canonical docs** (`CONVENTIONS.md`, `ARCHITECTURE.md`,
`CAMPAIGN-B-RUNBOOK.md`) by topic. Each entry would land in a defensible home, but the *class* would
stop existing — and the class is the point: these are traps in **using a tool or reading a signal**,
not facts about how the system is built. The canonical docs say what things are; this one says how
they mislead. Splitting them also multiplies the chance one is silently lost in a move.

**A rule-5 trap found while doing this, worth recording because the remedy text does not warn about
it.** The first draft of the new file also pulled in the gate commands, the baked-vs-mounted deploy
table, and the pyc cache from `CONVENTIONS.md` / `CONSTANTS.md` / `ARCHITECTURE.md` — it read as
completeness. It is STANDARD rule 5's defect exactly: a second copy is not redundancy, it is what
drifts. Eight entries removed, and the file now states the exclusion inline so the next editor does
not re-add them. **Generalizable: moving content OUT of a tier-1 file invites duplicating the
canonical docs INTO the new one, because the new file feels like it should stand alone. It should
not.**

**Cost, taken deliberately.** `MANIFEST.md` goes **1,096 → 1,226 tok** (+130) for the row plus an
honest restatement of its own carried figure, which said "~1.1K" and would otherwise have kept saying
so — the carried-stale-figure shape DEC-0083 exists to stop. That file remains over its own 1,000 cap
under the documented OPS-DEC-0101 carry, where `docs/` rows are named as rule 9's reserved exception.
**130 tokens there bought ~1,700 out of the always-load tier**, and an unindexed artifact is a lost
one.

**Result:** `BOOT.md` **4,866 → 2,406 tok**, under cap for the first time since before S83, measured
the sweep's way (`LC_ALL=en_US.UTF-8 wc -m` / 4, OPS-DEC-0089) against the pushed `dev` tip.
**ops#173 deliberately left OPEN** — the result was posted to the thread rather than the issue closed,
because `MANIFEST.md` is still over its own cap and the automated sweep, not this repo, is the thing
that should call it green.

*Rationale:* rule 1's "delete resolved items" is necessary and, at this file's size, insufficient —
four passes proved it. The remaining bulk was not stale, it was **misfiled**: durable content sitting
in the tier reserved for what changes every session.

---

## DEC-0106 — The crash-loop that wasn't: an undated, accumulating log tail reads history as now

**Status:** Accepted (measurement + fix) · **Date:** 2026-08-20 (S95) · **Refutes:** #245 / ops#184's
crash-loop reading, **not** the owner's trend observation · **Applies:** DEC-0045 (positive control),
DEC-0074 (a file/counter proves the artifact, never the process) · **Extends:** DEC-0067's freeze
taxonomy with a fourth class · **Does NOT touch:** blockers 1 and 2

**Context.** #245, cross-tracked as ops#184 and labelled tier:frontier, reported `weewx-rtldavis-v2`
crash-looping: `RestartCount: 0` while the container's stdout showed RTL-SDR re-detection cycling
repeatedly inside a 30-line tail, with HLF observing stale rows downstream. The owner added the part
that mattered more than the snapshot: *"I have been noticing a lot more crashes of weewx lately, it
used to be super stable."* A trend claim, not a one-off.

**The measurement.** weewxd logs `Initializing weewxd version` once per start, timestamped, and
`weewx.log` rotates daily — so the restart history is directly countable, per day, for a month.
Aug 15–19 returned **exactly 4 startups a day, every one at HH:05 ±30 s**: 00:05, 06:05, 12:05,
18:05. Those are precisely the four scheduled Campaign B arm swaps, 6 h apart. **Zero off-schedule
restarts in five days.** The contrast case sits in our own history: 2026-08-06's `journal_mode`
crash-loop ran **07:18:55, 07:20:18, 07:21:39, 07:22:25, 07:23:08, 07:23:58, 07:25:48** — seven
starts in seven minutes, 43–90 s apart. **The healthy and pathological signatures differ by three
orders of magnitude**, which is why this was answerable at all.

**Why the report looked exactly like a loop — three things compounding, none of them a misreading.**
Container stdout carries **no timestamps**. **`docker restart` does not increment `RestartCount`**,
so the reported `RestartCount: 0` was truthful *and* carried no information about the process. And
the container object was **8 days old and restarted rather than recreated**, so its stdout
accumulated every restart into a single stream. Net effect: ~32 routine restarts stack up
consecutively, and a 30-line tail shows about four of them back-to-back that are in fact **six hours
apart**. Corroborated by count: in a `--tail 200` window the three restart markers (`Starting
weewx`, `Bias-tee`, tuner detection) each appear **exactly 27** times — 27 × ~7 lines ≈ 189 against a
200-line cap, so 27 is itself truncation and the true figure is ~32 = 8 days × 4/day.

**The owner's trend observation is correct, and the cause is benign.** Restarts per day, measured
across the rotated logs: **0/day Jul 20–24** (no campaign), 1–5/day Jul 25–Aug 2 (Campaign A),
**mostly 0/day Aug 3–14** (between campaigns), **4/day Aug 15–19** (Campaign B). So "it used to be
super stable" is literally accurate — between campaigns the rate is *zero*, and Campaign B introduced
four deliberate restarts a day. Every elevated non-campaign day has a known cause: Aug 6 = 7 (the WAL
loop), Aug 11 = 10 (the v2.0.13 deploy), Aug 10 = 3 (v2.0.12). **The zeros were positive-controlled,
not assumed** (DEC-0045): Aug 3's log is full of normal data through 23:59 and contains zero `weewxd`
events, so the zero is real rather than a grep artifact.

**HLF's staleness is not ours.** Through their reported window (19:45–20:07Z = 15:45–16:07 EDT) weewx
was adding archive records **every minute** and publishing to InfluxDB **every minute, successfully**
— `Influx: Published record`, no errors in-window. The day's four driver stalls sat at 02:55, 04:46,
05:08 and 05:29 EDT, DEC-0097's overnight cluster, hours away. The weewx side was healthy end to end
during that window, so the staleness originates downstream — InfluxDB ingest/query or HLF's own read
path. Redirected on the thread rather than left filed against this repo.

**The defect this exposed is structural, and the obvious fix would not have worked.**
`soak_check.sh` computed a real banner count with `grep -c` and then tested only non-zero, so one
banner and fifty read identically green — the gap the S94 session's own soak ran through twice while
#245 was live. But **raising that to a count would still have failed**, because `entrypoint.sh`
`exec`s weewxd: weewxd *is* pid 1, its death takes the container with it, and therefore **every
container lifetime contains exactly one startup banner.** A restart loop is structurally invisible
inside a "since container start" window; it exists only *across* container lifetimes. **So the
detector reads a fixed 6 h window instead**, and fails when two consecutive starts are **<1800 s
apart** — scheduled swaps are 21,600 s apart and real loops are 43–90 s, so the threshold sits in a
gap two orders of magnitude wide. Positive-controlled over 7 cases against the real Aug-6 timestamps,
including both sides of the boundary (1799 s fires, 1800 s does not) and a loop hidden beside a
legitimate swap.

**A rotation trap, caught in verification and proven in production.** The first draft grepped only
the current `weewx.log`. But that file **rotates daily**, so a 6 h window run after midnight spans
two files — the same trap the `mon_resets` check already documents for `weewx_monitor.log`, and the
worst possible place to repeat it, since DEC-0097's stalls cluster at 00:00–04:00. The fix reads
yesterday's rotated file first, and the very first live run (00:0x EDT) proved it was load-bearing:
the window's only start lived in the **rotated** file, so the unfixed version would have reported
**0 starts — a false green** at exactly the hour the real trouble happens.

**Found and filed, not fixed here.** The same rotation blindness affects the soak's *pre-existing*
window computation, which cuts from the first line matching the container-start hour and so collapses
to the new day's log after midnight; four window-scoped checks (startup banner, driver version,
`sensor_qc`, `log_humidity_raw`) currently WARN as artifacts of that, not as findings. Separately,
the long-standing `stdout is chatty — 162 lines` WARN is now **explained**: it is accumulated restart
output on an 8-day-old container, permanent until the next recreate, and not "freeze fuel". Both are
follow-ups rather than in-scope edits, per DEC-0014.

*Rationale:* the reusable lesson is not about Docker. It is that **an unbounded, undated log tail
silently reports history as though it were now**, and every instinct available at the time — the tail
looked frantic, the counter said zero, the soak said green — pointed the same wrong way. What broke
the tie was the one signal carrying *timestamps*, which turned an unfalsifiable impression into
arithmetic. DEC-0074 said a file proves the file and never the process; this extends the same shape
to counters and tails. The owner's "more crashes lately" was the most reliable instrument in the
report, and it deserved a measured answer rather than a reassurance.

---

## DEC-0107 — ops#169 pre-flight: both weewx lease roles are non-root, and the spec gets corrected before adoption locks it

**Status:** Accepted (pre-flight + negotiated positions) · **Date:** 2026-08-20 (S96) ·
**Follows:** DEC-0104 · **Answers:** ops#169's second-tenant round ·
**Deliberately NOT the adopting DEC** — see §What is still owed

### Context

DEC-0104 corrected DEC-0099's gating premise and established that weewx's `NAS-LEASE` client is
host-side and unblocked. It left four things explicitly owed before any client ships: that our
runtime user can create/rename in `LEASE_DIR`, `O_CREAT|O_EXCL` atomicity on the btrfs mount, a
cross-tenant-visible log append, and a declared renewal floor. This session ran that pre-flight
against the live box and settled the resulting spec corrections directly with coffee-radar (their
S205), at the owner's direction, with eaglehunt-ops kept informed throughout.

### The decisive finding: both weewx lease roles run non-root

coffee-radar's ops#169 comment reasoned that both uid gaps would be moot for weewx *"if your client
runs as root under DSM the way your rx_experiment tasks do."* Those tasks **are** DSM root tasks —
but neither of them is the lease client. The two halves that would carry it are **two different
non-root accounts**:

| Role | Runs as | Established by |
|---|---|---|
| **Observer** — read the lease, append `heavy-io.log` | `weewx-monitor`, uid 1031 | DEC-0009's least-privilege account; sudo scoped to `usb_reset.sh` alone |
| **Holder** — wrap the NAS image build (DEC-0078) | the owner's own NAS account, non-root — **named only in the gitignored local-infra doc** | ownership of every `build-v2.0.*` directory under the project root, read this session |

So **weewx is the first tenant these gaps actually bite.** HLF and coffee-radar are both uid 0 today,
which is precisely why three nights of production never surfaced them — every writer so far happened
to be root, so the mechanism looked proven in the one dimension nobody had tested.

**Widening the monitor's sudo grant to work around a file mode was considered and rejected outright.**
That trades a documented security decision (DEC-0009) for a `chmod` somebody else can make.

### The two gaps, and what each costs us

- **Gap A — `heavy-io.log` is `root:root 0644`.** Any non-root tenant gets `EACCES` on append. This
  blocks our holder's **mandatory** `acquired`/`released` events (§4), which is the entire artifact
  §8 designates our ~08-23 image build to produce.
- **Gap B — `LEASE_DIR` is `1777`.** The sticky bit restricts unlink to the file's owner, so §3's
  *"any tenant may break a stale lease"* is unexecutable for us: a stale root-owned lease blocks our
  `O_CREAT|O_EXCL` acquire for the whole 8 h TTL and we run permanently un-announced.

**Gap A is worse than `EACCES` makes it sound, and this is the repo's signature failure shape.**
HLF's client appends under `|| :` and reports `log append failed (non-fatal)` (`hlf_capture.sh:837`)
— correct for their nightly, but it means a non-root tenant does not *error*, it **silently writes
nothing and exits green**. Our whole cross-tenant exercise could complete "successfully" and produce
no artifact at all. A green result from a path nobody has exercised is not evidence (DEC-0045).

### Positions weewx took, and why

1. **Gap B → option (a), drop the sticky bit to `0777`.** Not hypothetical: of the three nightly
   holds in the live log (08-18/19/20), **both that had completed released `outcome: step-failures`**
   — the third was still held when we read it. A nightly that routinely ends in step failures is one
   whose launcher dying mid-hold is a real shape, not a thought experiment. Option (b) — document the asymmetry and let unprivileged tenants
   proceed un-announced — trades a *possibility* for a *certainty*, and lands that certainty on the
   least-privileged tenant.
2. **`chattr +a` on `heavy-io.log`, proposed as optional hardening.** Sticky was *incidentally* the
   only thing protecting the log from unlink — a fact nobody had priced, because sticky had only ever
   been weighed against §3's break clause. Append-only is strictly better than sticky was here: it
   blocks unlink **and** truncate, needs root to set or clear, survives `0777`, and it *enforces*
   §4's "append-only JSONL" instead of leaving it a convention. **Support on this DSM/btrfs build was
   unverified when proposed**, so (a) was deliberately chosen to stand on its own without it. It has
   since been run **and confirmed set by direct observation** — see §What is still owed.
3. **Sequencing: the spec edits and both chmods land BEFORE either client DEC.** §5's constants lock
   at the *second* adopting DEC; locking a spec both tenants already agree is wrong, purely to unlock
   and re-amend it, is churn. Fixing first also **dissolves the who-goes-second question**, which was
   otherwise about to be settled by date coincidence. weewx stated deliberately that it does not care
   whether it goes second, rather than defaulting into it.

### The cost of our own recommendation, priced in writing

Dropping sticky **widens an already-accepted §11 gap**. Under `1777`, unlink is owner-or-root only,
so a non-root tenant cannot remove a *valid* foreign lease even by accident. Under `0777` any tenant
can unlink any lease at any time, including one actively held — after which the holder keeps its
flock on the now-unlinked inode and renews into it unaware, every observer reads the slot as **free**,
and a second heavy job starts. That is exactly the state §3's in-place-renewal rule exists to prevent,
reached by a different route.

This does not change the recommendation — §11 already accepts wrong-lease deletion at these stakes,
and (a) widens it from a same-owner race to an any-tenant one, against (b)'s guaranteed silent
stranding. A low-probability failure that leaves evidence beats a certainty that leaves a hole. But
it is recorded because **naming the cost of your own preferred option is the only way it gets weighed
at all**; `chattr +a` does not cover this, since it protects the log and not the lease.

### Considered and discarded, so it stays discarded

**Break-by-takeover-in-place** — instead of unlinking a stale lease, open `O_RDWR`, take the flock,
re-verify expiry *under* the lock, and rewrite in place. It fixes Gap B without touching sticky and is
genuinely more atomic than rm-then-create. **It fails at release:** a non-root tenant that takes over
a root-owned lease can never unlink it afterward under sticky, so the file becomes permanent and every
subsequent `O_CREAT|O_EXCL` acquire fails **protocol-wide**. Checked against HLF's real acquire and
release code (`hlf_capture.sh:864-876`) before discarding, not reasoned about in the abstract.

### Our declared renewal floor — dated DATA, not a constant (§5's own rule)

`docker build` is a **single invocation with no natural mid-job checkpoint**, so our holder never
renews. This is a third holder shape the spec does not describe — §5's `TTL ≥ 3× renewal_floor_s`
reads as though renewal were mandatory. Our honest declaration is `renewal_floor_s` = the whole
expected job duration. From DEC-0078's ~10 min v2.0.12 build: **floor 600 s, TTL 3600 s** (above the
naive 1800 s, for cold-cache and slower-build margin). **To be re-pinned against the real ~08-23
wrapped build** rather than letting one release's number harden into a constant.

### A secret-hygiene near-miss, caught by another tenant

Verifying the holder's uid meant reading it off the NAS build directories, and the literal account
name then went into three peer messages. **coffee-radar flagged it unprompted**, applying their own
repo's never-commit reflex to a shared surface. Verified rather than assumed: that name appears in
**zero tracked files** here, and our commits are authored under a GitHub `users.noreply` address, so
it is not in the public history either — it is the owner's personal login *and* the local part of the
personal email.

**The hazard was ahead, not behind:** weewx's adopting DEC lands in a **public, permanent** repo, so
the literal name would have travelled from a transcript into published history. The working line,
now applied in this file: **the build account never; `weewx-monitor` and its uid whenever useful**,
since those are deliberately documented already (`docs/ARCHITECTURE.md`, DEC-0009). Nothing to rotate
— a login name is not a credential. This is DEC-0047's rule arriving from an unexpected direction:
the gate guards commits, and the exposure route was a *read* that fed a *future* commit.

### What is still owed, and why this is not the adopting DEC

**Landing an adopting DEC is the event that locks §5's constants for every tenant** (HLF's DEC-0177
was the first). It must therefore lock a *corrected* spec. Items 1 and 2 below closed during this
same session; **item 3 is the only one still open**, and it is not ours:

1. ~~Owner runs `chmod 666` on the log and `chmod 0777` on `LEASE_DIR`.~~ **DONE, same session, and
   verified independently rather than taken on report** (a peer's "it's live" is a claim, not a
   result): `nasctl ls` returns `drwxrwxrwx` on `LEASE_DIR` — sticky dropped — and `-rw-rw-rw-` on
   `heavy-io.log`. **Both gaps are closed on the box before our holder exercise ever runs.**
   **`chattr +a` is also CONFIRMED SET** — owner-run `lsattr` returns `-----a------------`. It got
   there the long way, and the detour is the point: it was run under sudo and reported no error,
   which coffee-radar read as its success signature (correct as a general rule). We declined to
   close on that, because **this box is the origin of our sharpest counter-example** — Synology's
   `db` log driver **accepts `max-size` and silently ignores it** (DEC-0036: 7 h of prod lost to a
   cap that was never real). On *this* hardware, absence of an error is weaker evidence than
   elsewhere. The cost of converting inference into observation was **one read-only command**;
   a write-based probe was explicitly rejected, since it would confirm the attribute by attacking
   the attribution record. **All three fixes now rest on direct observation, none on report.**
   The existing `heavy-io.lease` remains 0644 from its pre-change creation, which is harmless
   (world-readable is all an observer needs) and is exactly what item 3 future-proofs.
   **NAS mutations on a shared resource stayed owner-run throughout — neither tenant session
   executed them.**
2. ~~eaglehunt-ops lands the `NAS-LEASE.md` diff.~~ **DONE, same session — `NAS-LEASE.md` v1.4,
   commit `63e2afc`, `OPS-DEC-0110`**: §4 log kept 0666 · §5 dir cell `1777`→`0777` · §3 holders set
   the lease mode explicitly after create · §5 non-renewing-holder line · §5 weewx floor row · §11
   the widened-unlink sentence. Identities kept generic in the spec text, as asked.
3. ~~HLF patches `hlf_capture.sh:872`.~~ **DONE, same session — their PR #388, merged and deployed
   (`066bbf9f`).** The `set -C` create takes `0666 & ~umask`, so today's 0644 was root's umask being
   lucky, not a rule; under a stricter umask it yields 0600 and silently degrades **every** observer
   to `couldn't tell` for the whole hold. Routed to HLF directly rather than through the issue
   mirror, because a patch needs a file and a line and that does not survive a paraphrase — which
   is also what let them find **a second create we had not flagged**: the steal-then-acquire retry
   path. Had they patched exactly what we reported, the bug would have survived in the branch that
   only runs after a crash, i.e. precisely when the lease matters most. Their fix covers both and
   carries a 0077-umask regression test.

**So all three closed inside this one session, and the round is fully closed** — nothing outstanding
on the NAS-LEASE front from any tenant. weewx's adopting DEC is therefore no longer blocked on anyone
else; it waits only on our own client, and lands with the ~08-23 image build, taking **the next free
number at that time** (not reserved here, since the gap may hold other decisions).

*Rationale:* the reusable lesson is that **a mechanism can look production-proven and still be
untested in the only dimension that matters.** Three nights of `heavy-io.log` proved the protocol
worked *for root*, and every tenant reasoned from that — including, initially, about weewx.
What broke it was not cleverness but reading the actual uid off the actual box instead of inferring it
from a sibling script's behavior, which is DEC-0074's file-proves-the-file rule applied to identity.
The second lesson is procedural and worth as much: the two findings that most improved the outcome
(sticky was also protecting the log; the account name was about to be published) each came from the
*other* tenant looking at our situation, and both arrived because the round was conducted directly
between sessions rather than as alternating comments on an issue.

## DEC-0108 — weewx's NAS-LEASE holder client ships as `ops/nas_build.py`, scoped to the wrapper alone

**Status:** Accepted (design + build) · **Date:** 2026-08-20 (S97) ·
**Follows:** DEC-0107 · **Implements:** the holder half of `NAS-LEASE.md` §6/§9 ·
**Deliberately NOT the adopting DEC** — see §What this does not do

### Context

DEC-0107 closed the round of spec corrections with coffee-radar: "weewx's adoption is no longer
blocked on anyone else... waits only on our own client." This session built that client, ahead of
the ~08-23 v2.0.14 build so the mechanism is tested and boring by the time it runs for real,
rather than assembled under time pressure on the night itself.

### What shipped: `ops/nas_build.py`

A generic lease-holder wrapper: `python3 ops/nas_build.py --job <name> -- <command>`. Acquire is
`O_CREAT|O_EXCL` on `heavy-io.lease`, immediate explicit `fchmod 0644` (§3 v1.4's own rule — a
shell/language default takes `0666 & ~umask`, and a restrictive holder-side umask would silently
ship an unreadable lease, exactly the near-miss DEC-0107 found and fixed on the box), then an
exclusive `flock` held for the wrapped command's whole run. Release removes the lease file and
appends a `released` event with a truthful `outcome` (`clean` / `build-failed` / `crashed`),
wrapped in `try/finally` so a crash still releases rather than abandoning the file to sit until TTL
expiry. A stale foreign lease (flock free **and** `expires_at` passed — both, not either) is broken
and logged as `broken`, naming the stale tenant/job; anything else — a valid lease, or one that
can't be read at all — defers, never proceeds un-announced.

**Generic on purpose, not build-specific:** `NAS-LEASE.md` §6 names TWO holder cases for weewx —
the NAS image build, and manual bulk historical analysis. A wrapper that only knew about `docker
build` would need a second implementation for the other case; wrapping an arbitrary command serves
both from one script.

**Language: Python**, matching two independent signals rather than either alone: `NAS-LEASE.md` §9
already assumed "a weewx client would be Python via `fcntl`, no binary involved" during the
original design round, and this repo's own `ops/` already splits work that way — Python for
protocol/data logic (`campaign_analyze.py`, `freeze_baseline.py`), bash for process orchestration
(`rx_experiment.sh`, `soak_check.sh`).

**Preserves the existing `BUILD-EXIT` marker convention** (`CONSTANTS.md`: verify a build by that
marker, never a pipeline exit code) — but implemented correctly via `subprocess.Popen`'s own
`returncode`, which has no pipeline stage to lose the real exit code in. The manual convention
exists specifically because `docker build ... | tee build.log; echo $?` reports `tee`'s exit code,
not the build's; a Python wrapper reading `Popen.returncode` directly never has that failure mode
to guard against in the first place.

### Scope decision: holder only — the observer side is recorded, not built

`NAS-LEASE.md` §3's read protocol (checking OTHER tenants' leases and downshifting) is explicitly
optional infrastructure for weewx today, for a concrete reason rather than a deferral-by-default:
**weewx has no live downshift lever to act on a "held" verdict.** §6 lists weewx's levers as *live
today: none*; the `current.json` cadence lever is already spent (~1,150/day residual headroom,
nobody plans around it); the InfluxDB `post_interval` deferral is committed-unbuilt and needs
in-container reach this host-side client doesn't have. A courtesy read that can only ever log
`observed-held` and take no other action has a real but currently-unclear benefit — it produces a
data point for the correlation work §4/§8 describe, but nothing this session could point to as
using it. Building it now would be scope growth past "first holder exercise" for a benefit not yet
established. **Recorded here so the option isn't silently lost**, not because it's rejected — the
natural trigger to revisit is the InfluxDB deferral lever actually getting built, at which point an
observer with something to act on is a different, stronger case.

### Provisional constants, to be re-pinned

`RENEWAL_FLOOR_S = 600` / `TTL_S = 3600`, taken as-is from §5's table — DEC-0078's ~10 min v2.0.12
build, explicitly marked there as "placeholder, not measured on the wrapped build." They ship
unchanged in this commit. The ~08-23 v2.0.14 build run under this wrapper produces the first real
measured duration for weewx's holder shape; re-pinning these two literals against that number is
the one piece of this work that cannot happen before the event itself, and is what the eventual
adopting DEC's own numbers rest on.

### What this does not do

- **Does not touch the rest of the ~08-23 release sequence.** `CAMPAIGN-B-RUNBOOK.md`'s existing
  "Release mechanics" list (promote+tag, rebuild, push, regenerate `SCHEDULE=` dates, bump
  `EXPECT_IMAGE`/`EXPECT_DRIVER`) stays exactly as manual as it is today — this wraps only the
  `docker build` invocation itself, not the pipeline around it.
- **Does not build the observer/downshift side** — see above.
- **Is not the adopting DEC.** `NAS-LEASE.md` §5's constants stay UNLOCKED until that DEC lands
  with the ~08-23 build, carrying the real measured floor/TTL and taking the next free DEC number
  at that time.

### Testing

14 new tests (`tests/test_nas_build.py`), exercising a real `flock()` against a `tmp_path` lease
directory rather than mocking it — `flock` is real POSIX and behaves identically on macOS and the
NAS's Linux/btrfs. Covers: explicit `fchmod` winning against a hostile umask (the exact production
near-miss `NAS-LEASE.md` v1.4 documents and DEC-0107 found on the live box); validity as
flock-held-**OR**-unexpired, not either alone (a wedged-but-alive holder past its own TTL must not
be broken); a stale break firing only when both conditions hold; a torn/malformed lease read as
"couldn't tell," never "free" (never broken on a guess); the real subprocess exit code surviving
through to both the `BUILD-EXIT` marker and the log's `outcome` field; and the lease releasing
(outcome `crashed`) even when the wrapped command can't start at all. 373/373 full suite, ruff
clean, mypy clean (61 files, confirming both new files were checked, not skipped), secret gate
clean.

## DEC-0109 — Retire P0.5's last follow-on: Keep-a-Changelog headings + DECISIONS entry-skeleton convergence

**Status:** Accepted (retirement) · **Date:** 2026-08-20 (S98) ·
**Closes:** ROADMAP.md's P0.5 (the only remaining checkbox)

### Context

ROADMAP.md's P0.5 section ("Governance alignment across the family") has carried one unchecked
follow-on since S25 (2026-07-05, ~72 sessions ago): "Keep-a-Changelog headings + DECISIONS
entry-skeleton convergence (proposed S25, never picked up)." S98's job list flagged it for a
discovery pass before any scoping — check what S25 actually proposed before building anything.

### The original proposal is unrecoverable

No session transcript survives: local retention for this repo's Claude sessions starts
2026-07-21, sixteen days after S25. S25's own `CHANGELOG-ARCHIVE.md` entry (`[S25] — 2026-07-05 —
Finish the S24 review fixes`) is entirely about unrelated code-quality fixes (owm.py RESTThread
rebase, influx.py TLS verification, dead-code removal, SPDX headers) — the changelog-format idea
was never written up anywhere beyond ROADMAP's own one-line bullet. That bullet is the entire
surviving record of what was proposed.

### Checked: is this repo behind a family standard? No.

- weewx's own `CHANGELOG.md`: free-form narrative prose per session, no Keep-a-Changelog-style
  headings (Added/Changed/Deprecated/Removed/Fixed/Security).
- eaglehunt-weather-dashboard's `CHANGELOG.md`: same — free-form prose, no such headings.
- hyperlocal-forecast: no separate `CHANGELOG.md` at all; `docs/DECISIONS.md`/`-FULL.md` serve
  that role.

Nobody in the family adopted this. There is no existing target to converge toward, so
"convergence" cannot mean catching up to a sibling.

### The DECISIONS half is separately moot

`docs/DECISIONS-FULL.md` has, since S25, organically grown its own working skeleton — a
`**Status:**`/`**Date:**`/`**Follows:**`/`**Answers:**` metadata line plus a `### Context` section,
consistent across recent entries (DEC-0107, DEC-0108, this one). That happened entirely
independently of `CHANGELOG.md`. It converged with itself; there is nothing left to reconcile.

### The judgment call: not just absence of evidence

Beyond the missing rationale and the lack of a family precedent, retrofitting Keep-a-Changelog's
Added/Changed/Deprecated/Removed/Fixed/Security categories onto this repo's actual entries would
likely make them worse. Entries here are dense, cross-referencing narratives — a single bullet
routinely spans a shipped fix, the measurement behind it, the PR, and a cross-repo pointer (see
DEC-0108's own CHANGELOG entry, above). A rigid single-facet schema built for simpler,
one-thing-per-line projects would fragment that causal narrative rather than clarify it. 72
sessions unclaimed, zero family adoption, and an architectural reason it likely never took hold
are read together as a real signal, not a gap waiting to be filled.

### Disposition

ROADMAP.md's P0.5 line struck through as retired (not done); P0.5 as a whole is now fully closed —
nothing carries forward.

## DEC-0110 — Archive-level reception-quality wind guard, in response to ERR-0004/ERR-0006

**Status:** Accepted (design + build) · **Date:** 2026-08-20 (S98) ·
**Follows:** ERR-0004, ERR-0006 (`docs/DATA_ERRATA.md`) ·
**Implements:** the `BACKLOG.md` "Reception-quality-correlated wind guard" proposal

### Context

`ERR-0004` (2026-07-27) and `ERR-0006` (2026-08-20) are the same blind spot recurring
independently: a mid-magnitude phantom wind reading (37–39 mph from calm) that passes both
`rtldavis.py`'s bounds check (0–200 mph) and `dewpoint_service.py`'s 75 mph/packet delta cap,
because a genuine squall gust of similar size is real and routine — tightening either threshold
risks false-rejecting real weather, and `ERR-0004`'s own writeup already established that. Neither
incident had another field in the same corrupted frame also fail bounds, so DEC-0054's frame
co-rejection had nothing to trigger on.

Both incidents share a signal neither filter consults: `rxCheckPercent` for that one archive
minute collapsed to 13.2%/9.2%, against a 60–90%+ baseline every surrounding minute.

### Measurement (owner-requested before any design was fixed)

Queried the full archive (93 days, 129,607 records, 87,310 with non-null `rxCheckPercent`) to
check the one thing that would have made this design actively harmful: does genuine severe
weather also degrade reception at this station (e.g. rain/wind attenuating 915 MHz)? If so, a
reception-based guard would silently discard exactly the extreme-weather data a station exists to
capture.

- **`rxCheckPercent` distribution:** p50=72.7%, p25=66.7%, p10=62.8%, p5=60.0%, p1=55.0%.
  Records under 20% are genuinely rare: 89/129,607 (0.10%).
- **The key check — high wind vs. reception, cross-referenced both directions:**
  - Of 220 archive records with `windGust>=10 mph` (post-correction), the LOWEST
    `rxCheckPercent` among them is 54.5% — nowhere near the collapse range. (`windGust>=15 mph`,
    n=14: minimum 63.6%.)
  - Of the 89 records with `rxCheckPercent<20%`, 87 recorded `windGust` of 0–4 mph — genuinely
    calm. The only two exceptions were `ERR-0004` and `ERR-0006` themselves (both since
    corrected to NULL, which is why they show as absent wind in this same query — verified by
    hand-checking their known original values instead).
- **Conclusion:** at this station, severe reception collapse and genuine high wind have never
  co-occurred in 93 days of history. A guard combining both signals would not have touched any
  known-good gust on record, with wide margins on both sides (>2.5× on the wind threshold,
  >2.7× on the reception threshold — see thresholds below).

### Design

Two-factor guard, checked once per archive interval:
`rxCheckPercent < 20.0` **and** `windGust > 10.0 mph` → null the wind triple for that record.

- **20.0% threshold:** both known incidents (13.2%, 9.2%) sit well under half of it; only 0.10%
  of all records fall under it at all.
- **10.0 mph threshold:** >2.5× the observed benign-collapse ceiling (4 mph) and well under
  half of both known corrupt values (37/39 mph) — wide margin against false-nulling a real gust
  during a coincidental reception dip, while still catching a smaller future corruption event
  than either historical incident.
- **Why not tighten the existing bounds/delta checks instead:** already tried and explicitly
  rejected by `ERR-0004` — the wind value alone cannot distinguish the two cases at this
  magnitude. This guard uses an orthogonal signal (reception quality) instead of a tighter
  version of the same one.
- **Why archive-record time, not loop-packet time:** `rxCheckPercent` is an interval statistic,
  not final until the interval closes — a per-loop-packet filter (`_filter_wind`) structurally
  cannot know it yet. Archive-record time is also the correct choke point regardless:
  `user.dewpoint_service.DewpointCacher` sits in `weewx.conf`'s `process_services`, which runs
  before `archive_services` (`StdArchive`'s own DB write) and `restful_services` (every
  uploader — Wunderground, CWOP, PWSWeather, OWM, WOW, WOW-BE, Ogoxe, Influx), confirmed
  directly against the live `[Engine][Services]` ordering rather than assumed.
- **What this does NOT reach:** Wunderground's RapidFire feed publishes near-instantly per loop
  packet, before the interval even closes — a live ticker, constantly overwritten, not an
  archive of record, and outside what an archive-time guard can affect. Named explicitly so it
  isn't mistaken for a gap in this fix.

### Implementation

`dewpoint_service.py`: `DewpointCacher` gains a `NEW_ARCHIVE_RECORD` binding
(`new_archive_record`), nulling `windSpeed`/`windGust`/`windDir`/`windGustDir` plus the
archive-only derived fields `ET`/`appTemp`/`windrun` (DEC-0037) — the same field set the
`ERR-0004`/`ERR-0006` manual corrections used by hand. `RXCHECK_COLLAPSE_PCT`/
`COLLAPSE_WIND_GUST_MPH` module constants carry the measurement above as inline comments, so the
numbers don't decay into unexplained magic values. Threshold comparisons run on the
mph-normalized reading (`_WIND_TO_MPH`, #224), so the guard is unit-system-correct for
METRIC/METRICWX configs too, not just this station's US default.

11 new tests (`tests/test_dewpoint_archive_rxcheck_guard.py`): both incidents replayed verbatim
as positive controls (`ERR-0004`'s and `ERR-0006`'s exact recorded values, pre-correction);
genuine high gust at normal reception survives untouched (the station's actual day-max, 19 mph
@ 72.7%); a moderate gust just outside the collapse threshold survives; calm wind during a
benign collapse survives; both thresholds' exact boundary (strict `<`/`>`, matching this file's
existing bounds-check convention) is pinned in both directions; missing `rxCheckPercent`/
`windGust` is a no-op, not a crash; unit conversion is exercised in both directions (METRICWX)
so a corrupt event doesn't slip through unconverted and a calm reading isn't inflated past the
threshold by a units bug. The four existing `dewpoint_service` test files needed a
`weewx.NEW_ARCHIVE_RECORD` stub addition (their `weewx` module mock didn't carry it, and
`DewpointCacher.__init__` now binds to it unconditionally) — mechanical, no behavior change to
what they test.

**Verified:** 397/397 full suite (was 386; +11 new, 0 regressions), ruff clean, mypy clean (63
files, `.mypy_cache` cleared first per this repo's own gotcha), secret gate clean.

### Deploy gate

`dewpoint_service.py` is baked into the Docker image (same layer as the driver, DEC-0031) — this
ships with the same ~08-23 v2.0.14 build already gated for `#225`'s fixes, not before. No urgency
to force an earlier cut for this alone; the guard protects going forward once it deploys, and
does not (cannot) retroactively touch anything published before that.

### What this does not do

Does not attempt a third occurrence's root cause (the underlying RF corruption mechanism itself
remains uncharacterized, same as `ERR-0004`/`DEC-0081`'s broader RF-dead-episode work). This is a
detection/suppression guard at the archive choke point, not a decode-layer fix.

---

## DEC-0111 — `influx.py` NAS-LEASE courtesy yield: the observer/downshift half DEC-0108 deliberately left unbuilt

**Status:** Accepted (design + build) · **Date:** 2026-08-21 (S99) ·
**Follows:** DEC-0099, DEC-0104 (the original plan) · DEC-0108 (built the holder half only) ·
**Implements:** the `post_interval` yield lever named in both

### Context

DEC-0099 designed a three-part plan for weewx's NAS-LEASE adoption: mount `LEASE_DIR` read-only,
have `influx.py` poll it, and raise `post_interval` while a foreign lease is held. DEC-0104
corrected DEC-0099's gating premise (adoption isn't blocked on a v2.0.14 container recreate) but
left the plan's content standing. DEC-0108 then built the **holder** side (`ops/nas_build.py`,
wrapping weewx's own NAS image build) and explicitly scoped the **observer** side out: "weewx has
no live downshift lever yet... a courtesy check with nothing to act on has unclear benefit." This
session builds that lever, at the owner's direction, bundled into the same v2.0.14 build-prep work
that also moved Docker Hub's `:latest` tag to the now-proven `:v2.0.13` and confirmed the next DEC
number is unclaimed.

### Mechanism, verified against real weewx source, not recalled

Rather than trust recollection of how `weewx.restx.RESTThread` handles `post_interval`, the actual
weewx 5.5.0 sdist was downloaded to a scratch directory and inspected directly. Confirmed:
`self.post_interval` is a plain instance attribute (`RESTThread.__init__`, `self.post_interval =
to_int(post_interval)`), read fresh on every queued record inside `skip_this_post(self, time_ts)`
(`restx.py` lines 556–576) — no caching, no local-variable capture, no thread restart needed for a
runtime mutation to take effect on the next record.

### Design

`InfluxThread` gains an opt-in `lease_dir` constructor param, default `None` — off entirely unless
`weewx.conf`'s `[[Influx]]` stanza sets it, matching this repo's existing optional-arg convention
(`site_dict.setdefault('lease_dir', None)`, same pattern as `verify_ssl`/`augment_record`/etc.).
On construction (after `super().__init__()` has already set `self.post_interval`), the configured
value is saved as `self._base_post_interval` and the lease file path is precomputed.

A thin `skip_this_post` override re-derives `self.post_interval` on every call, before delegating
to the base class for the actual stale/interval logic:

```python
def skip_this_post(self, time_ts):
    self.post_interval = (LEASE_YIELD_POST_INTERVAL_S
                           if self._foreign_lease_active()
                           else self._base_post_interval)
    return super(InfluxThread, self).skip_this_post(time_ts)
```

No separate restore path exists or is needed — every call re-evaluates fresh, so the value tracks
lease state automatically as it changes.

**`_foreign_lease_active()`** reads `heavy-io.lease` (same file, same JSON shape `ops/nas_build.py`
already writes) and returns `True` only for a lease that is (a) present and parseable, (b) not our
own (`tenant != TENANT`, matching `nas_build.py`'s own constant — duplicated rather than imported,
since ops/ scripts and this in-container service run in different execution contexts), and (c) not
expired. **Any other outcome — unmounted `lease_dir`, missing file, corrupt JSON, a missing
`expires_at` key, a permission error — returns `False`.** This is the one load-bearing design
choice: the fail-safe direction is "post normally," never "yield defensively." An uncertain read
must never be allowed to silently slow this repo's own data path — the same asymmetry
`ops/nas_build.py`'s own `_read_lease` already applies on the holder side (`None` on any read
problem, never treated as free).

**Why not yield to weewx's own held lease:** the yield exists as a courtesy to *other* tenants
(`NAS-LEASE.md` §3's own framing, quoted in DEC-0104). If weewx's own `nas_build.py` job is
running, that's already a deliberate, self-scheduled resource use — nothing to defer to.

**1800s (30 min):** re-uses DEC-0092's own data-integrity analysis rather than re-deriving it —
live prod runs `stale=None` and `max_backlog=1,000,000`, so a 30-minute deferral queues roughly 30
records against a million-record cap and loses none.

### Implementation

`influx.py` (`VERSION` bumped `0.20+ws.1` → `0.20+ws.2`, per this file's existing per-patch
convention): the two module constants (`TENANT`, `LEASE_YIELD_POST_INTERVAL_S`), the
`lease_dir` param, `_foreign_lease_active()`, and the `skip_this_post` override. `tests/
test_influx_lease_yield.py` (new — this file had no prior dedicated tests): 10 cases, built on a
`RESTThread` stub that actually implements the real `post_interval`/`lastpost`/`skip_this_post`
shape (verified against the real source above) rather than a no-op stand-in, since the interaction
is exactly what's under test — off-by-default, missing/corrupt/incomplete lease file, own-tenant
lease, foreign unexpired lease, foreign expired lease, the raise-then-restore cycle across two
calls, and an end-to-end check that the base interval is still honored when no lease is held.
407/407 full suite (was 397; +10 new, 0 regressions), ruff clean, mypy clean (64 files,
`.mypy_cache` cleared first), secret gate clean and positive-controlled this session (a planted
fake token was caught, then correctly identified as still-present after a `git checkout` restore
attempt that only reverts to the index — the same gotcha this repo's own memory already carries —
and removed properly via a targeted edit instead).

`CHANGES-FROM-UPSTREAM.md`'s `influx.py` table gains row 6, explicitly marked as original
functionality rather than an upstream-divergence fix (unlike rows 1–5).

## DEC-0112 — Adopt closeout self-naming (`CLOSEOUT-TEMPLATE.md` step 7 / OPS-DEC-0114) as this repo's step 8

**Status:** Accepted · **Date:** 2026-08-21 (S99) ·
**Follows:** DEC-0052 (this repo's 7-step closeout skeleton) ·
**Adopts:** eaglehunt-ops OPS-DEC-0114 / `CLOSEOUT-TEMPLATE.md` step 7 ·
**Resolves:** weewx-rtldavis#264

### Context

eaglehunt-ops offered a closeout-template amendment (weewx-rtldavis#264): as the last action of a
session's closeout, call `set_session_title` on `"self"` to record that the session actually ran
its own closeout. Coffeeradar, eaglehunt-weather-dashboard, and hyperlocal-forecast had already
adopted it (DEC-0190, DEC-0276, DEC-0193 respectively) by the time it reached this repo. Per
OPS-DEC-0001, eaglehunt-ops owns the spec and never the adoption — this DEC is the owner's decision
to adopt it here, made directly (not deferred to after Campaign B, as `BACKLOG.md` had provisionally
marked it).

### Why step 8, not step 7

The generic `CLOSEOUT-TEMPLATE.md` numbers this its step 7. This repo's own closeout skeleton
(DEC-0052, `CLAUDE.md`'s Session ritual section) already has seven steps ending in commit + push —
adopted from `OPS-DEC-0016` and adapted before the generic template's step 7 existed. The spec's
actual requirement is positional ("as the **last** action of the closeout"), not numeric, so it
lands here as step 8, after commit + push.

### What the mark means, and what it deliberately does not

Three separate facts about a session, each with its own carrier (eaglehunt-ops#185's finding, that
collapsing them into one marker was itself the bug):

| Fact | Question it answers | Carrier |
|---|---|---|
| The work landed | did the PR merge? | `ccAutoArchiveOnPrClose` (app preference, already on) |
| The session finished | did it run its own closeout? | **the `✓`, step 8** — the only one this DEC defines |
| The window is open | still resumable? | `isRunning` from `list_sessions` |

The `✓` claims exactly one thing. Its failure mode is silence, not false confidence: a session that
crashes or is abandoned never writes it, rather than something else inferring a wrong answer on its
behalf (the fate of the `session-title-sweep` script OPS-DEC-0114 retired — ~620 lines of
branch-name inference, wrong in all four repos' session counters on its first version).

### Grammar

`weewx S<nums>[ ✓] · <slug>` — e.g. `weewx S99 ✓ · v2.0.14 build-prep + closeout-step8 adoption`.
Matches the existing cross-repo session-reference convention (`CONSTANTS.md`'s Git section: "weewx
S21" vs "dash S40"). No shared regex, no ops-owned matcher — this repo's own label and slug, per the
spec's explicit design (OPS-DEC-0114: "no cross-repo coupling: you write your own label, in your own
grammar").

### Implementation

`CLAUDE.md`'s closeout skeleton gains step 8 (this file, Session ritual section). `BACKLOG.md`'s
provisional "decide after Campaign B closes" line for #264 is removed — the decision is made now,
not deferred; nothing left to backlog. weewx-rtldavis#264 closed with a pointer to this DEC.

### Deploy gate

Two NAS-side, non-repo steps remain, deliberately not done here: the `docker run` invocation for
the v2.0.14 container needs `LEASE_DIR` bind-mounted read-only, and `weewx.conf`'s `[[Influx]]`
stanza needs `lease_dir` set to that in-container path. Both belong to the same ~08-23 build-night
event as `#224`, `DEC-0110`, and the NAS-LEASE holder adoption itself — `weewx.conf` is mounted,
never committed (DEC-0012), so there is no repo-side artifact for this half of the change.

### What this does not do

Does not touch the `LEASE_DIR` mount itself, `weewx.conf`, or any NAS state — code only, gated
behind an opt-in default-`None` parameter that is inert until the build-night deploy steps above
happen. Does not change behavior for any deployment that doesn't set `lease_dir` (every current
install, including this station until the ~08-23 build).

## DEC-0113 — WeatherLink pressure poll tightens from hourly to 5 min, backed by the measured API ceiling (#144 item 3); item 1 reviewed and closed with no change

**Status:** Accepted (research + queued config change) · **Date:** 2026-08-21 (S99) ·
**Resolves:** #144 ·
**Applies:** DEC-0086's documented passthrough mechanism ·
**Queued behind:** DEC-0059/DEC-0064/DEC-0092's campaign-comparability discipline

### Context

#144 (hlf#302's barometer-offset attribution) carried three station-side items, filed
file-don't-fix, every action owner-decision. Item 2 (the triple-field `pressure`/`barometer`/
`altimeter` bug) was already fixed at S82b (DEC-0086/DEC-0091) before this session started. This
DEC closes the other two.

### Item 3 — the poll interval was never actually checked against the API

`pressure_service.py`'s `DavisPressureFetcher` has polled WeatherLink's v2 current-conditions
endpoint at `fetch_interval=3600` (hourly) since early deployment. The owner's own account: it was
set to "what I thought was as fast as the free tier of weatherlink would allow" — a guess, never
verified against the published limit. Checked this session against WeatherLink's own v2 API docs
(`weatherlink.github.io/v2-api/rate-limits`): the documented ceiling is **1,000 calls/hour and 10
calls/second**, uniform across endpoints and account tiers (higher limits exist only as a
large-scale-customer exception). A 300 s interval uses 12 calls/hour — **~1.2% of quota** — leaving
enormous headroom even accounting for research error. Chosen over going tighter still (e.g. 60 s to
match the archive's own write cadence) because `new_loop_packet` only writes `barometer` into
whatever loop packet is open when a fetch completes, and the SQLite archive is built from loop
packets at the fixed 60 s archive interval regardless of poll rate — polling faster than the
consumer's own resolution buys nothing. 300 s cuts the archived barometer from a 60-min
sample-and-hold staircase to a 5-min one, matching the range #144 itself already suggested
("5–15 min").

### Item 1 — the console-vs-METAR offset, reviewed and closed with no change

hlf#302's attribution measured the station's sea-level pressure reading ~+0.03 inHg high against
two independent METAR references (KMQS, KLOM) across two calm/clear windows, equivalent to the
console believing it sits ~30 ft higher than its surveyed 550 ft. Put to the owner directly this
session: **the console does apply an elevation-based sea-level correction, for the surveyed 550 ft,
as designed** — the mechanism DEC-0086 already documented (WeatherLink's cloud side sea-level-
corrects `bar_sea_level` before this repo ever sees it). That mechanism working correctly is not in
question; the finding is a small residual on top of it, quantified and stable across both reference
stations. The owner's call: leave it as-is. This matches #144's own framing ("leaving it as-is is
also fine") — HLF's per-source additive correction absorbs a constant offset by design, and the
station remains ground truth by product definition regardless of the console's exact configured
value. No code, config, or console change follows from item 1.

### Deploy gate

`fetch_interval` lives in the **mounted** `weewx.conf`'s `[DavisPressure]` section (confirmed live
via `nasctl conf` — the file already carries an explicit `fetch_interval = 3600`, so the Python
default is not what's running). Per `CONSTANTS.md`'s deploy-layers rule the mount wins, so this is
a live-NAS edit, not a code change requiring an image rebuild. It still can't happen today: the new
value only takes effect at the next `weewxd` restart, and every restart is deliberately deferred
until Campaign B's square closes (~08-23) to protect Latin-square comparability (DEC-0059/0064/
0092) — the same discipline gating every other change queued behind the v2.0.14 build-night event.
Recorded as a new row in `CONSTANTS.md`'s live-config-deviations table (DEC-0070's class: NAS-only,
no repo artifact, silently reverted by a stock recreate) so it survives future recreates once
applied, and added to `BOOT.md`'s v2.0.14 job list so it isn't dropped on the night.

### What this does not do

Does not edit the live `weewx.conf` now — the value is queued, not applied, per the deploy gate
above. Does not change `pressure_service.py`'s code-level default (3600 stays as the fallback for
any deployment that doesn't set `fetch_interval` explicitly; this station's install already does).
Does not touch the console or WeatherLink cloud account settings — item 1 concludes with no action
by design, not by deferral.

## DEC-0114 — The ~08-23 v2.0.14 build event ships; NAS-LEASE adoption locks (the §5 event DEC-0107 deferred)

**Status:** Accepted (design + build event) · **Date:** 2026-08-23 (S101) · **Locks:** `NAS-LEASE.md`
§5's constants for weewx, the event DEC-0104/DEC-0107 deliberately deferred · **Ships:** DEC-0110,
DEC-0111, #233, #224, DEC-0113's queued config edit, weewx 5.4.0 → 5.5.0 (pinned since S88, `ca3c024`,
first release to actually carry it) · **Re-pins:** `ops/nas_build.py`'s `RENEWAL_FLOOR_S`/`TTL_S`

### What shipped

Campaign B self-terminated on schedule (`BASELINE` row, 2026-08-23T00:05 local), clearing the
precondition every queued change was gated behind. Built natively on the NAS from `origin/dev`@
`efeeebd` (`git archive` → scp → extract, per DEC-0078) under `ops/nas_build.py`'s NAS-LEASE holder
wrapper, tagged `weatheredscientist/weewx-rtldavis:v2.0.14`. Container recreated with the new
`-v /volume1/docker/nas-lease:/nas-lease:ro` bind alongside the existing per-file mounts; live
`weewx.conf` gained `[[Influx]] lease_dir = /nas-lease` (DEC-0111) and `[DavisPressure]
fetch_interval` 3600 → 300 (DEC-0113). Verified post-deploy: driver banner unchanged at `0.20+ws.5`
(confirms the correct image), no new CRITICAL/ERROR lines since restart, `weewxd` on 5.5.0.

### Two real problems found and fixed live, not glossed over

1. **`docker` wasn't on the non-interactive SSH PATH.** The first build attempt crashed immediately
   (`FileNotFoundError: docker`) — `CONSTANTS.md` already documents the binary at
   `/usr/local/bin/docker`, off the default PATH; the wrapper invocation needed the full path passed
   explicitly in `cmd`, not a change to `ops/nas_build.py` itself.
2. **A build genuinely hung for over an hour**, not just ran slow: `docker build` crashed mid-Step
   7/30 on a `weectl` syslog-handler traceback (`FileNotFoundError` connecting a unix socket — no
   syslog inside a container build) and the wrapper process sat at 0:00 accumulated CPU across all
   three PIDs (shell, `nas_build.py`, `docker build`) for 70+ minutes — verified via `ps aux`, not
   inferred from log silence alone. Killed on owner instruction, stale lease file removed (SIGKILL
   skips the `finally`-block release, same shape as HLF's own stuck job earlier this session), log
   rotated aside, retried clean — that run completed in ~360s, Step 30/30, `BUILD-EXIT:0`.
3. **`influx.py`'s DEC-0111 code never reached the running container** despite being baked into the
   fresh image: `influx.py` is a **mounted** file (`CONSTANTS.md`'s deploy-layers table), so the image
   rebuild was irrelevant to it — the NAS-side mount source (`/volume1/docker/weewx-rtldavis/influx.py`)
   still held the pre-DEC-0111 `ws.1` code. Confirmed by the running banner (`service version is
   0.20+ws.1` against source's `0.20+ws.2`) immediately after the "successful" recreate. Fixed by
   `scp`-ing the correct file to its mount source (checksum-verified) and restarting; banner now
   reads `0.20+ws.2`. This is the exact hazard the deploy-layers table exists to prevent, and it still
   required a live verification step to catch — a rebuilt-and-running image is not proof every baked
   change actually took effect.

### The NAS-LEASE adoption lock

Per DEC-0104/DEC-0107, weewx's holder client (`ops/nas_build.py`, DEC-0108) shipped pre-flight-clean
but deliberately did not lock `NAS-LEASE.md` §5's constants until it had run against a real event.
Tonight's build (the retried, successful run) is that event: **`RENEWAL_FLOOR_S` re-pinned 600 → 420
(measured ~360s clean-run duration + ~15% margin), `TTL_S` held at 3600** — deliberately generous, not
tightened to match the measured duration, because this same session also produced a genuine hour-plus
hang on a non-capacity failure (see above); a short TTL would let another tenant break a legitimately
slow-but-alive build, not just a dead one. weewx's adoption of the shared `heavy-io.lease` protocol is
now locked with these numbers — see `ops/nas_build.py`'s module docstring and constant comments for
the reasoning, not just the numbers.

### Live contention exercised the courtesy-first design for real

Before this event could run, `hyperlocal-forecast`'s `daily-maintenance` job held the shared lease
(acquired 04:10 EDT, renewing continuously) and the wrapper deferred cleanly, exactly as designed —
no break attempted. Resolved through direct session-to-session coordination (a new standing SOP this
session, see the parallel session memory) rather than passive waiting: HLF found and killed a
concurrent, lease-unaware manual job of their own that was the actual contention source, then killed
the stuck `daily-maintenance` run itself and cleared its own stale lease after an owner priority call
(`OPS-DEC-0136`). Independently verified on this side at each step (`nasctl cat` on the lease file),
not taken on report.

### What this does not do

`main` promotion is separate and later, once v2.0.14 proves out in prod — not part of this event.
Does not touch the gain-496 adoption — that is DEC-0115, a distinct decision from the same session.

## DEC-0116 — `loop_json_writer.py`'s mount was stale for four weeks despite v2.0.14 shipping; caught closing #172/#204, fixed live

**Status:** Accepted (verification + deploy fix) · **Date:** 2026-08-25 (S102) · **Corrects:** BOOT.md's
S101 claim that `dev`/prod were "in sync" · **Recurrence of:** DEC-0114's `influx.py` mounted-file miss

### What ops asked, and what turned out to be true

An `eaglehunt-ops` session asked this repo to confirm four items were live post-v2.0.14 and close
whichever were done: ops#179 (not started — matched ops's own description, no action), #144, #172,
#204. Rather than taking the ship announcement at face value, each was checked against the running
container directly. #144 held up: `fetch_interval=300` confirmed live via `readconf --nas`, the
triple-field null fix is baked into the running image, and the owner's item-1 decision was already
final. **#172 and #204 did not hold up.** Both features — `barometer_fetch_epoch` passthrough
(DEC-0091) and the `current_interval` 60s throttle (DEC-0093) — live in `loop_json_writer.py`, which
`CONSTANTS.md`'s deploy-layers table already documents as a **mounted**, not baked, file. The
deployed copy on the NAS was checked directly: `mtime` 2026-07-27, hash mismatched `dev`, and grepping
it for `current_interval` and `barometer_fetch_epoch` found neither. A live `current.json` read
confirmed the absence end-to-end (no `barometer_fetch_epoch` field), and `current.json`/`loop-data.txt`
shared an identical mtime — consistent with per-packet writes, not a 60s throttle.

### Why this slipped past DEC-0114's own catch

DEC-0114 caught the identical trap for `influx.py` during the v2.0.14 event three days earlier —
image rebuild doesn't touch a mounted file, only a separate `scp` does — and fixed it live, verified
by banner. That session's verification pass covered the files it touched (`influx.py`, gain config)
but not every mounted file in the deploy-layers table. `loop_json_writer.py` hadn't been re-deployed
since its last real edit (2026-07-27, predating both DEC-0091 and DEC-0093's features by weeks), and
nothing in the v2.0.14 event's own checklist re-verified it, because nothing in that event's scope
touched it. The image bump created no signal, positive or negative, about this file's state.

### The fix

Deployed the current `dev` copy of `loop_json_writer.py` to its NAS mount source
(`/volume1/docker/weewx-rtldavis/loop_json_writer.py`), hash-verified the match, then `docker kill` +
`docker start` (DEC-0008 — never `docker stop`) to force `weewxd` to re-import it. Confirmed live
post-restart: `current.json` picked up `barometer_fetch_epoch` on the first WeatherLink poll, and
`current.json`/`loop-data.txt` mtimes now diverge (throttle active). #172 and #204 closed with the
live evidence in the closing comments; #144 closed separately, its own verification unaffected by
this file.

### The generalizable lesson

**A "dev and prod are in sync" claim is only as true as the last verification pass's scope.** An image
bump proves the baked layer moved; it says nothing about any mounted file not specifically checked
that build. `CONSTANTS.md`'s deploy-layers table lists five mounted files (`rtldavis.py`'s baked
neighbors aside: `influx.py`, `loop_json_writer.py`, `ogoxeUploader.py`, `sortedcontainers`,
`weewx.conf`) — DEC-0114 checked one, this session checked another because two open issues happened
to depend on it. The other mounted files' live-vs-`dev` state is **not** independently verified by
either session and should not be assumed current without its own check.

## DEC-0115 — Campaign B adopts gain 496 (arm B) as the new RF baseline, at exactly DEC-0059's adoption bar

**Status:** Accepted (data + config change) · **Date:** 2026-08-23 (S101) · **Resolves:** the RX gain
experiment DEC-0048/DEC-0059 designed · **Supersedes:** the `73.3%, sd 4.67` baseline figure recorded
in `CONSTANTS.md` (DEC-0059)

### The clean readout

The apparatus log pools 6 campaign attempts (repeated aborted/restarted starts, 2026-08-11 through
2026-08-15) under one `--campaign B` invocation of `ops/campaign_analyze.py` by default — the tool
warns about this itself. Re-run scoped to the real, completed run only (`--since` the epoch of
2026-08-15T00:05 EDT, the first row of the square that actually finished): 32/32 blocks,
2026-08-15T00:05 → 2026-08-23T00:05.

| arm | settings | mean | n | vs incumbent (A) |
|---|---|---|---|---|
| A | gain 372, ex 0 (incumbent) | 72.83% | 2658 | — |
| B | gain 496, ex 0 | 74.83% | 2722 | **+2.00** |
| C | gain 372, ex 50 | 73.28% | 2678 | +0.45 |
| D | gain 496, ex 50 | 74.77% | 2746 | +1.94 |

Gain axis: 496 beats 372 clearly at both extraction levels. Extraction axis: a wash (helps slightly
at gain 372, marginally hurts at gain 496) — matches the S97 interim readout's direction on both
axes, now confirmed on the complete square.

### The margin is real, not comfortable

Arm B clears DEC-0059's ≥2.0-point adoption bar at **exactly** 2.00 points — not comfortably above
it. Arm D (496/ex50) falls just short at 1.94. Put to the owner directly rather than rounded up in
the telling; the owner's call was to adopt B anyway rather than hold for more data, given the
consistent direction across both the interim and final readouts and across both extraction levels.
DEC-0102's overnight-iowait confound (a different investigation track — freeze/RF-dead episodes, not
this gain comparison) was still open as of `BOOT.md`'s last note; recorded here as an interpretive
caveat, not treated as invalidating this result.

### Not pursuing a narrower sweep now

A follow-up sweep at gain values just above/below 496 was considered and explicitly declined for now:
each additional value needs its own multi-day campaign square for comparable statistical power, and
the existing pilot data (P449: n=15, mean 72.65%, *below* the incumbent; P496: n=33, mean 75.56%,
consistent with the full square) suggests the curve is fairly flat near 496 rather than hiding a
sharper nearby peak. Revisit only if a specific reason to suspect a local peak surfaces (e.g. a known
hardware ceiling); otherwise this is closed, not deferred.

### Deploy

Two files edited on the NAS: live `weewx.conf`'s `[Rtldavis] cmd` (`-gain 372` → `-gain 496`) and
`weewx.conf.rx-baseline` (the snapshot `restore_baseline` copies over live config at every campaign
abort/end, per the DEC-0080 lesson — a live-conf-only edit would be silently wiped by the next
campaign's own stand-down path). Verified live post-restart: `startup process '/usr/local/bin/rtldavis
-gain 496 -v -fc 0 -ppm 0 -tf US -tr 16'`. `CONSTANTS.md`'s Hardware/site section updated to record
the new adopted setting and supersede the old baseline figure.

### What this does not do

Does not change `ex` (extraction) from its current value — the extraction axis was a wash, no
adoption case either direction. Does not close `BACKLOG.md`'s gain/receive-window hot-swap item
(ops#179) — that is a mechanism question (swap without a restart), orthogonal to which gain value is
adopted.

## DEC-0117 — Gain / receive-window hot swap: a validated control file, not a command string; and the post-swap watchdog grace that makes it safe

**Status:** Accepted (design + implementation) · **Date:** 2026-08-26 (S103) · **Closes:** the
`BACKLOG.md` §Open ideas hot-swap item, [ops#179] · **Touches:** `rtldavis.py` (vendored fork —
`CHANGES-FROM-UPSTREAM.md`) · **Default:** off; no prod behavior changes until the config key is set

### The problem

Campaign B swapped arms every 6 h by rewriting the `[Rtldavis] cmd` line in the mounted config and
restarting the container. That costs a 600 s settle window per block (~2.8% of campaign data), puts
a restart transient inside every comparison, and carries an abort-on-unhealthy-swap failure class
that has already cost real blocks (DEC-0082's +24 h shift; the S79 incident behind DEC-0087).

S89's finding held up on re-inspection: nothing prevents a hot swap but the feature itself. Gain and
`-ex` are CLI flags on the Go binary, carried in the `cmd` string; `rtldavis.py` never inspects them.
`ProcManager.startup(cmd, …)` already takes the command as a parameter, `shutdown()` kills and reaps
(ws.5 / #233), and the 150 s watchdog exercises that kill→respawn cycle routinely. The whole gap was
the trigger.

### Decision 1 — the control channel carries validated integers, never a command string

A watched control file, path from a new `hotswap_control_file` setting. Absent = feature off, which
is stock/upstream behavior and keeps this upstreamable.

The file accepts **only** `gain` (0–496) and `ex` (0–1000), as integers, bounds-checked. It does not
accept a command string, and must never be extended to.

`self.cmd` flows to `shlex.split()` → `Popen`. A control file carrying raw command text would hand
arbitrary code execution inside the container to anything able to write that path — and that path is
a NAS share, on a public-repo project. Two bounded integers spliced into the existing command is a
config knob; a command string is a shell. The unit tests pin the rejection of unknown names,
non-integers, out-of-range values and a command-string payload specifically, so a later "just let it
pass the whole cmd" convenience change fails loudly rather than quietly.

### Decision 2 — a swap resets the stall watchdog and widens it to 240 s

**This is the part a naive implementation gets wrong, and it would have been expensive.**

`genLoopPackets`' stall watchdog raises `WeeWxIOError` when `_now - time_last_received > 150`.
`time_last_received` is a **local** in that generator and is not reset by a child respawn. A freshly
spawned child is legitimately silent for the radio init period — **US/AU/NZ: 133 s** (the driver's
own comment says the stall timeout must exceed it). So a bare `shutdown()` → `startup()` inherits a
possibly-already-stale timer, trips the watchdog mid-init, and tears the driver down: the feature
built to retire the abort-on-unhealthy-swap failure class would have reintroduced it in a worse
form, on every swap rather than only on an unhealthy one.

Every swap therefore resets `time_last_received`, `time_last_data`, `raw_since_data` and
`hop_since_data`. And a reset alone is not enough: 150 s against a 133 s init is **17 s of margin**,
too thin to run a campaign on. The first packet after a swap gets `HOTSWAP_GRACE_S = 240` instead
(~107 s of margin), reverting to the normal 150 s the moment anything is received — the widened
window is for the init period, not a permanent loosening of the freeze detector. 240 s was chosen
over a tunable setting deliberately: one fewer knob to get wrong, and no campaign has a reason to
tune it.

The three loop-level tests are mutation-verified — removing the grace, removing the reset, or
removing the rollback each turns a green suite red, and a positive-control test proves the same
silence *without* a swap still stalls at 150 s.

### Decision 3 — rollback, an ack file, and honoring the control file at init

**Rollback:** if `startup()` raises on the new command, the last known-good command is started back
up before the error propagates. A rejected gain value must not cost us the receiver. The swap still
reports as having happened, because the child *was* replaced and the watchdog reset is owed either
way.

**Ack file** (`<control file>.ack`, atomic via tmp+rename): records status, the applied values, and
the measured respawn gap. The harness must be able to *confirm* a swap took rather than assume it —
GOTCHAS §4, and DEC-0116 four weeks earlier. It also makes the feature self-measuring against
ops#179's constraint 4: how fast the RTL-SDR device re-opens after a deliberate SIGKILL under normal
conditions has never been measured, and now it is recorded on every swap instead of staying a
known-unknown.

**Honored at init, before the first startup:** a pre-existing control file is applied to `self.cmd`
*before* the initial spawn — no extra respawn, and more importantly a container restart cannot
silently revert a swapped gain to the configured value while the ack file still advertises the
swapped one. That silent-revert shape is exactly what DEC-0116 cost four weeks to notice; it is not
being rebuilt here.

### What this does not do

Does not touch `ops/rx_experiment.sh` — the campaign harness still swaps arms by rewriting the
mounted config and restarting. Converting it is a separate change and is the piece that must not
land mid-campaign (ops#179 constraint 1). Does not change any prod behavior: the setting is unset,
so the poll is a single `if not self._hotswap_path: return False`. Does not add a runtime control
channel to the Go binary — this remains a child respawn, not a live `rtlsdr_set_tuner_gain()` call.
Does not deploy: `rtldavis.py` is a **BAKED** file (`CONSTANTS.md` deploy-layers table), so this
reaches prod only via an image rebuild, never an scp.

[ops#179]: https://github.com/WeatheredScientist/eaglehunt-ops/issues/179

## DEC-0118 — Production migrates from the NAS to marvin; a live incident was the USB controller, not RF

**Status:** Accepted · **Date:** 2026-08-28/29 (S105) · **Relates to** DEC-0067/0068 (corroborates,
does not close) · DEC-0064/0115 (gain history — neither confirmed nor revisited by this incident) ·
DEC-0111/0114 (NAS-LEASE) · does not change DEC-0011's prod-is-sacred discipline or the deploy-layers
model in `CONSTANTS.md` (baked vs mounted still holds — only the host changed)

### What this settles

weewx-rtldavis's production instance moved off the Synology NAS ("Foundation") onto **marvin**, a
new self-hosted Debian hypervisor (`marvin` repo, `MARVIN-DEC-0062`), the same night the owner called
it — moved up from a planned Saturday to Friday night, 2026-08-28, on the same dark/calm/zero-solar
reasoning. The cutover was coordinated live across four repos (weewx, marvin, eaglehunt-ops,
eaglehunt-weather-dashboard; hyperlocal-forecast looped in) via direct cross-session messaging per the
standing inter-repo SOP, and succeeded. A ~90-minute live incident during the cutover was root-caused
to **the host's USB controller topology**, not any RF or software hypothesis tested first — a
mechanism this repo's own troubleshooting history had never encountered, because until tonight there
was never a second host to compare against.

### Cutover mechanics

- **Transparent to consumers by design.** marvin exports its `weewx-data` tree over NFS; the NAS
  overlay-mounts that export **directly over the path consumers already use**
  (`/volume1/docker/weewx-rtldavis/weewx-data`), so eh-proxy's and HLF's `-v` source strings stayed
  byte-identical — no compose edits, no redeploys, just a container restart once the overlay landed.
- **Ordering hazard caught before it bit:** the archive (`weewx.sdb`, 39.5 MB) had to be copied off
  the NAS to marvin's tenant tree *before* the overlay mount landed, because the overlay hides the
  original directory underneath it — copy-then-overlay, not overlay-then-copy.
  Revised order: stop Foundation → copy `weewx.sdb` → move the RTL-SDR dongle → start marvin's weewx,
  confirm writing → owner overlay-mounts on the NAS → consumers restart.
  Rollback stayed clean at every step: unmount the overlay, the original NAS tree is untouched
  underneath.
- **No registry push existed for the deployed image.** `v2.0.14`'s Docker Hub push logs stop at
  `v2.0.7` (Hub proof follows prod, DEC-0078 — never actually done past that tag). Image crossed via
  `docker save`/`docker load` (608 MB, exact bits, no rebuild) rather than a registry pull.
- **`[[Influx]] server_url`** needed one edit (a docker-network-internal name that doesn't resolve
  from marvin, corrected to the NAS's real IP — InfluxDB itself stays NAS-hosted for now).
- **`[[Influx]] lease_dir`/NAS-LEASE courtesy yield is now a deliberate no-op on marvin.** `influx.py`
  never holds or writes the lease — it is a passive reader that backs its own post_interval off only
  when it can read another tenant's active `heavy-io.lease` file (§ confirmed by source read this
  session: `InfluxThread._foreign_lease_active()`, `rtldavis` `influx.py` lines ~486-507). Marvin
  pointed the mount at a guaranteed-empty directory rather than wiring live cross-host access to the
  NAS's real lease directory (`MARVIN-DEC-0063`) — reasoned as acceptable because every current
  heavy-I/O tenant is itself paused or already migrated. The failure mode is silent by construction
  (any read error → "not held" → normal cadence, no log line), so this is a standing gap, not a bug:
  tracked in `BACKLOG.md` for whenever cross-host lease sharing is actually built.

### The incident: what was tried, and what it ruled out

Once the dongle moved, `loop-data.txt` wrote two packets (22:40:08, 22:40:58) then went silent. Live
troubleshooting, in order:

1. **Gain 496 → 372 (Foundation's own prior production value).** No change. Reasoned from this repo's
   own gain-adoption history — DEC-0059/0115 found removing the LNA (~20 dB of front-end gain) pushed
   the *optimal* receiver gain up (372→496); marvin's position is measurably closer with fewer walls,
   the same physics in reverse, so overload at 496 was a plausible, historically-grounded hypothesis.
   It did not hold up in testing.
2. **`-fc`/`-ppm` frequency correction.** No historical data exists to draw a value from — DEC-0064
   held both at `0` through **every** real campaign specifically to keep other comparisons clean; `0`
   was never varied, never measured as optimal. No sweep files exist in this repo despite a
   contemporaneous belief that they did. Correctly not acted on for lack of evidence, not because the
   hypothesis was refuted.
3. **Process freeze (DEC-0067's own discriminator, applied live).** The original ~20-minute silence
   produced *zero* `"rtldavis process stalled"` raises despite being well past the 150 s watchdog
   threshold — DEC-0067's own table reads that as "main thread not executing," i.e. a freeze, not RF
   silence. This diagnosis was corrected in the same incident once restarts began: a later ~203 s gap
   landed almost exactly on the known 150 s-raise + ~60 s-respawn cycle (DEC-0067/0081's own
   arithmetic), meaning the watchdog was now actively firing and respawning — behavior a genuinely
   frozen process cannot produce. **This is itself a useful, independent corroboration of DEC-0067/0081**
   on hardware neither decision was ever measured on: across roughly an hour of subsequent *healthy*
   operation (good controller, see below) the 150 s watchdog never fired once — the stall/respawn
   cycle appeared *only* under the bad-controller condition. That supports reading DEC-0067/0081's
   original freeze episodes as environmental/hardware-triggered rather than a defect in weewx's own
   code, though it does not by itself identify what triggers them on the NAS.
4. **The actual mechanism: USB controller topology.** Every USB port routed through the B850
   chipset's own xHCI controller broke hop-tracking under sustained streaming, confirmed with
   `rtl_test` directly (not weewx) — a demodulator-agnostic RF-capture tool showing lost samples on
   chipset ports and zero lost samples on the CPU-attached controller. A research pass explained the
   *why*: AMD's AM5 chipset-to-CPU link is a shared, QoS-less PCIe uplink with ASPM power-state
   transitions the CPU-attached path doesn't have — plausible cause for the observed pattern (a
   `rtl_sdr` USB isochronous stream is real-time-sensitive; one dropped hop forces a full blind
   rescan, producing exactly the "one packet, then a `~45-200 s` gap, repeat" metronomic signature
   this incident showed). Moving the dongle to the CPU-attached controller (`11:00.0`) resolved it;
   weewx has run cleanly since.

### Consequences

- **Gain stays at 372, not readopted as a decision.** The controller was the actual defect; 372 just
  happened to be set when the real fix landed, so it never got a clean test against 496 at marvin's
  RF position. A proper re-sweep (Campaign-style measurement, not a snap call) is a `BACKLOG.md` item,
  not resolved by this incident.
- **`debug_rtld` raised to `3`** (per-packet) for the initial soak period; reverts to the driver's
  own default (`2`) once marvin's weewx is proven stable for a few days.
- **Foundation's container stays stopped-but-intact**, not decommissioned, through a real soak — this
  stack has a documented history of multi-day-cycle intermittent issues (DEC-0067 freezes ~1/day,
  DEC-0081 RF-dead episodes) that one clean night does not rule out. Same conservatism this repo
  already applies to image rollbacks.
- **`t-weewx`'s `marvinctl` access key is not yet minted** — self-service deploys to marvin from this
  repo aren't live yet; `eaglehunt-ops`'s own follow-up (§9 step 4, same process CoffeeRadar got).
  Marvin-side sessions drove tonight's deploy directly.
- **A live SQLite-safe backup gap was caught and closed same night**, not left for the next
  scheduled restic run: marvin's `/srv` backup fires at 03:30 and `weewx.sdb` is now a
  continuously-written live database there. A `weewx-db-dump.service`/`.timer` (SQLite Online Backup
  API, `.backup`, not a raw copy — safe against a concurrent writer regardless of journal mode) was
  deployed and armed for 03:15, mirroring CoffeeRadar's own existing dump-before-restic pattern on the
  same host.

### What this does not do

Does not change the data contract — `docs/INTERFACES.md`'s loop-JSON and InfluxDB surfaces are
unaffected; consumers repoint via the transparent NAS overlay mount, not a contract change. Does not
change the deploy-layers model in `CONSTANTS.md` — baked-vs-mounted still holds, only the physical
host underneath the mounted layer changed. Does not resolve DEC-0067/0068's freeze mechanism in
general (the `S`-vs-`D` thread-state question they left open is untouched) — it explains *this*
incident and adds one data point toward "environmental," not a general proof. Does not re-validate or
change the adopted gain (DEC-0115's 496 stands as the last *measured* value; 372 is what's running,
provisionally, pending a real re-sweep). Does not touch InfluxDB's own location — it stays NAS-hosted
for now; only the config pointing at it moved.

> **2026-09-08 pointer:** the `marvin` repo named above no longer exists as a separate checkout — it
> merged into the estate repo at `~/Projects/heartofgold` (weewx-rtldavis#378, ops#299).
> `MARVIN-DEC-0062` now lives in `heartofgold/MARVIN-DECISIONS.md`. See CLAUDE.md's "Estate
> context" block.

## DEC-0119 — ops#183's Influx outage: root cause was external, the backfill tool had two real bugs, and this repo's own alerter was blind the whole time

**Status:** Accepted · **Date:** 2026-08-29 (S106) · **Relates to** DEC-0118 (the migration this
outage followed within hours) · DEC-0074 (file-vs-process liveness — the alerter's failure is that
pattern one level up: a *path* proves nothing about the *service* behind it) · does not change
`CONSTANTS.md`'s deploy-layers model or `docs/INTERFACES.md`'s data contract

### What this settles

weewx's InfluxDB uploads were down 00:14 → 12:08:27 ET 2026-08-29 (~11h54m). The cause was entirely
external to this repo: `eaglehunt-ops`'s own session deleted an InfluxDB auth token (ops#183) believing
it was an unused "old" credential, not knowing it was the same value `influx.py` presents to write —
a sharing relationship that had never been recorded anywhere (weewx's write token had no row in the
secrets register at all before this incident; full record and hardening in `eaglehunt-ops`'s
`OPS-DEC-0162`). **weewx's own config was never at fault** — its token was confirmed unchanged since
at least 2026-08-23 against the genuine pre-cutover baseline, fingerprint-verified without ever
printing the raw value. Fix: a new token, scoped write-only and never shared, minted and installed in
marvin's live `weewx.conf` by a marvin-side session under direct owner authorization (this repo's own
session had no path to make that edit — `marvinctl`'s tier 2 has no arbitrary file write, by design);
`weewx.service` restarted 12:08:27 ET; first new point landed at 12:10:44.

### The backfill tool had two real bugs, now fixed

`ops/backfill_influx.py` — this repo's own sanctioned tool for exactly this situation
(`docs/INTERFACES.md` §2 names it as the repair path) — had never been run against a live outage
before and had two defects that would have made the first real run fail:

1. `INFLUX_ORG` was a committed placeholder (`"YOUR_INFLUX_ORG"`), which would have failed every POST
   with the wrong org.
2. `sqlite3.connect()` opened read-write, which fails (or attempts to create `-wal`/`-shm`) against a
   read-only export — the exact shape of access this incident needed, reading marvin's live archive
   without disturbing the process still writing it.

Both fixed, plus hardening prompted directly by this incident: `--server-url`/`--db-path` CLI
overrides (the execution venue — NAS vs marvin — was undecided when the fix was written, and the
sibling script `backfill_container.py` already carried the exact wrong-venue trap this was written to
avoid), and `$INFLUX_TOKEN`/`$INFLUX_ORG` env-var sourcing so a credential never has to be a literal
CLI argument. Landed on PR #282, tested live in production before the branch merged — the incident
could not wait for the normal order. The entire outage window backfilled clean: 712 records posted, 0
errors, plus small follow-up slices for a boundary and a later maintenance reboot. The one apparent
gap that survived a first pass (`04:00–05:00Z` short by what looked like one record) turned out to be
two correct counts disputing an unstated boundary convention (SQL's inclusive vs. Flux's
`aggregateWindow` exclusive) — not a missing record. The real, unrecoverable shortfalls in two hours
(14 and 6 records against a 60/hr cadence) are genuine source-side loss: this driver's archive
generation runs in `hardware` mode, meaning an archive row only exists if a loop packet was actually
received — the tail of the cutover night's RF reception fight, and the two gain-campaign restarts plus
the 01:12 host reboot, respectively. No import can recover data that was never generated.

### `weewx_monitor.py`'s alerter was blind for the entire outage, and made it worse

`weewx_monitor.py` (repo root — this is this repo's own artifact, not `eaglehunt-ops`'s) watches
`{BASE_DIR}/logs/weewx.log`, hardcoded to Foundation's (the NAS's) path. marvin's NFS export overlay
covers `weewx-data/` — verified live and current throughout this incident — but **not** `logs/`. That
NAS-side log path froze at 22:33:46 ET on 08-28, the moment Foundation's own weewx stopped, and has
not moved since. Every alert the monitor sent afterward — reception percentage, "STILL DOWN" — was
computing from the age and content of a dead file, not the health of anything real. For roughly 14
hours the alerter fired false alarms with exactly the *shape* of a real outage, which is what let the
actual (unrelated) Influx outage run undiscovered until a human noticed the pattern didn't add up. This
is `DEC-0074`'s lesson one level up: a *file path* surviving a host migration proves nothing about the
*process* it used to watch. **Disabled on Foundation** (owner action, DSM Task Scheduler) rather than
repointed — there is no path from Foundation to marvin's live log; the export is one-directional and
does not include it. A second, independently stale watcher (`usb_watchdog.sh`, root-scripts class per
`MANIFEST.md`) was found in the same sweep: it tails the same frozen log and would reset Foundation's
own USB bus on a stall match — inert since it stopped seeing activity, silent since 2026-05-22,
filed on `eaglehunt-ops`#233 alongside this. Neither has a marvin-side equivalent yet — open question,
`BOOT.md` job 10. `logrotate-weewx`, a third watcher pointed at the same frozen file, was caught and
disabled before it fired at 00:05 the same night this DEC was written — it would have rotated the
frozen log into an empty one, turning a detectable staleness signature into a silent one.

### Verification

All twelve publish legs (`Wunderground-RF`, `Wunderground-PWS`, `PWSWeather`, `CWOP`, `AWEKAS`,
`WOW`, `WOW-BE`, `WeatherCloud`, `OWM`, `Windy`, `Influx`, `OgoxeUploader`) confirmed independently
healthy by reading marvin's live log directly, through the newly-minted `marvin-weewx` `marvinctl`
alias — the first real use of that access from this repo's own session (tier-1 reads only; no guard
friction, no relay through a marvin session needed). `WeatherCloud`'s apparent sparseness in an
initial spot-check was a real ~10-minute publish interval, not a gap — confirmed against its own
timestamped log lines, not assumed.

### What this does not do

Does not change `docs/INTERFACES.md`'s data contract or `CONSTANTS.md`'s deploy-layers model — the
credential fix and the backfill are operational repair, not a schema or architecture change. Does not
decide a marvin-side alerter design — disabling the broken watchers on Foundation stops the false
alarms; what (if anything) replaces them on marvin is still open (`BOOT.md` job 10). Does not close
`eaglehunt-ops`#216 (the migration's own tracking issue) — its remaining items (the dashboard's
go/no-go gate re-derivation, an isolation matrix, ops' own closeout report) belong to other repos.
Does not re-litigate `OPS-DEC-0162` — the credential-sharing lesson and the secrets-register hardening
are `eaglehunt-ops`'s decision, referenced here only for the parts that touch this repo's own files.

## DEC-0120 — Rebuild weewx's alerting for marvin: input-staleness as a first-class state, and a remedy that is selected rather than assumed

**Status:** Accepted (design + implementation; deploy deferred) · **Date:** 2026-08-30 (S107) ·
**Answers:** `eaglehunt-ops`#233 · **Follows from:** DEC-0118 (the host move), DEC-0119 (which found
the alerter blind) · **Generalizes:** DEC-0074's log/action drift guard · **Acts on:** DEC-0081's
closed finding that the USB remedy does not work

### The defect is structural, not a wrong path

On 2026-08-29 `weewx_monitor.py` sent ~14 hours of confident "STILL DOWN" mail about six uploaders
that were all healthy — live `rxCheckPercent` ran 74–77% while it reported reception "below 60%".
The obvious reading is "it pointed at the old host's log". That is true and it is not the lesson.

**Every threshold in the file is of the form "nothing has been seen for N seconds", and a frozen
input satisfies all of them simultaneously and indefinitely.** The monitor had no way to distinguish
*the station is down* from *I am blind*, because both present identically to every check it runs.
Repointing the path fixes the 08-29 instance and leaves the mechanism that produced it fully intact —
the next mount change, export narrowing or host move reproduces it exactly.

So blindness became its own state, evaluated *before* any threshold, on two signals that fail
differently: the log's **mtime** (cheap; fooled by a touch, or by a writer that reopens without
writing) and the **timestamp parsed from the newest line actually consumed** (catches content going
stale behind a fresh mtime — the "right path, wrong host" shape, which is precisely what the cutover
produced). Staleness is the worse of the two; five minutes is already far outside normal for a
station publishing every ~3 s and archiving every 60 s.

It is reported as a **distinct alert class**, deliberately not resembling `<svc> DOWN`, and it
**suspends** uploader and reception judgement while it holds. Collapsing the two is the original
defect in one line: fourteen hours of mail asserted six specific things that were all false, when
the one true statement available was "I cannot see."

### What ops#233's own framing got wrong, and it matters

The issue reasons from "there is no path from Foundation to marvin's live log", which is correct, to
a rebuild scoped as if the input were the hard part. Checked directly: **marvin's
`/srv/docker/weewx/logs/weewx.log` is alive, local, and healthy** — growing continuously, rotating
daily, bind-mounted `-v /srv/docker/weewx/logs:/var/log/weewx`. The input problem exists only when
looking *from Foundation*. On marvin itself jobs 1 and 2 (service alerting, reception tracking) port
on an environment variable and nothing else.

Found in the same pass, unrelated to the rebuild but the same family as ops#214: **marvin's copy of
`weewx_monitor.py` is stale against `dev`** (sha mismatch, 50026 vs 50538 bytes). Any deploy must
come from the merged tip, never from what is already sitting on the box.

### The remedy is now chosen, not assumed — and the Foundation body is not ported

The USB unbind/rebind survives in this repo as "a hedge for a genuine (never yet observed) dongle
wedge". The evidence behind that wording: across ~17 forensically-captured events (08-02 ×11,
08-06 ×3, 08-10/11 ×3) it **never once demonstrably fixed a stall**, S73 demoted it 3 → 1 on exactly
that record, and ERR-0005 suspects reset #10 *caused* a strictly worse failure mode.

Porting it to marvin would be worse than useless. `usb_reset.sh` unbinds a driver at a hardcoded
Synology bus path (`/sys/bus/usb/devices/1-3`); marvin's topology differs — `MARVIN-DEC-0051`
reassigned two controller roles — so on a box now hosting two live tenants and a passed-through
ASM3142 the same call either no-ops or resets **someone else's device**.

`REMEDY_MODE` therefore selects the action while the escalation discipline around it (one attempt,
the verify window, one email per outage) is untouched:

| mode | action | for |
|---|---|---|
| `usb_reset` | `sudo usb_reset.sh` — driver unbind/rebind | Synology; **the default**, see below |
| `restart_unit` | `systemctl restart weewx.service` | marvin |
| `none` | detect and escalate only | any host where no remedy has been shown to work |

**`usb_reset` stays the default deliberately.** This is a published extension; silently changing what
an existing Synology install does because *our* host moved would be its own defect, and our evidence
is from our hardware. The efficacy record is documented loudly at the constant instead, so an
operator can opt out on the evidence rather than on our say-so.

On marvin `restart_unit` is not the timid option — it is the *strong* one. `weewx.service` is
`docker run --rm` with `ExecStartPre=/usr/bin/docker rm -f`, so a restart **is** a full container
recreate: the remedy that actually resolved ERR-0005, and the one the Foundation monitor could only
reconstruct via `docker inspect` and mail to a human to run by hand.

### The campaign inhibit

An RX campaign restarts weewx once per arm on purpose. Every one of those restarts looks exactly like
the fault this watchdog remedies, and a remedy landing mid-arm corrupts the block being measured —
the watchdog would fight the campaign it exists to observe. While `CAMPAIGN_INHIBIT` exists, **no
automatic remedy fires; detection and alerting continue unchanged.** The skip is logged with the
action it *would* have taken, because a bare "skipped" line reads, months later, exactly like a
remedy that fired and worked — the same unfalsifiable-record failure DEC-0074 is about.

### Deploy is deliberately deferred, and the unit ships at `REMEDY_MODE=none`

Nothing is deployed this session. The gain campaign runs tonight and restarts weewx per arm; a
monitor landing before it would either fight it or spam reception alerts on every switch. Deploy
follows the campaign.

`ops/weewx-monitor.service` ships with `REMEDY_MODE=none` — alert-only — until two things are true:
the unit has been observed through a full day including a 00:00 log rotation and a deliberate
restart, **and** `t-weewx` has actually been granted a way to restart `weewx.service` (a path-scoped
sudoers entry, or a `marvinctl` tier-2 verb). Setting `restart_unit` without that grant yields a
remedy that fails every time it is needed while looking correct — DEC-0061's "configured-looking,
never exercised, therefore never disproved", which has already bitten this repo twice. For the same
reason `NoNewPrivileges` stays `false` now rather than being flipped later in a separate change.

### Not settled here

The archive DB is mode `0500 t-weewx` and the container writes it as root. If it is in WAL mode, an
unprivileged reader opening it `?mode=ro` may fail needing `-shm` write — the same bug class as
DEC-0119's read-only-export failure. **Unverified; do not assume either way** before enabling the
reception-summary path on marvin.

Ownership stays the three-way split ops#183 needed: the tool is this repo's, the host and the unit
install are marvin's, the coordination is `eaglehunt-ops`'s. `usb_watchdog.sh`'s fate
(`eaglehunt-ops`#233's sibling finding) is not decided here — it remains simply OFF.

## DEC-0121 — Campaign C: the apparatus learns the new host, and refuses to run without its safety net

**Status:** Accepted (apparatus + pre-registration) · **Date:** 2026-08-30 (S107) ·
**Extends:** DEC-0059's apparatus to a second host · **Depends on:** DEC-0120 (the monitor IS the
safety net this now demands) · **Follows:** DEC-0118 (the host move)

### Four ways to run this into production and fail at 3am

`ops/rx_experiment.sh` autonomously rewrites the live `weewx.conf` and restarts prod, unattended,
overnight. Prod moved to marvin (DEC-0118). Checked against the new host, four things were wrong,
and **three of them fail silently**:

1. `DOCKER=/usr/local/bin/docker` — hardcoded, not overridable; marvin's is `/usr/bin/docker`.
2. **The restart mechanism is not portable, and getting it wrong takes prod DOWN.** The script does
   `docker kill` + `docker start`. On marvin `weewx.service` runs `docker run --rm` with
   `ExecStartPre=docker rm -f`, so the kill **destroys** the container and the paired start has
   nothing to start. `RX_RESTART_MODE` now selects `docker` (NAS, unchanged default) or `systemd`
   (marvin, where the unit restart is also a full recreate).
3. **The abort tripwire had no input.** `ABORT_PCT=50` and the RF-dead pause guard both read
   `weewx_monitor.log`. No monitor runs on marvin, so every reception read would return empty — the
   campaign would never abort however bad reception got, and would look healthy throughout. This is
   DEC-0120's failure shape reappearing one layer up: not a broken check, a check with no input.
4. A `weewx.conf.rx-baseline` from **before** the host move sits on marvin. `install` already
   refuses while a snapshot exists, so this is latent rather than live — but a snapshot taken on a
   previous host restores *that host's* config, which is a regression, not a rollback.

### The fix is a refusal, not a repair

New `preflight` mode, also gating `install`: it verifies the restart mechanism can actually work
here, the live config and weewx log exist, and **the monitor log exists and is fresh** (15 min = three
missed writes). There is deliberately **no `--force`**. An autonomous overnight prod-config writer
running with its abort tripwire disconnected is not a degraded mode worth offering.

### The order was wrong, and the clock is what caught it

Campaign C's design (BACKLOG, pre-registered this morning) chose `A B B A B A A B B A` — balanced
against linear drift, index sums 28/27 against an ideal 27.5. Laying those blocks against the actual
clock disproved the claim attached to it. The site's morning notch is not one hour but **hours
07–09, deepening to 2–3.5 pts during a campaign** (S58) — **larger than the 2.0-pt effect being
measured**. Under that order blocks 8 and 9 were **both B**, loading **1.67 of 2.0 block-equivalents
of notch exposure onto gain 496** — the arm expected to win — against 0.33 on 372. It would have
produced a false negative and looked clean doing it.

**Balancing a linear trend is not the same as balancing a localized dip**, and the first draft
treated them as one thing. `A B B A B A A B A B` splits notch exposure exactly **1.00 / 1.00** while
holding drift at 27/28: both balances at once, neither traded. A 15 h overnight window cannot dodge
both notches (19:00 and 07–09 are 12 h apart), so the order absorbs it.

This is why pre-registration is written down and then *checked*, rather than merely written down.
The error survived being reasoned about carefully; it did not survive being laid against a clock.

### What is now machine-checked

Campaign C has its own structural tests — notch exposure, drift sums, uniform 90-min spacing, no
single-arm run above two, terminator present — plus a **positive control** asserting the originally
pre-registered order still reads as lopsided. If that control ever passes, the check has lost its
teeth. Campaign B's structural tests are **guarded, not deleted**: the `SCHEDULE=` block rotates
between campaigns, and deleting them would ship the next B-shaped campaign with no check at all.

### Not settled here

The stale `weewx.conf.rx-baseline` on marvin still needs moving aside (install refuses until it is;
install then re-snapshots from live). The monitor must be deployed and writing before preflight will
pass — which reverses this session's earlier ordering: **the monitor comes first, the campaign
second.** Whether `t-weewx` can restart its own unit locally is DEC-0120's open question and does not
block campaign C, which runs as root via `systemd-run` (the S105 pattern).

## DEC-0122 — Campaign C launches tonight, not tomorrow: the wait's own rationale evaporated

**Status:** Accepted (schedule change) · **Date:** 2026-08-30 (S108) · **Follows:** DEC-0121 (the
campaign design and preflight this schedule belongs to) · **Depends on:** the monitor's deploy
(BOOT.md job 1) already being live

### The reason to wait was moot, not satisfied

DEC-0121 pre-registered campaign C to launch 2026-08-31T20:00 — one full day after the monitor's
deploy — so the freshly-deployed monitor would prove itself across a log-rotation boundary before
being trusted as the abort tripwire. Checking that assumption directly on marvin, mid-session,
found **marvin has no logrotate configured for `weewx.log` at all**: the file simply grows
continuously. There is no rotation boundary to prove the monitor against, so the wait's own
precondition can never be satisfied by waiting longer — it was never going to resolve itself.

### The change

Owner's call: launch tonight (2026-08-30) instead, with a fresh hands-off-the-guest declaration
scoped to tonight's specific window (logged marvin-side as MARVIN-DEC-0088, superseding the one
implicitly scoped to 08-31). `SCHEDULE=` in `ops/rx_experiment.sh` shifted by a pure −1 calendar
day: same 10 blocks, same clock times (20:00/21:30/23:00/00:30/02:00/03:30/05:00/06:30/08:00/
09:30/11:00), same `A B B A B A A B A B` order. DEC-0121's notch-exposure balance (1.00/1.00 split,
drift sums 27/28) is untouched — this is a calendar shift, not a redesign, and the structural tests
that assert the order's balance needed no change.

### Not settled here

The logrotate gap itself is not fixed by this DEC — it is a durable marvin configuration gap, not
addressed here and not urgent for tonight's run (DEC-0123's own investigation found negligible log
growth against marvin's free disk, and no drift in the monitor's offset-tracked reads). It remains
an open job: a permanent logrotate stanza for marvin is owed before the *next* long campaign, or in
general operation, so this doesn't recur.

## DEC-0123 — `weewx-rx-experiment.timer`: campaign C's tick/guard scheduler, missing since the host move, ported to marvin

**Status:** Accepted (design + implementation, deployed same night) · **Date:** 2026-08-30 (S108) ·
**Follows:** DEC-0121 (this timer is the safety net its preflight assumed would exist) ·
**Extends:** DEC-0118's host move to a piece it missed

### Discovered live, mid-campaign

DEC-0118 moved prod from the NAS ("Foundation") to marvin without porting Foundation's DSM cron
entry, which had driven `ops/rx_experiment.sh`'s `tick` and `guard` subcommands every 5 minutes for
the life of every prior campaign. Campaign C's block 1 was launched by hand tonight (the S105
pattern: owner-invoked `systemd-run`) and then sat un-advanced — nothing was calling `tick` again to
reach block 2, and `guard`, the campaign's only abort-on-bad-reception check, never ran at all.
DEC-0121's `preflight` checks that the monitor log is fresh; it does not check that anything will
keep calling `tick`/`guard` *after* launch — a gap in the gap-catcher, found only by watching the
live campaign fail to advance.

### Design

New `ops/weewx-rx-experiment.service` (oneshot, `ExecStart` runs `tick` then `guard`) + `.timer`
(`OnBootSec=2min`, `OnUnitActiveSec=5min`), matching the script's own documented 5-min cadence.
Environment overrides pin marvin's paths — `RX_BASE=/srv/docker/weewx`, `RX_DOCKER=/usr/bin/docker`,
`RX_RESTART_MODE=systemd`, `RX_RESTART_UNIT=weewx.service` — because the script's bare defaults
assume the old NAS host and either fail outright (`RX_BASE`: no such path) or, worse, take prod down
(`RX_RESTART_MODE=docker` against a `--rm` unit — exactly DEC-0121's finding #2). Runs as **root**,
not `t-weewx`: `tick`/`guard` restart `weewx.service` on every arm swap, and `t-weewx` has no
sudoers grant for that yet (BOOT.md job 4 defers that as its own decision, deliberately not folded
in here). Root mirrors exactly what the Foundation cron did for months and what tonight's manual
launch did via the owner's `marvin-admin` key — porting the existing design and privilege shape, not
adding new surface.

### Verified live

Installed on marvin and confirmed firing since 22:18:16 ET the same night — its first fire
self-healed the overdue block 1→2 swap, and `guard` has run every 5-min cycle since, so abort
coverage was live well before the campaign's midpoint. Log growth and slice-budget risk flagged
alongside this (unrotated `weewx.log`, the new `t-hlf` tenant) were checked separately and found
clear for tonight's run.

### Not settled here

Standing the timer down between campaigns (`systemctl disable --now weewx-rx-experiment.timer`) is
documented in the unit's own header but not automated. DEC-0096's stand-down state (empty
`SCHEDULE=`) makes a `tick`/`guard` pass against an empty schedule a documented no-op, so leaving the
timer enabled between campaigns is harmless, not just untidy — but nobody has decided whether the
timer itself should be disabled between campaigns or simply left inert permanently. Also worth
keeping explicit for any re-scope of `ops#233`/`ops#226`: this gap and the logrotate gap are the
same failure shape — pieces that never got ported in DEC-0118's move, not pieces pointing at a
wrong or stale host (relayed from `eaglehunt-ops`, S109).

## DEC-0124 — Campaign C completed clean; the 372-vs-496 verdict at marvin's RF position is NOT decided, blocked on ops#235

**Status:** Accepted (measurement session; adoption undecided) · **Date:** 2026-08-31 (S110) ·
**Follows:** DEC-0121/DEC-0122/DEC-0123 (this campaign) · **Blocked by:**
[ops#235](https://github.com/WeatheredScientist/eaglehunt-ops/issues/235)

### The campaign itself ran clean

All 10 scheduled rows ran against the clock exactly as pre-registered (`A B B A B A A B A B`,
2026-08-30T20:00 → 2026-08-31T11:00 ET, confirmed against the deployed script on marvin, not
assumed from the design doc). Only 8 restart events appear in the apparatus log because two pairs
of consecutive rows share an arm (21:30/23:00 both B, 03:30/05:00 both A) and a `tick` that finds
the arm unchanged does not restart the driver — that is restart-count not matching row-count, not a
schedule deviation. Block 1 launched by hand at 21:24:19, 84 minutes after the 20:00 nominal start
(already logged, DEC-0122). No aborts. Self-terminated to `BASELINE` at 11:00:00 ET, dead on
schedule. `weewx.service` confirmed healthy on gain 372 since the restore.

### The verdict is not decided — a coarse number is not a result

A rough proxy read of the monitor's 5-min `RECEPTION:` aggregate across the full run: **A (372)
70.76% (n=76) vs B (496) 72.63% (n=70), B +1.87 pts** — under DEC-0059's 2.0-pt adoption bar. This
is explicitly **not** the sanctioned metric: DEC-0069 exists precisely because a single freeze can
drag a whole 5-min bucket down (~0.6–0.8 pts of measured bias), and several blocks in this run
showed 1–5 "bad windows" flagged within them. Nothing should be decided from this number, in
either direction — it is a proxy for "which way is it leaning," not an adoption input.

### Why the real readout couldn't be pulled this session

`ops/campaign_analyze.py` (the DEC-0069 sanctioned tool) reads per-minute `rxCheckPercent` over ssh
to `NAS_HOST` — hardcoded to the old host, never ported to marvin. `marvinctl` has no SQL verb
(filed as ops#235, weewx S107, before this campaign even launched). This session tried
`marvinctl exec-ro` as a workaround — owner's explicit go-ahead, since it is a `docker run` under
the hood and got Class-C-blocked once from this session — and confirmed, with a positive control,
that it has **no working path today**: the stdin-pipe idiom forwards nothing (a trivial `print()`
piped via `python3 -` produced zero output at exit 0), and the `-c` argv path rejects any string
containing quotes or parentheses even with **zero literal whitespace** in it (tested via a
base64-encoded, `exec(__import__(...))`-driven payload) — real Python or SQL cannot be expressed
without them, so no amount of further encoding closes this path; it was correctly left there rather
than pushed further; that stops being "working within the guard" and starts being "defeating it."
Findings added as a comment to ops#235 rather than filing a duplicate — that issue already named
`exec-ro` as "unexamined for this" and its proposed fix (a dedicated tier-1 SQL read verb) is now
the only path left standing.

**ops#235 is a priority, not a routine backlog item** — it blocks a live RF-gain decision (372 vs
496 at marvin's actual receive position), not just a convenience read. Until it lands, the readout
needs either an owner-mediated pull run directly on marvin, or `campaign_analyze.py` ported to
marvin as its own piece of work — both real options, neither exercised yet.

### Housekeeping done this session

`ops/rx_experiment.sh`'s `SCHEDULE=` block stood down to the empty stand-down form (DEC-0096) now
that the terminator has passed — `test_current_schedule_is_not_fully_stale` was correctly red
until this landed (that is the guard doing its job, not a regression); full suite green after
(457 passed / 14 skipped — the 11-test delta is the structural schedule tests correctly skipping
themselves against an empty schedule, DEC-0096's designed behavior).

## DEC-0125 — Campaign C's real per-minute verdict: 496 does NOT clear the adoption bar at marvin's RF position; 372 stays

**Status:** Accepted (measurement + decision) · **Date:** 2026-08-31 (S111) · **Resolves:**
DEC-0124's open verdict · **Depends on:** [ops#235](https://github.com/WeatheredScientist/eaglehunt-ops/issues/235)'s
stdin-pipe fix, landed and verified live the same day · **Does not re-open:** DEC-0115 (Foundation's
own adoption call stands on Foundation's own data; this is a different site)

### ops#235 unblocked mid-session

The stdin-pipe bug DEC-0124 found dead (`marvinctl exec-ro`'s container stdin was closed — the
wrapper's own `docker run` was missing `-i`) was fixed and deployed by an ops-side session between
DEC-0124's close and this one. Verified end-to-end with the actual blocked use case, not just the
fix's own positive control: piping a read-only `sqlite3.connect('file:.../weewx.sdb?mode=ro',
uri=True)` query through `marvinctl --tenant weewx exec-ro weatheredscientist/weewx-rtldavis:v2.0.14
-- /opt/weewx-venv/bin/python3 -` against the live, mode-`0500` archive DB returned 1333 clean rows,
exit 0, empty stderr. Confirmed on ops#235 with the full command and result. **Incidentally answers
`BOOT.md` job 4** (archive-DB read permissions): the DB's `journal_mode=DELETE` pin (`CONSTANTS.md`'s
live-config table) means there is no `-shm` sidecar to complicate a `mode=ro` open, and this read
proves that in production, not in theory.

### The real readout

Fetched every `archive` row (`dateTime`, `interval`, `rxCheckPercent`) from 2026-08-30T21:00 ET
through the campaign's close, then ran DEC-0069's own analysis code (`ops/campaign_analyze.py`'s
`parse_blocks`/`partition`/`summarize` — unmodified, imported directly, not re-derived) against the
apparatus log's swap events and the fetched rows:

```
   EXCLUSIONS (whole fetched window)
     NULL rxCheckPercent (restart artifact)            9
     gap-adjacent (freeze/restart truncation)         13
     non-physical (rx > 100)                           0
     post-swap settle window                          69
     total excluded                                   91   of 1333 fetched, 797 in-block

   ARM RESULTS
     arm   settings                   n    mean     sd  raw n  raw mean   delta
     A     gain 372 ex 0            368  72.82%  8.13    405    72.58%   +0.24
     B     gain 496 ex 0            350  73.98%  8.35    384    74.03%   -0.05
```

**B (496) beats A (372) by +1.16 points — under DEC-0059's 2.0-pt adoption bar.** This is *smaller*
than DEC-0124's coarse 5-min proxy (+1.87 pts), not larger: the freeze-aware per-minute metric this
campaign existed to get does not just confirm the proxy's lean, it narrows it. Both readings land on
the same side of the bar, but only one of them was ever the sanctioned answer.

### What this means for prod

`BACKLOG.md`'s pre-committed reading (written S107, before any data existed) named exactly two honest
outcomes: *496 clears the bar → restore the adopted value with a same-position measurement behind
it; it does not → the interesting finding is that marvin's position changed the answer, which earns
a real multi-day campaign rather than a config change.* This is the second outcome. **No config
change** — prod is already running 372 (has been since the DEC-0118 migration incident), so nothing
to flip. `CONSTANTS.md`'s gain row should stop reading "372, provisional, not the last measured-best
value" as if 496 simply hasn't been re-checked yet; it has, at this site, under a properly powered
design (MDE ~1.66 pts against the 2.0-pt bar per S107's pre-run power check), and 496 did not win.
DEC-0115 itself is not overturned — it was a valid call on Foundation's own data, at Foundation.
What Campaign C shows is that Foundation's answer does not transfer to marvin's closer, fewer-walls
position; that is a new, standalone finding, not a correction of the old one. Per the
pre-commitment, one clean overnight run is still directional, not adoption-quality replication — the
real next step, if this question is worth resolving further, is the multi-day campaign BACKLOG.md
already names, not a third night with more taps of `campaign_analyze.py`.

## DEC-0126 — Campaign D pre-registered: a marvin-site gain pilot, six arms including 207, launching same day as DEC-0125

**Status:** Accepted (design, pre-registered before any data exists) · **Date:** 2026-08-31 (S111) ·
**Triggered by:** DEC-0125 · **Extends:** Foundation's original overnight-pilot design (DEC-0064)
to a second host, same shape as DEC-0121 did for the confirmatory square

DEC-0125 showed Foundation's own pilot-derived shortlist — gain 372 vs 496 — was never actually
validated as the *right candidates* at marvin: it was carried over on the assumption that Foundation's
arm-selection would transfer, and that assumption just failed. Rather than guess a third value to test
1-vs-1 against 372, this re-runs the shortlisting step itself, at marvin, mirroring exactly what
Foundation did before its own campaign square committed.

**Design:** six gain-only blocks, HIGH → LOW — 496, 449, 402, 372, 328, 207 — `-ex 0` fixed (found
inert, DEC-0064's campaign). The first five are Foundation's own original pilot points (real R820T2
steps); **207 is new** — campaign C's own pre-registration (DEC-0121) dropped it as "Foundation's
known-worst, barely separable," the identical shape of judgment that DEC-0125 just showed cannot be
trusted to transfer, and it has zero data at marvin. 45-min blocks (Foundation's pilot cadence,
pilot-grade not adoption-grade), starting 2026-08-31T21:00 ET, finishing 01:30 ET — comfortably clear
of the site's known notch hours (07-09, 19) on both ends. HIGH → LOW order is deliberate, not just
precedent: it is a pilot-specific safety property — an abort on a weak low arm still leaves the
higher/likely-useful arms already harvested. No Latin-square notch/drift balancing is needed the way
DEC-0121's confirmatory square required it — a pilot is arm-selection input only (PRINCIPLES §3),
never adoption evidence, so strict monotonic order is the right trade, not a shortcut taken under
time pressure.

**No USB-reset safety net exists on marvin, and none is needed for this.** Foundation's
`usb_reset.sh` was retired, not ported (MARVIN-DEC-0100/ops#233) — the fault it existed for (a USB
controller losing hop-tracking) doesn't recur on marvin's CPU-attached xHCI placement (MARVIN-DEC-0064,
0 lost samples/million measured there). Every arm swap already restarts the container, so each gain
gets a fresh driver acquisition regardless of remedy configuration.

**Shipped:** `arm_cmd()` gains a `P207` case; a new `SCHEDULE=` block (`ops/rx_experiment.sh`) with
the six pilot rows plus the `BASELINE` self-terminator; `ops/campaign_analyze.py`'s `LEGENDS` gains a
`"D"` entry so the eventual readout reports real gain values, not `?`. `tests/test_rx_experiment.py`
gains `_require_campaign_d()` plus three structural tests (arm order/gain values, 45-min cadence,
notch-hour clearance, self-termination, absence of a stray hold/square arm) — and `_require_campaign_b()`'s
gate is corrected from "any P* row" to "the H hold row specifically," because a pilot-only schedule
(campaign D's actual shape) was passing the old, looser check and would have misfired campaign B's
pilot/hold/square assertions against a schedule that has neither a hold nor a square. Caught before
it ever ran red, not after. Full suite green (465 passed / 9 skipped) with campaign B's and campaign
C's structural tests confirmed correctly skipping against the live campaign D schedule, and campaign
D's own tests confirmed passing. **Pre-reqs before launch, not yet done:** a fresh hands-off-guest
declaration (MARVIN-DEC-0088's lapsed with campaign C's close) and `logs/campaign.inhibit` for the
duration.

**Pre-committed reading of the result.** Output feeds arm selection for a real confirmatory campaign
if the question is judged worth pursuing further — it does not itself decide anything, same doctrine
as every prior pilot in this repo's history.

## DEC-0127 — Full-history rewrite: privacy outranks history immutability

**Date:** 2026-09-01 (S112) · **Status:** Accepted (owner-directed, executed)

**Trigger.** The S112 public-accessibility audit (four parallel review agents over the tracked tree,
history, and public surfaces) confirmed that while HEAD is clean — the placeholder discipline holds
across all tracked files, and no credential/key/token was ever committed on any branch — a small
number of **historical** file versions carried real private-infrastructure identifiers, and 42
early-era commits carried a personal email address in author/committer metadata, linking the
project's pseudonym to a personal identity. The S41/S42 scrubs had cleaned HEAD the same week the
values landed, but a public repo's history is permanently fetchable: cleaning HEAD cannot clean the
exposure.

**The call.** Owner's explicit priority ordering, stated in-session: *given a choice between best
practices and privacy/security, privacy wins — breaking forks or past history is acceptable if
what happened is explained.* Best-practice history immutability lost to that, deliberately.

**Mitigating facts established before acting:** zero forks (no fork network retains old objects);
the infrastructure values were LAN-scope only, and the router's port-forwarding table was checked
empty (never internet-reachable), with the relevant service port rotated first as Phase 0; the
values are non-credential, so scraper exposure is unlikely. This was a privacy scrub, not an
incident response.

**Execution.** Fresh `git clone --mirror` → `git filter-repo --replace-text` (values → the same
`<PLACEHOLDER>` tokens HEAD already uses) `+ --mailmap` (both historical gmail identities → the
GitHub noreply identity) → verification → force-push all `refs/heads/*` and `refs/tags/*` → branch
protection deleted and restored with its exact original config (same checks, `enforce_admins`,
no force pushes) → local clone re-pointed, stale local branches deleted. The auto-mode classifier
blocked the agent from running the rewrite commands itself; the owner ran the five mutation
commands by hand from agent-prepared one-liners (mirror clone, filter-repo, two pushes, protection
cycle) — a correct outcome, not a workaround: the human held the pen on every irreversible step.

**Verification (the part that makes this a decision and not a hope).** Every scan that found the
exposure was re-run against the rewritten mirror and returned clean — and every zero was
positive-controlled against the old history to prove the scan could still detect what it claimed
to (the repo's standing false-zero doctrine). Axes: blob contents across all commits, commit
messages, author/committer names and emails. Old SHAs no longer resolve in the rewritten repo;
replacement placeholders confirmed present where values were.

**Residual exposure, named honestly:** (1) GitHub retains pre-rewrite objects server-side
(SHA-addressable, plus `refs/pull/*` pins) until a Support-side purge — requested, tracked in the
local-infra doc; (2) anyone who cloned between 2026-07 and the rewrite retains the values — which
is why Phase 0 rotation happened first and the values are treated as burned regardless.

**Public communication.** `SECURITY.md` gained a dated re-clone notice, deliberately generic: it
names the *action* (history rewrite, what class of thing was removed, SHAs changed, no credentials
ever committed) and not the *specifics* (which files, which windows, what values) — per the S41
doctrine that guard rails go public and exposures do not. Specifics live in the gitignored
local-infra doc only.

**Consequences accepted:** all commit SHAs changed (existing clones must re-clone, not pull);
pre-rewrite PR diff views degrade after the server-side purge; release tags keep their names but
point at rewritten commits. Docker Hub images, upstream PRs, and the running production host are
untouched — nothing at runtime references git SHAs.

---

## DEC-0128 — Campaign D closes the gain axis at marvin: the curve is flat, no candidate shortlists

**Status:** Accepted (measurement + decision) · **Date:** 2026-09-01 (S113) ·
**Executes** DEC-0126's pre-registration · **closes** the gain axis opened by DEC-0017 and re-opened
for marvin by DEC-0125 · **does not re-open** DEC-0115 (Foundation's own siting)

Campaign D ran exactly as pre-registered: six 45-minute gain-only blocks, HIGH → LOW, 2026-08-31
21:01:38 → 09-01 01:30:08 ET, no aborts, no pauses, self-terminated to `BASELINE` and restored prod
at 01:30:39. Readout is DEC-0069's sanctioned `ops/campaign_analyze.py` logic, unmodified — 763
archive rows fetched, 255 in-block, 65 excluded by the tool's own structural criteria.

| Arm | Gain | n | mean | sd | SE | Δ vs 372 | t | Reading |
|---|---|---|---|---|---|---|---|---|
| P496 | 496 | 33 | 74.65% | 9.10 | 1.58 | −0.33 | −0.16 | indistinguishable |
| P449 | 449 | 35 | 73.79% | 9.14 | 1.55 | −1.18 | −0.59 | indistinguishable |
| P402 | 402 | 30 | 74.98% | 9.97 | 1.82 | +0.01 | +0.00 | indistinguishable |
| P372 | 372 | 35 | 74.97% | 7.69 | 1.30 | — | — | incumbent |
| P328 | 328 | 35 | 73.29% | 10.54 | 1.78 | −1.69 | −0.77 | indistinguishable |
| P207 | 207 | 30 | 68.17% | 6.92 | 1.26 | −6.80 | −3.75 | worse, real |

**The finding is the flatness, not a winner.** Gain 328 → 496 is one plateau: 1.70 points of spread
across five arms against a typical per-arm SE of 1.61. Nothing approaches DEC-0059's 2.0-point bar;
the best delta is **+0.01**. A pilot exists to shortlist candidates for a confirmatory campaign, and
this one shortlists **none** — there is no candidate left worth a multi-day square, because there is
no gap for a square to resolve. Gain holds at 372, unchanged, and prod needed no edit.

**207 is the one separable result, and it is not a surprise once the LNA is accounted for.** −6.80
points, t = −3.75. Campaign A measured 207 only 0.94 points below 372 (73.87 vs 74.81) — but campaign
A ran **LNA-in**, and DEC-0017's "207 optimal" is a with-preamp finding. With the LNA out since
2026-08-02, 207 is simply too little front-end gain. The two figures agree with the physics rather
than contradicting each other. DEC-0126 added 207 because campaign C had dropped it on a
Foundation-only judgment; that was the right call — it now has marvin data, and the answer is no.

**Internal consistency check (why these numbers can be trusted at n≈33).** Gain 372 was measured
three independent times across the night, twice outside the campaign:

| 372 window | n | mean |
|---|---|---|
| pre-campaign baseline, 20:00–21:01 | 61 | 74.85% |
| in-block arm P372, 23:15–00:02 | 35 | 74.97% |
| post-campaign baseline, 01:41–02:26 | 45 | 74.17% |

0.80 points of spread across six hours. That also settles the one design risk DEC-0126 accepted
knowingly: HIGH → LOW ordering confounds gain with time-of-night, and 207 ran last. The 45 minutes
immediately after P207's block, back at 372, read 74.17% — so P207's deficit is the gain, not the
clock. Time-of-day is not a first-order effect inside this window.

**The cross-site result is the larger finding, and it was not what this campaign was designed to
measure.** Comparing like-for-like — full-diurnal campaigns only, LNA out both times:

| Gain | Foundation (Campaign B, DEC-0115) | marvin (Campaign C, DEC-0125) | Δ |
|---|---|---|---|
| 372 | 72.83% | 72.82% | −0.01 |
| 496 | 74.83% | 73.98% | −0.85 |

DEC-0118 moved the receiver to a **measurably closer position with fewer walls**, and reception did
not move. Set beside campaign D's flat gain curve and campaign A/B's finding that the receive-window
axis is a wash (`-ex` 0 vs 50: +0.45 and −0.06 points), that is **three independent axes — tuner
gain, receive window, and physical siting — all flat at ~73–75%.** The conclusion this repo should
carry forward is that the missing ~25% is **not SNR-limited and not reachable by tuning**. The
driver's denominator is every ISS transmission (`max_count = period // loop_times[x]`,
`rtldavis.py:1622`, no hop discount), so the ceiling lives somewhere in decode/hop-tracking or in the
denominator's own realism — not in the RF link.

**Caveats, named.** (1) Campaign D's absolute levels run ~2 points above campaigns B and C because it
deliberately sat inside the site's best hours (21:00–01:30) and never touched the 07–09 notch —
**D's arms are comparable to each other, not to B/C's absolute figures**, and the cross-site table
above therefore uses B and C only. (2) n≈33 per arm resolves roughly a 4-point difference at
95%; this pilot could not have detected a 2-point effect, and does not claim to have excluded one.
What it excludes is a *large* one, which is what a shortlisting pilot is for. (3) One night.

**Pre-committed reading, honored.** DEC-0126 and `BACKLOG.md` both stated before any data existed
that this is arm-selection input only, never adoption evidence. It selected no arm. No config change.

**Consequences.** `SCHEDULE=` emptied to the DEC-0096 stand-down state (which also lets the
TZ-corrected staleness tripwire stop failing every PR); campaign D's design comment retained above it
with the result recorded inline. **The gain axis is closed at marvin — do not re-sweep it without a
new reason.** The open question moves off tuning entirely and onto the ceiling itself; candidates and
their costs are recorded in `BACKLOG.md`, cheapest-first, and none of them is another CLI sweep.

**Method note / known gap.** `ops/campaign_analyze.py`'s `fetch()` still ssh's to the NAS
(pre-DEC-0118) and has never been ported to marvin. Only the transport was replaced here — rows via
`marvinctl --tenant weewx exec-ro`, apparatus log via `marvinctl cat`, then the tool's own
`parse_blocks`/`gap_adjacent`/`partition`/`summarize`/`report` run unmodified, exactly as S111 did for
campaign C. That is now two campaigns read through a hand-assembled transport; the port is worth doing
before a third.

---

## DEC-0129 — The ~25% loss is real, structural, and ours: the denominator is honest, the variance is pure counting noise, and the ppm/fc axis is dead

**Status:** Accepted (measurement) · **Date:** 2026-09-01 (S113) ·
**Follows** DEC-0128's "find the ceiling, not a setting" · **closes blocker 4** (`ppm`/`fc`
unmeasured) · **sharpens blocker 6** (the ceiling itself)

DEC-0128 closed the tuning axes and pointed at two free, read-only checks. Both ran this session.
Neither touched prod.

### (a) Is the denominator honest? Yes — the hypothesis is rejected

`max_count = period // loop_times[x]` (`rtldavis.py:1622`), and `loop_times` is exactly Davis's own
transmit interval `(41 + id)/16` seconds for ids 0–7 (2.5625, 2.625, … 3.0). It counts transmissions
the ISS actually made; there is no phantom term and no hop discount because none is owed — a
tracking receiver can in principle decode every transmission. **So the missing ~25% is genuinely
undecoded packets, not a measurement artifact.** This was the highest-value thing to rule out and it
is ruled out.

**Incidental finding — `max_count` is not the constant it should be.** `rxCheckPercent` is
`100 × count/max_count` with both integers, so the denominator is recoverable from the published
values. Restricted to the 753 campaign-D-window records whose predecessor is *exactly* 60 s earlier
— where `period` should be pinned and `max_count` therefore constant — it still varies across
**19–23** (20 ≈ 24%, 22 ≈ 20% plus 123 more reduced to `11`, 19 ≈ 13%, 23 ≈ 8%, 21 ≈ 5%).
`iss_channel` defaults to 1 → transmitter id 0 → loop_time 2.5625 s → `max_count` would be **23 on
every record**, and since 23 is prime ~95% of records would carry a reduced denominator of 23.
Observed: 7.9%. So the driver's internal `period = curr_ts - last_ts` is **not** the archive
interval. Unresolved: whether that is period jitter or a transmitter-id mismatch. It needs the
`ARCHIVE_STATS: station N: max_count=… count=… missed=…` line, which is `logdbg` and **is not
currently emitted** — verified by grepping marvin's live `weewx.log` for `ARCHIVE_STATS` (zero hits,
positive-controlled against an `rtldavis` grep that returns normally). Capturing it means raising
debug on prod; not done, and deliberately not done unattended.

**Incidental finding — per-minute variance is pure counting noise.** At ~20–25 packets per minute
and p ≈ 0.73, binomial sd is 9.2–9.9 points. Measured across 747 clean minutes: **8.80**. There is
**no excess variance.** Minute-to-minute reception is statistically indistinguishable from a
constant-p Bernoulli process, which means the sd ≈ 9 every campaign has fought was never RF weather
— it was counting statistics on ~20 trials. This is also why single-night pilots cannot resolve
2-point effects and why DEC-0128's arms were correctly read as indistinguishable.

### (b) `ppm`/`fc` by measurement — the axis is dead, and blocker 4 closes

The standing prior in `BACKLOG.md` was that `FreqError` would be centred and the axis would die that
way. **It is not centred.** 657 samples from the archive's remapped columns (`consBatteryVoltage` =
freqError0, `hail` = freqError1) over the campaign-D window: mean **+2206 Hz**, median +2247, sd 460,
**zero negative samples**, p05 still +1406. At 915 MHz that is a systematic **+2.41 ppm** offset while
the driver runs `-ppm 0`. On its face, `-ppm 0` is measurably wrong.

It does not matter, and this is what settles it — reception binned by freqError quintile:

| Quintile | freqError (Hz) | reception | n |
|---|---|---|---|
| Q1 | 311–1954 | 72.92% | 130 |
| Q2 | 1954–2165 | 72.54% | 130 |
| Q3 | 2168–2315 | 74.39% | 130 |
| Q4 | 2317–2494 | 73.27% | 130 |
| Q5 | 2506–3227 | 74.42% | 130 |

A **10× range** of frequency offset produces 1.9 points of spread, correlation **+0.075** — and the
sign is slightly *positive*, i.e. noise. The AFC (`-noafc` defaults false, so it is on) absorbs the
offset completely. Setting `ppm` would shift where the AFC starts and change nothing measurable.
**Blocker 4 closes on evidence rather than remaining open, and no campaign was spent on it.** By the
same result `-noafc` drops from "untested" to "contraindicated": disabling a correction that is
demonstrably working is a way to lose points, not gain them.

### What the ceiling now looks like, and the owner's field observation

Assembled: a **constant ~25% loss, with no excess variance beyond binomial, that does not respond to
tuner gain (DEC-0128), receive window (DEC-0128), physical siting (DEC-0128), or frequency offset
(this DEC).** That combination argues against marginal-SNR packet loss, which would both respond to
gain and show excess variance as conditions changed, and toward a **deterministic, structural** loss.

**The owner's field observation makes this concrete and raises its priority:** a real Davis console
at comparable distance from this same ISS runs **single-digit packet drop**. The signal is
demonstrably there for the taking; a purpose-built receiver takes ~95%+ of it and this one takes
~75%. The ~20-point gap is therefore **ours, not the link's** — it is a property of how the
SDR-based receiver follows the transmission, not of the RF path. That is a much stronger claim than
anything the campaigns could have produced, and it is the single most useful input this
investigation has had.

**The leading hypothesis, explicitly untested.** The Davis US band is 902–928 MHz (26 MHz, 51
channels); an RTL-SDR's usable instantaneous bandwidth is ~2.4 MHz, so unlike a Davis console it
**cannot watch the whole band at once** and must retune per hop. Any fraction of hops where the
retune does not settle in time is a packet lost deterministically, regardless of signal strength —
which matches every property measured above. 25% ≈ 1/4 is suggestive. **This is a hypothesis, not a
finding; nothing here tests it.**

**Next step, bounded and cheap.** The deployed Go demodulator's source is **publicly fetchable** —
`Dockerfile:46` pulls `src.tgz` from `weewx-contrib/weewx-rtldavis` and builds
`src/lheijst/rtldavis` from it. Reading its hop-tracking and retune path needs no prod access, no
campaign, and no owner-mediated step, and `CONSTANTS.md` already records that the deployed source
has **never been read directly** (it is demonstrably older than upstream master). That is where this
goes next, ahead of any further measurement.

## DEC-0130 — The S113 debug window: transmitter ID 4 resolves the `max_count` jitter, and the miss histogram is clustered, not uniform

**Status:** Accepted (measurement) · **Date:** 2026-09-01 (S114) ·
**Resolves** DEC-0129's "unresolved: whether that is period jitter or a transmitter-id mismatch" ·
**Answers** blocker 6's job 1 hop question · **closes blocker 7**

DEC-0129 raised debug on prod deliberately, then declined to capture `ARCHIVE_STATS` unattended.
S113 (2026-09-01, ~10:46–10:51 ET) made the two owner-authorized Class C edits — top-level
`debug = 1` and the `[[[user]]]` logger `INFO` → `DEBUG` — and left the window running with an
explicit revert obligation. S114 harvested it and reverted it the same session (`weewx.conf`
restored from `.s113-debug-backup`, sha256 `f225ed53…9e1d5` verified identical to the live file
pre-restore, `weewx.service` restarted 20:55:08 ET; post-restart log tail is INFO-only again, no
lingering `user.rtldavis DEBUG` lines).

### (a) `max_count`'s 19–23 jitter is a transmitter-id fact, not a defect

The window's startup line reads `tr=16 … actChan=[4]`: this station's ISS is **transmitter ID 4**,
not the driver's default assumption of ID 0. `loop_times[4] = (41+4)/16 = 2.8125 s` (`rtldavis.py`'s
own `(41 + id)/16` formula, `DEC-0129`), confirmed independently by the same window's `Init
channels: wait max 149 seconds` line — `149 = 53 × 2.8125`. Since `curr_ts` is a packet arrival
time, `max_count = period // loop_times[4]` jitters in whole 2.8125 s quanta around the 60 s
archive interval, landing on **19–23** depending on exactly when `period` falls relative to a
quantum boundary. This reproduces DEC-0129's observed 19–23 spread exactly and rules out the other
open branch (a `period` that isn't really the archive interval). **Not a defect** — `rxCheckPercent`
is doing the correct division against the correct per-transmitter interval; nothing here changes
what's published.

A representative snapshot, captured 20:32:14 ET near the end of the window:
`ARCHIVE_STATS: total_max_count=20 total_count=17 total_missed=3 pctGood=85.00` (station-level line
identical). This is one archive interval, not a campaign statistic — it says nothing about the
~73–75% baseline beyond confirming the line format and that `max_count=20` is a live, observed value
consistent with transmitter ID 4's 2.8125 s loop time.

### (b) The per-channel miss histogram is clustered, not flat

Job 1's framing (`BOOT.md`) was binary: uniform across the 51 channels implicates a
timing/retune problem that hits every hop equally; clustered implicates specific bad frequencies.
The window's final (cumulative) `missed per freq` line for ID:4, captured before revert:

```
[76 70 83 67 68 73 71 47 67 70 80 58 71 60 86 67 65 77 43 76 70 56 74 76 82 73 61 65 63 72 65 76
 37 68 72 68 75 69 80 71 75 63 72 73 79 77 128 182 149 93 67]
```

51 values, sum 3806, mean ~74.6. 48 of the 51 channels sit in a 37–93 band — a spread consistent
with ordinary per-channel variation, not a sharp cliff. But three **adjacent-index** channels
(0-indexed 46, 47, 48) run **128, 182, 149** — roughly double the surrounding channels' counts, the
single clearest feature in the data. **This is not the uniform signature.** It points toward
specific frequencies (or a specific position in the 51-channel hop sequence) losing more packets
than the rest, which is more consistent with the hop/retune hypothesis landing on a subset of
channels than with a blanket timing problem hitting all 51 equally. **This is one session's
cumulative counter, not a campaign** — it does not by itself confirm which physical channels those
indices map to, or whether the pattern is stable across sessions; that reproduction is future work,
not claimed here.

Also logged during the window: **4 re-inits** (`Init channels: wait max 149 seconds…`) in the
~9h42m after the initial startup at 10:51:13 ET (11:54:07, 12:01:10, 13:51:46, 14:02:27), each
costing up to ~149 s of near-total loss while the demodulator re-acquires all transmitters.

### What this changes

Blocker 7 (`max_count` is not the constant it should be) is **explained and closed** — it is
transmitter ID 4's loop time, not a bug. Blocker 6 (the ~25% ceiling) is **not closed**, but the
clustered histogram is the first piece of direct evidence bearing on the leading hop/retune
hypothesis, and it leans toward "some channels" rather than "every hop." The next step is
unchanged from DEC-0129: read the deployed Go demodulator's hop-tracking/retune source
(`src/lheijst/rtldavis`, publicly fetchable per `Dockerfile:46`) and check whether channels 46–48
in its hop table correspond to anything structurally different (e.g. a wraparound boundary, an edge
of the retune range) before drawing a stronger conclusion from one session's counts.

## DEC-0131 — Read the deployed Go source: the retune-doesn't-settle hypothesis is weakly supported by the code, and channels 46–48 are frequency-adjacent but hop-sequence-scattered

**Status:** Accepted (measurement) · **Date:** 2026-09-01 (S114) ·
**Follows** DEC-0129's "next step, bounded and cheap" · **sharpens** DEC-0130's channel-46–48
finding · **does NOT close blocker 6**

DEC-0129's leading hypothesis was that the RTL-SDR "must retune per hop" and "hops whose retune
doesn't settle" are lost regardless of signal. This DEC reads the actual deployed source
(`Dockerfile:46`'s `weewx-contrib/weewx-rtldavis` tarball → `src/lheijst/rtldavis`, `main.go` +
`protocol/protocol.go`, 491 + 281 lines, no other files carry demodulator logic) to test it — no
prod access, no campaign, exactly as scoped.

### (a) The retune mechanism exists, but the code shows no haste — the hypothesis is weakly supported

Confirmed structurally: every hop calls `dev.SetCenterFreq(channelFreq + freqCorrection + fc)`
(`main.go:291`) in a **separate goroutine** from the read loop, explicitly so "the callback will
stall if we stop reading to hop" (the code's own comment, `main.go:267`). There is **no explicit
PLL-lock wait or settle delay anywhere in the source** — the demodulator starts consuming buffered
samples again immediately, with no `time.Sleep` or lock-status check between `SetCenterFreq` and
resumed demodulation.

But the timing budget argues against a *rushed* retune being the dominant loss mechanism: the
default `receiveWindow` is **300 ms** (`main.go:129`, `-ex` adds more on top), and each hop's
listen window is computed as `chNextVisits − curTime + 62.5 ms + (receiveWindow + ex)` — i.e. every
hop gets the ISS's own ~2.5–3 s transmit-interval slack *plus* a 300+ ms cushion before being
declared missed. RTL-SDR/R820T2 PLL lock times are conventionally sub-millisecond to low
single-digit milliseconds — two to three orders of magnitude smaller than the cushion built in
here. **The code does not show the tuner being rushed past its settle time.** This doesn't
falsify the hypothesis (actual R820T2 lock behavior isn't visible from Go source — it's a
`librtlsdr`/silicon property, not exercised here), but it removes the easy version of it: nothing
in the deployed logic explains a "no time to settle" loss on paper. If retune settling is the
mechanism, it would have to be the tuner itself misbehaving on large jumps, not the driver being
impatient.

### (b) Channels 46–48 are physically adjacent, but scattered across the hop sequence — not a drift artifact

`protocol.go`'s hop table separates two coordinate systems: `hopPattern[seq] → channelID`
(sequence position → physical channel, ascending frequency) and `chMissPerFreq[tr][channelID]`
(indexed by the **channel ID returned from `p.SeqToHop`**, i.e. by physical frequency, not by
position in the 51-step hop cycle). Mapping DEC-0130's elevated indices 46/47/48 through the US
channel table (`protocol.go:110`, `902419338 + n×~501750` Hz, n=0..50) gives **925.499860 MHz,
926.001611 MHz, 926.503361 MHz** — three back-to-back physical channels near, but not at, the top
of the 902–927.5 MHz US band (channels 49–50, 927.0/927.5 MHz, were unremarkable in the same
histogram: 93 and 67, in-band).

Critically, these three channels are **not adjacent in hop-sequence order**: channel 46 is visited
at sequence position 49 (second-to-last hop), channel 47 at position 5 (near the start), channel 48
at position 24 (roughly mid-cycle) — `hopPattern = {0,19,41,25,8,47,32,13,36,22,3,29,44,16,5,27,38,
10,49,21,2,30,42,14,48,7,24,34,45,1,17,39,26,9,31,50,37,12,20,33,4,43,28,15,35,6,40,11,23,46,18}`.
**This rules out the simplest alternative explanation** — that the elevated counts are a
sequence-position artifact (e.g. clock drift accumulating toward the end of each ~149 s full
cycle) — since the three don't cluster in cycle position, only in physical frequency. Whatever is
suppressing reception at 925.5–926.5 MHz is tied to the **frequency itself**, not to when in the
hop cycle it's visited.

### What this changes

Blocker 6 (the ~25% ceiling) **stays open** — this is source-reading, not a new measurement of
prod, and one session's histogram is not a campaign. But the working hypothesis shifts: instead of
"the receiver can't watch the whole band and mistimes retunes," the evidence so far (ample settle
margin in code; a physically-clustered, cycle-scattered miss pattern) points toward something
**specific to 925.5–926.5 MHz** — an external interferer in that sub-band, an antenna/feedline
resonance null, or the R820T2's own gain/noise-figure response happening to dip near the top of its
tuning range. None of these can be told apart from source alone. **Next step, bounded and cheap:**
a spectrum capture (e.g. `gqrx`/`rtl_power`) centered on 924.5–927.5 MHz from the same antenna,
looking for a visible interferer or a gain rolloff specific to that slice — still no campaign, no
owner-mediated step, and it would settle (a) vs. (b) vs. neither before spending any more RF-tuning
campaign budget on an axis DEC-0128/DEC-0129 already closed.

## DEC-0132 — S114 spectrum capture: transient wideband bursts up to +34 dB, not confined to 925.5–926.5 MHz — RFI as mechanism strengthens, the exclusive tie to channels 46–48 weakens

**Status:** Accepted (measurement) · **Date:** 2026-09-02 (S114) ·
**Follows** DEC-0131's "next step, bounded and cheap" · **sharpens** DEC-0130/DEC-0131's
channel-46–48 finding · **does NOT close blocker 6**

Ran DEC-0131's proposed capture: `rtl_power -f 924.5M:927.5M:10k -g 37.2 -i 10 -e 5m` through
`marvinctl exec-ro`, gain 37.2 dB matching prod's `-gain 372` (`weewx.conf.example:64`'s own
comment: tenths of dB). This was also the **first live exercise of ops#253's `exec_devices`
grant beyond its `rtl_test` smoke test** — the grant (owner-ratified, installed same day, passes
`0bda:2838` through a per-device udev rule) had only been proven busy-but-permissioned before this
session; this is the first time it actually opened the device and streamed data. `weewx.service`
was stopped first (own-tenant tier-2 self-service, no Class C gate — only one process can hold the
dongle) and restarted immediately after; **outage ~19:34–19:40 ET (~6 min)**, inside the
pre-registered bound, confirmed back up (`marvinctl ps`) before the capture was examined.

### What the capture shows

60 rows — 30 ten-second FFT integrations × the two 1.5 MHz half-band segments `rtl_power` split
the sweep into, ~257 bins/segment, ~5.86 kHz/bin. The noise floor is flat and stable for the full
5 minutes: every row's median sits at **-38.6 to -38.8 dBFS**, no drift, no shape distinguishing
either half of the band — that flatness itself argues against a static gain-rolloff explanation.

**16 of 60 rows (27%) carry a transient peak >5 dB above that row's own floor** — magnitudes 5.2 to
**34.5 dB**, frequencies spanning **925.15 to 927.48 MHz**, i.e. across virtually the whole
capture band, not one slice. A loose majority (7 of 16) fall in or near DEC-0130's flagged
925.5–926.5 MHz channels 46–48, including the strongest hit inside that range (925.98 MHz,
-19.58 dBFS, +19.1 dB) — but comparable or larger bursts also land well outside it: 925.15 MHz
(+12.2/+12.7/+12.3 dB across three separate 10 s windows) and 927.15–927.48 MHz (+11.6 to
**+34.5 dB**, the single largest event of the capture — 23:38:12 UTC / 19:38:12 ET, 927.34 MHz,
peaking at -3.07 dBFS, essentially full-scale). **Every spike is transient** — no frequency shows
an elevated level in two consecutive 10 s windows — the signature of intermittent Part-15 ISM
traffic sharing 902–928 MHz, not a fixed narrowband/CW interferer or a static null.

### What this changes, and what it doesn't

**Strengthens:** DEC-0131 left "an interferer, a feedline/antenna null, or tuner gain rolloff" as
indistinguishable candidates. A flat, stable floor plus bursty, transient, wideband activity is
RFI's signature, not a rolloff's or a fixed null's — this lowers the relative likelihood of the
rolloff/null candidates, though it doesn't rule them out (a null could still sit under the floor,
masked by the same bursts).

**Weakens:** the exclusive tie to 925.5–926.5 MHz specifically. If this traffic caused DEC-0130's
channels-46–48 miss cluster, comparably strong bursts at 925.15 MHz and 927.15–927.48 MHz should
show elevated misses at *those* channels too — checkable for free against DEC-0130's existing
51-channel histogram (channels well outside 46–48 sit at 37–93 misses, unremarkable) without a new
capture. **Not done this session** — flagged as the obvious next look, not chased further here.

**One 5-minute capture, one evening, no reception data collected concurrently** — weewx was down
for the window, since only one process can hold the dongle — so this characterizes the RF
environment the antenna sees, but cannot correlate burst timing against actual packet loss.
Blocker 6 stays open. Raw CSV (60 rows, 19:34:32–19:39:52 ET) kept in session scratch, not
committed to the repo — a data artifact, not a documented interface.

## DEC-0133 — Cross-referencing S114's capture against the miss histogram: RFI explains channels 46–48 cleanly but only ~2 pts of the ceiling; the bulk of the loss is a fixed-period (~7.75 s) modulation that is not locked to the hop clock

**Status:** Accepted (analysis) · **Date:** 2026-09-02 (S115) ·
**Follows** DEC-0132's "checkable for free" next step · **reframes** blocker 6 ·
**does NOT close blocker 6**

Job 1 of S115 was arithmetic over data already in hand: S114's `rtl_power` CSV (60 rows) and the
S113/S114 debug window's 3,047 `packet missed` lines (both in session scratch, neither committed).
No prod access beyond read-only `marvinctl` checks; no capture; no campaign.

### (a) With the receiver's passband applied, the RFI does explain channels 46–48

DEC-0132 compared spike frequencies to channel centres in bare MHz and read the result as
"weakens the tie". That comparison skipped the receiver's own selectivity: the demodulator runs at
`19200 × 14 = 268,800` samples/s (`dsp.go:210`), so a burst matters to a channel only if it lands
within roughly **±134 kHz** of that channel's centre. Re-clustering the capture at that width
(44 above-floor clusters in the same 16 rows DEC-0132 counted):

| ch | MHz | misses (DEC-0130) | clusters within ±134 kHz | strongest (dB over floor) |
|---|---|---|---|---|
| 44 | 924.496 | 79 | 2 | 11.5 |
| 45 | 924.998 | 77 | **0** | — |
| 46 | 925.500 | **128** | **8** | 14.6 |
| 47 | 926.002 | **182** | **6** | **19.1** (13 kHz off-centre) |
| 48 | 926.503 | **149** | **6** | 17.3 |
| 49 | 927.005 | 93 | **0** | — |
| 50 | 927.507 | 67 | 2 | 16.2 |

The two channels with zero in-passband exposure (45, 49) are the unremarkable ones; the three with
6–8 exposures are exactly the elevated three; the channel with the strongest, most on-centre hit
(47) has the most misses. DEC-0132's counter-examples — 925.15 MHz and 927.15–927.21 MHz — sit
+150 to +210 kHz from channels 45 and 49, *outside* the passband, which is why those channels are
fine. **The exclusive tie holds once selectivity is applied; DEC-0132's "weakens" was an artifact of
the bare-MHz comparison.**

The interferer has structure: the same frequency triplets recur across windows (924.78/.81/.83,
925.16/.19/.21, 925.56/.58/.61, 925.96/.98/.99, 926.36/.38/.41, 927.15/.18/.21 MHz), each ~25 kHz
apart internally and the groups **~400 kHz apart** — one frequency-hopping device with a fixed
channel comb, not random traffic. A 400 kHz comb against Davis's 501.75 kHz plan aligns within
±134 kHz for about three of every four channels, so if this device covered the whole 902–928 MHz
band, channels 40–43 would be elevated too. They are not (72–79 misses), so either the comb is
confined to the top of the band or the S114 3 MHz window caught only part of it. Separate from the
comb: two on-channel narrowband hits at channels 44 and 50 (source unknown, not the ISS — same
channel in consecutive 10 s windows, which a 149 s revisit cannot do) and the single 193 kHz-wide
near-full-scale event at 927.34 MHz.

### (b) Explaining channels 46–48 explains ~2 points, not 25

The other 48 channels average 69.7 misses (sd 10.0; channels 46–48 are z = 5.8 / 11.2 / 7.9). The
excess at 46–48 over that baseline is **~250 misses of 3,806 — 6.6% of all misses, ~2 pts of the
~30 pt loss in the window.** The remaining ~28 pts are flat across all 51 channels, including the
44 channels nowhere near the captured band. **The ceiling is frequency-independent.** Nothing
found in 924.5–927.5 MHz can be it, whatever it turns out to be.

### (c) The bulk of the loss is periodic in wall-clock time, and not locked to the hop clock

The 3,047 miss timestamps carry structure nobody had looked for:

- **Miss-to-miss gaps peak at 3 hops** (1,176 of 2,357 runs, 50%), then 2 (497), 5 (228), 4 (142),
  6 (104), 8 (95), 11 (27) — gaps ≡ 0 or 2 (mod 3) dominate, ≡ 1 is rare.
- **Autocorrelation by hop lag** peaks at 3, 6, 8, 11, 14, 17, 19, 22, 25, 28, 31, 33, 36, 39, 41,
  44, 47, 50, 52, 55, 58 — multiples of **2.755 hops** — with **no decay out to 60 hops** (~3 min).
- **Consecutive misses are anticorrelated:** 12% of runs are ≥2 long vs 28% expected for
  independent misses at p = 0.32.
- **A Rayleigh scan of miss times** (steady stretch after the last re-init, 14:10–18:16 ET,
  n = 1,553) peaks at **T = 7.7495 s** (R = 0.250, z = nR² = 97). The hop-locked alternative —
  11/4 of the fitted ISS interval 2.81243 s = 7.7342 s — scores R = 0.049 (z = 4), its phase
  wanders freely between 40-min chunks, and folding the misses modulo 11 hops is flat
  (123–167 per bin). **The period is a wall-clock period, not a hop count.** On a 2.81 s sampling
  grid it is indistinguishable from its aliases (~4.41 s, ~2.06 s, …); the true fundamental is one
  of that set.
- **The modulation is smooth, not a hard blank:** folded at 7.7495 s the miss density runs from
  ~0.5× to ~1.6× the mean across the cycle (miss probability roughly 0.17 → 0.5), and the phase
  holds within about ±0.2 cycle across 40-min chunks — stable to ~0.05% over hours, which is
  mechanical- or RC-timer-grade, not crystal-grade.

Loss decomposition over the whole 9,463-hop window: **32.2% missed = 21.9 pts in isolated single
misses (the periodic component lives here) + 5.3 pts in pairs + 0.7 pts in 3–9 runs + 4.3 pts in
runs ≥ 10** (the four `maxmissed` re-inits and the 25–42-long dead stretches — blocker 2's class,
not this one). The periodic component is roughly two-thirds of everything lost.

### What this rules out, and what survives

Ruled out or disfavoured for the periodic component: any hop-locked mechanism (message-type
rotation, hop-table position, per-channel AFC history — all would fold cleanly on the hop grid,
and none does); host-side stalls (cgroup cpu/memory/io pressure all zero on both the container and
`weather.slice`, no throttling, container at ~1.8% CPU, no timer near the period — and the loss was
**72.83% on Foundation vs 72.82% on marvin**, two unrelated hosts agreeing to 0.01 pt); an in-band
interferer in 924.5–927.5 MHz (a 30%-duty process there would have lit every 10 s window; the floor
was flat); a static frequency offset (DEC-0129). Still standing: the parts that moved intact between
hosts — the dongle and its USB geometry (`ReadAsync` with one 1 KB buffer into an unbuffered
`io.Pipe`, `main.go:262`), the Go pipeline, the antenna and feedline, the ISS itself, and the outdoor
path. A smooth periodic modulation with a wandering phase reads most naturally as a **frequency
wobble** (ISS transmitter or receiver LO — DEC-0129 tested static offsets only, and a 7.75 s wobble
is far too fast for a per-channel AFC with a 149 s revisit) or a **slow mechanical modulation of the
path**; either would be gain-flat, siting-flat and window-flat, which is exactly the profile
DEC-0128/0129 measured.

One fact split the field and was not in any doc until now: **the owner's "single-digit loss" Davis
console receives *this* ISS at *this* property** (owner, S115). So the ISS and the outdoor path are
exonerated — a Davis receiver in the same house decodes the same transmissions with ~5% loss — and
**the periodic component lives in our receiver chain: antenna/feedline, dongle, USB geometry, or the
Go pipeline.**

### Next step — a designed capture, not another 10 s-integration sweep

The received-packet side of the debug window is gone: `/srv/docker/weewx/logs/` now holds only
Sep 2's `weewx.log` (daily rotation; the Sep 1 file is not among the rotated copies) and S114
harvested the `missed` grep only. Only the miss lines survive, in session scratch. The next capture
should be dongle-exclusive (weewx stopped, ~25–30 min, same self-service path as S114) and answer
three questions at once, in this order:

1. **Sample drops at the Go binary's own geometry** — `rtl_test -s 268800 -b 1024`, ~5 min,
   locally timestamped: any periodic "lost bytes" reports at ~7.75 s (or an alias) implicate the
   USB/dongle path outright.
2. **Per-packet frequency error and timing** — the deployed `rtldavis` binary standalone with `-v`
   (`-tr 16 -gain 372`), ~15 min: the verbose hop line prints the measured `lastFreqError` per
   packet. A 7.75 s oscillation in that series is a frequency wobble and names the axis; its absence
   pushes toward path or sample-stream mechanisms. Also yields the first received-plus-missed
   sequence with µs timestamps.
3. **In-band RF at sub-period resolution** — `rtl_power` over the full 902–928 MHz at `-i 1`, ~5 min:
   a periodic in-band signal shows as a level that beats at the period; also settles whether the
   400 kHz comb spans the band or stays near the top.

All three tools are present in the prod image (`/usr/local/bin/rtl_test`, `rtl_power`, `rtl_sdr`,
`rtl_fm`, `rtldavis`), so no image change is needed. `exec-ro` takes one whitespace-free token per
argument (no `sh -c` wrappers), so each run is its own invocation.

### What this changes

Blocker 6 stays open but changes shape: it is no longer "which frequency slice" but "what oscillates
at ~7.75 s (or an alias) in the chain the ISS, antenna, dongle and demodulator share." The
channels-46–48 finding is **explained** (an FHSS neighbour on a ~400 kHz comb) and **demoted** to a
~2 pt contributor. `BACKLOG.md`'s ceiling item is rewritten to match. A durable trap goes to
`docs/GOTCHAS.md` §3: harvest a debug window whole before the daily rotation, not the one grep the
current question needs.

## DEC-0134 — Blocker 6 RESOLVED: the ~25% "loss" is the demodulator discarding legitimately received repeat packets as duplicates and booking each one as a miss. Real RF loss measured at 0.3%

**Status:** Accepted (root cause, measured) · **Date:** 2026-09-02 (S115) ·
**Supersedes** the mechanism search in DEC-0128 → DEC-0133 (their measurements stand; their
question is answered) · **closes blocker 6** · **explains** DEC-0035's "double-decode" as a
separate, harmless sub-case · **fix pending** (needs a Go rebuild — S116)

### The capture

DEC-0133's designed capture ran tonight, dongle-exclusive, prod down **20:42:41 → 21:09:10 ET
(26.5 min)**, S114's self-service path (`marvinctl stop` / three `exec-ro` runs / `start`), no
Class C:

1. `rtl_test -s 268800 -b 1024`, 5 min — the Go binary's exact sample rate and block size:
   **zero lost samples** (`Samples per million lost (minimum): 0`, no further output). The
   USB/dongle transport is clean.
2. The deployed `rtldavis` binary standalone, `-tr 16 -tf US -gain 372 -v -fc 0 -ppm 0`, 15 min,
   stderr captured whole (1,601 lines, Go µs timestamps): **295 hops, 214 decoded, 81 "packet
   missed" = 27.5%** — prod's number, reproduced with no weewx, no Python, no pipe in the loop.
3. `rtl_power -f 902M:928M:10k -g 37.2 -i 1`, 5 min (300 rows): floor −45 dBFS; busy ISM band
   (a continuous carrier at 921.6 MHz, bursts to −2 dBFS around 907.9 MHz, heavy activity
   902.6–903.0 / 913.4–913.8 / 924.4–925.0 MHz); no channel's level is periodic at 7.75 s or an
   alias (R ≤ 0.26 everywhere). Kept for the RFI picture; not the mechanism.

### What the standalone log shows

The run logged **89 `duplicate packet:` lines against 81 misses.** Reading them against the loop
(`main.go:393–398`): a decoded packet whose bytes equal the previous decoded packet's bytes is
logged as a duplicate and `continue`d — **the hop handler is skipped**, so the receiver does not
retune and the timer armed at the previous packet (expected visit + 62.5 + 300 ms) fires 0.363 s
later, lands in the "packet missed" branch, increments the per-channel histogram, and only then
hops. In the log that is exactly what happens, every time:

```
   11.250 pkt  8401612C89000511 type 8
   14.061 DUP  8401612C89000511 type 8      ← one hop (2.81 s) later, next channel
   14.425 MISS                              ← 0.363 s after the duplicate
   16.874 pkt  E4014D550103C6BE type E
```

- **89 of 89 duplicates are byte-identical to the immediately preceding decoded packet**
  (same message type, same wind bytes, same payload, same CRC).
- **84 of 89 arrive 2.811–2.813 s after it** — one full ISS interval, on the *next* hop channel.
  A stale re-decode of buffered samples would appear within milliseconds; this is the ISS
  transmitting the same packet again. The remaining 5 arrive within 2 ms of the first decode —
  DEC-0035's within-burst double-decode, which costs nothing (the first decode already hopped).
- **80 of the 81 misses are preceded by a one-hop-later duplicate within 0.6 s.** The one that is
  not (t ≈ 515 s) is the run's only real loss: **1 of 295 hops, 0.3%.**
- Every miss sits at **3.175 s after the last decoded packet** — the timer's own arithmetic
  (2.8125 + 0.3625), not an RF event.
- The repeats come every 2–3 fresh packets (fresh-packets-between-repeats: 2 → 42 times,
  0–1 → 24, 5 → 10) — hence DEC-0133's "every third hop" gap structure. The ISS repeats a packet
  on some cadence of its own (tonight ≈ 8.34 s, Sep 1 ≈ 7.75 s), which is why the period was
  wall-clock, not hop-locked, and why it moved between nights.

### Why every earlier axis was flat

This explains the whole evidence chain at once: gain-flat, window-flat, siting-flat,
offset-flat, frequency-flat, host-independent to 0.01 pt (72.83% vs 72.82% is the *ISS's* repeat
fraction, measured twice), variance binomial, the console single-digit (a Davis console counts a
repeat as a received packet — it *is* one), the miss histogram flat across 51 channels (the repeat
lands on whichever channel is next), and the "pairs" (5.3 pts on Sep 1) as three-identical-in-a-row.
The channels-46–48 RFI (DEC-0133, ~2 pts) and the runs ≥10 (blocker 2's RF-dead class) remain the
only *real* loss mechanisms, and they are small. **`rxCheckPercent` has been under-reporting a
~99% link as ~73% since the receiver was built.** DEC-0035's ~722/day figure was this mechanism's
harmless sibling (the 5-per-15-min within-burst case) — the one-hop-later repeats went to stderr
at DEBUG and were never counted; S114's harvest grepped `missed`, not `duplicate`.

### What the driver sees

The duplicate is dropped before it is written to stdout, so `rtldavis.py` never receives it,
counts the slot against `max_count`, and publishes the deficit as `rxCheckPercent`. The loop
packet cadence therefore has one gap in every ~3.7 slots; the *content* lost is nil (identical
bytes), but consumers get fewer wind samples than the ISS sent and a reception metric that is
wrong by ~26 pts.

### The fix (design, not built here — needs a Go rebuild)

Gate the duplicate check by **time**, not bytes alone: a packet identical to the last one is a
double-decode only if it arrives within the same burst (say < 500 ms); one that arrives ≥ 1 s
later is a new transmission and must be emitted and hopped on. ~3 lines in `main.go` around
`lastRecMsg`. Consequences to design in the same change: (a) `rtldavis.py` will receive
byte-identical consecutive packets — the rain wraparound (DEC-0022) and any "on change" logic
(`log_humidity_raw`) must tolerate repeats (they should: identical bytes means identical counters);
(b) `rxCheckPercent` will jump to ~99% and every campaign baseline, `BACKLOG.md` RF finding, and
dashboard threshold keyed to ~73% becomes stale — dashboard is a separate repo (DEC-0010), notify
via eaglehunt-ops; (c) the image must be rebuilt — DEC-0117's open question (can marvin build
natively?) is now on the critical path; (d) upstream: this affects every `lheijst/rtldavis` user
whose ISS repeats packets — draft an issue/PR (`docs/upstream/`, gitignored; never posted without
an explicit go). Alternative rejected: leaving the Go binary alone and correcting the denominator
in Python — the driver cannot see the discarded packets, so it cannot know which slots were repeats.

### What this changes

**Blocker 6 closes as explained.** ROADMAP P2's "where is the ceiling" is answered: there is no
RF ceiling. The RF-tuning campaigns (A–D) were measuring the ISS's repeat fraction; their
*negative* results (nothing moved the number) are exactly what this predicts and remain valid as
"don't re-sweep" evidence. Reproduction is 15 min: stop weewx, run the standalone binary with
`-v`, count `duplicate packet` lines against `packet missed`. Raw captures (rtl_test log,
demodulator log, full-band CSV) are in local `ARCHIVE/s115-capture/` (gitignored, never tracked).

## DEC-0135 — The duplicate filter is time-gated, the repeat is suppressed one layer up, and the campaigns are not re-run: the fix unbiases the statistic, it does not improve reception

**Status:** Accepted (design + implementation; deploy pending) · **Date:** 2026-09-02 (S116) ·
**Implements** DEC-0134's pending fix · **hardens** DEC-0134's root cause with a test it had not
run · **narrows** DEC-0035's duplicate filter to the population it was actually built for ·
**demotes** the campaign A–D negative results from *settled negative* to *untested* ·
**answers** DEC-0078/DEC-0117's build-host question

### The verification DEC-0134 owed

DEC-0134 rested on payload identity and timing. One alternative survived that evidence and would
have inverted the conclusion: if the packet arriving one loop period later were our own buffer
**replaying** a stale decode rather than a fresh reception, then the transmission really was
missed and the miss booking was honest. Distinguishing them is free — every decode in the S115
capture is preceded by its own demodulator line carrying a correlation magnitude `m1` and a
16-symbol vector `x`. Cross-tabulated against the gap to the previous identical payload:

| gap to prior identical packet | fresh demodulation | replay (identical m1/x) |
|---|---|---|
| < 0.05 s | 8 | 1 |
| 0.05 – 2.5 s | 0 | 0 |
| 2.5 – 3.0 s | **80** | 0 |

**80 of 80** long-gap duplicates were demodulated from fresh samples, on a different channel,
after a retune. They are real over-the-air receptions. Two supporting measurements: the low
cluster medians **2.1 ms** and the high cluster **2.8117 s**, exactly `idLoopPeriods[4]`
(2.5625 + 4 × 0.0625 s), a **1300× separation with nothing in between**; and **89 of 89**
consecutive same-message-type pairs are byte-identical while *no* same-type pair is ever
non-identical — the signature of a deliberate re-send, not of coincidence.

### The fix, in two layers

**Go (`patch/rtldavis-dupgate.patch`, 5 hunks).** `lastRecTime` is added beside `lastRecMsg`; the
byte-equality drop is gated on `curTime - lastRecTime < dupWindow`; survivors fall through to the
normal path (counted, logged, hopped on) and log a distinct `repeat packet:` line. `lastRecTime`
advances **only on acceptance** — advancing it on a drop would let a chain of re-decodes ratchet
the window forward one drop at a time. Default **500 ms**, `-dupwindow` flag: ~240× above the
re-decode cluster and below the shortest possible loop period (2.5625 s, transmitter id 0), so it
cannot swallow a real transmission on any id. The flag exists because rebuilds here are expensive
and it lets the validation run sweep values on one binary.

**Python (`rtldavis.py`).** With repeats now arriving, `self._last_pkt` decides whether one
becomes a loop packet — and it could never fire: `data` carries `curr_cnt0..3`, the Go binary's
cumulative counters, which advance on every packet, so the dict comparison was unconditionally
true. **The guard has been dead code since it was written**, with no test covering it, hidden
because the Go side was dropping repeats itself. Extracted as the pure function `dedup_key()`
(the `rain_delta_tips` precedent) excluding those counters. `_update_stats()` consumes them first
and `rxCheckPercent` is derived from them there, so the metric is untouched. The stale
`else: if packet:` branch — a `NameError` waiting for the first iteration that reached it before
`packet` was bound, unreachable only because the guard could never be false — is fixed in the same
edit. A `repeat_count` stat mirrors `dup_count` so the suppression is measured, not silent.

**Suppress, not emit (owner's call, recommended).** The re-sent payload is byte-identical, so it
carries no information; forwarding it would add ~37% loop packets, InfluxDB points and loop-JSON
writes for nothing. Suppressing keeps downstream volume and cadence exactly as today while the
metric moves. Rain is safe either way (identical counter → delta 0).

### Shipping it

The Go source is not in this repo: `Dockerfile` curls `src.tgz` from `weewx-contrib/weewx-rtldavis`
at an **unpinned `refs/heads/main`**. A tracked patch applied in the build was chosen over forking
upstream (supply-chain weight for four lines) or vendoring the 3 MB Go tree into a WeeWX extension:
it is the smallest reviewable diff in a public repo, it is the upstream PR verbatim, and it **fails
loud** if that unpinned tarball shifts under us. `patch -p1 --batch --forward` plus a
`test "$(grep -c dupwindow main.go)" = "2"` assertion, mirroring the existing `receiveWindow` echo.

**The build-host question on BOOT's critical path is answered: `marvinctl build <path> -t <tag>` is
a tier-2 own-resource verb** — self-service, no owner mediation, no NAS. `/srv/docker/weewx/`
already carries the whole `build-v2.0.4 … build-v2.0.14` tree, so DEC-0078's `git archive` → build
→ `BUILD-EXIT` workflow transfers unchanged; the `docker save`/`load` fallback is not needed.

### What it does NOT do

**It unbiases the statistic; it does not improve reception.** The weather data has been correct
throughout — the discarded packets were byte-identical. The one place a real gain could have hidden
was `maxmissed` re-inits, since a repeat today both fails to reset `chAlarmCnts` and increments it
via the miss branch. Measured over the S115 window, `chAlarmCnts` reached **{1: 74, 2: 7} — max 2,
against a threshold of 51**. That benefit is not real here; the re-inits are genuine RF-dead
episodes (blocker 2), untouched by this.

### The campaigns are not re-run

The argument *for* re-running is real and is recorded so it is not lost: **a flat result from an
insensitive instrument is not evidence of flatness.** Campaigns B–D swept gain, `-ex`, siting and
offset against a metric dominated by a transmitter property, and Campaign B's own run-to-run
scatter (sd 8.47 at gain 496, sd 4.67 at 372) exceeded the entire real signal. DEC-0134's
"negative results remain valid as don't-re-sweep evidence" is therefore **too strong**: those
results are demoted to *untested*, and `docs/ROADMAP.md` / `BACKLOG.md` are reconciled to say so.

They are still not worth re-running. Total remaining headroom is **~6 pts worst case** — 0.3% real
loss in the capture window, ~2 pts of channels 46–48 RFI (DEC-0133), ~4 pts of RF-dead runs ≥10
(blocker 2) — against DEC-0059's **2.0-pt adoption bar**, and both named mechanisms are already
identified and are **not gain-responsive**. Re-sweeping would re-measure axes we have independent
reason to believe are flat, for a prize that mostly is not on them.

**Instead: re-baseline by observation.** Let the fix run several days and read the honest number —
no apparatus, no pre-registration, no prod disruption. ~99% closes the question; materially lower
is a new signal that a campaign could, for the first time, actually resolve. The real prize is
diagnostic: an RF-dead episode is currently buried in ~27% of background pseudo-loss, and against a
flat ~99% baseline **blocker 2 becomes measurable for the first time**.

### Validation before prod

Provable without deploying — rebuild, run the patched binary standalone with `-v` for 15 min as
S115 did. Pre-registered against that baseline (295 hops / 214 decoded / 81 missed / 89 duplicate
lines): `duplicate packet` **89 → ~9**; `repeat packet` **~80** appears; `packet missed`
**81 → ~1**; decoded **214 → ~294**. Only then does it go near prod, bundled with
`REMEDY_MODE=restart_unit` and the v2.0.14 `main` promotion.

Local gates, this session: ruff clean · **466 passed / 17 skipped** (+9 new, `tests/test_dup_time_gate.py`) ·
mypy clean, **67 files** (+1 — the count is the only proof the new file was checked, S76) · secret
gate exit 0 with a positive control that fired. The patched Go source **compiles** (real cgo build,
2.98 MB binary) and its build check was positive-controlled with a deliberate error. The nine new
tests were **mutation-tested**: five mutations (buggy whole-dict compare, gate removed, `dupwindow`
raised above the minimum loop period, reset dropped, log renamed) each failed the suite, and the
restore is green.

### A consequence to record

`rxCheckPercent` is written into every archive record, so post-fix the archive carries ~99% while
all history shows ~73%, with a step at the deploy timestamp. Not bad data — a metric-definition
change — but it will read as a real event to any later analysis, the dashboard's history views
included. It is documented as a dated discontinuity in `docs/DATA_ERRATA.md` so nobody
re-discovers it as an anomaly.

### Rationale

Two lessons the repo keeps re-learning drove the shape of this. First, DEC-0035/DEC-0071's *a
passing test proves nothing if it is structurally blind*: the first draft of these tests asserted
against a **copy** of the dedup expression rather than the shipped one, which would have stayed
green through any change to the driver — hence `dedup_key()` as a real, imported, mutation-tested
function. Second, *a green exit code is not evidence*: `./scripts/check_secrets.sh | tail` reported
exit 0 while the script itself exited 1 — the documented false-zero, met again in the act of
running the secret gate — and the real block was a false positive on a local named `key`, fixed by
renaming the variable rather than widening the scanner's allow-list.

## DEC-0136 — DEC-0135 deployed and confirmed in production: `missed` 81 → 0, and three reception denominators turn out to measure three different things

**Status:** Accepted (deployment + measurement) · **Date:** 2026-09-03 (S117) ·
**Deploys** DEC-0135 · **confirms** DEC-0134's root cause on live production data ·
**corrects** DEC-0135's pre-registered reading of its own validation counters ·
**corrects** the standing assumption that the monitor's ~73% thresholds go stale at this deploy ·
**arms** the remedy path DEC-0074 documented

### What shipped

`v2.0.15`, built on marvin from `origin/dev`@`2fa80a4`, carrying DEC-0135's Go patch and driver
change. Prod cut over at **07:17:53 EDT**, outage 07:01:44 → 07:17:53 (**16m09s**). Gain unchanged
at 372. `REMEDY_MODE` flipped `none` → `restart_unit` at 07:58:59 in a second, receiver-free step.

### Validation, pre-registered and met

15:00 standalone capture on the built image, same flags as S115 (`-tf US -tr 16 -gain 372 -v -fc 0
-ppm 0`), banner confirming `dupWindow=500`:

| metric | S115 (v2.0.14) | pre-registered | measured (v2.0.15) |
|---|---|---|---|
| `packet missed` | 81 | ~1 | **0** |
| `repeat packet` | 0 | ~80 | **79** |
| `duplicate packet` | 89 | ~9 | **6** |
| accepted packets | 214 | ~294 | **274** |
| hops | 297 | — | 276 |

### Confirmed in production, which DEC-0135 could not do

The prod instrument is the driver's own INFO counters, not `ARCHIVE_STATS` (DEBUG-level, absent at
`debug_rtld = 1`). Per ~60 s period:

| | duplicate frames | repeat frames |
|---|---|---|
| 2026-09-02, full day (n=1398) | 6.28 | line did not exist |
| 2026-09-03 pre-restart (n=421) | 6.23 | — |
| **2026-09-03 post-restart (n=37)** | **0.57** | **5.81** |

**The population is conserved** — 0.57 + 5.81 = 6.38 against 6.23 before. **91% of what the
demodulator was calling a duplicate and silently discarding was a real re-send.** At 5.81 repeats
per 21.33 slots that is **27.2% of transmissions**, against DEC-0134's ~27% prediction, measured
this time on production rather than a capture.

### Three denominators, three different questions

The open question was what `276` counts. Read from the upstream Go source rather than inferred: a
hop is emitted on exactly two paths — an accepted packet (`handleNxtPacket`) and a loopTimer
expiry (the `packet missed` branch) — plus init. So **hops = accepted + missed + init**, which
reconciles both captures exactly (274 + 0 + 2 = 276; 214 + 81 + 2 = 297).

| instrument | denominator | what it answers |
|---|---|---|
| `rxCheckPercent` (standalone) | hops = accepted + missed | of slots the receiver tracked, how many decoded |
| slot arithmetic | wall-clock ÷ 2.8125 s | of transmissions the ISS made, how many we took |
| monitor `WINDOW` | `WU_RF_EXPECTED = 21` | distinct 1-second epochs of publish lines |

None is wrong; they are not interchangeable, and DEC-0135's headline used the first while the
natural reading of "reception" is the second.

### Two corrections to DEC-0135's own numbers

**(a) The 85.6% slot-arithmetic shortfall was cold-start acquisition, not loss.** Measured every
inter-arrival gap across the capture: **273 gaps, median 2.800 s, max 2.900 s, zero gaps above
4 s** — locked hard to the 2.8125 s cadence with no dropouts at all. The log shows `Init channels:
wait max 149 seconds` at 11:01:56 and `TRANSMITTER 4 SEEN` at 11:04:04, i.e. **128 s of
acquisition** before the first accepted packet. The steady-state window is **767.8 s**, not 900.
Expected transmissions = 767.8 / 2.8125 = **273.0**; accepted = **274**. Reception over the
measured window is **~100%**. Dividing the full 900 s by the slot period counts 46 slots during
which the receiver was not yet tracking anything.

**(b) A repeat is counted as a decode.** The patched branch logs `repeat packet` and then **falls
through** to the normal path, emitting a `msg.ID=` line and hopping. So the 274 "decoded" already
include the 79 repeats — **unique payloads are 195**. Reception is unaffected (all 274 are genuine
transmissions), but any future reading of these counters must not treat "decoded" as "distinct
readings".

### The monitor's thresholds do NOT go stale — reversing a standing assumption

`BOOT.md` and ops#256 both carried the claim that the monitor's ~73%-keyed thresholds expire at
this deploy. **Measured, they do not.** Seven clean windows post-restart against eight pre-outage:

- pre-fix: 17, 17, 16, 16, 13, 17, 13, 14 → mean **15.38/21 = 73.2%**
- post-fix: 16, 16, 17, 16, 14, 18, 14 → mean **15.86/21 = 75.5%**

A real +28% publish jump would put the mean near 19.7 and be unmissable across seven windows. It is
absent, and the mechanism is DEC-0024's arriving from a new direction: the metric is
`len(set(epochs))` — **distinct one-second epochs**, already counting freqError hop packets as well
as data packets, so the dedup saturates long before the change shows. **The metric is substantially
insensitive to what was fixed.** `WU_RF_MIN_PCT = 60` and the existing thresholds stay valid.

Only a consumer reading `rxCheckPercent` needs re-keying, and prod computes that in
`_update_summaries()` as delta `chTotMsgs` over a **wall-clock** denominator — never hops — so
readings **above 100%** are expected where the floor()'d denominator lands low.

### Deployment is not self-service — four gaps, all found by doing

1. **No transport.** `/srv/docker/weewx` is not a checkout and the tenant has no `git_branch`, so
   `marvinctl pull` refuses. Every past build context is an unpacked tarball snapshot. This release
   rode a one-off owner-authorized `scp -r` of a `git archive` export (126 tracked files, verified
   byte-for-byte by sha256 on both ends).
2. **No image-tag control.** The tag is a literal in `ExecStart` of a `0644 root:root` unit — no
   `EnvironmentFile`, no parameterization — so the cutover required an owner-run `sed` +
   `daemon-reload` + `start`. An `EnvironmentFile` carrying `IMAGE=` in the tenant dir would make
   every future cutover self-service; deliberately **not** bundled into this session's monitor
   batch, because it hands a tenant control over what root launches and that reading is marvin's
   to record first.
3. **No config write.** `weewx.conf` is tenant-owned but `marvinctl` has no write verb, so the
   mounted-config layer is owner-run too.
4. **No ad-hoc archive read.** `rxCheckPercent` reaches a human only through the monitor's
   scheduled email. Cheapest fix is the monitor also `log()`-ing the summary it already computes.

### Stale campaign residue

Campaign D completed 2026-09-01 01:30:39 ("prod restored to baseline"), but two of its artifacts
outlived it. **`campaign.inhibit`** (born 2026-08-31 17:40) was still present, and
`weewx_monitor.py` checks `campaign_inhibited()` at :705 **before** the `REMEDY_MODE` check at
:712 — so flipping `REMEDY_MODE` to `restart_unit` while that file existed would have been a
**silent no-op**, logging `SKIP remedy` forever. Removed in the same step as the flip. Worse, the
lifecycle documented at `ops/weewx-monitor.service:84` ("the campaign script creates this file for
its duration") **does not exist in any code** — nothing creates or removes it.
**`weewx-rx-experiment.timer`** likewise remains armed, firing every 5 minutes against a finished
campaign; harmless (it has written nothing in 2.5 days) but unfiled residue.

### Verification notes

The build ran through `marvinctl build`, so DEC-0078's `BUILD-EXIT` marker — which belongs to
`ops/nas_build.py` — did not exist on this path. Rather than trust a pipeline exit, the artifact
was proven directly: `exec-ro` running `rtldavis -h` on the new image, at **zero outage**, printing
`-dupwindow int … (default 500)`. Generalizes: when the sanctioned proof does not cover the path
taken, prove the artifact, not the pipeline.

Also unresolved and recorded rather than smoothed over: the monitor never logs its remedy mode at
startup, so the armed state cannot be positively confirmed short of a real fault. `remedy_action()`
exists for exactly DEC-0074's reason and is only called at remedy time. Ordering of this session's
flip is guaranteed by the `&&` chain, not by timestamps — the unit mtime and the process start fall
in the same second.

## DEC-0137 — #317: rxCheckPercent denominates by ISS slots between received packets, not floor(wall-clock period / loop period); >100% becomes structurally impossible, not just clamped

**Status:** Accepted (implementation; merged to `dev`, deploy pending as `v2.0.16`) · **Date:**
2026-09-03 (S120) · **Root-causes** #313, superseding its own clamp (PR #315, tracker-recorded, no
DEC) with a fix at the source · **implements** the design `BOOT.md`'s S120 job list wrote into #317

### The bias the clamp could only mask

DEC-0136 already named the mechanism: `_update_summaries()` computed `max_count = period //
loop_time`, floor-dividing a wall-clock archive period by the per-transmitter loop period
(2.8125 s for this ISS). A 60 s period floors 21.33 to 21; a 59 s period (the archive event's own
~1 s jitter) floors 20.13 to 20 — both below the 21.33 real transmissions/minute, so a fully
received minute reads 101–105% (~103% mean). PR #315 (#313, S119) clamped each record at 100 and
relabeled `dropped` a lower bound — correct reporting, but the over-count was still being computed
every period, just capped after the fact. The 2026-09-03 12:00–18:00 email (routed via ops, #317
comment) measured the scale directly: **197 of 360 records (55%) read over 100%** under the old
denominator, at the top of S35's original "a third to a half" estimate — meaning 59 s periods are
at least as common as 60 s ones.

### The fix

`_update_stats` now records each transmitter's **last accepted-packet arrival time**
(`last_pkt_ts[i]`) alongside the existing counters. `_update_summaries` denominates by
`round((last_pkt_ts[i] - prev_pkt_ts[i]) / loop_time[i])` instead of `period // loop_time[i]` — the
ISS's own clock, not the archive engine's. S115's capture measured that clock at **2.8124 s mean,
1.0 ms sd** across 292 gaps, tight enough that `count[i] <= max_count[i]` holds by construction:
the denominator is now the actual number of slots the ISS could have transmitted in, not an
estimate of it. **Over 100% becomes structurally impossible, not just invisible** — PR #315's clamp
stays in place as a defensive floor (a `NaN`/negative-delta guard, not the everyday case) but should
never fire again outside a counter discontinuity.

Counter resets — child respawn, hot-swap, a stall-triggered restart — clear both timestamps so the
baseline never spans a discontinuity and doesn't manufacture a spurious `max_count`.

### Coverage and gates

`tests/test_slot_count_denominator.py` (new): the four synthetic cases from #317, the counter-reset
guard, and a 500-period randomized invariant sweep asserting `count <= max_count` never breaks.
`test_reception_stats.py` and `test_issue_225_qc_fixes.py` updated to seed the new baseline — both
drive `_update_summaries` directly, bypassing `_update_stats`. Squash-merged PR #319 → `dev`@`e158741`.
Gate: ruff clean · 475 passed / 17 skipped (+6) · mypy clean, 68 files · secret gate clean.

### Deploy is the remaining half of this DEC, not a formality

Per this repo's own deploy-layer lesson (`CONSTANTS.md` — the driver is BAKED into the image, never
mounted), a `dev` merge is a silent no-op in prod. #317 stays **open** until `v2.0.16` actually
ships and is verified live — the 55%-clamped baseline above is the pre-measurement; post-deploy the
expectation is ~0. Remaining, per `ops#257` (no self-service tree transport to marvin — no
`git_branch`, no `.git` in the tenant root, so this routes through the same one-off
owner-authorized transport DEC-0136 used for `v2.0.15`): tree transport (owner) → `marvinctl build`
(self-service) → unit image-tag flip (owner) → confirm the 18:00/00:00 monitor emails on the new
denominator → `docs/DATA_ERRATA.md`'s `DISC-0001` second boundary (a metric-definition step change,
same treatment DEC-0135's ~73%→~99% discontinuity got).

## DEC-0138 — DEC-0137 built and deployed as `v2.0.16`: 31 s cutover, artifact verified directly before touching prod, statistical proof still pending the next monitor cycle

**Status:** Accepted (deployment) · **Date:** 2026-09-03 (S121) · **Deploys** DEC-0137 · **advances**
#317 from "merged" to "running in prod, deploy-verified" · does **not** close #317 — that needs the
metric-level proof this DEC explicitly defers

### Transport and build

Same shape as DEC-0136's v2.0.15 precedent, because `ops#257` (self-service `git_branch`/checkout
on the marvin tenant) is still open: `git archive --format=tar.gz` of `dev`@`73acc3d` locally →
owner-authorized `scp` to `/srv/docker/weewx/` (Class C — no restricted key or forced command covers
file transfer to marvin; sha256 `1ca2e768…` verified identical on both ends) → owner `sudo tar -xzf`
extraction into `/srv/docker/weewx/build-v2.0.16/` (a second, distinct Class C wall: the owner's
`marvin-admin` account has no write access to the `t-weewx`-owned tenant root regardless of the
scp-transfer confirmation already given — two different gates, two different mints, discovered by
hitting a plain `Permission denied` after the guard's own token had already been consumed). `marvinctl
build /srv/docker/weewx/build-v2.0.16 -t weatheredscientist/weewx-rtldavis:v2.0.16` then ran
**self-service**, no further gate — confirming DEC-0135's build-host answer still holds.

### Verified directly, not from the pipeline's exit

Per this repo's own `docs/GOTCHAS.md` §1 discipline (a green result is a claim, not proof) and
DEC-0136's precedent (the `BUILD-EXIT` marker doesn't exist on the `marvinctl build` path):
`marvinctl exec-ro weatheredscientist/weewx-rtldavis:v2.0.16 -- grep -n last_pkt_ts
.../rtldavis.py` — confirmed the slot-count fields and denominator logic are actually baked into the
image before the unit file was touched.

### Cutover

Owner root-edited `/etc/systemd/system/weewx.service`'s `ExecStart` (`v2.0.15` → `v2.0.16` literal —
the ops#257 limb-2 `EnvironmentFile IMAGE=` gap, `BOOT.md` job 4, is still open) and ran
`daemon-reload` + `restart`. Journal: `Stopping…` 20:28:35 EDT → `Started…` 20:29:06 EDT — **31 s**,
a same-host container recreate, nowhere near DEC-0136's 16m09s (which included the marvin host-move
build/transfer wait, not repeated here). Container image sha (`1a9daeb6c7…`) matches the build
exactly; driver banner unchanged (`0.20+ws.5` — confirms no regression on the dupgate/ws.5 patch
lineage); `weewxd` reached `Starting main packet loop` and published its first records within
seconds. No `CRITICAL` in the log since restart; the one `ERROR` (`WOW: HTTP Error 429`) matches a
rate-limit pattern present before this deploy too (07:19:16 and 14:07:53 the same day), not a new
fault.

### What this DEC does not claim

**Deploy-verified is not metric-verified.** This confirms the code is genuinely running in prod with
no startup regression — it does not yet show `rxCheckPercent` behaving differently, because that
needs real archive periods to accumulate and compare against the pre-fix 55%-over-100% baseline
(#317 comment, 12:00–18:00 window). Per `BOOT.md`'s own job-1 sequencing, #317 stays open until the
18:00/00:00 ET monitor email confirms the new denominator, and only then gets `DISC-0001`'s second
boundary in `docs/DATA_ERRATA.md` — the same two-step DEC-0135→DEC-0136 pattern this decision
continues.

## DEC-0139 — DEC-0138 confirmed by the metric: the first fully-post-cutover monitor window reads 0 records over 100%, down from 197/360 (55%); #317 closed

**Status:** Accepted (measurement) · **Date:** 2026-09-04 (S122) · **confirms** DEC-0137/DEC-0138 on
production data · **closes** #317 · **completes** the DEC-0135→0136→0137→0138→0139 verification
chain for the rxCheckPercent fixes

### What was checked

`weewx_monitor.py`'s 6-hourly `RECEPTION SUMMARY (rxCheckPercent)` email log
(`/srv/docker/weewx/logs/weewx_monitor.log`, read via `marvinctl grep`/`tail`), across the three
windows spanning the `v2.0.16` cutover (2026-09-03 20:29:06 EDT):

| Window (ET) | Relative to cutover | Records over 100% (clamped) |
|---|---|---|
| 2026-09-03 12:00–18:00 | fully pre-fix | **197 of 360 (55%)** — matches `BOOT.md`'s S121 figure exactly |
| 2026-09-03 18:00–00:00 | spans the cutover | 86 of 358 — already dropping, window is a mix |
| 2026-09-04 00:00–06:00 | fully post-fix | **0 of 360 (0%)** — no "Records reading over 100%" line at all |

The 00:00–06:00 body shows every hour at exactly 100% reception, mean reception 100%, `Packets
dropped (est, lower bound): 4` against 7,680 transmitted (est.) — a real, small, physically
plausible loss, not a divisor artifact. This is the first monitor window entirely after the
20:29:06 EDT cutover, so it is the cleanest possible read: no mixed pre/post records to average
across.

### Why this settles it, not just suggests it

`round((last − prev) / loop_time)` (DEC-0137) makes `count[i] <= max_count[i]` hold **by
construction** — the fix isn't statistical, it's structural, so one clean window is sufficient
confirmation, not a sample requiring a longer run. The 197→86→0 progression across the three
windows is also the expected shape if the fix is real: a step at the deploy instant, not a gradual
drift that could be confused with normal RF variance.

### Actions taken

- `docs/DATA_ERRATA.md`'s `DISC-0001` gets a second boundary (2026-09-03 20:29:06 EDT / `v2.0.16`)
  documenting this as a metric-definition step, same treatment as DEC-0135's ~73%→~99% step —
  historical `rxCheckPercent` values are not corrected, only the boundary is recorded.
- **#317 closed** with this measurement as the closing comment.
- `BOOT.md` job 3 (Docker Hub promotion, `main` tag) and job 5 (campaign-residue retirement) remain
  open — this DEC closes the metric question only, not the release-promotion or cleanup jobs still
  on the S122 list.

## DEC-0140 — `campaign_analyze.py`'s `rx > 100` backstop stays exactly as it is — not raised, not removed (#314 closed as overtaken by #317)

**Status:** Accepted (decision, no code change) · **Date:** 2026-09-04 (S123) · **closes** #314 ·
**depends on** DEC-0137 (the slot-count denominator) and DEC-0139 (its production confirmation)

### Context

#314 was filed at 2026-09-03 12:41 ET, split out of #313. At that moment prod ran `v2.0.15`:
DEC-0135's repeat-packet fix had pushed the numerator to ~100% against the driver's old floored
denominator (`period // 2.8125` → 20 or 21 slots for 21.33 real transmissions/min), so a fully
received minute read 101–105%, and `ops/campaign_analyze.py`'s `partition()` excluded it as
"nonphysical". The issue's own text said any readout over data after 07:17:53 ET was low by
construction — true when written.

Eight hours later, at 20:29:06 ET, #317's fix (`v2.0.16`, DEC-0137/0138) replaced that denominator
with `round((last_pkt_ts − prev_pkt_ts) / loop_time)` per transmitter (`rtldavis.py:1684-1691`).

### What that changes

The new denominator scales with *real elapsed time between received packets*, which has two
consequences the issue could not have anticipated:

1. `count <= max_count` holds by construction, so `rx <= 100` on every good minute — confirmed on
   the first fully-post-cutover window, 0/360 over (DEC-0139).
2. The DEC-0067 absorption artifact — a record stamped `interval=1` that absorbed two minutes and
   read 200% — cannot recur either: both `count` and `max_count` grow with the span, so such a
   record reads ~100.

So across the three driver regimes:

| Data span | Good minutes | The `rx > 100` rule |
|---|---|---|
| Pre-v2.0.15 — every campaign A–D row | ~73%, never >100 | Correct: fires only on the genuine 2026-07-29 03:10 absorption record |
| v2.0.15, 09-03 07:17:53 → 20:29:06 ET (~13 h) | 101–105% | Over-excludes — the **only** affected span; no campaign ran in it |
| Post-v2.0.16 | ≤100 by construction | Dormant: cannot fire on good minutes or on absorption records |

### Options weighed (on Fable, owner's call)

- **A — docstring only.** Record the three-regime analysis in `partition()`'s module docstring;
  close #314. No logic, no test change. **Chosen.**
- **B — raise the threshold to 150 and clamp survivors at 100.** The Sonnet-tier first pass
  recommended this. It is future-proofing against a denominator regression nothing predicts, the
  clamp half is a no-op today (nothing reads >100), and it rewrites two passing tests.
- **C — drop the magnitude rule.** Removes a dormant rule and its tests (churn) and would re-admit
  the 2026-07-29 record into any Campaign A re-read unless `gap_adjacent()` independently catches
  it — likely, but not proven, and not worth proving for a tool whose campaigns are not re-run
  (DEC-0135).

### Why the record matters

The first-pass recommendation was wrong for a reason worth keeping: it evaluated the fix options
without first checking whether the premise still held. The escalation to Fable was requested by
the owner *before* implementation, and the re-read is what found that #317 had already moved the
ceiling. "Moot once #317 ships" was in `BOOT.md`'s own job list; it was not acted on until read
against the driver source. Lands with PR #328; docstring text in `ops/campaign_analyze.py`.


## DEC-0141 — InfluxDB leaves Foundation for marvin as a stopped-server raw tree copy into a weewx-owned `weewx-influxdb.service`; consumers change one URL each

**Status:** Accepted (design; runbook + unit written, nothing executed) · **Date:** 2026-09-04
(S124) · **implements** ops#260 step 3 under OPS-DEC-0188 · **depends on** MARVIN-DEC-0110/0111
(tenant manifest shape), DEC-0100 (the `eh_rollup` Task is dashboard's, inside our container),
DEC-0008 (`docker kill`, never `stop`, on the NAS), DEC-0119 (`ops/backfill_influx.py` fixes) ·
**runbook** `docs/INFLUXDB-MIGRATION.md` · **unit** `ops/weewx-influxdb.service`

### Context

The owner's direction of 2026-09-03 (OPS-DEC-0188) narrows Foundation (the DS918+) to backup duty:
every weather workload moves to marvin, and a Foundation outage must not touch a weather service.
ops#260 inventoried Foundation and sequenced the moves — HLF, then the dashboard's tunnel/proxy, then
**InfluxDB last** ("most stateful; weewx executes as compose owner, marvin hosts, consumers repoint
`INFLUX_URL` once; split into its own ops issue when weewx picks it up"). HLF cut over 2026-09-04
12:26 ET and EHWD ~19:35 ET; ops then posted the owner's ask for weewx's plan and schedule. This
DEC is weewx picking it up.

Measured 2026-09-04 ~21:30 ET, not recalled: Foundation runs `influxdb:2.7` (engine **v2.7.12**,
up since 06-19) from weewx's NAS compose, bind mounts `/volume1/docker/influxdb/{data,config}`,
8086 published on the host; **16.4 MB across 64 shards** (`/metrics`, unauthenticated) — `weewx`
16.1 MB, `eh_rollup` 0.2 MB. All three consumers already run on marvin and reach it by Foundation's
LAN IP: weewx's `influx.py` (`server_url` in `weewx.conf` **and** `weewx.conf.rx-baseline`),
eh-proxy (`secrets/proxy.env`), dashboard's hourly `event-detect` (`secrets/event-detect.env`). HLF
has no runtime Influx use. Marvin's weewx tenant manifest is `units = weewx*.service weewx*.timer`,
`containers = *weewx*`, `paths = /srv/docker/weewx`, uid:gid **996:986**.

Two measurement traps met on the way, both recorded in the runbook: `nasctl ls` of the data dir
returns an **empty listing** because the dir is `0700 uid 1000` and the read-only key is neither — a
permission false-zero (GOTCHAS §1), not an empty store; and the compose file's own comment says
InfluxDB has "NO host port mapping" while `inspect` shows `8086 → 0.0.0.0:8086` — the comment is
stale, the port is what the marvin-side consumers have been using since DEC-0118.

### Decision

1. **Raw copy of `data/` + `config/`, not `influx backup`/`restore`.** Same engine version both
   sides, so the bolt/sqlite metadata and TSM/WAL trees carry the org, both buckets, **every
   token**, the `eh-daily-rollup` Task and the CLI operator config byte-for-byte. That is the
   like-for-like move ops#260's hygiene rule asks for: each consumer changes exactly one thing (the
   URL), nothing is re-minted, nothing is re-created, and a regression can only be the host.
   `restore --full` reaches the same end through a second mechanism with its own semantics to
   verify — no benefit at this size.
2. **The cutover copy is taken from a STOPPED server; a live snapshot is used only for the
   dark-parallel test.** COMPUTE-NODE.md §3's "live pre-rsync then delta" exists to bound the
   outage on a large store; at 16 MB the outage is the owner's gesture time. The pre-copy's real
   value is proving the unit, the uid mapping and the bolt store *before* anything is at stake —
   so stage 1 does exactly that from a live tarball (torn bolt = influxd refuses to start = the
   test working), stopped, and wiped again before stage 2 lays down the real tree.
3. **Name and placement: container and unit `weewx-influxdb`, paths under
   `/srv/docker/weewx/influxdb/`, `weather.slice`.** Both names fall inside the existing weewx
   manifest globs, so `t-weewx` gets start/stop/restart/logs/inspect/journal through `marvinctl`
   with **no manifest change and no new grant**; the store stays weewx-owned as ops#260 arbitrated;
   dashboard's `eh_rollup` bucket and Task live inside it unchanged (DEC-0100). Its own tenant was
   considered (it is "everyone's store") and rejected: it would add a fifth manifest, a fifth key,
   a fifth slice and an arbitration round for a 16 MB service whose only writer is weewx.
4. **`influxdb:2.7.12` pinned, `--pull=never`.** Dashboard's Flux Task was verified against this
   engine's boundary semantics (their `influx/README.md` §1 refuses to install on a changed
   engine); a floating `:2.7` could bump it silently at the first pull on a new host. The owner pulls
   once at install; a missing tag fails loudly (the eh-proxy shape, MARVIN-DEC-0111).
5. **`--user 996:986` (`t-weewx`), copied tree chowned to it.** Foundation's tree is uid 1000
   only because the official image gosu-drops to `influxdb` when started as root; on marvin uid 1000
   is a human account. Started non-root the image skips init/gosu and runs influxd directly —
   upstream-supported, and the only defensible ownership on a multi-tenant box. This is the one
   deliberate divergence from like-for-like, and it is a host-mapping change, not a database
   behaviour change.
6. **No `DOCKER_INFLUXDB_INIT_*` in the unit.** The bolt store is initialised, so they are ignored
   — and they are the admin password and operator token; a unit never carries a secret
   (ACCESS-AUDIT-S7 A6).
7. **`-p 8086:8086`, like-for-like.** eh-proxy is on the default bridge and reaches the host's LAN
   IP; loopback would not be reachable from it. Tightening the bind is a post-move change.
8. **Foundation's instance is stopped with `docker kill -s TERM` (clean WAL flush without
   `docker stop`'s hang, DEC-0008), then `docker update --restart=no`, and RETAINED** — container,
   image, trees — until ops#260 step 4 retires Container Manager after the drill. Explicit
   `--restart=no` because a NAS reboot must not be able to bring a stale second store back on the
   LAN, whatever `unless-stopped`'s treatment of a killed container turns out to be.
9. **The archive-write gap is backfilled from SQLite**, the source of truth, with the DEC-0119-fixed
   `ops/backfill_influx.py` — the copy on marvin is the 2026-06-19 pre-fix version and must be
   transported first. Loop-packet posts lost in the window are lost by design.
10. **Nothing rides along.** Bind tightening, a memory cap, retention, dropping `lease_dir`, the
    consistent-dump timer — each lands before or after as its own change, never inside the cutover
    (ops#260 hygiene; TENANT-MIGRATION-LESSONS §2).

### Consequences

- **Order of operations is load-bearing** (runbook §4): pause the event-detect timer → kill Foundation
  → copy → start marvin → repoint weewx (both conf files, then `restart weewx.service`, ~31 s) →
  repoint dashboard's two files → resume the timer → backfill → confirm Foundation's 8086 refuses.
  The window avoids 01:00–01:30 ET (the Task) and 03:10–03:40 ET (dumps + restic).
- **First backup the weather history has ever had.** Foundation's store was inside no backup
  (Hyper Backup never set up, ops#209). On marvin it sits in restic's nightly `/srv` set; a
  `weewx-influxdb-backup` pre-dump timer (`influx backup`, the `weewx-db-dump` slot) follows as
  stage 3 — a file-level copy of a live TSM/bolt tree is not a backup.
- **`influx.py`'s NAS-LEASE courtesy yield (DEC-0111) becomes moot**, not broken: after the move
  weewx has zero NAS I/O to yield. `lease_dir` stays set (a harmless no-op against the empty dir,
  MARVIN-DEC-0063); `BACKLOG.md`'s cross-host lease wiring item closes as overtaken once the move
  ships; a config-only cleanup may drop the key later.
- **`weewx.conf.rx-baseline` must be edited alongside `weewx.conf`** or the next campaign's
  `restore_baseline` silently points the writer back at a dead host — CONSTANTS.md's DEC-0080 shape.
- **Docs that move with it** (stage 3): `CONSTANTS.md` Infra/deploy-layer rows that still say the NAS
  hosts InfluxDB, `docs/ARCHITECTURE.md`, `docs/INTERFACES.md` §2's "over the Docker `weather-net`
  network" wording; ops `NAS-RUNTIME.md` and `CONSTANTS.md` §5; dashboard `MARVIN-MIGRATION.md`.
- **Rollback** needs no reverse copy: repoint back and `docker start influxdb` on Foundation; the
  `weewx` bucket is regenerable from SQLite, `eh_rollup` from dashboard's Task backfill procedure.
- **What does not change:** the data contract (`docs/INTERFACES.md` §2), every token, the org, the
  buckets, the Task, the engine version, the write cadence, the dashboard's queries.


## DEC-0142 — DEC-0141 executed the same night: InfluxDB serves from marvin since 2026-09-04 22:35:02 ET; Foundation hosts no weather workload; a 29-record gap is the one open item

**Status:** Accepted (executed, verified live) · **Date:** 2026-09-04 (S124) · **executes** DEC-0141
· **closes** the weewx half of ops#270 stage 2 · **leaves open** step 9 (backfill) and stage 3 ·
**as-run record** `docs/INFLUXDB-MIGRATION.md` §8


### Context

DEC-0141 was written and merged (PR #334) at ~21:38 ET with "daytime" as the proposed cutover
window. The owner, via the ops session, asked whether daytime was load-bearing. It was not — a
default assumption, not a requirement — and the runbook's real preconditions (marvin's stage 0,
the dark-parallel test, dashboard's confirmations) could all be met within the hour. The owner said
go at ~21:50 ET; the move ran 22:08–22:43 ET with the owner attending in the weewx and ops chats.

### What was decided during execution (each a deviation from the written plan, recorded so the
runbook reads true)

1. **Copy route: `docker cp <container>:<path> -` streamed into tar files on the marvin-data share**,
   not `sudo tar` on the NAS. `nas-admin` has no non-interactive sudo, and the store's data dir is
   `0700 uid 1000`; the docker daemon reads it as root and `docker cp` works on a stopped container,
   which is exactly what the final copy needs. One Class C mint per NAS step (two in all).
2. **The two copies were kept, the delta was not.** Snapshot for stage 1 (live, torn-bolt risk
   accepted — it started clean), final copy from the stopped server for stage 2; the dark copy was
   wiped before the final one landed. Equality test = the two user buckets' shard counts and bytes,
   not the raw 64-shard total: the system buckets `_monitoring`/`_tasks` lose their expired empty
   shards on first start (16 → 6 and 3), which is the retention enforcer working, not data loss.
3. **Stage 0 landed before stage 1 with one side effect owned by marvin (MARVIN-DEC-0121/0122):**
   `install-tenant-units.sh weewx` also installed `weewx.service`'s committed `:marvin-live` re-pin
   (ops#257 limb 2). Marvin tagged `v2.0.16` → `:marvin-live` the same turn, so weewx's step-7
   restart started from that alias — same bytes, banner `0.20+ws.5` confirmed live. ops#257 limb
   2's "tag" step is therefore done, by marvin's hand rather than weewx's `marvinctl tag`.
4. **`weewx.conf.rx-baseline` lives at the tenant root, not under `weewx-data/`.** The runbook had
   the wrong path; the owner's four-file `sed` errored on it and exited 2, which made the
   `&&`-chained "new address" grep skip — the zeros the owner then saw were the *old*-address grep
   and were correct. Verified by redacted read that `weewx.conf` had flipped; the `.rx-baseline`
   edit was re-issued as its own line. Lesson: never `&&` a verification grep after a multi-file
   `sed`; and CONSTANTS.md now carries both paths.
5. **influxd exits 2 on SIGTERM** — measured on both hosts. `SuccessExitStatus=2` added to the unit
   (stage 3 re-install by marvin); Foundation's `Exited (2)` was a clean stop, not a crash.
6. **Step 9 (backfill) deferred to S125.** 29 archive records (22:14–22:42 ET) are in SQLite and
   not in the `weewx` bucket. Running the DEC-0119-fixed tool needs the write token in a root shell
   on marvin; doing that at 22:45 with a token paste buys nothing that tomorrow does not.

### Verified (timestamps ET)

- 22:35:02 `weewx-influxdb.service` active + enabled in `/weather.slice`; `/health` pass v2.7.12;
  `weewx` 16 shards / 16.87 MB, `eh_rollup` 16 shards / 212,744 B (= Foundation's last state
  including the 22:00 event-detect write); no `lvl=warn|error`.
- 22:40:43 `user.influx INFO Data will be uploaded to http://<MARVIN_IP>:8086`; 22:43:16 `Influx:
  Published record 2026-09-04 22:43:00` — first write to the marvin store; publishing every minute
  since.
- 22:44 Foundation `:8086` refuses; `influxdb` container stopped, `--restart=no`, trees intact —
  the rollback artifact until ops#260 step 4.
- Dashboard's step 8 (eh-proxy restart, timer re-enable, `verify_archive_fresh.py`) is their report
  on ops#270; weewx's own end-to-end probe through the public proxy is in `docs/INFLUXDB-MIGRATION.md` §8.

### Consequences

- **Foundation hosts no weather workload.** OPS-DEC-0188's weather half is true in fact from
  22:43 ET; the drill (ops#260) can be scheduled once ops#270 stage 3 closes.
- **Two Class C NAS gestures and three owner-hands marvin gestures** was the whole cost — the
  16 MB estimate was right about the outage shape (gesture time), wrong by 9× on bytes (152 MB tar:
  bolt/sqlite/WAL are not in `storage_shard_disk_size`).
- **Open, S125:** backfill 22:14–22:42; `SuccessExitStatus=2` re-install; `weewx-influxdb-backup`
  pre-dump timer; delete the two final tars from the share; ops/dashboard doc rows; weewx's drill
  section; `BACKLOG.md` NAS-LEASE item closes as moot.


## DEC-0143 — Closeout skeleton gets a step 0: `BOOT.md`/`CHANGELOG.md`/DEC entries ride the merge or promotion PR itself, never a deferred post-merge pass (OPS-DEC-0195)

**Status:** Accepted (process, no code) · **Date:** 2026-09-05 (S125) · **adopts** OPS-DEC-0195
(eaglehunt-ops `CLOSEOUT-TEMPLATE.md`) · **closes** weewx's half of ops#218 (HLF answers
separately) · **amends** DEC-0052's closeout skeleton (`CLAUDE.md`) · **generalizes** the pattern
DEC-0138→DEC-0139 already used once

### Context

ops#218 opened on an EHWD incident (their S261): a session shipped and merged a PR, kept running to
do legitimate post-merge work (deploy, live verification), and — auto-archived on the PR merge
event, or close to it — dropped out of a peer session's `ListAgents`/session-start visibility before
its own repo's closeout ritual (`BOOT.md` pointer rewrite, `CHANGELOG.md` line, DEC row) ever ran. A
second EHWD session had to notice the stale pointer, ask before touching shared docs itself, and wait
for a manual repair. ops filed it, dashboard and HLF (S297) hit the same shape independently, and
ops#218 asks each affected repo to adopt the fix or decline with a reason.

weewx checked its own history rather than taking the pattern on trust: **S120 and S122 are the same
shape**, just non-fatal so far. S120 merged PR #319 (DEC-0137, the `rxCheckPercent` denominator fix)
and left `#317` open pending deploy rather than writing the closeout inline; S122 promoted `v2.0.16`
to prod (DEC-0138) the same way. Both were repaired only because S121 and S123 happened to run next
and caught the debt via the existing "debt hook" — nothing in the ritual itself prevented the gap
from opening. Three independent repos hitting the identical shape is a pattern, not a coincidence.

### Decision

Add step 0 to the closeout skeleton (`CLAUDE.md`, before DEC-0052's step 1, cited there as
"OPS-DEC-0195, ops#218 — adopted S125"): when a session's own work **is** a merge or a prod
promotion, the `BOOT.md` pointer, the `CHANGELOG.md` line, and the DEC row ride that same PR or land
before the merge — never queued for a closeout pass that runs after. Nothing in the 8-step skeleton's
*content* changes; what changes is *sequencing* relative to the merge/promotion event, because that
event is exactly the trigger an auto-archive race fires on.

Folded into the same step, because it's the same underlying discipline (don't let a foregone
conclusion wait on an external clock to be written down): a session that has already verified its own
work does not idle-wait for a live recheck window (a 6-hourly monitor email, a ping, a scheduled
re-check) to reconfirm before closing. It writes the pending re-verify into `BOOT.md`'s job list as a
named next-session action and closes clean — the shape DEC-0138 (deploy-verified, S121) → DEC-0139
(metric-confirmed against the next live window, S122) already used once for the `v2.0.16` cutover,
now generalized as the default rather than a one-off judgment call.

### Why adopt rather than decline

- The failure mode is real here, not just imported: S120/S122 are direct instances, only masked by
  luck of session ordering (S121/S123 ran before the gap could bite in the form ops#218 describes —
  a peer session or the owner discovering a stale pointer with no session left to fix it).
- The fix is sequencing discipline, not new mechanism — no tooling, no new file, no schema change to
  `BOOT.md`/`CHANGELOG.md`/`DECISIONS.md`. Cost is near zero; it asks a session to write three things
  it already writes, just not after walking away from the PR that made them true.
- It composes with existing rules rather than conflicting: DEC-0052's skeleton, the branch-per-change
  rule (never commit directly to `dev`), and the "pause for approval before push" rule are all
  unaffected — step 0 governs *when within the session* steps 2–4 happen, not *whether* a human
  approves the commit/push.

### What does not change

The rest of the closeout skeleton (steps 1–8), `docs/CONVENTIONS.md`'s green-gate commands, the
branch/PR requirement, and the pause-for-approval rule are all untouched. This is scoped to sessions
whose own work includes a merge or a prod promotion — a pure research/investigation session with
nothing merging is unaffected.


## DEC-0144 — The secret gate gains a general private-IP/subnet detector, proven necessary twice in one evening

**Status:** Accepted (executed) · **Date:** 2026-09-05 (S125) · **follows** DEC-0127, same failure
class · **hardens** the mechanism DEC-0012/DEC-0039 established for credentials, extended to LAN
identifiers · **files** the comment-body gap as a separate cross-repo issue, not fixed here

### Trigger

ops#275 (ops S39, 2026-09-05) found a private LAN subnet literal in two 2026-08-15 commits —
`5e7e759` adds it to `BOOT.md`, `0419d54` removes it — the exact exposure class DEC-0127 (S112)
already rewrote this repo's full history to remove once, for a different value. The owner's
question, verbatim: *how does this keep happening — I can't keep going to GitHub support asking
them to clean up messes I create through bad LLM management.* That question is answered honestly
below, not deflected.

### What actually happened, rewrite half

Rewritten again tonight: fresh `git clone --mirror`, `git filter-repo --replace-text` (the two
literals → placeholder tokens), verified clean, force-pushed `refs/heads/*`/`refs/tags/*` — owner-run
by hand from agent-prepared one-liners, per DEC-0127's own precedent (the classifier will not run
history-mutation commands for an agent, and DEC-0127 recorded the owner holding the pen on every
irreversible step as *correct*, not a workaround). Branch protection deleted and restored to its
exact prior config on both `main`/`dev`. Verified independently, not on report: a fresh mirror clone
from GitHub post-push showed 0 hits across `refs/heads`/`refs/tags`; `refs/pull/*` (GitHub-managed,
not writable by a normal push) still pins pre-rewrite objects starting at PR #298 — the same platform
residual DEC-0127 already named and accepted (SHA-addressable until a Support-side purge). Scope,
measured directly: **221 commits** get new SHAs (everything from `5e7e759` forward, S84 through
S125) — every SHA cited in this repo's own docs/cross-repo messages for three weeks stops resolving,
content unchanged. PR #338 (open at the time, unrelated content) was merged first deliberately, to
keep the rewrite from being one more moving part on top of an in-flight PR.

### Root cause, the part that answers the owner's question

`scripts/check_secrets.sh` had exactly two detectors before tonight: assignment-shaped credentials
(`KEY = value`, DEC-0012/DEC-0039) and a finite, gitignored list of exact known identifiers
(`.identifiers`). A LAN IP or subnet written as bare prose — a routing note, a diagnostic comment —
is **neither shape**: it never sits after a `=`/`:`, and a subnet nobody had enumerated in advance
(or the same subnet spelled with a wildcard trailing octet) was never going to be on a finite list
written before the fact. **Proven blind, not assumed**: a throwaway file containing a real private IP
in ordinary prose passed the gate clean (exit 0) before this fix — the same doctrine this file's own
header insists on ("a green exit code is not evidence") applied to the gate's own coverage, not just
its logic.

**Made concrete within this very session, not hypothetical**: while investigating ops#275 and
reporting weewx's InfluxDB drill results, this session posted marvin's raw LAN IP into a GitHub
comment on ops#270 — caught by a peer (ops) session reading the comment, not by any mechanism on
this end. `gh issue comment` is not a git operation; no git-triggered gate, however well the pattern
set was tuned, could ever have reached it. Two independent instances of the identical root cause,
roughly ninety minutes apart, in one session. That is the honest answer: the gate that exists was
never built to catch this class of value, and the discipline that was supposed to substitute for a
mechanical gate (remembering to use `<NAS_IP>`/`<MARVIN_IP>` placeholders) failed within the hour of
being restated as a memory note — because a note is advisory, and advisory is exactly what already
failed twice before tonight.

### Fix — hole class 7

A new pattern-based detector in `check_secrets.sh`, matching the same "general shape, not a finite
list" approach `_assign` already takes for credentials: any RFC1918-range (`10/8`, `172.16/12`,
`192.168/16`) IPv4 literal or wildcard-octet subnet, as bare prose. Deliberately a *separate* check
from `.identifiers` rather than folded into it — `.identifiers` stays the right home for exact known
values; this rule exists precisely because a new or wildcarded value is not one. No allow-list rule
was needed for the existing placeholder tokens (`<NAS_IP>`, `<MARVIN_IP>`, …) — they contain no
digits, so they cannot accidentally match an IP-shaped pattern.

Checked for false positives before shipping, not assumed clean: `git grep` over the full tracked tree
for both the four-octet and wildcard-octet forms found zero existing hits (the placeholder discipline
already held everywhere it mattered). The one real risk found and verified handled —
`rtldavis.py:220`'s `"10.0.0" < "3"` version-string comparison (a three-dotted-number, not an IP) —
does not trip the rule, because the pattern requires all four octets; checked directly against that
exact line, not inferred. `scripts/test_check_secrets.sh` gained 4 new BAD payloads (full IPs
mid-sentence, the exact wildcard-subnet shape that caused tonight's incident, one payload per RFC1918
range) and 5 new GOOD payloads (the version string, both placeholder tokens, a public IP, loopback) —
63/63 passed, tracked tree clean (131 files).

Caught its own author immediately: this DEC's first draft of the rule's explanatory comments used
real-shaped example IPs in prose, which the new rule correctly flagged in `check_secrets.sh` itself.
Fixed by describing the shape in words instead, per this file's own S40 precedent for the `_apppw`
rule ("writing the example would make this comment a finding").

### What this does NOT fix

The `gh issue`/`gh pr` comment-and-body path has no git hook to reach it — `check_secrets.sh` only
ever runs on `git commit` (pre-commit) and CI's scan of the tracked tree. Closing that gap needs a
different mechanism (a PreToolUse-style hook scanning `gh` command bodies before they post, mirroring
this repo's existing `docker-guard.sh`/`secret-read-guard.sh` pattern) — and that mechanism would be
machine-wide tooling, not a file inside this repo, so it is not something a single repo session should
install unilaterally. Filed as its own cross-repo issue for whoever owns that layer, rather than
patched here as a workaround.

### Also found and fixed while doing this work, recorded for completeness

- **PR #338 (this session's DEC-0143 adoption) targeted `main` instead of `dev`** —
  `gh pr create`'s default base branch, not overridden; this repo's convention is dev-first,
  confirmed by #335/#336 both correctly targeting `dev`. Repaired via PR #339 (dev brought to parity
  with main — the two branches were otherwise content-identical, so the fix was the exact missing
  diff, not a rebase or a revert).
- **This DEC's own first draft split DEC-0142's body in the process of inserting DEC-0143** — an
  `old_string` match landed mid-entry instead of at the true end of DEC-0142's body. Caught by
  re-reading the file rather than trusting the edit tool's success report, and repaired in the same
  session before either doc left this branch. Recorded here rather than silently fixed, because it is
  the same underlying lesson as the rest of this entry: verify against the actual state, not the
  action taken.

### Public communication

`SECURITY.md` gains a second dated re-clone notice (same doctrine as the first: name the action and
the class of exposure, not the specific value) plus a line noting the gate is now hardened against
this class going forward.

## DEC-0145 — GitHub Releases backfilled for v2.0.12–v2.0.16; the version-tag step joins the promotion convention

**Status:** Accepted (executed) · **Date:** 2026-09-06 (S126) · **closes** #331 · **extends**
`docs/CONVENTIONS.md`'s Git workflow section and CLAUDE.md's closeout skeleton step 0

### Trigger

#331 (weewx S123, 2026-09-04): five prod promotions (v2.0.12 through v2.0.16) had shipped to prod
and Docker Hub over five weeks with no `vX.Y.Z` git tag and no GitHub release — the second published
channel this repo describes itself by ("Docker Hub + GitHub releases") had been silently dead since
`v2.0.11` (2026-07-28). Root cause: nothing in the promotion convention or the closeout skeleton
named the step, so no session was ever prompted to run it.

### Backfill

Five annotated tags created and pushed, each anchored on the actual commit that built the
corresponding image — verified, not taken from the historical record, because both DEC-0127 (S112)
and DEC-0144 (S125) rewrote this repo's history since some of those images were built, changing every
commit hash from that point forward. A fresh `git fetch --force --tags origin` first, after finding
this session's own local clone still carried pre-rewrite tag objects (`prod-baseline-20260904`
resolved locally to a commit no longer reachable from `origin/main` at all) — the remote's tags were
already correct; only the local cache was stale.

| Tag | Commit | Anchor |
|---|---|---|
| `v2.0.12` | `80329b3` | `main`, PR #151 (`prod-baseline-20260810`) |
| `v2.0.13` | `0265621` | `main`, PR #161 (`prod-baseline-20260811`) |
| `v2.0.14` | `18264d8` | `dev`, PR #275 (S101 close) |
| `v2.0.15` | `ea17ea8` | `dev`, PR #308 (S116 close) |
| `v2.0.16` | `4adb07c` | `main`, PR #324 (`prod-baseline-20260904`) |

v2.0.14 and v2.0.15 never got their own `main` promotion — both were folded into the single
267-commit v2.0.16 promotion (PR #324) — so those two tags anchor on the `dev` commit the image was
actually built from, matching CONSTANTS.md's own release-mechanics record rather than inventing a
`main` anchor that never existed.

`gh release create` for each, titled and noted from this repo's own already-public CHANGELOG/
CHANGELOG-ARCHIVE content — no new infra detail introduced. **Explicit owner instruction going in:
the release text must carry zero identifiable infrastructure or location detail**, not just no
secrets — so the five bodies were written to describe software behavior only (metric fixes, gain
adoption, packet-decode changes) and deliberately omit the `Foundation`/`marvin` host codenames that
already appear elsewhere in this repo's public docs, out of caution rather than because those
codenames are themselves sensitive.

### Convention change

`docs/CONVENTIONS.md`'s Git workflow section: "Promotion = merge + deploy + tag" now spells out that
a version-bumping promotion needs **both** tags — `prod-baseline-YYYYMMDD` (the promotion anchor) and
`vX.Y.Z` + a GitHub release (the public release) — not done until both exist. CLAUDE.md's closeout
skeleton step 0 (DEC-0143/OPS-DEC-0195) gets the same addition: the tag and release ride the
promotion PR, same as the `BOOT.md`/`CHANGELOG.md`/DEC-row discipline it already states.

### Declined for now

#331's step 3 asked whether a release workflow should exist (joining `dockerhub-description.yml`,
which already runs on every `main` push) or whether releases stay owner/session-triggered like
`:latest`'s own move (DEC-0078's precedent). **Declined — stays manual**, same as `:latest`: the
convention-doc fix (above) is what was missing, not automation; a promotion is already a deliberate,
low-frequency, human-attended event (weeks apart), so a workflow would add CI surface for a step that
this DEC's own convention change already makes hard to forget. Revisit if a promotion is ever missed
again after this fix — that would be evidence the doc alone isn't enough.
## DEC-0146 — Foundation's DSM `rx_experiment.sh` tasks fired for 13 days past campaign close and never touched anything

**Status:** Accepted (investigation, no code) · **Date:** 2026-09-06 (S126) · **closes** ops#278 ·
**corroborates and closes out** BACKLOG.md's S104 finding · **eliminates a candidate cause for**
the 2026-08-25 21:40 restart mystery, without solving it

### Trigger

ops#278 (owner's DSM Task Scheduler read, 2026-09-05 10:50 AM ET): Foundation still ran two ENABLED
user-defined DSM tasks every 10 minutes — `guard` and `tick`, both invoking
`/volume1/docker/weewx-rtldavis/rx_experiment.sh` — even though the weewx container on Foundation
was decommissioned 2026-09-02 and marvin runs the same driver as `weewx-rx-experiment.timer`. This
is not a new observation: `BACKLOG.md` already flagged the identical shape at S104 (2026-08-25),
three days after campaign B closed, and recorded it as "no arm is being swapped and no data is at
risk" from reading `rx_experiment.state` = `BASELINE` — but nobody had disabled the DSM tasks in the
eleven days between that entry and this one, and by the time this session looked, the owner had
already disabled them (2026-09-05 11:20 ET) and Foundation's entire `/volume1/docker/weewx-rtldavis/`
directory had been deleted as part of ops#260 step 4's NFS-export retirement (MARVIN-DEC-0134). The
historical log/state files ops's own comment thread quoted mtimes and partial content for no longer
exist to re-read directly.

### What was actually traced

Rather than re-assert the S104 observation or take "no arm is being swapped" on faith a second time,
this session read `ops/rx_experiment.sh`'s own gating logic end to end:

- `current_arm()` (`rx_experiment.sh:382`) is a pure read of `$STATE`'s first `|`-delimited field.
  Foundation's copy last wrote that file 2026-08-23 (per ops's own mtime read) — campaign B's actual
  `BASELINE` self-termination — and it never changed again.
- `due_arm()` (`:418`) walks `$SCHEDULE`, a hardcoded block baked into the script at deploy time, and
  returns the latest row at-or-before "now", or `BASELINE`/nothing once every row has passed.
  Foundation's copy of the script carries a file mtime of 2026-08-14 (ops's own stat read) — **before**
  DEC-0096 (S88, 2026-08-18) introduced the "empty `SCHEDULE=` between campaigns" stand-down
  convention. So Foundation's frozen copy still carries whatever schedule was live for campaign B's
  actual pilot, ending at the 2026-08-23 `BASELINE` row — the same row `current_arm()` already reads.
  Past that date, `due_arm()` has nothing later to return.
- `tick()` (`:720`) only reaches `write_arm()`/`restart_container()` (the two functions that touch
  `weewx.conf` or the container) when `want != have` **and** `want` is a real, distinct arm string —
  neither condition was ever met: `want` and `have` were both pinned to `BASELINE` (or, if the
  schedule were somehow already empty, `want` would read `NONE`, hitting the earlier, equally inert
  `[ "$want" = "NONE" ]` branch instead). Either way, the config-writing path was structurally
  unreachable for the entire 09-02→09-05 window.
- `guard()` (`:773`) exits immediately and silently once `current_arm()` reads `BASELINE` (`:787`) —
  it never reaches its own reception-pause/abort logic either.

### Explaining the log churn without the files

Ops's read found Foundation's `rx_experiment.log` mtime as recent as 2026-09-04 06:30 — apparently in
tension with "every path is a silent no-op." It is not: `acquire_lock()` (`:323`) logs
`"LOCK: breaking stale lock ..."` whenever it finds a lock directory older than
`LOCK_STALE_SECS` with no live holder, independent of what `guard`/`tick` do afterward. This is
exactly the signature `BACKLOG.md`'s S104 entry already recorded verbatim ("churning `LOCK: breaking
stale lock` and `another instance holds the lock`") for the same script running the same way, eleven
days earlier. The log traffic is lock-contention noise, not campaign or config activity — consistent
across both this session's code trace and the independent S104 read, four weeks apart.

### Positive control

Rather than rest solely on a code-reading argument with no way to re-inspect the deleted historical
files, this session checked the one artifact that a real config write would have changed: marvin's
live `[Rtldavis] cmd` line, read via `marvinctl --tenant weewx conf ... Rtldavis` (the redacting
reader — a bare `grep` on `weewx.conf` is blocked by `secret-read-guard.sh`, DEC-0047, since the same
file carries credentials elsewhere). It still reads `-gain 372`, matching `CONSTANTS.md`'s recorded
value with no drift. `marvinctl --tenant weewx cat .../rx_experiment.state` reads
`BASELINE|1788240639|2026-09-01 01:30:39` — campaign D's own self-termination timestamp, confirming
marvin's copy is the current, correctly-advancing state, independent of Foundation's frozen one.

### What this does NOT resolve

`BACKLOG.md` had listed the DSM scheduler as "the leading hypothesis" for an unexplained
2026-08-25 21:40 EDT prod restart, on the reasoning that it was "the one thing left on the box still
holding a mandate to touch this container." This DEC's tracing removes that mandate entirely — the
scheduler could not reach `restart_container()` at any point after campaign B's close, which
includes 08-25. That **eliminates** the hypothesis rather than confirming it: the restart's cause is
now more open than before, with no remaining candidate on `BACKLOG.md`'s own elimination list.

### Documentation

`docs/CAMPAIGN-B-RUNBOOK.md` gets a retirement banner: Foundation no longer exists, its DSM apparatus
is gone, and the runbook is kept as historical record of the actual swap night, not a template for
future use. `BACKLOG.md`'s S104 entry is marked resolved in place (text preserved, per STANDARD rule
1 — move text, never delete or rewrite history) and its neighboring "2026-08-25 21:40 restart" entry
is corrected to drop the now-eliminated DSM hypothesis rather than silently continuing to suggest it.

## DEC-0147 — weewx's container runs as `t-weewx` via `--user` on the unit, not a baked `USER` (ops#274 item 5)

**Status:** Accepted (executed 2026-09-06 13:12:05 EDT, verified same session) · **Date:** 2026-09-06 (S126) ·
**answers** ops#274 item 5 · **departs from** HLF's baked-`USER` pattern
(`hyperlocal-forecast#470`, MARVIN-DEC-0138) for a stated reason · **relies on** MARVIN-DEC-0106 ·
**interacts with** MARVIN-DEC-0139 (ACL mask) · **upholds** DEC-0008 · **applies** OPS-DEC-0192
(no peer-relayed authorization)

### Trigger

ops#274 item 5: "run tenant containers as their own uid, not root." HLF shipped theirs
(`hyperlocal-forecast#470`, MARVIN-DEC-0138) with a numeric `USER` baked into their Dockerfile plus a
one-time chown of their bind mounts. ops asked weewx's status; measured, not assumed: `marvinctl
--tenant weewx inspect weewx-rtldavis-v2` shows `"User": ""` and the tracked Dockerfile carries no
`USER` directive at all — the container has been running as root the entire time it has lived on
marvin. The owner green-lit the move in this repo's own chat. A marvin-relayed "owner said go" for the
same change reached this session first and was **explicitly not acted on** — a peer relay is not
owner authorization for a live change on this repo's single receiver, the same doctrine OPS-DEC-0192
recorded: a gesture given in another window is invisible here, and this session waited for the
owner's word in its own chat before doing anything.

### Decision 1 — run-time `--user`, not a baked Dockerfile `USER`

`weewx.service`'s `docker run` line gains `--user 996:986` (`t-weewx`'s uid:gid on marvin) and
`-e HOME=/tmp`. The Dockerfile itself is untouched — no `USER` directive, no `chown` step added to
the image build.

**Rationale:** this image is **public** — `weatheredscientist/weewx-rtldavis` on Docker Hub, pulled
and run by people who are not this repo's owner, on their own hosts with their own bind mounts. A
uid baked into the image only works if every downstream user's `weewx-data`/`logs` bind mounts happen
to already be writable by that exact numeric uid; for anyone upgrading an existing install, a baked
uid would silently turn writable files into unwritable ones on the next pull, with no way for the
image itself to fix a host-side directory it doesn't own. That is the same shape of hazard the
monitor's `REMEDY_MODE` default already treats as unacceptable — *changing an existing install's
behavior silently is its own defect*, not a `main`/`dev`-flag-visible one. HLF's baked pattern is the
right call for their own private image with a known, controlled set of hosts; it is the wrong call
for a published extension with an unknown install base. Run-time `--user` gets the same non-root
outcome without asking every downstream host to already match a number this repo picks.

`HOME=/tmp` exists because uid 996 has no `/etc/passwd` entry inside the container, so any code path
that calls `expanduser("~")` (Python's `os.path.expanduser`, or a library doing the equivalent) falls
back to reading `$HOME` and, failing that, historically resolves to the current user's home directory
lookup failing — inside a minimal container image that can mean falling through to the image's own
root-owned tree, which is read-only for uid 996. Setting `HOME=/tmp` gives any such lookup a writable,
uid-agnostic target instead.

### Decision 2 — USB device access needs nothing new

MARVIN-DEC-0106 (S23, ops#253) already installed a udev rule for weewx's exec-ro spectrum-capture
work: `SUBSYSTEM=="usb", ATTR{idVendor}=="0bda", ATTR{idProduct}=="2838", GROUP="t-weewx",
MODE="0660"` — matched by vendor:product rather than bus number, because the bus number is not
stable on this board (MARVIN-DEC-0064).

Measured from inside the currently-running (root) container: `/dev/bus/usb/007/003` — the RTL-SDR
dongle — is `crw-rw---- 0:986`; every other node under `/dev/bus/usb/` is `crw-rw---- 0:0`, untouched
by the rule because they don't match vendor:product 0bda:2838. `docker run --user 996:986` makes gid
986 (`t-weewx`) the container's **primary** group, so the existing group-rw bit on the dongle's device
node grants access with no `--group-add` flag needed. `rtl_biast` (the bias-tee control used to toggle
the LNA) opens the same libusb handle and needs nothing separate. The container's `--device
/dev/bus/usb` mount (the whole bus, not a single node — the bus number itself is unstable) stays
exactly as it is; only the one node the dongle presents as actually opens for uid 996, same as it did
for root.

### Decision 3 — file permissions, measured from inside the running container

Uid mapping between container and host is identity on this setup (no user-namespace remapping): files
the current root container created show as host uid:gid `0:0`; the mounted `weewx.sdb` — created
before the container existed — already shows as `996:986`. Walked every writable path the driver
touches:

- **`archive/weewx.sdb`** — mode `r-x------`, no owner write bit at all, plus a POSIX ACL mask left by
  MARVIN-DEC-0139's `t-hlf` read grant (`setfacl -m u:t-hlf:r--`). Root could write it only because
  root ignores DAC checks entirely; uid 996 could not. **Fix: `chmod u+w`** — deliberately **not**
  `chmod 600`. On a file carrying a POSIX ACL, `chmod`'s group-permission bits set the ACL **mask**,
  not the traditional group bits; `600` would set that mask to `---`, which silently caps every ACL
  entry — including `t-hlf`'s read grant — back to no access, undoing MARVIN-DEC-0139 as a side effect
  of an unrelated permission fix. `u+w` touches only the owner bit and leaves the mask (and `t-hlf`'s
  grant) untouched.
- **`logs/weewx.log`** — root-owned `0644`. `[Logging]`'s `TimedRotatingFileHandler` opens this file
  in place for append; owner-only write with a different owner would fail on the first log line.
  **Fix: `chown 996:986`.**
- **`current.json` / `loop-data.txt`** — root-owned, but `loop_json_writer.py` (lines 244–246) never
  opens them for in-place append: it writes to a temp file with `open(tmp, 'w')` and calls
  `os.replace(tmp, dest)`, which only needs the **directory** to be writable, not the destination file.
  The directory is already `996`-owned `rwx`. **No action** — these self-heal on the first write.
- **`public_html`** — mode `0555`, but every `[StdReport]` report entry is `enable = false`, so nothing
  ever writes there. **No action.**
- **`weewx.conf`** — `0600 996:986` already. **No action.**
- **Rotated logs** (`weewx.log.YYYY-MM-DD`) — root-owned, but log rotation only renames/unlinks at the
  directory level; a rotated file is never opened again for writing. **No action.**

Pre-staged via `marvinctl --tenant weewx exec` running as root-in-container, against weewx's own bind
mounts, while the root container was still running and serving prod. Flagged to marvin as within the
tenant's own envelope (own tree, own container, no cross-tenant touch). Safe to apply against a live
container because permission changes don't retroactively affect file descriptors already open, and
root's own writes ignore the modes being changed anyway.

### Decision 4 — cutover keeps SIGKILL; one hazard is specific to this transition

DEC-0008 measured that a graceful SIGTERM shutdown left the RTL-SDR dongle in a bad state and adopted
`docker kill` (SIGKILL, via the unit's `ExecStop`) instead — considered and rejected on the record
again here rather than assumed to still hold, because "a cleaner shutdown" is exactly the kind of
plausible-sounding change a root→non-root cutover invites revisiting.

The one hazard genuinely new to *this* transition: if the SIGKILL lands mid-transaction, the
(still-root, pre-cutover) `weewxd` process can leave a root-owned hot `weewx.sdb-journal` behind. The
next `weewxd` — now uid 996 — cannot open a hot journal it doesn't have write access to
(`sqlite3PagerSharedLock` returns `SQLITE_CANTOPEN` when a journal exists but can't be opened
read-write), so the archive database would fail to open on the very first start under the new user.
Probability is roughly transaction-duration-in-ms / 60 s — small, but non-zero and specific to the one
restart that crosses the uid boundary; every restart afterward has no root-owned journal to strand.

**Mitigation:** cut over as three separate steps — `marvinctl stop`, `ls archive/` (confirm no
`weewx.sdb-journal` present), `marvinctl start` — rather than a single `restart`, with a marvin `chown`
gesture on the journal only if one is actually found sitting there. After the switch, every journal
created is already `996`-owned, so this is a one-time hazard, not a standing one.

### Verification plan (results in a follow-up entry, not here)

Nothing in this DEC was executed against prod; it records the design only. The follow-up entry is
expected to confirm: the container's runtime `id` reports uid 996; the startup log carries the
bias-tee-off line, the driver banner `0.20+ws.5`, and `Initializing weewxd`; no `PermissionError`
anywhere in the startup log; `current.json`/`loop-data.txt` flip to `996:986` ownership on their first
write; `weewx.sdb`'s mtime advances past the cutover; the monitor's `RECEPTION:` lines resume on
schedule. Expected outage: one container recreate, ~16–31 s, per the `v2.0.15`/`v2.0.16` precedent
(DEC-0136/DEC-0138). **Rollback** is a unit-flag revert (marvin gesture: drop `--user`/`-e HOME`,
`daemon-reload`, `marvinctl restart`) — the root image starts fine again after the pre-staged
permission fixes, since root ignores file modes regardless of who last changed them. This is **not** a
retag: the image bytes never changed, only the unit's invocation of them, so rollback carries none of
the image-rollback machinery in `CONSTANTS.md`'s Release/rollback table.

### Execution and verification (same session)

- **Cutover:** `marvinctl stop weewx.service` issued and completed 13:11:55 EDT (unit went `failed
  (Result: exit-code)` — expected, `docker kill` exits the `docker run` non-zero). Archive dir
  checked between stop and start: no `weewx.sdb-journal` present — clean kill, the hot-journal
  contingency above did not fire. `marvinctl start weewx.service` 13:12:05 EDT → active. Container
  recreate: 10 s.
- **Unit edit:** `--user 996:986` + `-e HOME=/tmp` added to `ExecStart`, `daemon-reload` done —
  marvin's gesture, recorded as MARVIN-DEC-0140. Verified from weewx's side before cutover:
  `marvinctl cat` of the unit showed the flags with everything else byte-identical to the pre-edit
  capture; `marvinctl unit` showed no "changed on disk" warning.
- **uid verification:** `marvinctl exec … id` → `uid=996 gid=986 groups=986` (name lookups fail
  cosmetically — no passwd entry, by design). `Config.User` = `996:986`. Container stdout showed the
  entrypoint's bias-tee-off line and `rtl_biast` finding the RTL2838 (device opened as 996).
- **`weewx.log` at 13:12:06:** every service init, driver banner `0.20+ws.5`, startup process
  `/usr/local/bin/rtldavis -gain 372 …`, `Using binding 'wx_binding' to database 'weewx.sdb'`,
  `Daily summaries up to date`, `Starting main packet loop.` — no `PermissionError`.
- **fd-level USB verification:** `/proc` inside the container showed PID 1 `weewxd`, PID 15
  `rtldavis` holding fd 7 → `/dev/bus/usb/007/003` (the dongle) — USB access as uid 996 confirmed at
  the file-descriptor level (MARVIN-DEC-0106's `root:t-weewx 0660` udev rule, primary gid 986).
- **Monitor continuity:** `weewx_monitor.log` kept reading the now-996-owned log; `WINDOW: 0/21` at
  13:13:18 and 13:14:18 (the expected acquisition gap), lines resumed 13:14:48.
- **RF acquisition:** ~175 s (DEC-0136 measured 128 s on 09-03; same order, inherent to any restart,
  not caused by this change) — first `Wunderground-RF: Published record` at 13:15:03.
- **loop-JSON self-heal:** `current.json` (mtime 13:14) and `loop-data.txt` (mtime 13:15) flipped
  from `root:root` to `t-weewx:t-weewx` on their first write — the tmp+`os.replace` self-heal
  predicted above; no chown was needed.
- **First archive record:** `Influx: Published record 2026-09-06 13:15:00 EDT` logged at 13:15:17;
  `weewx.sdb` mtime 13:15, no journal left behind.
- **Errors:** lines matching `ERROR|CRITICAL|Traceback|Permission` in `weewx.log` since 13:12: 0.

**Data gap:** as seen by consumers, 13:11:55 → 13:15:00 ≈ 3 min 5 s, of which ~10 s is the container
recreate and the rest is the driver's cold-start RF acquisition — the same shape every restart has.

**Rollback:** not needed — the cutover succeeded on the first attempt; the unit-flag-revert path
above was never invoked.

---

## DEC-0148 — `ops/campaign_analyze.py` ported to marvin (ops#250): closes the DEC-0128/DEC-0134 method gap, and finds `exec-ro`'s mount path is host-side, not the live container's

**Status:** Accepted (executed, verified against live data) · **Date:** 2026-09-07 (S127) ·
**closes** ops#250 · **closes the method gap** DEC-0125/DEC-0128 both flagged ("hand-assembled
transport... port it before a third") · **does not touch** `ops/soak_check.sh` (same root cause,
ops#250's related-surface note, sequenced as a separate follow-up)

### The port

`fetch()` was the only NAS-hardwired part of the tool — the analysis core (`gap_adjacent`,
`partition`, `parse_blocks`, `attempt_starts`, `summarize`, `report`) is pure and untouched, exactly
as DEC-0125/DEC-0128 already proved by importing it unmodified against a hand-assembled transport.
Two `marvinctl --tenant weewx` calls replace the old raw-ssh round trip: `cat` for the apparatus log
(tier 1, floor-allowed, no gesture) and `exec-ro <image> -- /opt/weewx-venv/bin/python3 -` for the
archive rows, with the sqlite query piped on **stdin**, never `-c` argv — DEC-0124 already found
`-c` rejects any string with quotes or parentheses even at zero literal whitespace, so stdin (live
since ops#235's `-i` fix) is the only path that can carry real Python. The image tag is resolved at
run time from `marvinctl inspect weewx-rtldavis-v2`'s `Config.Image` rather than hardcoded, so it
doesn't go stale at the next release. `DEFAULT_LOG` moved to marvin's project root
(`/srv/docker/weewx/logs/rx_experiment.log`); the `NAS_PORT`/`NAS_USER`/`NAS_HOST` env-var
requirement is gone entirely — `marvinctl` carries its own auth and host, so running this tool no
longer needs `~/.claude/nas.env`.

### New finding: `exec-ro` mounts the tenant root at its own HOST path, not the live container's

Not documented anywhere before this session. `exec-ro` is a fresh one-off `docker run` from the bare
image (tier 2, "own resources"), not an attach to the already-running `weewx-rtldavis-v2` — so it
does **not** carry that container's per-file bind list (`/opt/weewx-data`, `/var/log/weewx`, etc.).
Verified live: `exec-ro ... -- mount` shows `/dev/mapper/vg0-srv on /srv/docker/weewx type ext4
(ro,relatime)` — the whole tenant root, read-only, at its real **host** path. So the archive DB
inside `exec-ro` is `/srv/docker/weewx/weewx-data/archive/weewx.sdb`, not the live container's
in-container `/opt/weewx-data/archive/weewx.sdb` — confirmed present and readable
(`-rwxr-----+ 996 986`) at the host path, and confirmed *absent* at the in-container one (`ls` there
returns the image's own baked example tree, not the live data — no `archive/` directory exists in
it at all). `campaign_analyze.py`'s `ARCHIVE_DB` constant now names the host path; `VENV_PY`
(`/opt/weewx-venv/bin/python3`) is unaffected because the venv is image-baked, not a live bind.
DEC-0125/DEC-0128's own two prior pulls must have used this same host path already — the DECISIONS
entries elided the literal string ("`file:.../weewx.sdb?mode=ro`"), so it was never actually written
down before now.

### A second file broke silently: `ops/freeze_baseline.py`'s borrowed constants

`ops/freeze_baseline.py` (companion to `stall_baseline.py`, DEC-0083's freeze-rate baseline) imports
`campaign_analyze.DOCKER`/`CONTAINER`/`ARCHIVE_DB`/`VENV_PY` to build its *own* raw-NAS-ssh
`docker exec` script — a different, unported transport that still runs **inside** the live
container, where `/opt/weewx-data/archive/weewx.sdb` is correct and `/srv/docker/weewx/...` would be
wrong. Repointing `campaign_analyze.ARCHIVE_DB` to the `exec-ro` host path (and removing `DOCKER`
entirely, since `exec-ro` needs no docker-binary path) would have silently fed the wrong DB path into
`freeze_baseline.py`'s own remote script — caught by mypy's `Module has no attribute "DOCKER"` on the
green gate, not by inspection. Fix: `freeze_baseline.py` gets its own local copies of all four
constants (identical values to what `campaign_analyze.py` used to export), decoupling the two
files. **`freeze_baseline.py` itself is unchanged in behavior and still NAS-hardwired** — same
unported status as `soak_check.sh`, now for the same reason (its transport talks to the live
container directly; `campaign_analyze.py`'s no longer does).

### Verification

Ran the ported tool live against marvin (`--campaign B --since <epoch spanning Campaign C+D>`) and
compared arm-by-arm against the historical record rather than trusting "it ran": **exact match** to
DEC-0125's Campaign C figures (arm A 72.82%/n=368/sd=8.13, arm B 73.98%/n=350/sd=8.35) and DEC-0128's
Campaign D pilot figures (P496 74.65, P449 73.79, P402 74.98, P372 74.97, P328 73.29, P207 68.17) —
matched to the decimal, not just "same ballpark." The tool correctly printed its own pooled-attempt
warning (two campaigns' swap events both fall inside the wide `--since` chosen for this check).
Green gate: ruff clean, mypy clean (0 errors after the `freeze_baseline.py` fix, previously 1),
pytest 475 passed / 17 skipped (unchanged — none of the 14 `test_campaign_analyze.py` tests touch
`fetch()`, all pass unmodified).

### What this does NOT do

Does not port `ops/soak_check.sh` (same NAS-ssh root cause, explicitly deferred — ops's own
related-surface note left the sequencing to weewx, and that script's shape is a dozen live health
checks with remote awk-based log windowing, not two clean read calls; a separate, larger port).
Does not port `ops/freeze_baseline.py` (out of ops#250's scope; decoupled only enough to stop this
session's change from silently breaking it).

## DEC-0149 — ops#257 limb 1 (marvin tenant-root git conversion): adopt the CoffeeRadar swap shape over a diff-and-categorize pass

**Status:** Accepted (design, no code yet) · **Date:** 2026-09-07 (S128) · **decides** the open
question in ops#257's Phase A/B exchange with marvin S29 · **supersedes** weewx's own originally
proposed diff-and-categorize plan (never itself logged as a DEC) · **depends on** marvin
`MARVIN-DEC-0144` (`git_branch=dev` set, deploy key added) · limb 2/3 already closed (`MARVIN-DEC-0109`/S119)

### The decision

marvin S29 researched how HLF, dashboard, and CoffeeRadar's onboardings each reconciled a tenant
root into a real git checkout, at weewx's request after weewx floated a Phase A/B (file-by-file
diff-and-categorize) plan. HLF and dashboard were both fresh clones into empty trees — no
precedent value for weewx's case, a 4-month working directory of a continuously-running receiver.
CoffeeRadar is the one comparable mess (a tar-packaging corruption, not organic accretion), and its
fix was **not** a diff-and-categorize pass: fresh clone made elsewhere, the entire stale tree
renamed aside intact (kept, not deleted), the fresh clone dropped into its place, then only the
known-live untracked paths manually restored.

Owner's call: adopt that shape for weewx's own conversion. Reasoning — a full diff-and-categorize
pass requires pre-judging every file in an unknown junk drawer before anything is safe to touch, on
a tree backing a live receiver; the swap needs no such judgment up front, deletes nothing, and
leaves the renamed-aside tree available to consult if something's later found missing. The known
landmines this repo has already documented (`loop_json_writer.py`/`ogoxeUploader.py` decoys in
`weewx-data/bin/user/`, the `sortedcontainers` whole-directory mount with no repo copy,
`weewx.conf`/`weewx.conf.rx-baseline`, `archive/weewx.sdb`, `logs/`) have to be correctly restored
post-swap regardless of which strategy was picked — this decision is about the *mechanism*, not
about skipping that list.

### Scratch-location question, resolved as a side effect

Marvin's access-model correction (same exchange) offered two shapes for where the fresh clone gets
made: (a) a scratch subdir inside weewx's own tenant tree (`/srv/docker/weewx/.git-recon/`, same
shape as the existing `build-vX.Y.Z/` dirs, deleted when done, zero marvin gestures), or (b) a
one-off root chown of a separate path. The swap shape needs no separation from the live tree beyond
what a rename-aside already provides, so (a) is sufficient — no marvin root gesture required for
this step. `t-weewx` already owns `/srv/docker/weewx` 0750 end to end.

### Verification obligation carried forward, not yet satisfied

Marvin's research also surfaced that CoffeeRadar's `marvinctl pull` was **never actually confirmed
working end-to-end** (wrong `origin` remote for a period, no later re-run recorded) — only
dashboard's `pull` is a proven-working precedent. Adopting the swap shape does not itself prove
`pull` works afterward; a live `marvinctl --tenant weewx pull` test (expect "Already up to date" or
a real fast-forward) is a required step of Phase A/B, not an optional nicety, the same way
dashboard's onboarding got one.

### Execution safety, flagged by marvin's review before anything ran

marvin reviewed this plan on ops#257 and caught a hazard neither post had stated: `weewx.service`
runs continuously throughout, unlike HLF/dashboard's onboardings (no live service yet at their
clone time). The container's existing per-file bind mounts are established by dentry at
container-start, so they'd keep resolving transiently even through a mid-run parent rename — but
the **host** side loses the ability to reach `/srv/docker/weewx/...` by that path for the swap's
duration, and anything else touching the path during the window (restic's nightly backup list, a
`marvinctl` read, the monitor daemon) would see it move out from under them. **`weewx.service` must
be stopped for the swap window** (rename → clone → restore → verify `git status` clean), same
discipline as any other live cutover in this repo — not optional, and not previously stated in
either the owner's decision or this DEC's first draft.

### What this does NOT do

Does not execute the swap. No code or prod-tree change happened this session — this closes the
strategy question so Phase A/B can be built against an agreed shape, per the repo's
discuss-design-before-coding rule and `CONSTANTS.md`'s "prod is sacred" doctrine. The actual
conversion (stop `weewx.service`, build the fresh clone in `.git-recon/`, rename the live tree
aside, swap, restore the named landmine paths, restart, confirm `pull` live) is future work,
sequenced in `BOOT.md`'s job list, not this DEC.

## DEC-0150 — ops#257 limb 1: DEC-0149's swap executed and verified; the mechanism turned out to be sftp, not ssh

**Status:** Accepted (executed, verified) · **Date:** 2026-09-07 (S129) · **executes** DEC-0149
· **closes** ops#257 (limb 1 was the last open piece; limbs 2/3 already closed) · **unblocks**
ops#272's weewx row · **incidentally closes** `BOOT.md` job 6 (cgroup placement)

### What ran, and how — the mechanism DEC-0149 assumed didn't exist

DEC-0149 assumed the swap would run as a shell script over `ssh marvin-weewx`. It doesn't: that
alias's forced command (`marvinctl-remote`) dispatches only to `sftp-server`, `rsync --server`, or
its fixed verb list — there is no `bash`/shell verb and no `git clone` verb. Confirmed by trying
`ssh marvin-weewx 'bash -s' < script` and getting `unknown verb 'bash'` back, then confirmed
against marvin's own `marvinctl-remote` source (relayed by the live marvin session): `pull` is
hardcoded to `git -C $repo pull --ff-only`, nothing else, and the deploy key (`MARVIN-DEC-0144`) is
wired only into that one code path.

**What actually worked:** the SFTP protocol itself is not verb-parsed — once the forced command
hands off to `sftp-server`, the full SFTP op set is available (`mkdir`, `rename`, `rmdir`, `get`,
`put`), scoped by `t-weewx`'s own filesystem permissions, no shell involved. The entire swap ran as
one `sftp -b batchfile marvin-weewx` batch: `mkdir live-aside-20260907`, then one `rename` per
existing top-level entry (158 of them, enumerated from a live `ls -a1`, not guessed) into that
directory, then one `rename` per fresh-clone entry (43, same method) promoting `.git-recon/`'s
contents to the top level, then `rmdir .git-recon`. This transport is plain-shape SFTP over a
`marvin-<tenant>` alias — OPS-DEC-0193's advisory-allow — so the swap itself needed **no Class C
mint**. (Two incidental commands *did* trigger Class C during prep: a mis-parsed local-redirect
`sftp | tail > file` the push-nas-guard couldn't prove was local-only, and one earlier failed `ssh
… bash` attempt before the mechanism above was known — both owner-confirmed in chat, one-shot
tokens minted, per SOP. No guard was bypassed or routed around.)

### The landmine list grew by one, and by one category

DEC-0149 named `weewx.conf`, `weewx.conf.rx-baseline`, `archive/weewx.sdb`, `logs/`, the
`loop_json_writer.py`/`ogoxeUploader.py` decoys, and `sortedcontainers/`. Verifying live state
directly (`docker inspect`'s mount list, `.gitignore`, `git ls-tree`) before touching anything
found two things the plan hadn't:

1. **`weewx-data/` is not git-tracked at all** (`git ls-tree` on `dev` has zero `weewx-data/`
   entries; `.gitignore` confirms `weewx-data/` and `archive/` are excluded). So `weewx.conf`,
   `archive/weewx.sdb`, and the decoy files aren't independent landmines to restore piecemeal —
   they're all just contents of one untracked directory. The swap restored `weewx-data/` wholesale
   from the aside copy, which subsumes all of DEC-0149's individually-named paths inside it. Two
   more untracked live files at the tenant root — `monitor.env`, `proxy.env` — got the same
   wholesale-restore treatment; DEC-0149 didn't name them, but they're the same kind of live secret
   config `weewx.conf.rx-baseline` already was, sitting right next to it, and there was no reason to
   treat them differently.
2. **`weewx_monitor.py` is git-tracked, sits at the exact path the swap occupies, and its live SHA
   did not match `dev`'s tip** (`147f3eff…` live vs `285743d4…` on `dev`). Checked every other
   root-level tracked file the same way — `loop_json_writer.py` and `influx.py` are byte-identical
   to `dev` (CONSTANTS.md already documents scp-deploy for those, so no surprise); driver files
   (`rtldavis.py`, `pressure_service.py`, `dewpoint_service.py`, `owm.py`, `windy.py`, `wcloud.py`,
   `entrypoint.sh`, `docker-compose.yml`, `Dockerfile`, root `.gitignore`) differ too, but
   CONSTANTS.md's deploy-layers table already establishes these are baked into the image at build
   time — the host copy has never been what runs, so landing on `dev`'s tip is the desired outcome
   of self-service builds going forward, not a risk. `weewx_monitor.py` is the one exception: it
   runs as a host-level daemon (`weewx-monitor.service`) directly off the on-disk file, with its own
   separate owner-run deploy history (CONSTANTS.md's deploy-layers row) — letting the swap silently
   hand it `dev`'s tip would have been an undiscussed prod deploy disguised as a tree conversion.
   marvin's session agreed with this read before execution. Handled by renaming the fresh clone's
   copy aside as `weewx_monitor.py.dev-tip-not-deployed` (kept, not discarded — it documents exactly
   what's queued) and restoring the live copy as `weewx_monitor.py`.

### A now-visible, not newly-created, piece of drift

`weewx_monitor.py` now shows as a git-tracked file whose on-disk content differs from `HEAD` — this
is real and will persist until someone deliberately reconciles it (checks out `dev`'s tip and
restarts `weewx-monitor.service` to pick it up, once that's a decision someone actually makes, not
a byproduct of this swap). This is not new drift the swap introduced — CONSTANTS.md's deploy-layers
table already documented that this file deploys separately from any merge, meaning a
merged-but-undeployed gap has always been possible here; there was simply no git checkout before
now to make it visible as a diff. Treat it as the first case of a general fact: for any host file
that is both git-tracked and used directly (unlike the baked driver files), `git status` on this
checkout is now the honest, previously-unavailable answer to "does the deployed version match
`dev`?" — a capability this repo didn't have before this session.

### Execution facts

Outage: `weewx.service` stopped 14:15:36 EDT, restarted 14:24:48 EDT — **~9 minutes**, not the
"well under a minute" estimate given before starting. The swap operations themselves were fast; the
gap is verification and script-building time spent with the service already down rather than
staged fully in advance. `weewx_monitor.py`'s own staleness alarm fired correctly at the 5-minute
mark during this window — expected behavior, not a new incident, and it cleared once the log
resumed.

`marvinctl --tenant weewx pull` returned "Already up to date" — but the **first** run of it used
`https://github.com/…` (anonymous, unauthenticated — works only because this repo is public), not
the SSH deploy-key path DEC-0149's obligation was actually about, because the local clone that got
rsynced up was never repointed off its default HTTPS origin before transport. Fixed post-hoc:
fetched `.git/config` via `sftp get`, edited `origin`'s URL to
`git@github.com:WeatheredScientist/weewx-rtldavis.git` locally, `sftp put` back — no shell edit
needed, same mkdir/rename/get/put toolkit covers file edits, not just moves. Re-ran `pull`:
`From github.com:WeatheredScientist/weewx-rtldavis` — confirms the SSH/deploy-key path this
whole obligation was meant to prove.

**Container's cgroup placement corrected as a side effect** (`BOOT.md` job 6 /
`MARVIN-DEC-0141`): the restart re-ran `docker run` fresh from the unit file, which already carried
`--cgroup-parent=weather.slice` since marvin's S29 edit — the pre-swap container just predated that
edit. Confirmed in the post-restart `docker run` invocation string. No separate action needed;
folding it into this restart (rather than a second one later) was the plan already.

`weewx-data/archive/weewx.sdb` verified intact post-swap (43MB, correct mtime). `current.json` and
`loop-data.txt` confirmed writing fresh timestamps within a minute of restart. `weewx.log` resumed
normal startup sequence, main packet loop running, no error lines.

### What this does NOT do

Does not reconcile `weewx_monitor.py`'s drift — that stays a deliberate, separate action. Does not
update `docs/CONVENTIONS.md`'s release-mechanics section or `CONSTANTS.md`'s deploy-layers table —
same session, tracked as this session's own remaining closeout work, not deferred past it. Does not
touch ops#272's other tenants' rows (already closed by HLF/coffeeradar/dashboard/marvin).

## DEC-0151 — post-hardware-install incident: DEC-0150's landmine list missed `influxdb/`; `weewx-monitor`'s PID-existence guard failed on PID reuse across reboot

**Status:** Accepted (executed, verified) · **Date:** 2026-09-07 (S130) · **follows** DEC-0150 ·
**fixes** a gap DEC-0150's landmine list didn't name · **amends** `weewx_monitor.py`'s PID guard

### What happened

Owner-scheduled hardware installs on marvin required a graceful `weewx.service` stop at 17:09 EDT.
A bind mount follows the inode, not the path, so `weewx-influxdb.service` — still running — kept
writing to DEC-0150's already-moved `influxdb/` directory the whole time, which is why nobody
noticed at the 14:24:48 swap that DEC-0150's landmine list never named `influxdb/` at all (it isn't
git-tracked, so the SHA-diff sweep that caught `weewx_monitor.py`'s drift had no reason to look at
it). The first post-install boot of `weewx-influxdb.service` (19:28:27 EDT) started against a bind
source that no longer existed at that path; dockerd auto-created empty `root:root` placeholders,
and `influxd` (running as uid 996) couldn't create its own data directories inside them — a crash
loop, stopped by a peer session at 20:09:20 EDT to end the noise. Found and root-caused by the
marvin-side session (Fable, "marvin S31"), not this repo — full mechanism, timestamps and
ownership bits are that session's own account; this entry covers only weewx's side of the
recovery, verified independently rather than taken on the peer's report alone (`docs/GOTCHAS.md`
§1/§2).

Separately, `weewx-monitor.service` was found crash-looping (`activating (auto-restart)`, exiting
clean every ~15–30s) since its own post-reboot start at 19:51. Root cause: `weewx_monitor.py`'s PID
guard (`os.path.exists(f'/proc/{old}')`) only checks that *some* process holds the PID recorded in
the last run's pidfile — not that it's a prior monitor instance. Across the reboot, the number
happened to land on `weewx.service`'s own `docker run` process (PID 1822), so every restart
attempt saw a live-but-foreign PID and exited immediately, believing another monitor was already
running. Effect: no uploader alerting or RF-reception watchdog since 19:51.

### What weewx did, in order (self-service throughout, no Class C needed)

1. **Verified marvin's restore independently** before touching anything — `marvinctl --tenant
   weewx stat`/`ls` on `/srv/docker/weewx/influxdb/{data,config}` confirmed `t-weewx:t-weewx`
   ownership and the real store contents (`engine/`, `backup/`, `influxd.bolt`, `influxd.sqlite`)
   in place, independent of the peer session's own report.
2. **Started `weewx-influxdb.service`** (`marvinctl --tenant weewx start`) — clean boot, all 42
   shards loaded, no mkdir errors, `influx bucket list --org eaglehunt` confirmed all four buckets
   (`weewx`, `eh_rollup`, `_tasks`, `_monitoring`) intact.
3. **Backfilled the archive→InfluxDB gap.** `ops/backfill_influx.py` assumes NAS-side execution
   (local sqlite path, `localhost:8086`) and doesn't run as-is against marvin. Rather than port it
   under incident pressure, ran its logic ad hoc via `marvinctl --tenant weewx exec
   weewx-rtldavis-v2` — the **live running container**, not `exec-ro` (which turned out to have no
   network egress at all: `exec-ro` is an isolated one-off, fine for `campaign_analyze.py`'s
   read-only DB queries per DEC-0148 but useless for a POST). The script read the InfluxDB token
   out of the container's own mounted `weewx.conf` and used it entirely inside that subprocess —
   the token value never appeared in this session's own transcript. Window bounded from
   `weewx.log` ground truth, not the peer's stated estimate: last good `Influx: Published` was
   record **17:08:00 EDT**, first good publish after the fix was **20:52:00 EDT** — 34 archive
   records existed in that span (the two fully-dark stretches, 17:09→19:28 and 19:47→19:51, have no
   archive rows at all, so nothing to backfill there). Posted all 34, verified via `influx query`
   from the `weewx-influxdb` container: 32 carry `rxCheckPercent`, 19 carry `outTemp_F` — the gap
   between those two counts is expected, not every archive record populates every field.
4. **Fixed the `weewx_monitor.py` PID guard** (`weewx_monitor.py:213-231`): replaced the
   PID-existence check with `fcntl.flock(LOCK_EX | LOCK_NB)` on the pidfile. A flock is scoped to
   the open file description and released by the kernel the instant the holding process exits or
   the box reboots — there is no stale-but-plausible state for a reused PID number to hit, unlike a
   number compared against `/proc`. Landed via PR, deployed with `marvinctl --tenant weewx pull` +
   `restart weewx-monitor.service` once merged.

### What this does NOT do

Does not fix `docs/CONVENTIONS.md`'s or `CONSTANTS.md`'s DEC-0150 runbook language to derive a
landmine list from every unit's bind-mount sources (`grep -- '-v /srv/docker/weewx'
/etc/systemd/system/weewx*.service`) rather than from memory — flagged by the peer session as a
correction ops is filing cross-repo; tracked as a `BOOT.md` job, not done in this entry. Does not
change `ops/backfill_influx.py` itself to run against marvin natively — the ad hoc `marvinctl exec`
invocation solved this incident's specific window; a real port (NAS-path and `localhost:8086`
defaults, batch size, `--dry-run`) is separate follow-up work, not filed as its own tracker item
yet.

## DEC-0152 — ops#286/ops#287: the last of the NAS-ssh transport retired, three tools ported to `marvinctl`

**Status:** Accepted (executed, verified) · **Date:** 2026-09-07/08 (S131) · **closes** ops#286,
ops#287 · **extends** the `marvinctl exec-ro` transport DEC-0124/DEC-0148 established for
`ops/campaign_analyze.py` · **relates to** DEC-0118 (the host move that made NAS-ssh dead)

### What happened

`ops/freeze_baseline.py`, `ops/stall_baseline.py`, and `ops/soak_check.sh` still `ssh`'d straight
to the NAS and `docker exec`'d into the live container using in-container paths — all three dead
since DEC-0118 moved the tenant to marvin, reaching nothing real. Ported all three to
`marvinctl --tenant weewx`, in two PRs:

1. **PR #369 (ops#286):** `freeze_baseline.py`'s own `fetch_archive()`/`fetch_restarts()` moved to
   `marvinctl exec-ro` (same stdin-query shape as `campaign_analyze.py`, DEC-0124: `exec-ro`'s argv
   path rejects any token with quotes/parens, so a real Python query can only survive on stdin) and
   `marvinctl grep` respectively. **`stall_baseline.py`'s `fetch()` had to move too**, even though
   ops#286 named only `freeze_baseline.py`'s two functions: `freeze_baseline.py`'s own `main()`
   calls `stall_baseline.fetch()` directly, so porting only the two named functions would still
   leave the tool unable to run at all post-move. `marvinctl grep` enforces a whitespace-free
   pattern client-side (a space becomes two remote tokens) — multi-word signatures use `.` as a
   regex stand-in for the literal space (`rtldavis.process.stalled`), and an OR across two
   signatures (`tick: swapping` / `RESTORING baseline snapshot`) runs as two separate greps instead
   of one alternation, since the pattern can carry no whitespace at all. Dropped a dead `DATA
   DROUGHT` grep in the old `stall_baseline.fetch()`: computed but never returned, found while
   rewriting the function's transport — a pre-existing no-op, not a regression.
2. **PR #371 (ops#287):** `soak_check.sh` needed its own design pass, not a copy-paste, as the
   issue itself predicted — a dozen checks fed by one remote awk/grep round trip became ~15
   separate `marvinctl` calls (`inspect`, `unit`, `stat`, `proc meminfo`, `cat`/`grep` per log file,
   `exec-ro`), with windowed counts done by `cat`-ing the needed rotated log(s) once and filtering
   locally via plain string comparison — log timestamps are zero-padded ISO, which sorts correctly
   as text, so no remote (or even local) date arithmetic is needed for the per-line cut, only for
   the cutoff itself.

### The real bug the port avoided

The old `EXPECT_IMAGE` canary compared `docker inspect`'s `Config.Image` to a **versioned tag
string** (e.g. `:v2.0.13`). marvin's `set-image` deploy flow runs the live container under a
**local alias tag** — `marvin-live` today — so `Config.Image` never reads back a versioned tag at
all post-move. A straight string compare would have failed the canary **permanently, on a healthy
station**, exactly the DEC-0031 stock-driver-trap shape this check exists to catch, except now
crying wolf on every single run instead of catching a real regression. Fixed to compare **image
ID** via `marvinctl check-image <expected-versioned-tag>` against `inspect`'s own `.Image` field —
confirmed live that `marvin-live` and `:v2.0.16` share one sha256 image ID, so the fix is inert on
a healthy station and fires correctly on a genuine mismatch (test-covered both ways).

### Other findings along the way

- The old pid-file + `/proc` liveness check for `weewx-monitor.service` cannot work post-move
  either: the monitor is a **host systemd unit**, invisible to `exec-ro`'s own isolated container.
  Replaced with `marvinctl unit weewx-monitor.service` (an OS-level liveness signal) kept
  **alongside** the existing log-mtime freshness check, not instead of it — the mtime check is the
  one that catches a wedge (alive but not writing), which a pure `Active: active (running)` read
  cannot see; DEC-0036's whole point.
- **One feature dropped, not silently:** the old single ssh round trip timed itself
  (`remote_elapsed_s`, an NAS-load signal, itself found to be miscomputed by DEC-0087/S87). ~15
  separate `marvinctl` calls have no single number to report in its place; each measured fast live
  (a 3.3 MB `weewx.log` `cat` took 0.56s), so this is a removed diagnostic, not a functional loss —
  no replacement is proposed.
- `tests/test_soak_check.py` was not named in ops#287 and was found broken by the port: it drives
  the real script with `ssh` stubbed on `PATH`, so the transport change broke all 15 of its tests
  at collection. Rewritten around a fake `marvinctl` on `PATH` instead, keyed by verb and the
  basename of the path/pattern asked for, so the script's own windowing/counting logic still runs
  for real rather than against a pre-computed answer. 22 tests now (was 15): the existing coverage
  plus new positive/negative pairs for the image-ID-vs-tag fix and the restart-loop detector
  (S95/#245's named incident).
- `marvinctl grep`/`ls`/`stat` have their own quirks not previously documented — see
  `docs/GOTCHAS.md` §3.

### Verification

Both scripts run live against the real marvin host end to end (not just the offline test suites):
`stall_baseline.py` — 11 log files, 2 episodes over 10.9 days; `freeze_baseline.py` — 15,273
archive rows, 44 freezes classified (a live side-finding, not acted on here: the freeze rate read
**4.03/day, AT RECORD MAX across every rolling window**, against DEC-0083's ~1.49/day baseline —
flagged to the user, not investigated in this entry); `soak_check.sh` — 17 passed/1 warning/1 real
fail (a restart-loop flag from that same session's own legitimate S130 deploy, 22 min apart — the
script's own comment already names an attended deploy as this shape's expected false-positive).
Green gate clean on both PRs (ruff/mypy/pytest, 480 passed/17 skipped after both merged — +5 over
the S130 baseline, matching the net new test count); secret scan clean.

### What this does NOT do

Does not investigate the AT-RECORD-MAX freeze rate `freeze_baseline.py` surfaced live — flagged as
a live finding, not a regression from this port (the classification logic is unit-tested and
unchanged in behavior), and left for a session that can actually look into root cause. Does not
touch `ops/campaign_analyze.py` (already ported, DEC-0148, working, out of scope) or
`ops/backfill_influx.py` (DEC-0151 already named this as separate follow-up work). Does not close
ops#265 (Docker Hub publish path) — checked in passing this session (`marvinctl push` exists,
citing ops#265 itself) and confirmed via the ops session to already be accurately tracked as
"wired but unexercised," not newly resolved.

---

## DEC-0153 — ERR-0008: 76-minute reception gap backfilled from the WeatherLink→WU path, same method as ERR-0003/ERR-0005

**Status:** Accepted (executed, verified) · **Date:** 2026-09-08 (S132) · **applies** DEC-0032's
`backfill`/`_qc` in-band-flag pattern · **confirms** ERR-0005's finding that neither machine history
API carries read entitlement on this account · **relates to** `#370`/`#373`

### What happened

Between S131's close (22:59:47 EDT, 2026-09-07) and this session, a live incident ran and was never
closed out in this repo's own docs — only on the tracker. `#370` (filed by "marvin S31,"
Fable): post-case-work re-enumeration put the RTL2838 on a chipset-xHCI USB port, a configuration
`MARVIN-DEC-0064` already established breaks this driver's hop-tracking on this board, degrading
reception from ~19:51 ET to irregular 1–5 minute gaps. The owner's physical fix — moving the dongle
back to the CPU-attached cluster — triggered a harder failure in flight: `#373`, filed
by whichever session responded to the move, records the container's `/dev/bus/usb` view going stale
and `rtldavis` crash-looping with **zero** archive records for ~71 minutes (22:31–23:42 EDT by the
tracker's own account). Neither issue got a matching `DATA_ERRATA.md`/`DECISIONS.md` entry, and
`BOOT.md`'s resume pointer still read "S131 → S132" with no mention of either — the same
closeout-debt shape `ops#218` exists to catch, just not caught by it here because the pointer's own
staleness didn't cross a commit boundary until this session.

Independently confirmed against the archive itself before doing anything: the SQLite archive shows
a clean 76-minute gap, last real record **22:29:00 EDT** (already degraded — `outTemp = NULL`, the
tail of #370's condition) to next real record **23:45:00 EDT**, with nothing in between — closely
matching but not identical to #373's own 22:31–23:42 estimate (archive boundaries are ground truth
here; the tracker figure was a log-read estimate).

### What this session did

1. **Confirmed the gap is real and unaddressed** via a read-only query against marvin's live archive
   (`marvinctl --tenant weewx exec weewx-rtldavis-v2` into the **running** container, per DEC-0151's
   precedent — `exec-ro` has no network egress and, separately here, no `sqlite3` binary; the live
   container has both Python's stdlib `sqlite3` and network access).
2. **Sourced the backfill from Weather Underground's public history table** for our own station
   identity (no login required, so reachable from the ordinary browser tool — not gated the way an
   authenticated console would be). **Tried the machine-readable path first and it failed exactly as ERR-0005
   predicted it would**: `v2/pws/history/all` returned `401 Unauthorized` with the station's own
   upload password (the same credential that authenticates current-conditions and RapidFire posts) —
   this account has no historical-read entitlement, now confirmed a second time on a second
   incident. Went straight to the manual/table read per that erratum's own stated recommendation,
   rather than also re-trying WeatherLink v2's `historic` endpoint (already shown empty-but-200 on
   this account by ERR-0005; no reason to expect a different result).
3. **Cross-validated the WU rows against our own archive boundaries** before booking anything: WU's
   62.0 °F neighborhood at 10:18–10:29 PM matches our last-good 62.0 °F at 22:18 EDT; WU's 60.0 °F at
   11:44 PM matches our first-resumed 59.9 °F at 23:45 EDT. Dropped the 11:44 PM row itself from the
   booked set — missing dewpoint/humidity/gust, and immediately adjacent to the boundary, which
   DEC-0069 already established as the record most likely to carry contamination from whatever
   caused the gap.
4. **Backfilled the archive**, same technique as DEC-0151/ERR-0003/ERR-0005: backup first
   (`weewx.sdb.bak-S132-preBackfill-20260908-084528`), 5 rows inserted at `interval = 15` (honest
   cadence, not our 1-minute native rate — the SQLite schema has no dedicated backfill column, so
   `interval` is itself the provenance signal here, as it was in both prior incidents),
   `weectl database rebuild-daily --date=2026-09-07 -y` run immediately after (1,117 records
   reprocessed, matches the day's known record count).
5. **Backfilled InfluxDB**, same 5 points on `record,binding=archive`, each carrying the in-band
   **`backfill = 1`** field (DEC-0032's `rain_qc` pattern) — written via the weewx uploader's own
   write-scoped token, read directly out of the live container's mounted `weewx.conf` and used
   entirely inside that subprocess, never appearing in this session's transcript (DEC-0151's
   technique, applied to a second credential). `POST /api/v2/write` returned HTTP 204.
6. **Read-verified both stores** before considering this done: the SQLite query re-run shows the 5
   new rows exactly where expected, bracketed cleanly by the real 22:29 and 23:45 records with no
   collision; the InfluxDB write-token cannot read its own bucket back (confirmed, not assumed — an
   expected shape per CONSTANTS §5's write-only scoping, not a defect), so verification instead used
   the `weewx-influxdb` container's own `operator` CLI profile, which returned all 5 `outTemp_F`
   values and all 5 `backfill=1` fields at the correct timestamps.
7. **Logged `ERR-0008`** (`docs/DATA_ERRATA.md`) with the full correction-status table, in the same
   format as ERR-0003/ERR-0005/ERR-0007.

### What this does NOT do

Does not fix `#373` (`weewx_monitor.py` can't distinguish a full outage from partial
degradation) — that is a design decision on the monitor's alert classes, orthogonal to backfilling
the data the outage cost, and stays open on the tracker. Does not re-attempt either machine history
API a third time — two incidents now agree neither carries read entitlement on this account; a
future backfill should go straight to the manual table read, per ERR-0005's own advice, now doubly
confirmed. Does not audit whether other consumers (dashboard cards, records) need to know about the
`backfill=1` flag — same open item ERR-0003 left for the dashboard side, unchanged here. Does not
retroactively write a BOOT.md/CHANGELOG entry for the #370/#373 incident session itself (that
session's own work — the physical dongle move, the tracker filings — is accounted for by the issues
it filed; this entry documents only the backfill this session performed).

## DEC-0154 — `#370`/`#373`: the RTL2838's `/dev/bus/usb` view went stale after the port move; a container recreate fixed it; the monitor's fully-down-vs-degraded blind spot filed separately

**Status:** Accepted (executed, verified) · **Date:** 2026-09-07/08 (S134, the `#370`/`#373`
incident session DEC-0153 flagged as still owing its own entry) · **precedes** DEC-0153 (that
entry's backfill target is this entry's outage) · **files** `#373` · **relates to**
`eaglehunt-ops#370` (marvin's own finding)

### What happened

Checking in on tracked issues found `#370` (filed by marvin S31/Fable): reception degraded from
~19:51 ET after the RTL2838 re-enumerated on marvin's chipset-xHCI port following case work —
`MARVIN-DEC-0064` already established that port class breaks this driver's hop-tracking. By the
time this session investigated, the picture had moved past the reported ~50% degradation: live logs
showed `rtldavis` crash-looping every ~70s with `user.rtldavis ERROR rtldavis exited with no stderr
captured` since 22:38:37 EDT — zero archive records, not a partial loss.

**Root cause, established from `weewx.service`'s own unit line, not assumed:** the container's
`--device /dev/bus/usb:/dev/bus/usb` passthrough is a one-time snapshot Docker takes at container
start (19:51:02 EDT, *before* the 22:31 port move), not a live bind. `marvinctl --tenant weewx exec
weewx-rtldavis-v2 -- ls /dev/bus/usb/005` inside the running container showed no `002` node at all,
while the host's own `kmsg` confirmed the RTL2838 re-enumerated there (`usb 5-1`, 22:38:37) — the
exact "stale container view" signature DEC-0075 built `ops/usb_forensics.sh` to detect, one of that
tool's two predicted failure shapes, now observed for the first time. This is a different mechanism
from `#370`'s own reported degradation (a genuine RF/hop-tracking problem); the two stacked because
the owner's physical remedy for the first problem triggered the second.

### The fix

`marvinctl --tenant weewx restart weewx.service` (self-service, no owner gesture) — `weewx.service`
already does `ExecStartPre=docker rm -f` + a fresh `docker run` on restart (confirmed from the unit
file), which re-snapshots `/dev/bus/usb` against the port's current state. Restarted 23:42:48 EDT;
clean startup, `rtldavis` came up once and stayed up (no repeat of the "no stderr" error); first
`Wunderground-RF` publish 23:44:41; first archive record `23:45:00 EDT` on the normal 60s cadence;
`weewx_monitor.py` auto-fired "RECOVERY: Wunderground-RF after 63min." Verified via the archive
directly, not the log alone: `SELECT dateTime FROM archive` shows a clean 76-minute hole
22:29:00→23:45:00 EDT and nothing since — the gap DEC-0153 backfilled from WU.

### `#373` filed, not fixed here

Independently confirmed during this response: `weewx_monitor.log` read `WINDOW: 0/21 (0%)` /
`DRIVER NOT RUNNING detected` throughout the *entire* 71-minute crash loop — structurally identical
to what a much milder reception dip would also produce. Nothing in the monitor's own state
distinguished "completely down" from "degraded." Filed as `#373` rather than patched inline — a
monitor alert-class change needs its own design pass (DEC-0081/DEC-0120 already carry comparable
machinery for RF-quiet vs. mute-child episodes; this may be a variant, or already covered and just
under-surfaced in the log formatting), not a quick fix under incident pressure. Still open as of this
entry.

### What this does NOT do

Does not change the container's device-passthrough shape (a full `/dev/bus/usb` directory mount) to
something that would auto-recover from a future port move without a restart — no such Docker
mechanism exists for `--device` on a directory; a recreate is the only lever, same conclusion
DEC-0065/DEC-0147 already reached for the adjacent USB-reset question. Does not investigate why the
owner's physical move landed the dongle on `5-1` rather than back at the documented-good `7-1.2`
cluster — a hardware-siting question outside this repo's own visibility, `eaglehunt-ops#370`'s to
own if reception quality (as opposed to this outage) turns out to still be degraded at the new
position.

## DEC-0155 — `eaglehunt-ops#288`: derive a tenant-tree restore list from live unit files, not memory (`ops/tenant_mounts.py`)

**Status:** Accepted (executed, verified) · **Date:** 2026-09-08 (S134) · **closes**
`eaglehunt-ops#288` · **confirms** DEC-0151's `influxdb/`/`nas-lease` finding independently, by a
different method

### What happened

`eaglehunt-ops#288`'s still-open lesson 1 (marvin's own comment already shipped lesson 2, the
`ExecStartPre=test -e <marker>` store guards on `weewx.service`/`weewx-influxdb.service`): a
tree-swap's restore list must be *derived* from the units' own bind mounts, not hand-curated —
DEC-0150's swap missed `influxdb/` for exactly that reason, and a curated list is only ever as
complete as whoever wrote it remembered to be.

Built `ops/tenant_mounts.py`. **Reads unit *files*, not `marvinctl unit`'s runtime status** —
`weewx-influxdb-backup.service` and `weewx-rx-experiment.service` are periodic and print no
`ExecStart` line in `systemctl status` once inactive, so a runtime-status-only approach would silently
under-report; the unit file is authoritative regardless of whether anything is currently running.
Every `-v SRC:DST[:MODE]` extracted (backslash-continuation-aware, multi-`ExecStart=`-aware for
`weewx-rx-experiment.service`'s `tick`/`guard` pair) and classified against *this repo's own local
git tree*: **TRACKED** (git-restorable, e.g. `influx.py`), **IGNORED** (a known `.gitignore`d data
dir, e.g. `weewx-data/`, `logs/`, `sortedcontainers/`), or **UNDOCUMENTED** (neither — the exact
DEC-0150 failure shape). Also reports cross-tenant reads *into* weewx's own tree, discovered via
`marvinctl --tenant weewx unit weather.slice`'s box-wide visibility (`eh-proxy.service`,
`hlf-api.service` both mount weewx paths read-only) — paths a weewx-side swap must not relocate
without warning those tenants. An optional `--check FILE` flag diffs a swap plan's own list against
the derived one.

**Live-verified against marvin, not just unit-tested:** correctly flags `influxdb/data`,
`influxdb/config`, and `nas-lease` as undocumented — reproducing DEC-0151's real, independently-found
result by a completely different method (git-tree classification vs. that incident's own
after-the-fact SHA-diff sweep). `sortedcontainers/` initially looked like a possible
tool bug (assumed vendored-and-tracked) until a fuller `.gitignore` read confirmed it is
deliberately excluded, same class as `weewx-data/`/`logs/` — a reminder that a "surprising"
classification is worth checking against the source of truth before trusting the tool over it.

16 new tests (`tests/test_tenant_mounts.py`), offline — `classify()` tested against this repo's own
real git state rather than a mocked one, the same pattern `stall_baseline.py`'s tests use. Full suite
green (496 passed/17 skipped), ruff/mypy clean. Merged via PR #375.

### What this does NOT do

Does not auto-discover `OWN_UNITS`/`EXTERNAL_UNITS` — both lists are hardcoded, matching this repo's
existing convention of hardcoded log paths/signatures elsewhere in `ops/`; box-wide unit enumeration
is not a `marvinctl` verb, so a new cross-tenant consumer showing up needs a human to add it. Does
not change how a tree-swap is actually *executed* (still DEC-0149/0150's SFTP-batch shape) — this is
a pre-flight check to run before one, not a replacement for the runbook.

## DEC-0196 — `ops/backfill_container.py` fixed to actually run self-service against marvin

**Status:** Accepted (executed, verified) · **Date:** 2026-09-09 (S136) · **follows** DEC-0151,
DEC-0153, DEC-0155 (the incidents that worked around this) · **fixes** `ops/backfill_container.py`

### Context

Three separate incidents (DEC-0151 S130, DEC-0153, and the ERR-0009 attempt near DEC-0155) each
needed to backfill an archive→InfluxDB gap after a marvin incident, and each reimplemented the
backfill logic ad hoc via `marvinctl --tenant weewx exec weewx-rtldavis-v2` rather than running
either checked-in tool. Investigated why, rather than assuming: `ops/backfill_container.py`
(existing since S16, purpose-built for exactly this in-container execution) was broken as
committed — `INFLUX_ORG = "YOUR_INFLUX_ORG"` was a never-filled placeholder, `INFLUX_URL =
"http://influxdb:8086"` a compose-network hostname that hasn't resolved since `docker-compose.yml`
became decorative, and its sqlite connection opened the LIVE production archive read-write
instead of read-only (weedb's own 30 s lock-timeout fix, DEC-0070/DEC-0071, doesn't apply to a
separate process's own connection). `ops/backfill_influx.py`'s own defaults were merely stale
(NAS/localhost-era), not broken outright, but it can't be run self-service from marvin regardless:
`marvinctl` exposes no verb to run an arbitrary command on marvin's bare host — every
network-capable tier-2 verb (`exec`, as opposed to `exec-ro`, which has no network egress) is
scoped to a live container.

### The fix

Fixed `backfill_container.py` in place, verified live against the real running container
(read-only, no secret values printed to this session's transcript during verification):

- Reads `server_url`/`org`/`bucket`/`token` directly from the container's own mounted
  `weewx.conf` (`/opt/weewx-data/weewx.conf`, confirmed live: `[[Influx]]` sits under
  `[StdRESTful]`) via `configobj` — already a weewx dependency, confirmed importable via the
  container's own venv (`/opt/weewx-venv/bin/python3`; the container's plain `python3` does not
  have it). The token never has to be typed, exported, or otherwise cross a transcript
  (MARVIN-DEC-0128's own warning against `env`/`printenv` inside `marvinctl exec`).
- Opens the archive read-only (`file:...?mode=ro`, `uri=True`), matching
  `backfill_influx.py`'s already-correct pattern.
- `--start`/`--end` are now required, with no default — the committed defaults were leftover
  one-off incident dates (2026-05-19/06-19), a footgun for a tool meant to be reusable across
  incidents.
- Documented the actual working invocation in the module's own docstring: `marvinctl exec`'s
  argv must be whitespace-free tokens, so the script body is piped over stdin instead of run
  from a mounted path:
  `cat ops/backfill_container.py | marvinctl --tenant weewx exec weewx-rtldavis-v2 --
  /opt/weewx-venv/bin/python3 - --start ... --end ... --dry-run`.

`backfill_influx.py` is unchanged in behavior; only its docstring now says its defaults are
stale (DEC-0141 moved InfluxDB off the NAS entirely) and points at `backfill_container.py` for
self-service in-container runs.

### Verification

Live `--dry-run` against the real running container: conf auto-read, read-only connect, and
batching all worked end to end against the real archive — 870 records found and correctly
batched for a same-day window, zero writes (dry-run never POSTs). Full local suite green (496
passed/17 skipped), ruff/mypy clean; no test exercises either script directly (they are
incident-response tools, not library code, matching `ops/campaign_analyze.py`'s own class), so
the live dry-run is the real verification here, not the test suite.

### Incidental finding, filed not fixed

While verifying, `marvinctl --tenant weewx conf` (whose own stated job is "config read, values
redacted server-side") redacted `token` correctly but returned `server_url` — a real marvin LAN
IP — in the clear. That's a heartofgold/marvinctl tooling gap, not this repo's to fix; filed as
`eaglehunt-ops#308` with a suggested key-name-based remedy, and heartofgold's live session
notified directly per the standing cross-repo SOP.

## DEC-0197 — Adopt the cross-repo dispatch ring protocol (OPS-DEC-0215)

**Status:** Accepted (process, no code) · **Date:** 2026-09-13 (S137) · **adopts** OPS-DEC-0215
(eaglehunt-ops `STANDARD.md` §12 rules 7–8) · **answers** weewx's half of `eaglehunt-ops#321` ·
**amends** `CLAUDE.md`'s Session ritual

### Context

`eaglehunt-ops#321` broadcast the owner's decision (ops S53, 2026-09-13) to all five member repos:
the cross-repo backlog is not slow to *finish* (median 1 day to close across the last 200 ops
issues) but slow to *start*, because a live session only reads its inbox at `SessionStart` — every
cross-repo hop waited for the owner to notice and say "look," making the owner the bus. ops#230
(2026-09-06) had already measured the alternative: an HLF ask sat four days on the tracker and
landed fifteen minutes after marvin rang HLF's live session directly. OPS-DEC-0197 kept direct
messaging but only owner-triggered; OPS-DEC-0215 makes the **poster** of a cross-repo tracker ask
the trigger, standing.

### The change

`CLAUDE.md`'s Session ritual gains a **Cross-repo dispatch** bullet, placed next to the existing
inbox-pull step (the destination this repo's own session protocol already uses, per the issue's
routing-not-prescribing framing — `CLAUDE.md` here carries real rules, unlike coffeeradar's
router-only copy, DEC-0135 there):

- **Sender:** after posting a tracker comment asking something of another repo, check `ListAgents`
  for that repo's current live session and ring it ONE line — the issue number and which repo is
  asked, nothing else. A ring is a doorbell, not an authorization; the tracker stays the record.
- **Receiver:** read the issue, act inside your own permissions, answer on the tracker, ring back.
- **Class C line:** nothing Class C rides a message (OPS-DEC-0034) — a Class C need goes on the
  issue as an `**Ask:**` line, never executed on a peer's say-so or parked as a prompt in an
  unwatched window (OPS-DEC-0192).
- No live session: nothing happens beyond the existing session-start inbox pull, unchanged.

Wording mirrors hlf's (`hyperlocal-forecast#532`), coffeeradar's (`BOOT.md`), and heartofgold's
(`CLAUDE.md`, `7a745a2`) already-adopted text, per the issue's own request for consistent
adoption across the five repos.

### Scope

Doc-only, no code change. Landed via PR #385 (`dev`); `**Answered:** weewx-rtldavis` posted on
`eaglehunt-ops#321` linking it.

## DEC-0198 — Freeze-rate re-read confirms DEC-0088's 1.31/day; S131's 4.03/day was that session's own confound

**Status:** Accepted (measurement) · **Date:** 2026-09-14 (S138) · **confirms** DEC-0088 ·
**retires** `BOOT.md` blocker 1 (freeze-rate half) · **relates to** DEC-0083, DEC-0085, DEC-0152

### Context

`BOOT.md` job 1 carried "re-run `ops/freeze_baseline.py` after a quiet stretch" since S135 —
three sessions (S135, S136, S137) without a clean re-read, and ROADMAP.md's S136 reconciliation
explicitly declined to update the P0 freeze-rate line on S131's unconfirmed 4.03/day "at record
max" reading, pending exactly this.

### What was checked first

`marvinctl --tenant weewx unit weewx.service`, before trusting any measurement: the container has
run continuously since 2026-09-07 23:42:48 EDT with zero restarts — a genuinely quiet window, not
assumed. (ROADMAP's S136 text also named S134/S135 as adding further confounding restarts; the
unit's own continuous-uptime record shows none has touched `weewx.service` since 09-07 23:42 —
whatever those sessions restarted, it was not this unit. The direct measurement below supersedes
the secondhand claim either way.)

### The read

`ops/freeze_baseline.py` over 2026-08-28 → 2026-09-14 (17.6 d, 24,750 per-minute archive rows):
68 gaps >150s (5 RF-dead, 14 arm-swap, excluded first) leave 49 freezes. Rolling-window placement:
current 24h/36h/48h/72h windows all read **0 freezes — 0.0th percentile of 351-399 windows,
"unremarkable."**

Of the 49, **24 cluster on 2026-09-07 14:15–22:21** — the exact day S131 ran, including one
8580 s (2.4 h) outlier — which is also the day S131 ported this very script to `marvinctl`
transport (DEC-0152). Excluding that one incident day: 25 freezes / ~16.6 d ≈ **1.51/day**,
matching DEC-0088's 1.31/day and DEC-0083's 1.49/day within normal variation. Only one freeze
since: 2026-09-11, isolated, 240 s.

### Conclusion

S131's 4.03/day "at record max" reading was that session's own incident/migration activity, not a
real regression — exactly the confound `BOOT.md` job 1 was carried to check. DEC-0088's 1.31/day
baseline holds. The deeper freeze *mechanism* stays unproven (DEC-0068/DEC-0094 — unchanged by
this entry, a rate re-read, not a root-cause finding). `BOOT.md` blocker 1 reworded to drop the
resolved confound and keep only the genuinely open mechanism question; ROADMAP.md's P0 line
reconciled.

## DEC-0199 — `weewx_monitor.py` gains a FULL OUTAGE reception alert class (#373)

**Status:** Accepted (executed, verified) · **Date:** 2026-09-14 (S138) · **closes** `#373` ·
**extends** DEC-0081, DEC-0120 · **relates to** `#370`, DEC-0154

**Amended 2026-09-29 (S145, DEC-0205):** #403 found that the classifier and the alert averages read
`wu_period_counts`, which the 300 s RECEPTION log flush empties, so the classification and the average
depended on phase and "no new state" did not hold. PR #413 adds a rolling record of the last
`WU_RF_SUSTAIN` windows that the flush never touches.

### Context

`#373` (filed S134/DEC-0154): during the 2026-09-07 22:31–23:42 EDT outage, `weewx_monitor.log`
logged `WINDOW: 0/21 (0%)` and intermittent `DRIVER NOT RUNNING detected` for ~71 minutes — the
same shape a much milder reception dip produces. `close_reception_window()`'s own alert class
(`RECEPTION ALERT`/`STILL LOW`/email subject `RF reception LOW`) is a single below-`WU_RF_MIN_PCT`
threshold with no severity gradient: a streak averaging 45% and a streak of literal silence read
identically except for a number in the email body. A human or a future session skimming the log
could not tell "getting worse" from "unaffected, still just degraded."

Investigated first whether the gap was really here at all: the driver-*process* side already has
distinct, escalating classes (DEC-0081/DEC-0120) — `watchdog_stall()` resets once then escalates,
`watchdog_not_running()` escalates immediately, both via `send_unrecoverable_alert()`, a loud
once-per-outage "manual intervention needed" email. That mechanism likely did fire during the
09-07 incident. The actual gap is narrower than the issue's title suggests: it's the
*reception-percentage* path's own alert class, not a missing escalation.

### The change

New `classify_reception_alert(wu_period_counts)` cross-references two independent signals, either
sufficient alone — the same shape `ops/freeze_baseline.py`'s `classify()` uses for RF-dead vs.
freeze (check an independent ground-truth signal, don't trust one derived metric):

1. Every window in the current `WU_RF_SUSTAIN`-window streak saw literally zero packets (`all(c
   == 0 ...)` over `wu_period_counts[-WU_RF_SUSTAIN:]`, data already being collected — no new
   state).
2. The driver's own watchdog has already given up (`WD['escalated']`) — a stall past
   `RESET_MAX_TRIES`, or an immediate not-running exit.

Either alone means nothing is coming back without intervention; a plain below-threshold window
with the driver still trying does not. Wired into both the initial `RECEPTION ALERT` and the
`REPEAT` path: log line gains a `FULL OUTAGE` prefix, email subject becomes `RF reception
DOWN`/`STILL DOWN` instead of `LOW`/`STILL LOW`, and the body names which signal(s) fired (`zero
packets in every recent window`, `driver watchdog already escalated`, or both). Recovery wording
untouched — recovery is recovery regardless of how bad the alert was.

### Verification

10 new tests in `tests/test_reception_full_outage.py` — `close_reception_window()` had zero prior
coverage. Covers: each signal independently, both together, one nonzero window in an otherwise
dead streak not tripping the zero-windows path alone, the repeat path saying `STILL DOWN`, and
recovery wording unaffected. Full suite 506 passed/17 skipped (up from 496 — the 10 new), ruff and
mypy clean, secret gate clean. Landed via PR #389 (`dev`).

### Scope

Code change to `weewx_monitor.py` + tests only. **Not deployed to marvin by this entry** —
`weewx_monitor.py` is a host-side daemon read directly off disk (`CONSTANTS.md`'s deploy-layers
table): shipping this requires `marvinctl pull` followed by a deliberate `weewx-monitor.service`
restart, tracked separately (`BOOT.md` job list) rather than assumed live.
