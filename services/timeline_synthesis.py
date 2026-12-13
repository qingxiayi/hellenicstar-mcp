"""Deterministic, data-only synthesis of existing timing calculations.

The caller supplies the already validated natal result and birth input. This
module supplies the MCP timeline without changing any Mini Program route.
Intervals are half-open; all displayed dates use the birth-place time zone.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import calendar
import re
from importlib.metadata import version
from zoneinfo import ZoneInfo

from services import swiss as swe

from services.ephemeris_guard import apply_ephe_path, EXPECTED_SHA256
from services.solar_arc_engine import MAX_SUPPORTED_AGE, TROPICAL_YEAR_DAYS


ENGINE_VERSION = "timeline-synthesis-5"
MAX_SPAN_YEARS = 3
from hellenicstar_core.timeline_events import (
    SECONDARY_SCAN_DAYS, SECONDARY_MOON_SCAN_DAYS, SECONDARY_ROOT_TOLERANCE_DAYS,
    RESONANCE_WINDOW_DAYS, TECHNIQUE_PRIORITY, WEIGHTS, NATURES,
    _TRANSIT_PLANETS, _AXES, _SECONDARY_ASPECTS, _utc_from_jd, _utc_second_text,
    _jd_from_utc, _moment, _event, _sort_key, _append_periods, _secondary_events,
    _resonances, _resonance_row,
)

_NATAL_PLANETS = ("sun", "moon", "mercury", "venus", "mars", "jupiter",
                  "saturn", "uranus", "neptune", "pluto")



def _transit_events(events: list, snapshot, start: datetime, end: datetime,
                    zone: ZoneInfo) -> None:
    from services.transit_natal import compute_filtered_events, ASPECT_ANGLES
    data = compute_filtered_events(snapshot, _jd_from_utc(start), _jd_from_utc(end),
                                   planets=_TRANSIT_PLANETS, natal_points=_NATAL_PLANETS + _AXES,
                                   aspects=ASPECT_ANGLES, max_days=None,
                                   collapse_series=False)
    for row in data["events"]:
        when = _moment(row["exact_utc"])
        axis = row['natal_point'] in _AXES
        events.append(_event("transits", "axis_contact" if axis else "exact_aspect", "exact", when, zone,
                             f"{'axis' if axis else 'planet'}:{row['natal_point']}",
                             {"planet": row["transit_planet"], "target": row["natal_point"],
                              "angle": row['angle'], "directed_angle": row['directed_angle'],
                              "direction": row["direction"], "series_id": row['series_id'],
                              "contact_index": row["contact_index"],
                              "contact_total": row["contact_total"]}))


def _progressed_context(snapshot, start, end):
    """State at query start and all eight-phase boundaries in the query.

    Kept outside exact aspect events: a phase transition is not a contact with
    one natal planet and must not create a spurious resonance on that planet.
    """
    from services import progressed_phase
    from services.secondary_progressions import SIGNS_ZH

    birth_jd = snapshot.birth_jd_ut
    lo, hi = _jd_from_utc(start), _jd_from_utc(end)
    age_lo, age_hi = (lo - birth_jd) / TROPICAL_YEAR_DAYS, (hi - birth_jd) / TROPICAL_YEAR_DAYS
    phase = progressed_phase.phase_snapshot(birth_jd, age_lo)
    transitions = []
    for index in range(8):
        age = progressed_phase.solve_phase_age(birth_jd, index * 45, age_lo, age_hi)
        if age is None:
            continue
        jd = birth_jd + age * TROPICAL_YEAR_DAYS
        if not lo <= jd < hi:
            continue
        at = _utc_from_jd(jd)
        transitions.append({
            'phase_num': index + 1,
            'phase_name': progressed_phase.NatalChartCalculator.PHASE_NAMES[index],
            'exact_utc': at.isoformat(timespec='seconds').replace('+00:00', 'Z'),
            'local_at': at.astimezone(start.tzinfo).isoformat(timespec='seconds'),
            'date': at.astimezone(start.tzinfo).date().isoformat(),
        })
    transitions.sort(key=lambda r: r['exact_utc'])
    return {
        'as_of_utc': start.astimezone(timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z'),
        'phase_at_start': phase,
        'sun_sign_at_start': SIGNS_ZH[int(phase['sun_lon'] // 30)],
        'moon_sign_at_start': SIGNS_ZH[int(phase['moon_lon'] // 30)],
        'phase_transitions': transitions,
        'time_precision': 'minute',
    }


def _local_day_start(day, zone):
    # At a skipped midnight, use its forward-normalized valid wall time.
    # A wholly skipped civil date is rejected rather than silently renamed.
    midnight = datetime.combine(day, datetime.min.time(), tzinfo=zone)
    valid = midnight.astimezone(timezone.utc).astimezone(zone)
    if valid.date() != day:
        raise ValueError("查询边界日期在出生地时区不存在，请选择有效日期")
    return valid


def resolve_timeline_range(birth_context: dict, target_year=None, span_years=1,
                           start_date=None):
    """Resolve an explicit, reproducible calendar-year or anniversary interval."""
    if isinstance(span_years, bool) or not isinstance(span_years, int) or not 1 <= span_years <= MAX_SPAN_YEARS:
        raise ValueError("span_years 需在 1–3")
    if target_year is not None and start_date is not None:
        raise ValueError("target_year 与 start_date 只能选择一个")
    if start_date is not None:
        if not isinstance(start_date, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", start_date):
            raise ValueError("start_date 需为 YYYY-MM-DD，不接受 today 等相对日期")
        try:
            first = date.fromisoformat(start_date)
        except ValueError as exc:
            raise ValueError("start_date 需为有效日期") from exc
        if not 1900 <= first.year <= 2099:
            raise ValueError("start_date 起始年份需在 1900–2099")
        end_year = first.year + span_years
        last = first.replace(year=end_year, day=min(first.day, calendar.monthrange(end_year, first.month)[1]))
        mode = 'rolling_years'
    else:
        if isinstance(target_year, bool) or not isinstance(target_year, int) or not 1900 <= target_year <= 2099:
            raise ValueError("需提供 target_year（1900–2099）或 start_date")
        first, last = date(target_year, 1, 1), date(target_year + span_years, 1, 1)
        mode = 'calendar_years'
    zone = ZoneInfo(birth_context['tz_iana'])
    birth_local = datetime.fromisoformat(birth_context['civil_dt']).replace(
        tzinfo=zone, fold=birth_context.get('fold') or 0)
    requested = _local_day_start(first, zone)
    start = max(requested, birth_local)
    end = _local_day_start(last, zone)
    if end <= birth_local or end > birth_local + timedelta(days=100 * 365.2425):
        raise ValueError("时间线需在出生后、黄道释放的 100 年窗口内")
    metadata = dict(mode=mode, requested_start_date=first.isoformat(),
                    end_date_exclusive=last.isoformat(),
                    start_local=start.isoformat(), end_local=end.isoformat(),
                    start_utc=start.astimezone(timezone.utc).isoformat().replace('+00:00', 'Z'),
                    end_utc=end.astimezone(timezone.utc).isoformat().replace('+00:00', 'Z'),
                    clipped_to_birth=start > requested,
                    anniversary_policy='same_month_day_feb29_clamped_to_feb28',
                    midnight_policy='first_occurrence_gap_forward_skipped_date_rejected')
    return start, end, metadata


def compute_timeline_synthesis(natal: dict, birth: dict, target_year: int | None = None,
                               span_years: int = 1, *, snapshot=None, start_date: str | None = None) -> dict:
    """Compute one to three calendar years or years from an explicit local date.

    ``natal`` is the validated ``services.calculator.compute`` result; ``birth``
    contains canonical location_id and resolved fold. Supplying a forecast
    snapshot avoids a second natal calculation in callers that already have it.
    """
    start, end, query_range = resolve_timeline_range(
        natal['birth_context'], target_year, span_years, start_date)
    zone = ZoneInfo(natal["birth_context"]["tz_iana"])
    if snapshot is None:
        from services.forecast_natal import build_forecast_natal
        snapshot = build_forecast_natal(birth)
    events = []
    _append_periods(events, natal, birth, start, end, zone)
    _secondary_events(events, snapshot, start, end, zone)
    _transit_events(events, snapshot, start, end, zone)
    events.sort(key=_sort_key)
    for index, row in enumerate(events):
        row["index"] = index
    from services.timeline_windows import (compute_aspect_windows, TRANSIT_PADDING_DAYS,
                                           SECONDARY_PADDING_DAYS)
    from services.transit_natal import ORBS
    from services.secondary_progressions import PROG_TO_NATAL_ORBS
    windows = compute_aspect_windows(
        snapshot, _jd_from_utc(start), _jd_from_utc(end), events, _TRANSIT_PLANETS,
        _utc_second_text)
    from services.timeline_reading import build_reading_views, policy as reading_policy
    reading = build_reading_views(natal, events, windows)
    return {
        "engine_version": ENGINE_VERSION,
        "settings": {"target_year": target_year, "span_years": span_years,
                     "start_date": start_date, "query_range": query_range,
                     "reading_policy": reading_policy(),
                     "timezone": zone.key, "interval_semantics": "start_inclusive_end_exclusive",
                     "secondary_scan_days": SECONDARY_SCAN_DAYS,
                     "secondary_moon_scan_days": SECONDARY_MOON_SCAN_DAYS,
                     "secondary_root_tolerance_civil_minutes": SECONDARY_ROOT_TOLERANCE_DAYS * 1440,
                     "secondary_root_tolerance_civil_seconds": SECONDARY_ROOT_TOLERANCE_DAYS * 86400,
                     "resonance_window_days": RESONANCE_WINDOW_DAYS,
                     "transit_planets": list(_TRANSIT_PLANETS),
                     "transit_natal_planets": list(_NATAL_PLANETS),
                     "transit_planet_aspects": [0, 60, 90, 120, 180],
                     "transit_axis_aspects": [0],
                     "secondary_aspects": list(_SECONDARY_ASPECTS),
                     "secondary_sign_ingress_planets": ['sun', 'moon'],
                     "window_policy": {
                         "meaning": "orb_membership_not_life_event_duration",
                         "transit_orbs_by_group": {group: {str(k): v for k, v in orbs.items()}
                                                    for group, orbs in ORBS.items()},
                         "transit_orb_groups": {p: 'fast' if p == 'jupiter' else 'slow'
                                                for p in _TRANSIT_PLANETS},
                         "secondary_orbs": {str(k): PROG_TO_NATAL_ORBS[k] for k in _SECONDARY_ASPECTS},
                         "transit_search_padding_days": TRANSIT_PADDING_DAYS,
                         "secondary_search_padding_days": SECONDARY_PADDING_DAYS,
                         "boundary_precision": "minute",
                         "clipped_to_query": True,
                         "unknown_boundaries": "null_with_search_or_birth_limit_status",
                     },
                     "pyswisseph_package_version": version("pyswisseph3"),
                     "pyswisseph_version": swe.version,
                     "ephemeris_expected_sha256": dict(EXPECTED_SHA256)},
        "event_count": len(events), "events": events,
        "aspect_window_count": len(windows), "aspect_windows": windows,
        "progressed_context": _progressed_context(snapshot, start, end),
        "resonances": _resonances(events),
        **reading,
    }
