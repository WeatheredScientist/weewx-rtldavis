"""The sky node's own decisions (skynode/node/node_core.h, DEC-0283), run on this computer."""

import json

import pytest
from skynode_tools import Node

EMPTY = (0, 0)


@pytest.fixture
def node():
    n = Node()
    yield n
    n.close()


def send(node, now, taken=True):
    node("begin", now)
    if taken:
        m = json.loads(node("message", now))
        sky = m["sky"][-1][0] if m["sky"] else 0
        strikes = m["strikes"][-1][0] if m["strikes"] else 0
        node("taken", f"ok 77 {sky} {strikes}")
    return int(node("end", now, taken))


def test_the_sensor_word_matches_the_datasheets_own_example(node):
    # MLX90614 datasheet, figure 6: address 0x5A, command 0x07, 0x3AD2, check byte 0x30.
    assert int(node("word", 0x5A, 0x07, 0xD2, 0x3A, 0x30)) == 0x3AD2


@pytest.mark.parametrize("bad", [(0xD3, 0x3A, 0x30), (0xD2, 0x3B, 0x30), (0xD2, 0x3A, 0x31), (0xFF, 0xFF, 0xFF)])
def test_a_damaged_word_is_no_answer(node, bad):
    assert int(node("word", 0x5A, 0x07, *bad)) == 0xFFFF


def test_the_antenna_step_nearest_500_khz_wins(node):
    hz = [540000 - 4000 * i for i in range(16)]
    assert node("step", *hz) == "10 1"
    hz[10] = 0                                  # could not be measured
    assert node("step", *hz) in ("9 1", "11 1")
    assert node("step", *[430000 - 1000 * i for i in range(16)]) == "0 0"     # the nearest is still out
    assert node("step", *[0] * 16) == "0 0"


def test_it_reads_each_minute_and_sends_each_ten(node):
    reads, sends, now = [], [], 0
    while now < 3600:
        sky, due, _ = node.due(now)
        if sky:
            node("sky", now, 13000, 14000)
            reads.append(now)
        if node.due(now)[1]:
            send(node, now)
            sends.append(now)
        now += node.due(now)[2]
    assert reads == list(range(0, 3600, 60))
    assert sends == list(range(0, 3600, 600))


def test_a_long_send_does_not_cause_a_burst_of_readings(node):
    node("sky", 0, 1, 1)
    node("sky", 250, 1, 1)
    assert node.due(251) == (False, True, 1)
    assert node.due(309)[0] is False and node.due(310)[0] is True


def test_what_was_not_taken_is_kept_and_sent_again(node):
    for i in range(5):
        node("sky", i * 60, 100 + i, 200)
    first = json.loads(node("message", 300))
    assert [r[0] for r in first["sky"]] == [1, 2, 3, 4, 5]
    assert node("taken", "ok 77 3 0") == "1 2 0"
    assert [r[0] for r in json.loads(node("message", 301))["sky"]] == [4, 5]


@pytest.mark.parametrize("answer", ["ok 78 5 0", "not stored", "", "ok 77", "ok 77 99 99", "ok 77 0 0"])
def test_a_wrong_answer_loses_nothing(node, answer):
    for i in range(5):
        node("sky", i * 60, 1, 1)
    assert node("taken", answer).split()[1] == "5"


def test_twelve_hours_are_kept_then_the_oldest_go(node):
    for i in range(730):
        node("sky", i * 60, 1, 1)
    message = json.loads(node("message", 730 * 60))
    assert message["st"]["lost_sky"] == 10
    assert message["sky"][0][:2] == [11, 600]
    assert len(message["sky"]) == 120           # one message's share
    rest = 720
    while rest:
        last = json.loads(node("message", 730 * 60))["sky"][-1][0]
        rest = int(node("taken", f"ok 77 {last} 0").split()[1])
    assert last == 730


def test_the_largest_message_fits_and_a_small_space_is_refused(node):
    node("start", 4294967295)
    for i in range(800):
        node("sky", 4294960000 + i, 65534, 65534)
    for i in range(60):
        node("strike", 4294960000 + i, 63, 0x1FFFFF, 1)
    text = node("message", 4294967295)
    json.loads(text)
    assert 4000 < len(text) < 7000              # the board sets 8,192 aside
    assert node("message", 4294967295, 1000) == ""


def test_a_dead_receiver_is_tried_less_and_less(node):
    now, tries = 0, []
    while now < 6 * 3600:
        if node.due(now)[1]:
            tries.append(now)
            send(node, now, taken=False)
        if node.due(now)[0]:
            node("sky", now, 1, 1)
        now += node.due(now)[2]
    assert tries[:6] == [0, 600, 1200, 1800, 2400, 3000]
    assert {b - a for a, b in zip(tries[5:], tries[6:])} == {3600}
    assert send(node, now) == now + 600         # one answer, and it is back to normal


def test_a_strike_goes_at_once_but_only_once_a_minute(node):
    send(node, 0)
    node("sky", 0, 1, 1)
    node("strike", 100, 12, 5000, 0)
    assert node.due(100)[1] is True
    send(node, 100)
    node("strike", 105, 10, 6000, 0)
    assert node.due(105)[1] is False
    assert node.due(130) == (True, False, 1)
    assert node.due(160)[1] is True


def test_a_strike_that_was_not_taken_is_tried_again_in_a_minute(node):
    send(node, 0)
    node("sky", 90, 1, 1)
    node("strike", 100, 12, 5000, 0)
    send(node, 100, taken=False)
    assert node.due(101) == (False, False, 49)
    assert node.due(159)[1] is False and node.due(160)[1] is True


def test_false_strikes_cannot_empty_the_battery(node):
    send(node, 0)
    sends, now = 0, 1
    while now < 3600:
        if now % 61 == 0:
            node("strike", now, 20, 1, 0)
        if node.due(now)[1]:
            sends += 1
            send(node, now)
        now += 1
    assert 20 <= sends <= 27                    # 20 for strikes, the rest on schedule
    assert node.due(3700)[1] is True


def test_strikes_wait_while_nobody_answers(node):
    now = 0
    for _ in range(6):
        now = send(node, now, taken=False)
    node("strike", now - 3000, 5, 1, 0)
    assert node.due(now - 2900)[1] is False
    assert node.due(now)[1] is True
    assert len(json.loads(node("message", now))["strikes"]) == 1


def test_steady_noise_makes_it_stop_listening_for_an_hour(node):
    answers = [node("noise", 1000 + i, i % 2) for i in range(31)]
    assert answers == ["0"] * 30 + ["1"]
    assert node("noise", 1040, 0) == "0"        # already stopped
    st = json.loads(node("message", 1630))["st"]
    assert (st["noise"], st["disturbers"], st["deaf_s"]) == (17, 15, 600)
    assert node("deafover", 4629) == "0"
    assert node("deafover", 4630) == "1"
    assert node("deafover", 4631) == "0"
    assert json.loads(node("message", 9999))["st"]["deaf_s"] == 3600
    assert node("noise", 4700, 0) == "0"        # a fresh hour


def test_scattered_noise_does_not(node):
    for hour in range(5):
        for i in range(30):
            assert node("noise", hour * 3600 + i * 100, 0) == "0"


def test_it_wakes_to_listen_again(node):
    for i in range(31):
        node("noise", 100 + i, 0)
    # Nothing else due sooner: put the sky and the send far away.
    node("sky", 3700, 1, 1)
    send(node, 3700)
    assert node.due(3701)[2] == 3730 - 3701
