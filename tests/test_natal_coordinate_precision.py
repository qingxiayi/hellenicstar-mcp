"""Real minute-level charts where four-decimal rounding changes a sign."""
import asyncio

import pytest

PARIS = "coord:48.856600,2.352200"


def _calculate(tool, **kwargs):
    import mcp_server

    result = asyncio.run(getattr(mcp_server, "calculate_" + tool)(**kwargs))
    assert result["status"] == "ok", (tool, result.get("error"))
    return result


@pytest.mark.parametrize("year,month,day,hour,minute,boundary,sign,ruler", [
    (1990, 2, 18, 23, 14, 330, "水瓶座", "saturn"),
    (1992, 3, 20, 9, 48, 360, "双鱼座", "jupiter"),
])
def test_sun_before_ingress_consistent_across_tools(year, month, day, hour, minute, boundary, sign, ruler):
    birth = dict(year=year, month=month, day=day, hour=hour, minute=minute, location_id=PARIS)
    natal = _calculate("natal_chart", **birth)
    sun = next(p for p in natal["planets"] if p["key"] == "sun")
    lon = sun["longitude"]
    assert boundary - 0.00005 < lon < boundary and sun["sign"] == sign

    moment = f"{year}-{month:02}-{day:02}T{hour:02}:{minute:02}"
    sky = _calculate("sky_chart", moment=moment, location_id=PARIS)
    assert next(p["longitude"] for p in sky["planets"] if p["name"] == "太阳") == lon
    classical = _calculate("classical_factors", planets=["sun"], **birth)
    detail = classical["classical_dignities_detail"][0]
    dignity = detail["essential_dignities"]
    assert detail["longitude"] == lon and detail["sign"] == dignity["sign"] == sign
    assert dignity["degree_in_sign"] == lon % 30
    assert dignity["domicile_ruler"] == ruler
    assert dignity["detriment"] is (sign == "水瓶座")

    graph = _calculate("natal_structure_graph", **birth)
    assert graph["facts"]["lon:sun"]["value"] == lon
    assert graph["conditions"]["sun"]["essential"] == dignity
    profile = _calculate("natal_salience", **birth)["planet_profiles"]["sun"]
    assert profile["longitude"] == lon and profile["sign"] == sign
    houses = _calculate("house_rulers", **birth)["houses"]
    assert {p["longitude"] for h in houses for t in h["tracks"]
            for p in t["chain"] if p["planet"] == "太阳"} == {lon}


def test_fortune_before_aries_does_not_wrap_to_zero():
    birth = dict(year=1990, month=4, day=15, hour=13, minute=0, location_id="coord:48.856600,1.466323")
    natal = _calculate("natal_chart", **birth)
    point = next(p for p in natal["planets"] if p["key"] == "pars_fortuna")
    lot = _calculate("lots", lots=["fortune"], **birth)["lots"][0]
    assert 359.99995 < point["longitude"] < 360
    assert point["sign"] == lot["sign"] == "双鱼座"
    assert lot["longitude"] == pytest.approx(point["longitude"], abs=1e-10)
    assert 29.99995 < lot["degree_in_sign"] < 30


def test_placidus_cusp_keeps_its_sign_in_graph_and_ruler_chain():
    birth = dict(year=1990, month=4, day=15, hour=21, minute=0, location_id="coord:48.856600,2.669054")
    rulers = _calculate("house_rulers", **birth)["houses"][0]
    graph = _calculate("natal_structure_graph", **birth)
    cusp = graph["houses"]["placidus"][0]
    assert 209.99995 < cusp["cusp_lon"] < 210
    assert rulers["cusp_longitude"] == cusp["cusp_lon"]
    assert rulers["cusp_sign"] == "天秤座" and cusp["sign"] == "Lib"
    assert _calculate("natal_salience", **birth)["completeness"] == "full"


def test_normal_chart_still_uses_four_decimals():
    birth = dict(year=1990, month=4, day=15, hour=18, minute=0, location_id=PARIS)
    sun = next(p for p in _calculate("natal_chart", **birth)["planets"] if p["key"] == "sun")
    classical = _calculate("classical_factors", planets=["sun"], **birth)
    detail = classical["classical_dignities_detail"][0]
    assert sun["longitude"] == detail["longitude"] == 25.4197
    assert detail["essential_dignities"]["degree_in_sign"] == 25.4197
