"""Diffraction-related parameters."""

import math

from .. import Unit
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ..utilities.units import to_quantity
from .base import IntegerParameter, QuantityParameter


class GratingFrequencyParameter(QuantityParameter):
    """A grating frequency type parameter."""

    _name = "Grating Frequency"

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(Unit("1/um"), *args, **kwargs)


class GratingSpacingAuxParameter(QuantityParameter):
    """A grating spacing auxiliary type parameter.

    This is effectively the reciprocal of a :class:`.GratingFrequencyParameter`, in which
    the same underlying cell will be used with the inversion operations applied
    automatically in the value property getter / setter.
    """

    _name = "Grating Spacing"
    _linked_name = "Grating Frequency"

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(Unit("um"), *args, **kwargs)

    def _default_converter(self, value) -> RealQuantityTy:
        gd = to_quantity(value, self._get_units() ** -1)
        return 1.0 / gd if gd != 0.0 else to_quantity(math.inf, self._get_units())

    def _default_validator(self, name: str, value: ConvertableToRealScalarQuantityTy) -> RealQuantityTy:
        qv = super()._default_validator(name, value)
        return 1.0 / qv if qv != 0.0 else to_quantity(math.inf, self._get_units() ** -1)


class DiffractionOrderParameter(IntegerParameter):
    """A diffraction order type parameter."""

    _name = "Diffraction Order"
