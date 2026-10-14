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

"""Local optimization tool related classes."""

from contextlib import contextmanager
import logging
from typing import Generator, Iterable, Literal

from ..._setting_info import _SettingInfo, _validate_num_cores
from ...enums.tools import ToolType
from ...results.outputs.tools.optimize.local import (
    LocalOptimizationExecMetadata,
    LocalOptimizationOutput,
)
from ...task import SettingsView, Task
from ...utilities._type_aliases import ConvertableToRealScalarQuantityTy
from ...utilities.misc import filter_none_to_dict
from ..tool import Tool

logger = logging.getLogger(__name__)

_TY_OPT_ALG_TYPE = Literal["damped least squares", "dls", "orthogonal descent", "od"]
_TY_OPT_CYCLES_TYPE = Literal["auto", "1", "5", "10", "50", "inf", "infinite"]


def _validate_algorithm(value, *_):
    if isinstance(value, str):
        match value.casefold():
            case "damped least squares" | "dls":
                return "DampedLeastSquares"
            case "orthogonal descent" | "od":
                return "OrthogonalDescent"

    raise ValueError(f"Expected algorithm to be one of: {_TY_OPT_ALG_TYPE.__args__}")


def _convert_algorithm(value, *_):
    match value:
        case "DampedLeastSquares":
            return "damped least squares"
        case "OrthogonalDescent":
            return "orthogonal descent"


def _validate_cycles(value, *_):
    if isinstance(value, str):
        match value.casefold():
            case "auto":
                return "Automatic"
            case "1":
                return "Fixed_1_Cycle"
            case "5":
                return "Fixed_5_Cycles"
            case "10":
                return "Fixed_10_Cycles"
            case "50":
                return "Fixed_50_Cycles"
            case "inf" | "infinite":
                return "Infinite"

    match int(value):
        case 1:
            return "Fixed_1_Cycle"
        case 5:
            return "Fixed_5_Cycles"
        case 10:
            return "Fixed_10_Cycles"
        case 50:
            return "Fixed_50_Cycles"

    raise ValueError(f"Expected cycles to be one of: {_TY_OPT_CYCLES_TYPE.__args__}")


def _convert_cycles(value, *_):
    match value:
        case "Automatic":
            return "auto"
        case "Fixed_1_Cycle":
            return "1"
        case "Fixed_5_Cycles":
            return "5"
        case "Fixed_10_Cycles":
            return "10"
        case "Fixed_50_Cycles":
            return "50"
        case "Infinite":
            return "inf"


