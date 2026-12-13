"""Exercise public MCP adapters, including previously silent input errors."""
import asyncio
import pytest
import mcp_server as m

PARIS = dict(year=1990, month=4, day=15, hour=18, minute=0,
             location_id="coord:48.856600,2.352200")
SKY = dict(moment="2026-04-15T11:21:33Z", location_id=PARIS["location_id"])


@pytest.mark.parametrize("bad", [["zzz"], ["fortune", "zzz"], ["  "]])
def test_unknown_lot_is_input_error(bad):
    result = asyncio.run(m.calculate_lots(**PARIS, lots=bad))
    assert result["status"] == "invalid_input"
    assert result["next_action"] == "correct_input"
    assert "fortune" in result["error"] and "lots" not in result


def test_valid_lot_names_and_all():
    some = asyncio.run(m.calculate_lots(**PARIS, lots=[" SPIRIT ", "Fortune"]))
    assert [x["key"] for x in some["lots"]] == ["spirit", "fortune"]
    all_lots = asyncio.run(m.calculate_lots(**PARIS))
    assert len(all_lots["lots"]) >= 7


def test_window_at_requested_second_includes_sect_boundary():
    r = asyncio.run(m.calculate_aspect_windows(**SKY))
    assert r["status"] == "ok"
    assert all({"enter_truncated","exit_truncated"} <= row.keys() for row in r["aspects"])
    pair = next(a for a in r["aspects"] if {a["point1"], a["point2"]} == {"福点", "精神点"})
    assert pair["enter_truncated"] == "sect_change" and pair["exit_truncated"] is None
    assert "sect_change" in r["settings"]["truncation"]
    assert r["settings"]["calculation_moment"] == r["moment"]
    assert pair["orb"] == pytest.approx(abs((25.5043-358.4202+360)*2-60), abs=.0003)


def test_sky_direction_is_explicit():
    sky = asyncio.run(m.calculate_sky_chart(**SKY))
    natal = asyncio.run(m.calculate_natal_chart(**PARIS))
    for k in ("aspect_direction_field","aspect_direction_model"):
        assert sky["settings"][k] == natal["settings"][k]
    assert all("applying_dynamic" in a and "applying" in a for a in sky["aspects"])


def test_orbs_are_not_rounded_to_three_decimals():
    from services.mcp_extended import _rel_aspect
    row = _rel_aspect(dict(first_chart="a", second_chart="b", first_point="sun",
                           second_point="asc", aspect="trine", angle=120, orb=1.98344326))
    assert row["orb"] == pytest.approx(1.98344326, abs=0.00000051)
