# Copyright 2016-2020 Matthew Wall
# Distributed under the terms of the GNU Public License (GPLv3)
# SPDX-License-Identifier: GPL-3.0-only
#
#-------
# 2026 patched by WeatheredScientist
#   github.com/WeatheredScientist/weewx-rtldavis
#
#   GPLv3 section 5(a) modification notice. THIS IS A MODIFIED VERSION of the
#   weewx-influx uploader. Chain: matthewwall/weewx-influx -> david-lutz/
#   weewx-influx2 (InfluxDB 2.x port; the base we install) -> patched here.
#   It reports VERSION '0.20+ws.4' so the difference is visible in the logs.
#
#   2026-10-29  SPDX tag changed from GPL-3.0-or-later to GPL-3.0-only: upstream's
#               header says GPLv3 and its license file is the plain GPLv3 text, with no
#               "or any later version" grant for us to repeat (DEC-0226).
#
#   2026-07-04  handle_exception() called `e.read.decode()` -- a missing pair of
#               parens, so it raised AttributeError on the method object instead
#               of reporting the HTTP error body. Now `e.read().decode()`.
#   2026-07-04  post_request() unconditionally used ssl._create_unverified_context()
#               for https endpoints, silently disabling certificate verification.
#               Now verifies by default; opt out with verify_ssl = false for a
#               self-signed or internal endpoint.
#   2026-07-04  the CLI read os.environ['INFLUX_HOST'/'INFLUX_ORG'/'INFLUX_TOKEN']
#               directly, raising KeyError at option-parse time when they are unset.
#               Now os.environ.get(). Also fixed the "InluxDfB" help-text typos.
#   2026-07-05  per-record loginf() calls ("Add Bindding Tag", "tags = ...") demoted
#               to logdbg -- they fired on every record and flooded weewx.log.
#   2026-07-04  distutils StrictVersion replaced with a tuple compare (distutils is
#               gone in Python 3.12+; this image runs 3.14).
#   2026-08-21  NAS-LEASE courtesy yield (opt-in `lease_dir`): raised post_interval
#               to 1800s while another tenant's shared-NAS lease was held.
#   2026-11-18  that yield REMOVED (DEC-0242): it had nothing left to yield to since
#               DEC-0141. `lease_dir` is still accepted and ignored, with one INFO
#               line, so a config that sets it keeps starting.
#   2026-12-22  loop packets that share a second (a wind reading cleared late travels
#               with the packet that cleared it, DEC-0259) each get their own
#               nanosecond, so the later one no longer overwrites the earlier one's
#               fields. Archive records are untouched. (ws.3 -> ws.4)
#   2026-12-25  a packet or record with none of the chosen values is skipped. It was sent as
#               a point without fields, which InfluxDB refuses (400), and each one held the
#               queue through three tries (no version bump until released).
#   2026-12-25  an archive record waits while InfluxDB does not answer (no connection, or 502,
#               503 or 504) and is no longer dropped after max_tries. What was queued behind
#               it waits too (#727, DEC-0271; no version bump until released).
#
#   Full narrative and upstreaming status: CHANGES-FROM-UPSTREAM.md.
#
#-------

