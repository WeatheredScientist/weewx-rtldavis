"""Offline unit tests for Cold-load Fix B (current.json) and issue #44
(windchill in the loop feed).

Cold-load Fix B: the dashboard's first-time visitor sees em-dashes because
nothing is available until the first LOOP packet writes loop-data.txt. The
fix (per the dashboard's S69 handoff + issue #44) is for loop_json_writer.py
to ALSO atomically write an identical snapshot to a second path (current.json)
on every packet -- same content, same tmp+rename pattern, different filename.

These tests drive the REAL LoopJsonWriter.new_loop() against temp file paths
and assert both files are written with identical, correct content, and that
windchill rides along the same cached-forward mechanism as the other fields.

weewx is not installed in the test/CI environment, so we stub the weewx
modules in sys.modules before importing the writer (same pattern as the
other tests here).

Run:  .venv/bin/python -m pytest tests/test_loop_json_writer.py
"""
import json
import os
import sys
import tempfile
import types

import pytest

# --- stub the weewx deps so loop_json_writer.py imports without weewx installed ---
def _pkg(name):
    m = types.ModuleType(name)
    m.__path__ = []
    sys.modules[name] = m
    return m

def _mod(name):
    m = types.ModuleType(name)
    sys.modules[name] = m
    return m

class _StdService:
    def __init__(self, *a, **k):
        pass

    def bind(self, event_type, handler):
        self._bound = (event_type, handler)


weewx = _pkg("weewx")
weewx.NEW_LOOP_PACKET = "NEW_LOOP_PACKET"
weewx_engine = _mod("weewx.engine")
weewx_engine.StdService = _StdService
weewx_units = _mod("weewx.units")
weewx_units.to_US = lambda pkt: pkt  # no-op: tests already pass US-unit packets
weewx.engine, weewx.units = weewx_engine, weewx_units

from loop_json_writer import LoopJsonWriter  # noqa: E402


def _make_writer(tmpdir):
    cfg = {'LoopJsonWriter': {
        'path': os.path.join(tmpdir, 'loop-data.txt'),
        'current_path': os.path.join(tmpdir, 'current.json'),
    }}
    return LoopJsonWriter(engine=None, config_dict=cfg)


def test_fetch_epoch_is_passed_through_even_when_ancient():
    """#172 (S82b): barometer_fetch_epoch bypasses the cache/TTL machinery —
    its whole purpose is to reveal staleness, so an old value must be
    published verbatim, never omitted the way TTL'd fields are."""
    with tempfile.TemporaryDirectory() as tmpdir:
        w = _make_writer(tmpdir)
        ancient = 1234567890 - 100_000          # far past every TTL in the file
        event = types.SimpleNamespace(packet={
            'dateTime': 1234567890, 'outTemp': 72.5,
            'barometer_fetch_epoch': ancient,
        })
        w.new_loop(event)
        with open(w.path) as f:
            data = json.load(f)
        assert data['barometer_fetch_epoch'] == ancient


def test_fetch_epoch_absent_when_never_stamped():
    with tempfile.TemporaryDirectory() as tmpdir:
        w = _make_writer(tmpdir)
        event = types.SimpleNamespace(packet={'dateTime': 1234567890, 'outTemp': 72.5})
        w.new_loop(event)
        with open(w.path) as f:
            data = json.load(f)
        assert 'barometer_fetch_epoch' not in data


def test_writes_both_paths_with_identical_content():
    with tempfile.TemporaryDirectory() as tmpdir:
        w = _make_writer(tmpdir)
        event = types.SimpleNamespace(packet={
            'dateTime': 1234567890, 'outTemp': 72.5, 'outHumidity': 41.0,
        })
        w.new_loop(event)

        with open(w.path) as f:
            loop_data = json.load(f)
        with open(w.current_path) as f:
            current_data = json.load(f)

        assert loop_data == current_data
        assert loop_data['outTemp_F'] == 72.5
        assert loop_data['dateTime'] == 1234567890


