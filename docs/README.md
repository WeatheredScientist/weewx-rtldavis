# Documentation

New here? Start with the [quick start](QUICKSTART.md). Most of this folder is the maintainer's own records, and you
don't need them to run or change the code.

## Using it

| Page | What it covers |
|---|---|
| [Quick start](QUICKSTART.md) | From an empty Linux computer to a running station, and what to do when something is wrong |
| [Deploying](DEPLOY.md) | Running it as a system service, on a NAS, and the monitor |
| [Interfaces](INTERFACES.md) | The data it produces: the live JSON feed, InfluxDB and the database columns |
| [Changes from upstream](../CHANGES-FROM-UPSTREAM.md) | Every difference from the original rtldavis driver and uploaders, and why |
| Extensions: [loopjson](../extensions/loopjson/README.md), [influx](../extensions/influx/README.md), [readingqc](../extensions/readingqc/README.md), [loopmqtt](../extensions/loopmqtt/README.md) | The parts that work with any WeeWX driver, without the Docker image |
| [Contract checker](../contract/README.md) | Checking a feed, or a program that reads one, against the specification |

## Contributing

| Page | What it covers |
|---|---|
| [Contributing](../CONTRIBUTING.md) and [security](../SECURITY.md) | How to propose a change; how to report a security problem |
| [Conventions](CONVENTIONS.md) | The checks to run, exactly as CI runs them |
| [Architecture](ARCHITECTURE.md) | How a radio packet becomes a WeeWX record |
| [Principles](PRINCIPLES.md) | What the project will and won't trade away |
| [RTL-SDR V4 and dongle pinning](RTLSDR-V4-AND-PINNING.md) | Which dongles work, and running more than one |

## Maintainer's records

They describe one station and the computers it runs on, and are public so that the reasons behind the code can be
followed. Code comments cite them by number: `DEC-0123` is a decision and `ERR-0012` a data error.

| Record | What it holds |
|---|---|
| [Decisions](DECISIONS.md) | One row per decision. Full texts: [1 to 99](DECISIONS-0001-0099.md), [100 to 199](DECISIONS-0100-0199.md), [200 on](DECISIONS-0200-0299.md) |
| [Data errata](DATA_ERRATA.md) | Wrong readings that were found in this station's data, and how each was corrected |
| [Roadmap](ROADMAP.md), [closed items](ROADMAP-ARCHIVE.md) and [backlog](../BACKLOG.md) | What is planned, done and parked |
| [Changelog](../CHANGELOG.md), older: [S100 on](CHANGELOG-ARCHIVE-S100-ON.md), [up to S99](CHANGELOG-ARCHIVE-TO-S99.md) | What each work session changed. For what a version changes, read the [release notes](https://github.com/WeatheredScientist/weewx-rtldavis/releases) |
| [Gotchas](GOTCHAS.md) | Traps that cost time once |
| [Upstream threads](UPSTREAM-THREADS.md) | Open conversations with the projects this one builds on |

**Designs and research in use:** [matching a Davis console](DAVIS-PARITY-DESIGN.md) ·
[Raspberry Pi test bed](PI4-TESTBED-DESIGN.md) · [why a packet was missed](MISS-CAUSE-DESIGN.md) ·
[records across a restart](RESTART-REFILL-DESIGN.md) · [bad-reading checks](PORTABLE-QC-DESIGN.md) ·
[MQTT output](MQTT-OUTPUT-DESIGN.md) · [the feed's contract](LOOPJSON-1.2-DESIGN.md) ·
[wind gust checks](WINDGUST-PLAUSIBILITY-DESIGN.md) · [rain limit](RAIN-CAP-DESIGN.md) ·
[decoder exit](DECODER-EXIT-DESIGN.md) · [weather stations people use](STATION-LANDSCAPE-RESEARCH.md) ·
[outage runbook](LIFEBOAT-RUNBOOK.md)

**Finished or retired, kept as a record:** [install research](INSTALL-RESEARCH.md) ·
[interfaces audit](INTERFACES-AUDIT-S197.md) · code reviews [S24](CODE_REVIEW_S24.md), [S145](CODE_REVIEW_S145.md) and
[S192](CODE_REVIEW_S192.md) · [governance assessment](ASSESSMENT.md) · [InfluxDB move](INFLUXDB-MIGRATION.md) ·
[wind gust column](WINDGUST10-MIGRATION.md) and [its backfill](ERR0013-GUST10-BACKFILL-DESIGN.md) ·
[the 12-14 restart](RESTART-1214-RUNBOOK.md) · [Windows test receiver](ZAPHOD-DEV-RECEIVER-DESIGN.md), never built ·
[old handoffs](handoffs/)

At the top of the repository, `BOOT.md`, `CONSTANTS.md`, `MANIFEST.md`, `CLAUDE.md` and `AGENTS.md` are working notes for
the maintainer and the AI coding agents used on the project. `ops/` holds the maintainer's own scripts.
