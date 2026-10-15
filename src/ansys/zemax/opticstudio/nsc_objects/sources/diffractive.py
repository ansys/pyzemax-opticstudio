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

    _obj_type = NscObjectType.SourceDiffractive

    def __init__(
        self,
        x: ConvertableToRealScalarQuantityTy = 0.0,
        y: ConvertableToRealScalarQuantityTy = 0.0,
        z: ConvertableToRealScalarQuantityTy = 0.0,
        tx: ConvertableToRealScalarQuantityTy = 0.0,
        ty: ConvertableToRealScalarQuantityTy = 0.0,
        tz: ConvertableToRealScalarQuantityTy = 0.0,
        num_analysis_rays: int = 0,
        num_layout_rays: int = 0,
        power: ConvertableToRealScalarQuantityTy = 1.0,
        wave_number: int = 1,
        sampling: _TY_SOURCE_DIFFRACTIVE_SAMPLING = "32x32",
    ):
        """Construct the diffractive source data."""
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
        """The sampling density used by the diffractive source."""
        return _convert_sampling(self.TheData.Sampling)

    @sampling.setter
    def sampling(self, value: _TY_SOURCE_DIFFRACTIVE_SAMPLING):
        value = _validate_sampling(value)
        self.TheData.Sampling = get_zosapi_symbol(f"Analysis.SampleSizes.S_{value}")
