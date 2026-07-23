# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
#
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

# pyright: reportReturnType=false

"""Global search optimization tool related classes."""

from contextlib import contextmanager
import logging
from typing import Iterable, Literal

import numpy as np

from ..._setting_info import _SettingInfo, _validate_num_cores
from ...enums.tools import ToolType
from ...results.outputs.tools.optimize.global_search import (
    GlobalSearchOptimizationExecMetadata,
    GlobalSearchOptimizationOutput,
)
from ...task import SettingsView, Task
from ...utilities._type_aliases import ConvertableToRealScalarQuantityTy
from ...utilities.misc import filter_none_to_dict
from ...versioning import AZOSVersion
from ..tool import Tool
from .local import _TY_OPT_ALG_TYPE, _convert_algorithm, _validate_algorithm

logger = logging.getLogger(__name__)


def _validate_num_designs(value, *_):
    value = int(value)
    if value % 10 != 0 or value < 10 or value > 100:
        raise ValueError("The number of designs must be a multiple of 10 between 10 and 100.")

    return f"Save_{value}"


def _convert_num_designs(value, *_):
    return int(value.split("_")[1])


_TY_FILTERING_LEVEL = Literal["off", "low", "medium", "high", "very high"]


def _validate_filtering(value, *_):
    if isinstance(value, str):
        match value.casefold():
            case "off":
                return "Off"
            case "low":
                return "Low"
            case "medium":
                return "Medium"
            case "high":
                return "High"
            case "very high":
                return "VeryHigh"

    raise ValueError("Filtering level must be one of: 'off', 'low', 'medium', 'high', 'very high'.")


def _convert_filtering(value, *_):
    match value:
        case "Off" | "Low" | "Medium" | "High":
            return value.lower()
        case "VeryHigh":
            return "very high"


