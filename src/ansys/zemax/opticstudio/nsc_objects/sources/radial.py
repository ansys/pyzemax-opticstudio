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

"""Radial source type and associated logic."""

from dataclasses import dataclass
from typing import Any

import numpy as np

from ... import Quantity
from ...enums import NscObjectType
from ...parameter.base import _ParameterInfo
from ...parameter.sdia import HalfWidthParameter
from ...parameter.sources import (
    SourceRadialAngleParameter,
    SourceRadialIntensityParameter,
    SourceRadialNumPointsParameter,
)
from ...utilities._type_aliases import (
    ConvertableToRealScalarQuantityTy,
    RealArrayQuantityTy,
    RealArrayTy,
    RealQuantityTy,
)
from ...utilities.units import dimensionless_quantity, lens_quantity, to_quantity
from .base import SourceObject, SourceObjectData

_TY_SOURCE_RADIAL_INTENSITIES = RealArrayTy | RealArrayQuantityTy | dict[int, ConvertableToRealScalarQuantityTy]


def _validate_number_of_points(value: int) -> int:
    value = int(value)
    if value < 5 or value > 181:
        raise ValueError("Number of source radial points must be between 5 and 181, inclusive.")
    return value


def _parse_intensities(
    intensities: _TY_SOURCE_RADIAL_INTENSITIES,
    number_of_points: int,
    miss_key_fill_value: float = 0.0,
) -> RealArrayQuantityTy:
    number_of_points = _validate_number_of_points(number_of_points)
    arr = np.zeros(number_of_points, dtype=np.float64)

    if isinstance(intensities, dict):
        arr.fill(miss_key_fill_value)
        for index, value in intensities.items():
            if index < 1 or index > number_of_points:
                raise ValueError(f"Source radial intensity index must be between 1 and {number_of_points}.")
            arr[index - 1] = float(dimensionless_quantity(value).m)
        return Quantity(arr, "")

    qv = dimensionless_quantity(intensities)
    values = np.atleast_1d(qv.m).astype(np.float64)
    if values.size > number_of_points:
        raise ValueError(f"Expected at most {number_of_points} source radial intensity values.")
    arr[: values.size] = values
    return Quantity(arr, "")


def _get_intensity_count(intensities: _TY_SOURCE_RADIAL_INTENSITIES) -> int:
    if isinstance(intensities, dict):
        return max(intensities.keys(), default=0)
    return int(np.atleast_1d(dimensionless_quantity(intensities).m).size)


def _format_intensities(intensities: RealArrayQuantityTy) -> str:
    if intensities.m.size == 0 or np.all(intensities.m == 0):
        return "All intensities are zero."
    return ", ".join(f"i{index + 1} = {value:g}" for index, value in enumerate(intensities.m) if value != 0)


