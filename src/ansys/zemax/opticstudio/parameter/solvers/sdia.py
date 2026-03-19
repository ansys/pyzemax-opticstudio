"""Semi-diameter parameter solver classes."""

from pathlib import Path
from typing import TYPE_CHECKING, Literal, overload

from pint.facets.plain import PlainQuantity

from .base import (
    CommonParameterSolver,
    ParameterSolveResults,
)

if TYPE_CHECKING:
    from ..base import NumericParameter


class ClearSDIAParameterSolver(CommonParameterSolver[PlainQuantity[float]]):
    """A parameter solver for the clear semi-diameter (SDIA) parameter on sequential surfaces."""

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
    @overload
    def solve(self, solve_type: Literal["automatic"]) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload
    def solve(self, solve_type: Literal["maximum"]) -> ParameterSolveResults[PlainQuantity[float]]: ...
    # fmt: on

    def solve(self, solve_type: str, **kwargs):  # pyright: ignore[reportIncompatibleMethodOverride]
        """Solve the clear semi-diameter parameter."""
        return super().solve(solve_type, **kwargs)

    def automatic(self) -> ParameterSolveResults[PlainQuantity[float]]:
        """Automatically solve the clear semi-diameter parameter."""
        return self.solve("automatic")

    def maximum(self) -> ParameterSolveResults[PlainQuantity[float]]:
        """Solve the clear semi-diameter parameter to the maximum auto value across all configurations."""
        return self.solve("maximum")


class MechanicalSDIAParameterSolver(CommonParameterSolver[PlainQuantity[float]]):
    """A parameter solver for the mechanical semi-diameter (SDIA) parameter on sequential surfaces."""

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
    @overload
    def solve(self, solve_type: Literal["automatic"]) -> ParameterSolveResults[PlainQuantity[float]]: ...
    @overload
    def solve(self, solve_type: str, **kwargs) -> ParameterSolveResults[PlainQuantity[float]]: ...
    # fmt: on

    def solve(self, solve_type: str, **kwargs):  # pyright: ignore[reportIncompatibleMethodOverride]
        """Solve the clear semi-diameter parameter."""
        return super().solve(solve_type, **kwargs)

    def automatic(self) -> ParameterSolveResults[PlainQuantity[float]]:
        """Automatically solve the clear semi-diameter parameter."""
        return self.solve("automatic")
