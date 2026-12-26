# SPDX-License-Identifier: GPL-3.0-or-later
"""reading_qc.py: bad-reading checks for any WeeWX driver (DEC-0272, weewx-rtldavis#475).

WeeWX's own check, StdQC, knows a lowest and a highest value per field. This service adds what
it lacks. The design and the measurements behind every number are in
docs/PORTABLE-QC-DESIGN.md.

  Step      A reading too far from the last accepted one is refused and remembered. The next
            reading decides: back near the accepted value, and the refused one was false; near
            the refused value, and the change is real. After RESEED_S with nothing accepted the
            next reading is taken as it is, so the check cannot lock up.
  Limits    A lowest and highest value for fields stock StdQC has no line for.
  Rain      A packet or record may hold an allowance plus a rate times the time it covers.
  Records   A record the station made itself gets the limits and the rain check, and loses a
            field when a live reading inside its own period was refused and shown to be false.
            A record WeeWX made from live packets is left alone: those packets were checked.

A refused value becomes None, never zero and never the last value, and what the station worked
out from it goes with it. The log gets one line when a run of refusals starts and one when it
ends.

It must run after StdConvert, StdCalibrate and StdQC, and before StdWXCalculate and the loop
writer. The installer puts it there; at start the service checks and logs an ERROR if not.

Behind the rtldavis driver with its own checks on (`sensor_qc`, the default), it does nothing:
one real jump would otherwise be refused twice.

The rules (Step, Checker) import nothing from WeeWX. Units are worked out once per unit system
by the service, with WeeWX's own converter.
"""
import collections
import logging
import math
import time

import weewx
import weewx.units
from weewx.engine import StdService

log = logging.getLogger(__name__)

__version__ = '1.0.0'

RESEED_S = 300        # nothing accepted for this long: the next reading is taken as it is
REPEAT_HOLD_S = 120   # the same number again confirms a refused reading only after this long
RAIN_GAP_S = 300      # the time a packet's rain covers when no earlier packet had rain
KEEP_S = 86400        # how long a refusal is remembered for the record of its period
KEEP_N = 5000         # and how many at most

SERVICE = 'user.reading_qc.ReadingQC'
# Where it belongs in process_services. extensions/readingqc/install.py carries the same two
# lists; tests/test_reading_qc.py fails if they differ.
RUNS_AFTER = ('weewx.engine.StdConvert', 'weewx.engine.StdCalibrate', 'weewx.engine.StdQC')
RUNS_BEFORE = ('weewx.wxservices.StdWXCalculate', 'user.loop_json_writer.LoopJsonWriter')

# Each cycle has fresh wind, so the same number twice is two readings. Every other field may be
# a repeat of one reading: a station that sends its last value again until a new one arrives
# would otherwise confirm its own false reading.
FRESH_EVERY_PACKET = ('windSpeed', 'windGust')

WIND = ('windSpeed', 'windGust', 'windDir', 'windGustDir')
_FROM_AIR = ('dewpoint', 'heatindex', 'windchill', 'humidex', 'appTemp')
# What goes with a refused field, when the station supplied it. WeeWX works these out again
# from the checked values where it can.
GOES_WITH = {
    'outTemp': _FROM_AIR,
    'outHumidity': _FROM_AIR,
    'windSpeed': WIND + ('windchill', 'appTemp'),
    'windGust': WIND + ('windchill', 'appTemp'),
    'rain': ('rainRate',),
}

DEFAULTS = {
    'Limits': {
        'windGust': ['0', '200', 'mile_per_hour'],
        'UV': ['0', '20', 'uv_index'],
        'radiation': ['0', '1800', 'watt_per_meter_squared'],
    },
    'MaxStep': {
        'outTemp': ['4', 'degree_C'],
        'outHumidity': ['10', 'percent'],
        'windSpeed': ['20', 'meter_per_second'],
        'windGust': ['20', 'meter_per_second'],
        'UV': ['8', 'uv_index'],
    },
    'Rain': {
        'max_rate': ['400', 'mm_per_hour'],
        'allowance': ['5', 'mm'],
    },
}


