"""Base parameter solver types."""

from dataclasses import dataclass
import logging
import math
from pathlib import Path
from typing import TYPE_CHECKING, Generic, Literal, Union, overload
import weakref

from pint.facets.plain import PlainQuantity

from ..._typing import Self, TypeVar
from ...env import logdetail, tighten_log_level
from ...utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ...utilities.data import BaseFrozenData
from ...utilities.misc import timed_op
from ...utilities.net import get_zosapi_symbol
from ...utilities.refs import get_owning_opsys
from ...utilities.strings import indent
from ...utilities.units import value_magnitude

if TYPE_CHECKING:
    from ..base import NumericParameter, Parameter
    from .settings.base import (
        BaseParameterSolveSettings,
        NscObjectPickupParameterSolveSettings,
        SurfacePickupParameterSolveSettings,
    )

logger = logging.getLogger(__name__)

T_ParValueType = TypeVar("T_ParValueType", float, int, PlainQuantity[float], PlainQuantity[int], str)


@dataclass(frozen=True)
class ParameterSolveResults(BaseFrozenData, Generic[T_ParValueType]):
    """Base parameter solve results."""

    old_value: T_ParValueType
    new_value: T_ParValueType
    exec_time: RealQuantityTy

    _name_formatter = {
        **BaseFrozenData._name_formatter,
        "exec_time": "Time to Execute",
    }

    _value_formatter = {
        **BaseFrozenData._value_formatter,
        "exec_time": ".3f~#P",
    }


class BaseParameterSolver(Generic[T_ParValueType]):
    """Base parameter solver."""

    def __init__(self, owner: "Parameter[T_ParValueType, Self]"):
        """Construct from the owning parameter."""
        from .settings._mapper import _wrap_solve_settings

        self.__owner = weakref.ref(owner)
        self.__settings = _wrap_solve_settings(self.owner.TheCell.GetSolveData(), owner=owner)

    @property
    def owner(self) -> "Parameter[T_ParValueType, Self]":
        """The parameter that owns this solver."""
        return self.__owner()  # pyright: ignore[reportReturnType]

    @property
    def settings(self) -> "BaseParameterSolveSettings":
        """The parameter solve settings."""
        return self.__settings

    def clear(self) -> ParameterSolveResults[T_ParValueType]:
        """Clear the solve from the parameter, if any."""
        return self.remove_solve()

    def remove_solve(self) -> ParameterSolveResults[T_ParValueType]:
        """Clear the solve from the parameter, if any."""
        try:
            return self.solve("none")
        except ValueError:
            return self.solve("fixed")

    def solve(self, solve_type: str, **kwargs) -> ParameterSolveResults[T_ParValueType]:
        """Solve the parameter.

        Parameters
        ----------
        solve_type : str
            The type of solve to apply. See the ZOS-API documentation for details on all
            the available solve types.

        **kwargs
            Additional keyword arguments specifying settings for the solve.

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of the solve operation, including the old and new parameter values and the time taken
            to execute the solve.
        """
        from .settings._mapper import _map_solve_type, _wrap_solve_settings

        TheCell = self.owner.TheCell
        assert TheCell is not None

        if solve_type.casefold() == "pickup":
            if get_owning_opsys(self.owner).is_seq:
                solve_type = "surfacepickup"
            else:
                solve_type = "objectpickup"
        TheSolveType = _map_solve_type(solve_type)
        if not TheCell.IsSolveTypeSupported(TheSolveType):
            raise ValueError(f"Solve type '{solve_type}' is not supported for parameter '{self.owner.name}'.")

        old_value = self.owner.value

        SolveData = TheCell.CreateSolveType(TheSolveType)
        self.__settings = _wrap_solve_settings(SolveData, owner=self.owner, as_new=True)
        for key, value in kwargs.items():
            if value is None:
                continue

            if hasattr(self.settings, key):
                setattr(self.settings, key, value)
            else:
                logger.warning(
                    "Solve type '%s', on parameter '%s', does not have a setting named '%s'. Ignoring this setting.",
                    solve_type,
                    self.owner.name,
                    key,
                )

        # For non-manually-set parameters, ZOS-API may return NaN as the initial value - so reset these to zero here
        with tighten_log_level("WARNING"):
            for param in self.settings.get_params():
                if param.is_numeric:
                    if math.isnan(value_magnitude(param.value)):
                        param.value = 0

        if self.settings.has_settings:
            logdetail(logger, "Solving parameter '%s' with settings: %s", self.owner.name, self.settings)

        dur, status = timed_op(lambda: TheCell.SetSolveData(self.settings.TheSolveData))
        if status != get_zosapi_symbol("Editors.SolveStatus.Success"):
            raise RuntimeError(
                f"Failed to solve parameter '{self.owner.name}' with solve type '{solve_type}'. "
                f"Solve status: {status}"
            )
        logger.info("Successfully solved parameter '%s' using solve type '%s'.", self.owner.name, solve_type)

        new_value = self.owner.value
        results_meta = ParameterSolveResults(old_value=old_value, new_value=new_value, exec_time=dur)
        logdetail(
            logger,
            "Metadata for parameter '%s' solve (type: '%s'):\n%s",
            self.owner.name,
            solve_type,
            indent(results_meta),
        )
        return results_meta

    def supports(self, solve_type: str) -> bool:
        """Whether the given solve type is supported for this parameter."""
        from .settings._mapper import _map_solve_type

        if solve_type.casefold() == "pickup":
            if get_owning_opsys(self.owner).is_seq:
                solve_type = "surfacepickup"
            else:
                solve_type = "objectpickup"

        try:
            TheSolveType = _map_solve_type(solve_type)
            return self.owner.TheCell.IsSolveTypeSupported(TheSolveType)
        except NotImplementedError:
            return False


