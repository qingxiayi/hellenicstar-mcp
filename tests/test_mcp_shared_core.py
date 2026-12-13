"""Public instants must denote the same time on Python 3.10 and newer."""
import asyncio
from datetime import datetime, timezone

import pytest

import mcp_server as server
from services.mcp_compat_utils import _parse_datetime_param
from services.mcp_validation import instant
from services.relationship_observation_timing import parse_instant


@pytest.mark.parametrize('digits', ['7', '75', '750', '7500', '75000', '750000'])
def test_fractional_seconds_all_readers(digits):
    stamp = f'2026-04-15T19:21:33.{digits}+08:00'
    expected = datetime(2026, 4, 15, 11, 21, 33, int(digits.ljust(6, '0')), timezone.utc)
    assert _parse_datetime_param(stamp) == instant(stamp) == parse_instant(stamp, 'timing.at') == expected


def test_windows_accept_equivalent_moments_and_reject_naive():
    def query(t):
        return asyncio.run(server.calculate_aspect_windows(
            moment=t, location_id='coord:48.856600,2.352200'))

    rows = [query(t) for t in ('2026-04-15T11:21:33.75Z', '2026-04-15T11:21:33.750Z',
                               '2026-04-15T19:21:33.750000+08:00')]
    assert all(r['status'] == 'ok' and len(r['aspects']) == 36 for r in rows)
    assert rows[0]['aspects'] == rows[1]['aspects'] == rows[2]['aspects']
    assert rows[0]['aspects'][0]['orb'] == .6574
    assert query('2026-04-15T11:21:33.75')['status'] == 'invalid_input'


def test_merged_server_forwards_classical_subset():
    result = asyncio.run(server.calculate_classical_factors(
        year=1990, month=4, day=15, hour=18, minute=0,
        location_id='gn:2988507', planets=['sun', 'moon']))
    assert result['status'] == 'ok'
    assert [r['planet'] for r in result['classical_dignities_detail']] == ['sun', 'moon']
