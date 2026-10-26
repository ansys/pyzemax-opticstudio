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

"""Two angle source type and associated logic."""

from dataclasses import dataclass
from typing import Literal, cast

from ... import Quantity
from ...enums import NscObjectType
from ...parameter.base import _ParameterInfo
from ...parameter.sdia import HalfWidthParameter
from ...parameter.sources import SourceTwoAngleHalfAngleParameter
from ...utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ...utilities.net import get_zosapi_symbol
from ...utilities.units import lens_quantity, to_quantity
from .base import SourceObject, SourceObjectData

_TY_SOURCE_TWO_ANGLE_SHAPE = Literal["rectangular", "elliptical"]
_TY_SOURCE_TWO_ANGLE_UNIFORM_ANGLE = Literal["uniform_irradiance", "uniform_in_angle_space"]

_SHAPE_SYMBOLS: dict[_TY_SOURCE_TWO_ANGLE_SHAPE, str] = {
    "rectangular": "Editors.NCE.ShapeChoices.Rectangular",
    "elliptical": "Editors.NCE.ShapeChoices.Elliptical",
}
_UNIFORM_ANGLE_SYMBOLS: dict[_TY_SOURCE_TWO_ANGLE_UNIFORM_ANGLE, str] = {
    "uniform_irradiance": "Editors.NCE.UniformAngleChoices.UniformIrradiance",
    "uniform_in_angle_space": "Editors.NCE.UniformAngleChoices.UniformInAngleSpace",
}


def _validate_shape(value: str) -> _TY_SOURCE_TWO_ANGLE_SHAPE:
    normalized = value.casefold()
    if normalized not in _TY_SOURCE_TWO_ANGLE_SHAPE.__args__:
        raise ValueError(f"Expected shape to be one of: {_TY_SOURCE_TWO_ANGLE_SHAPE.__args__}")
    return cast(_TY_SOURCE_TWO_ANGLE_SHAPE, normalized)


def _convert_shape(value) -> _TY_SOURCE_TWO_ANGLE_SHAPE:
    value = str(value).split(".")[-1].casefold()
    return _validate_shape({"rectangular": "rectangular", "elliptical": "elliptical"}.get(value, value))


def _validate_uniform_angle(value: str) -> _TY_SOURCE_TWO_ANGLE_UNIFORM_ANGLE:
    normalized = value.casefold()
    if normalized not in _TY_SOURCE_TWO_ANGLE_UNIFORM_ANGLE.__args__:
        raise ValueError(f"Expected uniform angle to be one of: {_TY_SOURCE_TWO_ANGLE_UNIFORM_ANGLE.__args__}")
    return cast(_TY_SOURCE_TWO_ANGLE_UNIFORM_ANGLE, normalized)


def _convert_uniform_angle(value) -> _TY_SOURCE_TWO_ANGLE_UNIFORM_ANGLE:
    value = str(value).split(".")[-1].casefold()
    return _validate_uniform_angle(
        {
            "uniformirradiance": "uniform_irradiance",
            "uniforminanglespace": "uniform_in_angle_space",
        }.get(value, value)
    )


