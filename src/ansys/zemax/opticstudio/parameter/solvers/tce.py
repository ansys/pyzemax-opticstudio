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

"""TCE parameter solver classes."""

from typing import TYPE_CHECKING, Literal, overload

from pint.facets.plain import PlainQuantity

from ...enums.parameters import ParameterSolveType
from .base import (
    BaseParameterSolver,
    ParameterSolveResults,
)

if TYPE_CHECKING:
    from ..base import NumericParameter


class TCEParameterSolver(BaseParameterSolver[PlainQuantity[float]]):
    """A parameter solver for the TCE parameter on sequential surfaces."""

    _nominally_supported_solve_types = BaseParameterSolver._nominally_supported_solve_types + (
        ParameterSolveType.Fixed,
        ParameterSolveType.Variable,
        ParameterSolveType.SurfacePickup,
    )

    # fmt: off
    @overload
    def solve(self, solve_type: Literal[ParameterSolveType.Fixed, "Fixed"]) -> ParameterSolveResults[PlainQuantity[float]]: ... # noqa: E501
    @overload
    def solve(self, solve_type: Literal[ParameterSolveType.Variable, "Variable"]) -> ParameterSolveResults[PlainQuantity[float]]: ... # noqa: E501
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal[ParameterSolveType.SurfacePickup, "Pickup", "pickup", "SurfacePickup"],
        *,
        pickup_param: "NumericParameter" = ...,
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    # fmt: on

    def solve(self, solve_type: ParameterSolveType | str, **kwargs):
        """Solve the TCE parameter."""
        return super().solve(solve_type, **kwargs)

    def make_fixed(self) -> ParameterSolveResults[PlainQuantity[float]]:
        """Make the parameter fixed.

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of making the parameter fixed.
        """
        return self.solve(ParameterSolveType.Fixed)

    def make_variable(self) -> ParameterSolveResults[PlainQuantity[float]]:
        """Make the parameter variable.

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of making the parameter variable.
        """
        return self.solve(ParameterSolveType.Variable)

    def pickup_from(
        self,
        from_param: "NumericParameter",
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Pickup the TCE parameter value from another numeric parameter.

        Parameters
        ----------
        from_param : :class:`.NumericParameter`
            The numeric parameter to pickup the value from.

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of picking up the TCE parameter value from the specified parameter.
        """
        return self.solve("pickup", pickup_param=from_param)
