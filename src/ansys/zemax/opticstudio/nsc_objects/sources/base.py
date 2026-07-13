# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
#
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

"""Base NSC source object type and associated logic."""

import abc
from dataclasses import dataclass
import numbers

from ... import Quantity
from ..._typing import TypeVar
from ...parameter.base import _ParameterInfo
from ...parameter.sources import NumRaysParameter, PowerParameter, WavenumberParameter
from ...utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ...utilities.units import to_quantity
from ..nscobj import NscObject, NscObjectData


@dataclass(init=False, frozen=True)
class SourceObjectData(NscObjectData, abc.ABC):
    """Data common to non-sequential source objects."""

    num_analysis_rays: int = 0
    num_layout_rays: int = 0
    power: RealQuantityTy = Quantity(0.0, "W")
    wave_number: int = 0

    _value_formatter = {
        **NscObjectData._value_formatter,
        "num_analysis_rays": lambda v: f"{Quantity(v):~#P}",
    }

    _exclude_from_auto_str = ("material",)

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
    ):
        """Construct the source data."""
        super().__init__(material="", x=x, y=y, z=z, tx=tx, ty=ty, tz=tz)

        if not isinstance(num_analysis_rays, numbers.Integral) or num_analysis_rays < 0:
            raise ValueError("num_analysis_rays must be a non-negative integer")
        if not isinstance(num_layout_rays, numbers.Integral) or num_layout_rays < 0:
            raise ValueError("num_layout_rays must be a non-negative integer")

        power = to_quantity(power, "W")
        if power.m < 0.0:
            raise ValueError("power must be a non-negative value")

        object.__setattr__(self, "num_analysis_rays", num_analysis_rays)
        object.__setattr__(self, "num_layout_rays", num_layout_rays)
        object.__setattr__(self, "power", power)
        object.__setattr__(self, "wave_number", wave_number)


T_SourceObjData = TypeVar("T_SourceObjData", bound=SourceObjectData, covariant=True, default=SourceObjectData)


class SourceObject(NscObject[T_SourceObjData], abc.ABC):
    """Abstract base type for a non-sequential mode source object."""

    data_class_type = SourceObjectData

    _api_data_name = "IObjectSources"

    _param_metadata = {
        **NscObject._param_metadata,
        "num_analysis_rays": _ParameterInfo(NumRaysParameter, "TheData.NumberOfAnalysisRaysCell", rays_type="analysis"),
        "num_layout_rays": _ParameterInfo(NumRaysParameter, "TheData.NumberOfLayoutRaysCell", rays_type="layout"),
        "power": _ParameterInfo(PowerParameter, "TheData.PowerCell"),
        "wave_number": _ParameterInfo(WavenumberParameter, "TheData.WaveNumberCell"),
    }

    @property
    def is_detector(self):
        """Return false as this NSC object is not of detector type."""
        return False

    @property
    def is_source(self):
        """Return true as this NSC object is of source type."""
        return True

    @property
    def num_analysis_rays(self) -> NumRaysParameter:
        """Number of analysis rays that the source will produce."""
        return self._num_analysis_rays

    @num_analysis_rays.setter
    def num_analysis_rays(self, value: int):
        self._num_analysis_rays.value = value

    @property
    def num_layout_rays(self) -> NumRaysParameter:
        """Number of layout rays that the source will produce."""
        return self._num_layout_rays

    @num_layout_rays.setter
    def num_layout_rays(self, value: int):
        self._num_layout_rays.value = value

    @property
    def power(self) -> PowerParameter:
        """Total power of the source."""
        return self._power

    @power.setter
    def power(self, value: ConvertableToRealScalarQuantityTy):
        self._power.value = value

    @property
    def wave_number(self) -> WavenumberParameter:
        """Number of the wave source will produce (or zero for randomized polychromatic)."""
        return self._wave_number

    @wave_number.setter
    def wave_number(self, value: int):
        self._wave_number.value = value
