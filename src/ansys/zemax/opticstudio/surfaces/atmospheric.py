# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
#
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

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
    """Observed zenith angle of the source."""
    height: RealQuantityTy = Quantity(0.0, "m")
    """Height of the observer above the Earth's surface."""
    temperature: RealQuantityTy = Quantity(293.0, "K")
    """Temperature of the atmosphere at the observer's location."""
    pressure: RealQuantityTy = Quantity(1013.0, "millibar")
    """Pressure of the atmosphere at the observer's location."""
    humidity: RealQuantityTy = Quantity(0.5)
    """Relative humidity of the atmosphere at the observer's location."""
    latitude: RealQuantityTy = Quantity(0.0, "degrees")
    """Latitude of the observer's location."""
    is_absolute: bool = False
    """Indicates whether the atmospheric parameters are absolute values."""

    _surf_type = SurfaceType.Atmospheric

    _exclude_from_auto_str = ("chip_zone", "coating", "conic", "curv", "material", "mech_sdia", "radius", "tce")

    def __init__(
        self,
        *,
        zenith: ConvertableToRealScalarQuantityTy = 0.0,
        height: ConvertableToRealScalarQuantityTy = 0.0,
        temperature: ConvertableToRealScalarQuantityTy = 293.0,
        pressure: ConvertableToRealScalarQuantityTy = 1013.0,
        humidity: RealValueOrQuantityTy = 0.5,
        latitude: ConvertableToRealScalarQuantityTy = 0.0,
        is_absolute: bool = False,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the atmospheric surface data.

        Parameters
        ----------
        zenith : :class:`pint.Quantity` | float | int | str
            Observed zenith angle.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0.0.

        height : :class:`pint.Quantity` | float | int | str
            Observer height above sea level.

            If a value is specified without units, it is assumed to be in meters.

            Default: 0.0.

        temperature : :class:`pint.Quantity` | float | int | str
            Ambient observer temperature.

            If a value is specified without units, it is assumed to be in Kelvin.

            Default: 293.0.

        pressure : :class:`pint.Quantity` | float | int | str
            Atmospheric pressure at the observer.

            If a value is specified without units, it is assumed to be in millibar.

            Default: 1013.0.

        humidity : float | :class:`pint.Quantity`
            Relative humidity of the atmosphere at the observer's location.

            Default: 0.5.

        latitude : :class:`pint.Quantity` | float | int | str
            Latitude of the observer's location.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0.0.

        is_absolute : bool
            Indicates whether the atmospheric parameters are absolute values.

            Default: False.

        thickness : :class:`pint.Quantity` | float | int | str
            Thickness of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        clear_sdia : :class:`pint.Quantity` | float | int | str
            Clear semi-diameter of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.
        """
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
