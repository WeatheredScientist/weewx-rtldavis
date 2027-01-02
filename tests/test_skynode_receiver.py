"""The sky node's receiver (skynode/receiver.py, DEC-0283), alone and with the node's own logic."""

import http.client
import json
import os
import subprocess
import sys
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest
from skynode_tools import Node

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skynode"))
import receiver  # noqa: E402 - the folder is put on the path just above

KEY = b"k" * 32
START = 1_800_000_000.0         # 2027-01-15 08:00:00 UTC
SETUP = {"part": "MLX90614ESF-BCC", "view_deg": 35, "emissivity": 1.0, "tilt_deg": 10, "spot": "test"}


class Clock:
    def __init__(self, now=START):
        self.now = now

    def __call__(self):
        return self.now


def message(**changes):
    base = {"v": 1, "node": "sky1", "boot": 7, "t": 600,
            "sky": [[1, 0, 12657, 13657], [2, 60, 12658, 13657]], "strikes": [], "st": {"mv": 4000}, "cfg": {"fw": "0"}}
    return {**base, **changes}


def rows(folder, kind=None):
    found = []
    for path in sorted(Path(folder).glob("sky-*.jsonl")):
        found += [json.loads(line) for line in path.read_text().splitlines() if line]
    return [r for r in found if kind in (None, r["kind"])]


@pytest.fixture
def store(tmp_path):
    return receiver.Store(tmp_path, Clock())


def test_a_reading_is_stored_raw_and_converted(store, tmp_path):
    assert store.take(receiver.check(message())) == (2, 0)
    first = rows(tmp_path, "sky")[0]
    assert (first["sky_c"], first["sensor_c"], first["err"]) == (-20.01, -0.01, None)
    assert (first["sky_raw"], first["sensor_raw"]) == (12657, 13657)
    assert first["time"] == START - 600


@pytest.mark.parametrize("raw,err", [(0xFFFF, "no_answer"), (0x8123, "sensor_error")])
def test_no_reading_is_null_and_says_why(store, tmp_path, raw, err):
    store.take(receiver.check(message(sky=[[1, 0, raw, 13657]])))
    row = rows(tmp_path, "sky")[0]
    assert row["sky_c"] is None and row["err"] == err and row["sensor_c"] == -0.01


def test_a_repeated_message_is_stored_once(store, tmp_path):
    store.take(receiver.check(message()))
    store.take(receiver.check(message(t=700, sky=[[2, 60, 1, 1], [3, 660, 1, 1]])))
    assert [r["n"] for r in rows(tmp_path, "sky")] == [1, 2, 3]


def test_it_remembers_across_its_own_restart(store, tmp_path):
    store.take(receiver.check(message(strikes=[[1, 5, 12, 99, 0]])))
    again = receiver.Store(tmp_path, Clock(START + 60))
    assert again.take(receiver.check(message(t=660, strikes=[[1, 5, 12, 99, 0]]))) == (2, 1)
    assert len(rows(tmp_path, "sky")) == 2 and len(rows(tmp_path, "strike")) == 1


def test_a_new_power_up_starts_its_own_numbers(store, tmp_path):
    store.take(receiver.check(message()))
    store.take(receiver.check(message(boot=8)))
    assert [(r["boot"], r["n"]) for r in rows(tmp_path, "sky")] == [(7, 1), (7, 2), (8, 1), (8, 2)]


def test_a_torn_line_does_not_spoil_the_next(store, tmp_path, capsys):
    store.take(receiver.check(message()))
    path = next(tmp_path.glob("*.jsonl"))
    with path.open("a") as out:
        out.write('{"kind":"sky","node":"sk')
    again = receiver.Store(tmp_path, Clock(START))
    assert "cannot be read" in capsys.readouterr().err
    again.take(receiver.check(message(t=700, sky=[[3, 660, 1, 1]])))
    lines = path.read_text().splitlines()
    assert json.loads(lines[-2])["n"] == 3


