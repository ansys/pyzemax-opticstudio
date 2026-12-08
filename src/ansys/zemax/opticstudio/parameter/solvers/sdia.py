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

"""Semi-diameter parameter solver classes."""

from pathlib import Path
from typing import TYPE_CHECKING, Literal, overload

from pint.facets.plain import PlainQuantity

from ...enums.parameters import ParameterSolveType
from .base import (
    BaseParameterSolver,
    ParameterSolveResults,
)

if TYPE_CHECKING:
    from ..base import NumericParameter, T_NumericValueType


class ClearSDIAParameterSolver(BaseParameterSolver[PlainQuantity[float]]):
    """A parameter solver for the clear semi-diameter (SDIA) parameter on sequential surfaces."""

    _nominally_supported_solve_types = BaseParameterSolver._nominally_supported_solve_types + (
        ParameterSolveType.Fixed,
        ParameterSolveType.SurfacePickup,
        ParameterSolveType.ZPLMacro,
        ParameterSolveType.Automatic,
        ParameterSolveType.Maximum,
    )

    # fmt: off
    @overload
    def solve(self, solve_type: Literal[ParameterSolveType.Fixed, "Fixed"]) -> ParameterSolveResults[PlainQuantity[float]]: ... # noqa: E501
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal[ParameterSolveType.SurfacePickup, "Pickup", "pickup", "SurfacePickup"],
        *,
        pickup_param: "NumericParameter[T_NumericValueType]" = ...,
        scale_factor: float | None = ...,
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal[ParameterSolveType.ZPLMacro, "ZPLMacro", "ZPL", "Macro", "zpl", "macro"],
        *,
        filename: Path | str = ...,
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload
    def solve(self, solve_type: Literal[ParameterSolveType.Automatic, "Automatic"]) -> ParameterSolveResults[PlainQuantity[float]]: ... # noqa: E501
    @overload
    def solve(self, solve_type: Literal[ParameterSolveType.Maximum, "Maximum"]) -> ParameterSolveResults[PlainQuantity[float]]: ... # noqa: E501
    # fmt: on

    def solve(self, solve_type: ParameterSolveType | str, **kwargs):
        """Solve the clear semi-diameter parameter."""
        return super().solve(solve_type, **kwargs)

    def make_fixed(self) -> ParameterSolveResults[PlainQuantity[float]]:
        """Make the parameter fixed.

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of making the parameter fixed.
        """
        return self.solve(ParameterSolveType.Fixed)

    def pickup_from(
        self,
        from_param: "NumericParameter[T_NumericValueType]",
        scale_factor: float = 1.0,
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Pickup the clear semi-diameter parameter value from another numeric parameter.

        Parameters
        ----------
        from_param : :class:`.NumericParameter`
            The numeric parameter to pickup the value from.

        scale_factor : float
            The scale factor to apply when picking up the value.

            Default: 1.0

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of picking up the clear semi-diameter parameter value from the specified parameter.
        """
        return self.solve("pickup", pickup_param=from_param, scale_factor=scale_factor)

    def apply_macro(self, macro_file: Path | str) -> ParameterSolveResults[PlainQuantity[float]]:
        """Apply a ZPL macro to the parameter.

        Parameters
        ----------
        macro_file : pathlib.Path | str
            The path to the ZPL macro file to apply.

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of applying the ZPL macro.
        """
        return self.solve(ParameterSolveType.ZPLMacro, filename=macro_file)

    def automatic(self) -> ParameterSolveResults[PlainQuantity[float]]:
        """Automatically solve the clear semi-diameter parameter.

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of automatically solving the clear semi-diameter parameter.
        """
        return self.solve(ParameterSolveType.Automatic)

    def maximum(self) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the clear semi-diameter parameter to the maximum auto value across all configurations.

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of solving the clear semi-diameter parameter to the maximum auto value.
        """
        return self.solve(ParameterSolveType.Maximum)


class MechanicalSDIAParameterSolver(BaseParameterSolver[PlainQuantity[float]]):
    """A parameter solver for the mechanical semi-diameter (SDIA) parameter on sequential surfaces."""

    _nominally_supported_solve_types = BaseParameterSolver._nominally_supported_solve_types + (
        ParameterSolveType.Fixed,
        ParameterSolveType.SurfacePickup,
        ParameterSolveType.ZPLMacro,
        ParameterSolveType.Automatic,
    )

    # fmt: off
    @overload
    def solve(self, solve_type: Literal[ParameterSolveType.Fixed, "Fixed"]) -> ParameterSolveResults[PlainQuantity[float]]: ... # noqa: E501
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal[ParameterSolveType.SurfacePickup, "Pickup", "pickup", "SurfacePickup"],
        *,
        pickup_param: "NumericParameter[T_NumericValueType]" = ...,
        scale_factor: float | None = ...,
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal[ParameterSolveType.ZPLMacro, "ZPLMacro", "ZPL", "Macro", "zpl", "macro"],
        *,
        filename: Path | str = ...,
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload
    def solve(self, solve_type: Literal[ParameterSolveType.Automatic, "Automatic"]) -> ParameterSolveResults[PlainQuantity[float]]: ... # noqa: E501
    # fmt: on

    def solve(self, solve_type: ParameterSolveType | str, **kwargs):
        """Solve the clear semi-diameter parameter."""
        return super().solve(solve_type, **kwargs)

    def make_fixed(self) -> ParameterSolveResults[PlainQuantity[float]]:
        """Make the parameter fixed.

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of making the parameter fixed.
        """
        return self.solve(ParameterSolveType.Fixed)

    def pickup_from(
        self,
        from_param: "NumericParameter[T_NumericValueType]",
        scale_factor: float = 1.0,
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Pickup the mechanical semi-diameter parameter value from another numeric parameter.

        Parameters
        ----------
        from_param : :class:`.NumericParameter`
            The numeric parameter to pickup the value from.

        scale_factor : float
            The scale factor to apply when picking up the value.

            Default: 1.0

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of picking up the mechanical semi-diameter parameter value from the specified parameter.
        """
        return self.solve("pickup", pickup_param=from_param, scale_factor=scale_factor)

    def apply_macro(self, macro_file: Path | str) -> ParameterSolveResults[PlainQuantity[float]]:
        """Apply a ZPL macro to the parameter.

        Parameters
        ----------
        macro_file : pathlib.Path | str
            The path to the ZPL macro file to apply.

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of applying the ZPL macro.
        """
        return self.solve(ParameterSolveType.ZPLMacro, filename=macro_file)

    def automatic(self) -> ParameterSolveResults[PlainQuantity[float]]:
        """Automatically solve the mechanical semi-diameter parameter.

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of automatically solving the mechanical semi-diameter parameter.
        """
        return self.solve(ParameterSolveType.Automatic)


class ChipZoneParameterSolver(BaseParameterSolver[PlainQuantity[float]]):
    """A parameter solver for the chip zone parameter on sequential surfaces."""

    _nominally_supported_solve_types = BaseParameterSolver._nominally_supported_solve_types + (
        ParameterSolveType.Fixed,
        ParameterSolveType.SurfacePickup,
        ParameterSolveType.ZPLMacro,
    )

    # fmt: off
    @overload
    def solve(self, solve_type: Literal[ParameterSolveType.Fixed, "Fixed"]) -> ParameterSolveResults[PlainQuantity[float]]: ... # noqa: E501
    @overload # noqa: E301
    def solve(
        self,
        solve_type:  Literal[ParameterSolveType.SurfacePickup, "Pickup", "pickup", "SurfacePickup"],
        *,
        pickup_param: "NumericParameter[T_NumericValueType]" = ...,
        scale_factor: float | None = ...,
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal[ParameterSolveType.ZPLMacro, "ZPLMacro", "ZPL", "Macro", "zpl", "macro"],
        *,
        filename: Path | str = ...,
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    # fmt: on

    def solve(self, solve_type: ParameterSolveType | str, **kwargs):
        """Solve the chip zone parameter."""
        return super().solve(solve_type, **kwargs)

    def make_fixed(self) -> ParameterSolveResults[PlainQuantity[float]]:
        """Make the parameter fixed.

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of making the parameter fixed.
        """
        return self.solve(ParameterSolveType.Fixed)

    def pickup_from(
        self,
        from_param: "NumericParameter[T_NumericValueType]",
        scale_factor: float = 1.0,
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Pickup the chip zone semi-diameter parameter value from another numeric parameter.

        Parameters
        ----------
        from_param : :class:`.NumericParameter`
            The numeric parameter to pickup the value from.

        scale_factor : float
            The scale factor to apply when picking up the value.

            Default: 1.0

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of picking up the chip zone semi-diameter parameter value from the specified parameter.
        """
        return self.solve("pickup", pickup_param=from_param, scale_factor=scale_factor)

    def apply_macro(self, macro_file: Path | str) -> ParameterSolveResults[PlainQuantity[float]]:
        """Apply a ZPL macro to the parameter.

        Parameters
        ----------
        macro_file : pathlib.Path | str
            The path to the ZPL macro file to apply.

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of applying the ZPL macro.
        """
        return self.solve(ParameterSolveType.ZPLMacro, filename=macro_file)
