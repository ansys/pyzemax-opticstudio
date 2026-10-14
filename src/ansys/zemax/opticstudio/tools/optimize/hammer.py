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

"""Hammer optimization tool related classes."""

from contextlib import contextmanager
import logging
from typing import Generator, Iterable, Literal

from ..._setting_info import _SettingInfo, _validate_num_cores
from ...enums.tools import ToolType
from ...results.outputs.tools.optimize.local import (
    HammerOptimizationExecMetadata,
    HammerOptimizationOutput,
)
from ...task import SettingsView, Task
from ...utilities._type_aliases import ConvertableToRealScalarQuantityTy
from ...utilities.misc import filter_none_to_dict
from ..tool import Tool
from .local import _TY_OPT_ALG_TYPE, _convert_algorithm, _validate_algorithm

logger = logging.getLogger(__name__)


class HammerOptimizationTool(Tool):
    """A representation of the Hammer optimization tool from the ZOS-API."""

    _setting_metadata = {
        "algorithm": _SettingInfo("Algorithm", validator=_validate_algorithm, converter=_convert_algorithm),
        "num_cores": _SettingInfo("NumberOfCores", validator=_validate_num_cores),
    }

    def __init__(self, opsys=None):
        """Initialize the tool."""
        super().__init__(ToolType.HammerOptimization, opsys)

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
        num_cores: int | Literal["auto"] | None = None,
        duration: ConvertableToRealScalarQuantityTy = "10 s",
        **_,
    ) -> HammerOptimizationOutput:
        """Execute the hammer optimization with the specified settings.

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

        num_cores : int | "auto"
            The number of CPU cores to use for optimization.

            Default: None, such that the current value of this setting is used.

        duration : :class:`pint.Quantity` | float | int | str
            The duration of the optimization. Can be specified as a string (e.g., "10 s", "1 min") or a numeric
            value representing seconds.

            Default: "10 s"

        Returns
        -------
        out : :class:`.HammerOptimizationOutput`
            The results of the hammer optimization execution.
        """
        num_targets = int(self.TheTool.Targets)
        num_variables = int(self.TheTool.Variables)
        if num_targets == 0:
            raise RuntimeError(
                "Hammer optimization cannot be run as there are no targets defined in the merit function."
            )
        if num_variables == 0:
            raise RuntimeError("Hammer optimization cannot be run as there are no variables defined in the system.")

        if duration is None:
            raise ValueError("The 'duration' argument must be specified!")

        variables = self.opsys.get_variable_params()
        variable_values = {v: (v.value, v.value) for v in variables}

        initial_mf = float(self.TheTool.InitialMeritFunction)

        base_meta = self._base_run_with_timeout(
            duration,
            show_progress=show_progress,
            expect_finite_completion=False,
            **filter_none_to_dict(algorithm=algorithm, num_cores=num_cores),
        )

        final_mf = float(self.TheTool.CurrentMeritFunction)
        logger.info(
            "Hammer optimization completed. Initial merit function: %.6g, Final merit function: %.6g",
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
        meta = HammerOptimizationExecMetadata(
            **base_meta.asdict(),
            initial_merit_function=initial_mf,
            final_merit_function=final_mf,
            algorithm=settings_cache["algorithm"],
            num_targets=num_targets,
            num_variables=num_variables,
            num_systems_evaluated=int(self.TheTool.Systems),
        )
        return HammerOptimizationOutput(meta, variable_values, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        algorithm: _TY_OPT_ALG_TYPE | None = None,
        num_cores: int | Literal["auto"] | None = None,
        **_,
    ) -> SettingsView:
        """Specify / retrieve values for the hammer optimization settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        algorithm : {"damped least squares", "dls", "orthogonal descent", "od"}
            The optimization algorithm to use.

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
            **filter_none_to_dict(algorithm=algorithm, num_cores=num_cores),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        algorithm: _TY_OPT_ALG_TYPE | None = None,
        num_cores: int | Literal["auto"] | None = None,
        **_,
    ) -> Generator[SettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        algorithm : {"damped least squares", "dls", "orthogonal descent", "od"}
            The optimization algorithm to use.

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
            **filter_none_to_dict(algorithm=algorithm, num_cores=num_cores),
        ) as settings_view:
            yield settings_view
