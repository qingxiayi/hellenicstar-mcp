"""Shared calculation package setup and lazy local data providers."""
from importlib import import_module
from pathlib import Path
from hellenicstar_core.host import configure
from hellenicstar_core import __version__ as installed_version
from core_release import VERSION

if installed_version != VERSION:
    raise RuntimeError(f"Expected hellenicstar-core {VERSION}, found {installed_version}")


class Product:
    @staticmethod
    def location_resolver():
        from .location_resolver import LocationResolver
        return LocationResolver()

    @staticmethod
    def lookup_cache(city):
        from .geocoding import lookup_cache
        return lookup_cache(city)

    @staticmethod
    def compute(*args, **kwargs):
        from .calculator import compute
        return compute(*args, **kwargs)

    @staticmethod
    def calc_from_context(*args, **kwargs):
        from .engine_adapter import calc_from_context
        return calc_from_context(*args, **kwargs)


configure(Product(), root=Path(__file__).resolve().parents[1])


def preload_core_aliases():
    """Finish replacing compatibility modules before starting calculation threads.

    Two concurrent first imports can leave one thread holding the temporary
    module instead of its replacement in sys.modules. Fail startup if a
    required import fails. Swiss settings are still applied per worker thread.
    """
    for name in (
        "engine.jones",
        "engine.natal_chart",
        "hellenistic",
        "services.aspect_windows",
        "services.civil_time_resolver",
        "services.davison_chart",
        "services.ephemeris_guard",
        "services.forecast_natal",
        "services.house_systems",
        "services.jones_pattern",
        "services.jones_pattern_guide",
        "services.lunar_return",
        "services.natal_house_rulers",
        "services.primary_directions_geometry",
        "services.progressed_phase",
        "services.relationship_charts",
        "services.relocation_chart",
        "services.retrograde_motion",
        "services.saturn_jupiter_transits",
        "services.secondary_progressions",
        "services.sky_now",
        "services.solar_arc_compute",
        "services.solar_arc_engine",
        "services.solar_return",
        "services.solar_return_advanced",
        "services.swiss",
        "services.time_lords",
        "services.transit_ephemeris",
        "services.transit_lifetime",
        "services.transit_natal",
        "services.transit_patterns",
        "services.transit_presentation",
        "services.transit_utils",
        "services.zodiacal_releasing",
    ):
        import_module(name)
