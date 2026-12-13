"""Check shared position tables and ruler chains directly, without app adapters."""
import pytest

from hellenicstar_core.civil_time_resolver import CivilTimeResolver, LocationSnapshot
from hellenicstar_core.house_systems import calculate_houses
from hellenicstar_core.natal_house_rulers import build_house_ruler_chains, build_selected_house_ruler_chains
from hellenicstar_core.natal_tables import _build_natal_planets_full, natal_degrees
from hellenicstar_core.resolved_natal import calculate_resolved


def _chart(date_time, longitude):
    place = LocationSnapshot("", 48.8566, longitude, "Europe/Paris", "", None, "test", "WGS84", "1")
    ctx = CivilTimeResolver().resolve(place, *date_time).context
    return calculate_resolved(ctx), calculate_houses(ctx.julian_day_ut, place.lat_wgs84, longitude)


def test_normal_precision_and_exact_boundaries():
    assert natal_degrees(25.4197234) == 25.4197
    for boundary in range(1, 361):
        before = boundary - 0.00001
        assert natal_degrees(before) == before
        assert natal_degrees(boundary) == boundary % 360


@pytest.mark.parametrize("date_time,lng,key,boundary", [
    ((1990, 2, 18, 23, 14), 2.3522, "sun", 330),
    ((1992, 3, 20, 9, 48), 2.3522, "sun", 360),
    ((1990, 4, 15, 13, 0), 1.466323, "pars_fortuna", 360),
    ((1990, 4, 15, 21, 0), 2.669054, "asc", 210),
])
def test_minute_before_ingress(date_time, lng, key, boundary):
    data, frame = _chart(date_time, lng)
    points = data["special_points"]
    fortune = points["part_of_fortune"]["longitude"]
    rows = _build_natal_planets_full(data, frame.ascmc[0], frame.cusps, fortune,
                                     points["part_of_spirit"]["longitude"])
    row = next(r for r in rows if r["key"] == key)
    original = {"sun": data["planets"]["sun"]["longitude"],
                "pars_fortuna": fortune, "asc": data["axes"]["ascendant"]["longitude"]}[key]
    assert boundary - 0.00005 < original < boundary
    assert row["lon"] == original
    assert all(r["sign_idx"] == int(r["lon"] // 30) and r["deg"] == int(r["lon"] % 30)
               for r in rows)

    dual = build_house_ruler_chains(data["planets"], frame.cusps, frame.ascmc[0])
    single = build_selected_house_ruler_chains(data["planets"], frame)
    for houses in (single["houses"], dual["placidus"]):
        if key == "asc":
            assert houses[0]["sign"] == "Lib"
            assert houses[0]["cusp_lon"] == original
        if key == "sun":
            assert {n["longitude"] for h in houses for t in h["tracks"]
                    for n in t["nodes"] if n["planet"] == key} == {original}


def test_axes_lots_node_and_chiron_use_the_same_precision():
    last = {"longitude": 359.99999, "sign": "Pis"}
    data = {"planets": {}, "axes": {"ascendant": last, "midheaven": last},
            "special_points": {"true_north_lunar_node": last, "chiron": last,
                               "true_south_lunar_node": {"longitude": 179.99999, "sign": "Vir"}}}
    rows = _build_natal_planets_full(data, 359.99999, list(range(0, 360, 30)), 359.99999, 359.99999)
    assert len(rows) == 7
    for r in rows:
        assert r["lon"] == (179.99999 if r["key"] == "south_node" else 359.99999)
