"""Thermal coefficient of expansion parameter classes."""

from .base import DimensionlessFloatParameter


# TODO (sjr) Define the available solve types for this class
# TODO (sjr) Is TCE dimensionless? Probably not, need to revisit this
class TCEParameter(DimensionlessFloatParameter):
    """A thermal coefficient of expansion parameter type."""

    def __init__(self, TheCell, enabled: bool = True):
        """Construct from the underlying editor cell object."""
        super().__init__(TheCell, enabled=enabled)
