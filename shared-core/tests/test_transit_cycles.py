"""Cycle timing must not depend on zero-year buckets or rounded phase labels."""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import pytest

from hellenicstar_core import swiss
from hellenicstar_core.saturn_jupiter_transits import _scan_zeros, compute_transit_events
from hellenicstar_core.transit_presentation import build_presentation


PARIS = ZoneInfo("Europe/Paris")


def _jd(iso):
    return 2440587.5 + datetime.fromisoformat(iso).timestamp() / 86400


def _cycles(month, day, hour, lng, years):
    local = datetime(1990, month, day, hour, tzinfo=PARIS)
    birth = _jd(local.astimezone(timezone.utc).isoformat())
    asc, mc = swiss.houses(birth, 48.8566, lng, b"P")[1][:2]
    axes = {"Asc": asc, "MC": mc, "Dsc": (asc + 180) % 360, "IC": (mc + 180) % 360}
    return birth, compute_transit_events(axes, birth, max_age=years, tz=PARIS)


@pytest.mark.parametrize("end", [1.25, 2.5, 3.75])
def test_scan_includes_partial_day_without_overshoot(end):
    target = end - 0.125
    assert _scan_zeros(lambda t: t - target, 0, end) == pytest.approx([target], abs=1 / 1440)
    assert not _scan_zeros(lambda t: t - end - 0.01, 0, end)


def test_each_grid_root_including_the_end_is_counted_once():
    assert _scan_zeros(lambda t: t - 1, 0, 2) == [1]
    assert _scan_zeros(lambda t: 1.25 - t, 0, 1.25) == [1.25]
    assert _scan_zeros(lambda t: t, 0, 0.1) == [0]


def test_jupiter_crossing_inside_last_six_hours_and_birth_marker():
    birth, events = _cycles(7, 5, 16, 4.461826, 1)
    crossing, = events["jupiter_events"]
    assert crossing.axis == "MC" and crossing.direction == "direct"
    assert crossing.exact_jd - birth == pytest.approx(365.125, abs=1 / 1440)
    assert crossing.age_years == 0  # display only
    assert events["aspects"][0].exact_jd == birth
    now = build_presentation(events, birth, _jd("1991-01-01T12:00+00:00"), max_age=1)["current"]
    assert now["previous_node"]["date"] == "1990-07-05"
    assert now["next_node"]["date"] == "1991-07-05"
    assert now["upcoming_nodes"] == [now["next_node"]]
    _, later = _cycles(7, 5, 16, 4.49, 1)
    assert later["jupiter_events"] == []  # same date but after 365.25 days


def test_first_year_opposition_is_future_until_its_exact_instant():
    birth, events = _cycles(4, 15, 0, 2.3522, 2)
    opposition, = events["aspects"]
    assert opposition.age_years == 0 and opposition.utc_datetime == "1990-07-13T12:53Z"
    for as_of in ("1990-04-16T12:00+00:00", "1990-07-13T12:00+00:00"):
        now = build_presentation(events, birth, _jd(as_of), max_age=2)["current"]
        assert now["previous_node"] is None
        assert now["next_node"]["date"] == "1990-07-13"
    hit = build_presentation(events, birth, opposition.exact_jd, max_age=2)["current"]
    assert hit["previous_node"]["date"] == "1990-07-13"
    assert hit["next_node"] is None


def test_phase_edges_use_unrounded_instants_and_keep_the_first_direct_pass():
    birth, events = _cycles(4, 15, 18, 2.3522, 80)
    jupiter = events["jupiter_events"]
    assert jupiter[0].exact_jd == birth  # natal orb anchor
    assert all(e.direction == "direct" for e in jupiter[1:])
    for index in (3, 14):
        hit = jupiter[index].exact_jd
        for seconds, expected in [(-1, index - 1), (0, index), (1, index)]:
            report = build_presentation(events, birth, hit + seconds / 86400)
            assert report["current"]["jupiter_phase_index"] == expected
    assert report["stats"] == {"saturn_count": 11, "jupiter_count": 28, "aspect_count": 16}
    # This MC has two direct passages with a retrograde passage in between.
    _, repeat = _cycles(4, 15, 21, -2.384487, 2)
    mc, = [e for e in repeat["jupiter_events"] if e.axis == "MC"]
    assert mc.local_date == "1990-09-06" and mc.direction == "direct"