def test_current_path_defaults_alongside_loop_path():
    # The Docker image's WEEWX_ROOT is /opt/weewx-data, so the relative defaults
    # land on the same files as the old absolute ones (DEC-0211).
    with tempfile.TemporaryDirectory() as root:
        w = LoopJsonWriter(engine=None, config_dict={'WEEWX_ROOT': root})
        assert w.path == os.path.join(root, 'loop-data.txt')
        assert w.current_path == os.path.join(root, 'current.json')


def test_windchill_cached_forward_like_heatindex():
    with tempfile.TemporaryDirectory() as tmpdir:
        w = _make_writer(tmpdir)
        # First packet carries windchill; a later sparse packet omits it.
        w.new_loop(types.SimpleNamespace(packet={
            'dateTime': 1, 'windchill': 28.4, 'heatindex': 75.0,
        }))
        w.new_loop(types.SimpleNamespace(packet={'dateTime': 2}))

        # the LIVE feed: current.json is throttled since DEC-0093, so a packet
        # 1 s later is inside its interval and would still show packet 1
        with open(w.path) as f:
            data = json.load(f)

        assert data['windchill_F'] == 28.4, "windchill should be cached forward"
        assert data['heatindex_F'] == 75.0
        assert data['dateTime'] == 2


# --- Cache TTL (DEC-0053 / issue #45 provenance audit, S48) ------------------
# The regression these guard: the cache used to be unbounded, so a dead or
# SensorQC-rejected sensor kept emitting its last value forever -- stamped with
# the CURRENT packet's dateTime, making it indistinguishable from a live
# reading on the surface the dashboard actually reads.

def _make_writer_cfg(tmpdir, loop_extra=None, davis=None):
    cfg = {'LoopJsonWriter': dict({
        'path': os.path.join(tmpdir, 'loop-data.txt'),
        'current_path': os.path.join(tmpdir, 'current.json'),
    }, **(loop_extra or {}))}
    if davis is not None:
        cfg['DavisPressure'] = davis
    return LoopJsonWriter(engine=None, config_dict=cfg)


def _read(w):
    """The LIVE feed. Cache/TTL assertions belong here, not on current.json:
    since DEC-0093 the snapshot is throttled, so reading it would test the
    write cadence by accident and fail on any packet inside the interval."""
    with open(w.path) as f:
        return json.load(f)


def _read_current(w):
    with open(w.current_path) as f:
        return json.load(f)


def test_stale_field_is_omitted_not_served_under_a_live_timestamp():
    with tempfile.TemporaryDirectory() as tmpdir:
        w = _make_writer_cfg(tmpdir)
        w.new_loop(types.SimpleNamespace(packet={'dateTime': 1000, 'outTemp': 72.5}))
        # 301 s later outTemp still hasn't reappeared -- sensor dead or rejected.
        w.new_loop(types.SimpleNamespace(packet={'dateTime': 1301, 'outHumidity': 40.0}))

        data = _read(w)
        assert 'outTemp_F' not in data, "stale value must be omitted, not frozen"
        assert data['outHumidity'] == 40.0, "live fields still served"
        assert data['dateTime'] == 1301


def test_field_inside_its_ttl_is_still_cached_forward():
    with tempfile.TemporaryDirectory() as tmpdir:
        w = _make_writer_cfg(tmpdir)
        w.new_loop(types.SimpleNamespace(packet={'dateTime': 1000, 'outTemp': 72.5}))
        # 299 s later -- inside the 300 s ISS-rotation bridge, so still valid.
        w.new_loop(types.SimpleNamespace(packet={'dateTime': 1299}))

        assert _read(w)['outTemp_F'] == 72.5


def test_barometer_survives_past_the_default_ttl():
    # barometer comes from the hourly WeatherLink fetch, not the ISS rotation;
    # the default 300 s TTL would blank it for most of every hour.
    with tempfile.TemporaryDirectory() as tmpdir:
        w = _make_writer_cfg(tmpdir, davis={'fetch_interval': 3600})
        w.new_loop(types.SimpleNamespace(packet={'dateTime': 1000, 'barometer': 30.02}))
        w.new_loop(types.SimpleNamespace(packet={'dateTime': 1000 + 3000}))

        assert _read(w)['barometer_inHg'] == 30.02


