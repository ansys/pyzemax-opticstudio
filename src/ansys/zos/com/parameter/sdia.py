"""Semi-diameter type parameter classes."""

from .base import LensQuantityParameter


# TODO (sjr) Define the available solve types for this class
class ChipZoneParameter(LensQuantityParameter):
    """A chip zone type parameter."""

    def __init__(self, TheCell, enabled: bool = True):
        """Construct from the underlying editor cell object."""
        super().__init__(TheCell, enabled=enabled)


# TODO (sjr) Define the available solve types for this class
class ClearSDIAParameter(LensQuantityParameter):
    """A clear semi-diameter type parameter."""

    def __init__(self, TheCell, enabled: bool = True):
        """Construct from the underlying editor cell object."""
        super().__init__(TheCell, enabled=enabled)


# TODO (sjr) Define the available solve types for this class
class MechSDIAParameter(LensQuantityParameter):
    """A mechanical semi-diameter type parameter."""

    def __init__(self, TheCell, enabled: bool = True):
        """Construct from the underlying editor cell object."""
        super().__init__(TheCell, enabled=enabled)