@dataclass(init=False, frozen=True)
class SourceTwoAngleObjectData(SourceObjectData):
    """Data associated with a non-sequential source two angle object."""

    x_half_width: RealQuantityTy = Quantity(0.0, "mm")
    """Half-width of the source in the x direction."""
    y_half_width: RealQuantityTy = Quantity(0.0, "mm")
    """Half-width of the source in the y direction."""
    x_half_angle: RealQuantityTy = Quantity(0.0, "degrees")
    """Half-angle of the cone of rays in the x-z plane."""
    y_half_angle: RealQuantityTy = Quantity(0.0, "degrees")
    """Half-angle of the cone of rays in the y-z plane."""
    spatial_shape: _TY_SOURCE_TWO_ANGLE_SHAPE = "rectangular"
    """Spatial shape of the source distribution.

    This can be either "rectangular" or "elliptical".
    """
    angular_shape: _TY_SOURCE_TWO_ANGLE_SHAPE = "rectangular"
    """Angular shape of the source distribution.

    This can be either "rectangular" or "elliptical".
    """
    uniform_angle: _TY_SOURCE_TWO_ANGLE_UNIFORM_ANGLE = "uniform_irradiance"
    """Uniform angle type of the source distribution.

    This can be either "uniform_irradiance" or "uniform_in_angle_space".
    """

    _obj_type = NscObjectType.SourceTwoAngle

    def __init__(
        self,
        *,
        num_analysis_rays: int = 1000,
        num_layout_rays: int = 11,
        power: ConvertableToRealScalarQuantityTy = 1.0,
        wave_number: int = 0,
        x_half_width: ConvertableToRealScalarQuantityTy = 1.0,
        y_half_width: ConvertableToRealScalarQuantityTy = 1.0,
        x_half_angle: ConvertableToRealScalarQuantityTy = 0.0,
        y_half_angle: ConvertableToRealScalarQuantityTy = 0.0,
        spatial_shape: _TY_SOURCE_TWO_ANGLE_SHAPE = "rectangular",
        angular_shape: _TY_SOURCE_TWO_ANGLE_SHAPE = "rectangular",
        uniform_angle: _TY_SOURCE_TWO_ANGLE_UNIFORM_ANGLE = "uniform_irradiance",
        x: ConvertableToRealScalarQuantityTy = 0.0,
        y: ConvertableToRealScalarQuantityTy = 0.0,
        z: ConvertableToRealScalarQuantityTy = 0.0,
        tx: ConvertableToRealScalarQuantityTy = 0.0,
        ty: ConvertableToRealScalarQuantityTy = 0.0,
        tz: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the source two angle data.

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
            Half-width in the x direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 1.0.

        y_half_width : :class:`pint.Quantity` | float | int | str
            Half-width in the y direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 1.0.

        x_half_angle : :class:`pint.Quantity` | float | int | str
            Half-angle of the cone of rays in the x-z plane.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0.0.

        y_half_angle : :class:`pint.Quantity` | float | int | str
            Half-angle of the cone of rays in the y-z plane.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0.0.

        spatial_shape : str
            Spatial shape of the source.

            This can be either "rectangular" or "elliptical".

            Default: "rectangular".

        angular_shape : str
            Angular shape of the source.

            This can be either "rectangular" or "elliptical".

            Default: "rectangular".

        uniform_angle : bool
            Whether the angular distribution is uniform.

            This can be either "uniform_irradiance" or "uniform_in_angle_space".

            Default: "uniform_irradiance".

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

        object.__setattr__(self, "x_half_width", lens_quantity(x_half_width))
        object.__setattr__(self, "y_half_width", lens_quantity(y_half_width))
        object.__setattr__(self, "x_half_angle", to_quantity(x_half_angle, "degrees"))
        object.__setattr__(self, "y_half_angle", to_quantity(y_half_angle, "degrees"))
        object.__setattr__(self, "spatial_shape", _validate_shape(spatial_shape))
        object.__setattr__(self, "angular_shape", _validate_shape(angular_shape))
        object.__setattr__(self, "uniform_angle", _validate_uniform_angle(uniform_angle))


class SourceTwoAngleObject(SourceObject[SourceTwoAngleObjectData]):
    """A source two angle non-sequential object type."""

    data_class_type = SourceTwoAngleObjectData

    _api_data_name = "IObjectSourceTwoAngle"

    _param_metadata = {
        **SourceObject._param_metadata,
        "x_half_width": _ParameterInfo(HalfWidthParameter, "TheData.XHalfWidthCell", axis="x"),
        "y_half_width": _ParameterInfo(HalfWidthParameter, "TheData.YHalfWidthCell", axis="y"),
        "x_half_angle": _ParameterInfo(
            SourceTwoAngleHalfAngleParameter,
            "TheData.XHalfAngleDegreeCell",
            axis="x",
        ),
        "y_half_angle": _ParameterInfo(
            SourceTwoAngleHalfAngleParameter,
            "TheData.YHalfAngleDegreeCell",
            axis="y",
        ),
    }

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
    def x_half_angle(self) -> SourceTwoAngleHalfAngleParameter:
        """Half-angle of the cone of rays in the x-z plane."""
        return self._x_half_angle

    @x_half_angle.setter
    def x_half_angle(self, value: ConvertableToRealScalarQuantityTy):
        self._x_half_angle.value = value

    @property
    def y_half_angle(self) -> SourceTwoAngleHalfAngleParameter:
        """Half-angle of the cone of rays in the y-z plane."""
        return self._y_half_angle

    @y_half_angle.setter
    def y_half_angle(self, value: ConvertableToRealScalarQuantityTy):
        self._y_half_angle.value = value

    @property
    def spatial_shape(self) -> _TY_SOURCE_TWO_ANGLE_SHAPE:
        """Spatial shape of the source distribution.

        This can be either "rectangular" or "elliptical".
        """
        return _convert_shape(self.TheData.SpatialShape)

    @spatial_shape.setter
    def spatial_shape(self, value: _TY_SOURCE_TWO_ANGLE_SHAPE):
        value = _validate_shape(value)
        self.TheData.SpatialShape = get_zosapi_symbol(_SHAPE_SYMBOLS[value])

    @property
    def angular_shape(self) -> _TY_SOURCE_TWO_ANGLE_SHAPE:
        """Angular shape of the source distribution.

        This can be either "rectangular" or "elliptical".
        """
        return _convert_shape(self.TheData.AngularShape)

    @angular_shape.setter
    def angular_shape(self, value: _TY_SOURCE_TWO_ANGLE_SHAPE):
        value = _validate_shape(value)
        self.TheData.AngularShape = get_zosapi_symbol(_SHAPE_SYMBOLS[value])

    @property
    def uniform_angle(self) -> _TY_SOURCE_TWO_ANGLE_UNIFORM_ANGLE:
        """Uniform angle distribution type.

        This can be either "uniform_irradiance" or "uniform_in_angle_space".
        """
        return _convert_uniform_angle(self.TheData.UniformAngle)

    @uniform_angle.setter
    def uniform_angle(self, value: _TY_SOURCE_TWO_ANGLE_UNIFORM_ANGLE):
        value = _validate_uniform_angle(value)
        self.TheData.UniformAngle = get_zosapi_symbol(_UNIFORM_ANGLE_SYMBOLS[value])
