"""Surface thickness parameter classes."""

from .base import LensQuantityParameter


# TODO (sjr) Define the available solve types for this class
class ThicknessParameter(LensQuantityParameter):
    """A surface thickness type parameter."""

    _name = "Thickness"

    def __init__(self, surf, enabled: bool = True):
        """Construct from the underlying editor cell object."""
        super().__init__(surf, surf.TheLDERow.ThicknessCell, enabled=enabled)
