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

"""Curvature related parameter solver classes."""

from pathlib import Path
from typing import TYPE_CHECKING, Literal, Union, overload

from pint.facets.plain import PlainQuantity

from ...enums.parameters import ParameterSolveType
from ...utilities._type_aliases import ConvertableToRealScalarQuantityTy
from .base import (
    CommonParameterSolver,
    ParameterSolveResults,
)

if TYPE_CHECKING:
    from ...surfaces.surface import Surface
    from ..base import NumericParameter


class SeqCurvatureParameterSolver(CommonParameterSolver[PlainQuantity[float]]):
    """A parameter solver for curvature parameters on sequential surfaces."""

    _nominally_supported_solve_types = CommonParameterSolver._nominally_supported_solve_types + (
        ParameterSolveType.MarginalRayAngle,
        ParameterSolveType.ChiefRayAngle,
        ParameterSolveType.MarginalRayNormal,
        ParameterSolveType.ChiefRayNormal,
        ParameterSolveType.Aplanatic,
        ParameterSolveType.ElementPower,
        ParameterSolveType.ConcentricSurface,
        ParameterSolveType.ConcentricRadius,
        ParameterSolveType.FNumber,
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
        scale_factor: float | None = ...,
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal[ParameterSolveType.ZPLMacro, "ZPLMacro", "ZPL", "Macro", "zpl", "macro"],
        *,
        filename: Path | str = ...,
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal[ParameterSolveType.MarginalRayAngle, "MarginalRayAngle"],
        *,
        angle: ConvertableToRealScalarQuantityTy = ...,
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal[ParameterSolveType.ChiefRayAngle, "ChiefRayAngle"],
        *,
        angle: ConvertableToRealScalarQuantityTy = ...,
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload
    def solve(self, solve_type: Literal[ParameterSolveType.MarginalRayNormal, "MarginalRayNormal"]) -> ParameterSolveResults[PlainQuantity[float]]: ... # noqa: E501
    @overload
    def solve(self, solve_type: Literal[ParameterSolveType.ChiefRayNormal, "ChiefRayNormal"]) -> ParameterSolveResults[PlainQuantity[float]]: ... # noqa: E501
    @overload
    def solve(self, solve_type: Literal[ParameterSolveType.Aplanatic, "Aplanatic"]) -> ParameterSolveResults[PlainQuantity[float]]: ... # noqa: E501
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal[ParameterSolveType.ElementPower, "ElementPower"],
        *,
        power: ConvertableToRealScalarQuantityTy = ...,
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal[ParameterSolveType.ConcentricSurface, "ConcentricSurface"],
        *,
        surf: Union["Surface", str, int] = ...,
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal[ParameterSolveType.ConcentricRadius, "ConcentricRadius"],
        *,
        surf: Union["Surface", str, int] = ...,
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal[ParameterSolveType.FNumber, "F/#", "f/#", "FNumber"],
        *,
        f_number: float = ...,
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    # fmt: on

    def solve(  # pyright: ignore[reportIncompatibleMethodOverride]
        self, solve_type: ParameterSolveType | str, **kwargs
    ):
        """Solve the curvature parameter."""
        return super().solve(solve_type, **kwargs)

    def marginal_ray_angle(
        self,
        angle: ConvertableToRealScalarQuantityTy = 0.0,
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the curvature parameter to achieve a specified marginal ray angle."""
        return self.solve(ParameterSolveType.MarginalRayAngle, angle=angle)

    def chief_ray_angle(
        self,
        angle: ConvertableToRealScalarQuantityTy = 0.0,
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the curvature parameter to achieve a specified chief ray angle."""
        return self.solve(ParameterSolveType.ChiefRayAngle, angle=angle)

    def marginal_ray_normal(self) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the curvature parameter to make the marginal ray normal to the surface."""
        return self.solve(ParameterSolveType.MarginalRayNormal)

    def chief_ray_normal(self) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the curvature parameter to make the chief ray normal to the surface."""
        return self.solve(ParameterSolveType.ChiefRayNormal)

    def aplanatic(self) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the curvature parameter to make the surface aplanatic."""
        return self.solve(ParameterSolveType.Aplanatic)

    def conserve_power(
        self,
        power: ConvertableToRealScalarQuantityTy = 0.0,
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the curvature parameter to achieve a specified element power."""
        return self.solve(ParameterSolveType.ElementPower, power=power)

    def concentric_to_surface(
        self,
        surf: Union["Surface", str, int],
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the curvature parameter to make the surface concentric with another surface."""
        return self.solve(ParameterSolveType.ConcentricSurface, surf=surf)

    def concentric_with_radius(
        self,
        surf: Union["Surface", str, int],
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the curvature parameter to make the surface concentric with another surface at a specified radius."""
        return self.solve(ParameterSolveType.ConcentricRadius, surf=surf)

    def f_number(
        self,
        f_number: float = 1.0,
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the curvature parameter to achieve a specified f/#."""
        return self.solve(ParameterSolveType.FNumber, f_number=f_number)