def test_barometer_ttl_tracks_a_changed_fetch_interval():
    # Drift-proofing: the TTL is derived from DavisPressure's own config.
    with tempfile.TemporaryDirectory() as tmpdir:
        w = _make_writer_cfg(tmpdir, davis={'fetch_interval': 60})
        assert w._ttl('barometer_inHg') == 120
        w.new_loop(types.SimpleNamespace(packet={'dateTime': 1000, 'barometer': 30.02}))
        w.new_loop(types.SimpleNamespace(packet={'dateTime': 1121}))

        assert 'barometer_inHg' not in _read(w)


def test_expired_field_recovers_when_the_sensor_returns():
    with tempfile.TemporaryDirectory() as tmpdir:
        w = _make_writer_cfg(tmpdir)
        w.new_loop(types.SimpleNamespace(packet={'dateTime': 1000, 'outTemp': 72.5}))
        w.new_loop(types.SimpleNamespace(packet={'dateTime': 1400}))
        assert 'outTemp_F' not in _read(w)

        w.new_loop(types.SimpleNamespace(packet={'dateTime': 1450, 'outTemp': 68.1}))
        assert _read(w)['outTemp_F'] == 68.1


def test_ttl_default_is_configurable():
    with tempfile.TemporaryDirectory() as tmpdir:
        w = _make_writer_cfg(tmpdir, loop_extra={'ttl_default': 60})
        w.new_loop(types.SimpleNamespace(packet={'dateTime': 1000, 'outTemp': 72.5}))
        w.new_loop(types.SimpleNamespace(packet={'dateTime': 1061}))

        assert 'outTemp_F' not in _read(w)


# --- Calm-windDir expiry is DEBUG, not WARNING (issue #74, S52) ---------------
# The driver deliberately reports wind_dir = None while calm, so any >= TTL
# calm stretch expires windDir by design -- ~7 spurious WARNINGs/day was
# desensitizing the watch for real sensor failures.

def test_calm_winddir_expiry_logs_debug_not_warning(caplog):
    import logging
    with tempfile.TemporaryDirectory() as tmpdir:
        w = _make_writer_cfg(tmpdir)
        # calm: windSpeed 0.0 keeps refreshing, windDir last seen at t=1000
        w.new_loop(types.SimpleNamespace(packet={
            'dateTime': 1000, 'windSpeed': 0.0, 'windDir': 200.0}))
        with caplog.at_level(logging.DEBUG, logger='loop_json_writer'):
            w.new_loop(types.SimpleNamespace(packet={
                'dateTime': 1301, 'windSpeed': 0.0}))
        assert 'windDir' not in _read(w), "expiry itself is unchanged (DEC-0053)"
        warnings = [r for r in caplog.records if r.levelno >= logging.WARNING]
        assert not warnings, "calm windDir expiry must not WARN (#74)"
        debugs = [r for r in caplog.records if r.levelno == logging.DEBUG
                  and 'windDir' in r.getMessage()]
        assert debugs, "the expiry is still logged, at DEBUG"


def test_winddir_expiry_with_wind_still_warns(caplog):
    import logging
    with tempfile.TemporaryDirectory() as tmpdir:
        w = _make_writer_cfg(tmpdir)
        w.new_loop(types.SimpleNamespace(packet={
            'dateTime': 1000, 'windSpeed': 5.0, 'windDir': 200.0}))
        # wind is blowing but direction vanished for a full TTL: anomalous
        with caplog.at_level(logging.DEBUG, logger='loop_json_writer'):
            w.new_loop(types.SimpleNamespace(packet={
                'dateTime': 1301, 'windSpeed': 5.0}))
        warnings = [r for r in caplog.records if r.levelno >= logging.WARNING
                    and 'windDir' in r.getMessage()]
        assert warnings, "windDir expiry with nonzero wind stays a WARNING"


