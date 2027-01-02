#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Receive the sky and lightning node's readings and append them to a file (DEC-0283).

The design is `docs/SKY-NODE-DESIGN.md`; the message format is in `skynode/README.md`. Standard
library only, Python 3.11 or later. It needs no WeeWX and no database, and it opens no connection
of its own.

USAGE
-----
  receiver.py --dir ~/sky-node/data --key-file ~/sky-node/key --setup ~/sky-node/setup.json

`--key-file` holds the secret the node signs with, at least 32 characters, readable only by you.
`--setup` says what the node cannot know about itself: a JSON object with at least `part`,
`view_deg`, `emissivity`, `tilt_deg` and `spot`. A reading whose setup was not written down cannot
be judged later, so the receiver does not start without it. Change the file and restart after every
change to the box.

WHAT IT WRITES
--------------
`<dir>/sky-YYYY-MM-DD.jsonl`, named for the UTC day of arrival, one JSON object a line. `kind` is
`sky`, `strike`, `send` or `setup`. Raw values are kept beside converted ones. A reading the
sensor did not give has a null temperature and an `err`, never a number.

It answers `ok` only after the lines are safely on the disk. The node keeps everything it has not
had an `ok` for, and sends it again, so a repeated reading is normal and is written once.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import hmac
import json
import os
import re
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable

VERSION = 1
PATH = "/v1/node"
MAX_BODY = 32 * 1024
NO_ANSWER = 0xFFFF          # the node could not read the sensor at all
SENSOR_ERROR = 0x8000       # the sensor's own error bit
SETUP_KEYS = ("part", "view_deg", "emissivity", "tilt_deg", "spot")
KEEP_ANCHORS = 500
RATE_LIMITS = (0.9, 1.1)    # the node's clock against ours; outside this one of them jumped
U32 = 0xFFFFFFFF


class BadMessage(ValueError):
    """The message is signed but does not follow the format."""


def _int(value: Any, low: int, high: int, name: str) -> int:
    # bool is an int in Python, and `true` is not a reading.
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise BadMessage(f"{name} is not a whole number from {low} to {high}")
    return value


def _rows(message: dict, name: str, width: int, most: int) -> list[list]:
    rows = message.get(name)
    if not isinstance(rows, list) or len(rows) > most:
        raise BadMessage(f"{name} is not a list of at most {most}")
    last = 0
    for row in rows:
        if not isinstance(row, list) or len(row) != width:
            raise BadMessage(f"a row of {name} does not have {width} values")
        number = _int(row[0], 1, U32, f"{name} number")
        if number <= last:
            raise BadMessage(f"{name} numbers do not rise")
        last = number
    return rows


def _flat(message: dict, name: str) -> dict:
    """A small object of plain values, passed through as it came."""
    value = message.get(name)
    if not isinstance(value, dict) or len(value) > 32:
        raise BadMessage(f"{name} is not a small object")
    for key, item in value.items():
        if not isinstance(item, (int, float, str)) or len(str(item)) > 64 or len(key) > 32:
            raise BadMessage(f"{name}.{key[:32]} is not a plain value")
    return value


def check(message: Any) -> dict:
    """Return the message if it follows the format, else raise BadMessage."""
    if not isinstance(message, dict):
        raise BadMessage("not an object")
    if message.get("v") != VERSION:
        raise BadMessage(f"version is not {VERSION}")
    node = message.get("node")
    if not isinstance(node, str) or not re.fullmatch(r"[a-z0-9-]{1,16}", node):
        raise BadMessage("bad node name")
    _int(message.get("boot"), 1, U32, "boot")
    now = _int(message.get("t"), 0, U32, "t")
    for _, t, sky, sensor in _rows(message, "sky", 4, 1000):
        _int(t, 0, now, "sky time")
        _int(sky, 0, 0xFFFF, "sky value")
        _int(sensor, 0, 0xFFFF, "sensor value")
    for _, t, km, energy, radio in _rows(message, "strikes", 5, 100):
        _int(t, 0, now, "strike time")
        _int(km, 0, 63, "strike distance")
        _int(energy, 0, 0x1FFFFF, "strike strength")
        _int(radio, 0, 1, "strike radio mark")
    _flat(message, "st")
    _flat(message, "cfg")
    return message


def celsius(raw: int) -> tuple[float | None, str | None]:
    """The sensor's raw word in degrees Celsius, or why there is no reading."""
    if raw == NO_ANSWER:
        return None, "no_answer"
    if raw & SENSOR_ERROR:
        return None, "sensor_error"
    return round(raw * 0.02 - 273.15, 2), None