"""
Influx is a platform for collecting, storing, and managing time-series data.

http://influxdata.com

This is a weewx extension that uploads data to an Influx server.

Database Configuration and Access

When it starts up, this extension will attempt to create the influx bucket.

To disable bucket creation, set create_bucket=False.

If credentials for a database administrator were provided, it will use those
credentials.  Otherwise, it will use the username/password credentials.

All other access to the influx database uses the username/password credentials
(non database administrator), if provided.

Minimal Configuration

Org, bucket and token are required.  All weewx variables will be uploaded using
weewx names and default units and formatting.

[StdRESTful]
    [[Influx]]
        server_url = http://localhost:8086
        org = ORG_NAME
        bucket = BUCKET
        token = TOKEN

Customization: line format and database structure

This uploader supports two different formats for the influx line protocol.

[StdRESTful]
    [[Influx]]
        line_format = multi-line # options are multi-line or single-line

The single-line format results in the following:

  record[tags] name0=x,name1=y,name2=z ts

The multi-line format results in the following:

  name0[tags] value=x ts
  name1[tags] value=y ts
  name2[tags] value=z ts
  ...

Which format should you use?  It depends on how you want the data to end up in
influx.  For influx, think of measurement name as table, tags and column names,
and fields as unindexed columns.

For example, consider these data points:

{'H19': 528, 'VPV': 63.68, 'I': 600, 'H21': 115, 'H20': 19, 'H23': 93, 'H22': 23, 'V': 13.41, 'CS': 5, 'PPV': 9}
{'H19': 528, 'VPV': 63.68, 'I': 600, 'H21': 115, 'H20': 19, 'H23': 93, 'H22': 23, 'V': 14.43, 'CS': 5, 'PPV': 9}
{'H19': 528, 'VPV': 63.71, 'I': 600, 'H21': 115, 'H20': 19, 'H23': 93, 'H22': 23, 'V': 13.43, 'CS': 5, 'PPV': 9}
{'H19': 528, 'VPV': 63.74, 'I': 600, 'H21': 115, 'H20': 19, 'H23': 93, 'H22': 23, 'V': 13.43, 'CS': 5, 'PPV': 9}

A single-line configuration:

Results in this:

> select * from value
name: value
time                CS H19 H20 H21 H22 H23 I   PPV V     VPV   binding
----                -- --- --- --- --- --- -   --- -     ---   -------
1536086335000000000 5  528 19  115 23  93  0.6 9   13.41 63.68 loop
1536086337000000000 5  528 19  115 23  93  0.6 9   13.43 63.68 loop
1536086339000000000 5  528 19  115 23  93  0.6 9   13.43 63.71 loop
1536086341000000000 5  528 19  115 23  93  0.6 9   13.43 63.74 loop

A multi-line configuration:

Results in this:

> select * from VPV
name: value
time                VPV
----                ---
1536086335000000000 63.68
1536086337000000000 63.68
1536086339000000000 63.71
1536086341000000000 63.74

Customization: controlling which variables are uploaded

When an input map is specified, only variables in that map will be uploaded.
The 'units' parameter can be used to specify which units should be used for
the input, independent of the local weewx units.

[StdRESTful]
    [[Influx]]
        server_url = http://localhost:8086
        org = ORG_NAME
        bucket = BUCKET
        token = TOKEN
        tags = station=A
        [[[inputs]]]
            [[[[barometer]]]]
                units = inHg
                name = barometer_inHg
                format = %.3f
            [[[[outTemp]]]]
                units = degree_F
                name = outTemp_F
                format = %.1f
            [[[[outHumidity]]]]
                name = outHumidity
                format = %03.0f
            [[[[windSpeed]]]]
                units = mph
                name = windSpeed_mph
                format = %.2f
            [[[[windDir]]]]
                format = %03.0f
"""

try:
    # Python 3
    import queue
except ImportError:
    # Python 2
    import Queue as queue  # type: ignore[no-redef]
import base64
import os
# from distutils.version import StrictVersion
# distutils removed in Python 3.12+; use tuple version comparison instead
def _ver_tuple(v): return tuple(int(x) for x in v.split('.')[:3])
try:
    # Python 3
    import http.client as http_client
except ImportError:
    # Python 2
    import httplib as http_client  # type: ignore[no-redef]
import socket
try:
    # Python 3
    from urllib.parse import urlparse, urlencode
    from urllib.request import urlopen, Request
    from urllib.error import HTTPError, URLError
except ImportError:
    # Python 2
    from urlparse import urlparse  # type: ignore[no-redef]
    from urllib import urlencode  # type: ignore[attr-defined,no-redef]
    from urllib2 import urlopen, Request, HTTPError, URLError  # type: ignore[no-redef]
    from httplib import BadStatusLine