def test_winddir_expiry_with_windspeed_also_expired_warns(caplog):
    import logging
    with tempfile.TemporaryDirectory() as tmpdir:
        w = _make_writer_cfg(tmpdir)
        w.new_loop(types.SimpleNamespace(packet={
            'dateTime': 1000, 'windSpeed': 0.0, 'windDir': 200.0}))
        # BOTH wind fields go silent -- a real dropout, not calm; the last
        # cached windSpeed 0.0 is itself expired and must not count as calm
        with caplog.at_level(logging.DEBUG, logger='loop_json_writer'):
            w.new_loop(types.SimpleNamespace(packet={
                'dateTime': 1301, 'outTemp': 70.0}))
        warnings = [r for r in caplog.records if r.levelno >= logging.WARNING
                    and 'windDir' in r.getMessage()]
        assert warnings, "expired windSpeed is a dropout, not calm (#74)"


def test_calm_winddir_recovery_logs_debug_not_info(caplog):
    import logging
    with tempfile.TemporaryDirectory() as tmpdir:
        w = _make_writer_cfg(tmpdir)
        w.new_loop(types.SimpleNamespace(packet={
            'dateTime': 1000, 'windSpeed': 0.0, 'windDir': 200.0}))
        w.new_loop(types.SimpleNamespace(packet={
            'dateTime': 1301, 'windSpeed': 0.0}))          # calm expiry (DEBUG)
        with caplog.at_level(logging.DEBUG, logger='loop_json_writer'):
            w.new_loop(types.SimpleNamespace(packet={
                'dateTime': 1350, 'windSpeed': 3.0, 'windDir': 210.0}))
        assert _read(w)['windDir'] == 210.0
        infos = [r for r in caplog.records if r.levelno == logging.INFO
                 and 'recovered' in r.getMessage()]
        assert not infos, "recovery from a calm expiry must be DEBUG too (#74)"


# --- current.json cadence (DEC-0093, S84) ----------------------------------
# current.json is a cold-load snapshot, not a live feed: throttled to
# current_interval (default 60 s) while loop-data.txt stays per-packet, because
# its dateTime is a liveness signal behind a hard 30 s consumer gate.

def _pkt(ts, **kw):
    return types.SimpleNamespace(packet=dict({'dateTime': ts,
                                              'outTemp': 70.0}, **kw))


def test_current_json_throttled_but_loop_data_is_not():
    """The core of DEC-0093: same payload, two cadences."""
    with tempfile.TemporaryDirectory() as tmpdir:
        w = _make_writer_cfg(tmpdir, loop_extra={'current_interval': 60})
        w.new_loop(_pkt(1000, outTemp=70.0))          # first packet: both
        assert _read_current(w)['outTemp_F'] == 70.0

        w.new_loop(_pkt(1003, outTemp=71.0))          # +3 s: loop only
        assert _read(w)['outTemp_F'] == 71.0          # live feed advanced
        assert _read_current(w)['outTemp_F'] == 70.0  # snapshot held
        assert _read_current(w)['dateTime'] == 1000


def test_current_json_refreshes_once_the_interval_elapses():
    with tempfile.TemporaryDirectory() as tmpdir:
        w = _make_writer_cfg(tmpdir, loop_extra={'current_interval': 60})
        w.new_loop(_pkt(1000, outTemp=70.0))
        w.new_loop(_pkt(1059, outTemp=71.0))          # 59 s: still inside
        assert _read_current(w)['dateTime'] == 1000
        w.new_loop(_pkt(1060, outTemp=72.0))          # 60 s: due
        assert _read_current(w)['dateTime'] == 1060
        assert _read_current(w)['outTemp_F'] == 72.0


def test_first_packet_always_writes_current_json():
    """A restart must not leave the previous run's snapshot standing for a
    whole interval — the first packet republishes immediately."""
    with tempfile.TemporaryDirectory() as tmpdir:
        w = _make_writer_cfg(tmpdir, loop_extra={'current_interval': 3600})
        w.new_loop(_pkt(5000, outTemp=61.0))
        assert _read_current(w)['dateTime'] == 5000


