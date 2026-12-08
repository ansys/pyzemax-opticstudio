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

"""Base parameter solver types."""

from contextlib import contextmanager
from dataclasses import dataclass
import logging
import math
from pathlib import Path
from typing import TYPE_CHECKING, ClassVar, Generator, Generic, Literal, Union, overload
import weakref

from pint.facets.plain import PlainQuantity

from ..._typing import Self, TypeVar
from ...enums.parameters import ParameterSolveType
from ...env import logdetail, tighten_log_level
from ...utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ...utilities.data import BaseFrozenData
from ...utilities.misc import timed_op
from ...utilities.net import get_zosapi_symbol
from ...utilities.refs import get_owning_opsys
from ...utilities.strings import indent
from ...utilities.units import value_magnitude

if TYPE_CHECKING:
    from ..base import NumericParameter, Parameter, T_NumericValueType
    from .settings.base import (
        BaseParameterSolveSettings,
        BaseParameterSolveSettingsData,
        NscObjectPickupParameterSolveSettings,
        SurfacePickupParameterSolveSettings,
    )

logger = logging.getLogger(__name__)

T_ParValueType = TypeVar("T_ParValueType", float, int, PlainQuantity[float], PlainQuantity[int], str)


@dataclass(frozen=True)
class ParameterSolveResults(BaseFrozenData, Generic[T_ParValueType]):
    """Base parameter solve results."""

    old_value: T_ParValueType
    """The value of the parameter before solving."""
    new_value: T_ParValueType
    """The value of the parameter after solving."""
    exec_time: RealQuantityTy
    """The time taken to execute the solve."""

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

    _nominally_supported_solve_types: ClassVar[tuple[ParameterSolveType, ...]] = ()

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

    @property
    def solve_type(self) -> ParameterSolveType:
        """The current solve type on the parameter."""
        return self.settings.solve_type

    def _map_alias_solve_type(self, solve_type: str) -> ParameterSolveType:
        try:
            return ParameterSolveType[solve_type]
        except KeyError as ex:
            match solve_type.casefold():
                case "pickup":
                    if get_owning_opsys(self.owner).is_seq:
                        return ParameterSolveType.SurfacePickup
                    else:
                        return ParameterSolveType.ObjectPickup
                case "f/#":
                    return ParameterSolveType.FNumber
                case "opd":
                    return ParameterSolveType.OpticalPathDifference
                case "zpl" | "macro":
                    return ParameterSolveType.ZPLMacro
                case _:
                    raise ValueError(f"Unrecognized solve type alias '{solve_type}'.") from ex

    def clear(self) -> ParameterSolveResults[T_ParValueType]:
        """Clear the solve from the parameter, if any."""
        return self.remove_solve()

    def remove_solve(self) -> ParameterSolveResults[T_ParValueType]:
        """Clear the solve from the parameter, if any."""
        try:
            return self.solve(ParameterSolveType.NoSolve)
        except ValueError:
            return self.solve(ParameterSolveType.Fixed)

    def solve(self, solve_type: ParameterSolveType | str, **kwargs) -> ParameterSolveResults[T_ParValueType]:
        """Apply a solve to the parameter.

        Parameters
        ----------
        solve_type : :class:`.ParameterSolveType` | str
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
        from .settings._mapper import _wrap_solve_settings

        TheCell = self.owner.TheCell
        assert TheCell is not None

        if isinstance(solve_type, str):
            solve_type = self._map_alias_solve_type(solve_type)

        st_name = solve_type.name if solve_type != ParameterSolveType.NoSolve else "None"
        TheSolveType = get_zosapi_symbol(f"Editors.SolveType.{st_name}")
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
                    solve_type.name,
                    self.owner.name,
                    key,
                )

        # For non-manually-set parameters, ZOS-API may return NaN as the initial value - so reset these to zero here
        with tighten_log_level("WARNING"):
            for param in self.settings.iter_params():
                if param.is_numeric:
                    if math.isnan(value_magnitude(param.value)):
                        param.value = 0

        if self.settings.has_settings:
            logdetail(logger, "Solving parameter '%s' with settings: %s", self.owner.name, self.settings)

        dur, status = timed_op(lambda: TheCell.SetSolveData(self.settings.TheSolveData))
        if status != get_zosapi_symbol("Editors.SolveStatus.Success"):
            raise RuntimeError(_make_solve_error_message(self.owner, solve_type, status))
        logger.info("Successfully solved parameter '%s' using solve type '%s'.", self.owner.name, solve_type.name)

        new_value = self.owner.value
        results_meta = ParameterSolveResults(old_value=old_value, new_value=new_value, exec_time=dur)
        logdetail(
            logger,
            "Metadata for parameter '%s' solve (type: '%s'):\n%s",
            self.owner.name,
            solve_type.name,
            indent(results_meta),
        )
        return results_meta

    def solve_once(self, solve_type: ParameterSolveType | str, **kwargs) -> ParameterSolveResults[T_ParValueType]:
        """Apply a solve to the parameter, but do not keep the solve type on the parameter after applying it.

        This is a convenience method that uses the :meth:`.temp_solve` context manager to apply the solve only
        temporarily, so that the parameter's original solve type is restored after applying the solve, even
        if an error occurs.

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
            The results of the solve operation, including the old and new parameter values and the time taken.

        Examples
        --------
        The curvature of the last surface in a system may already be set as Variable (e.g., from loading the file),
        but one may want to quickly set it with a solve for the marginal ray angle without keeping this solve type
        (i.e., if this parameter should still be a Variable for optimization purposes). In this case, one can use
        ``solve_once`` to apply the solve temporarily, returning to the original Variable solve type after applying
        the solve:

        >>> opsys.last_surface.curv.solver.solve_once("MarginalRayAngle", angle=-0.15)
        """
        with self.temp_solve(solve_type, **kwargs) as results:
            return results

    def supports(self, solve_type: ParameterSolveType | str) -> bool:
        """Whether the given solve type is supported for this parameter.

        Parameters
        ----------
        solve_type : str
            The type of solve to check. See the ZOS-API documentation for details on all
            the available solve types.

        Returns
        -------
        flag : bool
            True if the solve type is supported for this parameter, False otherwise.
        """
        if isinstance(solve_type, str):
            solve_type = self._map_alias_solve_type(solve_type)
        st_name = solve_type.name if solve_type != ParameterSolveType.NoSolve else "None"
        TheSolveType = get_zosapi_symbol(f"Editors.SolveType.{st_name}")
        return self.owner.TheCell.IsSolveTypeSupported(TheSolveType)

    @contextmanager
    def temp_solve(
        self, solve_type: ParameterSolveType | str, reset_value: bool = False, **kwargs
    ) -> Generator["ParameterSolveResults", None, None]:
        """Context manager to temporarily apply a solve to the parameter.

        The given solve applies only within the context, and the parameter is reset to its
        original solve after exiting the context, even if an error occurs within the context. Or, if
        ``reset_value`` is True, the parameter value is reset to its original value after exiting
        the context and the solve is cleared from the parameter.

        Parameters
        ----------
        solve_type : str
            The type of solve to apply. See the ZOS-API documentation for details on all
            the available solve types.

        reset_value : bool, optional
            Whether to reset the parameter value to its original value after exiting the context. This
            also clears the solve from the parameter, rather than restoring the original solve type.

            Default: False

        **kwargs
            Additional keyword arguments specifying settings for the solve.

        Yields
        ------
        results : :class:`.ParameterSolveResults`
            The results of the temporary solve applied within the context.
        """
        curr_value = self.owner.value
        curr_solve_data: "BaseParameterSolveSettingsData" = self.settings.getdata()
        try:
            results = self.solve(solve_type, **kwargs)
            yield results
        finally:
            self.solve(curr_solve_data._solve_type, **curr_solve_data.asdict())
            if reset_value:
                if bool(self.settings):
                    self.clear()
                self.owner.value = curr_value


class CommonParameterSolver(BaseParameterSolver[T_ParValueType]):
    """A base class for common parameter solver types."""

    _nominally_supported_solve_types = (
        ParameterSolveType.Fixed,
        ParameterSolveType.Variable,
        ParameterSolveType.SurfacePickup,
        ParameterSolveType.ObjectPickup,
        ParameterSolveType.ZPLMacro,
    )

    # fmt: off
    @overload
    def solve(self, solve_type: Literal[ParameterSolveType.Fixed, "Fixed"]) -> ParameterSolveResults[T_ParValueType]: ... # noqa: E501
    @overload
    def solve(self, solve_type: Literal[ParameterSolveType.Variable, "Variable"]) -> ParameterSolveResults[T_ParValueType]: ... # noqa: E501
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal[
            ParameterSolveType.SurfacePickup,
            ParameterSolveType.ObjectPickup,
            "Pickup",
            "pickup",
            "SurfacePickup",
            "ObjectPickup",
        ],
        *,
        pickup_param: "NumericParameter[T_NumericValueType]" = ...,
        scale_factor: float | None = ...,
        offset: ConvertableToRealScalarQuantityTy | None = ...,
    ) -> ParameterSolveResults[T_ParValueType]: ...
    @overload # noqa: E301
    def solve(
        self,
        solve_type: Literal[ParameterSolveType.ZPLMacro, "ZPLMacro", "ZPL", "Macro", "zpl", "macro"],
        *,
        filename: Path | str = ...,
    ) -> ParameterSolveResults[T_ParValueType]: ...
    @overload
    def solve(self, solve_type:  ParameterSolveType | str, **kwargs) -> ParameterSolveResults[T_ParValueType]: ...
    # fmt: on

    def solve(self, solve_type: ParameterSolveType | str, **kwargs):
        """Solve the parameter."""
        return super().solve(solve_type, **kwargs)

    def make_fixed(self) -> ParameterSolveResults[T_ParValueType]:
        """Make the parameter fixed."""
        return self.solve(ParameterSolveType.Fixed)

    def make_variable(self) -> ParameterSolveResults[T_ParValueType]:
        """Make the parameter variable."""
        return self.solve(ParameterSolveType.Variable)

    def pickup_from(
        self,
        from_param: "NumericParameter[T_NumericValueType]",
        scale_factor: float | None = 1.0,
        offset: ConvertableToRealScalarQuantityTy | None = 0,
    ) -> ParameterSolveResults[T_ParValueType]:
        """Pickup the parameter value from another parameter.

        Parameters
        ----------
        from_param : :class:`.NumericParameter`
            The numeric parameter to pick up the value from, with or without physical units.

        scale_factor : float | None
            The scale factor to apply when picking up the value.

            Default: 1.0.

        offset : :class:`pint.Quantity` | float | int | str
            The offset to apply when picking up the value.

            Default: 0.

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of the pickup operation.
        """
        from .settings._mapper import _wrap_solve_settings

        TheSolveType = get_zosapi_symbol(f"Editors.SolveType.{self._map_alias_solve_type('pickup').name}")
        SolveData = self.owner.TheCell.CreateSolveType(TheSolveType)
        dummy_settings: Union["SurfacePickupParameterSolveSettings", "NscObjectPickupParameterSolveSettings"] = (
            _wrap_solve_settings(SolveData, owner=self.owner, as_new=True)
        )  # pyright: ignore[reportAssignmentType]
        if scale_factor == 1.0 and not dummy_settings.supports_scale:
            scale_factor = None
        if offset == 0 and not dummy_settings.supports_offset:
            offset = None

        return self.solve("Pickup", pickup_param=from_param, scale_factor=scale_factor, offset=offset)

    def apply_macro(self, macro_file: Path | str) -> ParameterSolveResults[T_ParValueType]:
        """Apply a ZPL macro to the parameter.

        Parameters
        ----------
        macro_file : pathlib.Path | str
            The path to the ZPL macro file to apply.

        Returns
        -------
        results : :class:`.ParameterSolveResults`
            The results of applying the ZPL macro.
        """
        return self.solve(ParameterSolveType.ZPLMacro, filename=macro_file)


def _make_solve_error_message(param: "Parameter", solve_type: ParameterSolveType, status) -> str:
    msg = f"Failed to solve parameter '{param.name}' with solve type '{solve_type.name}'. "
    ZSS = get_zosapi_symbol("Editors.SolveStatus")
    match status:
        case ZSS.InvalidSolveType:
            msg += "The solve type is invalid for this parameter."
        case ZSS.InvalidRow | ZSS.InvalidColumn:
            msg += "The pickup parameter specified is not valid for this parameter."
        case ZSS.PostSurfaceStopOnly:
            msg += (
                "The solve type specified is only valid for surfaces after the stop surface, "
                "but this parameter is on a surface before the stop."
            )
        case ZSS.InvalidMacro:
            msg += "The ZPL macro is badly formed or contains errors."
        case ZSS.Failed:
            msg += "The parameter failed to solve for an unknown reason."

    return msg
