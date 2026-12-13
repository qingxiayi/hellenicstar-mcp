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


def report_at(as_of, **options):
    return phase.build_report(PARIS, as_of, list(range(0, 360, 30)), {},
                              tz=ZoneInfo("Europe/Paris"), **options)


@pytest.mark.parametrize("age", [-0.00001, phase.MAX_SUPPORTED_AGE + 0.00001])
def test_reject_out_of_range_before_rounding(age):
    with pytest.raises(ValueError, match="次限月相"):
        report_at(PARIS + age * phase.TROPICAL_YEAR_DAYS)


def test_late_report_reads_the_actual_phase_but_respects_table_limit():
    jd = datetime(2098, 1, 1, 12, tzinfo=timezone.utc).timestamp() / 86400 + 2440587.5
    limited = report_at(jd, max_age=10)
    assert all(t["age"] <= 10 for t in limited["timeline"])
    start = limited["current_phase_transition"]
    assert start["date"] == "2095-03-16"
    assert start["phase_name"] == limited["phase"]["phase_name"] == "上弦月"
    assert start["saturn"] == limited["saturn"]
    assert start["civil_jd"] <= jd < limited["next_phase"]["civil_jd"]
    extended = report_at(jd, extend_timeline=True)
    assert start in extended["timeline"] and limited["next_phase"] in extended["timeline"]
    assert extended["current_phase_transition"] == start


def test_supported_endpoints_and_ordinary_report():
    assert report_at(PARIS)["current_phase_transition"] is None
    last = report_at(PARIS + phase.MAX_SUPPORTED_AGE * phase.TROPICAL_YEAR_DAYS)
    assert last["next_phase"] is None
    assert last["phase"]["phase_num"] == last["current_phase_transition"]["phase_num"]
    now = PARIS + 35 * phase.TROPICAL_YEAR_DAYS
    assert report_at(now) == report_at(now, extend_timeline=True)
