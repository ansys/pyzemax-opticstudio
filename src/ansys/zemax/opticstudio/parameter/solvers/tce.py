"""TCE parameter solver classes."""

from typing import TYPE_CHECKING, Literal, overload

from pint.facets.plain import PlainQuantity

from ...enums.parameters import ParameterSolveType
from .base import (
    BaseParameterSolver,
    ParameterSolveResults,
)

if TYPE_CHECKING:
    from ..base import NumericParameter


class TCEParameterSolver(BaseParameterSolver[PlainQuantity[float]]):
    """A parameter solver for the TCE parameter on sequential surfaces."""

    _nominally_supported_solve_types = BaseParameterSolver._nominally_supported_solve_types + (
        ParameterSolveType.Fixed,
        ParameterSolveType.Variable,
        ParameterSolveType.SurfacePickup,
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
    ) -> ParameterSolveResults[PlainQuantity[float]]: ...
    # fmt: on

    def solve(
        self, solve_type: ParameterSolveType | str, **kwargs
    ):  # pyright: ignore[reportIncompatibleMethodOverride]
        """Solve the chip zone parameter."""
        return super().solve(solve_type, **kwargs)

    def make_fixed(self) -> ParameterSolveResults[PlainQuantity[float]]:
        """Make the parameter fixed."""
        return self.solve(ParameterSolveType.Fixed)

    def make_variable(self) -> ParameterSolveResults[PlainQuantity[float]]:
        """Make the parameter variable."""
        return self.solve(ParameterSolveType.Variable)

    def pickup_from(
        self,
        from_param: "NumericParameter",
    ) -> ParameterSolveResults[PlainQuantity[float]]:
        """Pickup the clear semi-diameter parameter value from another numeric parameter."""
        return self.solve("pickup", pickup_param=from_param)
