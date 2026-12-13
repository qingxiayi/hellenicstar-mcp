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


def test_windows_accept_equivalent_local_and_offset_moments():
    def query(t):
        return asyncio.run(server.calculate_aspect_windows(
            moment=t, location_id='coord:48.856600,2.352200'))

    rows = [query(t) for t in ('2026-04-15T11:21:33.75Z', '2026-04-15T11:21:33.750Z',
                               '2026-04-15T19:21:33.750000+08:00')]
    assert all(r['status'] == 'ok' and len(r['aspects']) == 36 for r in rows)
    assert rows[0]['aspects'] == rows[1]['aspects'] == rows[2]['aspects']
    assert rows[0]['aspects'][0]['orb'] == .6574
    assert query('2026-04-15T13:21:33.75')['aspects'] == rows[0]['aspects']


def test_merged_server_forwards_classical_subset():
    result = asyncio.run(server.calculate_classical_factors(
        year=1990, month=4, day=15, hour=18, minute=0,
        location_id='gn:2988507', planets=['sun', 'moon']))
    assert result['status'] == 'ok'
    assert [r['planet'] for r in result['classical_dignities_detail']] == ['sun', 'moon']


def test_transit_place_is_distinct_from_birthplace():
    birth = dict(year=1990, month=4, day=15, hour=18, minute=0, location_id='gn:2988507')
    ny = 'coord:40.712800,-74.006000'
    def get(moment, **kw):
        return asyncio.run(server.get_transit_snapshot(**birth, moment=moment, **kw))
    paris = get('2026-07-01T18:00')
    changed = get('2026-07-01T12:00', transit_location_id=ny)
    utc = get('2026-07-01T16:00Z')
    assert changed['moment'].endswith('-04:00') and paris['moment'].endswith('+02:00')
    for key in ('birth_context', 'transit_positions', 'active_aspects_to_natal'):
        assert changed[key] == paris[key] == utc[key]
    repeated = get('2026-11-01T01:30', transit_location_id=ny)
    assert repeated['status'] == 'ambiguous'
    assert repeated['required_fields'] == ['moment']
    gap = get('2026-03-08T02:30', transit_location_id=ny)
    assert gap['status'] == 'invalid_input' and 'candidates' not in gap


def test_local_date_boundaries_follow_dst():
    from services.mcp_extended import _date_jd
    for day, hours in [('2026-03-08', 23), ('2026-11-01', 25)]:
        def boundary(end):
            return _date_jd(day, 'America/New_York', end=end)
        assert (boundary(True) - boundary(False)) * 24 == pytest.approx(hours)


def test_local_sky_with_place_and_no_place():
    local = asyncio.run(server.get_current_sky(moment='2026-07-01T12:00', location_id='gn:2988507'))
    utc = asyncio.run(server.get_current_sky(moment='2026-07-01T10:00Z'))
    assert local['status'] == 'ok' and local['moon'] == utc['moon']
    assert asyncio.run(server.get_current_sky(moment='2026-07-01T12:00'))['status'] == 'invalid_input'
