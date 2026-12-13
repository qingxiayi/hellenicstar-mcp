"""Cross-tool regressions from the December audit. All births are synthetic."""
import asyncio
from datetime import datetime
import os
from pathlib import Path

import pytest
import swisseph as swe

import mcp_server as m
from services.mcp_result_facts import lookup

P = dict(year=1990, month=4, day=15, hour=18, minute=0, location_id="gn:2988507")
A = dict(P, month=1, day=1, hour=1)
B = dict(A, year=1992, hour=12)
COORD = "coord:48.856600,2.352200"


def call(fn, **kwargs):
    return asyncio.run(fn(**kwargs))


def pair(hour):
    return dict(person_a=m.BirthInput(**A), person_b=m.BirthInput(**dict(B, hour=hour)))


def test_node_policy_and_direction():
    r = call(m.calculate_natal_salience, **P)
    assert r["supplementary_contacts"]["node_model"] == "mean"
    natal = call(m.calculate_natal_chart, **P)
    points = {p["key"]: p for p in natal["planets"]}
    assert points["north_node"]["longitude"] == pytest.approx(312.918863, abs=.00005)
    assert natal["calculation_envelope"]["lunar_node_policy"] == "mean"
    for planet in ("neptune", "pluto"):
        assert not next(a for a in natal["aspects"] if a["point1"] == planet
                        and a["point2"] == "true_south_lunar_node")["applying"]


def test_station_double_pass():
    birth = dict(P, year=1984, month=7, day=7, hour=2, minute=41)
    r = call(m.calculate_timeline_synthesis, **birth, target_year=2026)
    rows = [e for e in r["events"] if e["exact_utc"].startswith("2026-03-11")
            and e["source"].get("planet") == "jupiter"
            and e["source"].get("target") == "sun"]
    assert [e["source"]["direction"] for e in rows] == ["retrograde", "direct"]
    assert any({e["index"] for e in rows} <= set(w["exact_event_indices"]) for w in r["aspect_windows"])


def test_middle_ingress_and_lifetime():
    r = call(m.calculate_house_ingresses, **P, planet="jupiter", from_date="2028-01-30", to_date="2028-01-30")
    e, = r["events"]
    assert (e["left_house"], e["entered_house"], e["contact"]) == (1, 12, "2/3")
    assert e["duration_days"] > 0
    summary = call(m.calculate_lifetime_transit_summary, **P)
    assert [c["years"] for c in summary["chapters"]] == [7] * 11 + [8]
    counts = summary["counts"]
    assert counts["slow"] + counts["fast"] == counts["axes"] + counts["points"] == 8421
    assert summary["total_events"] == 8421
    assert summary["chapters"][0]["total"] == 701
    assert summary["total_events"] == sum(c["total"] for c in summary["chapters"])


def test_series_independent_of_query():
    def series(year, span):
        r = call(m.calculate_timeline_synthesis, **dict(A, year=1970), target_year=year, span_years=span)
        row, = [e["source"] for e in r["events"] if e["exact_utc"] == "2026-01-22T01:04:38Z"
                and e["source"].get("planet") == "neptune"]
        return row["series_id"], row["contact_index"], row["contact_total"]
    assert series(2026, 1) == series(2025, 3)


@pytest.mark.parametrize("hour", [1, 3, 9, 16, 20, 21])
def test_equal_axis(hour):
    r = call(m.calculate_relationship_charts, **pair(hour), house_system="equal")
    assert r["composite_chart"]["planet_houses"]["下降点"] == 7
    assert lookup(r, "/settings/orbs/0") == 10


def test_partial_composite():
    r = call(m.calculate_relationship_charts, **pair(12))
    assert len(r["synastry_aspects"]) == 90
    assert r["settings"]["composite_house_status"] == "invalid_order"
    assert r["composite_chart"]["house_cusps"] == [] and r["composite_chart"]["planet_houses"] == {}


def test_releasing_round_trip():
    args = dict(P, as_of="2026-10-08")
    parent = call(m.calculate_zodiacal_releasing, **args)["lots"]["fortune"]["level3_in_current_level2"][0]
    assert parent["sign_key"] == "CAPRICORN"
    for sign in (parent["sign"], parent["sign_key"]):
        assert call(m.calculate_zodiacal_releasing_l4, **args, lot="fortune",
                    parent_start=parent["start"], parent_sign=sign)["level4"]


def test_no_invented_age():
    assert call(m.calculate_secondary_progressions, **P)["status"] == "needs_clarification"
    rendered = call(m.render_secondary_progressions_chart, **P)
    assert rendered.structuredContent["status"] == "needs_clarification"
    assert all(item.type != "image" for item in rendered.content)


def test_phase_wrap():
    for t in ("19:51:47", "19:52:02"):
        r = call(m.get_current_sky, moment=f"2026-01-18T{t}Z")
        assert 0 <= r["moon_phase"]["angle_diff"] < 360


def test_age_zero_inclusive():
    r = call(m.calculate_timeline_synthesis, **B, target_year=1992)
    matches = [e["source"]["planet"] for e in r["events"] if e["technique"] == "secondary_progressions"
               and e["exact_utc"] == "1992-01-01T11:00:00Z" and e["source"]["planet"] == e["source"]["target"]]
    assert len(set(matches)) == len(matches) == 10


