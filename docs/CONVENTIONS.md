# Conventions — weewx-rtldavis

**Status:** Source of truth (how we operate)
**Last updated:** 2026-09-27 (S143)

The hard-won operational rules. PRINCIPLES = why; DECISIONS = what; this = how.

## Infra constants

**These live in `CONSTANTS.md`, stated once (STANDARD rule 5).** The table that stood here had not
been updated since S55. When S143 retired it, it still named the NAS as the prod host and `:v2.0.11`
as the prod image. `CLAUDE.md`'s copy went the same way at S60. Real values stay only in the
gitignored local-infra doc (DEC-0012).

## Command hygiene

- **`docker kill` + `docker start`, never `docker stop`** (DEC-0008) — clean SDR handoff.
- **`docker logs` always with `--tail N`** — the log is large.
- **`[MAC]` / `[NAS]` labels go *above* command blocks, never inside; no inline `#` comments inside
  pasteable blocks** (zsh copy-paste safety).
- **After editing any mounted `.py` the venv imports, clear pyc:**
  `find /opt/weewx-venv -name "*.pyc" -path "*/user/*" -delete` (ARCHITECTURE §pyc-gotcha).
- Prefer **python3 heredocs over `sed`** for non-trivial file patches; put **assert guards** on
  replace-style patches so a missed match fails loudly rather than silently no-op'ing.
- **Verify before write** — read the target and confirm it's the file you think (the driver runs from
  `weewx-data/bin/user/rtldavis.py`, *not* the stale root-level copy — easy to grab the wrong one).
- **Read-only NAS access by default.** Capture via `docker exec … cat` / `cat` streamed to local;
  don't write on the NAS during audits. Do not spawn a second `rtldavis` process (USB dongle
  contention with the live receiver) — read the image build history instead.
- SSH can flake on rapid reconnects; batch remote work into a **single `bash -s` session** rather
  than many quick `ssh` calls. Filter the post-quantum SSH warning banner in captured output.

## Git workflow