class GlobalSearchOptimizationTool(Tool):
    """A representation of the Global Search optimization tool from the ZOS-API."""

    _setting_metadata = {
        "algorithm": _SettingInfo("Algorithm", validator=_validate_algorithm, converter=_convert_algorithm),
        "num_cores": _SettingInfo("NumberOfCores", validator=_validate_num_cores),
        "num_designs": _SettingInfo("NumberToSave", validator=_validate_num_designs, converter=_convert_num_designs),
        "filtering": _SettingInfo(
            "FilteringLevel",
            validator=_validate_filtering,
            converter=_convert_filtering,
            min_version=AZOSVersion("27R1"),
        ),
    }

    def __init__(self, opsys=None):
        """Construct the tool."""
        super().__init__(ToolType.GlobalOptimization, opsys)

    @property
    def algorithm(self) -> _TY_OPT_ALG_TYPE:
        """The algorithm used for local optimizations within the global search.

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

    @property
    def num_designs(self) -> int:
        """The number of designs to save during the global search optimization."""
        return self.settings_view.num_designs

    @num_designs.setter
    def num_designs(self, value: int):
        self.settings_view.num_designs = value

    @property
    def filtering(self) -> _TY_FILTERING_LEVEL:
        """The filtering level used to filter out similar designs during the global search optimization.

        Options are:

        - "off": No filtering
        - "low": Low filtering
        - "medium": Medium filtering
        - "high": High filtering
        - "very high": Very high filtering

        """
        return self.settings_view.filtering

    @filtering.setter
    def filtering(self, value: _TY_FILTERING_LEVEL):
        self.settings_view.filtering = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = True,
        algorithm: _TY_OPT_ALG_TYPE | None = None,
        num_cores: int | Literal["auto"] | None = None,
        num_designs: int | None = None,
        filtering: _TY_FILTERING_LEVEL | None = None,
        duration: ConvertableToRealScalarQuantityTy = "1 min",
        **_,
    ) -> GlobalSearchOptimizationOutput:
        """Execute the global search optimization with the specified settings.

        Parameters
        ----------
        show_progress : bool
            Whether to display a progress bar of the progress.

            Default: True

        algorithm : {"damped least squares", "dls", "orthogonal descent", "od"}, optional
            The optimization algorithm to use. If not provided, the current setting will be used.

        num_cores : int | Literal["auto"], optional
            The number of CPU cores to use for optimization. If not provided, the current setting will be used.

        num_designs : int, optional
            The number of designs to save during the global search optimization. Must be a multiple of
            10 between 10 and 100. If not provided, the current setting will be used.

        filtering : {"off", "low", "medium", "high", "very high"}, optional
            The filtering level used to filter out similar designs during the global search optimization. If not
            provided, the current setting will be used.

        duration : ConvertableToRealScalarQuantityTy
            The duration of the optimization. Can be specified as a string (e.g., "10 s", "1 min") or a numeric
            value representing seconds.

            Default: "1 min"

        Returns
        -------
        out : :class:`.GlobalSearchOptimizationOutput`
            The results of the global search optimization execution.
        """
        num_targets = int(self.TheTool.Targets)
        num_variables = int(self.TheTool.Variables)
        if num_targets == 0:
            raise RuntimeError(
                "Global search optimization cannot be run as there are no targets defined in the merit function."
            )
        if num_variables == 0:
            raise RuntimeError(
                "Global search optimization cannot be run as there are no variables defined in the system."
            )

        if duration is None:
            raise ValueError("The 'duration' argument must be specified!")

        variables = self.opsys.get_variable_params()
        initial_variable_values = {v: v.value for v in variables}

        initial_mf = float(self.TheTool.InitialMeritFunction)

        base_meta = self._base_run_with_timeout(
            duration,
            show_progress=show_progress,
            expect_finite_completion=False,
            **filter_none_to_dict(
                algorithm=algorithm,
                num_cores=num_cores,
                num_designs=num_designs,
                filtering=filtering,
            ),
        )

        best_mf = float(self.TheTool.CurrentMeritFunction(1))
        logger.info(
            "Global search optimization completed. Initial merit function: %.6g, Best merit function: %.6g",
            initial_mf,
            best_mf,
        )

        self.opsys._auto_check_status(severity="MajorValueChanges")

        settings_cache = self.get_last_settings()
        stg_num_designs: int = settings_cache["num_designs"]
        design_merits = np.array([float(self.TheTool.CurrentMeritFunction(i + 1)) for i in range(stg_num_designs)])

        meta = GlobalSearchOptimizationExecMetadata(
            **base_meta.asdict(),
            num_designs_saved=stg_num_designs,
            designs_path=self.opsys.filepath.parent,
            initial_merit_function=initial_mf,
            local_algorithm=settings_cache["algorithm"],
            num_targets=num_targets,
            num_variables=num_variables,
            num_cycles_completed=int(self.TheTool.Cycles),
            num_systems_evaluated=int(self.TheTool.Systems),
        )
        return GlobalSearchOptimizationOutput(meta, initial_variable_values, design_merits, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        algorithm: _TY_OPT_ALG_TYPE | None = None,
        num_cores: int | Literal["auto"] | None = None,
        num_designs: int | None = None,
        filtering: _TY_FILTERING_LEVEL | None = None,
        **_,
    ) -> SettingsView:
        """Get a settings view for the global search optimization tool.

        Parameters
        ----------
        lock : bool | str | Iterable[str], optional
            See :meth:`.Task.temp_settings`.

        algorithm : {"damped least squares", "dls", "orthogonal descent", "od"}, optional
            The optimization algorithm to set in the settings view.

        num_cores : int | "auto", optional
            The number of CPU cores to set in the settings view. If "auto", then the tool
            will automatically determine the optimal number of cores to use.

        num_designs : int, optional
            The number of designs to save during the global search optimization. Must be a multiple of
            10 between 10 and 100.

        filtering : {"off", "low", "medium", "high", "very high"}, optional
            The filtering level to set in the settings view.

        Returns
        -------
        settings : :class:`.SettingsView`
            A view of the underlying settings.
        """
        return super().settings(
            lock=lock,
            **filter_none_to_dict(
                algorithm=algorithm, num_cores=num_cores, num_designs=num_designs, filtering=filtering
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        algorithm: _TY_OPT_ALG_TYPE | None = None,
        num_cores: int | Literal["auto"] | None = None,
        num_designs: int | None = None,
        filtering: _TY_FILTERING_LEVEL | None = None,
        **_,
    ):
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str], optional
            See :meth:`.Task.temp_settings`.

        algorithm : {"damped least squares", "dls", "orthogonal descent", "od"}, optional
            The optimization algorithm to set in the settings view.

        num_cores : int | "auto", optional
            The number of CPU cores to set in the settings view. If "auto", then the tool
            will automatically determine the optimal number of cores to use.

        num_designs : int, optional
            The number of designs to save during the global search optimization. Must be a multiple of
            10 between 10 and 100.

        filtering : {"off", "low", "medium", "high", "very high"}, optional
            The filtering level to set in the settings view.
        """
        with super().temp_settings(
            lock=lock,
            **filter_none_to_dict(
                algorithm=algorithm, num_cores=num_cores, num_designs=num_designs, filtering=filtering
            ),
        ) as settings_view:
            yield settings_view
