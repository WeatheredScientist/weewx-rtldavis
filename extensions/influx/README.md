# weewx-influx

A WeeWX service that uploads each archive record to InfluxDB 2.x. It is `david-lutz/weewx-influx2`
(itself `matthewwall/weewx-influx`) with the fixes that file needs on a current system. It works
with any WeeWX driver and does not need the rtldavis driver or this repository's Docker image.

## Why this copy

The upstream port has not changed since 2021. As published it:

- imports `distutils`, which Python 3.12 removed, so WeeWX will not start on a current system;
- turns TLS certificate verification off for every `https` server;
- raises `AttributeError` while reporting an HTTP error from the server, hiding the reason an
  upload failed.

This version fixes those three and a few smaller things. The full list, with dates and reasons, is
in [CHANGES-FROM-UPSTREAM.md](https://github.com/WeatheredScientist/weewx-rtldavis/blob/main/CHANGES-FROM-UPSTREAM.md).
The log line `service version is 0.20+ws.N` tells you which one you are running: `0.20` is stock
upstream.

## Install

```
weectl extension install https://github.com/WeatheredScientist/weewx-rtldavis/releases/download/influx-v0.20%2Bws.5/weewx-influx-0.20+ws.5.zip
```

The extension has the same name (`influx`) as the upstream one, so installing it replaces the
upstream copy. The service class stays `user.influx.Influx` and the section stays
`[StdRESTful]` / `[[Influx]]`, so an existing configuration keeps working untouched. Restart WeeWX
afterward. The URL names a version on purpose; bump it when a new release comes out.

If you have no `[[Influx]]` section yet, the installer adds one with `replace_me` placeholders,
and the uploader stays idle until `org`, `bucket` and `token` are all filled in. Set these four:

```
[StdRESTful]
    [[Influx]]
        server_url = http://localhost:8086
        org = replace_me
        bucket = replace_me
        token = replace_me
```

A reinstall never changes a value you have set: the installer adds only the keys a section lacks.

## What changed that you might notice

- `https` servers are verified against the system CA store. If yours uses a self-signed or
  internal certificate, either add the CA to the system store or set `verify_ssl = false` in
  `[[Influx]]`. That setting is new; the upstream behavior was always "do not verify".
- Per-record messages that upstream logged at INFO are now DEBUG.
- `0.20+ws.3` removes the `lease_dir` upload yield that `ws.2` added. A config that still sets
  `lease_dir` keeps working: the key is ignored and logged once at startup, so you can delete it
  whenever convenient.
- `0.20+ws.4`: with `binding = loop`, packets that share a second no longer overwrite each other.
  Each later one is stamped one nanosecond after the one before it. Archive points are unchanged.
- `0.20+ws.5`: an archive record waits while InfluxDB does not answer (no connection, a timeout, or
  502, 503 or 504) and is sent when it does. It used to be dropped after three tries, so records
  were lost for good when the computer restarted and InfluxDB was slower to start than WeeWX. A
  point InfluxDB refuses is still dropped after `max_tries`. Records still waiting when WeeWX stops
  are not uploaded; WeeWX's own database has them.
- `0.20+ws.5`: a packet that holds none of the values you upload is skipped. It was sent as an
  empty point, which InfluxDB refuses, and held up the queue for three tries.

The InfluxDB line-protocol schema the uploader writes is described in
[INTERFACES.md section 2](https://github.com/WeatheredScientist/weewx-rtldavis/blob/main/docs/INTERFACES.md#2-influxdb--archivetime-series-surface).

## License

GPL-3.0-only, which is what upstream grants (GPLv3, with no "or any later version"). The rest of
this repository is GPL-3.0-or-later; the installer is ours. The modification notice (GPLv3 section
5(a)) is at the top of `influx.py`.