import sys
import threading

import weewx
import weewx.restx
import weewx.units
from weeutil.weeutil import to_bool, accumulateLeaves

# '+ws.N' = PEP 440 local version: upstream base 0.20, WeatheredScientist patch N.
# Not stock upstream -- see the modification notice at the top of this file.
VERSION = "0.20+ws.4"

REQUIRED_WEEWX = "3.5.0"
if _ver_tuple(weewx.__version__) < _ver_tuple(REQUIRED_WEEWX):
    raise weewx.UnsupportedFeature("weewx %s or greater is required, found %s"
                                   % (REQUIRED_WEEWX, weewx.__version__))

try:
    # Test for new-style weewx logging by trying to import weeutil.logger
    import weeutil.logger
    import logging
    log = logging.getLogger(__name__)

    def logdbg(msg):
        log.debug(msg)

    def loginf(msg):
        log.info(msg)

    def logerr(msg):
        log.error(msg)

except ImportError:
    # Old-style weewx logging
    import syslog

    def logmsg(level, msg):
        syslog.syslog(level, 'restx: Influx: %s:' % msg)

    def logdbg(msg):
        logmsg(syslog.LOG_DEBUG, msg)

    def loginf(msg):
        logmsg(syslog.LOG_INFO, msg)

    def logerr(msg):
        logmsg(syslog.LOG_ERR, msg)

# some unit labels are rather lengthy.  this reduces them to something shorter.
UNIT_REDUCTIONS = {
    'degree_F': 'F',
    'degree_C': 'C',
    'inch': 'in',
    'mile_per_hour': 'mph',
    'mile_per_hour2': 'mph',
    'km_per_hour': 'kph',
    'km_per_hour2': 'kph',
    'knot': 'knot',
    'knot2': 'knot',
    'meter_per_second': 'mps',
    'meter_per_second2': 'mps',
    'degree_compass': None,
    'watt_per_meter_squared': 'Wpm2',
    'uv_index': None,
    'percent': None,
    'unix_epoch': None,
}

# observations that should be skipped when obs_to_upload is 'most'
OBS_TO_SKIP = ['dateTime', 'interval', 'usUnits']

MAX_SIZE = 1000000

# return the units label for an observation
def _get_units_label(obs, unit_system, unit_type=None):
    if unit_type is None:
        (unit_type, _) = weewx.units.getStandardUnitType(unit_system, obs)
    return UNIT_REDUCTIONS.get(unit_type, unit_type)

# get the template for an observation based on the observation key
def _get_template(obs_key, overrides, append_units_label, unit_system):
    tmpl_dict = dict()
    if append_units_label:
        unit_type = overrides.get('units')
        label = _get_units_label(obs_key, unit_system, unit_type)
        if label is not None:
            tmpl_dict['name'] = "%s_%s" % (obs_key, label)
    for x in ['name', 'format', 'units']:
        if x in overrides:
            tmpl_dict[x] = overrides[x]
    return tmpl_dict


