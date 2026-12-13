"""Rudhyar octants. Product labels may differ, the boundary belongs to the new phase."""
PHASE_STEP_DEG = 45.0


def phase_index(elongation: float) -> int:
    """Zero-based octant of the oriented Moon-minus-Sun longitude."""
    return int((elongation % 360.0) // PHASE_STEP_DEG) % 8
