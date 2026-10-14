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

"""Global search optimization tool related classes."""

from contextlib import contextmanager
import logging
from pathlib import Path
from typing import Generator, Iterable, Literal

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


def _validate_to_folder(value, opsys, *_):
    if isinstance(value, str) and value.casefold() == "default":
        value = opsys.filepath.parent

    filepath = Path(value).resolve()
    filepath.mkdir(parents=True, exist_ok=True)
    if not filepath.is_dir():
        raise ValueError(f"The specified path '{filepath}' is not a valid directory.")
    return str(filepath)


def _convert_to_folder(value, opsys, *_):
    if not value:
        value = opsys.filepath.parent
    return Path(value).resolve()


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
            min_version=AZOSVersion("27 R1"),
        ),
        "output_path": _SettingInfo(
            "GetOutputPath/SetOutputPath",
            validator=_validate_to_folder,
            converter=_convert_to_folder,
            min_version=AZOSVersion("27 R1"),
        ),
    }

    def __init__(self, opsys=None):
        """Initialize the tool."""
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

    @property
    def output_path(self) -> Path:
        """The folder where the generated candidate designs will be saved."""
        return self.settings_view.output_path

    @output_path.setter
    def output_path(self, value: Path | str):
        self.settings_view.output_path = value

    def _check_existing_design_files(
        self,
        output_path: Path | str | None = None,
        filtering_level: _TY_FILTERING_LEVEL | None = None,
        num_to_save: int | None = None,
    ):
        from ...launcher import get_zos

        if self._setting_metadata["output_path"].is_supported:
            requested_to_folder = output_path if output_path is not None else self.output_path
            if requested_to_folder == "default":
                requested_to_folder = self.opsys.filepath.parent
        else:
            requested_to_folder = self.opsys.filepath.parent

        instance_id = get_zos().metadata.instance_id
        if self._setting_metadata["filtering"].is_supported:
            filtering_level = filtering_level if filtering_level is not None else self.filtering
            levels = ["off", "low", "medium", "high", "very high"]
            pattern = f"GLOPT_L{levels.index(filtering_level)}_{instance_id:0>4d}_*.zmx"
        else:
            pattern = f"GLOPT_{instance_id:0>4d}_*.zmx"

        num_to_save = num_to_save or self.num_designs
        if existing_design_files := sorted(Path(requested_to_folder).glob(pattern)):
            logger.warning(
                "Existing design files in '%s', with name format '%s', from %d to %d will be overwritten "
                "by the new global search optimization execution.",
                requested_to_folder,
                pattern,
                1,
                min(len(existing_design_files), num_to_save),
            )

            if len(existing_design_files) > num_to_save:
                logger.warning(
                    "There are %d existing design files in '%s', with name format '%s', but the current global "
                    "search optimization execution is set to save only %d designs. The extra %d existing design "
                    "files will be left untouched - but note that this may cause later confusion as those designs "
                    "will be from a different global search execution than the new designs being generated.",
                    len(existing_design_files),
                    requested_to_folder,
                    pattern,
                    num_to_save,
                    len(existing_design_files) - num_to_save,
                )
        else:
            logger.info(
                "Design files, with name format '%s', from %d to %d will be saved to: '%s'",
                pattern,
                1,
                num_to_save,
                requested_to_folder,
            )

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
        output_path: Path | str | None = None,
        duration: ConvertableToRealScalarQuantityTy = "1 min",
        **_,
    ) -> GlobalSearchOptimizationOutput:
        """Execute the global search optimization with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar of the progress.

            Default: True

        algorithm : {"damped least squares", "dls", "orthogonal descent", "od"}
            The optimization algorithm to use.

            Default: None, such that the current value of this setting is used.

        num_cores : int | "auto"
            The number of CPU cores to use for optimization.

            Default: None, such that the current value of this setting is used.

        num_designs : int
            The number of designs to save during the global search optimization. Must be a multiple of
            10 between 10 and 100.

            Default: None, such that the current value of this setting is used.

        filtering : {"off", "low", "medium", "high", "very high"}
            The filtering level used to filter out similar designs during the global search optimization.

            Default: None, such that the current value of this setting is used.

        output_path : pathlib.Path | str
            The folder where the generated candidate designs will be saved.

            Default: None, such that the current value of this setting is used.

        duration : :class:`pint.Quantity` | float | int | str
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

        self._check_existing_design_files(output_path=output_path, filtering_level=filtering, num_to_save=num_designs)

        base_meta = self._base_run_with_timeout(
            duration,
            show_progress=show_progress,
            expect_finite_completion=False,
            **filter_none_to_dict(
                algorithm=algorithm,
                num_cores=num_cores,
                num_designs=num_designs,
                filtering=filtering,
                output_path=output_path,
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

        if self._setting_metadata["output_path"].is_supported:
            designs_path = Path(settings_cache["output_path"])
        else:
            designs_path = self.opsys.filepath.parent

        meta = GlobalSearchOptimizationExecMetadata(
            **base_meta.asdict(),
            num_designs_saved=stg_num_designs,
            designs_path=designs_path,
            filtering_level=settings_cache["filtering"] if self._setting_metadata["filtering"].is_supported else None,
            initial_merit_function=initial_mf,
            local_algorithm=settings_cache["algorithm"],
            num_targets=num_targets,
            num_variables=num_variables,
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
        output_path: Path | str | None = None,
        **_,
    ) -> SettingsView:
        """Specify / retrieve values for the global search settings.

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

        num_designs : int
            The number of designs to save during the global search optimization. Must be a multiple of
            10 between 10 and 100.

            Default: None, meaning this setting will not be updated.

        filtering : {"off", "low", "medium", "high", "very high"}
            The filtering level used to filter out similar designs during the global search optimization.

            Default: None, meaning this setting will not be updated.

        output_path : pathlib.Path | str
            The folder where the generated candidate designs will be saved.

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        settings : :class:`.SettingsView`
            A view of the underlying settings.
        """
        return super().settings(
            lock=lock,
            **filter_none_to_dict(
                algorithm=algorithm,
                num_cores=num_cores,
                num_designs=num_designs,
                filtering=filtering,
                output_path=output_path,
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
        output_path: Path | str | None = None,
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

        num_designs : int
            The number of designs to save during the global search optimization. Must be a multiple of
            10 between 10 and 100.

            Default: None, meaning this setting will not be updated.

        filtering : {"off", "low", "medium", "high", "very high"}
            The filtering level used to filter out similar designs during the global search optimization.

            Default: None, meaning this setting will not be updated.

        output_path : pathlib.Path | str
            The folder where the generated candidate designs will be saved.

            Default: None, meaning this setting will not be updated.

        Yields
        ------
        :class:`.SettingsView`
            A view object of the underlying settings.
        """
        with super().temp_settings(
            lock=lock,
            **filter_none_to_dict(
                algorithm=algorithm,
                num_cores=num_cores,
                num_designs=num_designs,
                filtering=filtering,
                output_path=output_path,
            ),
        ) as settings_view:
            yield settings_view
