# SPDX-License-Identifier: GPL-3.0-or-later
"""A real Mosquitto broker that a test starts and stops, and a listener that writes down every
message (S251).

The listener is a few lines of MQTT 3.1.1 of its own, not paho-mqtt: the service under test uses
that library, so a fault in it would not show in a test that shares it.
"""
import collections
import os
import shutil
import signal
import socket
import struct
import subprocess
import threading
import time

Message = collections.namedtuple('Message', 'seen topic payload retained')


def find_mosquitto():
    """The broker's program, or None. MOSQUITTO names one that is not on PATH."""
    found = os.environ.get('MOSQUITTO') or shutil.which('mosquitto')
    return found or next((p for p in ('/usr/sbin/mosquitto', '/usr/local/sbin/mosquitto')
                          if os.path.exists(p)), None)


def find_passwd():
    """Its password program: beside it, or on PATH (Debian has them in two folders)."""
    beside = find_mosquitto() + '_passwd'
    return beside if os.path.exists(beside) else shutil.which('mosquitto_passwd') or beside


def free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


def make_certificates(folder):
    """A certificate authority and a certificate for localhost, made with openssl."""
    def openssl(*args):
        subprocess.run(('openssl',) + args, cwd=folder, check=True, capture_output=True)
    openssl('req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '36500', '-subj',
            '/CN=Test authority', '-keyout', 'ca.key', '-out', 'ca.crt')
    openssl('req', '-newkey', 'rsa:2048', '-nodes', '-subj', '/CN=localhost',
            '-keyout', 'server.key', '-out', 'server.csr')
    with open(os.path.join(folder, 'names'), 'w') as f:
        f.write('subjectAltName=DNS:localhost\n')
    openssl('x509', '-req', '-in', 'server.csr', '-CA', 'ca.crt', '-CAkey', 'ca.key',
            '-CAcreateserial', '-days', '36500', '-extfile', 'names', '-out', 'server.crt')
    return os.path.join(folder, 'ca.crt')


class Broker:
    """Mosquitto. It keeps nothing on disk, so a restart forgets what it had retained. `user`,
    (name, password), is asked of clients on `port`; `tls` adds a `tls_port` that is encrypted.
    `spy_port` lets the listener in without either."""

    def __init__(self, folder, user=None, tls=False):
        self.folder, self.process = str(folder), None
        self.port, self.spy_port, self.tls_port = free_port(), free_port(), free_port()
        self.ca = None
        lines = ['per_listener_settings true', 'log_dest file %s' % self._path('mosquitto.log'),
                 'log_type all',
                 'listener %d 127.0.0.1' % self.spy_port, 'allow_anonymous true']
        guard = ['allow_anonymous true']
        if user:
            made = subprocess.run([find_passwd(), '-b', '-c',
                                   self._path('users'), user[0], user[1]], capture_output=True)
            assert made.returncode == 0, made.stderr
            guard = ['allow_anonymous false', 'password_file %s' % self._path('users')]
        lines += ['listener %d 127.0.0.1' % self.port] + guard
        if tls:
            self.ca = make_certificates(self.folder)
            lines += ['listener %d 127.0.0.1' % self.tls_port] + guard + [
                'certfile %s' % self._path('server.crt'), 'keyfile %s' % self._path('server.key')]
        with open(self._path('mosquitto.conf'), 'w') as f:
            f.write('\n'.join(lines) + '\n')

    def _path(self, name):
        return os.path.join(self.folder, name)

    def start(self):
        with open(self._path('mosquitto.out'), 'w') as out:
            self.process = subprocess.Popen(
                [find_mosquitto(), '-c', self._path('mosquitto.conf')],
                stdout=out, stderr=subprocess.STDOUT)
        deadline = time.monotonic() + 10
        while True:
            try:
                socket.create_connection(('127.0.0.1', self.spy_port), 1).close()
                return
            except OSError:
                if time.monotonic() > deadline or self.process.poll() is not None:
                    with open(self._path('mosquitto.out')) as f:
                        said = f.read()
                    raise RuntimeError('mosquitto did not start (exit code %s)\n%s' % (
                        self.process.poll(), said)) from None
                time.sleep(0.02)

    def freeze(self):
        """Alive and connected, but it answers nothing: a network that swallows everything."""
        self.process.send_signal(signal.SIGSTOP)

    def kill(self):
        if self.process:
            self.process.kill()
            self.process.wait()
            self.process = None

    def log(self):
        with open(self._path('mosquitto.log')) as f:
            return f.read()


def _text(value):
    data = value.encode('utf-8')
    return struct.pack('>H', len(data)) + data


class Listener:
    """Subscribes to everything and keeps it in `messages`. `clock()` is the time written beside
    each message."""

    def __init__(self, port, clock):
        self.messages, self.clock = [], clock
        self._socket = socket.create_connection(('127.0.0.1', port), 10)
        self._file = self._socket.makefile('rb')
        self._send(0x10, _text('MQTT') + b'\x04\x02\x00\x00' + _text('listener'))
        kind, body = self._read()
        assert kind >> 4 == 2 and body[1] == 0, 'the broker refused the listener'
        self._send(0x82, b'\x00\x01' + _text('#') + b'\x00')
        # Retained messages may come before the broker's answer or after it. Keep both.
        while self._take(*self._read()) != 9:
            pass
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _send(self, kind, body):
        assert len(body) < 128
        self._socket.sendall(bytes([kind, len(body)]) + body)

    def _read(self):
        kind = self._file.read(1)
        if not kind:
            raise EOFError
        length, shift = 0, 0
        while True:
            byte = self._file.read(1)[0]
            length |= (byte & 127) << shift
            shift += 7
            if byte < 128:
                return kind[0], self._file.read(length)

    def _take(self, kind, body):
        if kind >> 4 == 3:      # PUBLISH; the listener asked for QoS 0, so there is no id
            end = 2 + struct.unpack('>H', body[:2])[0]
            self.messages.append(Message(
                self.clock(), body[2:end].decode('utf-8'), body[end:], bool(kind & 1)))
        return kind >> 4

    def _run(self):
        try:
            while True:
                self._take(*self._read())
        except (EOFError, OSError, ValueError, IndexError):
            pass

    def on(self, topic):
        return [m for m in list(self.messages) if m.topic == topic]

    def publish(self, topic, payload):
        self._send(0x30, _text(topic) + payload.encode('utf-8'))

    def close(self):
        """Read what is left, then go. A broker that has died has closed the connection."""
        try:
            self._socket.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self._thread.join(5)
        self._socket.close()
