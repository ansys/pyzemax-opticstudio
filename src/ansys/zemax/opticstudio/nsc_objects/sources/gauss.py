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

"""Gaussian source type and associated logic."""

from dataclasses import dataclass

from ... import Quantity
from ...enums import NscObjectType
from ...parameter.base import _ParameterInfo
from ...parameter.sources import GaussianBeamPositionParameter, GaussianBeamSizeParameter
from ...utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ...utilities.units import lens_quantity
from .base import SourceObject, SourceObjectData


@dataclass(init=False, frozen=True)
class SourceGaussianObjectData(SourceObjectData):
    """Data associated with a non-sequential Gaussian source object."""

    beam_size: RealQuantityTy = Quantity(0.0, "mm")
    beam_position: RealQuantityTy = Quantity(0.0, "mm")

    _obj_type = NscObjectType.SourceGaussian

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
        beam_size: ConvertableToRealScalarQuantityTy = 0.0,
        beam_position: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Construct the Gaussian source data."""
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

        object.__setattr__(self, "beam_size", lens_quantity(beam_size))
        object.__setattr__(self, "beam_position", lens_quantity(beam_position))


class SourceGaussianObject(SourceObject[SourceGaussianObjectData]):
    """A Gaussian source non-sequential object type."""

    data_class_type = SourceGaussianObjectData

    _api_data_name = "IObjectSourceGaussian"

    _param_metadata = {
        **SourceObject._param_metadata,
        "beam_size": _ParameterInfo(GaussianBeamSizeParameter, "TheData.BeamSizeCell"),
        "beam_position": _ParameterInfo(GaussianBeamPositionParameter, "TheData.PositionCell"),
    }

    @property
    def beam_size(self) -> GaussianBeamSizeParameter:
        """Beam radius at the 1/e^2 intensity point."""
        return self._beam_size

    @beam_size.setter
    def beam_size(self, value: ConvertableToRealScalarQuantityTy):
        self._beam_size.value = value

    @property
    def beam_position(self) -> GaussianBeamPositionParameter:
        """Distance from the apparent point of divergence to the source plane location."""
        return self._beam_position

    @beam_position.setter
    def beam_position(self, value: ConvertableToRealScalarQuantityTy):
        self._beam_position.value = value
