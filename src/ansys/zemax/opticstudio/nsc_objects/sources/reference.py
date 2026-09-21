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

"""Reference object source type and associated logic."""

from dataclasses import dataclass
import logging

from ... import Quantity
from ...enums import NscObjectType
from ...env import logdetail
from ...parameter.base import _ParameterInfo
from ...parameter.sources import ChordToleranceParameter, CosineExponentParameter
from ...utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ...utilities.units import lens_quantity
from ..nscobj import NscObject
from .base import SourceObject, SourceObjectData

logger = logging.getLogger(__name__)


@dataclass(init=False, frozen=True)
class SourceReferenceObjectData(SourceObjectData):
    """Data associated with a non-sequential source object reference."""

    parent_obj: "NscObject | int | str | None" = None
    chord_tol: RealQuantityTy = Quantity(0.0, "mm")
    cos_factor: float = 1.0

    _obj_type = NscObjectType.SourceObject

    _name_formatter = {
        **SourceObjectData._name_formatter,
        "parent_obj": "Parent Object",
        "chord_tol": "Chord Tolerance",
        "cos_factor": "Cosine Factor",
    }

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
        parent_obj: "NscObject | int | str | None" = None,
        chord_tol: ConvertableToRealScalarQuantityTy = 0.0,
        cos_factor: float = 1.0,
    ):
        """Construct the source object reference data."""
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

        object.__setattr__(self, "parent_obj", parent_obj)
        object.__setattr__(self, "chord_tol", lens_quantity(chord_tol))
        object.__setattr__(self, "cos_factor", cos_factor)


class SourceReferenceObject(SourceObject[SourceReferenceObjectData]):
    """A source object reference non-sequential object type."""

    data_class_type = SourceReferenceObjectData

    _api_data_name = "IObjectSourceObject"

    _param_metadata = {
        **SourceObject._param_metadata,
        "chord_tol": _ParameterInfo(ChordToleranceParameter, "TheData.ChordTolCell"),
        "cos_factor": _ParameterInfo(CosineExponentParameter, "TheData.CosFactorCell"),
    }

    @property
    def parent_obj(self) -> NscObject | None:
        """The parent object from which rays are emitted, if any."""
        parent_objnum = int(self.TheData.ParentObjectNumber)
        if parent_objnum < 0:
            parent_objnum = self.number + parent_objnum
        return self.opsys[parent_objnum] if parent_objnum else None

    @parent_obj.setter
    def parent_obj(self, value: NscObject | int | str | None):
        if isinstance(value, NscObject):
            parent_objnum = value.number
        elif isinstance(value, str):
            parent_objnum = self.opsys[value].number
        else:
            parent_objnum = value or 0

        parent_objnum = int(parent_objnum)
        if parent_objnum != 0:
            resolved_objnum = self.number + parent_objnum if parent_objnum < 0 else parent_objnum
            if resolved_objnum == self.number:
                raise ValueError("Parent object cannot be this object.")
            parent_obj = self.opsys[resolved_objnum]
        else:
            parent_obj = None

        self.TheData.ParentObjectNumber = parent_objnum
        if parent_obj is not None:
            logdetail(logger, "Set parent object of '%s' to: %s", self.name, parent_obj.description)
        else:
            logdetail(logger, "Cleared parent object of '%s'.", self.name)
        self.opsys._auto_check_status("MajorValueChanges")

    @property
    def chord_tol(self) -> ChordToleranceParameter:
        """Chord tolerance for representing the parent object as triangles."""
        return self._chord_tol

    @chord_tol.setter
    def chord_tol(self, value: ConvertableToRealScalarQuantityTy):
        self._chord_tol.value = value

    @property
    def cos_factor(self) -> CosineExponentParameter:
        """Cosine factor for the source distribution."""
        return self._cos_factor

    @cos_factor.setter
    def cos_factor(self, value: float):
        self._cos_factor.value = value
