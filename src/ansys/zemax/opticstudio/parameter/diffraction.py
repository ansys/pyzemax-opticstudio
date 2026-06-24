"""Diffraction-related parameters."""

import math

from pint.facets.plain import PlainQuantity

from .. import Unit
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ..utilities.units import to_quantity
from .base import IntegerParameter, QuantityParameter
from .solvers.base import CommonParameterSolver


class GratingFrequencyParameter(QuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A grating frequency type parameter."""

    _name = "Grating Frequency"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(Unit("1/um"), *args, **kwargs)


class GratingSpacingAuxParameter(QuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A grating spacing auxiliary type parameter.

    This is effectively the reciprocal of a :class:`.GratingFrequencyParameter`, in which
    the same underlying cell will be used with the inversion operations applied
    automatically in the value property getter / setter.
    """

    _name = "Grating Spacing"
    _linked_name = "Grating Frequency"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(Unit("um"), *args, **kwargs)

    def _default_converter(self, value) -> RealQuantityTy:
        gd = to_quantity(value, self._get_units() ** -1)
        return 1.0 / gd if gd != 0.0 else to_quantity(math.inf, self._get_units())

    def _default_validator(self, name: str, value: ConvertableToRealScalarQuantityTy) -> RealQuantityTy:
        qv = super()._default_validator(name, value)
        return 1.0 / qv if qv != 0.0 else to_quantity(math.inf, self._get_units() ** -1)


class DiffractionOrderParameter(IntegerParameter[CommonParameterSolver[int]]):
    """A diffraction order type parameter."""

    _name = "Diffraction Order"

    _solver_class_type = CommonParameterSolver[int]
