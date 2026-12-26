# SPDX-License-Identifier: GPL-3.0-or-later
"""WeeWX extension installer for loop_mqtt.py (DEC-0274).

Install:  weectl extension install <URL of the weewx-loopmqtt-X.Y.Z.zip release asset>
"""
from weecfg.extension import ExtensionInstaller

# Keep equal to loop_mqtt.__version__; scripts/build_loopmqtt_zip.sh fails the build if they
# differ, or if the release tag disagrees.
VERSION = '1.0.0'


def loader():
    return LoopMQTTInstaller()


class LoopMQTTInstaller(ExtensionInstaller):
    def __init__(self):
        super().__init__(
            version=VERSION,
            name='loopmqtt',
            description='Sends the live loop file of the loopjson extension, and the rain of '
                        'the day, to an MQTT broker, with Home Assistant discovery.',
            author='WeatheredScientist',
            author_email='',
            # Among the uploaders: after the loop file is written, and after the database has
            # the record that the day's rain is added up from.
            restful_services='user.loop_mqtt.LoopMQTT',
            config={
                'LoopMQTT': {
                    # Empty: the service does nothing until the user names a broker.
                    'host': '',
                    'port': '1883',
                    'username': '',
                    'password': '',
                    'station_id': 'weewx',
                    'name': 'Weather station',
                    'interval': '10',
                    'expire_after': '300',
                    'discovery': 'true',
                    'tls': {
                        'enable': 'false',
                        'ca_certs': '',
                    },
                },
            },
            files=[('bin/user', ['bin/user/loop_mqtt.py'])],
        )
