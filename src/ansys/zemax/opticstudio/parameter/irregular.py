"""Irregular surface parameter classes."""

from pint.facets.plain import PlainQuantity

from .. import Unit
from .base import LensQuantityParameter, QuantityParameter
from .solvers.base import CommonParameterSolver


class IrregularSphericalParameter(LensQuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """Spherical aberration coefficient parameter for an Irregular surface."""

    _name = "Zs"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]


class IrregularAstigmatismParameter(LensQuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """Astigmatism coefficient parameter for an Irregular surface."""

    _name = "Za"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]


class IrregularComaParameter(LensQuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """Coma coefficient parameter for an Irregular surface."""

    _name = "Zc"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]


class IrregularAngleParameter(QuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """Orientation angle parameter for an Irregular surface."""

    _name = "Angle"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(Unit("degrees"), *args, **kwargs)
