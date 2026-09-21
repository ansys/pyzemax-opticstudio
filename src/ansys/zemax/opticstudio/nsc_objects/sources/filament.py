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

"""Filament source type and associated logic."""

from dataclasses import dataclass

from ... import Quantity
from ...enums import NscObjectType
from ...parameter.base import _ParameterInfo
from ...parameter.sources import (
    FilamentLengthParameter,
    FilamentRadiusParameter,
    FilamentTurnsParameter,
)
from ...utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ...utilities.units import lens_quantity
from .base import SourceObject, SourceObjectData


@dataclass(init=False, frozen=True)
class SourceFilamentObjectData(SourceObjectData):
    """Data associated with a non-sequential source filament object."""

    filament_length: RealQuantityTy = Quantity(1.0, "mm")
    filament_radius: RealQuantityTy = Quantity(1.0, "mm")
    turns: float = 1.0

    _obj_type = NscObjectType.SourceFilament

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
        wave_number: int = 0,
        filament_length: ConvertableToRealScalarQuantityTy = 1.0,
        filament_radius: ConvertableToRealScalarQuantityTy = 1.0,
        turns: float = 1.0,
    ):
        """Construct the source filament data."""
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

        object.__setattr__(self, "filament_length", lens_quantity(filament_length))
        object.__setattr__(self, "filament_radius", lens_quantity(filament_radius))
        object.__setattr__(self, "turns", turns)


class SourceFilamentObject(SourceObject[SourceFilamentObjectData]):
    """A source filament non-sequential object type."""

    data_class_type = SourceFilamentObjectData

    _api_data_name = "IObjectSourceFilament"

    _param_metadata = {
        **SourceObject._param_metadata,
        "filament_length": _ParameterInfo(FilamentLengthParameter, "TheData.LengthCell"),
        "filament_radius": _ParameterInfo(FilamentRadiusParameter, "TheData.RadiusACell"),
        "turns": _ParameterInfo(FilamentTurnsParameter, "TheData.TurnsCell"),
    }

    @property
    def filament_length(self) -> FilamentLengthParameter:
        """Length of the source filament."""
        return self._filament_length

    @filament_length.setter
    def filament_length(self, value: ConvertableToRealScalarQuantityTy):
        self._filament_length.value = value

    @property
    def filament_radius(self) -> FilamentRadiusParameter:
        """Radius of the source filament."""
        return self._filament_radius

    @filament_radius.setter
    def filament_radius(self, value: ConvertableToRealScalarQuantityTy):
        self._filament_radius.value = value

    @property
    def turns(self) -> FilamentTurnsParameter:
        """Number of turns in the source filament."""
        return self._turns

    @turns.setter
    def turns(self, value: float):
        self._turns.value = value
