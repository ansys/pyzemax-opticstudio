"""Coordinate break parameter classes."""

from typing import Literal

from .. import Unit
from .base import LensQuantityParameter, QuantityParameter


# TODO (sjr) Define the available solve types for this class
class DecenterParameter(LensQuantityParameter):
    """A decenter type parameter."""

    _name = "Dec"

    _default_cmap = "coolwarm"

    def __init__(self, axis: Literal["x", "y"], *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(*args, **kwargs)
        self.__axis: Literal["x", "y"] = axis
        self._name_suffix = f"-{self.axis}"

    @property
    def axis(self) -> Literal["x", "y"]:
        """The direction, either 'x' or 'y', of the decenter."""
        return self.__axis


class PositionParameter(LensQuantityParameter):
    """A coordinate position type parameter."""

    _name = ""

    def __init__(self, axis: Literal["x", "y", "z"], number: int | None = None, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(*args, **kwargs)
        self.__axis: Literal["x", "y", "z"] = axis
        self.__number: int | None = number
        self._name_suffix = f"{self.axis}"
        if self.number is not None:
            self._name_suffix += f"{self.number}"

    @property
    def axis(self) -> Literal["x", "y", "z"]:
        """The axis, either 'x','y' or 'z'."""
        return self.__axis

    @property
    def number(self) -> int | None:
        """The number of the position parameter, if applicable."""
        return self.__number


# TODO (sjr) Define the available solve types for this class
class TiltParameter(QuantityParameter):
    """A tilt angle type parameter."""

    _name = "Tilt"

    _default_cmap = "coolwarm"

    def __init__(self, axis: Literal["x", "y", "z"], *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(Unit("degrees"), *args, **kwargs)
        self.__axis: Literal["x", "y", "z"] = axis
        self._name_suffix = f"-{self.axis}"

    @property
    def axis(self) -> Literal["x", "y", "z"]:
        """The axis about which the tilt applies, one of 'x', 'y', or 'z'."""
        return self.__axis


class TransverseAngleParameter(QuantityParameter):
    """A transverse angle type parameter."""

    _name = "Angle"

    def __init__(self, axis: Literal["x", "y"], *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(Unit("degrees"), *args, **kwargs)
        self.__axis: Literal["x", "y"] = axis
        self._name_suffix = f" {self.axis}"

    @property
    def axis(self) -> Literal["x", "y"]:
        """The axis, either 'x' or 'y'."""
        return self.__axis


class MinTransverseAngleParameter(TransverseAngleParameter):
    """A minimum transverse angle type parameter."""

    _name = "Min. Angle"


class MaxTransverseAngleParameter(TransverseAngleParameter):
    """A maximum transverse angle type parameter."""

    _name = "Max. Angle"
