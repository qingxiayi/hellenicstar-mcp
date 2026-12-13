"""Swiss Ephemeris 3 positions and houses with the project's zero-based API.

SE2 remains the provider for eclipse searches and existing calendar utilities.
Keep the existing file coverage contract even though SE3 embeds a longer span.
"""
import swisseph as legacy
import swisseph3 as native

version = native.version
Error = legacy.Error
sidtime = native.sidtime
_START = legacy.julday(1800, 1, 1, 0)
_END = legacy.julday(2400, 1, 1, 0)


def __getattr__(name):
    return getattr(legacy, name)


def calc_ut(tjdut, planet, flags=legacy.FLG_SWIEPH | legacy.FLG_SPEED):
    if not _START <= tjdut < _END:
        raise Error("Outside supported Swiss Ephemeris interval (1800–2399 UT)")
    if tjdut >= _END - 1:
        # A caller on a fresh thread may reach the TT table boundary without
        # going through the product's startup or request guard.
        from .ephemeris_guard import ensure_ephe_path
        ensure_ephe_path()
    try:
        return native.calc_ut(tjdut, planet, flags)
    except native.Error as exc:
        raise Error(str(exc)) from exc


def _house_result(fn, *args, **kwargs):
    try:
        result = fn(*args, **kwargs)
    except native.Error as exc:
        raise Error(str(exc)) from exc
    # SE3 may return Porphyry plus a warning when Placidus or Koch fails.
    # Never label a substitute as the requested system.
    if result.serr:
        raise Error(result.serr)
    return tuple(values[1:] if i in (0, 2) else values
                 for i, values in enumerate(result))


def houses(*args, **kwargs):
    return _house_result(native.houses, *args, **kwargs)


def houses_ex(*args, **kwargs):
    return _house_result(native.houses_ex, *args, **kwargs)


def houses_ex2(*args, **kwargs):
    return _house_result(native.houses_ex2, *args, **kwargs)


def houses_armc(*args, **kwargs):
    return _house_result(native.houses_armc, *args, **kwargs)
