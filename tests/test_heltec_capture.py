"""Offline tests for ops/heltec_capture.py, which saves the Heltec board's packet lines.

A capture that saves nothing, or saves without the Pi's clock, leaves a hole in the board's
side of the comparison that nobody sees until the readout (docs/PI4-TESTBED-DESIGN.md §11).
A small HTTP server on localhost stands in for the board.

POSITIVE CONTROL (DEC-0045): test_control_digest_login_is_really_checked. The stand-in board
refuses a wrong password, so the passing login test is a real HTTP Digest exchange.
"""

import hashlib
import http.server
import threading
import time

import pytest

import ab_adapt
import heltec_capture as hc

TRACE = ("# Universal Weather Node - radio trace (diagnostic file)\n"
         "# Firmware:        4.1.17\n"
         "# Uptime:          1000 s\n"
         "      900.040 20:15:00 Davis   DV 900.000 ch12 911.4150 MHz -33.0k -54 dBm ok id5 temp"
         " | E4 01 BD 56 01 0E D1 0E FF FF | air 27 80 BD 6A 80 70 8B 70 FF FF | locked\n")
PASSWORD = "correct horse"


def _md5(s):
    return hashlib.md5(s.encode()).hexdigest()


class Board(http.server.BaseHTTPRequestHandler):
    pages: dict = {}
    password = None
    seen: list = []

    def log_message(self, *a):
        pass

    def do_GET(self):
        Board.seen.append(self.path)
        if Board.password is not None and not self._authorized():
            self.send_response(401)
            self.send_header("WWW-Authenticate",
                             'Digest realm="uwn", qop="auth", nonce="abc123", opaque="x"')
            self.end_headers()
            return
        body = Board.pages.get(self.path)
        if body is None:
            self.send_response(404)
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _authorized(self):
        h = self.headers.get("Authorization", "")
        if not h.startswith("Digest "):
            return False
        f = dict(p.strip().split("=", 1) for p in h[7:].split(","))
        f = {k: v.strip('"') for k, v in f.items()}
        ha1 = _md5("admin:uwn:" + Board.password)
        ha2 = _md5("GET:" + f.get("uri", ""))
        want = _md5(":".join([ha1, f.get("nonce", ""), f.get("nc", ""), f.get("cnonce", ""),
                              f.get("qop", ""), ha2]))
        return f.get("username") == "admin" and f.get("response") == want


@pytest.fixture
def board():
    Board.pages, Board.password, Board.seen = {}, None, []
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Board)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield "127.0.0.1:%d" % srv.server_address[1]
    srv.shutdown()
    srv.server_close()


def _saved(out):
    return sorted(p for p in out.iterdir() if p.name.startswith("uwn-"))


def test_saves_the_trace_under_the_pis_clock(board, tmp_path, capsys):
    Board.pages = {"/api/rf/trace": TRACE.encode()}
    t0 = time.time()
    assert hc.main(["--host", board, "--out-dir", str(tmp_path / "cap")]) == 0
    (f,) = _saved(tmp_path / "cap")
    lines = f.read_text().splitlines(keepends=True)
    m = ab_adapt.CAPTURE.match(lines[0])
    assert m and t0 - 1 <= float(m.group(1)) <= float(m.group(2)) <= time.time() + 1
    assert "path=/api/rf/trace bytes=%d" % len(TRACE) in lines[0]
    assert "".join(lines[1:]) == TRACE
    assert not list((tmp_path / "cap").glob("*.part"))
    # What it saves is what the adapter reads.
    got = ab_adapt.parse_board([(f.name, lines)])
    assert [fr.hex for fr in got.frames] == ["E401BD56010ED10E"]


def test_older_firmware_path_is_the_fallback(board, tmp_path):
    Board.pages = {"/api/davis/log": TRACE.encode()}
    assert hc.main(["--host", board, "--out-dir", str(tmp_path)]) == 0
    assert Board.seen == ["/api/rf/trace", "/api/davis/log"]
    assert "path=/api/davis/log" in _saved(tmp_path)[0].read_text().splitlines()[0]


def test_no_answer_or_an_empty_one_is_a_logged_failure_and_saves_nothing(board, tmp_path, capsys):
    assert hc.main(["--host", board, "--out-dir", str(tmp_path)]) == 1          # 404 on both
    Board.pages = {"/api/rf/trace": b"\n"}
    assert hc.main(["--host", board, "--out-dir", str(tmp_path)]) == 1
    assert hc.main(["--host", "127.0.0.1:1", "--out-dir", str(tmp_path)]) == 1  # nothing listens
    assert not _saved(tmp_path)
    assert len((tmp_path / "errors.log").read_text().splitlines()) == 3


def test_digest_login_with_the_password_file(board, tmp_path, capsys):
    Board.pages, Board.password = {"/api/rf/trace": TRACE.encode()}, PASSWORD
    pw = tmp_path / "pass"
    pw.write_text(PASSWORD + "\n")
    assert hc.main(["--host", board, "--out-dir", str(tmp_path / "cap"),
                    "--password-file", str(pw)]) == 0
    assert len(_saved(tmp_path / "cap")) == 1
    out = capsys.readouterr()
    assert PASSWORD not in out.out + out.err
    assert PASSWORD not in _saved(tmp_path / "cap")[0].read_text()


def test_control_digest_login_is_really_checked(board, tmp_path, capsys):
    Board.pages, Board.password = {"/api/rf/trace": TRACE.encode()}, PASSWORD
    pw = tmp_path / "pass"
    pw.write_text("wrong\n")
    assert hc.main(["--host", board, "--out-dir", str(tmp_path / "cap"),
                    "--password-file", str(pw)]) == 1
    assert hc.main(["--host", board, "--out-dir", str(tmp_path / "cap")]) == 1   # no password
    assert not _saved(tmp_path / "cap")
    assert "wrong" not in capsys.readouterr().err


def test_missing_password_file_is_a_usage_error(board, tmp_path):
    assert hc.main(["--host", board, "--out-dir", str(tmp_path),
                    "--password-file", str(tmp_path / "nope")]) == 2