class CommonParameterSolver(BaseParameterSolver[T_ParValueType]):
    """A base class for common parameter solver types."""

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
        pickup_param: "NumericParameter" = ...,
        scale_factor: float | None = ...,
        offset: ConvertableToRealScalarQuantityTy | None = ...,
    ) -> ParameterSolveResults[T_ParValueType]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal["zplmacro", "zpl", "macro"],
        *,
        filename: Path | str = ...,
    ) -> ParameterSolveResults[T_ParValueType]: ...
    @overload
    def solve(self, solve_type: str, **kwargs) -> ParameterSolveResults[T_ParValueType]: ...
    # fmt: on

    def solve(self, solve_type: str, **kwargs):
        """Solve the parameter."""
        return super().solve(solve_type, **kwargs)

    def make_fixed(self) -> ParameterSolveResults[T_ParValueType]:
        """Make the parameter fixed."""
        return self.solve("fixed")

    def make_variable(self) -> ParameterSolveResults[T_ParValueType]:
        """Make the parameter variable."""
        return self.solve("variable")

    def pickup_from(
        self,
        from_param: "NumericParameter",
        scale_factor: float | None = 1.0,
        offset: ConvertableToRealScalarQuantityTy | None = 0,
    ) -> ParameterSolveResults[T_ParValueType]:
        """Pickup the parameter value from another parameter."""
        from .settings._mapper import _map_solve_type, _wrap_solve_settings

        if get_owning_opsys(self.owner).is_seq:
            solve_type = "surfacepickup"
        else:
            solve_type = "objectpickup"
        TheSolveType = _map_solve_type(solve_type)
        SolveData = self.owner.TheCell.CreateSolveType(TheSolveType)
        dummy_settings: Union["SurfacePickupParameterSolveSettings", "NscObjectPickupParameterSolveSettings"] = (
            _wrap_solve_settings(SolveData, owner=self.owner, as_new=True)
        )  # pyright: ignore[reportAssignmentType]
        if scale_factor == 1.0 and not dummy_settings.supports_scale:
            scale_factor = None
        if offset == 0 and not dummy_settings.supports_offset:
            offset = None

        return self.solve("pickup", pickup_param=from_param, scale_factor=scale_factor, offset=offset)

    def apply_macro(self, macro_file: Path | str) -> ParameterSolveResults[T_ParValueType]:
        """Apply a ZPL macro to the parameter."""
        return self.solve("zplmacro", filename=macro_file)
