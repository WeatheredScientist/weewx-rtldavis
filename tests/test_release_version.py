"""Offline guard: everything a new user copies or downloads names the current release.

`scripts/host-setup.sh` kept RELEASE="v2.4.0" through v2.5.0, v2.6.0 and v2.7.0, so the script
attached to each of those releases installed v2.4.0's compose file and image. The version was
bumped by hand, file by file, and nothing compared the files.

The Dockerfile's header is the reference: image-publish.yml refuses to build a tag it does not name.
Sentences like "needs v2.5.0 or newer" are history, not pins, and are not checked.

Run:  python3 -m pytest tests/ (pytest only)
"""
import glob
import os
import re

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Every place that must name the release, and how often. A new pin is caught by the sweep below.
PINS = [
    ("scripts/host-setup.sh", r'^RELEASE="(v[\d.]+)"$', 1),
    ("docker-compose.yml", r"^\s*image: weatheredscientist/weewx-rtldavis:(\S+)$", 1),
    ("examples/systemd/weewx-rtldavis.service", r"weatheredscientist/weewx-rtldavis:(\S+)", 1),
    ("examples/systemd/weewx-rtldavis.service", r"^#\s+(v[\d.]+)\s+the image tag you want$", 1),
    ("README.md", r"releases/download/([^/]+)/host-setup\.sh", 1),
    ("README.md", r"^\| Image tag \| `(v[\d.]+)` \|", 1),
    ("docs/QUICKSTART.md", r"releases/download/([^/]+)/host-setup\.sh", 1),
    ("docs/DEPLOY.md", r"weatheredscientist/weewx-rtldavis:(\S+)", 1),
]

SWEPT = ["README.md", "SECURITY.md", "CONTRIBUTING.md", "AGENTS.md", "docker-compose.yml",
         ".env.example", "docs/QUICKSTART.md", "docs/DEPLOY.md", "scripts/host-setup.sh",
         "examples/**/*", "extensions/*/README.md"]
# An image reference or an image release's download link; an untagged image means :latest.
IMAGE = re.compile(r"(?<![\w./])weatheredscientist/weewx-rtldavis(?::([\w.-]+)|(?=\s|$))")
DOWNLOAD = re.compile(r"weewx-rtldavis/releases/download/(v[\d.]+)/")


def _read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        return f.read()


def _release():
    m = re.search(r"^# weewx-rtldavis (v\d+\.\d+\.\d+)$", _read("Dockerfile"), re.M)
    assert m, "the Dockerfile header names no release"
    return m.group(1)


def _stale(text, release):
    found = [m.group(1) or "untagged" for m in IMAGE.finditer(text)]
    found += [m.group(1) for m in DOWNLOAD.finditer(text)]
    return [v for v in found if v != release]


@pytest.mark.parametrize("path,pattern,count", PINS)
def test_pin_names_the_release(path, pattern, count):
    found = re.findall(pattern, _read(path), re.M)
    assert len(found) == count, "%s: expected %d pin(s), found %r" % (path, count, found)
    assert set(found) == {_release()}, "%s names %r, the release is %s" % (path, found, _release())


def test_no_other_pin_is_stale():
    files = [p for g in SWEPT for p in glob.glob(os.path.join(ROOT, g), recursive=True)
             if os.path.isfile(p)]
    assert len(files) >= 10, files
    bad = {os.path.relpath(p, ROOT): _stale(_read(p), _release()) for p in files}
    assert not {p: v for p, v in bad.items() if v}


def test_the_sweep_sees_a_stale_pin():
    """POSITIVE CONTROL for the sweep."""
    text = ("docker run weatheredscientist/weewx-rtldavis\n"
            "image: weatheredscientist/weewx-rtldavis:v1.0.0\n"
            "https://github.com/WeatheredScientist/weewx-rtldavis/releases/download/v1.1.0/x\n"
            "image: weatheredscientist/weewx-rtldavis:v9.9.9\n")
    assert _stale(text, "v9.9.9") == ["untagged", "v1.0.0", "v1.1.0"]


def test_docs_name_the_driver_and_weewx_the_image_carries():
    driver = re.search(r"^DRIVER_VERSION = ['\"]([^'\"]+)", _read("rtldavis.py"), re.M).group(1)
    assert "| Driver | `%s` |" % driver in _read("README.md")
    assert "`driver version is %s " % driver in _read("docs/QUICKSTART.md")
    weewx = re.search(r"^weewx==(\d+\.\d+)", _read("requirements.txt"), re.M).group(1)
    assert "and WeeWX %s." % weewx in _read("README.md")
