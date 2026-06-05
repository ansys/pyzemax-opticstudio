"""Polarization-related parameter classes."""

from typing import Literal

from .base import DimensionlessFloatParameter


class JonesMatrixCoefficientParameter(DimensionlessFloatParameter):
    """A scalar coefficient of a Jones matrix surface."""

    _name = "Jones Matrix"

    def __init__(self, element: Literal["A", "B", "C", "D"], part: Literal["Real", "Imag"], *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(*args, **kwargs)
        self._name_suffix = f" {element} {part}"


class MuellerMatrixElementParameter(DimensionlessFloatParameter):
    """A scalar element of a Mueller matrix surface."""

    _name = "Mueller Matrix"

    def __init__(self, row: Literal[0, 1, 2, 3], col: Literal[0, 1, 2, 3], *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(*args, **kwargs)
        self._name_suffix = f" M{row}{col}"


class ABCDMatrixElementParameter(DimensionlessFloatParameter):
    """A scalar element of an ABCD surface matrix."""

    _name = "ABCD Matrix"

    def __init__(self, axis: Literal["X", "Y"], element: Literal["A", "B", "C", "D"], *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(*args, **kwargs)
        self._name_suffix = f" {axis} {element}"