def test_two_zero_age_axis_hits_follow_time_instead_of_axis_iteration_order():
    from hellenicstar_core.transit_ephemeris import longitude_at

    birth = _jd("1990-04-15T16:00+00:00")
    axes = {"Asc": longitude_at("jupiter", birth + 150),
            "MC": longitude_at("jupiter", birth + 100)}
    events = compute_transit_events(axes, birth, max_age=1)
    assert [(e.axis, e.age_years) for e in events["jupiter_events"]] == [("MC", 0), ("Asc", 0)]
    current = build_presentation(events, birth, birth + 125, max_age=1)["current"]
    assert current["jupiter_phase_index"] == 0
    assert current["previous_node"]["axis"] == "MC"
    assert current["next_node"]["axis"] == "Asc"


@pytest.mark.parametrize("mo,day,lng,years,utc", [
    (7, 5, 4.461826, 1, "1991-07-05T16:59:59.793+00:00"),
    (8, 4, 3.973665, 2, "1992-08-03T22:59:59.791+00:00"),
    (9, 3, 1.890027, 3, "1993-09-03T05:00:00.169+00:00"),
])
def test_partial_day_and_whole_day_find_the_same_minute(mo, day, lng, years, utc):
    # Target from independent longitude bisection at the natal MC.
    for horizon in (years, years + 1):
        _, events = _cycles(mo, day, 16, lng, horizon)
        crossing = next(e for e in events["jupiter_events"] if e.axis == "MC")
        assert (crossing.exact_jd - _jd(utc)) * 86400 == pytest.approx(0, abs=.005)
        assert crossing.utc_datetime == utc[:16] + "Z"


def test_real_fraction_of_a_second_before_midnight_stays_on_previous_day():
    from hellenicstar_core.saturn_jupiter_transits import _jd_to_local_date, _jd_to_utc_iso

    before = _jd("2026-01-01T22:59:59.800+00:00")
    midnight = _jd("2026-01-01T23:00:00+00:00")
    assert _jd_to_local_date(before, PARIS) == "2026-01-01"
    assert _jd_to_local_date(midnight, PARIS) == "2026-01-02"
    assert _jd_to_utc_iso(midnight) == "2026-01-01T23:00Z"


@pytest.mark.parametrize("birth_stamp,planet,first", [
    ("1995-02-26T03:09:00+08:00", "saturn", "2017-04-06T10:53:36+08:00"),
    ("1995-01-25T23:31:00+08:00", "jupiter", "2005-02-02T02:53:30+08:00"),
])
def test_station_inside_one_scan_step_does_not_hide_first_direct_pass(birth_stamp, planet, first):
    birth = _jd(birth_stamp)
    asc = swiss.houses(birth, 39.9042, 116.4074, b"P")[1][0]
    events = compute_transit_events({"Asc": asc}, birth, max_age=25, tz=ZoneInfo("Asia/Shanghai"))
    row = events[planet + "_events"][0]
    assert row.direction == "direct" and row.speed > 0
    assert abs(row.exact_jd - _jd(first)) * 86400 < 2


def test_relative_station_can_hide_two_crossings_of_one_aspect():
    from types import SimpleNamespace
    from hellenicstar_core.saturn_jupiter_transits import _scan_aspects

    start = _jd("2026-01-01T00:00:00+00:00")

    def pos(planet, t):
        if planet == "saturn":
            return SimpleNamespace(longitude=0, speed=0)
        d = t - start - 20.5
        return SimpleNamespace(longitude=90.001 - .04 * d*d, speed=-.08 * d)

    events = _scan_aspects(start, 21/365.25, None, pos)
    row, = [e for e in events if e.aspect == 90]
    assert row.direction == "direct" and start + 20 < row.exact_jd < start + 20.5
