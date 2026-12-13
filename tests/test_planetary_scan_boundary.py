"""Check the inclusive UTC range, independently of the caller's display zone."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import pytest
import swisseph as swe

from services import planetary_aspect_scan as scanner


FIRST = "1800-01-01"
LAST = "2399-12-31"


def _call(day, **options):
    import mcp_server

    return asyncio.run(mcp_server.scan_planetary_aspects(
        planet_a="moon", planet_b="sun", start_date=day, end_date=day, **options,
    ))


def test_first_legal_utc_day_has_a_clipped_start():
    # https://www.astro.com/cgi/swetest.cgi?b=1.1.1800&n=1&s=1&p=01&e=&f=Pls&arg=-ut00%3A00%3A00
    angle = 348.4675233 - 280.4293469
    result = _call(FIRST, aspects=[angle], mode="orb_window", orb_deg=0.1)
    event, = result["events"]
    when = datetime.fromisoformat(event["exact_datetime_utc"])
    assert abs((when - datetime.fromisoformat(FIRST + "T00:00:00+00:00")).total_seconds()) < 0.05
    window, = result["windows"]
    assert window["start_truncated"] and not window["end_truncated"]
    assert window["enter_datetime_utc"] is None
    assert window["clipped_start_utc"] == FIRST + "T00:00:00.000+00:00"
    assert window["exit_datetime_utc"].startswith(FIRST)
    assert window["exact_count"] == 1


def test_last_legal_utc_day_with_no_default_hits():
    result = _call(LAST)
    assert result["status"] == "ok"
    assert result["quality"]["status"] == "passed"
    assert result["event_count"] == 0 and not result["events"]


def test_last_second_crosses_tt_and_local_calendar_year():
    # https://www.astro.com/cgi/swetest.cgi?b=31.12.2399&n=1&s=1&p=01&e=&f=Pls&arg=-ut23%3A59%3A59
    # UTC is still 2399. Both TT (delta T ~519.58 s) and Shanghai are in 2400.
    angle = 324.6955743 - 279.7802723
    options = dict(aspects=[angle], mode="orb_window", orb_deg=0.1, timezone_name="Asia/Shanghai")
    result = _call(LAST, **options)
    event, = result["events"]
    when = datetime.fromisoformat(event["exact_datetime_utc"])
    assert abs((when - datetime.fromisoformat(LAST + "T23:59:59+00:00")).total_seconds()) < 0.05
    assert abs(event["longitude_a"] - 324.6955743) < 0.00001
    assert abs(event["longitude_b"] - 279.7802723) < 0.00001
    assert datetime.fromisoformat(event["exact_datetime_local"]) == when
    assert event["exact_datetime_local"].startswith("2400-01-01T07:59:")
    window, = result["windows"]
    assert window["exact_count"] == 1
    assert not window["start_truncated"] and window["end_truncated"]
    assert window["enter_datetime_utc"].startswith(LAST)
    assert window["exit_datetime_utc"] is window["exit_datetime_local"] is None
    assert window["clipped_end_utc"] == "2400-01-01T00:00:00.000+00:00"
    dates = _call(LAST, **options, output_precision="date")
    assert dates["events"][0]["exact_date_utc"] == LAST
    assert dates["events"][0]["exact_date_local"] == "2400-01-01"
    summary = _call(LAST, **options, output_precision="year_summary")
    assert summary["year_summary"] == [
        {"year": 2400, "aspects": [{"aspect_degree": angle, "exact_count": 1}]}
    ]


@pytest.mark.parametrize("day", ["1799-12-31", "2400-01-01"])
def test_dates_outside_supported_utc_years_are_rejected(day):
    assert _call(day)["status"] == "invalid_input"


def test_midnight_inclusion_does_not_require_sampling_the_exclusive_stop(monkeypatch):
    stop = swe.julday(2400, 1, 1, 0)

    def linear(body, jd):
        assert stop - 1 <= jd < stop
        if body == swe.SUN:
            return 0.0, 0.0
        return 90 + (jd - stop), 1.0

    monkeypatch.setattr(scanner.tu, "body_position", linear)
    result = scanner.scan("sun", "moon", LAST, LAST, [89, 90])
    assert [r["aspect_degree"] for r in result["events"]] == [89]
    assert result["events"][0]["exact_datetime_utc"] == LAST + "T00:00:00.000+00:00"


def test_supported_bodies_in_a_fresh_worker(monkeypatch, tmp_path):
    # Neither the import thread's ephemeris state nor ./ephe is available here.
    monkeypatch.chdir(tmp_path)
    with ThreadPoolExecutor(max_workers=1) as pool:
        for day in (FIRST, LAST):
            for body in scanner.BODIES:
                other = "sun" if body == "moon" else "moon"
                result = pool.submit(scanner.scan, body, other, day, day).result()
                assert result["status"] == "ok"
                assert all(x["exact_datetime_utc"].startswith(day) for x in result["events"])
