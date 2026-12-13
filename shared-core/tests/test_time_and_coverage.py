"""Regression tests for the end of the supported UT range and time precision."""
from concurrent.futures import ThreadPoolExecutor
import math

import pytest

from hellenicstar_core import aspect_windows, ephemeris_guard, swiss


def test_last_second_reference_in_worker():
    # Astrodienst swetest, 2399-12-31 23:59:59 UT, TT falls in 2400.
    last = swiss.julday(2400, 1, 1, 0)

    def positions():
        result = []
        for body, target in [(swiss.SUN, 279.7802723), (swiss.MOON, 324.6955743)]:
            xyz, flags = swiss.calc_ut(last - 1 / 86400, body)
            assert flags & swiss.FLG_SWIEPH
            assert xyz[0] == pytest.approx(target, abs=0.00000006)
            result.append(swiss.calc_ut(math.nextafter(last, -math.inf), body)[0][0])
        return result

    with ThreadPoolExecutor(max_workers=1) as pool:
        assert pool.submit(positions).result() == positions()
    with pytest.raises(swiss.Error, match="Outside supported"):
        swiss.calc_ut(last, swiss.MOON)


def test_guard_rejects_altered_se3_table(monkeypatch, tmp_path):
    assert ephemeris_guard.verify_ephemeris()["se3_boundary"]["match"]
    (tmp_path / "sepl_24.se3").write_bytes(b"corrupt fixture")
    monkeypatch.setattr(ephemeris_guard, "SE3_DIR", str(tmp_path))
    with pytest.raises(ephemeris_guard.EphemerisModeError, match="sepl_24.se3"):
        ephemeris_guard.verify_ephemeris()


def test_window_cache_preserves_instant_and_coordinates():
    t = swiss.julday(2026, 4, 15, 11 + 21 / 60 + 33 / 3600)
    def positions(when, lng):
        groups = aspect_windows.aspect_groups(when, 48.8566, lng, ("moon", "pars_spiritus"))
        return [g["lon"] for g in groups]
    x = positions(t, 2.3522)
    assert x[0] == round(swiss.calc_ut(t, swiss.MOON)[0][0], 4)
    assert x != positions(t+1/86400, 2.3522)
    assert x != positions(t, 2.35224) or positions(t, 2.35216) != x
    assert x == positions(t, 2.3522)
