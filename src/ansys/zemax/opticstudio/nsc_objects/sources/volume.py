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

"""Volumetric source object types and associated logic."""

from dataclasses import dataclass

from ... import Quantity
from ..._typing import TypeVar
from ...enums import NscObjectType
from ...parameter.base import _ParameterInfo
from ...parameter.sdia import HalfWidthParameter, ZHalfWidthParameter
from ...utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ...utilities.units import lens_quantity
from .base import SourceObject, SourceObjectData


@dataclass(init=False, frozen=True)
class _SourceVolumeHalfWidthObjectData(SourceObjectData):
    """Base data associated with a non-sequential volumetric source object."""

    x_half_width: RealQuantityTy = Quantity(0.0, "mm")
    """Half-width in the x direction."""
    y_half_width: RealQuantityTy = Quantity(0.0, "mm")
    """Half-width in the y direction."""
    z_half_width: RealQuantityTy = Quantity(0.0, "mm")
    """Half-width in the z direction."""

    def __init__(
        self,
        *,
        num_analysis_rays: int = 1000,
        num_layout_rays: int = 11,
        power: ConvertableToRealScalarQuantityTy = 1.0,
        wave_number: int = 0,
        x_half_width: ConvertableToRealScalarQuantityTy = 1.0,
        y_half_width: ConvertableToRealScalarQuantityTy = 1.0,
        z_half_width: ConvertableToRealScalarQuantityTy = 1.0,
        x: ConvertableToRealScalarQuantityTy = 0.0,
        y: ConvertableToRealScalarQuantityTy = 0.0,
        z: ConvertableToRealScalarQuantityTy = 0.0,
        tx: ConvertableToRealScalarQuantityTy = 0.0,
        ty: ConvertableToRealScalarQuantityTy = 0.0,
        tz: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the source volume object data.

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

        z_half_width : :class:`pint.Quantity` | float | int | str
            Half-width in the z direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 1.0.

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
        object.__setattr__(self, "z_half_width", lens_quantity(z_half_width))


@dataclass(init=False, frozen=True)
class SourceVolumeCylindricalObjectData(_SourceVolumeHalfWidthObjectData):
    """Data associated with a non-sequential volumetric source cylindrical object."""

    _obj_type = NscObjectType.SourceVolumeCylindrical


@dataclass(init=False, frozen=True)
class SourceVolumeEllipseObjectData(_SourceVolumeHalfWidthObjectData):
    """Data associated with a non-sequential volumetric source ellipse object."""

    _obj_type = NscObjectType.SourceVolumeElliptical


@dataclass(init=False, frozen=True)
class SourceVolumeRectangularObjectData(_SourceVolumeHalfWidthObjectData):
    """Data associated with a non-sequential volumetric source rectangular object."""

    _obj_type = NscObjectType.SourceVolumeRectangular


T_SourceVolumeHalfWidthObjectData = TypeVar("T_SourceVolumeHalfWidthObjectData", bound=_SourceVolumeHalfWidthObjectData)


class _SourceVolumeHalfWidthObject(SourceObject[T_SourceVolumeHalfWidthObjectData]):
    """Base class for volumetric source object types with half-width parameters."""

    _param_metadata = {
        **SourceObject._param_metadata,
        "x_half_width": _ParameterInfo(HalfWidthParameter, "TheData.XHalfWidthCell", axis="x"),
        "y_half_width": _ParameterInfo(HalfWidthParameter, "TheData.YHalfWidthCell", axis="y"),
        "z_half_width": _ParameterInfo(ZHalfWidthParameter, "TheData.ZHalfWidthCell"),
    }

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
    def z_half_width(self) -> ZHalfWidthParameter:
        """Half width in the z direction."""
        return self._z_half_width

    @z_half_width.setter
    def z_half_width(self, value: ConvertableToRealScalarQuantityTy):
        self._z_half_width.value = value


class SourceVolumeCylindricalObject(_SourceVolumeHalfWidthObject[SourceVolumeCylindricalObjectData]):
    """A volumetric source cylindrical non-sequential object type."""

    data_class_type = SourceVolumeCylindricalObjectData

    _api_data_name = "IObjectSourceVolumeCylindrical"


class SourceVolumeEllipseObject(_SourceVolumeHalfWidthObject[SourceVolumeEllipseObjectData]):
    """A volumetric source ellipse non-sequential object type."""

    data_class_type = SourceVolumeEllipseObjectData

    _api_data_name = "IObjectSourceVolumeElliptical"


class SourceVolumeRectangularObject(_SourceVolumeHalfWidthObject[SourceVolumeRectangularObjectData]):
    """A volumetric source rectangular non-sequential object type."""

    data_class_type = SourceVolumeRectangularObjectData

    _api_data_name = "IObjectSourceVolumeRectangular"
