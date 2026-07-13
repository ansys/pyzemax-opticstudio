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

"""Thickness parameter solver classes."""

from pathlib import Path
from typing import TYPE_CHECKING, Literal, Union, overload

from pint.facets.plain import PlainQuantity

from ...enums.parameters import ParameterSolveType
from ...utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealValueOrQuantityTy
from .base import (
    CommonParameterSolver,
    ParameterSolveResults,
)

if TYPE_CHECKING:
    from ...surfaces.surface import Surface
    from ..base import NumericParameter


class ThicknessParameterSolver(CommonParameterSolver[PlainQuantity[float]]):
    """A parameter solver for thickness parameters on sequential surfaces."""

    _nominally_supported_solve_types = CommonParameterSolver._nominally_supported_solve_types + (
        ParameterSolveType.MarginalRayHeight,
        ParameterSolveType.ChiefRayHeight,
        ParameterSolveType.EdgeThickness,
        ParameterSolveType.OpticalPathDifference,
        ParameterSolveType.Position,
        ParameterSolveType.Compensator,
        ParameterSolveType.CenterOfCurvature,
        ParameterSolveType.PupilPosition,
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
        offset: ConvertableToRealScalarQuantityTy | None = ...,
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
        solve_type: Literal[ParameterSolveType.MarginalRayHeight, "MarginalRayHeight"],
        *,
        height: ConvertableToRealScalarQuantityTy | None = ...,
        pupil_zone: float | None = ...,
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal[ParameterSolveType.ChiefRayHeight, "ChiefRayHeight"],
        *,
        height: ConvertableToRealScalarQuantityTy | None = ...,
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal[ParameterSolveType.EdgeThickness, "EdgeThickness"],
        *,
        thickness: ConvertableToRealScalarQuantityTy | None = ...,
        radial_height: ConvertableToRealScalarQuantityTy | None = ...,
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal[ParameterSolveType.OpticalPathDifference, "opd", "OpticalPathDifference"],
        *,
        opd: RealValueOrQuantityTy | None = ...,
        pupil_zone: float | None = ...,
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal[ParameterSolveType.Position, "position"],
        *,
        from_surf: Union["Surface", str, int] = ...,
        distance: ConvertableToRealScalarQuantityTy | None = ...,
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal[ParameterSolveType.Compensator, "compensator"],
        *,
        ref_surf: Union["Surface", str, int] = ...,
        distance_sum: ConvertableToRealScalarQuantityTy | None = ...,
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal[ParameterSolveType.CenterOfCurvature, "CenterOfCurvature"],
        *,
        ref_surf: Union["Surface", str, int] = ...,
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload
    def solve(self, solve_type: Literal[ParameterSolveType.PupilPosition, "PupilPosition"]) -> ParameterSolveResults[PlainQuantity[float]]: ... # noqa: E501
    # fmt: on

    def solve(  # pyright: ignore[reportIncompatibleMethodOverride]
        self, solve_type: ParameterSolveType | str, **kwargs
    ):
        """Solve the thickness parameter."""
        return super().solve(solve_type, **kwargs)

    def marginal_ray_height(
        self,
        height: ConvertableToRealScalarQuantityTy = 0.0,
        pupil_zone: float = 0.0,
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the thickness parameter to achieve a specified marginal ray height."""
        return self.solve(ParameterSolveType.MarginalRayHeight, height=height, pupil_zone=pupil_zone)

    def chief_ray_height(
        self,
        height: ConvertableToRealScalarQuantityTy = 0.0,
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the thickness parameter to achieve a specified chief ray height."""
        return self.solve(ParameterSolveType.ChiefRayHeight, height=height)

    def edge_thickness(
        self,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        radial_height: ConvertableToRealScalarQuantityTy = 0.0,
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the thickness parameter to achieve a specified edge thickness."""
        return self.solve(ParameterSolveType.EdgeThickness, thickness=thickness, radial_height=radial_height)

    def optical_path_difference(
        self,
        opd: RealValueOrQuantityTy = 0.0,
        pupil_zone: float = 1.0,
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the thickness parameter to achieve a specified optical path difference."""
        return self.solve(ParameterSolveType.OpticalPathDifference, opd=opd, pupil_zone=pupil_zone)

    def position(
        self,
        from_surf: Union["Surface", str, int],
        distance: ConvertableToRealScalarQuantityTy = 0.0,
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the thickness parameter to achieve a specified distance from another surface."""
        return self.solve(ParameterSolveType.Position, from_surf=from_surf, distance=distance)

    def compensator(
        self,
        ref_surf: Union["Surface", str, int],
        distance_sum: ConvertableToRealScalarQuantityTy = 0.0,
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the thickness parameter to achieve a specified sum of distances to another surface."""
        return self.solve(ParameterSolveType.Compensator, ref_surf=ref_surf, distance_sum=distance_sum)

    def center_of_curvature(
        self,
        ref_surf: Union["Surface", str, int],
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the thickness parameter to make the vertex lie at the center of curvature of another surface."""
        return self.solve(ParameterSolveType.CenterOfCurvature, ref_surf=ref_surf)

    def pupil_position(self) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the thickness parameter to make the surface lie at the pupil plane."""
        return self.solve(ParameterSolveType.PupilPosition)
