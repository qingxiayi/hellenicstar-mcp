"""A civil timestamp in the phase table must already be in the indicated octant."""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import pytest

from hellenicstar_core import progressed_phase as phase


PARIS = 2447997.1666666665   # 1990-04-15 16:00 UT


@pytest.mark.parametrize("birth", [PARIS, 2447718.6875, 2451545.0])
def test_boundary_belongs_to_new_octant(birth):
    timeline = phase.phase_timeline(birth, birth)["timeline"]
    assert {row["phase_num"] for row in timeline} == set(range(1, 9))
    for row in timeline:
        age = (row["civil_jd"] - birth) / phase.TROPICAL_YEAR_DAYS
        snapshot = phase.phase_snapshot(birth, age)
        assert snapshot["phase_num"] == row["phase_num"]
        assert 0 <= snapshot["angle_diff"] - (row["phase_num"] - 1) * 45 < 2e-8
        target = (row["phase_num"] - 1) * 45
        assert phase.solve_phase_age(birth, target, age, age + 0.1) == age
        assert phase.solve_phase_age(birth, target, age - 0.1, age) == pytest.approx(age, rel=0, abs=1e-11)
        # One civil second before the published transition must be the prior phase.
        before = phase.phase_snapshot(birth, age - 1 / (86400 * phase.TROPICAL_YEAR_DAYS))
        assert before["phase_num"] == (row["phase_num"] - 2) % 8 + 1


def test_paris_transition_close_to_midnight():
    zone = ZoneInfo("Europe/Paris")
    rows = phase.phase_timeline(PARIS, PARIS, max_age=8, tz=zone)["timeline"]
    transition = rows[1]
    assert transition["phase_num"] == 8 and transition["date"] == "1996-07-23"
    # Independent solar/lunar longitude root using native Swiss Ephemeris.
    t = datetime.fromtimestamp((transition["civil_jd"] - 2440587.5) * 86400, timezone.utc)
    assert t.astimezone(zone).strftime("%Y-%m-%d %H:%M:%S") == "1996-07-23 23:32:35"
    report = phase.build_report(PARIS, transition["civil_jd"], list(range(0, 360, 30)), {}, tz=zone)
    assert report["phase"]["phase_num"] == report["current_phase_transition"]["phase_num"] == 8
