# SPDX-License-Identifier: GPL-3.0-or-later
"""WeeWX extension installer for reading_qc.py (DEC-0272, weewx-rtldavis#475).

Install:  weectl extension install <URL of the weewx-readingqc-X.Y.Z.zip release asset>
"""
from weecfg.extension import ExtensionInstaller

# Keep equal to reading_qc.__version__; scripts/build_readingqc_zip.sh fails the build if they
# differ, or if the release tag disagrees.
VERSION = '1.0.0'

SERVICE = 'user.reading_qc.ReadingQC'
# The same two lists as in reading_qc.py (tests/test_reading_qc.py compares them): it has to
# see the units and values that will be stored, after StdQC has removed what is impossible, and
# before anything is worked out from, or written from, the readings.
RUNS_AFTER = ('weewx.engine.StdConvert', 'weewx.engine.StdCalibrate', 'weewx.engine.StdQC')
RUNS_BEFORE = ('weewx.wxservices.StdWXCalculate', 'user.loop_json_writer.LoopJsonWriter')


def loader():
    return ReadingQCInstaller()


def placed(services):
    """`services` with ours where it belongs. A list where it already is comes back as it is."""
    if SERVICE in services:
        at = services.index(SERVICE)
        if (not [s for s in RUNS_AFTER if s in services[at:]]
                and not [s for s in RUNS_BEFORE if s in services[:at]]):
            return list(services)
    rest = [s for s in services if s != SERVICE]
    after = [i for i, s in enumerate(rest) if s in RUNS_AFTER]
    before = [i for i, s in enumerate(rest) if s in RUNS_BEFORE]
    at = after[-1] + 1 if after else before[0] if before else len(rest)
    return rest[:at] + [SERVICE] + rest[at:]


class ReadingQCInstaller(ExtensionInstaller):
    def __init__(self):
        super().__init__(
            version=VERSION,
            name='readingqc',
            description='Refuses single weather readings that jump too far, from any WeeWX '
                        'driver, in live packets and in records the station makes itself.',
            author='WeatheredScientist',
            author_email='',
            # WeeWX appends this to the END of process_services, which is too late: the loop
            # writer would already have written the reading. configure() moves it.
            process_services=SERVICE,
            config={
                'ReadingQC': {
                    'enable': 'true',
                    # Its own section, not lines in [StdQC]: uninstalling removes every
                    # setting listed here, even one the user had written first.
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
                },
            },
            files=[('bin/user', ['bin/user/reading_qc.py'])],
        )

    def configure(self, engine):
        """Move the service to its place. Runs on every install, so a reinstall repairs an
        order that another extension or an edit broke."""
        services = engine.config_dict['Engine']['Services']
        now = services.get('process_services', [])
        if isinstance(now, str):
            now = [s.strip() for s in now.split(',') if s.strip()]
        want = placed(list(now))
        if want == list(now):
            return False
        engine.printer.out('Moving %s to its place in process_services.' % SERVICE, level=2)
        if engine.dry_run:
            return False
        services['process_services'] = want
        return True
