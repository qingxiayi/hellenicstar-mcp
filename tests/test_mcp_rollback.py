"""A transit choice is a precise moment, never the birth fold."""
import asyncio
from datetime import datetime, timedelta

import pytest

import mcp_server as server
from services.mcp_extended import _date_jd, _parse_moment

NY = 'coord:40.712800,-74.006000'
BIRTH = dict(year=2007, month=11, day=4, hour=1, minute=6, location_id=NY, fold=1)
TOOLS = ('get_current_sky', 'calculate_sky_chart', 'calculate_aspect_windows',
         'render_sky_chart', 'get_transit_snapshot', 'render_transit_biwheel')


def query(tool, moment):
    args = BIRTH if tool in ('get_transit_snapshot', 'render_transit_biwheel') else dict(location_id=NY)
    result = asyncio.run(getattr(server, tool)(**args, moment=moment))
    if tool.startswith('render_'):
        data = result.structuredContent
        assert any(item.type == 'image' for item in result.content) == (data['status'] == 'ok')
        return data
    return result


@pytest.mark.parametrize('tool', TOOLS)
def test_choice_and_both_retries(tool):
    ask = query(tool, '2026-11-01T01:30:45.75')
    assert ask['status'] == 'ambiguous' and ask['next_action'] == 'ask_user'
    assert ask['required_fields'] == ['moment']
    assert '第一次' in ask['clarification']['prompt_to_user']
    choices = ask['candidates']
    assert [c['moment'] for c in choices] == [
        '2026-11-01T01:30:45.750000-04:00', '2026-11-01T01:30:45.750000-05:00']
    outputs = []
    for choice in choices:
        selected = query(tool, choice['moment'])
        assert selected['status'] == 'ok'
        stamp = selected.get('moment') or selected['timestamp']
        assert datetime.fromisoformat(stamp) == datetime.fromisoformat(choice['utc_datetime'])
        if 'birth_context' in selected:
            assert selected['birth_context']['fold'] == 1
        outputs.append(selected)
    if tool == 'get_transit_snapshot':
        assert outputs[0]['transit_positions'] != outputs[1]['transit_positions']
    if tool == 'calculate_sky_chart':
        assert outputs[0]['axes'] != outputs[1]['axes']


@pytest.mark.parametrize('tool', TOOLS)
def test_gap_is_not_a_choice(tool):
    result = query(tool, '2026-03-08T02:30')
    assert result['status'] == 'invalid_input'
    assert '不存在' in result['error'] and 'candidates' not in result


@pytest.mark.parametrize('moment,offset', [
    ('2026-11-01T00:59:59', -4), ('2026-11-01T02:00', -5),
    ('2026-07-01T01:30', -4), ('2026-01-01T01:30', -5),
    ('2026-11-01T05:30Z', 0), ('2026-11-01T06:30Z', 0),
])
def test_explicit_or_unambiguous_time_does_not_prompt(moment, offset):
    actual = query('get_transit_snapshot', moment)
    assert actual['status'] == 'ok'
    assert datetime.fromisoformat(actual['moment']).utcoffset() == timedelta(hours=offset)


def test_non_hour_rollback_and_date_boundaries():
    from services.mcp_contract import ClarificationRequired
    with pytest.raises(ClarificationRequired) as caught:
        _parse_moment('2026-04-05T01:45', 'Australia/Lord_Howe')
    first, second = caught.value.response['candidates']
    first_utc = datetime.fromisoformat(first['utc_datetime'])
    second_utc = datetime.fromisoformat(second['utc_datetime'])
    assert second_utc - first_utc == timedelta(minutes=30)
    # In Havana the transition repeats or skips midnight itself.
    for day, hours in [('2020-11-01', 25), ('2020-03-08', 23)]:
        start = _date_jd(day, 'America/Havana')
        end = _date_jd(day, 'America/Havana', end=True)
        assert 24 * (end - start) == pytest.approx(hours)


def test_birth_choice_remains_separate():
    args = dict(BIRTH, fold=None, moment='2026-11-01T01:30')
    ask = asyncio.run(server.get_transit_snapshot(**args))
    assert ask['status'] == 'ambiguous' and ask['required_fields'] == ['fold']
    assert [c['fold'] for c in ask['candidates']] == [0, 1]


@pytest.mark.parametrize('value', ['2026-11-01', '2026-11-01T013000', '2026-11-01T01:30:99'])
def test_malformed_local_input_is_not_a_choice(value):
    invalid = query('get_transit_snapshot', value)
    assert invalid['status'] == 'invalid_input' and 'candidates' not in invalid


def test_now_is_always_an_instant():
    actual = query('get_transit_snapshot', None)
    assert actual['status'] == 'ok'
    assert datetime.fromisoformat(actual['moment']).utcoffset() == timedelta(0)
