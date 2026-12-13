"""On the last continuous part of a lot's path, an orb crossing can precede a sect change."""
from datetime import datetime

import pytest

from hellenicstar_core.aspect_windows import PointResolver, aspect_window


def window(stamp, planet, angle):
    jd = datetime.fromisoformat(stamp).timestamp() / 86400 + 2440587.5
    res = PointResolver(48.8566, 2.3522)
    return jd, res, aspect_window(res, planet, "pars_spiritus", angle, jd)


@pytest.mark.parametrize("stamp,planet,angle,side,progress", [
    ("2026-01-01T15:56:32+00:00", "neptune", 60, "exit", 99.4),
    ("2026-01-05T07:51:22+00:00", "saturn", 90, "enter", 1.0),
])
def test_first_orb_crossing_on_same_side_of_horizon(stamp, planet, angle, side, progress):
    jd, res, row = window(stamp, planet, angle)
    assert row[side + "_truncated"] is None
    edge = row[side + "_jd"]
    assert res.is_diurnal(edge) == res.is_diurnal(jd)
    assert res.abs_dev(planet, "pars_spiritus", angle, edge) == pytest.approx(row["orb_limit"])
    assert row["progress_pct"] == progress


def test_real_sect_change_still_truncates_window():
    jd, res, row = window("2026-01-01T15:56:32+00:00", "neptune", 60)
    # A single interval of continuous motion ends at sunrise or sunset.
    from hellenicstar_core.aspect_windows import _boundary
    edge, reason = _boundary(res, "neptune", "pars_spiritus", 60, 180, jd, 1)
    assert reason == "sect_change" and edge > row["exit_jd"]
    assert res.is_diurnal(edge - 1 / 86400) != res.is_diurnal(edge + 1 / 86400)
