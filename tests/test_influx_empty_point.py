"""A packet or record with none of the chosen values is skipped, not sent empty (S247).

InfluxDB refuses a point without a field (400), and WeeWX tries a refused post three times with
a wait between, so one empty packet held up everything queued behind it. The simulated Heltec
board found it: its driver yields a packet that holds only a time.

Run: pytest only.
"""
import pytest
from test_influx_lease_dir_ignored import influx

OPTIONS = {'server_url': 'http://x', 'org': 'o', 'bucket': 'b', 'token': 't',
           'augment_record': False, 'append_units_label': False}
CHOSEN = {'obs_to_upload': 'none', 'inputs': {'outTemp': {}}}


class Aborted(Exception):
    pass


@pytest.fixture(autouse=True)
def _aborted_post(monkeypatch):
    """The fake weewx.restx of this suite may lack the exception real WeeWX has."""
    monkeypatch.setattr(influx.weewx.restx, 'AbortedPost', Aborted, raising=False)


@pytest.mark.parametrize('line_format', ['single-line', 'multi-line'])
@pytest.mark.parametrize('binding', ['loop', 'archive'])
@pytest.mark.parametrize('values', [{}, {'outTemp': None}, {'windSpeed': 3.0}])
def test_nothing_to_upload_is_skipped(line_format, binding, values):
    thread = influx.InfluxThread(None, line_format=line_format, **{**OPTIONS, **CHOSEN})
    with pytest.raises(Aborted):
        thread.get_post_body({'binding': binding, 'dateTime': 100, 'usUnits': 17, **values})


def test_a_packet_with_only_a_time_is_skipped_when_everything_is_uploaded():
    thread = influx.InfluxThread(None, **OPTIONS)
    with pytest.raises(Aborted):
        thread.get_post_body({'binding': 'loop', 'dateTime': 100, 'usUnits': 17})


def test_a_real_zero_is_still_sent():
    thread = influx.InfluxThread(None, **{**OPTIONS, **CHOSEN})
    body, _ = thread.get_post_body(
        {'binding': 'loop', 'dateTime': 100, 'usUnits': 17, 'outTemp': 0.0})
    assert body == 'record,binding=loop outTemp=0.0 100000000000'
