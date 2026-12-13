"""Run independently of both application import paths with SWEPH_PATH set."""
import ast
from pathlib import Path
import sys

import pytest

from hellenicstar_core import __version__, fortuna_projection, hellenistic, swiss
from hellenicstar_core.civil_time_resolver import CivilTimeResolver, LocationSnapshot
from hellenicstar_core.ephemeris_guard import verify_ephemeris
from hellenicstar_core.house_systems import HOUSE_SYSTEMS, HouseCalculationError, calculate_houses
from hellenicstar_core.jones_pattern import calculate_jones_pattern
from hellenicstar_core.lunar_phase import phase_index
from hellenicstar_core.natal_tables import context_token
from hellenicstar_core.resolved_natal import calculate_resolved


def resolve(year=1990, month=4, day=15, hour=18, minute=0,
            lat=48.8566, lng=2.3522, zone="Europe/Paris", fold=None):
    snapshot = LocationSnapshot("", lat, lng, zone, "", None, "test", "WGS84", "1")
    result = CivilTimeResolver().resolve(snapshot, year, month, day, hour, minute, fold)
    assert result.context is not None
    return result.context


def test_probe_and_dependencies():
    result = verify_ephemeris()
    assert result["position_engine_version"] == swiss.version == "3.00.01"
    assert result["core_version"] == __version__
    assert len(result["files"]) == 4
    assert all(r["match"] for r in result["files"].values())
    assert len(result["per_body_mode"]) == 5
    assert set(result["per_body_mode"].values()) == {"swieph"}


def test_moving_axes_and_legacy_direction():
    chart = calculate_resolved(resolve())
    mars = next(a for a in chart["aspects"]
                if {a["point1"], a["point2"]} == {"mars", "midheaven"})
    assert mars["applying_dynamic"] is False
    assert mars["applying"] is True
    assert abs(mars["orb"] - 0.171978) < 0.00001
    assert hellenistic.PLANET_JOY["太阳"] == 9


def test_cache_discriminates_close_coordinates():
    assert context_token("A", resolve(), "1") != context_token("A", resolve(lat=48.85664), "1")


@pytest.mark.parametrize("i", range(8))
def test_lunar_octant_boundaries(i):
    boundary = i * 45.0
    assert phase_index(boundary - 1e-8) == (i - 1) % 8
    assert phase_index(boundary) == phase_index(boundary + 1e-8) == i


@pytest.mark.parametrize("system", HOUSE_SYSTEMS)
def test_cusp_has_one_owner(system):
    frame = calculate_houses(resolve().julian_day_ut, 48.8566, 2.3522, system)
    for i, cusp in enumerate(frame.cusps):
        assert frame.house_of(cusp) == i + 1
        assert frame.house_of(cusp - 1e-7) == (i - 1) % 12 + 1
        assert fortuna_projection.placidus_house(cusp, frame.cusps) == i + 1


def test_no_polar_substitution():
    with pytest.raises(HouseCalculationError):
        calculate_houses(resolve().julian_day_ut, 69.6492, 18.9553, "placidus")


def test_repeated_hour_and_tripod_focus():
    times = [resolve(2020, 11, 1, 1, 30, 40.7128, -74.006, "America/New_York", f) for f in (0, 1)]
    assert (times[1].julian_day_ut - times[0].julian_day_ut) * 24 == pytest.approx(1)
    for ctx in times:
        jones = calculate_jones_pattern(calculate_resolved(ctx)["planets"])
        assert jones["pattern_en"] == "Tripod"
        assert jones["high_focus_planet"] is None


def test_core_has_no_product_imports():
    for path in (Path(__file__).resolve().parents[1] / "hellenicstar_core").glob("*.py"):
        tree = ast.parse(path.read_text(), feature_version=(3, 10))
        for node in ast.walk(tree):
            imports = []
            if isinstance(node, ast.Import):
                imports = [name.name for name in node.names]
            elif isinstance(node, ast.ImportFrom) and not node.level:
                imports = [node.module]
            for name in imports:
                assert name.split(".")[0] not in {"routes", "services", "engine", "adapter", "flask", "mcp_server"}, path
    assert "mcp_server" not in sys.modules and "app" not in sys.modules


def test_solar_arc_dates_include_both_square_directions():
    """Paris. Check dated contacts against the true-solar-arc wheel."""
    from hellenicstar_core.forecast_natal import snapshot_from_engine_data
    from hellenicstar_core.solar_arc_compute import compute_solar_arc_events

    ctx = resolve()
    snapshot = snapshot_from_engine_data(ctx, calculate_resolved(ctx))
    report = compute_solar_arc_events(
        snapshot, 1990, 4, 15, 18, 0, age_from=31, age_to=41, wheel_age=36.1251763,
    )
    events = report["matrix"]
    assert len(events) == 26
    squares = {(r["sa_point"], r["natal_point"], r["date"]) for r in events
               if r["angle"] == 90 and r["aspect"] == "刑"}
    assert {
        ("mars", "ic", "2021-05-12"),  # +90° and −90° on the same day
        ("mars", "mc", "2021-05-12"),
        ("venus", "chiron", "2022-10-26"),
        ("saturn", "fortuna", "2023-09-18"),
        ("uranus", "mercury", "2026-05-31"),
        ("chiron", "pluto", "2027-01-31"),
        ("mars", "jupiter", "2030-01-06"),
    } <= squares
    assert any(r["sr_planet"] == "uranus" and r["natal_planet"] == "mercury"
               and r["angle"] == 90 and r["orb"] == 0
               for r in report["bi_wheel"]["cross_aspects"])
