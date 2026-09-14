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
from ...parameter.sources import ConeAngleParameter
from ...utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ...utilities.units import to_quantity
from .base import SourceObject, SourceObjectData


@dataclass(init=False, frozen=True)
class SourcePointObjectData(SourceObjectData):
    """Data associated with a non-sequential source point object."""

    cone_angle: RealQuantityTy = Quantity(0.0, "deg")

    _obj_type = NscObjectType.SourcePoint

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
        cone_angle: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Construct the source point data."""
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

        object.__setattr__(self, "cone_angle", to_quantity(cone_angle, "deg"))


class SourcePointObject(SourceObject[SourcePointObjectData]):
    """A point source non-sequential object type."""

    data_class_type = SourcePointObjectData

    _api_data_name = "IObjectSourcePoint"

    _param_metadata = {
        **SourceObject._param_metadata,
        "cone_angle": _ParameterInfo(ConeAngleParameter, "TheData.ConeAngleCell"),
    }

    @property
    def cone_angle(self) -> ConeAngleParameter:
        """The cone angle value."""
        return self._cone_angle

    @cone_angle.setter
    def cone_angle(self, value: ConvertableToRealScalarQuantityTy):
        self._cone_angle.value = value
