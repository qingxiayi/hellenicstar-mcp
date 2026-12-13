"""Compatibility import. Implementation lives in hellenicstar-core."""
import sys
from hellenicstar_core import natal_house_rulers as _implementation

sys.modules[__name__] = _implementation