def _number(value):
    """value if it is a finite number, else None. Anything else is not ours to judge."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return value if math.isfinite(value) else None


def _when(timestamp):
    """A record's time as WeeWX writes one in its log."""
    return '%s (%d)' % (time.strftime('%Y-%m-%d %H:%M:%S %Z', time.localtime(timestamp)),
                        timestamp)


def _same(a, b):
    return abs(a - b) <= 1e-9 * max(1.0, abs(a), abs(b))


# --- the rules: no WeeWX below this line, until the service --------------------------------

class Step:
    """The step rule for one field."""

    def __init__(self, hold_repeats=True):
        self.hold_repeats = hold_repeats
        self.accepted = None    # (value, time)
        self.pending = None     # (value, time first seen): the refused reading remembered

    def check(self, value, now, limit):
        """Judge one reading. Returns (ok, settled). `settled` says what this reading showed
        about the ones refused before it: 'false', 'real', 'stale' (nothing accepted for
        RESEED_S, so nothing was shown), or None when none were open or they stay open.
        Times are compared without their sign, so a clock that steps back cannot lock it."""
        accepted, pending = self.accepted, self.pending
        if accepted is None or abs(now - accepted[1]) > RESEED_S:
            self.accepted, self.pending = (value, now), None
            return True, ('stale' if pending else None)
        if abs(value - accepted[0]) <= limit:
            self.accepted, self.pending = (value, now), None
            return True, ('false' if pending else None)
        if pending is not None and abs(value - pending[0]) <= limit:
            repeat = self.hold_repeats and _same(value, pending[0])
            if not repeat or abs(now - pending[1]) >= REPEAT_HOLD_S:
                self.accepted, self.pending = (value, now), None
                return True, 'real'
            return False, None      # the same number again: remembered from its first time
        self.pending = (value, now)
        return False, None


class Resolved:
    """The settings in one unit system's own units."""

    def __init__(self, limits=None, steps=None, rain_rate=None, rain_allowance=0.0,
                 units=None):
        self.limits = limits or {}          # field -> (lowest, highest)
        self.steps = steps or {}            # field -> largest step
        self.rain_rate = rain_rate          # per hour; None turns the rain check off
        self.rain_allowance = rain_allowance
        self.units = units or {}            # field -> unit name, for the log


class Refusal:
    __slots__ = ('time', 'field', 'value', 'upward', 'state')

    def __init__(self, time, field, value, upward, state):
        self.time, self.field, self.value = time, field, value
        self.upward = upward    # above the value it was compared with
        self.state = state      # 'open' until the next readings decide, then 'false'