class Influx(weewx.restx.StdRESTbase):
    def __init__(self, engine, cfg_dict):
        """This service recognizes standard restful options plus the following:

        Required parameters:

        org: InfluxDB 2.x Organization Name

        bucket: bucket to write data to

        token: InfluxDB 2.x Authorization Token

        Optional parameters:

        server_url: InfluxDB Server URL
        Default is http://localhost:8086

        measurement: name of the measurement
        Default is 'record'

        tags: comma-delimited list of name=value pairs to identify the
        measurement.  tags cannot contain spaces.
        Default is None

        loop_bucket: bucket to write loop records to, if different than
        archive records.
        Default is the 'bucket' parameter

        line_format: which line protocol format to use.  Possible values are
        single-line or multi-line.
        Default is single-line

        append_units_label: should units label be appended to name
        Default is True

        obs_to_upload: Which observations to upload.  Possible values are
        most, none, or all.  When none is specified, only items in the inputs
        list will be uploaded.  When all is specified, all observations will be
        uploaded, subject to overrides in the inputs list.
        Default is most

        inputs: dictionary of weewx observation names with optional upload
        name, format, and units
        Default is None

        binding: options include "loop", "archive", or "loop,archive"
        Default is archive

        add_binding_tag: Whether or not to include the binding (archive
        or loop) as a tag for each data point.
        Default is True

        verify_ssl: verify the server's TLS certificate when server_url is
        https. Set to False only for self-signed / internal endpoints.
        Default is True

        max_tries: how often to try a post before dropping it. An archive
        record that gets no answer from InfluxDB is not dropped: it is tried
        again until InfluxDB answers or WeeWX stops.
        Default is 3
        """
        super(Influx, self).__init__(engine, cfg_dict)
        loginf("service version is %s" % VERSION)
        site_dict = weewx.restx.get_site_dict(cfg_dict, 'Influx', 'org', 'bucket', 'token')
        if site_dict is None:
            return

        loginf("Org is %s" % site_dict['org'])
        loginf("Bucket is %s" % site_dict['bucket'])
        if site_dict.get('loop_bucket') is not None:
            loginf("Loop Bucket is %s" % site_dict['loop_bucket'])

        site_dict.setdefault('server_url', 'http://localhost:8086')
        site_dict.setdefault('loop_bucket', site_dict['bucket'])
        site_dict.setdefault('tags', None)
        site_dict.setdefault('line_format', 'single-line')
        site_dict.setdefault('obs_to_upload', 'most')
        site_dict.setdefault('append_units_label', True)
        site_dict.setdefault('augment_record', True)
        site_dict.setdefault('measurement', 'record')
        site_dict.setdefault('add_binding_tag', True)
        site_dict.setdefault('verify_ssl', True)
        # DEC-0242: the NAS-LEASE yield is gone, but a config that still sets
        # lease_dir must keep starting: InfluxThread takes **site_dict, so an
        # unknown key would be a TypeError and stop weewxd.
        if site_dict.pop('lease_dir', None) is not None:
            loginf("lease_dir is no longer used and is ignored; "
                   "remove it from [[Influx]]")

        site_dict['append_units_label'] = to_bool(
            site_dict.get('append_units_label'))
        site_dict['augment_record'] = to_bool(site_dict.get('augment_record'))
        site_dict['verify_ssl'] = to_bool(site_dict.get('verify_ssl'))

        usn = site_dict.get('unit_system', None)
        if usn in weewx.units.unit_constants:
            site_dict['unit_system'] = weewx.units.unit_constants[usn]
            loginf("desired unit system is %s" % usn)

        if 'inputs' in cfg_dict['StdRESTful']['Influx']:
            site_dict['inputs'] = dict(
                cfg_dict['StdRESTful']['Influx']['inputs'])

        # if we are supposed to augment the record with data from weather
        # tables, then get the manager dict to do it.  there may be no weather
        # tables, so be prepared to fail.
        try:
            if site_dict.get('augment_record'):
                _manager_dict = weewx.manager.get_manager_dict_from_config(
                    cfg_dict, 'wx_binding')
                site_dict['manager_dict'] = _manager_dict
        except weewx.UnknownBinding:
            pass

        if 'tags' in site_dict:
            if isinstance(site_dict['tags'], list):
                site_dict['tags'] = ','.join(site_dict['tags'])
            loginf("tags %s" % site_dict['tags'])

        # we can bind to loop packets and/or archive records
        binding = site_dict.pop('binding', 'archive')
        if isinstance(binding, list):
            binding = ','.join(binding)
        loginf('binding is %s' % binding)

        data_queue = queue.Queue()
        try:
            data_thread = InfluxThread(data_queue, **site_dict)
        except weewx.ViolatedPrecondition as e:
            loginf("Data will not be posted: %s" % e)
            return
        data_thread.start()

        if 'loop' in binding.lower():
            self.loop_queue = data_queue
            self.loop_thread = data_thread
            self.bind(weewx.NEW_LOOP_PACKET, self.new_loop_packet)
        if 'archive' in binding.lower():
            self.archive_queue = data_queue
            self.archive_thread = data_thread
            self.bind(weewx.NEW_ARCHIVE_RECORD, self.new_archive_record)
        loginf("Data will be uploaded to %s" % site_dict['server_url'])

    def shutDown(self):
        # A held record would use up WeeWX's 20 s wait for the thread, so let it go first.
        for name in ('loop_thread', 'archive_thread'):
            if hasattr(self, name):
                getattr(self, name).stopping.set()
        super(Influx, self).shutDown()

    def new_loop_packet(self, event):
        data = {'binding': 'loop'}
        data.update(event.packet)
        self.loop_queue.put(data)

    def new_archive_record(self, event):
        data = {'binding': 'archive'}
        data.update(event.record)
        self.archive_queue.put(data)


