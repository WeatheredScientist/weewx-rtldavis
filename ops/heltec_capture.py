#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Save the Heltec board's packet lines to a file on the Pi, with the Pi's clock (DEC-0261).

WHY THIS EXISTS
---------------
`docs/PI4-TESTBED-DESIGN.md` §11 scores a Heltec V4 board running Universal Weather Node frame
by frame against prod. In Davis mode the board keeps only its newest 256 KB of receiver lines,
by estimate a little under an hour, and stamps them with its uptime. A systemd timer runs this
script every 15 minutes (`ops/heltec-capture.timer`): it downloads the lines and writes them to
a new file whose first line holds the Pi's clock just before and just after the request.
`ops/ab_adapt.py heltec` turns the saved files into frames and drops the overlap between them.

It reads from the board and writes to the Pi. It changes nothing on the board and reaches
nothing else.

USAGE (on the Pi)
-----------------
  heltec_capture.py --host <board's address> --out-dir /var/lib/heltec-capture \
                    --password-file /etc/heltec-capture.pass

The board asks for its admin password (HTTP Digest, user `admin`). The owner puts it in a file
only root can read; it is never an argument, never printed and never in this repo. The saved
files hold the IDs and readings of every sensor in range, neighbors' included, so they stay on
the Pi and are never committed.

The lines are at `/api/rf/trace` in current firmware and were at `/api/davis/log` before; the
first that answers is used.

EXIT
----
0 saved, 1 the board did not answer or sent nothing (one line is added to
<out-dir>/errors.log; the next run simply tries again), 2 bad arguments.
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import sys
import time
import urllib.error
import urllib.request

PATHS = ("/api/rf/trace", "/api/davis/log")
USER = "admin"
TIMEOUT_S = 60


def opener(base: str, password: str | None) -> urllib.request.OpenerDirector:
    if password is None:
        return urllib.request.build_opener()
    mgr = urllib.request.HTTPPasswordMgrWithDefaultRealm()
    mgr.add_password(None, base, USER, password)
    return urllib.request.build_opener(urllib.request.HTTPDigestAuthHandler(mgr))


def fetch(base: str, password: str | None) -> tuple[str, bytes, float, float]:
    """(path, body, Pi clock before, Pi clock after). Raises OSError if no path answers."""
    op = opener(base, password)
    last: Exception | None = None
    for path in PATHS:
        before = time.time()
        try:
            with op.open(base + path, timeout=TIMEOUT_S) as resp:
                body = resp.read()
        except urllib.error.HTTPError as e:
            last = e
            if e.code == 404:
                continue                # older or newer firmware: try the other path
            raise OSError("%s answered HTTP %d" % (path, e.code)) from e
        after = time.time()
        return path, body, before, after
    raise OSError("no packet log at %s (%s)" % (" or ".join(PATHS), last))


def save(out_dir: str, path: str, body: bytes, before: float, after: float) -> str:
    os.makedirs(out_dir, exist_ok=True)
    stamp = dt.datetime.fromtimestamp(before, dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    name = os.path.join(out_dir, "uwn-%s.txt" % stamp)
    head = "# capture: pi_before=%.3f pi_after=%.3f path=%s bytes=%d\n" % (
        before, after, path, len(body))
    tmp = name + ".part"
    with open(tmp, "wb") as fh:
        fh.write(head.encode("ascii"))
        fh.write(body)
        if not body.endswith(b"\n"):
            fh.write(b"\n")
    os.replace(tmp, name)               # a reader never sees half a file
    return name


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--host", required=True, help="the board's address on the home network")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--password-file", help="a file holding the board's admin password")
    a = ap.parse_args(argv)
    base = a.host if a.host.startswith("http") else "http://" + a.host
    password = None
    if a.password_file:
        try:
            with open(a.password_file) as fh:
                password = fh.read().strip()
        except OSError as e:
            print("heltec_capture: cannot read the password file: %s" % e.strerror, file=sys.stderr)
            return 2
    try:
        path, body, before, after = fetch(base.rstrip("/"), password)
        if not body.strip():
            raise OSError("%s answered with an empty body" % path)
    except OSError as e:
        os.makedirs(a.out_dir, exist_ok=True)
        with open(os.path.join(a.out_dir, "errors.log"), "a") as fh:
            fh.write("%s %s\n" % (dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), e))
        print("heltec_capture: %s" % e, file=sys.stderr)
        return 1
    name = save(a.out_dir, path, body, before, after)
    print("heltec_capture: saved %d bytes from %s to %s" % (len(body), path, name))
    return 0


if __name__ == "__main__":
    sys.exit(main())
