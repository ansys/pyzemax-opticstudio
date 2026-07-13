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
    from ..base import NumericParameter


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
        pickup_param: "NumericParameter" = ...,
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
        """Make the parameter fixed."""
        return self.solve(ParameterSolveType.Fixed)

    def pickup_from(
        self,
        from_param: "NumericParameter",
        scale_factor: float = 1.0,
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Pickup the clear semi-diameter parameter value from another numeric parameter."""
        return self.solve("pickup", pickup_param=from_param, scale_factor=scale_factor)

    def apply_macro(self, macro_file: Path | str) -> ParameterSolveResults[PlainQuantity[float]]:
        """Apply a ZPL macro to the parameter."""
        return self.solve(ParameterSolveType.ZPLMacro, filename=macro_file)

    def automatic(self) -> ParameterSolveResults[PlainQuantity[float]]:
        """Automatically solve the clear semi-diameter parameter."""
        return self.solve(ParameterSolveType.Automatic)

    def maximum(self) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the clear semi-diameter parameter to the maximum auto value across all configurations."""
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
        pickup_param: "NumericParameter" = ...,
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
        """Make the parameter fixed."""
        return self.solve(ParameterSolveType.Fixed)

    def pickup_from(
        self,
        from_param: "NumericParameter",
        scale_factor: float = 1.0,
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Pickup the clear semi-diameter parameter value from another numeric parameter."""
        return self.solve("pickup", pickup_param=from_param, scale_factor=scale_factor)

    def apply_macro(self, macro_file: Path | str) -> ParameterSolveResults[PlainQuantity[float]]:
        """Apply a ZPL macro to the parameter."""
        return self.solve(ParameterSolveType.ZPLMacro, filename=macro_file)

    def automatic(self) -> ParameterSolveResults[PlainQuantity[float]]:
        """Automatically solve the clear semi-diameter parameter."""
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
        pickup_param: "NumericParameter" = ...,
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
        """Make the parameter fixed."""
        return self.solve(ParameterSolveType.Fixed)

    def pickup_from(
        self,
        from_param: "NumericParameter",
        scale_factor: float = 1.0,
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Pickup the clear semi-diameter parameter value from another numeric parameter."""
        return self.solve("pickup", pickup_param=from_param, scale_factor=scale_factor)

    def apply_macro(self, macro_file: Path | str) -> ParameterSolveResults[PlainQuantity[float]]:
        """Apply a ZPL macro to the parameter."""
        return self.solve(ParameterSolveType.ZPLMacro, filename=macro_file)
