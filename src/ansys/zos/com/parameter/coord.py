"""Coordinate break parameter classes."""

from .. import Quantity
from ..utilities.units import to_quantity
from .base import LensQuantityParameter, NumericParameter


# TODO (sjr) Define the available solve types for this class
class DecenterParameter(LensQuantityParameter):
    """A decenter type parameter."""

    def __init__(self, surf, TheCell, enabled: bool = True):
        """Construct from the underlying editor cell object."""
        super().__init__(surf, TheCell, enabled=enabled)


# TODO (sjr) Define the available solve types for this class
class TiltParameter(NumericParameter):
    """A tilt angle type parameter."""

    def __init__(self, surf, TheCell, enabled: bool = True):
        """Construct from the underlying editor cell object."""
        super().__init__(surf, TheCell, enabled=enabled)

    @property
    def value(self) -> Quantity:
        """Get and set the :class:`pint.Quantity` representing the value."""
        return Quantity(float(self.TheCell.DoubleValue), "degrees")

    @value.setter
    def value(self, value: float | Quantity | str):
        self.TheCell.DoubleValue = float(to_quantity(value, "degrees").m)
