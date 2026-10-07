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

"""Material parameter solver classes."""

from typing import TYPE_CHECKING, Literal, Optional, Union, overload

from ...enums.parameters import ParameterSolveType
from .base import (
    BaseParameterSolver,
    ParameterSolveResults,
)

if TYPE_CHECKING:
    from ...sysdata.materials import MaterialCatalog
    from ..material import MaterialParameter


class MaterialParameterSolver(BaseParameterSolver[str]):
    """A parameter solver for material parameters."""

    _nominally_supported_solve_types = BaseParameterSolver._nominally_supported_solve_types + (
        ParameterSolveType.Fixed,
        ParameterSolveType.MaterialModel,
        ParameterSolveType.MaterialSubstitute,
        ParameterSolveType.SurfacePickup,
        ParameterSolveType.ObjectPickup,
        ParameterSolveType.MaterialOffset,
    )

    # fmt: off
    @overload
    def solve(self, solve_type: Literal[ParameterSolveType.Fixed, "Fixed"]) -> ParameterSolveResults[str]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal[ParameterSolveType.MaterialModel, "MaterialModel"],
        *,
        nd: float | None = ...,
        vd: float | None = ...,
        dpgf: float | None = ...,
    ) -> ParameterSolveResults[str]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal[ParameterSolveType.MaterialSubstitute, "MaterialSubstitute"],
        *,
        catalog: Optional[Union["MaterialCatalog", str]] = ...,
    ) -> ParameterSolveResults[str]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal[
            ParameterSolveType.SurfacePickup,
            ParameterSolveType.ObjectPickup,
            "Pickup",
            "pickup",
            "SurfacePickup",
            "ObjectPickup",
        ],
        *,
        pickup_param: "MaterialParameter" = ...,
    ) -> ParameterSolveResults[str]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal[ParameterSolveType.MaterialOffset, "MaterialOffset"],
        *,
        nd_offset: float | None = ...,
        vd_offset: float | None = ...,
    ) -> ParameterSolveResults[str]: ...
    # fmt: on

    def solve(self, solve_type: ParameterSolveType | str, **kwargs):
        """Solve the material parameter."""
        return super().solve(solve_type, **kwargs)

    def make_fixed(self) -> ParameterSolveResults[str]:
        """Make the parameter fixed.

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of making the parameter fixed.
        """
        return self.solve(ParameterSolveType.Fixed)

    def pickup_from(self, from_param: "MaterialParameter") -> ParameterSolveResults[str]:
        """Pickup the material parameter value from another material parameter.

        Parameters
        ----------
        from_param : :class:`.MaterialParameter`
            The material parameter to pickup the value from.

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of picking up the material parameter value from the specified parameter.
        """
        return self.solve("Pickup", pickup_param=from_param)

    def model(
        self,
        nd: float | None = None,
        vd: float | None = None,
        dpgf: float | None = None,
    ) -> ParameterSolveResults[str]:
        """Solve the material parameter with a model glass.

        Parameters
        ----------
        nd : float | None
            The desired refractive index at the d-line for the model glass.

        vd : float | None
            The desired Abbe number at the d-line for the model glass.

        dpgf : float | None
            The desired partial dispersion for the model glass.

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of solving for the model glass with the specified parameters.
        """
        return self.solve(ParameterSolveType.MaterialModel, nd=nd, vd=vd, dpgf=dpgf)

    def substitute(
        self,
        catalog: Optional[Union["MaterialCatalog", str]] = None,
    ) -> ParameterSolveResults[str]:
        """Solve the material parameter by substituting a different catalog material.

        Parameters
        ----------
        catalog : :class:`.MaterialCatalog` | str | None
            The catalog, or name of the catalog, to use for the substitution.

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of solving for the substituted catalog material.
        """
        return self.solve(ParameterSolveType.MaterialSubstitute, catalog=catalog)

    def offset(
        self,
        nd_offset: float = 0.0,
        vd_offset: float = 0.0,
    ) -> ParameterSolveResults[str]:
        """Solve the material parameter by applying an offset to the current nd and vd.

        Parameters
        ----------
        nd_offset : float
            The offset to apply to the current refractive index at the d-line.

            Default: 0.0

        vd_offset : float
            The offset to apply to the current Abbe number at the d-line.

            Default: 0.0

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of solving for the material parameter with the specified offsets.
        """
        return self.solve(ParameterSolveType.MaterialOffset, nd_offset=nd_offset, vd_offset=vd_offset)
