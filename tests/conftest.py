"""Shared setup for the whole suite (#411).

The suite used to pass only in alphabetical collection order: `pytest
tests/test_sensor_qc.py tests/test_hotswap_control.py` failed three tests, and so did a
reverse-sorted run. Two causes, both fixed here.

1. weewx is not installed in CI, so 27 test files each fake a `weewx` package in
   sys.modules. A module under test keeps whichever fake existed at its first import.
   Every file swaps in its own fake right before importing, so `rtldavis.weewx`
   belonged to whichever file was collected first. Twelve of the 18 rtldavis fakes lack
   WeeWxIOError. Installing one fake up front would not help, because each file
   replaces it. Instead this file imports the two modules that several files share
   (rtldavis, dewpoint_service) against one superset fake, so a file's own `import`
   finds the cached module. A new test for either module needs no stub of its own.
   The rtldavis and dewpoint_service tests carry no stub of their own any more (S178);
   the suite is pytest-only, so a file run as `python tests/test_x.py` is unsupported.
   The stubs stay live for influx, owm, windy, loop_json_writer and pressure_service,
   which are each imported by a single file and never had the problem.
   A new `import weewx.x` in rtldavis.py or dewpoint_service.py needs its name added
   to the superset below; a missing one fails when this file loads.

2. weewx_monitor keeps state in module-level dicts (WD, EP, BLIND), and tests leave them
   dirty. test_watchdog_escalation left WD['escalated'] set for the two
   test_reception_full_outage tests that read it without resetting. The autouse fixture
   at the bottom restores the dicts around every test.
"""
import copy
import importlib
import os
import sys
import types

import pytest

# Repo root and ops/, once. The per-file sys.path.insert shims are gone (S178).
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _path in (os.path.join(ROOT, "ops"), os.path.join(ROOT, "extensions", "readingqc"), ROOT):
    if _path not in sys.path:
        sys.path.insert(0, _path)


class WeeWxIOError(OSError):
    pass


class UnsupportedFeature(Exception):
    pass


class AbstractDevice:
    def __init__(self, *a, **k):
        pass


class AbstractConfEditor:
    pass


class BreakLoop(Exception):
    pass


class StdService:
    def __init__(self, *a, **k):
        pass

    def bind(self, event_type, handler):
        self._bound = (event_type, handler)


def _module(name, package=False, **attrs):
    m = types.ModuleType(name)
    if package:
        m.__path__ = []  # a submodule missing from sys.modules then raises ImportError
    vars(m).update(attrs)
    sys.modules[name] = m
    return m


