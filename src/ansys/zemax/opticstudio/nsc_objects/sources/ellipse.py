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

"""Point source type and associated logic."""

from dataclasses import dataclass

from ... import Quantity
from ...enums import NscObjectType
from ...parameter.base import _ParameterInfo
from ...parameter.coord import PositionParameter
from ...parameter.sdia import HalfWidthParameter, MinHalfWidthParameter
from ...parameter.sources import (
    CosineExponentParameter,
    GaussDistributionParameter,
    SourceDistanceParameter,
)
from ...utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ...utilities.units import lens_quantity
from .base import SourceObject, SourceObjectData


@dataclass(init=False, frozen=True)
class SourceEllipseObjectData(SourceObjectData):
    """Data associated with a non-sequential source ellipse object."""

    x_half_width: RealQuantityTy = Quantity(0.0, "mm")
    """X-axis half-width of the source ellipse."""
    y_half_width: RealQuantityTy = Quantity(0.0, "mm")
    """Y-axis half-width of the source ellipse."""
    distance: RealQuantityTy = Quantity(0.0, "mm")
    """Distance along local z-axis from apparent source point to source object."""
    cosine_exp: float = 0.0
    """Cosine exponent of the source ellipse."""
    gauss_x: float = 0.0
    """Gaussian distribution parameter in the x direction of the source ellipse."""
    gauss_y: float = 0.0
    """Gaussian distribution parameter in the y direction of the source ellipse."""
    source_x: RealQuantityTy = Quantity(0.0, "mm")
    """X coordinate of the apparent source point relative to the source object."""
    source_y: RealQuantityTy = Quantity(0.0, "mm")
    """Y coordinate of the apparent source point relative to the source object."""
    min_x_half_width: RealQuantityTy = Quantity(0.0, "mm")
    """Minimum X-axis half-width of the source ellipse."""
    min_y_half_width: RealQuantityTy = Quantity(0.0, "mm")
    """Minimum Y-axis half-width of the source ellipse."""

    _obj_type = NscObjectType.SourceEllipse

    _name_formatter = {
        **SourceObjectData._name_formatter,
        "distance": "Source Distance",
        "cosine_exp": "Cosine Exponent",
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
        distance: ConvertableToRealScalarQuantityTy = 0.0,
        cosine_exp: float = 0.0,
        gauss_x: float = 0.0,
        gauss_y: float = 0.0,
        source_x: ConvertableToRealScalarQuantityTy = 0.0,
        source_y: ConvertableToRealScalarQuantityTy = 0.0,
        min_x_half_width: ConvertableToRealScalarQuantityTy = 0.0,
        min_y_half_width: ConvertableToRealScalarQuantityTy = 0.0,
        x: ConvertableToRealScalarQuantityTy = 0.0,
        y: ConvertableToRealScalarQuantityTy = 0.0,
        z: ConvertableToRealScalarQuantityTy = 0.0,
        tx: ConvertableToRealScalarQuantityTy = 0.0,
        ty: ConvertableToRealScalarQuantityTy = 0.0,
        tz: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the source ellipse data.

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
            Half-width of the source ellipse in the x direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 1.0.

        y_half_width : :class:`pint.Quantity` | float | int | str
            Half-width of the source ellipse in the y direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 1.0.

        distance : :class:`pint.Quantity` | float | int | str
            Distance from the source ellipse to the observation plane.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        cosine_exp : float
            Exponent of the cosine term in the source distribution.

            Default: 0.0.

        gauss_x : float
            Gaussian distribution parameter in the x direction.

            Default: 0.0.

        gauss_y : float
            Gaussian distribution parameter in the y direction.

            Default: 0.0.

        source_x : :class:`pint.Quantity` | float | int | str
            X-coordinate of the source position.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        source_y : :class:`pint.Quantity` | float | int | str
            Y-coordinate of the source position.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        min_x_half_width : :class:`pint.Quantity` | float | int | str
            Minimum half-width of the source ellipse in the x direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        min_y_half_width : :class:`pint.Quantity` | float | int | str
            Minimum half-width of the source ellipse in the y direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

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
        object.__setattr__(self, "distance", lens_quantity(distance))
        object.__setattr__(self, "cosine_exp", cosine_exp)
        object.__setattr__(self, "gauss_x", gauss_x)
        object.__setattr__(self, "gauss_y", gauss_y)
        object.__setattr__(self, "source_x", lens_quantity(source_x))
        object.__setattr__(self, "source_y", lens_quantity(source_y))
        object.__setattr__(self, "min_x_half_width", lens_quantity(min_x_half_width))
        object.__setattr__(self, "min_y_half_width", lens_quantity(min_y_half_width))


class SourceEllipseObject(SourceObject[SourceEllipseObjectData]):
    """A source ellipse non-sequential object type."""

    data_class_type = SourceEllipseObjectData

    _api_data_name = "IObjectSourceEllipse"

    _param_metadata = {
        **SourceObject._param_metadata,
        "x_half_width": _ParameterInfo(HalfWidthParameter, "TheData.XHalfWidthCell", axis="x"),
        "y_half_width": _ParameterInfo(HalfWidthParameter, "TheData.YHalfWidthCell", axis="y"),
        "min_x_half_width": _ParameterInfo(MinHalfWidthParameter, "TheData.MinXHalfWidthCell", axis="x"),
        "min_y_half_width": _ParameterInfo(MinHalfWidthParameter, "TheData.MinYHalfWidthCell", axis="y"),
        "distance": _ParameterInfo(SourceDistanceParameter, "TheData.SourceDistanceCell"),
        "cosine_exp": _ParameterInfo(CosineExponentParameter, "TheData.CosineExponentCell"),
        "gauss_x": _ParameterInfo(GaussDistributionParameter, "TheData.GaussGXCell", axis="x"),
        "gauss_y": _ParameterInfo(GaussDistributionParameter, "TheData.GaussGYCell", axis="y"),
        "source_x": _ParameterInfo(PositionParameter, "TheData.SourceXCell", axis="x"),
        "source_y": _ParameterInfo(PositionParameter, "TheData.SourceYCell", axis="y"),
    }

    # TODO (sjr) Add some useful methods / warnings for below depending on what "mode" the source
    #            ellipse is in (e.g., of cosine_exp non-zero then gauss_x, gauss_y ignored, etc.)

    @property
    def cosine_exp(self) -> CosineExponentParameter:
        """Power on the cosine term of the source distribution."""
        return self._cosine_exp

    @cosine_exp.setter
    def cosine_exp(self, value: float):
        self._cosine_exp.value = value

    @property
    def distance(self) -> SourceDistanceParameter:
        """Distance along local z-axis from apparent source point to source object."""
        return self._distance

    @distance.setter
    def distance(self, value: ConvertableToRealScalarQuantityTy):
        self._distance.value = value

    @property
    def gauss_x(self) -> GaussDistributionParameter:
        """The x term in the source Gaussian distribution."""
        return self._gauss_x

    @gauss_x.setter
    def gauss_x(self, value: float):
        self._gauss_x.value = value

    @property
    def gauss_y(self) -> GaussDistributionParameter:
        """The y term in the source Gaussian distribution."""
        return self._gauss_y

    @gauss_y.setter
    def gauss_y(self, value: float):
        self._gauss_y.value = value

    @property
    def source_x(self) -> PositionParameter:
        """X coordinate of the point that emits the rays."""
        return self._source_x

    @source_x.setter
    def source_x(self, value: ConvertableToRealScalarQuantityTy):
        self._source_x.value = value

    @property
    def source_y(self) -> PositionParameter:
        """Y coordinate of the point that emits the rays."""
        return self._source_y

    @source_y.setter
    def source_y(self, value: ConvertableToRealScalarQuantityTy):
        self._source_y.value = value

    @property
    def x_half_width(self) -> HalfWidthParameter:
        """Half width in the x direction."""
        return self._x_half_width

    @x_half_width.setter
    def x_half_width(self, value: ConvertableToRealScalarQuantityTy):
        self._x_half_width.value = value

    @property
    def y_half_width(self) -> HalfWidthParameter:
        """Half width in the y direction."""
        return self._y_half_width

    @y_half_width.setter
    def y_half_width(self, value: ConvertableToRealScalarQuantityTy):
        self._y_half_width.value = value

    @property
    def min_x_half_width(self) -> MinHalfWidthParameter:
        """Minimum half width in the x direction."""
        return self._min_x_half_width

    @min_x_half_width.setter
    def min_x_half_width(self, value: ConvertableToRealScalarQuantityTy):
        self._min_x_half_width.value = value

    @property
    def min_y_half_width(self) -> MinHalfWidthParameter:
        """Minimum half width in the y direction."""
        return self._min_y_half_width

    @min_y_half_width.setter
    def min_y_half_width(self, value: ConvertableToRealScalarQuantityTy):
        self._min_y_half_width.value = value