def test_current_interval_zero_restores_per_packet_writes():
    """The S43-S84 behavior stays reachable by config."""
    with tempfile.TemporaryDirectory() as tmpdir:
        w = _make_writer_cfg(tmpdir, loop_extra={'current_interval': 0})
        w.new_loop(_pkt(1000, outTemp=70.0))
        w.new_loop(_pkt(1002, outTemp=71.0))
        assert _read_current(w)['dateTime'] == 1002
        assert _read_current(w) == _read(w)


def test_default_interval_is_60s_and_configurable():
    w = LoopJsonWriter(engine=None, config_dict={})
    assert w.current_interval == 60
    w2 = LoopJsonWriter(engine=None, config_dict={
        'LoopJsonWriter': {'current_interval': '30'}})
    assert w2.current_interval == 30


def test_backwards_clock_still_refreshes_current_json():
    """A station clock correction can step dateTime backwards. Treating a
    negative elapsed as 'not due' would freeze the snapshot until real time
    caught up, which could be hours."""
    with tempfile.TemporaryDirectory() as tmpdir:
        w = _make_writer_cfg(tmpdir, loop_extra={'current_interval': 60})
        w.new_loop(_pkt(9000, outTemp=70.0))
        w.new_loop(_pkt(1000, outTemp=71.0))          # clock stepped back
        assert _read_current(w)['dateTime'] == 1000


def test_failed_current_write_retries_on_the_next_packet():
    """_current_last must only advance on a successful write, or one transient
    failure would suppress the snapshot for a whole extra interval."""
    with tempfile.TemporaryDirectory() as tmpdir:
        w = _make_writer_cfg(tmpdir, loop_extra={'current_interval': 60})
        w.new_loop(_pkt(1000, outTemp=70.0))
        # make the snapshot write fail: point it at an unwritable directory
        w.current_path = os.path.join(tmpdir, 'nope', 'current.json')
        w.new_loop(_pkt(1100, outTemp=71.0))          # due, but fails
        assert w._current_last == 1000                # not advanced
        w.current_path = os.path.join(tmpdir, 'current2.json')
        w.new_loop(_pkt(1105, outTemp=72.0))          # retries immediately
        with open(w.current_path) as f:
            assert json.load(f)['dateTime'] == 1105


def test_loop_data_written_on_every_packet_regardless():
    """The liveness path must never be throttled (30 s proxy gate)."""
    with tempfile.TemporaryDirectory() as tmpdir:
        w = _make_writer_cfg(tmpdir, loop_extra={'current_interval': 3600})
        for i, ts in enumerate((1000, 1002, 1005, 1007)):
            w.new_loop(_pkt(ts, outTemp=70.0 + i))
            assert _read(w)['dateTime'] == ts


# --- DEC-0211: the extension build (#440) ---

def test_relative_paths_resolve_against_weewx_root():
    with tempfile.TemporaryDirectory() as root:
        w = LoopJsonWriter(engine=None, config_dict={
            'WEEWX_ROOT': root,
            'LoopJsonWriter': {'path': 'feed/loop-data.txt',
                               'current_path': 'feed/current.json'}})
        assert w.path == os.path.join(root, 'feed', 'loop-data.txt')
        assert w.current_path == os.path.join(root, 'feed', 'current.json')


def test_absolute_paths_pass_through_unchanged():
    # Prod sets absolute paths; WEEWX_ROOT must not touch them.
    with tempfile.TemporaryDirectory() as tmpdir:
        w = LoopJsonWriter(engine=None, config_dict={
            'WEEWX_ROOT': '/somewhere/else',
            'LoopJsonWriter': {'path': os.path.join(tmpdir, 'a.txt'),
                               'current_path': os.path.join(tmpdir, 'b.json')}})
        assert w.path == os.path.join(tmpdir, 'a.txt')
        assert w.current_path == os.path.join(tmpdir, 'b.json')


