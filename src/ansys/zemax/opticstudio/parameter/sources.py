"""Parameters associated with non-sequential source objects."""

from typing import Literal

from ..utilities.refs import get_owning_opsys
from .base import (
    DimensionlessFloatParameter,
    IntegerParameter,
    LensQuantityParameter,
    QuantityParameter,
)
from .solvers.nsc import NSCCommonParameterSolver


class NumRaysParameter(IntegerParameter[NSCCommonParameterSolver]):
    """A number of rays type parameter."""

    _name = "Num"

    _solver_class_type = NSCCommonParameterSolver

    def __init__(self, rays_type: str, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(vmin=0, *args, **kwargs)
        self._name_suffix = f" {rays_type} rays"


class PowerParameter(QuantityParameter[NSCCommonParameterSolver]):
    """A power type parameter."""

    _name = "Power"

    _solver_class_type = NSCCommonParameterSolver

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__("W", *args, **kwargs)


class WavenumberParameter(IntegerParameter[NSCCommonParameterSolver]):
    """A wave-number type parameter."""

    _name = "Wave Number"

    _solver_class_type = NSCCommonParameterSolver

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(
            vmin=0,
            vmax=lambda: get_owning_opsys(self).system_data.wavelengths.num,
            *args,
            **kwargs,
        )


class SourceDistanceParameter(LensQuantityParameter[NSCCommonParameterSolver]):
    """A parameter representing distance along the local z-axis from source point to object."""

    _name = "Source Distance"

    _solver_class_type = NSCCommonParameterSolver


class CosineExponentParameter(DimensionlessFloatParameter[NSCCommonParameterSolver]):
    """A parameter representing power on cosine term of cosine distribution for a source."""

    _name = "Cn"

    _solver_class_type = NSCCommonParameterSolver


class GaussDistributionParameter(DimensionlessFloatParameter[NSCCommonParameterSolver]):
    """A parameter representing a term in a Gaussian distribution for a source."""

    _name = "Gauss"

    _solver_class_type = NSCCommonParameterSolver

    def __init__(self, axis: Literal["x", "y"], *args, **kwargs):
        """Construct from the underlying cell object."""
        super().__init__(*args, **kwargs)
        self.__axis: Literal["x", "y"] = axis
        self._name_suffix = f" {self.axis}"

    @property
    def axis(self) -> Literal["x", "y"]:
        """The axis, either 'x' or 'y'."""
        return self.__axis


class ConeAngleParameter(QuantityParameter[NSCCommonParameterSolver]):
    """A cone angle type parameter."""

    _name = "Cone angle"

    _solver_class_type = NSCCommonParameterSolver

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__("degrees", *args, **kwargs)