- **`main` = production truth** (tagged `prod-baseline-YYYYMMDD`); **`dev` = work**; feature branches
  off `dev` for individual changes (DEC-0011). Promotion = merge + deploy + tag. **If the promotion
  bumps the version, "tag" means both**: `prod-baseline-YYYYMMDD` (the promotion anchor) **and**
  `git tag -a vX.Y.Z` + `gh release create` (the public release) — a version bump is not done until
  both exist. Five releases (v2.0.12–v2.0.16) shipped to prod and Docker Hub with no `vX.Y.Z` tag
  and no GitHub release for weeks before this line existed (#331) — nothing in the promotion path
  named the step, so no session was ever prompted to do it.
  **The deploy step, like any planned restart on marvin, starts with the deploy-hold check
  (`CONSTANTS.md` §Deploy hold).**
  **A major bump needs the owner's explicit yes to that number, and every release carries a one-line
  reason for its number (DEC-0246, on top of DEC-0222's SemVer rule).**
- **Docker Hub release tags are multi-arch (DEC-0215).** After marvin's build is verified:
  `marvinctl tag …:vX.Y.Z …:vX.Y.Z-amd64` and `marvinctl push …:vX.Y.Z-amd64` (never `:vX.Y.Z`
  from marvin). Pushing the `vX.Y.Z` tag starts `image-publish.yml`, which builds, smoke-tests and
  pushes `ghcr.io/weatheredscientist/weewx-rtldavis:vX.Y.Z-arm64`. Then, from the laptop,
  `scripts/join_multiarch.sh vX.Y.Z --expect-amd64 <prod's image ID>` (a dry run) and, after the
  owner's go in chat, the same with `--apply`. That creates `:vX.Y.Z` with both platforms. If the
  arm64 run failed, `--amd64-only` publishes amd64 alone. `:latest` moves after prod proof and the owner's
  go, only with `scripts/move_latest.sh vX.Y.Z` (dry run, then `--apply`), never a typed command.
- **Start of session:** `git fetch && git status`. **End:** `git status` shows *up to date*.
- **Commit without asking**, after the token-pattern grep (§Secrets). **Merge your own PR into `dev` without
  asking** once all its required checks pass; a red or missing check, or an owner's "wait", means ask.
  **Ask before every push**, and say what it contains. Also ask before a promotion to `main`, a release, a
  Docker Hub change or a deploy. One question may cover "push, open the PR and merge when green"
  (owner, 2026-12-23, OPS-DEC-0308, ops#570).
- Commit messages: imperative subject, session tag where useful; end with a
  `Co-Authored-By: Claude <model> <noreply@anthropic.com>` trailer naming whichever model is
  actually running the session. **Never hardcode a specific model name here** — found stale at S77
  (this line still said `Opus 4.8` while the session running was Sonnet 5), the same
  bump-in-anticipation-not-at-the-event trap as `soak_check.sh`'s `EXPECT_IMAGE` (ops#147 item 6).
- Remote note: origin is the lowercase URL; GitHub redirects to canonical `WeatheredScientist/`
  (backlogged to fix).
- **⚠️ `Closes #N` / `Fixes #N` DO NOT WORK on this repo's normal flow.** GitHub auto-closes only on
  a merge to the **default branch**, which here is `main` — and `main` advances only at a
  prod-baseline release, typically weeks behind. Work merged to `dev` with a `Closes #N` trailer
  leaves the issue **open indefinitely**, and the trailer reads to everyone (including the next
  session) as though it were handled. Found S68d, having done exactly that to #147 and then written
  "✅ #147 closed" into `BOOT.md`. **Close the issue explicitly** (`gh issue close N -c "landed in
  PR #M"`) once the PR merges, or say "addressed in #M" and leave it open on purpose. Keep the
  trailer only as a cross-reference, never as the mechanism.

## Transient prod state (DEC-0079)

- This repo opts into the ops-wide `.claude/transient-state` convention (ops#113): a tracked,
  one-line-per-entry file — `<revert-by-epoch> <tracking-ref> <description>` — for anything
  intentionally put into a non-default, reversible mode (a debug flag, a verbose log level) with
  a planned revert. SessionStart surfaces overdue entries; **deleting the line is the whole close
  mechanism**, nothing to fall out of sync with reality.
- `.claude/` is locally gitignored (`.git/info/exclude`); this file and `settings.json` are the
  two force-added (`git add -f`) exceptions that stay tracked despite that.

## Secrets (the public-repo rule — DEC-0012)

- **The repo is PUBLIC.** `weewx.conf`, `monitor.env`, `proxy.env`, anything with a credential →
  **never** committed. They are gitignored; committed source carries `YOUR_*` placeholders.
- **Show every secret found before scrubbing** (so the owner can rotate), then scrub on the NAS so
  plaintext values never enter a local file or an LLM prompt.
- **Token-pattern grep before every commit** — over the staged diff and the whole tracked tree.
  Also sweep for personal identifiers: the WU PWS id, place names, coordinates, the org name, the
  NAS IP/user (the exact patterns live in gitignored `scripts/.identifiers`).
- **After any change to `scripts/check_secrets.sh`, run `bash scripts/scan_history.sh`** (about
  2.5 minutes; needs the gitignored `scripts/.identifiers`, so run it in the main checkout or copy
  the list into a worktree). It runs the whole gate over every blob in history and prints only
  `SECRET-SCAN:` headers. Exit 0 means history matches `scripts/history_scan_known.txt`; 1 is a
  new finding to triage before the change merges; 3 means a known finding vanished and the gate
  has gone blind (DEC-0212). A search for the spelling you just fixed proves nothing about the
  rest. DEC-0076 and DEC-0084 both claimed "never leaked" that way.
- **A redacting printer fingerprints every value-like token, whatever its length** (hash prefix plus
  length). Never a length floor: short tokens such as four-letter app-password groups are the ones
  that slip under one (S153).
- **Never paste a live secret into an LLM chat.** Treat anything that reaches a prompt as compromised;
  rotate it server-side. `gh`/SSH creds live in the OS keychain — an assistant runs `gh`/`git`/`scp`
  against that auth and never needs the raw value.

## Python / validation (DEC-0015)

- Before considering `.py` work done, run these three **from the repo venv** (as applicable).
  Enforced by `.pre-commit-config.yaml` + CI:

  ```
  .venv/bin/python -m ruff check .
  .venv/bin/python -m pytest
  .venv/bin/python -m mypy --ignore-missing-imports --no-strict-optional --explicit-package-bases $(git ls-files '*.py')
  ```

  **`.venv/bin/python` is the only interpreter on this box that has the tooling** (verified S59).
  Neither of the obvious alternatives works: bare `python` is a pyenv shim (3.12.12) and `python3`
  is Homebrew 3.14 — **both lack pytest, mypy and ruff entirely**, so following a bare
  `python -m pytest` gets you `No module named pytest`, not a green gate. pre-commit and CI supply
  their own environments and are unaffected.

  **mypy needs the flags and the file list spelled out**: this repo has no mypy config at all (no
  `pyproject.toml`, no `mypy.ini`, no `setup.cfg` — only `ruff.toml`), so a bare `python -m mypy`
  exits `Missing target module, package, files, or command`. `--explicit-package-bases` is there because every extension's installer
  must be named `install.py` (`extensions/loopjson/`, `extensions/influx/`); without it mypy reports
  the duplicate module name and stops (DEC-0219). The invocation above is what
  `.pre-commit-config.yaml` passes, and it reproduces CI locally.

  **`ruff format` is NOT a gate — do not run it (DEC-0027).** It was listed here as one until S59.
  It would reformat 30 of 33 files against the deliberate column alignment DEC-0027 exists to
  protect. The same contradiction reached `.pre-commit-config.yaml` and was removed there at S43;
  this line was the surviving copy.

  *(Secret gate, standalone: `bash scripts/check_secrets.sh`. **It prints nothing and exits 0 on a
  clean pass — and also exits 0 with `SECRET-SCAN: nothing to scan` when no files are staged.**
  Those look alike and are not alike: the second scanned nothing. `git add` first, then scan, and
  positive-control any clean result by staging a planted payload — DEC-0039/DEC-0045.)*
- **A local `pre-commit run mypy --all-files` "Passed" is not proof CI will pass.** mypy's
  incremental cache (`.mypy_cache/`, gitignored) persists between runs and can silently mask real
  errors on files nothing else touched (S49, issue #67 follow-up: a stale cache hid 2 real errors
  in `tests/test_reception_pct.py` that CI's cache-free run caught immediately). Before trusting a
  local "0 errors" result — especially right before opening/merging a PR — `rm -rf .mypy_cache`
  first.
- **`git ls-files` lists TRACKED files only, so the mypy gate silently skips anything new until
  you `git add` it.** Measured S76: the gate printed `Success: no issues found in 42 source files`
  while checking **neither** of the session's two new files; staging them first turned the same
  command into `44 source files` and **5 real errors**. The failure is silent in the worst way —
  the count is the only tell, and nobody reads the count. **`git add` first, then run the gate**
  (the same ordering the secret gate already requires, and for the same reason). A green gate that
  skipped the file you just wrote is the S67 failure class in one line: a signal resting on
  evidence about something other than what you were asking (DEC-0083, ops#147).
- Follow the WeeWX `RESTThread` pattern for uploaders (DEC-0007); honest nulls on rejection,
  never stale substitution (DEC-0006).

## RF testing (PRINCIPLES §3)

- Tune from **averaged sweeps over meaningful windows** (24 h+), not single short samples. Short
  windows mislead (see BACKLOG RF findings). Scripts live in `ops/`; result CSVs are gitignored.
