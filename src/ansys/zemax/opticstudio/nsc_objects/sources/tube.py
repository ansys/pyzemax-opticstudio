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

"""Tube source type and associated logic."""

from dataclasses import dataclass

from ... import Quantity
from ...enums import NscObjectType
from ...parameter.base import _ParameterInfo
from ...parameter.sources import TubeLengthParameter, TubeRadiusParameter
from ...utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ...utilities.units import lens_quantity
from .base import SourceObject, SourceObjectData


@dataclass(init=False, frozen=True)
class SourceTubeObjectData(SourceObjectData):
    """Data associated with a non-sequential source tube object."""

    tube_length: RealQuantityTy = Quantity(1.0, "mm")
    """Length of the source tube."""
    tube_radius: RealQuantityTy = Quantity(1.0, "mm")
    """Radius of the source tube."""

    _obj_type = NscObjectType.SourceTube

    def __init__(
        self,
        *,
        num_analysis_rays: int = 1000,
        num_layout_rays: int = 11,
        power: ConvertableToRealScalarQuantityTy = 1.0,
        wave_number: int = 0,
        tube_length: ConvertableToRealScalarQuantityTy = 1.0,
        tube_radius: ConvertableToRealScalarQuantityTy = 1.0,
        x: ConvertableToRealScalarQuantityTy = 0.0,
        y: ConvertableToRealScalarQuantityTy = 0.0,
        z: ConvertableToRealScalarQuantityTy = 0.0,
        tx: ConvertableToRealScalarQuantityTy = 0.0,
        ty: ConvertableToRealScalarQuantityTy = 0.0,
        tz: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the source tube data.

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

        tube_length : :class:`pint.Quantity` | float | int | str
            Length of the source tube.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 1.0.

        tube_radius : :class:`pint.Quantity` | float | int | str
            Radius of the source tube.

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

        object.__setattr__(self, "tube_length", lens_quantity(tube_length))
        object.__setattr__(self, "tube_radius", lens_quantity(tube_radius))


class SourceTubeObject(SourceObject[SourceTubeObjectData]):
    """A source tube non-sequential object type."""

    data_class_type = SourceTubeObjectData

    _api_data_name = "IObjectSourceTube"

    _param_metadata = {
        **SourceObject._param_metadata,
        "tube_length": _ParameterInfo(TubeLengthParameter, "TheData.LengthCell"),
        "tube_radius": _ParameterInfo(TubeRadiusParameter, "TheData.RadiusACell"),
    }

    @property
    def tube_length(self) -> TubeLengthParameter:
        """Length of the source tube."""
        return self._tube_length

    @tube_length.setter
    def tube_length(self, value: ConvertableToRealScalarQuantityTy):
        self._tube_length.value = value

    @property
    def tube_radius(self) -> TubeRadiusParameter:
        """Radius of the source tube."""
        return self._tube_radius

    @tube_radius.setter
    def tube_radius(self, value: ConvertableToRealScalarQuantityTy):
        self._tube_radius.value = value