class LocalOptimizationTool(Tool):
    """A representation of the local optimization tool from the ZOS-API."""

    _setting_metadata = {
        "algorithm": _SettingInfo("Algorithm", validator=_validate_algorithm, converter=_convert_algorithm),
        "cycles": _SettingInfo("Cycles", validator=_validate_cycles, converter=_convert_cycles),
        "num_cores": _SettingInfo("NumberOfCores", validator=_validate_num_cores),
    }

    def __init__(self, opsys=None):
        """Initialize the tool."""
        super().__init__(ToolType.LocalOptimization, opsys)

    @property
    def algorithm(self) -> _TY_OPT_ALG_TYPE:
        """The optimization algorithm.

        Options are:

        - "damped least squares" or "dls": Damped least squares (default)
        - "orthogonal descent" or "od": Orthogonal descent

        """
        return self.settings_view.algorithm

    @algorithm.setter
    def algorithm(self, value: _TY_OPT_ALG_TYPE):
        self.settings_view.algorithm = value

    @property
    def cycles(self) -> _TY_OPT_CYCLES_TYPE:
        """The number of optimization cycles.

        Options are:

        - "auto": Automatic (default)
        - "1": 1 cycle
        - "5": 5 cycles
        - "10": 10 cycles
        - "50": 50 cycles
        - "inf" or "infinite": Infinite

        """
        return self.settings_view.cycles

    @cycles.setter
    def cycles(self, value: _TY_OPT_CYCLES_TYPE | int):
        self.settings_view.cycles = value

    @property
    def num_cores(self) -> int:
        """The number of CPU cores to use for optimization."""
        return self.settings_view.num_cores

    @num_cores.setter
    def num_cores(self, value: int | Literal["auto"]):
        self.settings_view.num_cores = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        algorithm: _TY_OPT_ALG_TYPE | None = None,
        cycles: _TY_OPT_CYCLES_TYPE | int | None = None,
        num_cores: int | Literal["auto"] | None = None,
        duration: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> LocalOptimizationOutput:
        """Execute the local optimization with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar of the progress.

            Default: False

        algorithm : {"damped least squares", "dls", "orthogonal descent", "od"}
            The optimization algorithm to use.

            Default: None, such that the current value of this setting is used.

        cycles : {"auto", "1", "5", "10", "50", "inf", "infinite"} | int
            The number of optimization cycles to perform.

            Default: None, such that the current value of this setting is used.

        num_cores : int | "auto"
            The number of CPU cores to use for optimization.

            Default: None, such that the current value of this setting is used.

        duration : :class:`pint.Quantity` | float | int | str
            The duration of the optimization. Can be specified as a string (e.g., "10 s", "1 min") or a numeric
            value representing seconds.

            This only applies when the number of cycles is set to "inf".

            Default: None

        Returns
        -------
        out : :class:`.LocalOptimizationOutput`
            The results of the local optimization execution.
        """
        num_targets = int(self.TheTool.Targets)
        num_variables = int(self.TheTool.Variables)
        if num_targets == 0:
            raise RuntimeError(
                "Local optimization cannot be run as there are no targets defined in the merit function."
            )
        if num_variables == 0:
            raise RuntimeError("Local optimization cannot be run as there are no variables defined in the system.")

        specified_settings = filter_none_to_dict(algorithm=algorithm, cycles=cycles, num_cores=num_cores)
        if duration is not None and specified_settings.get("cycles", self.cycles) != "inf":
            logger.warning(
                "The 'duration' argument is only applicable when 'cycles' is set to 'inf'. "
                "Since 'cycles' is not set to 'inf', the 'duration' argument will be ignored."
            )
            duration = None
        if duration is None and specified_settings.get("cycles", self.cycles) == "inf":
            raise ValueError(
                "The 'duration' argument must be specified when 'cycles' is set to 'inf'. "
                "Please provide a positive duration value."
            )

        variables = self.opsys.get_variable_params()
        variable_values = {v: (v.value, v.value) for v in variables}

        initial_mf = float(self.TheTool.InitialMeritFunction)

        if duration is None:
            base_meta = self._base_run(show_progress=show_progress, **specified_settings)
        else:
            base_meta = self._base_run_with_timeout(
                duration, show_progress=show_progress, expect_finite_completion=False, **specified_settings
            )

        final_mf = float(self.TheTool.CurrentMeritFunction)
        logger.info(
            "Local optimization completed. Initial merit function: %.6g, Final merit function: %.6g",
            initial_mf,
            final_mf,
        )

        for v in variables:
            init_value, _ = variable_values[v]
            new_value = v.value
            variable_values[v] = (init_value, new_value)
            if init_value != new_value:
                v._mark_changed(check_status=False)

        self.opsys._auto_check_status(severity="MajorValueChanges")

        settings_cache = self.get_last_settings()
        meta = LocalOptimizationExecMetadata(
            **base_meta.asdict(),
            initial_merit_function=initial_mf,
            final_merit_function=final_mf,
            algorithm=settings_cache["algorithm"],
            cycles=settings_cache["cycles"],
            num_targets=num_targets,
            num_variables=num_variables,
        )
        return LocalOptimizationOutput(meta, variable_values, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        algorithm: _TY_OPT_ALG_TYPE | None = None,
        cycles: _TY_OPT_CYCLES_TYPE | int | None = None,
        num_cores: int | Literal["auto"] | None = None,
        **_,
    ) -> SettingsView:
        """Specify / retrieve values for the local optimization settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        algorithm : {"damped least squares", "dls", "orthogonal descent", "od"}
            The optimization algorithm to use.

            Default: None, meaning this setting will not be updated.

        cycles : {"auto", "1", "5", "10", "50", "inf", "infinite"} | int
            The number of optimization cycles to perform.

            Default: None, meaning this setting will not be updated.

        num_cores : int | "auto"
            The number of CPU cores to use for optimization.

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        settings : :class:`.SettingsView`
            A view of the underlying settings.
        """
        return super().settings(
            lock=lock,
            **filter_none_to_dict(algorithm=algorithm, cycles=cycles, num_cores=num_cores),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        algorithm: _TY_OPT_ALG_TYPE | None = None,
        cycles: _TY_OPT_CYCLES_TYPE | int | None = None,
        num_cores: int | Literal["auto"] | None = None,
        **_,
    ) -> Generator[SettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        algorithm : {"damped least squares", "dls", "orthogonal descent", "od"}
            The optimization algorithm to use.

            Default: None, meaning this setting will not be updated.

        cycles : {"auto", "1", "5", "10", "50", "inf", "infinite"} | int
            The number of optimization cycles to perform.

            Default: None, meaning this setting will not be updated.

        num_cores : int | "auto"
            The number of CPU cores to use for optimization.

            Default: None, meaning this setting will not be updated.

        Yields
        ------
        :class:`.SettingsView`
            A view object of the underlying settings.
        """
        with super().temp_settings(
            lock=lock,
            **filter_none_to_dict(algorithm=algorithm, cycles=cycles, num_cores=num_cores),
        ) as settings_view:
            yield settings_view
