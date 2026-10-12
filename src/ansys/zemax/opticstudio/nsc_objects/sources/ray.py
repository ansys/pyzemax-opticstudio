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

"""Ray source type and associated logic."""

from dataclasses import dataclass

import numpy as np

from ...enums import NscObjectType
from ...parameter.base import _ParameterInfo
from ...parameter.sources import DirectionCosineParameter
from ...utilities._type_aliases import ConvertableToRealScalarQuantityTy, DoubleArrayTy
from .base import SourceObject, SourceObjectData


@dataclass(init=False, frozen=True)
class SourceRayObjectData(SourceObjectData):
    """Data associated with a non-sequential source ray object."""

    x_cosine: float = 0.0
    """Direction cosine along the x-axis."""
    y_cosine: float = 0.0
    """Direction cosine along the y-axis."""
    z_cosine: float = 0.0
    """Direction cosine along the z-axis."""
    random_seed: bool = False
    """Whether random ray positions are generated for the source."""

    _obj_type = NscObjectType.SourceRay

    _name_formatter = {
        **SourceObjectData._name_formatter,
        "x_cosine": "X Cosine",
        "y_cosine": "Y Cosine",
        "z_cosine": "Z Cosine",
        "random_seed": "Random Seed",
    }

    def __init__(
        self,
        *,
        num_analysis_rays: int = 0,
        num_layout_rays: int = 0,
        power: ConvertableToRealScalarQuantityTy = 1.0,
        wave_number: int = 0,
        x_cosine: float = 0.0,
        y_cosine: float = 0.0,
        z_cosine: float = 0.0,
        random_seed: bool = False,
        x: ConvertableToRealScalarQuantityTy = 0.0,
        y: ConvertableToRealScalarQuantityTy = 0.0,
        z: ConvertableToRealScalarQuantityTy = 0.0,
        tx: ConvertableToRealScalarQuantityTy = 0.0,
        ty: ConvertableToRealScalarQuantityTy = 0.0,
        tz: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the source ray data.

        Parameters
        ----------
        num_analysis_rays : int
            Number of analysis rays for the source.

            Default: 0.

        num_layout_rays : int
            Number of layout rays for the source.

            Default: 0.

        power : :class:`pint.Quantity` | float | int | str
            Optical power of the source.

            If a value is specified without units, it is assumed to be in watts.

            Default: 1.0.

        wave_number : int
            Wavelength number of the source.

            This corresponds to the number (1-based indexing) of the system wavelength. A value of 0
            indicates randomized wavelength selection for each ray.

            Default: 0.

        x_cosine : float
            Direction cosine along the x-axis.

            Default: 0.0.

        y_cosine : float
            Direction cosine along the y-axis.

            Default: 0.0.

        z_cosine : float
            Direction cosine along the z-axis.

            Default: 0.0.

        random_seed : bool
            Whether random ray positions are generated for the source.

            Default: False.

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

        object.__setattr__(self, "x_cosine", x_cosine)
        object.__setattr__(self, "y_cosine", y_cosine)
        object.__setattr__(self, "z_cosine", z_cosine)
        object.__setattr__(self, "random_seed", random_seed)


class SourceRayObject(SourceObject[SourceRayObjectData]):
    """A ray source non-sequential object type."""

    data_class_type = SourceRayObjectData

    _api_data_name = "IObjectSourceRay"

    _param_metadata = {
        **SourceObject._param_metadata,
        "x_cosine": _ParameterInfo(DirectionCosineParameter, "TheData.XCosineCell", cosine="l"),
        "y_cosine": _ParameterInfo(DirectionCosineParameter, "TheData.YCosineCell", cosine="m"),
        "z_cosine": _ParameterInfo(DirectionCosineParameter, "TheData.ZCosineCell", cosine="n"),
    }

    @property
    def random_seed(self) -> bool:
        """Whether random ray positions are generated for the source."""
        return bool(self.TheData.RandomSeed)

    @random_seed.setter
    def random_seed(self, value: bool):
        self.TheData.RandomSeed = bool(value)

    @property
    def x_cosine(self) -> DirectionCosineParameter:
        """The direction cosine along the x-axis."""
        return self._x_cosine

    @x_cosine.setter
    def x_cosine(self, value: float):
        self._x_cosine.value = value

    @property
    def y_cosine(self) -> DirectionCosineParameter:
        """The direction cosine along the y-axis."""
        return self._y_cosine

    @y_cosine.setter
    def y_cosine(self, value: float):
        self._y_cosine.value = value

    @property
    def z_cosine(self) -> DirectionCosineParameter:
        """The direction cosine along the z-axis."""
        return self._z_cosine

    @z_cosine.setter
    def z_cosine(self, value: float):
        self._z_cosine.value = value

    @property
    def cosines(self) -> DoubleArrayTy:
        """The direction cosines along the x, y, and z axes as a :class:`~numpy.ndarray`[float]."""
        return np.array([self.x_cosine.value.m, self.y_cosine.value.m, self.z_cosine.value.m])
