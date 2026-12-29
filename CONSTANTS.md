# CONSTANTS — weewx-rtldavis

**Always-load, tier 1.** Durable facts; what changes more than quarterly belongs in `BOOT.md`. A row
holds the current value and at most one "before it"; a release replaces the value, never prepends
(DEC-0231). History: the DEC bodies, and `docs/CHANGELOG-ARCHIVE-S100-ON.md` [S194b] for the pre-diet rows.

> **Self-sufficient by design (DEC-0063).** This repo is public, `eaglehunt-ops` private: the ops
> `CONSTANTS.md` is an owner-only supplement, never a prerequisite, never quoted here.

## Secret hygiene — this governs everything below (DEC-0012)

**The repo is PUBLIC and permanent.** Real IPs, DNS names, coordinates, the WU PWS id, and every
credential live **only** in gitignored files (DEC-0012); committed docs and source carry the
placeholders below and `YOUR_*` values. Operational labels (`marvin`, `t-weewx`, ssh alias names)
and default ports are not secrets and may appear. Never paste a live secret into an LLM prompt —
treat anything that reaches one as compromised and rotate it server-side.

## Infra

Prod on `marvin` since 2026-08-28/29 (DEC-0118), InfluxDB since 2026-09-04 (DEC-0141); the NAS
holds nothing weewx uses (verified S142). Verify a row against live state before relying on it.

