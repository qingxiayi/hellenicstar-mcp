"""Compatibility import. Implementation lives in hellenicstar-core."""
import sys
from hellenicstar_core import jones_pattern as _implementation

sys.modules[__name__] = _implementation