class Checker:
    """Every rule, for loop packets and for records the station made. It changes the dict it
    is given and writes its lines to `log`. Its only clock is each packet's own dateTime."""

    def __init__(self, logger=None):
        self.log = logger or log
        self._steps = {}
        self._rain_at = None                        # time of the last packet with rain
        self._refusals = collections.deque(maxlen=KEEP_N)
        self._runs = {}                             # field -> refusals in the run now open
        self._live = []                             # [first, last] of each stretch of packets
        self.refused = 0                            # loop values refused since the start
        self.removed = 0                            # record fields removed since the start

    # --- loop packets ---

    def loop(self, packet, rules):
        now = _number(packet.get('dateTime'))
        if now is None:
            return
        self._saw(now)
        self._forget(now)
        refused, passed = {}, {}        # field -> reason; field -> what its passing settled
        for field, (lowest, highest) in rules.limits.items():
            value = _number(packet.get(field))
            if value is None:
                continue
            if lowest <= value <= highest:
                passed[field] = None
            else:
                refused[field] = 'outside %g to %g' % (lowest, highest)
                self._remember(now, field, value, value > highest, 'false')
        rain = _number(packet.get('rain'))
        if rain is not None:
            if rules.rain_rate is not None:
                gap = RAIN_GAP_S if self._rain_at is None else max(0.0, now - self._rain_at)
                most = rules.rain_allowance + rules.rain_rate * gap / 3600.0
                if rain > most:
                    refused['rain'] = 'more than %.4g in %d s' % (most, gap)
                    self._remember(now, 'rain', rain, True, 'false')
                else:
                    passed['rain'] = None
            self._rain_at = now
        for field, limit in rules.steps.items():
            value = _number(packet.get(field))
            if value is None or field in refused:
                continue
            step = self._steps.get(field)
            if step is None:
                step = self._steps[field] = Step(field not in FRESH_EVERY_PACKET)
            last = step.accepted
            ok, settled = step.check(value, now, limit)
            if settled:
                self._settle(field, settled)
            if ok:
                passed[field] = settled
            else:
                refused[field] = '%+.4g from the last accepted %.4g, limit %.4g' % (
                    value - last[0], last[0], limit)
                self._remember(now, field, value, value > last[0], 'open')
        for field, settled in passed.items():
            if field not in refused:
                self._passed(field, packet[field], rules, settled)
        for field, reason in refused.items():
            self.refused += 1
            count = self._runs.get(field, 0)
            self._runs[field] = count + 1
            if not count:
                self.log.warning('ReadingQC: %s %s refused: %s', field,
                                 self._shown(packet[field], field, rules), reason)
        for field in refused:
            self._null(packet, field)

    def _passed(self, field, value, rules, settled):
        count = self._runs.pop(field, 0)
        if count:
            why = {'false': ': they were false', 'real': ': the change was real',
                   'stale': ': nothing was accepted for %d s' % RESEED_S}.get(settled, '')
            self.log.info('ReadingQC: %s %s accepted after %d refused%s', field,
                          self._shown(value, field, rules), count, why)

    def _settle(self, field, settled):
        for refusal in self._refusals:
            if refusal.field == field and refusal.state == 'open':
                refusal.state = 'false' if settled == 'false' else 'dropped'

    def _remember(self, now, field, value, upward, state):
        self._refusals.append(Refusal(now, field, value, upward, state))

    def _forget(self, now):
        while self._refusals and (abs(now - self._refusals[0].time) > KEEP_S
                                  or self._refusals[0].state == 'dropped'):
            self._refusals.popleft()

    def _saw(self, now):
        if self._live and 0 <= now - self._live[-1][1] <= RESEED_S:
            self._live[-1][1] = now
        else:
            self._live.append([now, now])
            del self._live[:-200]

    @staticmethod
    def _shown(value, field, rules):
        unit = rules.units.get(field)
        return '%.5g %s' % (value, unit) if unit else '%.5g' % value

    @staticmethod
    def _null(data, field):
        data[field] = None
        for other in GOES_WITH.get(field, ()):
            if other in data:
                data[other] = None

    # --- records the station made ---

    def record(self, record, rules):
        end, minutes = _number(record.get('dateTime')), _number(record.get('interval'))
        if end is None or not minutes or minutes < 0:
            return
        begin = end - minutes * 60
        removed = {}
        for field, (lowest, highest) in rules.limits.items():
            value = _number(record.get(field))
            if value is not None and not lowest <= value <= highest:
                removed[field] = 'outside %g to %g' % (lowest, highest)
        rain = _number(record.get('rain'))
        if rain is not None and rules.rain_rate is not None:
            most = rules.rain_allowance + rules.rain_rate * minutes / 60.0
            if rain > most:
                removed['rain'] = 'more than %.4g in %d min' % (most, minutes)
        for refusal in self._refusals:
            if refusal.state != 'false' or not begin < refusal.time <= end:
                continue
            field = refusal.field
            if field in removed or _number(record.get(field)) is None:
                continue
            said = 'a live reading of %s in its period was refused' % self._shown(
                refusal.value, field, rules)
            if field in ('windSpeed', 'windGust', 'rain'):
                # A sum or a highest value shows whether the station left the reading out.
                top = _number(record.get('windGust')) if field != 'rain' else rain
                if top is None:
                    top = _number(record.get(field))
                if refusal.upward and top >= refusal.value - 1e-6 * abs(refusal.value):
                    removed[field] = said
            else:
                removed[field] = said       # an average does not show it
        for field, reason in removed.items():
            if record.get(field) is None:
                continue                    # went with another field of this record
            self.removed += 1
            self.log.warning('ReadingQC: record %s: %s %s removed: %s', _when(end), field,
                             self._shown(record[field], field, rules), reason)
            self._null(record, field)
        self._note_refilled_gust(record, rules, begin, end)

    def _note_refilled_gust(self, record, rules, begin, end):
        """A gust far above its record's own mean wind, in a record no live packet covers:
        said in the log and kept. It may be a thunderstorm (design §4)."""
        if any(first <= end and last > begin for first, last in self._live):
            return
        gust, speed = _number(record.get('windGust')), _number(record.get('windSpeed'))
        limit = rules.steps.get('windGust')
        if gust is None or speed is None or limit is None or gust - speed <= limit:
            return
        self.log.info('ReadingQC: record %s: windGust %s is %.4g above its mean wind, with no '
                      'live packets to compare: kept', _when(end),
                      self._shown(gust, 'windGust', rules), gust - speed)


