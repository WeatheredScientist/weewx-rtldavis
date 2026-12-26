"""An archive record waits for InfluxDB instead of being dropped after three tries (#727).

After an outage WeeWX queues every refilled record at once, and InfluxDB may still be starting.
Only "no answer" is held: a point InfluxDB answers and refuses must be dropped, or it would block
everything behind it. tests/test_simulated_board.py runs the same thing in real WeeWX.

Run: pytest only.
"""
import io
from urllib.error import HTTPError, URLError

import pytest
from test_influx_lease_dir_ignored import influx

OPTIONS = {'server_url': 'http://x', 'org': 'o', 'bucket': 'b', 'token': 't',
           'augment_record': False}


class Failed(Exception):
    pass


def http_error(code):
    return HTTPError('http://x', code, 'status %d' % code, {}, io.BytesIO(b'why'))


@pytest.fixture
def post(monkeypatch):
    """post(binding, answers) -> the thread; `answers` is one exception, or None for a success,
    per try. The base methods are WeeWX's own logic without the waiting."""
    def post_with_retries(self, request, data=None):
        for count in range(3):
            answer = self.answers.pop(0)
            self.tries += 1
            if answer is None:
                return
            self.handle_exception(answer, count + 1)
        raise Failed('Failed upload after 3 tries')

    def handle_exception(self, e, count):
        if getattr(e, 'code', None) == 429:
            raise Failed(str(e))

    def process_record(self, record, dbmanager):
        self.post_with_retries(None)

    base = influx.weewx.restx.RESTThread
    monkeypatch.setattr(influx.weewx.restx, 'FailedPost', Failed, raising=False)
    monkeypatch.setattr(influx.weewx.restx, 'AbortedPost', Failed, raising=False)
    monkeypatch.setattr(base, 'post_with_retries', post_with_retries, raising=False)
    monkeypatch.setattr(base, 'handle_exception', handle_exception, raising=False)
    monkeypatch.setattr(base, 'process_record', process_record, raising=False)

    def run(binding, answers, stopping=False):
        thread = influx.InfluxThread(None, **OPTIONS)
        thread.log_failure, thread.retry_wait = True, 0
        thread.answers, thread.tries = list(answers), 0
        if stopping:
            thread.stopping.set()
        try:
            thread.process_record({'binding': binding, 'dateTime': 100}, None)
            thread.sent = True
        except Failed:
            thread.sent = False
        return thread
    return run


NO_ANSWER = [URLError('refused'), TimeoutError('slow'), http_error(502), http_error(503),
             http_error(504)]


@pytest.mark.parametrize('error', NO_ANSWER, ids=str)
def test_an_archive_record_is_held_until_influxdb_answers(post, error):
    thread = post('archive', [error] * 20 + [None])
    assert thread.sent and thread.tries == 21


@pytest.mark.parametrize('error', NO_ANSWER, ids=str)
def test_a_loop_packet_still_gets_three_tries(post, error):
    thread = post('loop', [error] * 20)
    assert not thread.sent and thread.tries == 3


@pytest.mark.parametrize('code', [400, 413, 422, 500])
def test_a_refused_point_is_dropped(post, code):
    thread = post('archive', [http_error(code)] * 20)
    assert not thread.sent and thread.tries == 3


def test_a_refusal_after_a_silence_is_still_a_refusal(post):
    thread = post('archive', [http_error(503)] * 4 + [http_error(400)] * 20)
    assert not thread.sent and thread.tries == 6


def test_429_is_dropped_at_once_as_before(post):
    thread = post('archive', [http_error(503), http_error(429), None])
    assert not thread.sent and thread.tries == 2


def test_a_stopping_weewx_lets_the_record_go(post):
    thread = post('archive', [http_error(503)] * 20, stopping=True)
    assert not thread.sent and thread.tries == 3


def test_one_line_when_it_starts_and_one_when_it_ends(post, monkeypatch):
    errors, infos = [], []
    monkeypatch.setattr(influx, 'logerr', errors.append)
    monkeypatch.setattr(influx, 'loginf', infos.append)
    post('archive', [http_error(503)] * 30 + [None])
    assert len(errors) == 1 and '503' in errors[0]
    assert len(infos) == 1