class InfluxThread(weewx.restx.RESTThread):

    def __init__(self, queue, server_url, org, bucket, token,
                 loop_bucket=None,
                 line_format='single-line',
                 measurement='record', tags=None,
                 unit_system=None, augment_record=True,
                 inputs=dict(), obs_to_upload='most', append_units_label=True,
                 add_binding_tag=True,
                 verify_ssl=True,
                 skip_upload=False,
                 manager_dict=None,
                 post_interval=None, max_backlog=MAX_SIZE, stale=None,
                 log_success=True, log_failure=True,
                 timeout=60, max_tries=3, retry_wait=5):
        super(InfluxThread, self).__init__(queue,
                                           protocol_name='Influx',
                                           manager_dict=manager_dict,
                                           post_interval=post_interval,
                                           max_backlog=max_backlog,
                                           stale=stale,
                                           log_success=log_success,
                                           log_failure=log_failure,
                                           max_tries=max_tries,
                                           timeout=timeout,
                                           retry_wait=retry_wait)
        self.org = org
        self.bucket = bucket
        self.token = token
        self.loop_bucket = loop_bucket
        self.measurement = measurement
        self.tags = tags
        self.obs_to_upload = obs_to_upload
        self.append_units_label = append_units_label
        self.inputs = inputs
        self.server_url = server_url
        self.skip_upload = to_bool(skip_upload)
        self.unit_system = unit_system
        self.augment_record = augment_record
        self.templates = dict()
        self.line_format = line_format
        self.add_binding_tag = to_bool(add_binding_tag)
        self.verify_ssl = to_bool(verify_ssl)
        self._loop_stamp = (None, 0)    # last loop dateTime, and how many shared it
        self.stopping = threading.Event()
        self._is_archive = False        # is the point being posted an archive record?
        self._no_answer = None          # why the last try got no answer, if it got none

    def _timestamp_ns(self, binding, date_time):
        """The point's time. InfluxDB overwrites a field written twice at one time in one
        series, and packet times are whole seconds, so a loop packet in the same second as
        the last one goes a nanosecond after it."""
        stamp = date_time * 1000000000
        if binding != 'loop':
            return stamp
        last, shared = self._loop_stamp
        shared = shared + 1 if date_time == last else 0
        self._loop_stamp = (date_time, shared)
        return int(stamp) + shared

    def get_record(self, record, dbm):
        # We allow the superclass to add stuff to the record only if the user
        # requests it
        if self.augment_record and dbm:
            record = super(InfluxThread, self).get_record(record, dbm)
        if self.unit_system is not None:
            record = weewx.units.to_std_system(record, self.unit_system)
        return record

    def format_url(self, record):
        bucket = self.loop_bucket if record.get('binding', None) == "loop" else self.bucket
        return '%s/api/v2/write?%s' % (self.server_url, urlencode({'org': self.org, 'bucket': bucket}))

    def get_request(self, url):
        """Override and add Authorization Token"""

        # Get the basic Request from my superclass
        request = super(InfluxThread, self).get_request(url)
        request.add_header("Authorization", "Token %s" % self.token)

        return request

    def process_record(self, record, dbmanager):
        self._is_archive = record.get('binding') == 'archive'
        super(InfluxThread, self).process_record(record, dbmanager)

    def post_with_retries(self, request, data=None):
        """Hold an archive record while InfluxDB does not answer (#727). After an outage WeeWX
        queues the refilled records at once, and InfluxDB may still be starting. A point that
        InfluxDB answers and refuses is dropped after max_tries, as before; so is a loop packet."""
        holding = False
        while True:
            self._no_answer = None
            try:
                super(InfluxThread, self).post_with_retries(request, data)
                if holding and self.log_failure:
                    loginf("InfluxDB answers again; sending what was held")
                return
            except weewx.restx.FailedPost:
                if not self._is_archive or self._no_answer is None or self.stopping.is_set():
                    raise
            if not holding:
                holding = True
                if self.log_failure:
                    logerr("InfluxDB does not answer (%s). Holding archive records and trying "
                           "again every %s s" % (self._no_answer, self.retry_wait))
            self.stopping.wait(self.retry_wait)

    def check_response(self, response):
        self._no_answer = None
        # TODO: Update for InfluxDB v2
        if response.code == 204:
            return
        payload = response.read().decode()
        if payload and payload.find('results') >= 0:
            logdbg("code: %s payload: %s" % (response.code, payload))
            return
        raise weewx.restx.FailedPost("Server returned '%s' (%s)" %
                                     (payload, response.code))

    def handle_exception(self, e, count):
        # Only a gateway or a server that is not ready. A 500 can be about the point itself, and
        # holding that one would block the queue for good.
        self._no_answer = e if getattr(e, 'code', None) in (None, 502, 503, 504) else None
        if isinstance(e, HTTPError):
            payload = e.read().decode()
            logdbg("exception: %s payload: %s" % (e, payload))

            # Influx DB v2 returns 401 for an invalid token and 403 for insufficient
            # permission, in either case, a simply retry is unlikey to succeed.
            if e.code == 401 or e.code == 403:
                raise weewx.restx.BadLogin(payload)

            # A 404 is returned if the Org or Bucket doesn't exist
            if e.code == 404:
                raise weewx.restx.AbortedPost(payload)
        super(InfluxThread, self).handle_exception(e, count)

    def post_request(self, request, payload=None):
        # S24 U4: default to a verifying TLS context so an https endpoint isn't
        # silently exposed to MITM. verify_ssl=False restores the old
        # unverified behaviour for self-signed / internal endpoints on purpose.
        if self.server_url.startswith('https'):
            import ssl
            if self.verify_ssl:
                context = ssl.create_default_context()
            else:
                context = ssl._create_unverified_context()
            return urlopen(request, data=payload, timeout=self.timeout,
                           context=context)
        else:
            return super(InfluxThread, self).post_request(request, payload)

    def get_post_body(self, record):
        """Override my superclass and get the body of the POST"""

        # create the list of tags
        tags = ''
        binding = record.pop('binding', None)
        # S24 U3: these fire on every record; keep them at debug level so they
        # don't spam the log (they were part of the DEC-0024 log-bloat family).
        logdbg("add_binding_tag = %s" % self.add_binding_tag)
        if binding is not None and self.add_binding_tag:
            logdbg("adding binding tag")
            tags = ',binding=%s' % binding
        if self.tags:
            tags = '%s,%s' % (tags, self.tags)
        logdbg("tags = %s" % tags)
        timestamp = self._timestamp_ns(binding, record['dateTime'])

        # if uploading everything, we must check every time the list of
        # variables that should be uploaded since variables may come and
        # go in a record.  use the inputs to override any generic template
        # generation.
        if self.obs_to_upload == 'all' or self.obs_to_upload == 'most':
            for f in record:
                if self.obs_to_upload == 'most' and f in OBS_TO_SKIP:
                    continue
                if f not in self.templates:
                    self.templates[f] = _get_template(f,
                                                      self.inputs.get(f, {}),
                                                      self.append_units_label,
                                                      record['usUnits'])

        # otherwise, create the list of upload variables once, based on the
        # user-specified list of inputs.
        elif not self.templates:
            for f in self.inputs:
                self.templates[f] = _get_template(f, self.inputs[f],
                                                  self.append_units_label,
                                                  record['usUnits'])

        # loop through the templates, populating them with data from the
        # record.
        data = []
        for k in self.templates:
            try:
                v = float(record.get(k))
                name = self.templates[k].get('name', k)
                fmt = self.templates[k].get('format', '%s')
                to_units = self.templates[k].get('units')
                if to_units is not None:
                    (from_unit, from_group) = weewx.units.getStandardUnitType(
                        record['usUnits'], k)
                    from_t = (v, from_unit, from_group)
                    v = weewx.units.convert(from_t, to_units)[0]
                s = fmt % v
                if self.line_format == 'multi-line':
                    # use multiple lines
                    data.append('%s%s value=%s %d' %
                                (name, tags, s, timestamp))
                else:
                    # use a single line
                    data.append('%s=%s' % (name, s))
            except (TypeError, ValueError):
                pass
        if not data:
            raise weewx.restx.AbortedPost("it has no value to upload")
        if self.line_format == 'multi-line':
            str_data = '\n'.join(data)
        else:
            str_data = '%s%s %s %d' % (self.measurement, tags, ','.join(data), timestamp)

        return str_data, 'text/plain'

