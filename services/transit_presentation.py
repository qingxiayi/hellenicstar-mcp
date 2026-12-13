"""Compatibility import. Implementation lives in hellenicstar-core."""
import sys
import services.core_host  # configure the local ephemeris path and resolvers
from hellenicstar_core import transit_presentation as _implementation

sys.modules[__name__] = _implementation