def test_no_spurious_progressed_hits():
    start = "1992-01-01T11:00:01Z"
    r = call(m.calculate_relationship_observation, **pair(12), include_timing=True,
             timing=dict(at=start, window_start=start, window_end="1992-01-01T11:00:03Z",
                         transit_orbs_degrees={"0": 1}, progression_orbs_degrees={"0": 1}))
    contacts = r["timing_observations"]["window_scan"]["contacts"]
    assert next(c for c in contacts if c["id"] == "b_progressed:venus|b_natal:venus|0")["exact_events"] == []


def test_location_policy():
    assert call(m.search_birthplace, query="Kashgar, China")["options"][0]["timezone"] == "Asia/Shanghai"
    assert call(m.search_birthplace, query="Lond, Canada")["next_action"] == "ask_user"


def test_directed_angles_distinct():
    rows = call(m.scan_planetary_aspects, planet_a="sun", planet_b="moon", start_date="2026-01-01",
                end_date="2026-01-31", aspects=[60.000001, 60.000002])["events"]
    assert rows[0]["cycle_group_id"] != rows[1]["cycle_group_id"]


def test_png_republication(tmp_path, monkeypatch):
    monkeypatch.setattr(m, "CHART_DIR", str(tmp_path))
    url = m._publish_png(b"same")
    old = tmp_path / Path(url).name
    os.utime(old, (0, 0))
    assert m._publish_png(b"same") != url
    assert not old.exists()


def test_utc_seconds():
    data = call(m.calculate_natal_chart, **dict(B, year=1900, location_id=COORD))
    moon = next(p for p in data["planets"] if p["key"] == "moon")
    assert moon["longitude"] == pytest.approx(279.522413, abs=.00005)


@pytest.mark.parametrize("name,extra", [
    ("solar_return", {}), ("lunar_return", {"target_month": 4}),
])
def test_return_precise_moment_reproduces_chart(name, extra):
    r = call(getattr(m, "calculate_" + name), **P, target_year=2026,
             residence_location_id=P["location_id"], **extra)
    info = r[name]
    precise = datetime.fromisoformat(info["utc_precise"].replace("Z", "+00:00"))
    shown = datetime.fromisoformat(info["utc"].replace("Z", "+00:00"))
    assert abs((precise - shown).total_seconds()) <= 0.5
    hours = precise.hour + precise.minute / 60 + (precise.second + precise.microsecond / 1e6) / 3600
    jd = swe.julday(precise.year, precise.month, precise.day, hours)
    site = info["residence"]
    cusps = swe.houses(jd, site["lat"], site["lng"], b"P")[0]
    assert r["chart"]["house_cusps"] == pytest.approx(cusps, abs=0.000051)


def test_day_carry():
    r = call(m.calculate_solar_return, **dict(P, year=2000, month=3, day=10, hour=17, minute=41,
             location_id=COORD), target_year=2026, residence_location_id=COORD)
    assert r["solar_return"]["utc"] == "2026-03-11T00:00:00Z"
    assert r["solar_return"]["utc_precise"].startswith("2026-03-10T23:59:59.")
    from services.solar_return import _jd_to_utc_str
    assert _jd_to_utc_str(swe.julday(2026, 12, 31, 23.99999)) == "2027-01-01T00:00:00Z"


def test_normal_fold():
    assert call(m.calculate_natal_chart, **dict(B, year=2000, fold=1))["status"] == "invalid_fold"


def test_uncovered_birth(capsys):
    r = call(m.calculate_natal_chart, **dict(P, year=1750))
    assert capsys.readouterr().out == ""
    assert r["status"] == "invalid_input"


def test_cycle_birth_anchor_is_not_an_exact_crossing():
    r = call(m.calculate_saturn_jupiter_cycles, **P, as_of="2026-10-08")
    birth, next_crossing = r["jupiter_events"][:2]
    assert birth["basis"] == "birth_within_10_degrees"
    assert birth["utc_datetime"] == "1990-04-15T16:00Z"
    assert next_crossing["basis"] == "exact_crossing"


def test_geo_log_minimizes_location_data(caplog):
    from services.geocoding import _log_geo_observation
    with caplog.at_level("INFO"):
        _log_geo_observation("resolve_city", "Synthetic", lat=48.85341, lng=2.3488,
                             tz="Europe/Paris", source="cache", detail="private")
    assert "resolve_city" in caplog.text
    assert all(token not in caplog.text for token in ("Synthetic", "48.85341", "2.3488", "Europe/Paris", "private"))


def test_scan_rejects_true_node_instead_of_relabelling():
    r = call(m.scan_planetary_aspects, planet_a="true_north_node", planet_b="moon",
             start_date="2026-01-01", end_date="2026-01-31")
    assert r["status"] == "invalid_input"


@pytest.mark.parametrize("args,asc,moon", [
    ((1955, 2, 12, 7, 31, "coord:49.282700,-123.120700", "whole_sign"), 322.1749322, 209.4350700),
    ((2050, 6, 26, 23, 47, "coord:27.717200,85.324000", "koch"), 1.2525798, 178.3665203),
])
def test_historical_delta_t_and_long_term_sidereal_time(args, asc, moon):
    """Astrodienst swetest 3.00.01 at 15:31 UT and 18:02 UT respectively."""
    year, month, day, hour, minute, location_id, system = args
    chart = call(m.calculate_natal_chart, year=year, month=month, day=day,
                 hour=hour, minute=minute, location_id=location_id, house_system=system)
    assert chart["axes"]["asc"]["lon"] == pytest.approx(asc, abs=0.001 / 3600)
    by_key = {row["key"]: row for row in chart["planets"]}
    assert by_key["moon"]["longitude"] == pytest.approx(moon, abs=0.181 / 3600)
