# Swiss Ephemeris data

The bundled binary ephemerides originate from Swiss Ephemeris (Astrodienst).
Upstream: https://github.com/aloistr/swisseph and https://www.astro.com/ftp/swisseph/ephe/.
This distribution selects the AGPL option; see `LICENSE.txt` in this directory
and the repository `LICENSE`. Preserve these notices when redistributing.

| File | Bytes | SHA256 |
| --- | ---: | --- |
| sepl_18.se1 | 484061 | ca1393ceab3a44fbc895887cf789c68819ae6a1cbc9b22225872dbe4ccd99a66 |
| semo_18.se1 | 1304771 | 1ca07bd67c24374d77226180c20a4f9996cba013697894810518e7eb582ca4f7 |
| seas_18.se1 | 240041 | 911a60ed2d706049dab426c03ebc58978fbef20ffd22f9ad957daa2a721e7d89 |
| swe_deltat.txt | 314 | d0f098c1435f8ad0ea753b4dc1744d87fcd38c998b65740267b7c5e872e77e8e |

The planetary and lunar files were carried over from the predecessor project.
The [main asteroid file](https://github.com/aloistr/swisseph/blob/bab4682a1822be3c107b0d671aeabd0f1d832dc6/ephe/seas_18.se1)
was refreshed on 2026-12-13. The verified directory takes precedence over
Kerykeion's older copy. Eclipse searches and file-mode checks use pyswisseph 2.10.3.2.
Planetary positions and house calculations use the embedded Swiss Ephemeris
3.00.01 data via pyswisseph3 0.1.1. The adapter rejects polar substitutions
and normalizes the one-based cusp and cusp-speed arrays.

The 2020–2027 annual ΔT entries come from Astrodienst's
[Swiss Ephemeris dt table](https://github.com/aloistr/swisseph3/blob/cf5b72bfe6a8989f6cf24dfa15b792ccad09eb12/swephlib.c#L2541-L2546).
2027.0 is a prediction. In Swiss Ephemeris 2.10.03 the first zero ends the
table. The 2028 marker prevents stale built-in predictions from extending it.
The library extrapolates beyond 2027.0. Recheck this convention on upgrades.
Startup checks both the interpolation and the extrapolation against the
[2026](https://www.astro.com/cgi/swetest.cgi?b=8.10.2026&n=1&p=01&arg=-ut04%3A00)
and [2028](https://www.astro.com/cgi/swetest.cgi?b=8.10.2028&n=1&p=01&arg=-ut04%3A00)
Astrodienst results for October 8 at 04 UT. Set the data path before any
time-dependent Swiss Ephemeris call in each thread, including house calculations.
Restart processes after replacing the four files together.

On 2026-10-14, with the standalone project's pinned ephemeris path, Saturn at noon
UT on January 1 in 1800, 1900, 2000 and 2399 returned the Swiss-file flag. This
corrects an inherited note claiming the planetary file could not serve 1800.
These samples do not validate every supported date or every body. Startup verifies
the expected file hashes and Sun/Moon/Jupiter/Saturn/Chiron file-mode samples.

After replacing files, update expected hashes in `services/ephemeris_guard.py` and
run `python -m pytest tests/test_ephemeris_guard.py`. `SWEPH_PATH` can override the
location, but the integrity gate still expects the documented assets.
