"""Shared by the sky node's tests: build and talk to the node's logic on this computer."""

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
_built: dict = {}


def build() -> str:
    """Compile once per run. CI must have a compiler; a contributor without one skips."""
    if "path" not in _built:
        compiler = shutil.which("c++") or shutil.which("g++")
        if not compiler:
            if os.environ.get("CI"):
                raise AssertionError("no C++ compiler in CI")
            pytest.skip("no C++ compiler")
        folder = tempfile.TemporaryDirectory()
        path = os.path.join(folder.name, "node")
        done = subprocess.run(
            [compiler, "-std=c++17", "-Wall", "-Wextra", "-Werror", "-fsanitize=undefined",
             "-fno-sanitize-recover=all", "-o", path, str(ROOT / "tests" / "skynode_host.cpp")],
            capture_output=True, text=True)
        assert done.returncode == 0, done.stderr
        _built.update(path=path, folder=folder)
    return _built["path"]


class Node:
    """One powered-up node. `boot` is its number."""

    def __init__(self, boot: int = 77) -> None:
        self.process = subprocess.Popen([build()], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self("start", boot)

    def __call__(self, *words: object) -> str:
        assert self.process.stdin and self.process.stdout
        self.process.stdin.write(" ".join(str(int(w) if isinstance(w, bool) else w) for w in words) + "\n")
        self.process.stdin.flush()
        answer = self.process.stdout.readline()
        assert answer.endswith("\n"), "the node's program stopped"
        return answer[:-1]

    def due(self, now: int) -> tuple:
        sky, send, sleep = self("due", now).split()
        return sky == "1", send == "1", int(sleep)

    def close(self) -> None:
        self.process.communicate()
