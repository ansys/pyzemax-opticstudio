"""Curvature related parameter solver classes."""

from pathlib import Path
from typing import TYPE_CHECKING, Literal, Union, overload

from pint.facets.plain import PlainQuantity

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
        "marginal ray angle",
        "chief ray angle",
        "marginal ray normal",
        "chief ray normal",
        "aplanatic",
        "power",
        "concentric surface",
        "concentric radius",
        "f/#",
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
        solve_type: Literal["marginal ray angle", "MarginalRayAngle"],
        *,
        angle: ConvertableToRealScalarQuantityTy = ...,
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal["chief ray angle", "ChiefRayAngle"],
        *,
        angle: ConvertableToRealScalarQuantityTy = ...,
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload
    def solve(self, solve_type: Literal["marginal ray normal", "MarginalRayNormal"]) -> ParameterSolveResults[PlainQuantity[float]]: ... # noqa: E501
    @overload
    def solve(self, solve_type: Literal["chief ray normal", "ChiefRayNormal"]) -> ParameterSolveResults[PlainQuantity[float]]: ... # noqa: E501
    @overload
    def solve(self, solve_type: Literal["aplanatic"]) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal["power", "ElementPower"],
        *,
        power: ConvertableToRealScalarQuantityTy = ...,
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal["concentric surface", "ConcentricSurface"],
        *,
        surf: Union["Surface", str, int] = ...,
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal["concentric radius", "ConcentricRadius"],
        *,
        surf: Union["Surface", str, int] = ...,
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal["f/#", "FNumber"],
        *,
        f_number: float = ...,
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    # fmt: on

    def solve(self, solve_type: str, **kwargs):  # pyright: ignore[reportIncompatibleMethodOverride]
        """Solve the curvature parameter."""
        return super().solve(solve_type, **kwargs)

    def marginal_ray_angle(
        self,
        angle: ConvertableToRealScalarQuantityTy = 0.0,
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the curvature parameter to achieve a specified marginal ray angle."""
        return self.solve("marginal ray angle", angle=angle)

    def chief_ray_angle(
        self,
        angle: ConvertableToRealScalarQuantityTy = 0.0,
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the curvature parameter to achieve a specified chief ray angle."""
        return self.solve("chief ray angle", angle=angle)

    def marginal_ray_normal(self) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the curvature parameter to make the marginal ray normal to the surface."""
        return self.solve("marginal ray normal")

    def chief_ray_normal(self) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the curvature parameter to make the chief ray normal to the surface."""
        return self.solve("chief ray normal")

    def aplanatic(self) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the curvature parameter to make the surface aplanatic."""
        return self.solve("aplanatic")

    def conserve_power(
        self,
        power: ConvertableToRealScalarQuantityTy = 0.0,
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the curvature parameter to achieve a specified element power."""
        return self.solve("power", power=power)

    def concentric_to_surface(
        self,
        surf: Union["Surface", str, int],
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the curvature parameter to make the surface concentric with another surface."""
        return self.solve("concentric surface", surf=surf)

    def concentric_with_radius(
        self,
        surf: Union["Surface", str, int],
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the curvature parameter to make the surface concentric with another surface at a specified radius."""
        return self.solve("concentric radius", surf=surf)

    def f_number(
        self,
        f_number: float = 1.0,
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the curvature parameter to achieve a specified f/#."""
        return self.solve("f/#", f_number=f_number)
