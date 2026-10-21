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

"""Material parameter solver settings."""

from dataclasses import dataclass
import logging
from typing import TYPE_CHECKING, Optional, Union

from ....enums.parameters import ParameterSolveType
from ....env import logdetail
from ....utilities.refs import get_owning_opsys
from ...base import DimensionlessFloatParameter, _ParameterInfo
from .base import (
    BaseParameterSolveSettings,
    BaseParameterSolveSettingsData,
    _SolverParameterMixin,
)

if TYPE_CHECKING:
    from ....sysdata.materials import MaterialCatalog

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class MaterialModelParameterSolveSettingsData(BaseParameterSolveSettingsData):
    """Data class for material model parameter solve settings."""

    _solve_type = ParameterSolveType.MaterialModel

    nd: float | None = None
    """The target refractive index at the d-line for the material model solve."""
    vd: float | None = None
    """The target Abbe number at the d-line for the material model solve."""
    dpgf: float | None = None
    """The target partial dispersion (dPgF) for the material model solve."""

    _name_formatter = {
        **BaseParameterSolveSettingsData._name_formatter,
        "nd": "Refractive Index (Nd)",
        "vd": "Abbe Number (Vd)",
        "dpgf": "Partial Dispersion (dPgF)",
    }


class MaterialModelIndexNdSolveParameter(_SolverParameterMixin, DimensionlessFloatParameter):
    """A parameter representing the refractive index to solve for when solving for a material model."""

    _name = "Nd Target"

    _static_cell_proxy_attr = "IndexNd"


class MaterialModelIndexVdSolveParameter(_SolverParameterMixin, DimensionlessFloatParameter):
    """A parameter representing the Abbe number to solve for when solving for a material model."""

    _name = "Vd Target"

    _static_cell_proxy_attr = "AbbeVd"


class MaterialModelIndexDpgfSolveParameter(_SolverParameterMixin, DimensionlessFloatParameter):
    """A parameter representing the partial dispersion to solve for when solving for a material model."""

    _name = "dPgF Target"

    _static_cell_proxy_attr = "dPgF"


class MaterialModelParameterSolveSettings(BaseParameterSolveSettings[MaterialModelParameterSolveSettingsData]):
    """Settings for solving for a material parameter by modeling it based on provided nd, vd, and dpgf values."""

    data_class_type = MaterialModelParameterSolveSettingsData

    _param_metadata = {
        **BaseParameterSolveSettings._param_metadata,
        "nd": _ParameterInfo(MaterialModelIndexNdSolveParameter),
        "vd": _ParameterInfo(MaterialModelIndexVdSolveParameter),
        "dpgf": _ParameterInfo(MaterialModelIndexDpgfSolveParameter),
    }

    @property
    def nd(self) -> MaterialModelIndexNdSolveParameter:
        """The parameter representing the target refractive index."""
        return self._nd

    @nd.setter
    def nd(self, value: float | None):
        if value is None:
            self._nd.value = 0.0
            self.TheSolveData.VaryIndex = True
        else:
            self._nd.value = value
            self.TheSolveData.VaryIndex = False

        if not self.is_new:
            self._set_solve_data(self.TheSolveData)

    @property
    def vd(self) -> MaterialModelIndexVdSolveParameter:
        """The parameter representing the target Abbe number."""
        return self._vd

    @vd.setter
    def vd(self, value: float | None):
        if value is None:
            self._vd.value = 0.0
            self.TheSolveData.VaryAbbe = True
        else:
            self._vd.value = value
            self.TheSolveData.VaryAbbe = False

        if not self.is_new:
            self._set_solve_data(self.TheSolveData)

    @property
    def dpgf(self) -> MaterialModelIndexDpgfSolveParameter:
        """The parameter representing the target partial dispersion."""
        return self._dpgf

    @dpgf.setter
    def dpgf(self, value: float | None):
        if value is None:
            self._dpgf.value = 0.0
            self.TheSolveData.VarydPgf = True
        else:
            self._dpgf.value = value
            self.TheSolveData.VarydPgf = False

        if not self.is_new:
            self._set_solve_data(self.TheSolveData)


