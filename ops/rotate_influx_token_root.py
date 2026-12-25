#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""The root half of ops/rotate_influx_token.sh. Runs ON marvin as root; never run it by hand.

    /usr/bin/python3 -I - place      # fed on stdin over one `ssh marvin-sudo`
    /usr/bin/python3 -I - rollback

Nothing is staged on the box and no token is ever printed, put in argv, logged or sent off the box:
values live in this process and in the config files. Output carries fingerprints (`sha256-` and the
first 8 hex digits, the same scheme as `marvinctl conf`) and authorization IDs, which are not secret.

place, in order; every step is safe to repeat, and a failure leaves the old token working:
  1. Read the token in the live weewx.conf and in weewx.conf.rx-baseline. Both must hold the same one.
  2. That token must be active in InfluxDB and able to do exactly one thing: write the weewx bucket.
  3. Sweep the box for any OTHER file or process that holds it. One unlisted hit stops the run here,
     before anything changes. What the sweep did not read is counted and printed.
  4. Mint the new token (or pick up the one an interrupted run minted) and probe its scope over
     HTTP with an empty write, which stores nothing.
  5. Back both configs up into conf-archive/ and replace the one token line in each, as t-weewx,
     keeping owner and mode. If either write fails, both files get the old token back.

rollback: put the old token back in both configs. The Mac half has turned it on again first (the
CLI's `auth active` sends no login, so it cannot be done here). It restarts nothing. The state
file sits where the weewx container can write, so the token it names must first prove to be the old
one: able to write the weewx bucket and nothing else, with the recorded fingerprint.

The state file (conf-archive/influx-rotation.json: IDs and fingerprints only) is what lets a re-run
continue. The Mac half removes it when the old token is deleted or a rollback is finished.
"""
import contextlib
import hashlib
import json
import os
import pwd
import re
import stat
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = '/srv/docker/weewx'
LIVE = ROOT + '/weewx-data/weewx.conf'
BASE = ROOT + '/weewx.conf.rx-baseline'
ARCHIVE = ROOT + '/weewx-data/conf-archive'
STATE = ARCHIVE + '/influx-rotation.json'
STORE = ROOT + '/influxdb'
TENANT = 't-weewx'
URL = 'http://127.0.0.1:8086'
ORG = 'eaglehunt'
BUCKET = 'weewx'
OTHER_BUCKET = 'energy'          # a real bucket the new token must NOT be able to write
INFLUX = ['/usr/bin/docker', 'exec', 'weewx-influxdb', 'influx']

HEADER = re.compile(r'^\s*(\[+)\s*([^\]]+?)\s*\]+\s*(?:#.*)?$')
VALUE = r'[A-Za-z0-9_\-]{40,}={0,2}'
CONF_LINE = re.compile(r'^(\s*%s\s*=\s*)(["\']?)(%s)\2(\s*(?:#.*)?)$' % ('token', VALUE))
AUTH_ID = re.compile(r'^[0-9a-f]{16}$')

SCAN_ROOTS = ['/etc', '/root', '/home', '/usr/local', '/opt', '/var/spool/cron', '/srv']
SCAN_MAX = 2 * 1024 * 1024
SCAN_SECONDS = 300
SKIP_DIRS = {'.git', 'node_modules', '__pycache__'}
SKIP_SUFFIXES = ('.png', '.webp', '.jpg', '.jpeg', '.gif', '.pbf', '.npy', '.npz', '.tif', '.tiff', '.nc',
                 '.grib2', '.gz', '.zst', '.sdb', '.sqlite', '.sqlite3', '.db', '.parquet', '.pyc', '.so')
# Old copies that nothing reads: reported, not a consumer. Restoring one after the rotation needs the
# token line fixed first.
COPIES = re.compile(r'^(%s/|%s/live-aside-|%s/weewx-data/weewx\.conf\.)|_history$'
                    % (re.escape(ARCHIVE), re.escape(ROOT), re.escape(ROOT)))


class Stop(Exception):
    """A refusal. Its text is printed, so it must never hold a token."""


def fp(token):
    return 'sha256-' + hashlib.sha256(token.encode()).hexdigest()[:8]


def say(text):
    print(text, flush=True)


@contextlib.contextmanager
def as_tenant():
    """File work inside the tenant's tree, with the tenant's rights, so root follows no link there."""
    if os.geteuid() != 0:
        yield
        return
    user = pwd.getpwnam(TENANT)
    groups = os.getgroups()
    os.setgroups([])
    os.setegid(user.pw_gid)
    os.seteuid(user.pw_uid)
    try:
        yield
    finally:
        os.seteuid(0)
        os.setegid(0)
        os.setgroups(groups)


# ── the config files ─────────────────────────────────────────────────────────────────────────

def token_line(text, name):
    """(line index, match) of the one `token` under [StdRESTful] [[Influx]]."""
    path, found = [], []
    for i, line in enumerate(text.split('\n')):
        m = HEADER.match(line)
        if m:
            path = path[:len(m.group(1)) - 1] + [m.group(2)]
        elif path == ['StdRESTful', 'Influx']:
            m = CONF_LINE.match(line)
            if m:
                found.append((i, m))
    if len(found) != 1:
        raise Stop('%s: expected exactly one token line under [[Influx]], found %d' % (name, len(found)))
    return found[0]


def read_conf(path):
    with as_tenant():
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        with os.fdopen(fd, encoding='utf-8', newline='') as f:
            if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
                raise Stop('%s is not a regular file' % path)
            return f.read()


def conf_token(path):
    return token_line(read_conf(path), path)[1].group(3)


def write_new(path, text, mode):
    """Create PATH with exactly MODE. The caller is already the tenant."""
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8', newline='') as f:
        f.write(text)
        os.fchmod(f.fileno(), mode)
        f.flush()
        os.fsync(f.fileno())


def set_token(path, token):
    """Swap the one token line in PATH. Every other byte, the owner and the mode stay as they were."""
    text = read_conf(path)
    i, m = token_line(text, path)
    if m.group(3) == token:
        return False
    lines = text.split('\n')
    lines[i] = m.group(1) + m.group(2) + token + m.group(2) + m.group(4)
    tmp = path + '.rotate-tmp'
    with as_tenant():
        before = os.stat(path, follow_symlinks=False)
        with contextlib.suppress(FileNotFoundError):
            os.unlink(tmp)
        try:
            write_new(tmp, '\n'.join(lines), stat.S_IMODE(before.st_mode))
            new = os.stat(tmp, follow_symlinks=False)
            if (new.st_uid, new.st_gid) != (before.st_uid, before.st_gid):
                raise Stop('%s: the new file would change owner; nothing replaced' % path)
            os.replace(tmp, path)
        finally:
            with contextlib.suppress(FileNotFoundError):
                os.unlink(tmp)
    if conf_token(path) != token:
        raise Stop('%s does not read back with the new token' % path)
    return True


def backup(path, stamp):
    dst = '%s/%s.%s.pre-rotation' % (ARCHIVE, os.path.basename(path), stamp)
    text = read_conf(path)
    with as_tenant():
        if not os.path.exists(dst):
            write_new(dst, text, 0o600)
    return dst


def load_state():
    with as_tenant():
        try:
            fd = os.open(STATE, os.O_RDONLY | os.O_NOFOLLOW)
        except FileNotFoundError:
            return None
        with os.fdopen(fd) as f:
            state = json.load(f)
    if not AUTH_ID.match(state.get('old_id', '')) or not re.match(r'^\d{8}-\d{6}$', state.get('stamp', '')):
        raise Stop('%s is not a state file this script wrote' % STATE)
    return state


def save_state(state):
    with as_tenant():
        tmp = STATE + '.tmp'
        with contextlib.suppress(FileNotFoundError):
            os.unlink(tmp)
        write_new(tmp, json.dumps(state) + '\n', 0o600)
        os.replace(tmp, STATE)


# ── InfluxDB ─────────────────────────────────────────────────────────────────────────────────

def influx(*args):
    """The CLI in the InfluxDB container, on its own operator config. Its output is captured, never
    echoed: `auth` subcommands print raw tokens, so an error names only the subcommand."""
    p = subprocess.run(INFLUX + list(args) + ['--json'], stdin=subprocess.DEVNULL, capture_output=True,
                       text=True, timeout=60)
    if p.returncode != 0:
        raise Stop('influx %s failed (exit %d)' % (' '.join(args[:2]), p.returncode))
    out = json.loads(p.stdout) if p.stdout.strip() else []
    return out if isinstance(out, list) else [out]


def http(method, path, token, body=b''):
    req = urllib.request.Request(URL + path, data=body, method=method, headers={
        'Authorization': 'Token ' + token,
        'Content-Type': 'application/vnd.flux' if '/query' in path else 'text/plain; charset=utf-8'})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code


def can_write(token, bucket):
    """An empty write. InfluxDB checks the token and the bucket permission before it parses the
    body, so 204 or 400 (nothing to write) means allowed and 401/403/404 means refused."""
    code = http('POST', '/api/v2/write?org=%s&bucket=%s' % (ORG, bucket), token)
    if code in (204, 400):
        return True
    if code in (401, 403, 404):
        return False
    raise Stop('an empty write to %s answered HTTP %d' % (bucket, code))


def probe_scope(token):
    if can_write('A' * 86 + '==', BUCKET):
        raise Stop('the scope probe is broken: a made-up token was accepted')
    if not can_write(token, BUCKET):
        raise Stop('the token cannot write the %s bucket' % BUCKET)
    if can_write(token, OTHER_BUCKET):
        raise Stop('the token can write the %s bucket too' % OTHER_BUCKET)
    flux = b'from(bucket: "weewx") |> range(start: -5m) |> limit(n: 1)'
    if http('POST', '/api/v2/query?org=' + ORG, token, flux) == 200:
        raise Stop('the token can read the %s bucket' % BUCKET)


def write_only(auth, bucket_id):
    perms = auth.get('permissions') or []
    return len(perms) == 1 and perms[0].startswith('write:') and perms[0].endswith('/buckets/' + bucket_id)


def weewx_bucket_id():
    buckets = [b for b in influx('bucket', 'list', '--org', ORG) if b.get('name') == BUCKET]
    if len(buckets) != 1:
        raise Stop('expected one bucket named %s, found %d' % (BUCKET, len(buckets)))
    return buckets[0]['id']


def by_token(auths, token):
    return next((a for a in auths if a.get('token') == token), None)


def by_id(auths, auth_id):
    return next((a for a in auths if a.get('id') == auth_id), None)


# ── the sweep ────────────────────────────────────────────────────────────────────────────────

class Skipped:
    """What the sweep did not read, so its answer never claims more than it looked at."""

    def __init__(self):
        self.size = self.type = self.unreadable = 0
        self.dirs, self.mounts = [], []

    def error(self, e):
        """Something that went away since it was listed is not a gap; anything else is."""
        if not isinstance(e, (FileNotFoundError, ProcessLookupError)):
            self.unreadable += 1

    def report(self):
        say('  not read: %d over %d MB, %d of a skipped type (images, archives, databases), %d unreadable'
            % (self.size, SCAN_MAX // (1024 * 1024), self.type, self.unreadable))
        say('  not entered: %d directories named %s' % (len(self.dirs), ', '.join(sorted(SKIP_DIRS))))
        for path in self.mounts:
            say('  not entered, another filesystem: %r' % path)


def files_to_scan(skipped):
    for top in SCAN_ROOTS:
        if not os.path.isdir(top):
            continue
        dev = os.stat(top).st_dev
        for where, dirs, names in os.walk(top, onerror=skipped.error):
            dirs[:] = [d for d in dirs if _enter(os.path.join(where, d), d, dev, skipped)]
            for n in names:
                if n.lower().endswith(SKIP_SUFFIXES):
                    skipped.type += 1
                else:
                    yield os.path.join(where, n)


def _enter(path, name, dev, skipped):
    if path == STORE:              # InfluxDB's own data: it holds every token by design
        return False
    if name in SKIP_DIRS:
        skipped.dirs.append(path)
        return False
    try:
        if os.lstat(path).st_dev == dev:
            return True
        skipped.mounts.append(path)
    except OSError as e:
        skipped.error(e)
    return False


def file_holds(path, needle, skipped):
    try:
        if not stat.S_ISREG(os.lstat(path).st_mode):
            return False
        # Tenants can write in these trees: a file swapped for a link or a FIFO after the lstat must
        # not be followed or block the open, so the opened file is checked again.
        with open(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), 'rb') as f:
            st = os.fstat(f.fileno())
            if not stat.S_ISREG(st.st_mode):
                return False
            if st.st_size > SCAN_MAX:
                skipped.size += 1
                return False
            return needle in f.read(SCAN_MAX)
    except OSError as e:
        skipped.error(e)
        return False


def processes_holding(needle, skipped):
    out = []
    for pid in filter(str.isdigit, os.listdir('/proc') if os.path.isdir('/proc') else []):
        for part in ('environ', 'cmdline'):
            try:
                with open('/proc/%s/%s' % (pid, part), 'rb') as f:
                    if needle not in f.read():
                        continue
                with open('/proc/%s/comm' % pid) as f:
                    out.append('process %s (%r), in its %s' % (pid, f.read().strip(), part))
            except OSError as e:
                skipped.error(e)
    return out


def sweep(token, live):
    """(old copies nothing reads, unlisted holders, what was not read) for TOKEN on this box. Paths
    only, printed with %r so a file name cannot reach the terminal as control characters. LIVE's own
    token is the positive control: a sweep that cannot see that one proves nothing."""
    needle = token.rstrip('=').encode()
    skipped = Skipped()
    if not file_holds(LIVE, live.rstrip('=').encode(), skipped):
        raise Stop('the sweep is broken: it does not see the token in %s' % LIVE)
    deadline = time.monotonic() + SCAN_SECONDS
    copies, unlisted = [], processes_holding(needle, skipped)
    for path in files_to_scan(skipped):
        if time.monotonic() > deadline:
            raise Stop('the sweep did not finish in %d s; nothing was changed' % SCAN_SECONDS)
        if path in (LIVE, BASE) or not file_holds(path, needle, skipped):
            continue
        (copies if COPIES.search(path) else unlisted).append('%r' % path)
    return copies, unlisted, skipped


# ── the two modes ────────────────────────────────────────────────────────────────────────────

def place():
    live, base = conf_token(LIVE), conf_token(BASE)
    say('  live conf %s, rx-baseline %s' % (fp(live), fp(base)))
    bucket_id = weewx_bucket_id()
    auths = influx('auth', 'list')

    state = load_state()
    if state is None:
        if live != base:
            raise Stop('the live conf and the rx-baseline hold different tokens; settle that first')
        old = by_token(auths, live)
        if old is None:
            raise Stop('InfluxDB does not know the token in the live conf')
        state = {'old_id': old['id'], 'old_fp': fp(live), 'stamp': time.strftime('%Y%m%d-%H%M%S')}
    else:
        say('  continuing the rotation started %s' % state['stamp'])
        old = by_id(auths, state['old_id'])
        if old is None:
            raise Stop('the old token of the unfinished rotation is gone from InfluxDB')
    label = 'weewx write, minted %s by rotate_influx_token' % state['stamp']
    new = next((a for a in auths if a.get('description') == label), None)
    known = {old['token']} | ({new['token']} if new else set())
    if live not in known or base not in known:
        raise Stop('a config holds a token this rotation does not know; nothing was changed')
    if old.get('status') != 'active':
        raise Stop('the old token is not active; nothing was changed')
    if not write_only(old, bucket_id):
        raise Stop('the old token can do more than write %s, so something else may use it' % BUCKET)

    say('== sweep: who else holds %s' % fp(old['token']))
    copies, unlisted, skipped = sweep(old['token'], live)
    skipped.report()
    for path in copies:
        say('  old copy, nothing reads it: %s' % path)
    if unlisted:
        raise Stop('something not on the list holds this token; nothing was changed:\n    ' + '\n    '.join(unlisted))
    say('  no unlisted holder found in the files and processes read')

    if new is None:
        save_state(state)          # first, so an interrupted mint is found again by its label
        new = influx('auth', 'create', '--org', ORG, '--write-bucket', bucket_id, '--description', label)[0]
        say('== minted %s, authorization %s' % (fp(new['token']), new['id']))
    else:
        say('== using the token already minted: %s, authorization %s' % (fp(new['token']), new['id']))
    state.update(new_id=new['id'], new_fp=fp(new['token']))
    save_state(state)
    if new.get('status') != 'active' or not write_only(new, bucket_id):
        raise Stop('the new token is not an active, write-only token for %s' % BUCKET)
    probe_scope(new['token'])
    say('  scope: writes %s, cannot write %s, cannot read' % (BUCKET, OTHER_BUCKET))

    say('== place it in both configs (backups in conf-archive/, 0600)')
    try:
        for path in (LIVE, BASE):
            if conf_token(path) == old['token']:
                say('  backup %s' % backup(path, state['stamp']))
            set_token(path, new['token'])
    except BaseException:
        for path in (LIVE, BASE):
            try:
                set_token(path, old['token'])
            except (Stop, OSError):
                say('  COULD NOT put the old token back in %s: its backup is in %s' % (path, ARCHIVE))
        say('  a write failed; the configs now hold: live %s, rx-baseline %s' % (fp(conf_token(LIVE)), fp(conf_token(BASE))))
        raise
    readback()


def rollback():
    state = load_state()
    if state is None:
        raise Stop('no unfinished rotation on this box, so there is nothing to roll back')
    old = by_id(influx('auth', 'list'), state['old_id'])
    if old is None:
        raise Stop('the old token no longer exists in InfluxDB; it cannot be put back')
    if not write_only(old, weewx_bucket_id()) or fp(old['token']) != state.get('old_fp'):
        raise Stop('the state file names a token that is not the old weewx write token; nothing was changed')
    if old.get('status') != 'active':
        raise Stop('the old token is not active, so it was not put back; run the whole --rollback from the Mac')
    if not can_write(old['token'], BUCKET):
        raise Stop('the old token cannot write %s; the configs were left alone' % BUCKET)
    for path in (LIVE, BASE):
        set_token(path, old['token'])
    readback()


def readback():
    for path in (LIVE, BASE):
        st = os.stat(path)
        say('  %s: %s, mode %04o, owner %d:%d' % (path, fp(conf_token(path)), stat.S_IMODE(st.st_mode),
                                                 st.st_uid, st.st_gid))


def main(argv):
    if len(argv) != 2 or argv[1] not in ('place', 'rollback'):
        print('usage: rotate_influx_token_root.py place|rollback', file=sys.stderr)
        return 2
    if os.geteuid() != 0:
        print('run as root', file=sys.stderr)
        return 1
    os.umask(0o077)
    try:
        (place if argv[1] == 'place' else rollback)()
    except Stop as e:
        print('ABORT: %s' % e, file=sys.stderr)
        return 1
    except OSError as e:
        print('ABORT: %s: %s' % (e.filename or 'I/O', e.strerror or type(e).__name__), file=sys.stderr)
        return 1
    except Exception as e:         # a traceback could quote a value; the type is enough to start from
        print('ABORT: %s in the root half' % type(e).__name__, file=sys.stderr)
        return 1
    say('OK: nothing was restarted.')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
