"""Natal calculation projections shared by both products."""
import hashlib
from .hellenistic import SIGN_CN, placidus_house, whole_sign_house
from . import __version__

MALEFICS = {"火星", "土星", "冥王星"}

# 行星中文名
PLANET_CN = {
    "sun": "太阳", "moon": "月亮", "mercury": "水星", "venus": "金星",
    "mars": "火星", "jupiter": "木星", "saturn": "土星",
    "uranus": "天王星", "neptune": "海王星", "pluto": "冥王星"
}


def natal_degrees(value: float) -> float:
    """Keep four decimals unless rounding would change the degree or sign.

    Consumers use these coordinates to derive signs, bounds and faces.
    A position just below 360° must stay in Pisces until the actual ingress.
    """
    value %= 360.0
    rounded = round(value, 4)
    return value if int(rounded) != int(value) else rounded


def context_token(name, ctx, product_version):
    """计算缓存指纹（plan §4.3）：完全决定一张盘的稳定字段。
    含 name + location_id + 坐标 + tz_iana + 民用时刻 + fold —— 下拉选 / 打字 / 案例
    重算只要解析到同一 ctx 就同 token 命中；裸坐标 location_id 为空时靠坐标+tz 区分，
    根治旧 token 以裸 city 串入 key 的混淆。"""
    s = ctx.snapshot
    raw = (f"{__version__}|{product_version}|{name}|{s.location_id}|{s.lat_wgs84!r}|{s.lng_wgs84!r}"
           f"|{s.tz_iana}|{s.version}|{ctx.civil_dt}|{ctx.utc_offset}|{ctx.fold}")
    return hashlib.md5(raw.encode()).hexdigest()[:12]


def _dedup_aspects(aspects):
    """去重相位列表：同一对天体同一相位角只保留 orb 最小的一条，并过滤 orb > 10°"""
    seen = {}
    for a in aspects:
        if a.get("orb", 99) > 10:
            continue
        # 用排序后的天体对 + 相位角作为唯一 key，消除 (A,B) / (B,A) 重复
        key = (tuple(sorted([a.get("point1", ""), a.get("point2", "")])), a.get("angle", 0))
        if key not in seen or a.get("orb", 99) < seen[key].get("orb", 99):
            seen[key] = a
    return sorted(seen.values(), key=lambda x: x.get("orb", 99))