def distance(code: int) -> tuple[int | None, str | None]:
    """The lightning chip's distance code in km. 63 is out of range, 1 is overhead."""
    if code == 63:
        return None, "out_of_range"
    if code == 0:
        return None, "unknown"
    return (0, "overhead") if code == 1 else (code, None)


class NodeClock:
    """Turn a node's seconds since power-up into the time of day.

    The node has no real clock, and its sleep timer can be off by some percent. Every message says
    what the node's count was when it was sent, and we know when it arrived. Two such pairs fix both
    the offset and the speed for everything between them, so after an outage of hours the readings
    still fall on the right minute.
    """

    def __init__(self) -> None:
        self.anchors: list[tuple[int, float]] = []

    def add(self, t: int, arrived: float) -> None:
        # An old message sent again carries a smaller count, and must not move the clock.
        if not self.anchors or t > self.anchors[-1][0]:
            self.anchors.append((t, arrived))
            del self.anchors[:-KEEP_ANCHORS]

    def time_of(self, t: int) -> int:
        after = next((i for i, (at, _) in enumerate(self.anchors) if at >= t), None)
        if after is None:
            at, when = self.anchors[-1]
            return round(when + (t - at))
        at, when = self.anchors[after]
        if after > 0:
            at0, when0 = self.anchors[after - 1]
            rate = (when - when0) / (at - at0)
            if RATE_LIMITS[0] <= rate <= RATE_LIMITS[1]:
                return round(when0 + (t - at0) * rate)
        return round(when - (at - t))


class Life:
    """What is known about one power-up of one node."""

    def __init__(self) -> None:
        self.clock = NodeClock()
        self.sky = 0        # the highest number stored
        self.strikes = 0


class Store:
    """The files, and what has already been written to them."""

    def __init__(self, folder: Path, now: Callable[[], float] = time.time) -> None:
        self.folder = folder
        self.now = now
        self.lock = threading.Lock()
        self.lives: dict[tuple[str, int], Life] = {}
        self.setup: dict | None = None
        folder.mkdir(parents=True, exist_ok=True)
        # Three files are enough: the node holds about 12 hours, and a day with no message has
        # no file.
        for path in sorted(folder.glob("sky-*.jsonl"))[-3:]:
            self._recall(path)

    def _life(self, node: str, boot: int) -> Life:
        return self.lives.setdefault((node, boot), Life())

    def _recall(self, path: Path) -> None:
        with path.open(encoding="utf-8", errors="replace") as lines:
            for line in lines:
                try:
                    row = json.loads(line)
                    kind = row["kind"]
                    if kind == "setup":
                        self.setup = row["setup"]
                        continue
                    life = self._life(row["node"], row["boot"])
                    if kind == "sky":
                        life.sky = max(life.sky, row["n"])
                    elif kind == "strike":
                        life.strikes = max(life.strikes, row["n"])
                    elif kind == "send":
                        life.clock.add(row["t"], row["arrived"])
                except (ValueError, KeyError, TypeError):
                    # A line cut short by a power failure. It was never acknowledged, so the node
                    # still has it.
                    print(f"{path.name}: skipped a line that cannot be read", file=sys.stderr)

    def _append(self, rows: list[dict], arrived: float) -> None:
        day = dt.datetime.fromtimestamp(arrived, dt.timezone.utc).strftime("%Y-%m-%d")
        path = self.folder / f"sky-{day}.jsonl"
        text = "".join(json.dumps(row, separators=(",", ":")) + "\n" for row in rows)
        with path.open("ab+") as out:
            size = out.seek(0, os.SEEK_END)
            if size:
                out.seek(size - 1)
                if out.read(1) != b"\n":
                    text = "\n" + text      # never join our first line to a torn one
            try:
                out.write(text.encode())
                out.flush()
                os.fsync(out.fileno())
            except OSError:
                # A full disk: take back the part that did get written, so that the repeat is
                # not a second copy.
                out.truncate(size)
                raise

    def note_setup(self, setup: dict) -> None:
        """Write the setup down if it is new."""
        with self.lock:
            if setup != self.setup:
                arrived = self.now()
                self._append([{"kind": "setup", "time": round(arrived), "setup": setup}], arrived)
                self.setup = setup

    def take(self, message: dict) -> tuple[int, int]:
        """Store what is new in a checked message. Returns the highest numbers now on disk."""
        with self.lock:
            arrived = self.now()
            node, boot = message["node"], message["boot"]
            life = self._life(node, boot)
            life.clock.add(message["t"], arrived)
            who = {"node": node, "boot": boot}
            rows: list[dict] = []
            sky, strikes = life.sky, life.strikes
            for n, t, raw, sensor_raw in message["sky"]:
                if n <= sky:
                    continue
                sky_c, err = celsius(raw)
                sensor_c, sensor_err = celsius(sensor_raw)
                rows.append({"kind": "sky", "time": life.clock.time_of(t), "sky_c": sky_c,
                             "sensor_c": sensor_c, "err": err or sensor_err, **who, "n": n, "t": t,
                             "sky_raw": raw, "sensor_raw": sensor_raw})
                sky = n
            for n, t, code, energy, radio in message["strikes"]:
                if n <= strikes:
                    continue
                km, note = distance(code)
                rows.append({"kind": "strike", "time": life.clock.time_of(t), "km": km,
                             "note": note, "energy": energy, "radio_on": bool(radio), **who,
                             "n": n, "t": t, "km_code": code})
                strikes = n
            rows.append({"kind": "send", "time": round(arrived), "arrived": round(arrived, 3), **who,
                         "t": message["t"], "st": message["st"], "cfg": message["cfg"]})
            self._append(rows, arrived)
            # Only now: a failed write must leave these readings new.
            life.sky, life.strikes = sky, strikes
            return sky, strikes