def misplaced(services, me=SERVICE):
    """Why `me` is in the wrong place in a process_services list, or None when it is right."""
    if me not in services:
        return 'it is not in process_services'
    at = services.index(me)
    late = [s for s in RUNS_AFTER if s in services[at:]]
    early = [s for s in RUNS_BEFORE if s in services[:at]]
    if late:
        return 'it runs before %s' % ', '.join(late)
    if early:
        return 'it runs after %s' % ', '.join(early)
    return None


# --- the WeeWX service ----------------------------------------------------------------------

def _as_list(value):
    if isinstance(value, str):
        value = value.split(',')
    return [str(v).strip() for v in value]


def _is_off(value):
    return isinstance(value, str) and value.strip().lower() in ('off', 'none', 'false', 'no')


def _is_on(value):
    return str(value).strip().lower() in ('1', 'true', 'yes', 'on', 'y', 't')


def _let_stop_through(error):
    """For an `except Exception` that a packet can reach. weewxd stops by raising its own
    `Terminate`, a plain Exception, from its signal handler, wherever the engine happens to be.
    Caught there, the stop would be lost and WeeWX would run on. Known by its name: the class
    is in the script that was started, not in a module to import."""
    if type(error).__name__ == 'Terminate':
        raise error


def _section(config, name):
    """The defaults with the user's lines over them. A deleted line gives its default back;
    `off` is how one is turned off."""
    merged = dict(DEFAULTS[name])
    try:
        merged.update(config[name])
    except (KeyError, TypeError):
        pass
    return merged


