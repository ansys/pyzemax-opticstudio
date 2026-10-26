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

"""Diffractive source type and associated logic."""

from dataclasses import dataclass
from typing import Literal, cast

from ...enums import NscObjectType
from ...utilities._type_aliases import ConvertableToRealScalarQuantityTy
from ...utilities.net import get_zosapi_symbol
from .base import SourceObject, SourceObjectData

_TY_SOURCE_DIFFRACTIVE_SAMPLING = Literal[
    "32x32",
    "64x64",
    "128x128",
    "256x256",
    "512x512",
    "1024x1024",
    "2048x2048",
    "4096x4096",
    "8192x8192",
    "16384x16384",
]


def _validate_sampling(value: str) -> _TY_SOURCE_DIFFRACTIVE_SAMPLING:
    value = value.removeprefix("S_")
    if value not in _TY_SOURCE_DIFFRACTIVE_SAMPLING.__args__:
        raise ValueError(f"Expected sampling to be one of: {_TY_SOURCE_DIFFRACTIVE_SAMPLING.__args__}")
    return cast(_TY_SOURCE_DIFFRACTIVE_SAMPLING, value)


def _convert_sampling(value) -> _TY_SOURCE_DIFFRACTIVE_SAMPLING:
    return _validate_sampling(str(value).split(".")[-1])


@dataclass(init=False, frozen=True)
class SourceDiffractiveObjectData(SourceObjectData):
    """Data associated with a non-sequential diffractive source object."""

    sampling: _TY_SOURCE_DIFFRACTIVE_SAMPLING = "32x32"
    """The sampling density used by the diffractive source.

    Valid values are: "32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048",
    "4096x4096", "8192x8192", "16384x16384".
    """

    _obj_type = NscObjectType.SourceDiffractive

    def __init__(
        self,
        *,
        num_analysis_rays: int = 1000,
        num_layout_rays: int = 11,
        power: ConvertableToRealScalarQuantityTy = 1.0,
        wave_number: int = 1,
        sampling: _TY_SOURCE_DIFFRACTIVE_SAMPLING = "32x32",
        x: ConvertableToRealScalarQuantityTy = 0.0,
        y: ConvertableToRealScalarQuantityTy = 0.0,
        z: ConvertableToRealScalarQuantityTy = 0.0,
        tx: ConvertableToRealScalarQuantityTy = 0.0,
        ty: ConvertableToRealScalarQuantityTy = 0.0,
        tz: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the diffractive source data.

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

            Default: 1.

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096",
        "8192x8192", "16384x16384"}
            Sampling density of the diffractive source.

            Default: "32x32".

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

        object.__setattr__(self, "sampling", _validate_sampling(sampling))


class SourceDiffractiveObject(SourceObject[SourceDiffractiveObjectData]):
    """A diffractive source non-sequential object type."""

    data_class_type = SourceDiffractiveObjectData

    _api_data_name = "IObjectSourceDiffractive"

    @property
    def sampling(self) -> _TY_SOURCE_DIFFRACTIVE_SAMPLING:
        """The sampling density used by the diffractive source.

        Valid values are: "32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048",
        "4096x4096", "8192x8192", "16384x16384".
        """
        return _convert_sampling(self.TheData.Sampling)

    @sampling.setter
    def sampling(self, value: _TY_SOURCE_DIFFRACTIVE_SAMPLING):
        value = _validate_sampling(value)
        self.TheData.Sampling = get_zosapi_symbol(f"Analysis.SampleSizes.S_{value}")
