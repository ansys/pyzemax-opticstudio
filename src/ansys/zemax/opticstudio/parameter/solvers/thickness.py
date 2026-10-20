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
        """Solve the thickness parameter to achieve a specified marginal ray height.

        Parameters
        ----------
        height : :class:`pint.Quantity` | float | int | str
            The desired marginal ray height.

            If a value is specified without units, it is assumed to be in :attr:`.OpticalSystem.lens_units`
            of the optical system associated with this parameter.

            Default: 0.0.

        pupil_zone : float
            The pupil zone for which to solve the marginal ray height.

            Default: 0.0.

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of solving for the specified marginal ray height.
        """
        return self.solve(ParameterSolveType.MarginalRayHeight, height=height, pupil_zone=pupil_zone)

    def chief_ray_height(
        self,
        height: ConvertableToRealScalarQuantityTy = 0.0,
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the thickness parameter to achieve a specified chief ray height.

        Parameters
        ----------
        height : :class:`pint.Quantity` | float | int | str
            The desired chief ray height.

            If a value is specified without units, it is assumed to be in :attr:`.OpticalSystem.lens_units`
            of the optical system associated with this parameter.

            Default: 0.0.

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of solving for the specified chief ray height.
        """
        return self.solve(ParameterSolveType.ChiefRayHeight, height=height)

    def edge_thickness(
        self,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        radial_height: ConvertableToRealScalarQuantityTy = 0.0,
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the thickness parameter to achieve a specified edge thickness.

        Parameters
        ----------
        thickness : :class:`pint.Quantity` | float | int | str
            The desired edge thickness.

            If a value is specified without units, it is assumed to be in :attr:`.OpticalSystem.lens_units`
            of the optical system associated with this parameter.

            Default: 0.0.

        radial_height : :class:`pint.Quantity` | float | int | str
            The radial height at which to solve for the edge thickness.

            If a value is specified without units, it is assumed to be in :attr:`.OpticalSystem.lens_units`
            of the optical system associated with this parameter.

            Default: 0.0.

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of solving for the specified edge thickness.
        """
        return self.solve(ParameterSolveType.EdgeThickness, thickness=thickness, radial_height=radial_height)

    def optical_path_difference(
        self,
        opd: RealValueOrQuantityTy = 0.0,
        pupil_zone: float = 1.0,
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the thickness parameter to achieve a specified optical path difference.

        Parameters
        ----------
        opd : :class:`pint.Quantity` | float | int
            The desired optical path difference in waves (dimensionless).

            Default: 0.0.

        pupil_zone : float
            The pupil zone at which to solve for the optical path difference.

            Default: 1.0.

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of solving for the specified optical path difference.
        """
        return self.solve(ParameterSolveType.OpticalPathDifference, opd=opd, pupil_zone=pupil_zone)

    def position(
        self,
        from_surf: Union["Surface", str, int],
        distance: ConvertableToRealScalarQuantityTy = 0.0,
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the thickness parameter to achieve a specified distance from another surface.

        Parameters
        ----------
        from_surf : :class:`.Surface` | str | int
            The reference surface from which to measure the distance.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

        distance : :class:`pint.Quantity` | float | int | str
            The desired distance from the reference surface.

            If a value is specified without units, it is assumed to be in :attr:`.OpticalSystem.lens_units`
            of the optical system associated with this parameter.

            Default: 0.0.

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of solving for the specified distance from the reference surface.
        """
        return self.solve(ParameterSolveType.Position, from_surf=from_surf, distance=distance)

    def compensator(
        self,
        ref_surf: Union["Surface", str, int],
        distance_sum: ConvertableToRealScalarQuantityTy = 0.0,
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the thickness parameter to achieve a specified sum of distances to another surface.

        Parameters
        ----------
        ref_surf : :class:`.Surface` | str | int
            The reference surface to which the sum of distances is measured.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

        distance_sum : :class:`pint.Quantity` | float | int | str
            The desired sum of distances to the reference surface.

            If a value is specified without units, it is assumed to be in :attr:`.OpticalSystem.lens_units`
            of the optical system associated with this parameter.

            Default: 0.0.

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of solving for the specified sum of distances to the reference surface.
        """
        return self.solve(ParameterSolveType.Compensator, ref_surf=ref_surf, distance_sum=distance_sum)

    def center_of_curvature(
        self,
        ref_surf: Union["Surface", str, int],
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the thickness parameter to make the vertex lie at the center of curvature of another surface.

        Parameters
        ----------
        ref_surf : :class:`.Surface` | str | int
            The reference surface whose center of curvature the vertex should lie at.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of solving for the center of curvature condition with the specified surface.
        """
        return self.solve(ParameterSolveType.CenterOfCurvature, ref_surf=ref_surf)

    def pupil_position(self) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the thickness parameter to make the surface lie at the pupil plane.

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of solving for the pupil plane condition.
        """
        return self.solve(ParameterSolveType.PupilPosition)
