"""Radius of curvature, and related, parameter classes."""

from .base import DimensionlessFloatParameter, LensQuantityParameter


# TODO (sjr) Define the available solve types for this class
class RadiusOfCurvParameter(LensQuantityParameter):
    """A radius of curvature type parameter."""

    def __init__(self, surf, enabled: bool = True):
        """Construct from the underlying editor cell object."""
        super().__init__(surf, surf.TheLDERow.RadiusCell, enabled=enabled)


# TODO (sjr) Define the available solve types for this class
class ConicParameter(DimensionlessFloatParameter):
    """A conic constant type parameter."""

    def __init__(self, surf, enabled: bool = True):
        """Construct from the underlying editor cell object."""
        super().__init__(surf, surf.TheLDERow.ConicCell, enabled=enabled)