# Use this hook to test the uploader:
#   PYTHONPATH=bin python bin/user/influx.py

if __name__ == "__main__":
    import optparse
    import time
    import os

    weewx.debug = 2

    usage = """Usage: python -m influx --help
       python -m influx --version
       python -m influx [--server-url=SERVER-URL]
                        [--org=ORG] [--bucket=BUCKET] [--token=TOKEN]
                        [--measurement=MEASUREMENT]
                        [--tags=TAGS]"""

    parser = optparse.OptionParser(usage=usage)
    parser.add_option('--version', action='store_true',
                      help='Display weewx-influx version')
    parser.add_option('--server-url', default=os.environ.get('INFLUX_HOST'),
                      help="URL for the InfluxDB server. Default is $INFLUX_HOST",
                      metavar="SERVER-URL")
    parser.add_option('--org', default=os.environ.get('INFLUX_ORG'),
                      help="InfluxDB Organization. Default is $INFLUX_ORG",
                      metavar="ORG_NAME")
    parser.add_option('--token', default=os.environ.get('INFLUX_TOKEN'),
                      help="InfluxDB Authorization Token. Default is $INFLUX_TOKEN",
                      metavar="TOKEN")
    parser.add_option('--bucket', default="WeeWXTest",
                      help="InfluxDB Bucket, default is 'WeeWXTest'",
                      metavar="BUCKET")
    parser.add_option('--measurement', default='record',
                      help="InfluxDB measurement name. Default is 'record'",
                      metavar="MEASUREMENT")
    parser.add_option('--tags', default='station=A,field=C',
                      help="Influxdb tags to be used. Default is 'station=A,field=C'",
                      metavar="TAGS")
    (options, args) = parser.parse_args()

    if options.version:
        print("weewx-influxdb version %s" % VERSION)
        exit(0)

    print("Using server-url of '%s'" % options.server_url)

    q: queue.Queue = queue.Queue()
    t = InfluxThread(q,
                     manager_dict=None,
                     org=options.org,
                     bucket=options.bucket,
                     token=options.token,
                     measurement=options.measurement,
                     tags=options.tags,
                     server_url=options.server_url)
    q.put({'dateTime': int(time.time() + 0.5),
               'usUnits': weewx.US,
               'outTemp': 32.5,
               'inTemp': 75.8,
               'outHumidity': 24})
    q.put(None)
    t.run()
