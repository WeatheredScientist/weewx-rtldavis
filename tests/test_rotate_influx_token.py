"""ops/rotate_influx_token.sh and its root half: the order of the steps, and what each failure leaves behind."""
import importlib.util
import json
import os
import stat
import subprocess

import pytest

OPS = os.path.join(os.path.dirname(__file__), '..', 'ops')
SH = os.path.join(OPS, 'rotate_influx_token.sh')
ROOT_HALF = os.path.join(OPS, 'rotate_influx_token_root.py')

OLD = 'old' + 'A' * 83 + '=='       # made-up values in InfluxDB's shape: 88 characters
NEW = 'new' + 'B' * 83 + '=='
OLD_ID, NEW_ID = '00000000000000a1', '00000000000000b2'
BUCKET_ID = '00000000000000c3'
WRITE = ['write:orgs/00000000000000d4/buckets/' + BUCKET_ID]

CONF = '''# token = %(t)s-not-this-one
[StdRESTful]
    [[Wunderground]]
        password = hunter2
    [[Influx]]
        enable = true
        bucket = weewx
        token = %(t)s   # keep me
    [[Other]]
        token = %(t)s
'''


class FakeInflux:
    def __init__(self):
        self.auths = [{'id': OLD_ID, 'token': OLD, 'status': 'active', 'permissions': list(WRITE), 'description': 'old'}]
        self.minted = 0

    def __call__(self, *args):
        if args[:2] == ('bucket', 'list'):
            return [{'id': BUCKET_ID, 'name': 'weewx'}]
        if args[:2] == ('auth', 'list'):
            return [dict(a) for a in self.auths]
        if args[:2] == ('auth', 'create'):
            self.minted += 1
            self.auths.append({'id': NEW_ID, 'token': NEW, 'status': 'active', 'permissions': list(WRITE),
                               'description': args[args.index('--description') + 1]})
            return [dict(self.auths[-1])]
        raise AssertionError(args)

    def http(self, method, path, token, body=b''):
        """The answers a real InfluxDB gave to the same requests (measured on 2.10.0)."""
        auth = next((a for a in self.auths if a['token'] == token), None)
        if auth is None:
            return 401
        if '/query' in path:
            return 404
        return 204 if auth['status'] == 'active' and path.endswith('bucket=weewx') else 403


