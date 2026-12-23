# SPDX-License-Identifier: GPL-3.0-or-later
"""scripts/move_latest.sh moves Docker Hub's :latest, and nothing else."""
import json
import os
import pathlib
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "move_latest.sh"
HUB = "docker.io/weatheredscientist/weewx-rtldavis"
INDEX = "application/vnd.oci.image.index.v1+json"
OLD, NEW = "sha256:" + "a" * 64, "sha256:" + "b" * 64

# Tags live in a JSON file; `create` copies a digest onto a tag, as the registry does.
STUB = '''#!/usr/bin/env python3
import json, os, sys
state_path, log_path = os.environ["STUB_STATE"], os.environ["STUB_LOG"]
state = json.load(open(state_path))
args = sys.argv[1:]
open(log_path, "a").write(json.dumps(args) + "\\n")
if args[:3] == ["buildx", "imagetools", "inspect"]:
    if args[3] not in state["tags"]:
        sys.exit("not found: " + args[3])
    digest = state["tags"][args[3]]
    archs = state["images"][digest]
    print(json.dumps({
        "manifest": {"mediaType": "%s", "digest": digest, "manifests": [
            {"digest": digest + a, "platform": {"os": "linux", "architecture": a}} for a in archs]},
        "image": {"linux/" + a: {} for a in archs}}))
elif args[:4] == ["buildx", "imagetools", "create", "-t"]:
    if os.environ.get("STUB_CREATE") == "fail":
        sys.exit("unauthorized")
    if os.environ.get("STUB_CREATE") != "ignored":
        state["tags"][args[4]] = args[5].split("@")[1]
        json.dump(state, open(state_path, "w"))
else:
    sys.exit("unexpected docker call: %%r" %% args)
''' % INDEX


@pytest.fixture
def hub(tmp_path):
    stub = tmp_path / "bin" / "docker"
    stub.parent.mkdir()
    stub.write_text(STUB)
    stub.chmod(0o755)
    state = tmp_path / "state.json"
    log = tmp_path / "log"
    log.write_text("")
    state.write_text(json.dumps({
        "tags": {HUB + ":latest": OLD, HUB + ":v2.8.0": NEW},
        "images": {OLD: ["amd64", "arm64"], NEW: ["amd64", "arm64"]}}))

    class Hub:
        def run(self, *args, **extra):
            env = dict(os.environ, PATH="%s:%s" % (stub.parent, os.environ["PATH"]),
                       STUB_STATE=str(state), STUB_LOG=str(log), **extra)
            return subprocess.run([str(SCRIPT), *args], env=env, capture_output=True, text=True)

        def tags(self):
            return json.loads(state.read_text())["tags"]

        def pushes(self):
            calls = [json.loads(line) for line in log.read_text().splitlines()]
            return [c for c in calls if "create" in c]

        def set_archs(self, digest, archs):
            data = json.loads(state.read_text())
            data["images"][digest] = archs
            state.write_text(json.dumps(data))

    return Hub()


def test_dry_run_is_the_default_and_pushes_nothing(hub):
    r = hub.run("v2.8.0")
    assert r.returncode == 0, r.stderr
    assert "dry run only" in r.stdout
    assert hub.pushes() == []


def test_apply_moves_latest_and_creates_no_other_tag(hub):
    r = hub.run("v2.8.0", "--apply")
    assert r.returncode == 0, r.stderr
    assert hub.pushes() == [["buildx", "imagetools", "create", "-t", HUB + ":latest", HUB + "@" + NEW]]
    assert hub.tags() == {HUB + ":latest": NEW, HUB + ":v2.8.0": NEW}


def test_already_there_pushes_nothing(hub):
    assert hub.run("v2.8.0", "--apply").returncode == 0
    r = hub.run("v2.8.0", "--apply")
    assert r.returncode == 0 and "nothing to do" in r.stdout
    assert len(hub.pushes()) == 1


@pytest.mark.parametrize("version", [
    "latest", "2.8.0", "v2.8", "v2.8.0-amd64", "v2.8.0\nx", "someone/else:v2.8.0", ""])
def test_anything_but_a_release_tag_is_refused(hub, version):
    r = hub.run(version, "--apply")
    assert r.returncode == 1 and "not a release tag" in r.stderr
    assert hub.pushes() == []


@pytest.mark.parametrize("extra", [["--repo", "x/y"], ["x/y"], ["--aply"]])
def test_no_option_names_another_repo(hub, extra):
    assert hub.run("v2.8.0", "--apply", *extra).returncode == 2
    assert hub.pushes() == []


def test_the_repo_cannot_come_from_the_environment(hub):
    assert hub.run("v2.8.0", "--apply", HUB="docker.io/x/y", REPO="x/y").returncode == 0
    assert [c[4] for c in hub.pushes()] == [HUB + ":latest"]


def test_an_unpublished_release_is_refused(hub):
    r = hub.run("v9.9.9", "--apply")
    assert r.returncode == 1 and "is it published" in r.stderr
    assert hub.pushes() == []


def test_a_release_without_arm64_needs_the_flag(hub):
    hub.set_archs(NEW, ["amd64"])
    r = hub.run("v2.8.0", "--apply")
    assert r.returncode == 1 and "expected linux/amd64,linux/arm64" in r.stderr
    assert hub.pushes() == []
    assert hub.run("v2.8.0", "--apply", "--amd64-only").returncode == 0
    assert hub.tags()[HUB + ":latest"] == NEW


@pytest.mark.parametrize("mode", ["fail", "ignored"])
def test_a_move_that_did_not_happen_is_an_error(hub, mode):
    r = hub.run("v2.8.0", "--apply", STUB_CREATE=mode)
    assert r.returncode != 0
    assert "moved   " not in r.stdout
