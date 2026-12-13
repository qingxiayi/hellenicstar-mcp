"""A clean server import must finish replacing the compatibility modules."""
import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]


def test_core_aliases_ready_before_first_concurrent_call(tmp_path):
    # A fresh process prevents imports from pytest collection masking lazy aliases.
    aliases = sorted(
        ".".join(path.relative_to(ROOT).with_suffix("").parts)
        for directory in (ROOT, ROOT / "engine", ROOT / "services")
        for path in directory.glob("*.py")
        if "sys.modules[__name__] = _implementation" in path.read_text(encoding="utf-8")
    )
    assert {"services.forecast_natal", "services.progressed_phase",
            "services.solar_arc_compute"} <= set(aliases)
    probe = """
import sys
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import mcp_server

missing = [name for name in sys.argv[1:] if name not in sys.modules]
assert not missing, missing
for alias in sys.argv[1:]:
    module = sys.modules[alias]
    assert module.__name__.startswith("hellenicstar_core."), alias
    assert module is sys.modules[module.__name__], alias

gate = Barrier(2, timeout=10)
def first_call(_):
    gate.wait()
    from services.forecast_natal import build_forecast_natal
    from services.progressed_phase import build_report
    from services.solar_arc_compute import compute_solar_arc_events
    return build_forecast_natal, build_report, compute_solar_arc_events

with ThreadPoolExecutor(2) as workers:
    a, b = workers.map(first_call, range(2))
assert a == b and all(map(callable, a))
"""
    subprocess.run(
        [sys.executable, "-c", probe, *aliases],
        cwd=ROOT, check=True, timeout=60,
        env={**os.environ, "MCP_RATE_LIMIT_DB_PATH": str(tmp_path / "rate.db")},
    )
