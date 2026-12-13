"""Build a chart at the resolved instant before product-specific enrichment."""
from datetime import datetime

from .natal_chart import NatalChartCalculator
from .civil_time_resolver import ResolvedBirthContext
from .transit_utils import body_position, EphemerisModeError
from . import swiss as swe


def calculate_resolved(ctx: ResolvedBirthContext, city: str = "",
                       country_code: str = "CN", house_system: str = "placidus") -> dict:
    # Startup checks only cover the probe epoch. Check the actual birth instant
    # before the chart engine wraps ephemeris errors in a generic response.
    try:
        for body in (*range(swe.SUN, swe.PLUTO + 1), swe.MEAN_NODE, swe.CHIRON):
            body_position(body, ctx.julian_day_ut)
    except (swe.Error, EphemerisModeError) as exc:
        raise ValueError("出生时刻缺少完整 Swiss 文件星历（含月亮与凯龙星），无法计算。") from exc

    snap = ctx.snapshot
    civ = datetime.fromisoformat(ctx.civil_dt)

    resolved = {
        "lat": snap.lat_wgs84,
        "lng": snap.lng_wgs84,
        "utc_offset": ctx.utc_offset,
    }

    nc = NatalChartCalculator()
    raw = nc.calculate(
        civ.year, civ.month, civ.day, civ.hour, civ.minute,
        city, country_code, resolved=resolved, house_system=house_system,
    )
    if raw.get("status") != "success":
        raise RuntimeError(f"引擎计算失败: {raw.get('message')}")

    return raw
