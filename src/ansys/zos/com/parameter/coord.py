"""Coordinate break parameter classes."""

from .. import Quantity
from ..utilities.units import to_quantity
from .base import LensQuantityParameter, Parameter


# TODO (sjr) Define the available solve types for this class
class DecenterParameter(LensQuantityParameter):
    """A decenter type parameter."""

    def __init__(self, TheCell):
        """Construct from the underlying editor cell object."""
        super().__init__(TheCell)


# TODO (sjr) Define the available solve types for this class
class TiltParameter(Parameter):
    """A tilt angle type parameter."""

    def __init__(self, TheCell):
        """Construct from the underlying editor cell object."""
        super().__init__(TheCell)

    @property
    def value(self) -> Quantity:
        """Get and set the :class:`pint.Quantity` representing the value."""
        return Quantity(float(self.TheCell.DoubleValue), "degrees")

    @value.setter
    def value(self, value: float | Quantity | str):
        self.TheCell.DoubleValue = float(to_quantity(value, "degrees").m)
