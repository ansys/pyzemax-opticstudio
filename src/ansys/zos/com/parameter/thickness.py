"""Surface thickness parameter classes."""

from .base import LensQuantityParameter


# TODO (sjr) Define the available solve types for this class
class ThicknessParameter(LensQuantityParameter):
    """A surface thickness type parameter."""

    def __init__(self, TheCell):
        """Construct from the underlying editor cell object."""
        super().__init__(TheCell)
