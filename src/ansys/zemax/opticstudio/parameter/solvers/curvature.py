"""Curvature parameter solver implementations."""

from pathlib import Path
from typing import TYPE_CHECKING, Literal, Union, overload

from pint.facets.plain import PlainQuantity

from ...utilities._type_aliases import ConvertableToRealScalarQuantityTy
from .base import (
    BaseParameterSolver,
    ParameterSolveResults,
)

if TYPE_CHECKING:
    from ...surfaces.surface import Surface
    from ..base import NumericParameter


class SeqCurvatureParameterSolver(BaseParameterSolver[PlainQuantity[float]]):
    """A parameter solver for curvature parameters on sequential surfaces."""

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

    def solve(self, solve_type: str, **kwargs):
        """Solve the curvature parameter."""
        return super().solve(solve_type, **kwargs)


class ConicParameterSolver(BaseParameterSolver[PlainQuantity[float]]):
    """A parameter solver for conic parameters."""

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
    # fmt: on

    def solve(self, solve_type: str, **kwargs):
        """Solve the conic parameter."""
        return super().solve(solve_type, **kwargs)
