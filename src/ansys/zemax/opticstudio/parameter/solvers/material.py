"""Material parameter solver classes."""

from typing import TYPE_CHECKING, Literal, Optional, Union, overload

from .base import (
    BaseParameterSolver,
    ParameterSolveResults,
)

if TYPE_CHECKING:
    from ...sysdata.materials import MaterialCatalog
    from ..material import MaterialParameter


class MaterialParameterSolver(BaseParameterSolver[str]):
    """A parameter solver for material parameters."""

    _nominally_supported_solve_types = BaseParameterSolver._nominally_supported_solve_types + (
        "fixed",
        "model",
        "substitute",
        "pickup",
        "offset",
    )

    # fmt: off
    @overload
    def solve(self, solve_type: Literal["fixed"]) -> ParameterSolveResults[str]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal["model"],
        *,
        nd: float | None = ...,
        vd: float | None = ...,
        dpgf: float | None = ...,
    ) -> ParameterSolveResults[str]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal["substitute"],
        *,
        catalog: Optional[Union["MaterialCatalog", str]] = ...,
    ) -> ParameterSolveResults[str]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal["pickup"],
        *,
        pickup_param: "MaterialParameter" = ...,
    ) -> ParameterSolveResults[str]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal["offset"],
        *,
        nd_offset: float | None = ...,
        vd_offset: float | None = ...,
    ) -> ParameterSolveResults[str]: ...
    # fmt: on

    def solve(self, solve_type: str, **kwargs):  # pyright: ignore[reportIncompatibleMethodOverride]
        """Solve the material parameter."""
        return super().solve(solve_type, **kwargs)

    def make_fixed(self) -> ParameterSolveResults[str]:
        """Make the parameter fixed."""
        return self.solve("fixed")

    def pickup_from(self, from_param: "MaterialParameter") -> ParameterSolveResults[str]:
        """Pickup the material parameter value from another material parameter."""
        return self.solve("pickup", pickup_param=from_param)

    def model(
        self,
        nd: float | None = None,
        vd: float | None = None,
        dpgf: float | None = None,
    ) -> ParameterSolveResults[str]:
        """Solve the material parameter with a model glass."""
        return self.solve("model", nd=nd, vd=vd, dpgf=dpgf)

    def substitute(
        self,
        catalog: Optional[Union["MaterialCatalog", str]] = None,
    ) -> ParameterSolveResults[str]:
        """Solve the material parameter by substituting a different catalog material."""
        return self.solve("substitute", catalog=catalog)

    def offset(
        self,
        nd_offset: float = 0.0,
        vd_offset: float = 0.0,
    ) -> ParameterSolveResults[str]:
        """Solve the material parameter by applying an offset to the current nd and vd."""
        return self.solve("offset", nd_offset=nd_offset, vd_offset=vd_offset)
