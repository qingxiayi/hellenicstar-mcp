"""ISO timestamps shared by the API adapters and internal validators."""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
import re


_FRACTION = re.compile(r'(?<=\d\d:\d\d:\d\d)[.,]([0-9]*)(?=$|[+-])')


def parse_iso_datetime(text: str) -> datetime:
    """Match Python 3.11+ microsecond precision on Python 3.10, without rounding."""
    if text.endswith('Z'):
        text = text[:-1] + '+00:00'
    # 3.10 only accepts three or six fractional digits. Keep the offset intact.
    match = _FRACTION.search(text)
    if match:
        if not match[1]:
            raise ValueError('Missing fractional seconds')
        text = text[:match.start()] + '.' + match[1][:6].ljust(6, '0') + text[match.end():]
    return datetime.fromisoformat(text)


def localize_transit(dt: datetime, tz_name: str) -> datetime:
    """Resolve a wall time on the transit date, including sub-minute history."""
    try:
        zone = ZoneInfo(tz_name)
    except (TypeError, ValueError, ZoneInfoNotFoundError):
        raise ValueError("无法确定行运地点的时区，请确认地点") from None
    valid = []
    try:
        for fold in (0, 1):
            local = dt.replace(tzinfo=zone, fold=fold)
            utc = local.astimezone(timezone.utc)
            if utc.astimezone(zone).replace(tzinfo=None) == dt and utc not in valid:
                valid.append(utc)
    except OverflowError:
        raise ValueError("行运时间超出可计算范围") from None
    if not valid:
        raise ValueError(f"{dt.isoformat()} 在 {tz_name} 因时钟前拨而不存在，请选择其他时间")
    if len(valid) > 1:
        first, second = (v.astimezone(zone).isoformat() for v in valid)
        raise ValueError(f"该时间在 {tz_name} 出现两次，请选择第一次 {first} 或第二次 {second}")
    return valid[0].astimezone(zone)


def parse_datetime_param(raw: str, *, tz_name: str | None = None) -> datetime:
    """An explicit offset wins. Only a resolved place permits a local time."""
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError('datetime 缺失或非法')
    text = raw.strip()
    try:
        dt = parse_iso_datetime(text)
    except ValueError:
        raise ValueError(f'datetime 格式非法：{raw}，应为 ISO 8601（如 2026-08-18T13:22:00+08:00）') from None
    if dt.tzinfo is not None:
        return dt
    if not tz_name:
        raise ValueError("未指定地点时 datetime 必须带时区偏移或 Z")
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}[Tt ][0-9]{2}:[0-9]{2}(?::[0-9]{2}(?:[.,][0-9]+)?)?", text):
        raise ValueError("请提供当地日期和时间，如 2026-08-18T13:22:00")
    return localize_transit(dt, tz_name)