def _build_natal_planets_full(data, asc_lon, cusps, fof_lon=None, pos_lon=None):
    """构建用于前端渲染星图的行星完整数据"""
    result = []
    planets_data = data.get("planets", {})
    special_data = data.get("special_points", {})
    # 主要行星映射
    PLANET_KEYS = ["sun", "moon", "mercury", "venus", "mars", "jupiter", "saturn", "uranus", "neptune", "pluto"]
    # 特殊星体
    SPECIAL_KEYS = {
        "true_north_lunar_node": "north_node",  # 北交点
        "true_south_lunar_node": "south_node",  # 南交点
        "chiron": "chiron"  # 凯龙星
    }

    for pk in PLANET_KEYS:
        p = planets_data.get(pk)
        if not p:
            continue
        lon = p.get("longitude", 0)
        sign_idx = int(lon // 30)
        deg = int(lon % 30)
        sign = p.get("sign", "")
        planet_cn = PLANET_CN.get(pk, pk)
        sign_cn = SIGN_CN.get(sign, sign)
        retrograde = p.get("retrograde", False)

        # 普拉西度制宫位
        house_p = p.get("house", 1)

        # 整宫制宫位：用星座序号差，避免经度差跨边界导致的宫位偏移
        # 与 natal_planets_w 保持一致
        asc_si  = int(asc_lon // 30) % 12
        planet_si = int(lon // 30) % 12
        house_w = (planet_si - asc_si + 12) % 12 + 1

        result.append({
            "key": pk,
            "cn": planet_cn,
            "lon": natal_degrees(lon),
            "sign": sign_cn,
            "sign_idx": sign_idx,
            "deg": deg,
            "house_p": house_p,
            "house_w": house_w,
            "retrograde": retrograde
        })

    # 添加轴点
    axes = data.get("axes", {})
    asc_data = axes.get("ascendant", {})
    mc_data = axes.get("midheaven", {})

    asc_lon_val = asc_data.get("longitude", 0)
    asc_sign_idx = int(asc_lon_val // 30)
    asc_sign = asc_data.get("sign", "")
    asc_sign_cn = SIGN_CN.get(asc_sign, asc_sign)
    asc_deg = int(asc_lon_val % 30)

    result.append({
        "key": "asc",
        "cn": "上升",
        "lon": natal_degrees(asc_lon_val),
        "sign": asc_sign_cn,
        "sign_idx": asc_sign_idx,
        "deg": asc_deg,
        "house_p": 1,
        "house_w": 1,
        "retrograde": False
    })

    mc_lon = mc_data.get("longitude", 0)
    mc_sign_idx = int(mc_lon // 30)
    mc_sign = mc_data.get("sign", "")
    mc_sign_cn = SIGN_CN.get(mc_sign, mc_sign)
    mc_deg = int(mc_lon % 30)
    mc_house_w = (int(mc_lon // 30) % 12 - int(asc_lon // 30) % 12 + 12) % 12 + 1

    result.append({
        "key": "mc",
        "cn": "天顶",
        "lon": natal_degrees(mc_lon),
        "sign": mc_sign_cn,
        "sign_idx": mc_sign_idx,
        "deg": mc_deg,
        "house_p": 10,
        "house_w": mc_house_w,
        "retrograde": False
    })

    # 添加精神点 (Pars Spiritus)
    if pos_lon is not None:
        pos_sign_idx = int(pos_lon // 30)
        pos_sign = ["白羊座","金牛座","双子座","巨蟹座","狮子座","处女座","天秤座","天蝎座","射手座","摩羯座","水瓶座","双鱼座"][pos_sign_idx]
        pos_deg = int(pos_lon % 30)
        pos_house_w = (int(pos_lon // 30) % 12 - int(asc_lon // 30) % 12 + 12) % 12 + 1
        pos_house_p = placidus_house(pos_lon, cusps)
        result.append({
            "key": "pars_spiritus",
            "cn": "精神点",
            "lon": natal_degrees(pos_lon),
            "sign": pos_sign,
            "sign_idx": pos_sign_idx,
            "deg": pos_deg,
            "house_p": pos_house_p,
            "house_w": pos_house_w,
            "retrograde": False
        })

    # 添加福点 (Pars Fortuna)
    if fof_lon is not None:
        fof_sign_idx = int(fof_lon // 30)
        fof_sign = ["白羊座","金牛座","双子座","巨蟹座","狮子座","处女座","天秤座","天蝎座","射手座","摩羯座","水瓶座","双鱼座"][fof_sign_idx]
        fof_deg = int(fof_lon % 30)
        fof_house_w = (int(fof_lon // 30) % 12 - int(asc_lon // 30) % 12 + 12) % 12 + 1
        fof_house_p = placidus_house(fof_lon, cusps)
        result.append({
            "key": "pars_fortuna",
            "cn": "福点",
            "lon": natal_degrees(fof_lon),
            "sign": fof_sign,
            "sign_idx": fof_sign_idx,
            "deg": fof_deg,
            "house_p": fof_house_p,
            "house_w": fof_house_w,
            "retrograde": False
        })

    # 添加凯龙星和南北交点
    SPECIAL_CN = {"chiron": "凯龙星", "north_node": "北交点", "south_node": "南交点"}
    for sk, dk in SPECIAL_KEYS.items():
        sp = special_data.get(sk)
        if not sp:
            continue
        lon = sp.get("longitude", 0)
        sign_idx = int(lon // 30)
        deg = int(lon % 30)
        sign = sp.get("sign", "")
        sign_cn = SIGN_CN.get(sign, sign)
        retrograde = sp.get("retrograde", False)
        # 整宫制宫位（星座序号差）
        house_w = (int(lon // 30) % 12 - int(asc_lon // 30) % 12 + 12) % 12 + 1
        # 普拉西度宫位（引擎已计算）
        house_p = sp.get("house", house_w)
        result.append({
            "key": dk,
            "cn": SPECIAL_CN.get(dk, dk),
            "lon": natal_degrees(lon),
            "sign": sign_cn,
            "sign_idx": sign_idx,
            "deg": deg,
            "house_p": house_p,
            "house_w": house_w,
            "retrograde": retrograde
        })

    return result

def _build_care_data(cared, mapping):
    """将 fortuna_projection 的 cared/mapping 转为前端格式"""
    from . import fortuna_projection as fp
    result = []
    for fc in fp.CARE_HOUSES:
        nh = mapping.get(fc, 0)
        entries = cared.get(fc, [])
        planets = [{"planet": pcn, "sign": s} for pcn, _, s, _ in entries]
        result.append({
            "fortune_house": fc,
            "natal_house": nh,
            "planets": planets,
            # 凶宫赦免检查
            "pardon": [{"planet": pcn, "house": nh, "desc": ""}
                       for pcn, nh2, _, _ in entries if nh2 in fp.MALEFIC_HOUSES],
            # 凶星检查
            "malefics": [{"planet": pcn, "house": nh}
                         for pcn, _, _, _ in entries if pcn in fp.MALEFIC_PLANETS],
        })
    return result


def _build_malefic_check(cared, mapping, natal_planets):
    """构建凶星检查数据"""
    from . import fortuna_projection as fp

    # 被照顾的本命宫集合（mapping 的值）
    protected_natal_houses = set(mapping.values())

    result = []
    for pcn, natal_house, sign, _ in natal_planets:
        if pcn not in MALEFICS:
            continue
        natal_house_num = int(natal_house) if isinstance(natal_house, int) else int(natal_house.replace("宫", ""))
        # 凶星是否被照顾：凶星所在的本命宫是否被照顾
        is_protected = natal_house_num in protected_natal_houses
        # 找到该凶星所在的福点盘宫位
        fortune_house = None
        for fc in fp.CARE_HOUSES:
            entries = cared.get(fc, [])
            if any(p == pcn for p, _, _, _ in entries):
                fortune_house = fc
                break

        result.append({
            "planet": pcn,
            "natal_house": natal_house_num,
            "sign": sign,
            "is_protected": is_protected,
            "fortune_house": fortune_house,
        })

    return result


def _build_lunation_data(lunations, data=None):
    """将 engine lunations 转为前端格式 {before: [...], after: [...]}
    每组：最接近的1个食相 + 最接近的1个非食相月相
    附加双宫制落入宫位"""
    SIGN_ORDER = {"白羊":0,"金牛":1,"双子":2,"巨蟹":3,"狮子":4,"处女":5,
                  "天秤":6,"天蝎":7,"射手":8,"摩羯":9,"水瓶":10,"双鱼":11}

    # 获取 Placidus cusps & Whole Sign ASC
    cusps = None
    asc_sign_idx = 0
    if data:
        houses = data.get("houses", {})
        cusps = houses.get("cusps")
        axes = data.get("axes", {})
        asc_sign_cn = axes.get("ascendant", {}).get("sign_zh", "白羊").replace("座", "")
        asc_sign_idx = SIGN_ORDER.get(asc_sign_cn, 0)

    def _lon(sign_cn, degree):
        return SIGN_ORDER.get(sign_cn, 0) * 30 + degree

    def _house_p(lon):
        return placidus_house(lon, cusps) if cusps else 0

    def _house_w(sign_cn):
        si = SIGN_ORDER.get(sign_cn, 0)
        return whole_sign_house(si * 30, asc_sign_idx * 30)

    def _enrich(events):
        for e in events:
            lon = _lon(e.get("sign_cn",""), e.get("degree",0))
            e["house_p"] = _house_p(lon)
            e["house_w"] = _house_w(e.get("sign_cn",""))
        return events

    all_events = lunations.get("all", [])

    def _pick_pair(events):
        eclipses = sorted([e for e in events if e.get("eclipse")], key=lambda x: abs(x["days"]))
        lunations_only = sorted([e for e in events if not e.get("eclipse")], key=lambda x: abs(x["days"]))
        result = []
        if eclipses: result.append(eclipses[0])
        if lunations_only: result.append(lunations_only[0])
        result.sort(key=lambda x: abs(x["days"]))
        return result

    before = [e for e in all_events if e.get("days", 0) < 0]
    after = [e for e in all_events if e.get("days", 0) > 0]
    return {
        "before": _enrich(_pick_pair(before)),
        "after": _enrich(_pick_pair(after)),
    }
