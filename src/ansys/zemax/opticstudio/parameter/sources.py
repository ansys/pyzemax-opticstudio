"""Parameters associated with non-sequential source objects."""

import numbers
from typing import Literal

from .. import Quantity
from ..utilities.refs import get_owning_opsys
from ..utilities.units import to_quantity
from .base import DimensionlessFloatParameter, LensQuantityParameter, NumericParameter


class NumRaysParameter(NumericParameter):
    """A number of rays type parameter."""

    _name = "Num"

    def __init__(self, owner, TheCell, rays_type: str, enabled: bool = True):
        """Construct from the underlying editor cell object."""
        super().__init__(owner, TheCell, enabled=enabled)
        self._name_suffix = f" {rays_type} rays"

    def __int__(self):
        """Convert the parameter value directly to an integer."""
        return self.value

    @property
    def value(self) -> int:
        """Get and set the number of rays value."""
        return int(self.TheCell.IntegerValue)

    @value.setter
    def value(self, value: int):
        if not isinstance(value, numbers.Integral) or value < 0:
            raise ValueError("Number of rays value must be a non-negative integer.")

        self.TheCell.IntegerValue = int(value)


class PowerParameter(NumericParameter):
    """A power type parameter."""

    _name = "Power"

    @property
    def value(self) -> Quantity:
        """Get and set the :class:`pint.Quantity` representing the value."""
        return Quantity(float(self.TheCell.DoubleValue), "W")

    @value.setter
    def value(self, value: Quantity | float | str):
        self.TheCell.DoubleValue = float(to_quantity(value, "W").m)


class WavenumberParameter(NumericParameter):
    """A wave-number type parameter."""

    _name = "Wave Number"

    def __int__(self):
        """Convert the parameter value directly to an integer."""
        return self.value

    @property
    def value(self) -> int:
        """Get and set the wave number value."""
        return int(self.TheCell.IntegerValue)

    @value.setter
    def value(self, value: int):
        num_waves = get_owning_opsys(self).system_data.wavelengths.num
        if not isinstance(value, numbers.Integral) or value < 0 or value > num_waves:
            raise ValueError(
                f"Wave-number value must be zero, or in wavelength number range [1, {num_waves}]."
            )

        self.TheCell.IntegerValue = int(value)


class SourceDistanceParameter(LensQuantityParameter):
    """A parameter representing distance along the local z-axis from source point to object."""

    _name = "Source Distance"


class CosineExponentParameter(DimensionlessFloatParameter):
    """A parameter representing power on cosine term of cosine distribution for a source."""

    _name = "Cn"


class GaussDistributionParameter(DimensionlessFloatParameter):
    """A parameter representing a term in a Gaussian distribution for a source."""

    _name = "Gauss"

    def __init__(self, owner, TheCell, axis: Literal["x", "y"], enabled: bool = True):
        """Construct from the underlying cell object."""
        super().__init__(owner, TheCell, enabled)
        self.__axis = axis
        self._name_suffix = f" {self.axis}"

    @property
    def axis(self) -> Literal["x", "y"]:
        """The axis, either 'x' or 'y'."""
        return self.__axis


class ConeAngleParameter(NumericParameter):
    """A cone angle type parameter."""

    _name = "Cone angle"

    @property
    def value(self) -> Quantity:
        """Get and set the :class:`pint.Quantity` representing the value."""
        return Quantity(float(self.TheCell.DoubleValue), "degrees")

    @value.setter
    def value(self, value: Quantity | float | str):
        self.TheCell.DoubleValue = float(to_quantity(value, "degrees").m)
