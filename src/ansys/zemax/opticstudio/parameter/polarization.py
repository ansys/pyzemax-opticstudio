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
