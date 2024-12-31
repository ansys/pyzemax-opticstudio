"""Semi-diameter type parameter classes."""

from typing import Literal

from .base import LensQuantityParameter


# TODO (sjr) Define the available solve types for this class
class ChipZoneParameter(LensQuantityParameter):
    """A chip zone type parameter."""

    _name = "Chip Zone"


# TODO (sjr) Define the available solve types for this class
class ClearSDIAParameter(LensQuantityParameter):
    """A clear semi-diameter type parameter."""

    _name = "Clear SDIA"


# TODO (sjr) Define the available solve types for this class
class MechSDIAParameter(LensQuantityParameter):
    """A mechanical semi-diameter type parameter."""

    _name = "Mech SDIA"


class HalfWidthParameter(LensQuantityParameter):
    """A half-width type parameter."""

    _name = "Half Width"

    def __init__(self, axis: Literal["x", "y"], *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(*args, **kwargs)
        self.__axis = axis
        self._name_suffix = f" {self.axis}"

    @property
    def axis(self) -> Literal["x", "y"]:
        """The axis, either 'x' or 'y'."""
        return self.__axis


class MinHalfWidthParameter(HalfWidthParameter):
    """A half-width type parameter."""

    _name = "Min. Half Width"
