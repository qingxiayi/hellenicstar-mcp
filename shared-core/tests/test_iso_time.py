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
