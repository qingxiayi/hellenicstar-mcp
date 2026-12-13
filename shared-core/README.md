# HellenicStar calculation core 0.1.3

This directory contains the source for the pinned wheel in ../vendor. Run the MCP server from the repository root after installing requirements.lock. The host supplies the data directory and location resolver.

To rebuild and compare the wheel with the release pin, use `python tools/pin.py --check ..` here with uv and the uv_build backend available offline. Run `SWEPH_PATH="$PWD/../ephe" python -m pytest -q tests` here to exercise the core. Production installation uses the verified wheel and requires no sibling project.
