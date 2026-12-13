from datetime import datetime, timezone, timedelta

import pytest

from hellenicstar_core.iso_time import parse_datetime_param, parse_iso_datetime


@pytest.mark.parametrize('fraction', ['', '.7', '.75', '.750', '.1234', '.12345', '.000001', '.1234567'])
@pytest.mark.parametrize('suffix,offset', [('Z', 0), ('+05:45', 345), ('-03:30', -210)])
def test_fraction_precision_and_zone(fraction, suffix, offset):
    text = f'2026-04-15T11:21:33{fraction}{suffix}'
    expected = datetime(2026, 4, 15, 11, 21, 33, int(fraction[1:7].ljust(6, '0')),
                        timezone(timedelta(minutes=offset)))
    assert parse_datetime_param(text).isoformat() == expected.isoformat()
    assert parse_iso_datetime(text) == expected


@pytest.mark.parametrize('text', [None, '', 0, '2026-04-15T11:21:33.75',
                                  '2026-02-29T11:21:33.75Z', '2026-04-15T11:21:33.Z',
                                  '2026-04-15T11:21:33.75Zjunk', '2026-04-15T11:21:33.75+25:00'])
def test_reject_invalid_or_offset_free_input(text):
    with pytest.raises(ValueError):
        parse_datetime_param(text)


def test_validation_can_still_read_local_civil_times():
    assert parse_iso_datetime('2026-04-15T11:21:33.75') == datetime(2026, 4, 15, 11, 21, 33, 750000)


@pytest.mark.parametrize('zone,stamp,expected', [
    ('Asia/Shanghai', '1990-07-01 12:00', '1990-07-01T12:00:00+09:00'),
    ('Asia/Shanghai', '2026-07-01T12:00', '2026-07-01T12:00:00+08:00'),
    ('Asia/Kathmandu', '2026-07-01T12:00:01.75', '2026-07-01T12:00:01.750000+05:45'),
    ('America/New_York', '2026-01-01T12:00', '2026-01-01T12:00:00-05:00'),
    ('America/New_York', '2026-07-01T12:00', '2026-07-01T12:00:00-04:00'),
    ('America/New_York', '2026-11-01T01:30-05:00', '2026-11-01T01:30:00-05:00'),
    ('Europe/Paris', '2026-04-15T11:21:33.75Z', '2026-04-15T11:21:33.750000+00:00'),
])
def test_transit_date_offset(zone, stamp, expected):
    assert parse_datetime_param(stamp, tz_name=zone).isoformat() == expected


@pytest.mark.parametrize('stamp,reason', [
    ('2026-03-08T02:30', '不存在'), ('2026-11-01T01:30', '出现两次'),
    ('2026-03-08', '日期和时间'), ('2026-03-08T12:30Zjunk', '非法'),
])
def test_invalid_local_times(stamp, reason):
    with pytest.raises(ValueError, match=reason):
        parse_datetime_param(stamp, tz_name='America/New_York')