def _install_weewx_superset():
    """The union of what the 23 rtldavis and dewpoint_service test stubs define."""
    weewx = _module(
        "weewx", package=True, __version__="5.3.1",
        # Real weewx values (US 0x01, METRIC 0x10, METRICWX 0x11). dewpoint_service
        # keys lookup tables on all three at import, so they must be distinct.
        US=1, METRIC=16, METRICWX=17,
        NEW_LOOP_PACKET="NEW_LOOP_PACKET", NEW_ARCHIVE_RECORD="NEW_ARCHIVE_RECORD",
        WeeWxIOError=WeeWxIOError, UnsupportedFeature=UnsupportedFeature)
    weewx.drivers = _module("weewx.drivers", AbstractDevice=AbstractDevice,
                            AbstractConfEditor=AbstractConfEditor)
    weewx.engine = _module("weewx.engine", StdService=StdService, BreakLoop=BreakLoop)
    # rtldavis registers its group_frequency unit by writing into these at import.
    weewx.units = _module("weewx.units", **{n: {} for n in (
        "obs_group_dict", "USUnits", "MetricUnits", "MetricWXUnits",
        "default_unit_format_dict", "default_unit_label_dict")})
    weewx.crc16 = _module("weewx.crc16", crc16=lambda *a, **k: 0)
    # rtldavis builds its archive schema from wview_extended's lists at import (DEC-0232).
    weewx.schemas = _module("weewx.schemas", package=True)
    weewx.schemas.wview_extended = _module(
        "weewx.schemas.wview_extended",
        table=[('dateTime', 'INTEGER NOT NULL PRIMARY KEY'), ('usUnits', 'INTEGER NOT NULL'),
               ('interval', 'INTEGER NOT NULL'), ('windGust', 'REAL')],
        day_summaries=[('windGust', 'scalar'), ('wind', 'VECTOR')])
    weewx.wxformulas = _module(
        "weewx.wxformulas",
        dewpointF=lambda t, h: 0.0, heatindexF=lambda t, h: 0.0,
        dewpointC=lambda t, h: 0.0, heatindexC=lambda t, h: 0.0,
        FtoC=lambda f: (f - 32.0) * 5.0 / 9.0)
    weeutil = _module("weeutil", package=True)
    weeutil.weeutil = _module(
        "weeutil.weeutil", tobool=lambda v: str(v).lower() in ("1", "true", "yes", "on"),
        # as WeeWX has it, for intervals that divide an hour
        startOfInterval=lambda ts, interval: int((ts - 1) // interval * interval))
    weeutil.logger = _module("weeutil.logger")


_install_weewx_superset()
# reading_qc (extensions/readingqc/) is imported here for the same reason: it keeps the weewx
# it finds at its first import, and tests/test_reading_qc.py needs this one.
for _name in ("rtldavis", "dewpoint_service", "reading_qc"):
    importlib.import_module(_name)


def make_driver(active_tr_ids=(0,)):
    """A bare RtldavisDriver with only the stats state populated (audit 37). __init__ is
    skipped because it spawns a subprocess. ACTIVE_TR_IDS fills activeTrIds slots in order;
    the default is one active transmitter, ID 0. A test that needs per-transmitter
    pct_good storage sets `_save_pct_good_per_transmitter` itself."""
    from rtldavis import RtldavisDriver
    d = RtldavisDriver.__new__(RtldavisDriver)
    RtldavisDriver._init_stats(d)
    for i, tr_id in enumerate(active_tr_ids):
        d.stats["activeTrIds"][i] = tr_id
    d._save_pct_good_per_transmitter = False
    return d


# The channel map a bare driver stand-in carries: ISS on 1, wind on 1, every other sensor
# absent. Use `dict(DEFAULT_CHANNELS)` so a test that edits its copy cannot leak (audit 37).
DEFAULT_CHANNELS = {'iss': 1, 'anemometer': 0, 'leaf_soil': 0,
                    'temp_hum_1': 0, 'temp_hum_2': 0, 'wind_channel': 1}


def make_cacher():
    """A DewpointCacher with no engine and an empty config (audit 37)."""
    import dewpoint_service
    return dewpoint_service.DewpointCacher(engine=None, config_dict={})


def reset_wd():
    """Put the watchdog state dict back to its quiet start (audit 37). The autouse fixture
    below restores the dicts after each test; this is for a test that needs the quiet
    start before its first step."""
    sys.modules["weewx_monitor"].WD.update(
        {'last_reset': 0.0, 'tries': 0, 'check_at': 0.0, 'escalated': False})


@pytest.fixture(autouse=True)
def _reset_decoder_exit_count():
    """The driver's consecutive-decoder-exit count (DEC-0237) is module-level, so a test
    that ends in 'rtldavis process is not running' would otherwise carry its count into the
    next one, and the third such test in a run would raise RtldavisDecoderFatal instead."""
    import rtldavis
    rtldavis._decoder_exits = 0
    rtldavis._last_frames.clear()       # the same, for the next decoder's hop schedule (DEC-0276)
    yield
    rtldavis._decoder_exits = 0
    rtldavis._last_frames.clear()


@pytest.fixture(autouse=True)
def _restore_monitor_state():
    """Give every test the weewx_monitor state dicts it found, whatever ran before.

    Every upper-case module-level dict is covered, so a new state dict written in the
    module-global style of WD and EP is protected without touching this file. The lookup
    goes through sys.modules because importing the monitor runs its pidfile guard, which
    only the files that put --test-alert in argv first may trigger. The restore is in
    place, since the module and the tests hold these dicts by reference.
    """
    wm = sys.modules.get("weewx_monitor")
    saved = {} if wm is None else {
        k: copy.deepcopy(v) for k, v in vars(wm).items() if k.isupper() and isinstance(v, dict)}
    yield
    for k, v in saved.items():
        state = getattr(wm, k)
        state.clear()
        state.update(v)
