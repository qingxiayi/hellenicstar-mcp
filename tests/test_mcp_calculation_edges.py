"""Regression examples for MCP projections of the shared calculation results."""
import asyncio
from datetime import datetime

import pytest

import mcp_server as m
from services.mcp_facts import verify_natal_claims_data

COORD = "coord:48.856600,2.352200"
PARIS = dict(year=1990, month=4, day=15, hour=18, minute=0, location_id="gn:2988507")


def call(tool, **args):
    return asyncio.run(tool(**args))


def test_mean_nodes_are_verifiable_but_true_nodes_are_not():
    chart = call(m.calculate_natal_chart, **dict(PARIS, year=1980, month=2, day=1, hour=13))
    assert chart["settings"]["node_model"] == "mean"
    claims = []
    for direction, sign in (("north", "处女座"), ("south", "双鱼座")):
        for point in (direction + "_node", "mean_" + direction + "_lunar_node",
                      "true_" + direction + "_lunar_node"):
            claims.append(dict(point=point, kind="sign", scope="natal", value=sign, quote=sign))
    checked = verify_natal_claims_data(chart["fact_reference"], claims)
    assert [c["verdict"] for c in checked["claims"]] == ["supported", "supported", "unverified"] * 2


def test_historical_table_key_only_normalized_on_server_side():
    chart = call(m.calculate_natal_chart, **PARIS)
    row = next(a for a in chart["aspects"] if a["point1"] == "true_north_lunar_node")
    claims = [dict(kind="aspect", scope="natal", point=row["point2"], other_point=p,
                   value=row["angle"], quote="node") for p in ("平均北交点", row["point1"])]
    result = verify_natal_claims_data(chart["fact_reference"], claims)
    assert [r["verdict"] for r in result["claims"]] == ["supported", "unverified"]


@pytest.mark.parametrize("stamp,place,progress", [
    ("2026-01-01T15:56:32Z", COORD, 99.4),
    ("2026-01-01T16:53", PARIS["location_id"], 93.2),
])
def test_orb_exit_before_sunset(stamp, place, progress):
    result = call(m.calculate_aspect_windows, location_id=place, moment=stamp)
    pair = next(a for a in result["aspects"] if {a["point1"], a["point2"]} == {"海王星", "精神点"})
    assert pair["exit_truncated"] is None
    assert pair["progress_pct"] == progress


def test_window_matches_shared_calculation_without_mutating_cache():
    from services.aspect_windows import aspect_groups, unique_aspects
    stamp = "2026-01-01T15:56:32Z"
    t = datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp() / 86400 + 2440587.5
    args = (t, 48.8566, 2.3522)
    original = unique_aspects(aspect_groups(*args))
    source = next(a for a in original if {a["p1"], a["p2"]} == {"neptune", "pars_spiritus"})
    assert (source["exit_jd"] - t) * 86400 == pytest.approx(19.86, abs=.01)
    for _ in range(2):
        rows = call(m.calculate_aspect_windows, location_id=COORD, moment=stamp)["aspects"]
        pair = next(a for a in rows if {a["point1"], a["point2"]} == {"海王星", "精神点"})
        for key in ("exit_truncated", "progress_pct", "remaining_days", "total_days"):
            assert pair[key] == source[key]
    assert unique_aspects(aspect_groups(*args)) == original


@pytest.mark.parametrize("as_of", ["1990-04-14", "2111-04-15"])
def test_reject_lunation_outside_core_horizon(as_of):
    r = call(m.calculate_progressed_lunation, **PARIS, as_of=as_of)
    assert r["status"] == "invalid_input"
    assert "phase" not in r


def test_late_lunation_current_and_next_both_follow_true_age():
    r = call(m.calculate_progressed_lunation, **dict(PARIS, location_id=COORD), as_of="2098-01-01")
    assert r["status"] == "ok"
    start = r["current_phase_transition"]
    assert r["phase"]["phase_name"] == start["phase_name"] == "上弦月"
    assert start["date"] == "2095-03-16"
    assert start["age"] <= r["age"] < r["next_phase"]["age"]
    assert r["saturn"] == start["saturn"]
    assert start in r["timeline"]


@pytest.mark.parametrize("tool,stamp,loc", [
    (m.calculate_aspect_windows, "2026-06-12T06:00Z", "coord:69.649200,18.955300"),
    (m.calculate_aspect_windows, "2399-12-31T23:59Z", COORD),
    (m.calculate_sky_chart, "2399-12-31T23:59Z", COORD),
    (m.get_current_sky, "1800-01-01T00:00Z", COORD),
    (m.get_current_sky, "2399-12-31T23:59Z", COORD),
])
def test_unavailable_sky_returns_controlled_error(tool, stamp, loc):
    r = call(tool, moment=stamp, location_id=loc)
    assert r["status"] == "invalid_input"
    assert r["next_action"] == "correct_input"


def test_wheel_age_and_reference_date_are_distinct():
    data = call(m.calculate_solar_arc, **PARIS, wheel_age=0, as_of="2026-12-31")
    assert data["settings"]["wheel_date"] == "1990-04-15"
    assert data["settings"]["reference_date"] == "2026-12-31"


def test_relocation_name_and_input_id_are_distinct():
    data = call(m.calculate_relocation_chart, **PARIS, relocation_location_id="gn:5128581")
    place = data["relocation_location"]
    assert place["location_id"] == "gn:5128581" and place["name"] in ("紐約", "纽约", "New York City")


def test_explicit_image_and_multi_goal_requests():
    image = call(m.recommend_workflow, goal="只要本命盘图")
    assert image["first_calculation_tool"] == "render_natal_chart"
    pair = call(m.recommend_workflow, goal="本命和行运都要")
    assert {option["goal"] for option in pair["options"]} == {"natal", "transits"}


def test_orb_entry_after_sunrise_in_reverse_search():
    r = call(m.calculate_aspect_windows, moment="2026-01-05T07:51:22Z", location_id=COORD)
    pair = next(a for a in r["aspects"] if {a["point1"], a["point2"]} == {"土星", "精神点"})
    assert pair["enter_truncated"] is None
    assert pair["progress_pct"] == 1.0


def test_mcp_coordinate_schema_preserves_numbers_and_rejects_booleans():
    from mcp.server.fastmcp.exceptions import ToolError
    import json

    def resolve(lat, lon):
        return asyncio.run(m.mcp.call_tool("resolve_birth_coordinates",
                                           dict(latitude=lat, longitude=lon)))

    with pytest.raises(ToolError, match="latitude"):
        resolve(True, 2)
    with pytest.raises(ToolError, match="longitude"):
        resolve(48, False)
    assert json.loads(resolve(48, 2)[0].text)["status"] == "ok"


def test_composite_shows_antipodal_candidates(monkeypatch):
    from services import mcp_extended
    source = mcp_extended._relationship_source
    a = PARIS
    b = dict(PARIS, year=1988, month=8, day=1, hour=9, minute=30)

    def opposite(*args):
        summaries, rc = source(*args)
        chart = rc["charts"]["composite"]
        chart["planets"]["sun"] = {"longitude": None, "status": "ambiguous",
                                   "candidates": [100., 280.]}
        return summaries, rc

    monkeypatch.setattr(mcp_extended, "_relationship_source", opposite)
    chart = mcp_extended.relationship_data(person_a=a, person_b=b)["composite_chart"]
    assert "太阳" not in chart["planets"]
    assert chart["midpoint_candidates"] == {"太阳": [100., 280.]}