def test_a_full_disk_stores_nothing_and_says_so(store, tmp_path, monkeypatch):
    store.take(receiver.check(message()))
    before = next(tmp_path.glob("*.jsonl")).read_bytes()

    def full(_):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(receiver.os, "fsync", full)
    with pytest.raises(OSError):
        store.take(receiver.check(message(t=700, sky=[[3, 660, 1, 1]])))
    assert next(tmp_path.glob("*.jsonl")).read_bytes() == before
    monkeypatch.undo()
    assert store.take(receiver.check(message(t=701, sky=[[3, 660, 1, 1]]))) == (3, 0)


def test_the_setup_is_written_when_it_changes_only(store, tmp_path):
    store.note_setup(SETUP)
    receiver.Store(tmp_path, Clock()).note_setup(SETUP)
    receiver.Store(tmp_path, Clock()).note_setup({**SETUP, "tilt_deg": 12})
    assert [r["setup"]["tilt_deg"] for r in rows(tmp_path, "setup")] == [10, 12]


def test_a_slow_node_clock_is_corrected_after_an_outage():
    clock = receiver.NodeClock()
    clock.add(600, START)
    clock.add(600 + 36000, START + 36000 * 1.03)        # its count ran 3% slow for ten hours
    assert clock.time_of(600 + 18000) == round(START + 18000 * 1.03)
    clock.add(700, START + 99999)                       # an old message again: ignored
    assert clock.time_of(600) == START
    assert clock.time_of(36660) == round(START + 36000 * 1.03 + 60)


def test_a_jump_of_our_own_clock_is_not_spread_over_the_readings():
    clock = receiver.NodeClock()
    clock.add(600, START)
    clock.add(1200, START + 600 + 86400)
    assert clock.time_of(1140) == START + 540 + 86400


@pytest.mark.parametrize("changes", [
    {"v": 2}, {"node": "../x"}, {"node": "x" * 17}, {"boot": 0}, {"boot": True}, {"t": -1}, {"t": 1.5},
    {"sky": None}, {"sky": [[1, 0, 1]]}, {"sky": [[2, 0, 1, 1], [1, 0, 1, 1]]}, {"sky": [[1, 601, 1, 1]]},
    {"sky": [[1, 0, 70000, 1]]}, {"sky": [[1, 0, "1", 1]]}, {"strikes": [[1, 0, 64, 1, 0]]},
    {"strikes": [[1, 0, 1, 1, 2]]}, {"st": []}, {"st": {"a": {"b": 1}}}, {"cfg": {"a": "x" * 65}},
])
def test_a_wrong_message_is_refused(changes):
    with pytest.raises(receiver.BadMessage):
        receiver.check(message(**changes))


@pytest.mark.parametrize("code,km,note", [(1, 0, "overhead"), (12, 12, None), (63, None, "out_of_range"), (0, None, "unknown")])
def test_the_distance_codes(code, km, note):
    assert receiver.distance(code) == (km, note)


# ---------------------------------------------------------------- over the network

@pytest.fixture
def server(tmp_path):
    clock = Clock()
    store = receiver.Store(tmp_path, clock)
    http_server = ThreadingHTTPServer(("127.0.0.1", 0), receiver.make_handler(store, KEY))
    thread = threading.Thread(target=http_server.serve_forever, daemon=True)
    thread.start()
    yield http_server.server_port, clock, tmp_path
    http_server.shutdown()
    http_server.server_close()


def post(port, body, key=KEY, path=receiver.PATH, headers=None):
    link = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        link.request("POST", path, body, {"X-Signature": receiver.sign(key, body)} if headers is None else headers)
        answer = link.getresponse()
        return answer.status, answer.read().decode().strip()
    finally:
        link.close()


def test_a_signed_message_gets_its_ok(server):
    port, _, folder = server
    assert post(port, json.dumps(message()).encode()) == (200, "ok 7 2 0")
    assert len(rows(folder, "sky")) == 2


