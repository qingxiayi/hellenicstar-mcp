"""MCP timeline boundaries use exact times, independently of age labels."""
import asyncio
from xml.etree import ElementTree

import pytest

import mcp_server as mcp
from services.mcp_extended import saturn_jupiter_data
from services.transit_wave_svg import render_transit_wave_svg


PARIS = dict(year=1990, month=4, day=15, hour=18, minute=0,
             location_id="coord:48.856600,2.352200")
TAIL = dict(PARIS, month=7, day=5, hour=16, location_id="coord:48.856600,4.461826")


def cycles(birth, as_of, max_age):
    result = asyncio.run(mcp.calculate_saturn_jupiter_cycles(
        **birth, as_of=as_of, max_age=max_age))
    assert result["status"] == "ok", result
    return result


def test_first_year_aspect_switches_after_utc_noon_not_at_birth():
    birth = dict(PARIS, hour=0)
    report = cycles(birth, "1990-04-16", 2)
    event = report["aspects"][0]
    assert event["age_years"] == 0  # shared display convention
    assert event["utc_datetime"] == "1990-07-13T12:53Z"
    assert report["current"]["previous_node"] is None
    assert report["current"]["next_node"]["date"] == "1990-07-13"
    midday = cycles(birth, "1990-07-13", 2)["current"]
    assert midday["previous_node"] is None
    assert midday["next_node"] == report["current"]["next_node"]
    after = cycles(birth, "1990-07-14", 2)["current"]
    assert after["previous_node"] == report["current"]["next_node"]
    assert after["next_node"] is None


def test_last_fraction_of_day_includes_crossing_and_keeps_birth_anchor():
    # 1990-07-05 16:00 Paris = 14:00 UTC. One year ends at 20:00 UTC.
    short = cycles(TAIL, "1991-07-05", 1)
    long = cycles(TAIL, "1991-07-05", 2)
    assert short["jupiter_events"] == long["jupiter_events"]
    assert short["jupiter_events"][0]["utc_datetime"] == "1991-07-05T16:59Z"
    assert short["stats"]["jupiter_count"] == 1
    assert short["aspects"][0]["basis"] == "birth_within_10_degrees"
    assert short["current"]["previous_node"]["date"] == "1990-07-05"
    assert short["current"]["next_node"]["axis"] == "MC"
    assert short["current"]["upcoming_nodes"] == [short["current"]["next_node"]]
    assert short["range"]["max_age"] == 1
    assert short["current"]["in_range"]
    assert not cycles(TAIL, "1991-07-06", 1)["current"]["in_range"]


def test_extended_scan_never_includes_a_root_after_the_exact_horizon():
    birth = dict(TAIL, location_id="coord:48.856600,4.490000")
    crossing = cycles(birth, "1991-07-05", 2)["jupiter_events"][0]
    assert crossing["age_years"] == 1.0  # rounded age hides 22 minutes past the limit
    assert crossing["utc_datetime"] == "1991-07-05T20:22Z"
    short = cycles(birth, "1991-07-05", 1)
    assert short["jupiter_events"] == []
    assert short["stats"]["jupiter_count"] == 0
    assert short["current"]["next_node"] is None


@pytest.mark.parametrize("years, month, day, lng, utc, local", [
    (2, 8, 4, "3.973665", "1992-08-03T22:59Z", "1992-08-04"),
    (3, 9, 3, "1.890027", "1993-09-03T05:00Z", "1993-09-03"),
])
def test_half_and_three_quarter_day_tails_use_utc_and_preserve_local_date(
        years, month, day, lng, utc, local):
    birth = dict(TAIL, month=month, day=day, location_id=f"coord:48.856600,{lng}")
    report = cycles(birth, "1991-01-01", years)
    event = report["jupiter_events"][-1]
    assert event["utc_datetime"] == utc
    assert event["local_date"] == local


@pytest.mark.parametrize("date, phase_index, node", [
    ("1998-06-22", 3, "previous_node"),  # crossing at 10:31 UTC
    ("2031-03-03", 13, "next_node"),     # crossing at 12:41 UTC
])
def test_phase_changes_use_exact_time_even_when_display_age_rounds_across_noon(
        date, phase_index, node):
    report = cycles(PARIS, date, 44)
    assert report["current"]["jupiter_phase_index"] == phase_index
    assert report["current"][node]["date"] == date


def test_ordinary_eighty_year_report_retains_display_conventions_and_node_order():
    report = cycles(PARIS, "2026-10-08", 80)
    assert report["stats"] == {"saturn_count": 11, "jupiter_count": 28, "aspect_count": 16}
    assert report["aspects"][0]["age_years"] == 0
    assert report["jupiter_events"][0]["basis"] == "birth_within_10_degrees"
    current = report["current"]
    assert current["saturn_phase_index"] == 4
    assert current["jupiter_phase_index"] == 12
    assert current["previous_node"]["date"] == "2025-05-24"
    assert current["next_node"] == current["upcoming_nodes"][0]
    assert [n["date"] for n in current["upcoming_nodes"]] == [
        "2027-12-25", "2029-12-22", "2031-03-03"]


