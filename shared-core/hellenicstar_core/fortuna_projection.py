from typing import Dict, List, Tuple, Set, Optional, Callable

# ── 常量 ──────────────────────────────────────────

SIGNS = [
    "白羊座", "金牛座", "双子座", "巨蟹座",
    "狮子座", "处女座", "天秤座", "天蝎座",
    "射手座", "摩羯座", "水瓶座", "双鱼座",
]

PLANETS: Dict[str, str] = {
    "sun": "太阳", "moon": "月亮", "mercury": "水星", "venus": "金星",
    "mars": "火星", "jupiter": "木星", "saturn": "土星", "pluto": "冥王星",
}

CARE_HOUSES: List[int] = [1, 4, 7, 10, 11]
MALEFIC_HOUSES: Dict[int, str] = {6: "", 8: "", 12: ""}
MALEFIC_PLANETS: Set[str] = {"火星", "土星", "冥王星"}

# 行星条目: (中文名, 本命宫位, 星座名, 星座内度数)
PlanetEntry = Tuple[str, int, str, float]
# 照顾结果: {福点盘宫号: [(行星, 本命宫位, 星座, 度数), ...]}
CareResult = Dict[int, List[PlanetEntry]]


# ── 工具函数 ──────────────────────────────────────

def sign_of(lon: float) -> Tuple[str, float]:
    """经度 → (星座名, 星座内度数)"""
    si = int(lon // 30) % 12
    return SIGNS[si], lon % 30


from .hellenistic import placidus_house, whole_sign_house


# ── 核心投影 ──────────────────────────────────────

def project(
    data: Dict,
    house_fn: Callable,
    house_arg,
) -> Tuple[int, Dict[int, int], CareResult]:
    """
    福点盘投影核心函数。

    Args:
        data: 本命盘数据 (adapter.get_natal_chart 返回的 data)
        house_fn: 宫位判定函数 (lon, *house_args) → 本命宫位号
        house_args: 传给 house_fn 的额外参数

    Returns:
        (福点在本命的宫位, {福点盘宫→本命宫}, {福点盘宫→[(行星,本命宫,星座,度数)]})
    """
    fof_lon = data["special_points"]["part_of_fortune"]["longitude"]
    fof_natal = house_fn(fof_lon, house_arg)

    # 福点盘照顾宫位 → 本命宫位映射
    mapping: Dict[int, int] = {}
    for fc in CARE_HOUSES:
        mapping[fc] = ((fof_natal - 1 + fc - 1) % 12) + 1

    # 收集本命行星并按宫位分组
    by_natal: Dict[int, List[PlanetEntry]] = {}
    for k, v in data["planets"].items():
        if k not in PLANETS:
            continue
        nh = house_fn(v["longitude"], house_arg)
        pcn = PLANETS[k]
        s, pos = sign_of(v["longitude"])
        by_natal.setdefault(nh, []).append((pcn, nh, s, pos))

    # 找每个福点盘照顾宫位里的行星
    cared: CareResult = {}
    for fc in CARE_HOUSES:
        nh = mapping[fc]
        cared[fc] = by_natal.get(nh, [])

    return fof_natal, mapping, cared


# ── 数据获取 ──────────────────────────────────────
