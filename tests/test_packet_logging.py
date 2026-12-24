# SPDX-License-Identifier: GPL-3.0-or-later
"""ops/packet_logging.sh turns raw packet logging on or off, and proves weewx still records."""
import os
import pathlib
import shutil
import subprocess

import pytest

OPS = pathlib.Path(__file__).resolve().parent.parent / "ops"

CONF = """[Rtldavis]
    cmd = x
    debug_rtld = 1    # note
[Logging]
    [[handlers]]
        [[[rotate]]]
            level = DEBUG
    [[loggers]]
        [[[user]]]
            level = INFO
"""

STUBS = {
    "runuser": '#!/usr/bin/env bash\nshift 3\nexec "$@"\n',
    "ssh": """#!/usr/bin/env bash
[ "$1" = marvin-sudo ] || exit 9
[ -z "${SSH_FAIL:-}" ] || exit 1
echo ssh >> "$W/calls"
exec bash -c "$2"
""",
    "marvinctl": """#!/usr/bin/env bash
shift 2; verb=$1; shift
case "$verb" in
    conf) cat "$1" ;;
    unit) exit "${HOLD:-4}" ;;
    restart) echo restart >> "$W/calls" ;;
    tail)
        grep -q restart "$W/calls" 2>/dev/null && [ -z "${DEAD:-}" ] || exit 0
        # The old process logs one last packet after the restart is asked for.
        echo "2999-01-01 00:00:00,1 user.rtldavis DEBUG data: 00:00:00.1 AA 1"
        [ -z "${NO_STARTUP:-}" ] || exit 0
        echo "2999-01-01 00:00:00,5 weewxd INFO Starting up weewx version 5.6.0"
        echo "2999-01-01 00:00:01,1 weewx.manager INFO Added record 1 to database 'weewx.sdb'"
        echo "2999-01-01 00:01:01,1 weewx.manager INFO Added record 2 to database 'weewx.sdb'"
        if [ -n "${STILL_ON:-}" ] || { grep -q 'debug_rtld = 2' "$W/root/weewx-data/weewx.conf" && [ -z "${NO_PACKETS:-}" ]; }; then
            echo "2999-01-01 00:01:02,1 user.rtldavis DEBUG data: 00:01:02.1 AA 1"
        fi ;;
esac
exit 0
""",
    "sleep": "#!/usr/bin/env bash\nexit 0\n",
    # Only the time-of-night question gets a fixed answer.
    "date": """#!/usr/bin/env bash
if [ "$*" = "+%H%M" ]; then echo "${CLOCK:-1900}"; exit; fi
exec /bin/date "$@"
""",
}


class Box:
    def __init__(self, tmp):
        self.tmp = tmp
        root = tmp / "root"
        (root / "weewx-data" / "conf-archive").mkdir(parents=True)
        self.conf = root / "weewx-data" / "weewx.conf"
        self.conf.write_text(CONF)
        (tmp / "ops").mkdir()
        shutil.copy(OPS / "dec0236_logging.py", tmp / "ops")
        text = (OPS / "packet_logging.sh").read_text()
        assert text.count("\nT=/srv/docker/weewx\n") == 1
        self.script = tmp / "ops" / "packet_logging.sh"
        self.script.write_text(text.replace("\nT=/srv/docker/weewx\n", "\nT=%s\n" % root))
        (tmp / "bin").mkdir()
        for name, body in STUBS.items():
            path = tmp / "bin" / name
            path.write_text(body)
            path.chmod(0o755)

    def run(self, *args, **env):
        calls = self.tmp / "calls"
        calls.write_text("")
        full = dict(os.environ, W=str(self.tmp), PATH="%s:%s" % (self.tmp / "bin", os.environ["PATH"]), **env)
        done = subprocess.run(["bash", str(self.script), *args], env=full, capture_output=True, text=True, timeout=60)
        return done, calls.read_text().split()

    def backups(self):
        return list((self.tmp / "root" / "weewx-data" / "conf-archive").iterdir())


@pytest.fixture
def box(tmp_path):
    return Box(tmp_path)


def test_check_is_the_default_and_changes_nothing(box):
    done, calls = box.run()
    assert done.returncode == 0 and "debug_rtld = 1" in done.stdout
    assert calls == [] and box.conf.read_text() == CONF


def test_on_then_off_restores_the_config_byte_for_byte(box):
    done, calls = box.run("on")
    assert done.returncode == 0, done.stderr
    assert "DONE: packet logging is on" in done.stdout and calls == ["ssh", "restart"]
    assert "debug_rtld = 2    # note" in box.conf.read_text() and "[[[user.rtldavis]]]" in box.conf.read_text()
    assert [b.read_text() for b in box.backups()] == [CONF]
    done, calls = box.run("on")
    assert "Already on" in done.stdout and calls == []
    done, calls = box.run("off")
    assert done.returncode == 0 and "DONE: packet logging is off" in done.stdout
    assert box.conf.read_text() == CONF


@pytest.mark.parametrize("env", [{"HOLD": "0"}, {"HOLD": "1"}, {"CLOCK": "2350"}, {"CLOCK": "0008"},
                                 {"CLOCK": "0312"}, {"SSH_FAIL": "1"}])
def test_a_refusal_neither_edits_nor_restarts(box, env):
    done, calls = box.run("on", **env)
    assert done.returncode == 1 and "ABORT" in done.stderr
    assert "restart" not in calls and box.conf.read_text() == CONF


@pytest.mark.parametrize("clock", ["0015", "0309", "0340", "0809", "2344"])
def test_the_allowed_times(box, clock):
    assert box.run("on", CLOCK=clock)[0].returncode == 0


@pytest.mark.parametrize("env, says", [({"NO_PACKETS": "1"}, "logging is not on"),
                                       ({"DEAD": "1"}, "has not recorded twice"),
                                       ({"NO_STARTUP": "1"}, "has not recorded twice")])
def test_on_is_red_without_packets_or_records(box, env, says):
    done, _ = box.run("on", **env)
    assert done.returncode == 1 and says in done.stderr


def test_off_is_red_when_the_new_process_still_logs_packets(box):
    box.run("on")
    done, _ = box.run("off", STILL_ON="1")
    assert done.returncode == 1 and "logging is not off" in done.stderr


def test_a_wrong_word_prints_the_usage(box):
    assert box.run("maybe")[0].returncode == 2
