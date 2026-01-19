"""Semi-diameter type parameter classes."""

from typing import Literal

from .base import LensQuantityParameter


# TODO (sjr) Define the available solve types for this class
class ChipZoneParameter(LensQuantityParameter):
    """A chip zone type parameter."""

    _name = "Chip Zone"


class TransverseLengthParameter(LensQuantityParameter):
    """Base class for half-width, semi-diameter, and aperture type parameters."""

    _default_cmap = "Oranges"

    def __init__(self, axis: Literal["x", "y"] | None = None, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(*args, **kwargs)
        self.__axis: Literal["x", "y"] | None = axis
        if self.axis is not None:
            self._name_suffix = f" {self.axis}"

    @property
    def axis(self) -> Literal["x", "y"] | None:
        """The axis, either 'x' or 'y', or ``None``."""
        return self.__axis


class MinApertureParameter(TransverseLengthParameter):
    """A minimum aperture type parameter."""

    _name = "Min. Aperture"


class MaxApertureParameter(TransverseLengthParameter):
    """A maximum aperture type parameter."""

    _name = "Max. Aperture"


# TODO (sjr) Define the available solve types for this class
class ClearSDIAParameter(TransverseLengthParameter):
    """A clear semi-diameter type parameter."""

    _name = "Clear SDIA"


# TODO (sjr) Define the available solve types for this class
class MechSDIAParameter(TransverseLengthParameter):
    """A mechanical semi-diameter type parameter."""

    _name = "Mech SDIA"


class HalfWidthParameter(TransverseLengthParameter):
    """A half-width type parameter."""

    _name = "Half Width"


class ZHalfWidthParameter(LensQuantityParameter):
    """A Z half-width type parameter."""

    _name = "Half Width"

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(*args, **kwargs)
        self._name_suffix = f" {self.axis}"

    @property
    def axis(self) -> Literal["z"]:
        """The z-axis."""
        return "z"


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
