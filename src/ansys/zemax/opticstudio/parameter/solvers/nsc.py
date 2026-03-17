"""Non-sequential parameter solvers."""

from pathlib import Path
from typing import TYPE_CHECKING, Literal, overload

from .base import BaseParameterSolver, ParameterSolveResults, T_ParValueType

if TYPE_CHECKING:
    from ..base import NumericParameter


class NSCCommonParameterSolver(BaseParameterSolver[T_ParValueType]):
    """A base class for NSC parameter solvers."""

    # fmt: off
    @overload
    def solve(self, solve_type: Literal["fixed"]) -> ParameterSolveResults[T_ParValueType]: ...
    @overload
    def solve(self, solve_type: Literal["variable"]) -> ParameterSolveResults[T_ParValueType]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal["pickup"],
        *,
        from_param: "NumericParameter" = ...,
        scale_factor: float | None = ...,
    ) -> ParameterSolveResults[T_ParValueType]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal["zplmacro", "zpl", "macro"],
        *,
        macro_file: Path | str = ...,
    ) -> ParameterSolveResults[T_ParValueType]: ...
    # fmt: on

    def solve(self, solve_type: str, **kwargs):
        """Solve the NSC parameter."""
        return super().solve(solve_type, **kwargs)