| Thing | Value |
|-------|-------|
| marvin | Debian · `<MARVIN_HOST>` · `<MARVIN_IP>`. Self-service: `marvinctl --tenant weewx` (`marvin-weewx` alias, adds `exec-ro`, DEC-0125); the tenant key has no host shell. The guarded `marvin-admin` alias covers the rest |
| Tenant root | `/srv/docker/weewx/` (`t-weewx`, `0750`), a `dev` checkout since S129 (DEC-0150) |
| Container | `weewx-rtldavis-v2`, run as `t-weewx` (996:986) by the unit's `--user` (DEC-0147); the image defaults to root |
| InfluxDB | `weewx-influxdb.service` in `/weather.slice`: `influxdb:2.7.12` `--pull=never`, `--memory 1536m --memory-reservation 768m` (#650), `--user 996:986`, `-p 8086:8086`, data under `/srv/docker/weewx/influxdb/`. Consumers use `http://<MARVIN_IP>:8086` (`docs/INFLUXDB-MIGRATION.md`) |
| Live config | `<tenant root>/weewx-data/weewx.conf`, bind-mounted (gain/ppm edits need only a restart) |
| Venv user files | `/opt/weewx-venv/lib/python3.14/site-packages/user/` (in the container) |
| Loop-JSON output | `/opt/weewx-data/feed/loop-data.txt` + `feed/current.json`, a live-config deviation (DEC-0202). The dashboard's `eh-proxy` mounts only `weewx-data/feed`, HLF only `weewx-data/archive` |
| Real values | the gitignored local-infra doc |

## Deploy layers — the single most expensive thing to get wrong

*Maintainer context: this table describes the maintainer's own production install. A user's
install differs; their guide is `docs/DEPLOY.md`.*

**The driver is BAKED into the image; the config is MOUNTED. They are exact inverses (DEC-0031 /
DEC-0046).** Ask "which layer wins in prod?" for every file, every time. The authority is
`marvinctl --tenant weewx inspect weewx-rtldavis-v2`'s mount list.

| Layer | Wins in prod | The silent no-op |
|---|---|---|
| `rtldavis.py`, `pressure_service.py`, `dewpoint_service.py`, `owm.py`, `windy.py`, `rest_site.py` | the **image** | an `scp` to `weewx-data/bin/user/` does nothing — rebuild |
| `weewx.conf` and other mounted config | the **mount** (marvin's tree is the only copy) | a rebuild does nothing — edit live |
| `influx.py` | the **mount** → `scp` **is** correct | — |
| `loop_json_writer.py` | the **mount**: `<tenant root>/loop_json_writer.py`, `ro` over the venv copy | a rebuild does nothing. Deploy = `scp` to the tenant root + restart. **The copy in `weewx-data/bin/user/` is a DECOY** |
| `ogoxeUploader.py` | the **mount**, sourced from **`weewx-data/bin/user/`** (the row above's decoy dir: check per file) | a rebuild does nothing. Deploy = `scp` there + recreate |
| `sortedcontainers` | a whole-directory `ro` mount, vendored | no repo copy: "in sync with `dev`" is undefined |
| `weewx_monitor.py`, a host daemon | `<tenant root>/weewx_monitor.py`, run by `weewx-monitor.service` | `pull` updates the bytes, but the daemon reads them only at start: deploy = `pull`, then a deliberate `restart weewx-monitor.service` (unit edits stay owner-run). Verify sha = `dev`, start after mtime, `Remedy armed:` |

### Live-config deviations from stock — host-only, no repo artifact (DEC-0070)

`weewx.conf` is mounted and **never committed** (DEC-0012), so these exist only on marvin. **A
recreate from a stock config silently reverts them:** re-apply and re-verify after any recreate.
"+ baseline": also set in the tenant-root `weewx.conf.rx-baseline`, which a campaign
`restore_baseline` copies over the live conf (DEC-0080's two-copies hazard).

| Setting | Value | Why |
|---|---|---|
| `[DatabaseTypes][[SQLite]]` → `timeout` | **30** | weedb's 5 s default made a 6 s lock a 5–10 min outage; 30 s is under the 60 s archive interval |
| `[[SQLite]]` → `[[[pragmas]]] journal_mode = DELETE` | **a subsection, never a scalar** | Re-pins `delete` (DEC-0071, WAL abandoned). A scalar crash-loops weewxd (`TypeError: string indices must be integers`) |
| `[StdCalibrate][[Corrections]]` → `radiation` | DEC-0080's exact-code zero, verbatim from `weewx.conf.example`; + baseline | Zeros the diode floor (`sr_raw=1`). After a recreate, dark hours must read 0 (3.516: extend per code) |
| `[StdCalibrate][[Corrections]]` → `UV` | DEC-0200's two-code zero, verbatim from `weewx.conf.example`; + baseline | Zeros `uv_raw` 2 and 1 in the dark. Extend per code, never a threshold |
| `[DavisPressure]` → `fetch_interval` | **300** (DEC-0113) | ~1.2% of WeatherLink's quota; a 5-min barometer step, not 60 |
| `[Rtldavis]` → `cmd` gain | **372** (DEC-0125) | 496 (DEC-0115, Foundation's siting) gained +1.16 pts at marvin, under DEC-0059's 2.0-pt bar |
| `[[Influx]]` → `server_url` | **`http://<MARVIN_IP>:8086`** (DEC-0141); + baseline | Else `restore_baseline` points the writer at the dead Foundation port |
| file modes for the 996 container | `archive/weewx.sdb` owner-writable, `logs/weewx.log` 996:986 | Root-written files are unwritable as 996; a root-owned hot `weewx.sdb-journal` blocks the DB open (DEC-0147) |
| live conf mode + backups | live `weewx.conf` **0600**; backups only in **`weewx-data/conf-archive/`** (0700, files 0600) (DEC-0201) | **A conf-rewriting `weectl` run** leaves `weewx.conf.<timestamp>` beside it and a 0644 conf: `chmod 0600`, move the copy |
| `[LoopJsonWriter]` → `path`, `current_path` | **`/opt/weewx-data/feed/loop-data.txt`**, **`…/feed/current.json`** (DEC-0202); + baseline | `feed/` is all `eh-proxy` (994:984) mounts: dir 0755, files `o+r`, present before it starts; while it runs, only rename files in, never recreate the dir (the bind pins the inode) |
| `[LoopJsonWriter]` → `extra_fields` | **`windGust10`** (DEC-0224); + baseline | Puts `windGust10_mph` in the feed |
| `[StdQC][[MinMax]]` → `rain` | **0, 0.6 inch** (stock 0.3); + baseline | DEC-0249's confirm-on-reject rollout (`docs/RAIN-CAP-DESIGN.md` §7), since 2026-12-13. `ops/rain_cap_conf.py revert` undoes it |

## Release / rollback

| Thing | Value |
|-------|-------|
| Prod image | **`:v2.10.0`** as `:marvin-live` since 2026-12-27 2:27 PM ET (S256): index `c93379e3…`, from `dev`@`51aa710`, banner `0.20+ws.16`, baked driver sha `d213380d…`, weewx 5.6.0, librtlsdr v2.0.3 (DEC-0238). Before it `:v2.9.0` (`d25a20a2…`, from 12-25 12:15 PM). The banner doesn't identify a build; the image ID and the driver's sha do (`marvinctl exec weewx-rtldavis-v2 -- sha256sum <venv user dir>/rtldavis.py`) |
| Docker Hub | **`:v2.10.0-amd64`** = `c93379e3…` (prod); **`:v2.10.0`** = multi-arch index `276cb350…` (arm64 `10378d68…`), joined S256 12-27. Before it **`:v2.9.0-amd64`** = `d25a20a2…`; **`:v2.9.0`** = multi-arch index `16ac3c1e…` (arm64 `5090d91e…`), joined S243 12-25. Before it **`:v2.8.0-amd64`** = `eaaa5e4a…`; **`:v2.8.0`** = `9bc4ef14…` (arm64 `e97408fb…`). **`:latest` = `:v2.10.0`** since 2026-12-28 (owner's yes, S256). Before it `:v2.9.0`. Multi-arch from v2.0.20 (DEC-0215). marvin's image IDs are index digests: compare index to index; on a multi-arch tag, its amd64 manifest to prod's. `:latest` moves are the owner's, after prod proof (DEC-0078). Check Hub's tag list, not this row |
| Rollback (image) | **`:v2.9.0-prod-pre-v2.10.0`** (`d25a20a2…`), then **`:v2.8.0-prod-pre-v2.9.0`** (`eaaa5e4a…`), then **`:v2.7.0-prod-pre-v2.8.0`** (`bac0bb8d…`), then **`:v2.6.0-prod-pre-v2.7.0`** (`586d30c5…`), then **`:v2.5.0-prod-pre-v2.6.0`** (`099c1dbe…`), then **`:v2.4.0`** (`82220200…`), then **`:v2.3.0-prod-pre-v2.4.0`** (`71c201b6…`): `marvinctl tag <it> …:marvin-live`, `restart weewx.service`. `-tolerance 0` in the live `cmd` + a restart turns the time gate off; `RTLDAVIS_EXIT_AFTER=0` turns DEC-0237 off. Also local: `:v2.2.0-prod-pre-v2.3.0`, `:v2.1.0-prod-pre-v2.2.0`, `:v2.0.21` … `:v2.0.16` (v2.0.19 or older puts `pressure` back on the derived path, DISC-0002). DEC-0147's user change is a unit-flag revert |
| Rollback (host) | No standing second host (Foundation was decommissioned 2026-09-02). For a marvin outage, the lifeboat on Foundation: `docs/LIFEBOAT-RUNBOOK.md` (DEC-0256; not run yet) |
| Prod baseline tag | **`prod-baseline-20261227`** (v2.10.0, S256's promotion); before it `-20261225` (v2.9.0). Check `git tag -l 'prod-baseline-*'` |
| Build host | **marvin** (amd64), `marvinctl build`, context the tenant root behind `.dockerignore`. BuildKit caches layers, so a cached log proves nothing about the Go patches. A NAS-era build was verified by the `BUILD-EXIT` marker in `build.log` |
| Release mechanics | **First, the deploy-hold check (below this table).** Then `marvinctl pull` → `build /srv/docker/weewx -t …:vX.Y.Z` → verify with `exec-ro` → `tag …:vX.Y.Z …:marvin-live` → `restart weewx.service` (DEC-0204). The unit runs `:marvin-live` under `--pull=never` (not `set-image`); never `compose up`. Hub tags and the GitHub release: `docs/CONVENTIONS.md` |

### Deploy hold: the first step of every release or planned restart on marvin

Run it before the first command that changes anything, `marvinctl pull` included (`ops#539`):

```bash
rc=0; hold="$(marvinctl --tenant weewx unit marvin-hold-deploy.service </dev/null 2>&1)" || rc=$?
case "$rc" in
  4) ;;                                                               # no hold
  0) printf '%s\n' "$hold" | sed -n 1p >&2; echo "deploy hold: stopping" >&2; exit 1 ;;
  *) echo "could not read marvin's deploy hold (exit $rc): stopping" >&2; exit 1 ;;
esac
```

**Only exit 4 means "no hold".** Exit 0 is held, and every other code (3 = `marvinctl` refused the
command) also stops the deploy. Pasted into an interactive shell, its `exit` closes that shell: run
it in a script or `bash -c`. An emergency `marvinctl restart` is never blocked. A deploy past a hold
needs the owner's explicit yes, recorded on the change's issue. A release or restart script carries
this check before its first change.

## Hardware / site

Davis 6263 VP2+ ISS · RTL-SDR Blog v3 at USB `5-1` · 915 MHz vertical · **LNA (bias-tee) OUT**.
marvin sits closer than Foundation's ~150 ft through walls, so Foundation's figures don't transfer.
Coordinates: the local-infra doc. Attribution: **WeatheredScientist**.

| Date | Change |
|---|---|
| 2026-05-01 | Station operational; 05-16 dedicated antenna |
| ~2026-06-01 | LNA activated; removed 2026-08-02 (DEC-0081/0083) |
| 2026-06-16/17 | 6410 hall anemometer replaced |
| 2026-08-28/29 | Receiver moved to marvin (DEC-0118); gain 372, not Foundation's 496 (DEC-0115/0125) |
| 2026-09-07 | USB `7-1.2` → `5-1` (DEC-0154); reception unchanged |

## Git

`main` = production truth (tagged `prod-baseline-YYYYMMDD`) · `dev` = work · feature branches off
`dev` (DEC-0011). Steady state is exactly `dev` + `main`. Finish a change with **`land`** — it
pushes, opens/updates the PR, reports checks, and **stops at the merge**. Merging your own green PR into `dev` needs no ask; `main` is the owner's.
Commit subjects are imperative with a session tag.
