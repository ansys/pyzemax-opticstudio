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
        """Solve the curvature parameter to achieve a specified marginal ray angle.

        Parameters
        ----------
        angle : :class:`pint.Quantity` | float | int | str
            The desired marginal ray angle.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0.0.

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of solving for the specified marginal ray angle.
        """
        return self.solve(ParameterSolveType.MarginalRayAngle, angle=angle)

    def chief_ray_angle(
        self,
        angle: ConvertableToRealScalarQuantityTy = 0.0,
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the curvature parameter to achieve a specified chief ray angle.

        Parameters
        ----------
        angle : :class:`pint.Quantity` | float | int | str
            The desired chief ray angle.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0.0.

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of solving for the specified chief ray angle.
        """
        return self.solve(ParameterSolveType.ChiefRayAngle, angle=angle)

    def marginal_ray_normal(self) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the curvature parameter to make the marginal ray normal to the surface.

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of solving for the marginal ray normal condition.
        """
        return self.solve(ParameterSolveType.MarginalRayNormal)

    def chief_ray_normal(self) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the curvature parameter to make the chief ray normal to the surface.

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of solving for the chief ray normal condition.
        """
        return self.solve(ParameterSolveType.ChiefRayNormal)

    def aplanatic(self) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the curvature parameter to make the surface aplanatic.

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of solving for the aplanatic condition.
        """
        return self.solve(ParameterSolveType.Aplanatic)

    def conserve_power(
        self,
        power: ConvertableToRealScalarQuantityTy = 0.0,
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the curvature parameter to achieve a specified element power.

        Parameters
        ----------
        power : :class:`pint.Quantity` | float | int | str
            The desired element power.

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`
            of the optical system associated with this parameter.

            Default: 0.0.

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of solving for the specified element power.
        """
        return self.solve(ParameterSolveType.ElementPower, power=power)

    def concentric_to_surface(
        self,
        surf: Union["Surface", str, int],
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the curvature parameter to make the surface concentric with another surface.

        Parameters
        ----------
        surf : :class:`.Surface` | str | int
            The reference surface to make concentric with.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of solving for the concentric condition with the specified surface.
        """
        return self.solve(ParameterSolveType.ConcentricSurface, surf=surf)

    def concentric_with_radius(
        self,
        surf: Union["Surface", str, int],
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the curvature parameter to make the surface concentric with another surface at a specified radius.

        Parameters
        ----------
        surf : :class:`.Surface` | str | int
            The reference surface to make concentric with at the specified radius.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of solving for the concentric condition with the specified surface at the specified radius.
        """
        return self.solve(ParameterSolveType.ConcentricRadius, surf=surf)

    def f_number(
        self,
        f_number: float = 1.0,
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the curvature parameter to achieve a specified f/#.

        Parameters
        ----------
        f_number : float
            The desired f/#.

            Default: 1.0.

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of solving for the specified f/#.
        """
        return self.solve(ParameterSolveType.FNumber, f_number=f_number)
