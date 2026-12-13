# -*- coding: utf-8 -*-
"""
services/engine_adapter.py —— EngineAdapter（plan §5.2/§5.3）。

接收 CivilTimeResolver 产出的 ResolvedBirthContext，把唯一 UTC 瞬间拆成引擎天文层
需要的形态，一次出全量（行星 / 宫位 / 四轴 / 南北交点 / 凯龙 / 福点·精神点 /
日月食 / 相位 / 相位格局）。
"""

from typing import Dict

from services.civil_time_resolver import ResolvedBirthContext

from hellenicstar_core.pattern_filter import strip_axis_patterns, _strip_axes_from_result


def calc_from_context(ctx: ResolvedBirthContext, name: str = "",
                      city: str = "", country_code: str = "CN",
                      house_system: str = "placidus") -> Dict:
    """ResolvedBirthContext → 完整本命盘 data（与旧 get_natal_data 返回同构）。"""
    import services.core_host  # bind local ephemeris and location providers
    from hellenicstar_core.resolved_natal import calculate_resolved
    from adapter import _enhance_with_patterns

    raw = calculate_resolved(ctx, city, country_code, house_system)
    return _strip_axes_from_result(_enhance_with_patterns(raw))
