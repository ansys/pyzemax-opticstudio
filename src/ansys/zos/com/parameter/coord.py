"""Coordinate break parameter classes."""

from typing import Literal

from .. import Quantity
from ..utilities.units import to_quantity
from .base import LensQuantityParameter, NumericParameter


# TODO (sjr) Define the available solve types for this class
class DecenterParameter(LensQuantityParameter):
    """A decenter type parameter."""

    _name = "Dec"

    def __init__(self, surf, TheCell, direction: Literal["x", "y"], enabled: bool = True):
        """Construct from the underlying editor cell object."""
        super().__init__(surf, TheCell, enabled=enabled)
        self.__direction = direction
        self._name_suffix = f"-{self.direction}"

    @property
    def direction(self) -> Literal["x", "y"]:
        """The direction, either 'x' or 'y', of the decenter."""
        return self.__direction


class PositionParameter(LensQuantityParameter):
    """A coordinate position type parameter."""

    _name = ""

    def __init__(self, owner, TheCell, axis: Literal["x", "y", "z"], enabled: bool = True):
        """Construct from the underlying editor cell object."""
        super().__init__(owner, TheCell, enabled=enabled)
        self.__axis = axis
        self._name_suffix = f"{self.axis}"

    @property
    def axis(self) -> Literal["x", "y", "z"]:
        """The axis, either 'x','y' or 'z'."""
        return self.__axis


# TODO (sjr) Define the available solve types for this class
class TiltParameter(NumericParameter):
    """A tilt angle type parameter."""

    _name = "Tilt"

    def __init__(self, surf, TheCell, direction: Literal["x", "y", "z"], enabled: bool = True):
        """Construct from the underlying editor cell object."""
        super().__init__(surf, TheCell, enabled=enabled)
        self.__direction = direction
        self._name_suffix = f"-{self.direction}"

    @property
    def direction(self) -> Literal["x", "y", "z"]:
        """The axis about which the tilt applies, one of 'x', 'y', or 'z'."""
        return self.__direction

    @property
    def value(self) -> Quantity:
        """Get and set the :class:`pint.Quantity` representing the value."""
        return Quantity(float(self.TheCell.DoubleValue), "degrees")

    @value.setter
    def value(self, value: float | Quantity | str):
        self.TheCell.DoubleValue = float(to_quantity(value, "degrees").m)
