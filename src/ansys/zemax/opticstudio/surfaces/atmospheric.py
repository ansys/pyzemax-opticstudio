# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
#
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

"""Atmospheric surface type and associated logic."""

from dataclasses import dataclass
from typing import cast

from .. import Quantity
from ..enums import SurfaceType
from ..parameter.atmospheric import (
    AtmosphericHeightParameter,
    AtmosphericHumidityParameter,
    AtmosphericLatitudeParameter,
    AtmosphericPressureParameter,
    AtmosphericTemperatureParameter,
    ZenithParameter,
)
from ..parameter.base import _ParameterInfo
from ..utilities._type_aliases import (
    ConvertableToRealScalarQuantityTy,
    RealFlexTy,
    RealQuantityMaybeArrayTy,
    RealQuantityTy,
    RealValueOrQuantityTy,
)
from ..utilities.units import dimensionless_quantity, lens_quantity, to_quantity
from .surface import Surface, SurfaceData


@dataclass(init=False, frozen=True)
class AtmosphericData(SurfaceData):
    """Data associated with an atmospheric surface."""

    zenith: RealQuantityTy = Quantity(0.0, "degrees")
    height: RealQuantityTy = Quantity(0.0, "m")
    temperature: RealQuantityTy = Quantity(293.0, "K")
    pressure: RealQuantityTy = Quantity(1013.0, "millibar")
    humidity: RealQuantityTy = Quantity(0.5)
    latitude: RealQuantityTy = Quantity(0.0, "degrees")
    is_absolute: bool = False

    _surf_type = SurfaceType.Atmospheric

    _exclude_from_auto_str = ("chip_zone", "coating", "conic", "curv", "material", "mech_sdia", "radius", "tce")

    def __init__(
        self,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        zenith: ConvertableToRealScalarQuantityTy = 0.0,
        height: ConvertableToRealScalarQuantityTy = 0.0,
        temperature: ConvertableToRealScalarQuantityTy = 293.0,
        pressure: ConvertableToRealScalarQuantityTy = 1013.0,
        humidity: RealValueOrQuantityTy = 0.5,
        latitude: ConvertableToRealScalarQuantityTy = 0.0,
        is_absolute: bool = False,
    ):
        """Construct the atmospheric surface data."""
        super().__init__(thickness=thickness, clear_sdia=clear_sdia)
        object.__setattr__(self, "zenith", to_quantity(zenith, "degrees"))
        object.__setattr__(self, "height", to_quantity(height, "m"))
        object.__setattr__(self, "temperature", to_quantity(temperature, "K"))
        object.__setattr__(self, "pressure", to_quantity(pressure, "millibar"))
        object.__setattr__(self, "humidity", dimensionless_quantity(humidity))
        object.__setattr__(self, "latitude", to_quantity(latitude, "degrees"))
        object.__setattr__(self, "is_absolute", bool(is_absolute))


class AtmosphericSurface(Surface[AtmosphericData]):
    """A sequential atmospheric surface type."""

    data_class_type = AtmosphericData

    _api_data_name = "ISurfaceAtmospheric"

    _param_metadata = {
        **Surface._param_metadata,
        "zenith": _ParameterInfo(ZenithParameter, "TheData.ZenithCell"),
        "height": _ParameterInfo(AtmosphericHeightParameter, "TheData.HeightCell"),
        "temperature": _ParameterInfo(AtmosphericTemperatureParameter, "TheData.TemperatureCell"),
        "pressure": _ParameterInfo(AtmosphericPressureParameter, "TheData.PressureCell"),
        "humidity": _ParameterInfo(AtmosphericHumidityParameter, "TheData.HumidityCell"),
        "latitude": _ParameterInfo(AtmosphericLatitudeParameter, "TheData.LatitudeCell"),
    }

    @property
    def zenith(self) -> ZenithParameter:
        """Observed zenith angle."""
        return self._zenith

    @zenith.setter
    def zenith(self, value: ConvertableToRealScalarQuantityTy):
        self._zenith.value = value

    @property
    def height(self) -> AtmosphericHeightParameter:
        """Observer height above sea level."""
        return self._height

    @height.setter
    def height(self, value: ConvertableToRealScalarQuantityTy):
        self._height.value = value

    @property
    def temperature(self) -> AtmosphericTemperatureParameter:
        """Ambient observer temperature."""
        return self._temperature

    @temperature.setter
    def temperature(self, value: ConvertableToRealScalarQuantityTy):
        self._temperature.value = value

    @property
    def pressure(self) -> AtmosphericPressureParameter:
        """Atmospheric pressure at the observer."""
        return self._pressure

    @pressure.setter
    def pressure(self, value: ConvertableToRealScalarQuantityTy):
        self._pressure.value = value

    @property
    def humidity(self) -> AtmosphericHumidityParameter:
        """Relative humidity at the observer."""
        return self._humidity

    @humidity.setter
    def humidity(self, value: RealValueOrQuantityTy):
        self._humidity.value = value

    @property
    def latitude(self) -> AtmosphericLatitudeParameter:
        """Observer latitude."""
        return self._latitude

    @latitude.setter
    def latitude(self, value: ConvertableToRealScalarQuantityTy):
        self._latitude.value = value

    @property
    def is_absolute(self) -> bool:
        """Whether the atmospheric refraction remains absolute instead of referenced to the primary wavelength."""
        return bool(self.TheData.IsAbsolute)

    @is_absolute.setter
    def is_absolute(self, value: bool):
        self.TheData.IsAbsolute = bool(value)

    def sag(self, x: RealFlexTy | str, y: RealFlexTy | str) -> RealQuantityMaybeArrayTy:
        """Sag of the atmospheric surface, which is geometrically flat."""
        opsys = self.opsys
        x = lens_quantity(x, opsys=opsys).m
        y = lens_quantity(y, opsys=opsys).m
        return cast(RealQuantityMaybeArrayTy, lens_quantity(0.0 * (x + y), opsys=opsys))