@pytest.mark.parametrize("years", [1, 80])
def test_cycle_image_and_table_share_the_corrected_report(years):
    args = dict(TAIL, as_of="1991-01-01", max_age=years)
    table = asyncio.run(mcp.calculate_saturn_jupiter_cycles(**args))
    image = asyncio.run(mcp.render_saturn_jupiter_cycles(**args)).structuredContent
    assert image["status"] == table["status"] == "ok"
    assert image["jupiter_count"] == table["stats"]["jupiter_count"] > 0
    assert image["current"] == table["current"]
    assert image["calculation_source"]["jupiter_events"] == table["jupiter_events"]
    assert image["current"]["next_node"]["date"] == "1991-07-05"
    # The age-zero bucket in the public table must not move the dot to birth.
    assert table["jupiter_events"][0]["age_years"] == 0
    chart = saturn_jupiter_data(**args, _for_chart=True)
    assert chart["jupiter_events"][0]["age_years"] == pytest.approx(365.125 / 365.25, abs=1e-5)
    svg = ElementTree.fromstring(render_transit_wave_svg(chart))
    now = svg.find("{*}line[@stroke-dasharray='6,4']")
    dots = svg.findall("{*}circle[@stroke]")
    assert min(float(dot.get("cx")) for dot in dots) > float(now.get("x1"))


@pytest.mark.parametrize("planet,axis,year,expected", [
    ("jupiter", "Asc", 2027, ["2027-12-25", "2028-01-30", "2028-08-08"]),
    ("saturn", "Dsc", 2024, ["2025-04-23", "2025-10-11", "2026-01-13"]),
])
def test_one_cycle_date_and_three_exact_contacts(planet, axis, year, expected):
    birth = dict(PARIS, location_id="gn:2988507")
    overview = cycles(birth, "2026-10-08", 40)
    start, end = f"{year}-01-01", f"{year+2}-12-31"
    summary = [e for e in overview[planet + "_events"]
               if e["axis"] == axis and start <= e["local_date"] <= end]
    assert [(e["local_date"], e["direction"], e["basis"]) for e in summary] == [
        (expected[0], "direct", "exact_crossing")]
    detail = asyncio.run(mcp.calculate_transits_to_natal(
        **birth, target_scope="axes", planet=planet, from_date=start, to_date=end))
    assert detail["status"] == "ok"
    assert [e["exact_local"][:10] for e in detail["events"]] == expected
    assert [e["contact"] for e in detail["events"]] == ["1/3", "2/3", "3/3"]
    assert [e["direction"] for e in detail["events"]] == ["顺行", "逆行", "顺行"]


@pytest.mark.parametrize("planet,mo,day,hour,minute,first,last", [
    ("saturn", 2, 26, 3, 9, "2017-04-06", "2017-12-01"),
    ("jupiter", 1, 25, 23, 31, "2005-02-02", "2005-09-03"),
])
def test_same_day_reversal_summary_keeps_first_pass_and_detail_keeps_all(
        planet, mo, day, hour, minute, first, last):
    birth = dict(year=1995, month=mo, day=day, hour=hour, minute=minute,
                 location_id="coord:39.904200,116.407400")
    report = cycles(birth, first, 25)
    hits = [row for row in report[planet + "_events"] if row["axis"] == "Asc"]
    assert hits[0]["local_date"] == first and hits[0]["basis"] == "exact_crossing"
    assert all(e["local_date"] != last for e in hits)
    detail = asyncio.run(mcp.calculate_transits_to_natal(
        **birth, target_scope="axes", planet=planet,
        from_date=first[:4] + "-01-01", to_date=first[:4] + "-12-31"))
    assert [e["exact_local"][:10] for e in detail["events"]] == [first, first, last]
    assert [e["direction"] for e in detail["events"]] == ["顺行", "逆行", "顺行"]


def test_birth_marker_does_not_consume_a_contact_in_detailed_query():
    birth = dict(PARIS, location_id="gn:2988507", minute=45)
    report = cycles(birth, "1990-04-16", 1)
    mark = next(row for row in report["jupiter_events"] if row["axis"] == "MC")
    assert mark["basis"] == "birth_within_10_degrees"
    detail = asyncio.run(mcp.calculate_transits_to_natal(
        **birth, target_scope="axes", planet="jupiter",
        from_date="1990-04-16", to_date="1990-05-01"))
    hit, = detail["events"]
    assert hit["exact_local"] == "1990-04-28 23:46" and hit["direction"] == "顺行"