@dataclass(init=False, frozen=True)
class MaterialSubstituteParameterSolveSettingsData(BaseParameterSolveSettingsData):
    """Data class for material substitute parameter solve settings."""

    _solve_type = ParameterSolveType.MaterialSubstitute

    catalog: Optional["MaterialCatalog"] = None
    """The material catalog to search when substituting materials."""

    _value_formatter = {
        **BaseParameterSolveSettingsData._value_formatter,
        "catalog": lambda cat: cat.name if cat is not None else "All Available Catalogs",
    }

    def __init__(self, catalog: Optional[Union["MaterialCatalog", str]] = None):
        """Initialize the data class.

        Parameters
        ----------
        catalog : :class:`.MaterialCatalog` | str | None
            The material catalog to search when substituting materials.
        """
        if isinstance(catalog, str):
            catalog = get_owning_opsys(self).system_data.material_catalogs[catalog]
        object.__setattr__(self, "catalog", catalog)


class MaterialSubstituteParameterSolveSettings(
    BaseParameterSolveSettings[MaterialSubstituteParameterSolveSettingsData]
):
    """Settings for solving for a material parameter by substituting materials from a catalog until a match is found."""

    data_class_type = MaterialSubstituteParameterSolveSettingsData

    @property
    def catalog(self) -> Optional["MaterialCatalog"]:
        """The material catalog to search when substituting materials."""
        if cat := str(self.TheSolveData.Catalog).strip():
            return get_owning_opsys(self).system_data.material_catalogs[cat]
        return None

    @catalog.setter
    def catalog(self, value: Optional[Union["MaterialCatalog", str]]):
        if isinstance(value, str):
            value = get_owning_opsys(self).system_data.material_catalogs[value]

        self.TheSolveData.Catalog = value.name if value is not None else str()

        if not self.is_new:
            if self._set_solve_data(self.TheSolveData):
                logdetail(
                    logger,
                    "Set material substitute solve catalog, on '%s', to: '%s'.",
                    self.name,
                    value.name if value is not None else "All Available Catalogs",
                )
            else:
                raise RuntimeError(
                    f"Failed to set material substitute solve catalog, on '{self.name}', "
                    f"to '{value.name if value is not None else 'All Available Catalogs'}'."
                )


@dataclass(frozen=True)
class MaterialOffsetParameterSolveSettingsData(BaseParameterSolveSettingsData):
    """Data class for material offset parameter solve settings."""

    _solve_type = ParameterSolveType.MaterialOffset

    nd_offset: float = 0.0
    """The offset to apply to the refractive index (Nd) of the current material."""
    vd_offset: float = 0.0
    """The offset to apply to the Abbe number (Vd) of the current material."""

    _name_formatter = {
        **BaseParameterSolveSettingsData._name_formatter,
        "nd_offset": "Refractive Index Offset (\u0394 Nd)",
        "vd_offset": "Abbe Number Offset (\u0394 Vd)",
    }


class MaterialOffsetIndexNdSolveParameter(_SolverParameterMixin, DimensionlessFloatParameter):
    """A parameter representing the refractive index offset to solve for when solving for a material offset."""

    _name = "\u0394 Nd Target"

    _static_cell_proxy_attr = "NdOffset"


class MaterialOffsetIndexVdSolveParameter(_SolverParameterMixin, DimensionlessFloatParameter):
    """A parameter representing the Abbe number offset to solve for when solving for a material offset."""

    _name = "\u0394 Vd Target"

    _static_cell_proxy_attr = "VdOffset"


class MaterialOffsetParameterSolveSettings(BaseParameterSolveSettings[MaterialOffsetParameterSolveSettingsData]):
    """Settings for solving for a material parameter by applying offsets to the current material's nd and vd values."""

    data_class_type = MaterialOffsetParameterSolveSettingsData

    @property
    def nd_offset(self) -> MaterialOffsetIndexNdSolveParameter:
        """The parameter representing the target refractive index offset."""
        return self._nd_offset

    @nd_offset.setter
    def nd_offset(self, value: float):
        self._nd_offset.value = value

    @property
    def vd_offset(self) -> MaterialOffsetIndexVdSolveParameter:
        """The parameter representing the target Abbe number offset."""
        return self._vd_offset

    @vd_offset.setter
    def vd_offset(self, value: float):
        self._vd_offset.value = value