class ReadingQC(StdService):

    def __init__(self, engine, config_dict):
        super().__init__(engine, config_dict)
        try:
            config = config_dict['ReadingQC']
        except KeyError:
            config = {}
        if not _is_on(config.get('enable', True)):
            log.info('ReadingQC %s: off (enable = false)', __version__)
            return
        if self._behind_rtldavis(config_dict):
            log.info('ReadingQC %s: the rtldavis driver checks its own readings (sensor_qc); '
                     'doing nothing', __version__)
            return
        self.limits = _section(config, 'Limits')
        self.steps = _section(config, 'MaxStep')
        self.rain = _section(config, 'Rain')
        self.checker = Checker(log)
        self._resolved = {}
        self._complained = set()
        try:
            services = _as_list(config_dict['Engine']['Services']['process_services'])
        except KeyError:
            services = []
        me = '%s.%s' % (type(self).__module__, type(self).__name__)
        if me not in services:
            me = SERVICE        # the name the installer writes
        wrong = misplaced(services, me)
        if wrong:
            log.error('ReadingQC: %s. In [Engine] [[Services]] process_services, put %s after '
                      '%s and before %s, or readings go unchecked', wrong, me,
                      RUNS_AFTER[-1], ' and '.join(RUNS_BEFORE))
        log.info('ReadingQC %s: step check on %s; limits on %s; rain check %s', __version__,
                 self._listed(self.steps), self._listed(self.limits),
                 'off' if _is_off(self.rain.get('max_rate')) else 'on')
        self.bind(weewx.NEW_LOOP_PACKET, self.new_loop_packet)
        self.bind(weewx.NEW_ARCHIVE_RECORD, self.new_archive_record)

    @staticmethod
    def _behind_rtldavis(config_dict):
        try:
            stanza = config_dict[config_dict['Station']['station_type']]
        except (KeyError, TypeError):
            return False
        return stanza.get('driver') == 'user.rtldavis' and _is_on(stanza.get('sensor_qc', True))

    @staticmethod
    def _listed(section):
        on = sorted(k for k, v in section.items() if not _is_off(v))
        return ', '.join(on) or 'nothing'

    def new_loop_packet(self, event):
        rules = self._rules(event.packet)
        if rules is not None:
            self.checker.loop(event.packet, rules)

    def new_archive_record(self, event):
        # WeeWX's own records are built from packets that were checked already.
        if getattr(event, 'origin', None) != 'hardware':
            return
        rules = self._rules(event.record)
        if rules is not None:
            self.checker.record(event.record, rules)

    # --- units ---

    def _rules(self, data):
        system = data.get('usUnits')
        if system not in self._resolved:
            self._resolved[system] = self._resolve(system)
        return self._resolved[system]

    def _complain(self, key, message, *args):
        if key not in self._complained:
            self._complained.add(key)
            log.error(message, *args)

    def _resolve(self, system):
        try:
            converter = weewx.units.StdUnitConverters[system]
        except (KeyError, TypeError):
            self._complain(('units', system), 'ReadingQC: a packet has no usable usUnits (%r); '
                           'such packets are not checked', system)
            return None
        rules = Resolved()
        for field, setting in self.limits.items():
            if _is_off(setting):
                continue
            try:
                parts = _as_list(setting)
                unit = parts[2] if len(parts) > 2 else None
                lowest = self._convert(converter, float(parts[0]), unit, field)
                highest = self._convert(converter, float(parts[1]), unit, field)
            except Exception as e:
                _let_stop_through(e)
                self._complain(('Limits', field), 'ReadingQC: [[Limits]] %s = %s is not usable '
                               '(%s: %s); no limit for it', field, setting, type(e).__name__, e)
                continue
            rules.limits[field] = (lowest[0], highest[0])
            rules.units[field] = lowest[1]
        for field, setting in self.steps.items():
            if _is_off(setting):
                continue
            try:
                parts = _as_list(setting)
                unit = parts[1] if len(parts) > 1 else None
                step = self._convert(converter, float(parts[0]), unit, field, difference=True)
            except Exception as e:
                _let_stop_through(e)
                self._complain(('MaxStep', field), 'ReadingQC: [[MaxStep]] %s = %s is not '
                               'usable (%s: %s); no step check for it', field, setting,
                               type(e).__name__, e)
                continue
            rules.steps[field] = abs(step[0])
            rules.units[field] = step[1]
        rate = self.rain.get('max_rate')
        if not _is_off(rate):
            try:
                parts, more = _as_list(rate), _as_list(self.rain.get('allowance', '0'))
                rules.rain_rate = self._convert(
                    converter, float(parts[0]), parts[1] if len(parts) > 1 else None,
                    None, group='group_rainrate')[0]
                allowance = self._convert(
                    converter, float(more[0]), more[1] if len(more) > 1 else None,
                    None, group='group_rain')
                rules.rain_allowance = allowance[0]
                rules.units['rain'] = allowance[1]
            except Exception as e:
                _let_stop_through(e)
                rules.rain_rate = None
                self._complain(('Rain',), 'ReadingQC: [[Rain]] is not usable (%s: %s); no rain '
                               'check', type(e).__name__, e)
        return rules

    @staticmethod
    def _convert(converter, value, unit, field, difference=False, group=None):
        """(value in the unit system's own unit, that unit's name). A step is a difference:
        4 degree_C is 7.2 degree_F, not the 39.2 that converting the temperature 4 gives."""
        if group is None:
            group = weewx.units.getUnitGroup(field)
        if unit is None or group is None:
            return value, None      # no unit named: taken to be in the packet's own
        out = converter.convert((value, unit, group))
        if difference:
            return out[0] - converter.convert((0.0, unit, group))[0], out[1]
        return out[0], out[1]
