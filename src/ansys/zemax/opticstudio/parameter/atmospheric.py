"""Atmospheric surface parameter classes."""

from pint.facets.plain import PlainQuantity

from .. import Unit
from ..enums.parameters import ParameterCategory
from .base import DimensionlessFloatParameter, QuantityParameter
from .solvers.base import CommonParameterSolver


class ZenithParameter(QuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A zenith angle parameter."""

    _name = "Zenith"

    _category = ParameterCategory.TiltAngle

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(Unit("degrees"), *args, **kwargs)


class AtmosphericHeightParameter(QuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """An observer height parameter."""

    _name = "Height"

    _category = ParameterCategory.Position

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(Unit("m"), *args, **kwargs)


class AtmosphericTemperatureParameter(QuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """An ambient temperature parameter."""

    _name = "Temperature"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(Unit("K"), *args, **kwargs)


class AtmosphericPressureParameter(QuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """An atmospheric pressure parameter."""

    _name = "Pressure"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(Unit("millibar"), *args, **kwargs)


class AtmosphericHumidityParameter(DimensionlessFloatParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A relative humidity parameter."""

    _name = "Humidity"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]


class AtmosphericLatitudeParameter(QuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """An observer latitude parameter."""

    _name = "Latitude"

    _category = ParameterCategory.TiltAngle

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(Unit("degrees"), *args, **kwargs)
