"""ISO timestamps shared by the API adapters and internal validators."""
from datetime import datetime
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


def parse_datetime_param(raw: str) -> datetime:
    """Parse an externally supplied instant. Never infer the caller's zone."""
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError('datetime 缺失或非法')
    try:
        dt = parse_iso_datetime(raw.strip())
    except ValueError:
        raise ValueError(f'datetime 格式非法：{raw}，应为 ISO 8601（如 2026-08-18T13:22:00+08:00）') from None
    if dt.tzinfo is None:
        raise ValueError(f'datetime 必须带时区偏移：{raw}，应为 ISO 8601 带 offset'
                         '（如 2026-08-18T13:22:00+08:00 或 2026-08-18T05:22:00Z）')
    return dt
