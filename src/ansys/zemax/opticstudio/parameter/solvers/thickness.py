"""Thickness parameter solver classes."""

from pathlib import Path
from typing import TYPE_CHECKING, Literal, Union, overload

from pint.facets.plain import PlainQuantity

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
        "marginal ray height",
        "chief ray height",
        "edge thickness",
        "opd",
        "position",
        "compensator",
        "coc",
        "pupil position",
    )

    # fmt: off
    @overload
    def solve(self, solve_type: Literal["fixed"]) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload
    def solve(self, solve_type: Literal["variable"]) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal["pickup"],
        *,
        pickup_param: "NumericParameter" = ...,
        scale_factor: float | None = ...,
        offset: ConvertableToRealScalarQuantityTy | None = ...,
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal["zplmacro", "zpl", "macro"],
        *,
        filename: Path | str = ...,
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal["marginal ray height", "MarginalRayHeight"],
        *,
        height: ConvertableToRealScalarQuantityTy | None = ...,
        pupil_zone: float | None = ...,
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal["chief ray height", "ChiefRayHeight"],
        *,
        height: ConvertableToRealScalarQuantityTy | None = ...,
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal["edge thickness", "EdgeThickness"],
        *,
        thickness: ConvertableToRealScalarQuantityTy | None = ...,
        radial_height: ConvertableToRealScalarQuantityTy | None = ...,
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal["opd", "OpticalPathDifference"],
        *,
        opd: RealValueOrQuantityTy | None = ...,
        pupil_zone: float | None = ...,
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal["position"],
        *,
        from_surf: Union["Surface", str, int] = ...,
        distance: ConvertableToRealScalarQuantityTy | None = ...,
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal["compensator"],
        *,
        ref_surf: Union["Surface", str, int] = ...,
        distance_sum: ConvertableToRealScalarQuantityTy | None = ...,
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal["coc", "CenterOfCurvature"],
        *,
        ref_surf: Union["Surface", str, int] = ...,
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload
    def solve(self, solve_type: Literal["pupil position", "PupilPosition"]) -> ParameterSolveResults[PlainQuantity[float]]: ... # noqa: E501
    # fmt: on

    def solve(self, solve_type: str, **kwargs):  # pyright: ignore[reportIncompatibleMethodOverride]
        """Solve the thickness parameter."""
        return super().solve(solve_type, **kwargs)

    def marginal_ray_height(
        self,
        height: ConvertableToRealScalarQuantityTy = 0.0,
        pupil_zone: float = 0.0,
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the thickness parameter to achieve a specified marginal ray height."""
        return self.solve("marginal ray height", height=height, pupil_zone=pupil_zone)

    def chief_ray_height(
        self,
        height: ConvertableToRealScalarQuantityTy = 0.0,
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the thickness parameter to achieve a specified chief ray height."""
        return self.solve("chief ray height", height=height)

    def edge_thickness(
        self,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        radial_height: ConvertableToRealScalarQuantityTy = 0.0,
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the thickness parameter to achieve a specified edge thickness."""
        return self.solve("edge thickness", thickness=thickness, radial_height=radial_height)

    def optical_path_difference(
        self,
        opd: RealValueOrQuantityTy = 0.0,
        pupil_zone: float = 1.0,
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the thickness parameter to achieve a specified optical path difference."""
        return self.solve("opd", opd=opd, pupil_zone=pupil_zone)

    def position(
        self,
        from_surf: Union["Surface", str, int],
        distance: ConvertableToRealScalarQuantityTy = 0.0,
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the thickness parameter to achieve a specified distance from another surface."""
        return self.solve("position", from_surf=from_surf, distance=distance)

    def compensator(
        self,
        ref_surf: Union["Surface", str, int],
        distance_sum: ConvertableToRealScalarQuantityTy = 0.0,
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the thickness parameter to achieve a specified sum of distances to another surface."""
        return self.solve("compensator", ref_surf=ref_surf, distance_sum=distance_sum)

    def center_of_curvature(
        self,
        ref_surf: Union["Surface", str, int],
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the thickness parameter to make the vertex lie at the center of curvature of another surface."""
        return self.solve("coc", ref_surf=ref_surf)

    def pupil_position(self) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the thickness parameter to make the surface lie at the pupil plane."""
        return self.solve("pupil position")