def test_everything_else_is_refused_and_nothing_is_written(server, capsys):
    port, _, folder = server
    body = json.dumps(message()).encode()
    assert post(port, body, key=b"x" * 32)[0] == 401
    assert post(port, body, headers={})[0] == 401
    assert post(port, body, path="/")[0] == 404
    assert post(port, b"x" * (receiver.MAX_BODY + 1))[0] == 413
    assert post(port, b"{")[0] == 400
    assert post(port, b"[" * 20000)[0] == 400
    assert post(port, b"", headers={"Content-Length": "-5"})[0] == 411
    assert rows(folder) == []
    assert KEY.decode() not in capsys.readouterr().err


def test_a_day_with_outages_loses_and_repeats_nothing(server):
    """The node's own logic against the real receiver, with a node clock that runs 2% fast."""
    port, clock, folder = server
    node = Node(boot=4000000001)
    speed = 1.02
    down = ((3 * 3600, 9 * 3600), (15 * 3600, 15 * 3600 + 1500))    # by the node's count
    lost_answer_every = 7
    strikes = {5000: 12, 5030: 10, 40000: 63}
    truth, now, attempts = {}, 0, 0

    def connect():
        nonlocal attempts
        attempts += 1
        node("begin", now)
        if any(a <= now < b for a, b in down):
            return node("end", now, 0)
        for _ in range(8):
            body = node("message", now).encode()
            status, answer = post(port, body)
            assert status == 200
            if attempts % lost_answer_every == 0:
                return node("end", now, 0)          # stored, but the node never hears it
            ok, left, strikes_left = node("taken", answer).split()
            assert ok == "1"
            if (left, strikes_left) == ("0", "0"):
                break
        return node("end", now, 1)

    while now < 86400:
        clock.now = START + now / speed
        for t in [t for t in strikes if t <= now]:
            node("strike", now, strikes.pop(t), 1000, 0)
        if node.due(now)[0]:
            node("sky", now, 12000 + len(truth) % 900, 13657)
            truth[len(truth) + 1] = (clock.now, 12000 + len(truth) % 900)
        if node.due(now)[1]:
            connect()
        nap = node.due(now)[2]
        next_strike = min([t - now for t in strikes if t > now], default=nap)
        now += min(nap, next_strike)
    clock.now = START + now / speed
    connect()
    node.close()

    got = rows(folder, "sky")
    assert [r["n"] for r in got] == list(range(1, len(truth) + 1)) and len(truth) == 1440
    assert [r["sky_raw"] for r in got] == [raw for _, raw in truth.values()]
    assert max(abs(r["time"] - truth[r["n"]][0]) for r in got) <= 3
    assert [(r["km"], r["note"]) for r in rows(folder, "strike")] == [(12, None), (10, None), (None, "out_of_range")]


# ---------------------------------------------------------------- starting it

def run(*args):
    return subprocess.run([sys.executable, str(ROOT / "skynode" / "receiver.py"), *map(str, args)],
                          capture_output=True, text=True, timeout=20)


def test_it_does_not_start_without_a_private_key_and_a_setup(tmp_path):
    key, setup = tmp_path / "key", tmp_path / "setup.json"
    key.write_text("k" * 32)
    setup.write_text(json.dumps(SETUP))
    args = ("--dir", tmp_path / "data", "--key-file", key, "--setup", setup)
    os.chmod(key, 0o644)
    assert "chmod 600" in run(*args).stderr
    os.chmod(key, 0o600)
    key.write_text("short")
    assert "at least 32" in run(*args).stderr
    key.write_text("k" * 32)
    setup.write_text(json.dumps({**SETUP, "spot": ""}))
    assert "fill in spot" in run(*args).stderr
    setup.write_text("{")
    assert "not JSON" in run(*args).stderr
    assert not (tmp_path / "data").exists()
