"""Cubic spline surface parameter classes."""

from pint.facets.plain import PlainQuantity

from ..enums.parameters import ParameterCategory
from .base import IntegerParameter, LensQuantityParameter
from .solvers.base import CommonParameterSolver


class CubicSplineSagParameter(LensQuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A sag sample parameter on a cubic spline surface."""

    _name = "Sag @"

    _category = ParameterCategory.SurfaceProfile

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, eighth: int, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(*args, **kwargs)
        self.__eighth = int(eighth)
        self._name_suffix = f" {self.eighth}/8 SDIA"

    @property
    def eighth(self) -> int:
        """Index of the sag sample, measured in eighths of the clear semi-diameter."""
        return self.__eighth


class NumSplineStepsParameter(IntegerParameter):
    """A parameter for the number of spline steps."""

    _name = "Number of Steps"

    _category = ParameterCategory.SurfaceProfile

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(vmin=4, vmax=240, *args, **kwargs)


class SplineStepSizeParameter(LensQuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A step size parameter on a spline surface."""

    _name = "Step Size"

    _category = ParameterCategory.SurfaceProfile

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]


class ExtendedCubicSplineSagParameter(LensQuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A sag sample parameter on an extended cubic spline surface."""

    _name = "Sag"

    _category = ParameterCategory.SurfaceProfile

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, step_number: int, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(*args, **kwargs)
        self.__step_number = int(step_number)
        self._name_suffix = f" ({self.step_number})"

    @property
    def step_number(self) -> int:
        """1-based sag sample index."""
        return self.__step_number
