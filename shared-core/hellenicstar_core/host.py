"""The product owns geocoding, local databases and assembly of a natal response.

Each service runs in its own process. Installation of the host is explicit so
the numerical modules never import a Flask or MCP application.
"""
from pathlib import Path
from typing import Protocol


class Host(Protocol):
    def location_resolver(self): ...
    def lookup_cache(self, city): ...
    def compute(self, *args, **kwargs): ...
    def calc_from_context(self, *args, **kwargs): ...


_host: Host | None = None


def configure(product: Host, *, root: Path):
    global _host
    from . import ephemeris_guard
    ephemeris_guard.configure_data_root(root)
    _host = product


def current() -> Host:
    if _host is None:
        raise RuntimeError("Configure a HellenicStar host before resolving a birthplace")
    return _host


def compute(*args, **kwargs):
    return current().compute(*args, **kwargs)
