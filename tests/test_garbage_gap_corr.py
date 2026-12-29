"""ops/garbage_gap_corr.py counts driver frame rejections, not DEC-0245's gust rejects.

The gust line comes from the driver itself, so a reworded message fails here.
Run: python -m pytest tests/ (pytest only).
"""
import importlib.util
from pathlib import Path

from test_gust_support_dec0245 import FULL, T0, _judge, _wind

_spec = importlib.util.spec_from_file_location(
    'garbage_gap_corr', Path(__file__).resolve().parent.parent / 'ops' / 'garbage_gap_corr.py')
gap = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gap)

STAMP = '2026-12-21 12:00:0%d,000 user.rtldavis ERROR %s\n'


def _parse(tmp_path, messages):
    log = tmp_path / 'err.txt'
    log.write_text(''.join(STAMP % (i, m) for i, m in enumerate(messages)))
    return [m for _, m in gap.parse([str(log)])[0]]


def test_a_station_gust_reject_is_not_a_frame_rejection(tmp_path):
    _, errors = _judge(_wind(T0, FULL), 117)
    assert len(errors) == 1 and 'rejecting' in errors[0]
    assert _parse(tmp_path, errors) == []
    # A log from v2.10.0 or older ends the same line with the decision's number.
    assert _parse(tmp_path, [errors[0][:-1] + '; DEC-0245)']) == []


def test_every_frame_rejection_still_counts(tmp_path):
    frames = [
        'wind_speed: rejecting implausible value 38.0 (delta +37.5 from 0.5 exceeds 20 -- '
        'RF glitch, not weather; DEC-0029)',
        'wind_gust_10: rejecting implausible value 95.0 (out of sensor range 0..89.4 -- '
        'RF glitch, not weather; DEC-0029)',
        'wind_gust_10: rejecting implausible value 95.0 (out of sensor range 0..89.4 -- '
        'RF glitch, not weather)',
        'unknown message type 0xb',
    ]
    assert _parse(tmp_path, frames) == frames
