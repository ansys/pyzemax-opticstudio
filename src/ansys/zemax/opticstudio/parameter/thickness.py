"""Surface thickness parameter classes."""

from ..enums.parameters import ParameterCategory
from .base import LensQuantityParameter
from .solvers.thickness import ThicknessParameterSolver


class ThicknessParameter(LensQuantityParameter[ThicknessParameterSolver]):
    """A surface thickness type parameter."""

    _name = "Thickness"

    _category = ParameterCategory.Thickness

    _solver_class_type = ThicknessParameterSolver


class FocalLengthParameter(LensQuantityParameter):
    """A focal length type parameter."""

    _name = "Focal Length"
