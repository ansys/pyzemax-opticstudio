"""Thermal coefficient of expansion parameter classes."""

from pint.facets.plain import PlainQuantity

from .. import Unit
from .base import QuantityParameter
from .solvers.base import CommonParameterSolver


class TCEParameter(QuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A thermal coefficient of expansion parameter type."""

    _name = "TCE"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, *args, **kwargs):
        """Initialize a TCEParameter instance."""
        super().__init__(Unit("1/MK"), *args, **kwargs)
