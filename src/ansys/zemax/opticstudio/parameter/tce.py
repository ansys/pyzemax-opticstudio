"""Thermal coefficient of expansion parameter classes."""

from .. import Unit
from ..enums.parameters import ParameterCategory
from .base import QuantityParameter
from .solvers.tce import TCEParameterSolver


class TCEParameter(QuantityParameter[TCEParameterSolver]):
    """A thermal coefficient of expansion parameter type."""

    _name = "TCE"

    _category = ParameterCategory.Thermal

    _solver_class_type = TCEParameterSolver

    def __init__(self, *args, **kwargs):
        """Initialize a TCEParameter instance."""
        super().__init__(Unit("1/MK"), *args, **kwargs)