def test_output_directories_are_created_at_startup():
    with tempfile.TemporaryDirectory() as root:
        w = LoopJsonWriter(engine=None, config_dict={
            'WEEWX_ROOT': root,
            'LoopJsonWriter': {'path': 'feed/loop-data.txt',
                               'current_path': 'other/current.json'}})
        assert os.path.isdir(os.path.join(root, 'feed'))
        assert os.path.isdir(os.path.join(root, 'other'))
        w.new_loop(_pkt(1000, outTemp=70.0))
        assert _read(w)['outTemp_F'] == 70.0


def test_uncreatable_directory_does_not_stop_startup():
    # A file where the directory should be: makedirs fails, the service must
    # still construct (the per-packet write then logs its own error).
    with tempfile.TemporaryDirectory() as root:
        blocker = os.path.join(root, 'feed')
        open(blocker, 'w').close()
        w = LoopJsonWriter(engine=None, config_dict={
            'WEEWX_ROOT': root, 'LoopJsonWriter': {'path': 'feed/loop-data.txt'}})
        w.new_loop(_pkt(1000, outTemp=70.0))      # logs an error, does not raise


def test_barometer_uses_default_ttl_without_a_davispressure_section():
    # No [DavisPressure] means no hourly fetcher to wait for; a dead barometer
    # must expire on ttl_default, not be served stale for two hours.
    with tempfile.TemporaryDirectory() as tmpdir:
        w = _make_writer_cfg(tmpdir)
        assert w._ttl('barometer_inHg') == 300
        w.new_loop(_pkt(1000, barometer=30.02))
        w.new_loop(_pkt(1000 + 301))
        assert 'barometer_inHg' not in _read(w)


def test_barometer_long_ttl_only_with_a_davispressure_section():
    with tempfile.TemporaryDirectory() as tmpdir:
        w = _make_writer_cfg(tmpdir, davis={})
        assert w._ttl('barometer_inHg') == 7200   # 2 x the 3600 s default


def test_every_write_carries_the_writer_version():
    import loop_json_writer
    assert loop_json_writer.__version__ == '1.2.2'
    assert loop_json_writer.CONTRACT == '1.2'
    with tempfile.TemporaryDirectory() as tmpdir:
        w = _make_writer(tmpdir)
        w.new_loop(_pkt(1000, outTemp=70.0))
        for path in (w.path, w.current_path):
            with open(path) as f:
                feed = json.load(f)
            assert feed['writer'] == 'loop_json_writer/1.2.2'
            assert feed['contract'] == '1.2'


# --- WeeWX's stop (S247) --------------------------------------------------------------------

class Terminate(Exception):
    """As weewxd's own, which its SIGTERM handler raises wherever the engine happens to be."""


def _fail_in(place, error, monkeypatch):
    """Raise `error` at one of the points where the writer catches what goes wrong. Returns
    the packet that gets there."""
    import loop_json_writer

    def fail(*args):
        raise error

    if place == 'unit conversion':
        monkeypatch.setattr(loop_json_writer.weewx.units, 'to_US', fail)
    elif place == 'file write':
        monkeypatch.setattr(loop_json_writer.os, 'replace', fail)
    else:
        return _pkt(1000, outTemp=type('Odd', (), {'__float__': fail})())
    return _pkt(1000, outTemp=70.0)


_PLACES = pytest.mark.parametrize('place', ['unit conversion', 'file write', 'value'])


@_PLACES
def test_the_stop_of_weewx_is_let_through(place, tmp_path, monkeypatch):
    w = _make_writer(str(tmp_path))
    packet = _fail_in(place, Terminate(), monkeypatch)
    with pytest.raises(Terminate):
        w.new_loop(packet)


@_PLACES
def test_any_other_error_still_does_not_stop_weewx(place, tmp_path, monkeypatch):
    w = _make_writer(str(tmp_path))
    w.new_loop(_fail_in(place, RuntimeError('odd'), monkeypatch))