@dataclass(init=False, frozen=True)
class SourceRadialObjectData(SourceObjectData):
    """Data associated with a non-sequential source radial object."""

    x_half_width: RealQuantityTy = Quantity(0.0, "mm")
    """Half width of the source in the x direction."""
    y_half_width: RealQuantityTy = Quantity(0.0, "mm")
    """Half width of the source in the y direction."""
    min_angle: RealQuantityTy = Quantity(0.0, "degrees")
    """Minimum angle of the source radial distribution."""
    max_angle: RealQuantityTy = Quantity(90.0, "degrees")
    """Maximum angle of the source radial distribution."""
    number_of_points: int = 5
    """Number of points in the source radial distribution."""
    intensities: RealArrayQuantityTy = Quantity(np.zeros(5), "")
    """Relative intensities of the source radial distribution."""

    _obj_type = NscObjectType.SourceRadial

    _name_formatter = {
        **SourceObjectData._name_formatter,
        "min_angle": "Minimum Angle",
        "max_angle": "Maximum Angle",
        "number_of_points": "Number of Points",
    }

    _value_formatter = {
        **SourceObjectData._value_formatter,
        "intensities": _format_intensities,
    }

    _split_field_table_columns = {
        **SourceObjectData._split_field_table_columns,
        "intensities": lambda v: tuple((f"i{index + 1}", f"I{index + 1}") for index in range(v.m.size)),
    }

    def __init__(
        self,
        *,
        num_analysis_rays: int = 1000,
        num_layout_rays: int = 11,
        power: ConvertableToRealScalarQuantityTy = 1.0,
        wave_number: int = 0,
        x_half_width: ConvertableToRealScalarQuantityTy = 1.0,
        y_half_width: ConvertableToRealScalarQuantityTy = 1.0,
        min_angle: ConvertableToRealScalarQuantityTy = 0.0,
        max_angle: ConvertableToRealScalarQuantityTy = 90.0,
        number_of_points: int = 5,
        intensities: _TY_SOURCE_RADIAL_INTENSITIES | None = None,
        x: ConvertableToRealScalarQuantityTy = 0.0,
        y: ConvertableToRealScalarQuantityTy = 0.0,
        z: ConvertableToRealScalarQuantityTy = 0.0,
        tx: ConvertableToRealScalarQuantityTy = 0.0,
        ty: ConvertableToRealScalarQuantityTy = 0.0,
        tz: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the source radial data.

        Parameters
        ----------
        num_analysis_rays : int
            Number of analysis rays for the source.

            Default: 1000.

        num_layout_rays : int
            Number of layout rays for the source.

            Default: 11.

        power : :class:`pint.Quantity` | float | int | str
            Optical power of the source.

            If a value is specified without units, it is assumed to be in watts.

            Default: 1.0.

        wave_number : int
            Wavelength number of the source.

            This corresponds to the number (1-based indexing) of the system wavelength. A value of 0
            indicates randomized wavelength selection for each ray.

            Default: 0.

        x_half_width : :class:`pint.Quantity` | float | int | str
            Half-width of the source in the x direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 1.0.

        y_half_width : :class:`pint.Quantity` | float | int | str
            Half-width of the source in the y direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 1.0.

        min_angle : :class:`pint.Quantity` | float | int | str
            Minimum angle of the radial source.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0.0.

        max_angle : :class:`pint.Quantity` | float | int | str
            Maximum angle of the radial source.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 90.0.

        number_of_points : int
            Number of points in the radial source.

            Default: 5.

        intensities : :class:`numpy.ndarray` | dict[int, float] | None
            Relative intensities for each point in the radial source.

            Default: None.

        x : :class:`pint.Quantity` | float | int | str
            Local x coordinate of the object vertex.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        y : :class:`pint.Quantity` | float | int | str
            Local y coordinate of the object vertex.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        z : :class:`pint.Quantity` | float | int | str
            Local z coordinate of the object vertex.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        tx : :class:`pint.Quantity` | float | int | str
            Tilt angle about the local x axis.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0.0.

        ty : :class:`pint.Quantity` | float | int | str
            Tilt angle about the local y axis.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0.0.

        tz : :class:`pint.Quantity` | float | int | str
            Tilt angle about the local z axis.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0.0.
        """
        super().__init__(
            x=x,
            y=y,
            z=z,
            tx=tx,
            ty=ty,
            tz=tz,
            num_analysis_rays=num_analysis_rays,
            num_layout_rays=num_layout_rays,
            power=power,
            wave_number=wave_number,
        )

        number_of_points = _validate_number_of_points(number_of_points)
        if intensities is None:
            intensities = np.zeros(number_of_points)

        object.__setattr__(self, "x_half_width", lens_quantity(x_half_width))
        object.__setattr__(self, "y_half_width", lens_quantity(y_half_width))
        object.__setattr__(self, "min_angle", to_quantity(min_angle, "degrees"))
        object.__setattr__(self, "max_angle", to_quantity(max_angle, "degrees"))
        object.__setattr__(self, "number_of_points", number_of_points)
        object.__setattr__(self, "intensities", _parse_intensities(intensities, number_of_points))


class SourceRadialObject(SourceObject[SourceRadialObjectData]):
    """A source radial non-sequential object type."""

    data_class_type = SourceRadialObjectData
    _api_data_name = "IObjectSourceRadial"

    _param_metadata = {
        **SourceObject._param_metadata,
        "x_half_width": _ParameterInfo(HalfWidthParameter, "TheData.XHalfWidthCell", axis="x"),
        "y_half_width": _ParameterInfo(HalfWidthParameter, "TheData.YHalfWidthCell", axis="y"),
        "min_angle": _ParameterInfo(SourceRadialAngleParameter, "TheData.MinAngleCell", angle_type="min"),
        "max_angle": _ParameterInfo(SourceRadialAngleParameter, "TheData.MaxAngleCell", angle_type="max"),
        "number_of_points": _ParameterInfo(SourceRadialNumPointsParameter, "TheData.NumberOfPointsCell"),
    }

    def _reset_dynamic_param_metadata(self):
        super()._reset_dynamic_param_metadata()
        for index in range(1, self.number_of_points.value + 1):
            self._dynamic_param_metadata[f"i{index}"] = _ParameterInfo(
                SourceRadialIntensityParameter,
                "TheData.SubAngleICell",
                index,
                index=index,
            )

    @property
    def x_half_width(self) -> HalfWidthParameter:
        """Half-width in the x direction."""
        return self._x_half_width

    @x_half_width.setter
    def x_half_width(self, value: ConvertableToRealScalarQuantityTy):
        self._x_half_width.value = value

    @property
    def y_half_width(self) -> HalfWidthParameter:
        """Half-width in the y direction."""
        return self._y_half_width

    @y_half_width.setter
    def y_half_width(self, value: ConvertableToRealScalarQuantityTy):
        self._y_half_width.value = value

    @property
    def min_angle(self) -> SourceRadialAngleParameter:
        """Minimum angle from the normal."""
        return self._min_angle

    @min_angle.setter
    def min_angle(self, value: ConvertableToRealScalarQuantityTy):
        self._min_angle.value = value

    @property
    def max_angle(self) -> SourceRadialAngleParameter:
        """Maximum angle from the normal."""
        return self._max_angle

    @max_angle.setter
    def max_angle(self, value: ConvertableToRealScalarQuantityTy):
        self._max_angle.value = value

    @property
    def number_of_points(self) -> SourceRadialNumPointsParameter:
        """Number of radial relative intensity points."""
        return self._number_of_points

    @number_of_points.setter
    def number_of_points(self, value: int):
        old_value = self.number_of_points.value
        self._number_of_points.value = value
        if old_value != value:
            self._init_params()

    @property
    def intensities(self) -> np.ndarray[tuple[int], np.dtype[Any]]:
        """Relative intensity parameters at each angle from the normal."""
        return np.array([self.intensity(index) for index in range(1, self.number_of_points.value + 1)])

    @intensities.setter
    def intensities(self, values: _TY_SOURCE_RADIAL_INTENSITIES):
        num_values = _get_intensity_count(values)
        if num_values > self.number_of_points.value:
            self.number_of_points = num_values
        qv = _parse_intensities(values, self.number_of_points.value, miss_key_fill_value=np.nan)
        for index, value in enumerate(qv.m, start=1):
            if not np.isnan(value):
                self.intensity(index).value = value

    def intensity(self, index: int, value: float | None = None) -> SourceRadialIntensityParameter:
        """Get or set the relative intensity parameter for the 1-based point index.

        Parameters
        ----------
        index : int
            1-based index of the radial point.

        value : float | None
            Value to set for the relative intensity parameter. If None, the current parameter is returned
            without modification.

            Default: ``None``

        Returns
        -------
        param : :class:`.SourceRadialIntensityParameter`
            The relative intensity parameter for the specified radial point index.
        """
        if index < 1 or index > self.number_of_points.value:
            raise ValueError(f"Intensity index must be between 1 and {self.number_of_points.value}.")
        intensity_param = getattr(self, f"_i{index}")
        if value is not None:
            intensity_param.value = value
        return intensity_param
