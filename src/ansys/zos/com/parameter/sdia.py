"""Semi-diameter type parameter classes."""

from .base import LensQuantityParameter


# TODO (sjr) Define the available solve types for this class
class ChipZoneParameter(LensQuantityParameter):
    """A chip zone type parameter."""

    _name = "Chip Zone"

    def __init__(self, surf, enabled: bool = True):
        """Construct from the underlying editor cell object."""
        super().__init__(surf, surf.TheLDERow.ChipZoneCell, enabled=enabled)


# TODO (sjr) Define the available solve types for this class
class ClearSDIAParameter(LensQuantityParameter):
    """A clear semi-diameter type parameter."""

    _name = "Clear SDIA"

    def __init__(self, surf, enabled: bool = True):
        """Construct from the underlying editor cell object."""
        super().__init__(surf, surf.TheLDERow.SemiDiameterCell, enabled=enabled)


# TODO (sjr) Define the available solve types for this class
class MechSDIAParameter(LensQuantityParameter):
    """A mechanical semi-diameter type parameter."""

    _name = "Mech SDIA"

    def __init__(self, surf, enabled: bool = True):
        """Construct from the underlying editor cell object."""
        super().__init__(surf, surf.TheLDERow.MechanicalSemiDiameterCell, enabled=enabled)
