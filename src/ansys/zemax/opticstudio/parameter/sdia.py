"""Semi-diameter type parameter classes."""

from typing import Literal

from .base import LensQuantityParameter


# TODO (sjr) Define the available solve types for this class
class ChipZoneParameter(LensQuantityParameter):
    """A chip zone type parameter."""

    _name = "Chip Zone"


class SDIAParameter(LensQuantityParameter):
    """A semi-diameter type parameter."""

    _name = "SDIA"

    def __init__(self, axis: Literal["x", "y"] | None = None, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(*args, **kwargs)
        self.__axis = axis
        if self.axis is not None:
            self._name_suffix = f" {self.axis}"

    @property
    def axis(self) -> Literal["x", "y"] | None:
        """The axis, either 'x' or 'y', or ``None``."""
        return self.__axis


# TODO (sjr) Define the available solve types for this class
class ClearSDIAParameter(SDIAParameter):
    """A clear semi-diameter type parameter."""

    _name = "Clear SDIA"


# TODO (sjr) Define the available solve types for this class
class MechSDIAParameter(SDIAParameter):
    """A mechanical semi-diameter type parameter."""

    _name = "Mech SDIA"


class HalfWidthParameter(LensQuantityParameter):
    """A half-width type parameter."""

    _name = "Half Width"

    def __init__(self, axis: Literal["x", "y"] | None = None, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(*args, **kwargs)
        self.__axis = axis
        if self.axis is not None:
            self._name_suffix = f" {self.axis}"

    @property
    def axis(self) -> Literal["x", "y"] | None:
        """The axis, either 'x' or 'y', or ``None``."""
        return self.__axis


class ClearHalfWidthParameter(HalfWidthParameter):
    """A clear half-width type parameter."""

    _name = "Clear Half Width"


class MechHalfWidthParameter(HalfWidthParameter):
    """A mechanical half-width type parameter."""

    _name = "Mech Half Width"


class MinHalfWidthParameter(HalfWidthParameter):
    """A half-width type parameter."""

    _name = "Min. Half Width"


class MaxHalfWidthParameter(HalfWidthParameter):
    """A half-width type parameter."""

    _name = "Max. Half Width"