@pytest.fixture
def box(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location('rotate_root_t', ROOT_HALF)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    root = tmp_path / 'weewx'
    (root / 'weewx-data' / 'conf-archive').mkdir(parents=True)
    paths = dict(ROOT=root, LIVE=root / 'weewx-data/weewx.conf', BASE=root / 'weewx.conf.rx-baseline',
                 ARCHIVE=root / 'weewx-data/conf-archive', STORE=root / 'influxdb',
                 STATE=root / 'weewx-data/conf-archive/influx-rotation.json')
    for k, v in paths.items():
        monkeypatch.setattr(mod, k, str(v))
    monkeypatch.setattr(mod, 'COPIES', mod.re.compile('^' + mod.re.escape(str(paths['ARCHIVE'])) + '/|_history$'))
    monkeypatch.setattr(mod, 'SCAN_ROOTS', [str(tmp_path)])
    monkeypatch.setattr(mod, 'processes_holding', lambda needle, skipped: [])
    for name in ('LIVE', 'BASE'):
        paths[name].write_text(CONF % {'t': OLD})
        paths[name].chmod(0o600)
    mod.db = FakeInflux()
    monkeypatch.setattr(mod, 'influx', mod.db)
    monkeypatch.setattr(mod, 'http', mod.db.http)
    mod.tmp = tmp_path
    return mod


def _text(path):
    with open(path) as f:
        return f.read()


def test_place_changes_one_line_in_each_file_and_keeps_the_mode(box, capsys):
    box.place()
    for path in (box.LIVE, box.BASE):
        pairs = [(a, b) for a, b in zip((CONF % {'t': OLD}).split('\n'), _text(path).split('\n')) if a != b]
        assert pairs == [('        token = %s   # keep me' % OLD, '        token = %s   # keep me' % NEW)]
        assert stat.S_IMODE(os.stat(path).st_mode) == 0o600
    out = capsys.readouterr().out
    assert OLD not in out and NEW not in out and 'hunter2' not in out
    assert box.fp(NEW) in out and box.db.auths[0]['status'] == 'active'
    state = json.loads(_text(box.STATE))
    assert (state['old_id'], state['new_id'], state['new_fp']) == (OLD_ID, NEW_ID, box.fp(NEW))
    assert OLD not in _text(box.STATE) and NEW not in _text(box.STATE)


def test_place_keeps_a_0600_backup_of_each_file(box):
    box.place()
    baks = sorted(n for n in os.listdir(box.ARCHIVE) if n.endswith('.pre-rotation'))
    assert len(baks) == 2
    for n in baks:
        path = os.path.join(box.ARCHIVE, n)
        assert _text(path) == CONF % {'t': OLD} and stat.S_IMODE(os.stat(path).st_mode) == 0o600


def test_place_twice_mints_once(box):
    box.place()
    box.place()
    assert box.db.minted == 1 and box.conf_token(box.LIVE) == NEW


def test_a_run_interrupted_right_after_the_mint_reuses_that_token(box, monkeypatch):
    real = box.probe_scope
    monkeypatch.setattr(box, 'probe_scope', lambda t: (_ for _ in ()).throw(box.Stop('interrupted')))
    with pytest.raises(box.Stop):
        box.place()
    assert box.conf_token(box.LIVE) == OLD
    monkeypatch.setattr(box, 'probe_scope', real)
    box.place()
    assert box.db.minted == 1 and box.conf_token(box.BASE) == NEW


def test_a_failed_second_write_puts_the_old_token_back_in_both(box, monkeypatch):
    real = box.set_token

    def flaky(path, token):
        if path == box.BASE and token == NEW:
            raise OSError(28, 'No space left on device', path)
        return real(path, token)

    monkeypatch.setattr(box, 'set_token', flaky)
    with pytest.raises(OSError):
        box.place()
    assert box.conf_token(box.LIVE) == OLD and box.conf_token(box.BASE) == OLD
    assert box.db.auths[0]['status'] == 'active'


def test_an_unlisted_holder_stops_the_run_before_the_mint(box):
    """Positive control for the sweep: the shape of the ops#183 outage."""
    other = box.tmp / 'proxy.env'
    other.write_text('INFLUX_TOKEN="%s"\n' % OLD)
    with pytest.raises(box.Stop) as e:
        box.place()
    assert str(other) in str(e.value) and OLD not in str(e.value)
    assert box.db.minted == 0 and box.conf_token(box.LIVE) == OLD and not os.path.exists(box.STATE)


def test_a_process_holding_the_token_stops_the_run(box, monkeypatch):
    monkeypatch.setattr(box, 'processes_holding', lambda needle, skipped: ['process 7 (x), in its environ'])
    with pytest.raises(box.Stop, match='process 7'):
        box.place()
    assert box.db.minted == 0


def test_old_archive_copies_and_shell_history_are_reported_not_refused(box, capsys):
    with open(os.path.join(box.ARCHIVE, 'weewx.conf.20260927.pre-feed'), 'w') as f:
        f.write(CONF % {'t': OLD})
    (box.tmp / '.bash_history').write_text(OLD)
    box.place()
    out = capsys.readouterr().out
    assert 'pre-feed' in out and '.bash_history' in out


def test_a_sweep_that_cannot_see_the_live_token_is_refused(box, monkeypatch):
    monkeypatch.setattr(box, 'file_holds', lambda path, needle, skipped: False)
    with pytest.raises(box.Stop, match='sweep is broken'):
        box.place()


def test_a_sweep_that_runs_out_of_time_is_refused(box, monkeypatch):
    monkeypatch.setattr(box, 'SCAN_SECONDS', -1)
    with pytest.raises(box.Stop, match='did not finish'):
        box.place()
    assert box.db.minted == 0


@pytest.mark.parametrize('perms', [WRITE + ['read:orgs/x/buckets/' + BUCKET_ID], ['write:orgs/x/buckets'], []])
def test_an_old_token_that_is_not_write_only_is_refused(box, perms):
    box.db.auths[0]['permissions'] = perms
    with pytest.raises(box.Stop, match='something else may use it'):
        box.place()
    assert box.db.minted == 0


def test_different_tokens_in_the_two_configs_are_refused(box):
    with open(box.BASE, 'w') as f:
        f.write(CONF % {'t': 'C' * 88})
    with pytest.raises(box.Stop, match='different tokens'):
        box.place()


@pytest.mark.parametrize('answer, message', [
    (lambda path, token: 204, 'made-up token was accepted'),
    (lambda path, token: 401, 'cannot write the weewx bucket'),
    (lambda path, token: 204 if token == NEW and 'query' not in path else 401, 'energy bucket too'),
    (lambda path, token: 200 if 'query' in path else 204 if token == NEW and path.endswith('weewx') else 403, 'can read'),
])
def test_the_scope_probe_refuses_each_wrong_scope(box, monkeypatch, answer, message):
    monkeypatch.setattr(box, 'http', lambda method, path, token, body=b'': answer(path, token))
    with pytest.raises(box.Stop, match=message):
        box.place()
    assert box.conf_token(box.LIVE) == OLD


def test_a_symlinked_config_is_refused(box):
    os.rename(box.LIVE, box.LIVE + '.real')
    os.symlink(box.LIVE + '.real', box.LIVE)
    with pytest.raises(OSError):
        box.place()


def test_rollback_never_puts_back_a_token_that_is_off(box):
    box.place()
    box.db.auths[0]['status'] = 'inactive'
    with pytest.raises(box.Stop, match='not active'):
        box.rollback()
    assert box.conf_token(box.LIVE) == NEW and box.conf_token(box.BASE) == NEW


def test_rollback_restores_both(box):
    box.place()
    box.rollback()
    assert _text(box.LIVE) == CONF % {'t': OLD} and _text(box.BASE) == CONF % {'t': OLD}


@pytest.mark.parametrize('perms, fp', [
    (WRITE + ['read:orgs/x/buckets/' + BUCKET_ID], None),       # an all-access token can write weewx too
    (['write:orgs/x/buckets/00000000000000ee'], None),
    (WRITE, 'sha256-00000000'),
])
def test_rollback_refuses_a_state_file_that_names_another_token(box, perms, fp):
    """The state file is where the weewx container can write (heartofgold's review, ops#543)."""
    box.place()
    other = 'oth' + 'C' * 83 + '=='
    box.db.auths.append({'id': '00000000000000ff', 'token': other, 'status': 'inactive', 'permissions': perms,
                         'description': 'other'})
    state = json.loads(_text(box.STATE))
    state.update(old_id='00000000000000ff', old_fp=fp or box.fp(other))
    with open(box.STATE, 'w') as f:
        json.dump(state, f)
    with pytest.raises(box.Stop, match='not the old weewx write token'):
        box.rollback()
    assert box.db.auths[-1]['status'] == 'inactive'
    assert box.conf_token(box.LIVE) == NEW and box.conf_token(box.BASE) == NEW


def test_the_sweep_says_what_it_did_not_read(box, monkeypatch, capsys):
    (box.tmp / 'big.env').write_bytes(b'x' * (box.SCAN_MAX + 1))
    (box.tmp / 'pic.png').write_text('x')
    (box.tmp / '.git').mkdir()
    (box.tmp / 'mnt').mkdir()
    (box.tmp / 'locked').write_text('x' * 100)
    real_lstat, real_open = os.lstat, os.open

    def lstat(path, *a, **k):
        st = real_lstat(path, *a, **k)
        return os.stat_result(st[:2] + (st.st_dev + 1,) + st[3:]) if str(path).endswith('/mnt') else st

    def open_(path, *a, **k):
        if str(path).endswith('/locked'):
            raise PermissionError(13, 'Permission denied', path)
        return real_open(path, *a, **k)

    monkeypatch.setattr(box.os, 'lstat', lstat)
    monkeypatch.setattr(box.os, 'open', open_)
    box.place()
    out = capsys.readouterr().out
    assert 'not read: 1 over 2 MB, 1 of a skipped type (images, archives, databases), 1 unreadable' in out
    assert 'not entered: 1 directories named' in out
    assert 'another filesystem: %r' % str(box.tmp / 'mnt') in out
    assert 'found in the files and processes read' in out


def test_a_fifo_or_link_swapped_in_after_the_lstat_neither_blocks_nor_is_followed(box, monkeypatch):
    regular = os.lstat(box.LIVE)
    fifo, link = box.tmp / 'fifo', box.tmp / 'link'
    os.mkfifo(fifo)
    os.symlink(box.LIVE, link)
    monkeypatch.setattr(box.os, 'lstat', lambda path: regular)
    skipped = box.Skipped()
    assert not box.file_holds(str(fifo), OLD.encode(), skipped)
    assert not box.file_holds(str(link), OLD.encode(), skipped)
    assert box.file_holds(box.LIVE, OLD.encode(), skipped)


def test_an_odd_file_name_is_printed_escaped(box):
    (box.tmp / 'a\x1b[2Jb').write_text(OLD)
    with pytest.raises(box.Stop) as e:
        box.place()
    assert '\x1b' not in str(e.value) and '\\x1b[2Jb' in str(e.value)


def test_rollback_without_a_rotation_is_refused(box):
    with pytest.raises(box.Stop, match='nothing to roll back'):
        box.rollback()


def test_a_cli_failure_never_shows_its_output(monkeypatch, tmp_path):
    spec = importlib.util.spec_from_file_location('rotate_root_u', ROOT_HALF)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    fake = tmp_path / 'influx'
    fake.write_text('#!/bin/sh\necho %s; echo %s >&2; exit 3\n' % (OLD, OLD))
    fake.chmod(0o755)
    monkeypatch.setattr(mod, 'INFLUX', [str(fake)])
    with pytest.raises(mod.Stop) as e:
        mod.influx('auth', 'create', '--org', 'x')
    assert str(e.value) == 'influx auth create failed (exit 3)'


def test_the_root_half_refuses_without_root():
    if os.getuid() == 0:
        pytest.skip('running as root')
    with open(ROOT_HALF) as f:
        r = subprocess.run(['python3', '-I', '-', 'place'], stdin=f, capture_output=True, text=True)
    assert r.returncode == 1 and 'run as root' in r.stderr


# ── the Mac half, against stub commands ──────────────────────────────────────────────────────

MARVINCTL = r'''#!/usr/bin/env bash
# Stub: a box whose whole state is files in $BOX. Every call is logged.
shift 2
verb=$1; shift
echo "$verb $*" >> "$BOX/calls"
now() { TZ=America/New_York date '+%Y-%m-%d %H:%M:%S'; }
case "$verb" in
    unit) exit "$(cat "$BOX/hold")" ;;
    stat) [ -e "$BOX/campaign" ] ;;
    conf) printf '    [[Influx]]\n        token = <REDACTED:%s>\n' "$(cat "$BOX/fp-$(basename "$1")")" ;;
    cat) cat "$BOX/state" ;;
    restart) now > "$BOX/restarted" ;;
    tail)
        if [ -e "$BOX/fail-when-$(cat "$BOX/old-status")" ] && [ -e "$BOX/restarted" ]; then
            echo "2099-01-01 00:00:00,000 weewx.restx ERROR Influx: Failed to publish record"
        else
            for _ in 1 2 3; do echo "2099-01-01 00:00:00,000 weewx.restx INFO Influx: Published record"; done
        fi ;;
    exec)
        shift 2
        case "$1 ${2:-}" in
            "rm -f") rm -f "$BOX/state" ;;
            "influx bucket") ;;
            "influx query") cat > /dev/null; printf ',_result,0,%s\r\n' "$(( $(date +%s) + 60 ))" ;;
            "sh ")
                s=$(cat)
                echo "  $s" >> "$BOX/calls"
                case "$s" in
                    *permissions*) PATH="$BOX/influx-bin:$PATH" sh -c "$s" ;;   # the real snippet, on fake JSON
                    *api/v2/authorizations*) INFLUX_CONFIGS_PATH="$BOX/influx-configs" PATH="$BOX/influx-bin:$PATH" sh -c "$s" ;;
                    *"auth inactive"*|*"auth active"*) exit 1 ;;    # the CLI bug: these two send no login
                    *"auth delete"*) echo absent > "$BOX/old-status" ;;
                    *) cat "$BOX/old-status" ;;
                esac ;;
        esac ;;
esac
'''
SSH = r'''#!/usr/bin/env bash
echo "ssh $*" >> "$BOX/calls"
cat > /dev/null
[ ! -e "$BOX/root-fails" ] || { echo "ABORT: stub" >&2; exit 1; }
case "$2" in
    *place) fp=sha256-bbbbbbbb ;;
    *rollback) [ "$(cat "$BOX/old-status")" = active ] || exit 1; fp=sha256-aaaaaaaa ;;
esac
echo "$fp" > "$BOX/fp-weewx.conf"; echo "$fp" > "$BOX/fp-weewx.conf.rx-baseline"
echo '{"old_id": "00000000000000a1", "old_fp": "sha256-aaaaaaaa", "stamp": "20261221-120000", "new_id": "00000000000000b2", "new_fp": "sha256-bbbbbbbb"}' > "$BOX/state"
'''


# The CLI's --json shape: indented, keys sorted, a token beside the permissions.
INFLUX_CLI = r'''#!/bin/sh
case "$1" in
    bucket) printf '[\n\t{\n\t\t"createdAt": "x",\n\t\t"id": "00000000000000c3",\n\t\t"name": "weewx",\n\t\t"orgID": "00000000000000d4"\n\t}\n]\n' ;;
    auth) printf '{\n\t"id": "%s",\n\t"permissions": [\n\t\t%s\n\t],\n\t"status": "active",\n\t"token": "SECRET"\n}\n' "$4" "$(cat "$BOX/perms")" ;;
esac
'''

# curl inside the container: 200 only with the ACTIVE profile's login, given on stdin and not in argv.
CURL = r'''#!/bin/sh
case "$*" in *OPERATOR*) echo "login in argv" >> "$BOX/calls" ;; esac
[ "$(cat)" = 'header = "Authorization: Token OPERATOR-ACTIVE=="' ] || { printf 401; exit 0; }
[ ! -e "$BOX/api-down" ] || exit 7
for last; do :; done
case "$*" in
    *'-X GET '*) ;;
    *'-X PATCH '*'{"status":"inactive"}'*) echo inactive > "$BOX/old-status"; echo "auth inactive --id ${last##*/}" >> "$BOX/calls" ;;
    *'-X PATCH '*'{"status":"active"}'*) echo active > "$BOX/old-status"; echo "auth active --id ${last##*/}" >> "$BOX/calls" ;;
    *) printf 400; exit 0 ;;
esac
printf 200
'''
CONFIGS = '''[other]
  url = "http://elsewhere"
  token = "%s"
  org = "x"

[default]
  url = "http://localhost:8086"
  token = "%s"
  org = "eaglehunt"
  active = true
# [eu-central]
#   token = "XXX"
''' % ('OPERATOR-' + 'OTHER==', 'OPERATOR-' + 'ACTIVE==')


@pytest.fixture
def mac(tmp_path):
    box, bin_ = tmp_path / 'box', tmp_path / 'bin'
    box.mkdir()
    bin_.mkdir()
    for name, text in (('marvinctl', MARVINCTL), ('ssh', SSH), ('git', '#!/bin/sh\nexit 0\n'), ('sleep', '#!/bin/sh\nexit 0\n')):
        (bin_ / name).write_text(text)
        (bin_ / name).chmod(0o755)
    (box / 'influx-bin').mkdir()
    (box / 'influx-bin/influx').write_text(INFLUX_CLI)
    (box / 'influx-bin/influx').chmod(0o755)
    (box / 'influx-bin/curl').write_text(CURL)
    (box / 'influx-bin/curl').chmod(0o755)
    (box / 'influx-configs').write_text(CONFIGS)
    (box / 'perms').write_text('"%s"' % WRITE[0])
    (box / 'calls').write_text('')
    (box / 'hold').write_text('4')
    (box / 'old-status').write_text('active\n')
    for n in ('fp-weewx.conf', 'fp-weewx.conf.rx-baseline'):
        (box / n).write_text('sha256-aaaaaaaa')

    def run(*args):
        env = dict(os.environ, BOX=str(box), PATH='%s:%s' % (bin_, os.environ['PATH']))
        r = subprocess.run(['bash', SH, *args], capture_output=True, text=True, env=env, timeout=120)
        r.calls = (box / 'calls').read_text()
        return r

    run.box = box
    return run


def test_bash_syntax():
    subprocess.run(['bash', '-n', SH], check=True)


@pytest.mark.parametrize('args', [['nonsense'], ['--go', '--force']])
def test_usage_error(args):
    assert subprocess.run(['bash', SH, *args], capture_output=True).returncode == 2


def test_check_is_the_default_and_changes_nothing(mac):
    r = mac()
    assert r.returncode == 0 and 'Nothing was changed' in r.stdout
    assert 'ssh' not in r.calls and 'restart' not in r.calls and 'auth inactive' not in r.calls


def test_go_revokes_only_after_the_restart_and_ends_green(mac):
    r = mac('--go')
    assert r.returncode == 0 and 'GREEN' in r.stdout, r.stdout + r.stderr
    assert r.calls.index('ssh marvin-sudo') < r.calls.index('restart weewx.service') \
        < r.calls.index('influx query') < r.calls.index('auth inactive --id 00000000000000a1')
    assert 'auth delete' not in r.calls


@pytest.mark.parametrize('hold, message', [('0', 'deploy hold is set'), ('3', 'could not read')])
def test_a_hold_or_an_unreadable_hold_stops_everything(mac, hold, message):
    (mac.box / 'hold').write_text(hold)
    r = mac('--go')
    assert r.returncode == 1 and message in r.stderr and 'ssh' not in r.calls


def test_a_running_campaign_stops_the_run(mac):
    (mac.box / 'campaign').write_text('')
    r = mac('--go')
    assert r.returncode == 1 and 'campaign' in r.stderr and 'ssh' not in r.calls


def test_a_failed_root_hop_restarts_nothing(mac):
    (mac.box / 'root-fails').write_text('')
    r = mac('--go')
    assert r.returncode == 1 and 'The old token still works' in r.stderr
    assert 'restart' not in r.calls and 'auth inactive' not in r.calls


def test_no_records_on_the_new_token_never_reaches_the_revoke(mac):
    (mac.box / 'fail-when-active').write_text('')
    r = mac('--go')
    assert r.returncode == 1 and '--rollback' in r.stderr and 'auth inactive' not in r.calls
    assert (mac.box / 'old-status').read_text() == 'active\n'


def test_records_stopping_after_the_revoke_reactivates_the_old_token(mac):
    (mac.box / 'fail-when-inactive').write_text('')
    r = mac('--go')
    assert r.returncode == 1 and 'active again' in r.stderr and 'GREEN' not in r.stdout
    assert (mac.box / 'old-status').read_text() == 'active\n'


def test_an_api_that_does_not_take_the_login_stops_the_run_before_any_change(mac):
    """2026-12-22: the new token was in use before the run found it could not turn the old one off."""
    (mac.box / 'influx-configs').write_text(CONFIGS.replace('ACTIVE', 'STALE'))
    r = mac('--go')
    assert r.returncode == 1 and 'HTTP 401' in r.stderr
    assert 'ssh' not in r.calls and 'restart' not in r.calls


def test_go_finishes_a_run_that_could_not_deactivate(mac):
    (mac.box / 'state').write_text('{"old_id": "00000000000000a1", "old_fp": "sha256-aaaaaaaa", "stamp": "20261222-165105", '
                                   '"new_id": "00000000000000b2", "new_fp": "sha256-bbbbbbbb"}')
    for n in ('fp-weewx.conf', 'fp-weewx.conf.rx-baseline'):
        (mac.box / n).write_text('sha256-bbbbbbbb')
    r = mac('--go')
    assert r.returncode == 0 and 'GREEN' in r.stdout, r.stdout + r.stderr
    assert 'ssh' not in r.calls and (mac.box / 'old-status').read_text() == 'inactive\n'


def test_the_operator_login_never_reaches_a_command_line_or_the_output(mac):
    for mode in ('--go', '--rollback'):
        r = mac(mode)
        assert r.returncode == 0 and 'OPERATOR' not in r.stdout + r.stderr + r.calls and 'in argv' not in r.calls


def test_a_rollback_that_cannot_reactivate_leaves_the_configs(mac):
    mac('--go')
    (mac.box / 'api-down').write_text('')
    (mac.box / 'calls').write_text('')
    r = mac('--rollback')
    assert r.returncode == 1 and 'could not be reactivated' in r.stderr
    assert 'ssh' not in r.calls and 'auth delete' not in r.calls


def test_go_again_after_green_does_nothing(mac):
    mac('--go')
    (mac.box / 'calls').write_text('')
    r = mac('--go')
    assert r.returncode == 0 and 'Already done' in r.stdout
    assert 'ssh' not in r.calls and 'restart' not in r.calls


def test_go_again_after_a_red_proof_skips_the_root_hop(mac):
    (mac.box / 'fail-when-active').write_text('')
    mac('--go')
    (mac.box / 'fail-when-active').unlink()
    (mac.box / 'calls').write_text('')
    r = mac('--go')
    assert r.returncode == 0 and 'GREEN' in r.stdout and 'ssh' not in r.calls


def test_rollback_restores_and_deletes_only_the_new_token(mac):
    mac('--go')
    r = mac('--rollback')
    assert r.returncode == 0 and 'ROLLED BACK' in r.stdout, r.stdout + r.stderr
    assert 'auth delete --id 00000000000000b2' in r.calls and 'auth delete --id 00000000000000a1' not in r.calls
    assert not (mac.box / 'state').exists()


def test_delete_old_refuses_while_the_old_token_is_active(mac):
    mac('--go')
    (mac.box / 'old-status').write_text('active\n')
    r = mac('--delete-old')
    assert r.returncode == 1 and 'still active' in r.stderr and 'auth delete' not in r.calls


def test_delete_old_deletes_only_the_old_token(mac):
    mac('--go')
    r = mac('--delete-old')
    assert r.returncode == 0 and 'DONE' in r.stdout, r.stdout + r.stderr
    assert 'auth delete --id 00000000000000a1' in r.calls and not (mac.box / 'state').exists()


@pytest.mark.parametrize('perms', [
    '"%s", "read:orgs/00000000000000d4/buckets/%s"' % (WRITE[0], BUCKET_ID),
    '"write:orgs/00000000000000d4/buckets/00000000000000ee"',
    '"read:orgs/00000000000000d4/buckets/%s"' % BUCKET_ID,
    '"write:orgs/00000000000000d4/buckets"',
    '',
])
@pytest.mark.parametrize('mode', ['--go', '--rollback', '--delete-old'])
def test_only_a_weewx_write_token_is_ever_deactivated_or_deleted(mac, mode, perms):
    if mode != '--go':
        mac('--go')
    (mac.box / 'calls').write_text('')
    (mac.box / 'perms').write_text(perms)
    r = mac(mode)
    assert r.returncode == 1 and 'left alone' in r.stderr and 'SECRET' not in r.stdout + r.stderr
    assert 'auth inactive' not in r.calls and 'auth delete' not in r.calls


@pytest.mark.parametrize('mode', ['--rollback', '--delete-old'])
def test_the_follow_up_modes_need_a_rotation(mac, mode):
    r = mac(mode)
    assert r.returncode == 1 and 'ssh' not in r.calls and 'auth delete' not in r.calls


def test_every_auth_subcommand_keeps_its_output_in_the_container():
    with open(SH) as f:
        text = f.read()
    lines = [ln for ln in text.split('\n') if 'influx auth ' in ln and not ln.lstrip().startswith('#')]
    assert len(lines) == 4
    assert all('> /dev/null 2>&1' in ln or '2>/dev/null | ' in ln and '| sed -n' in ln for ln in lines)