def sign(key: bytes, body: bytes) -> str:
    return hmac.new(key, body, hashlib.sha256).hexdigest()


def make_handler(store: Store, key: bytes) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        timeout = 15            # a caller that stops talking is dropped
        server_version = "skynode"
        sys_version = ""

        def _answer(self, code: int, text: str) -> None:
            body = (text + "\n").encode()
            self.send_response(code)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(body)
            self.close_connection = True

        def do_POST(self) -> None:  # noqa: N802 - the base class names it
            if self.path != PATH:
                return self._answer(404, "no")
            length = self.headers.get("Content-Length", "")
            if not re.fullmatch(r"[0-9]{1,6}", length):
                return self._answer(411, "no length")
            if int(length) > MAX_BODY:
                return self._answer(413, "too long")
            body = self.rfile.read(int(length))
            given = self.headers.get("X-Signature", "")
            if not hmac.compare_digest(sign(key, body).encode(), given.encode("latin-1", "replace")):
                return self._answer(401, "no")
            try:
                message = check(json.loads(body))
            except (ValueError, RecursionError) as error:
                print(f"refused a signed message: {error}", file=sys.stderr)
                return self._answer(400, "bad message")
            try:
                sky, strikes = store.take(message)
            except OSError as error:
                print(f"could not write: {error}", file=sys.stderr)
                return self._answer(500, "not stored")
            # One line of plain text: the node needs no JSON reader.
            return self._answer(200, f"ok {message['boot']} {sky} {strikes}")

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002 - the base class's name
            pass

    return Handler


def read_key(path: Path) -> bytes:
    if path.stat().st_mode & 0o077:
        raise SystemExit(f"{path}: others can read the key. Run: chmod 600 {path}")
    text = path.read_text(encoding="utf-8").strip()
    if len(text) < 32:
        raise SystemExit(f"{path}: the key must have at least 32 characters")
    return text.encode()


def read_setup(path: Path) -> dict:
    try:
        setup = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:
        raise SystemExit(f"{path}: not JSON: {error}") from None
    missing = [k for k in SETUP_KEYS if not isinstance(setup, dict) or setup.get(k) in (None, "")]
    if missing:
        raise SystemExit(f"{path}: fill in {', '.join(missing)}")
    return setup


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--dir", type=Path, required=True)
    parser.add_argument("--key-file", type=Path, required=True)
    parser.add_argument("--setup", type=Path, required=True)
    parser.add_argument("--bind", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8433)
    args = parser.parse_args(argv)
    try:
        key, setup = read_key(args.key_file), read_setup(args.setup)
        store = Store(args.dir)
        store.note_setup(setup)
    except OSError as error:
        raise SystemExit(str(error)) from None
    server = ThreadingHTTPServer((args.bind, args.port), make_handler(store, key))
    server.daemon_threads = True
    print(f"listening on port {server.server_port}, writing to {args.dir}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
