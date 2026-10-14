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

"""NSC sequence selector tool related classes."""

from contextlib import contextmanager
import logging
from pathlib import Path
import re
from typing import Generator, Iterable, Literal

from .._setting_info import _SettingInfo
from ..enums.tools import ToolType
from ..results.outputs.tools.nsc_sequence_selector import (
    NscSequenceGenerationExecMetadata,
    NscSequenceGenerationOutput,
)
from ..task import SettingsView, Task
from ..utilities.misc import filter_none_to_dict, has_path
from ..utilities.units import dimensionless_quantity
from ..versioning import AZOSVersion
from .tool import Tool

logger = logging.getLogger(__name__)


class NscSequenceGeneratorToolBase(Tool):
    """A class representing sequence generation tools."""

    _setting_metadata = {
        "enable_auto_grouping": _SettingInfo("DoAutoGrouping", min_version=AZOSVersion("25R2.04")),
        "add_to_group": _SettingInfo("AddToGroup", min_version=AZOSVersion("25R2.04")),
    }

    _only_enabled_for = "nsc"

    def __init__(
        self,
        selector_method: Literal["SelectViaZRDOrPAFGeneration", "SelectStraightThroughPathsGeneration"],
        opsys=None,
    ):
        """Initialize the tool."""
        super().__init__(ToolType.SequenceSelector, opsys=opsys, defer_sview_init=True)

        getattr(self.TheTool, selector_method)()
        self._initialize(self.TheTool.GenerationSettings.__implementation__, has_interface=True)

    @property
    def enable_auto_grouping(self) -> bool:
        """Whether to automatically group generated surfaces."""
        return self.settings_view.enable_auto_grouping

    @enable_auto_grouping.setter
    def enable_auto_grouping(self, value: bool):
        self.settings_view.enable_auto_grouping = value

    @property
    def add_to_group(self) -> str | None:
        """The name of the group to add generated sequences to."""
        return self.settings_view.add_to_group

    @add_to_group.setter
    def add_to_group(self, value: str | None):
        self.settings_view.add_to_group = value

    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        clear_existing: bool = True,
        enable_auto_grouping: bool | None = None,
        add_to_group: str | None = None,
        **kwargs,
    ) -> NscSequenceGenerationOutput:
        """Execute the sequence generation with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar of the sequence generation tool progress.

            Default: False

        clear_existing : bool
            Whether to clear existing sequences and groups before generation.

            Default: True

        enable_auto_grouping : bool
            Whether to automatically group the generated sequences.

            Default: None, such that the current value of this setting is used.

        add_to_group : str
            The name of an existing group to add generated sequences to. If the specified group does not
            exist, a new group with the specified name will be created and the generated sequences will be
            added to it.

            If ``enable_auto_grouping`` is set to ``True``, the ``add_to_group`` setting will be ignored.

            Default: None, such that the current value of this setting is used.

        kwargs : Keyword Arguments
            Additional keyword arguments for generation, such as ZRD reading settings for the
            :class:`.NscSequenceGeneratorViaRayDatabaseTool`. See individual tool classes for supported
            additional settings.

        Returns
        -------
        out : :class:`.NscSequenceGenerationOutput`
            The output of the sequence generation execution.
        """
        from ..launcher import get_zos

        zos = get_zos()
        TheTool = self.TheTool

        curr_num_sequences = 0
        curr_groups: set[str] = set()
        if clear_existing:
            TheTool.ClearAll()
        else:
            curr_num_sequences = int(TheTool.NumberOfSequences)
            if zos.version >= AZOSVersion("25R2.04"):
                curr_groups = set(str(TheTool.GetGroupNameAt(i)) for i in range(TheTool.NumberOfGroups))

        base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                enable_auto_grouping=enable_auto_grouping,
                add_to_group=add_to_group,
                **kwargs,
            ),
        )

        settings_cache = self.get_last_settings()

        stg_auto_group: bool = settings_cache["enable_auto_grouping"]
        stg_add_to_group: str | None = settings_cache["add_to_group"]

        new_num_sequences = int(TheTool.NumberOfSequences)
        gen_groups: list[str] = []
        if (stg_auto_group or stg_add_to_group is not None) and zos.version >= AZOSVersion("25R2.04"):
            for i in range(TheTool.NumberOfGroups):
                group = str(TheTool.GetGroupNameAt(i))
                if group in curr_groups:
                    continue

                # Perform smart renaming of groups based on possible aliases of source and detector objects
                if source_match := re.search(r"Source(\d+)", group):
                    source_num = int(source_match.group(1))
                    source = self.opsys[source_num]
                    if source.has_alias:
                        new_group_name = group.replace(f"Source{source_num}", source.name.replace(" ", "_"))
                        TheTool.RenameGroup(group, new_group_name)
                        logger.debug(
                            "Renamed group '%s' to '%s' based on alias of source %d",
                            group,
                            new_group_name,
                            source_num,
                        )
                        gen_groups.append(new_group_name)
                        continue

                if detector_match := re.search(r"Detector(\d+)", group):
                    detector_num = int(detector_match.group(1))
                    detector = self.opsys[detector_num]
                    if detector.has_alias:
                        new_group_name = group.replace(f"Detector{detector_num}", detector.name.replace(" ", "_"))
                        TheTool.RenameGroup(group, new_group_name)
                        logger.debug(
                            "Renamed group '%s' to '%s' based on alias of detector %d",
                            group,
                            new_group_name,
                            detector_num,
                        )
                        gen_groups.append(new_group_name)
                        continue

                gen_groups.append(group)

        meta = NscSequenceGenerationExecMetadata(
            **base_meta.asdict(),
            num_sequences=new_num_sequences - curr_num_sequences,
            groups=gen_groups,
        )
        return NscSequenceGenerationOutput(meta, name=name)


class NscSequenceGeneratorStraightThroughPathsTool(NscSequenceGeneratorToolBase):
    """A class representing straight-through paths generation mode of the Sequence Selector tool."""

    _setting_metadata = {
        **NscSequenceGeneratorToolBase._setting_metadata,
        "end_with_detector": _SettingInfo("EndWithDetector"),
    }

    def __init__(self, opsys=None):
        """Initialize the tool."""
        super().__init__("SelectStraightThroughPathsGeneration", opsys=opsys)

    @property
    def end_with_detector(self) -> bool:
        """Whether to only generate sequences that end with a detector."""
        return self.settings_view.end_with_detector

    @end_with_detector.setter
    def end_with_detector(self, value: bool):
        self.settings_view.end_with_detector = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        clear_existing: bool = True,
        enable_auto_grouping: bool | None = None,
        add_to_group: str | None = None,
        end_with_detector: bool | None = None,
        **_,
    ) -> NscSequenceGenerationOutput:
        """Execute the sequence generation with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar of the sequence generation tool progress.

            Default: False

        clear_existing : bool
            Whether to clear existing sequences and groups before generation.

            Default: True

        enable_auto_grouping : bool
            Whether to automatically group the generated sequences.

            Default: None, such that the current value of this setting is used.

        add_to_group : str
            The name of an existing group to add generated sequences to. If the specified group does not
            exist, a new group with the specified name will be created and the generated sequences will be
            added to it.

            If ``enable_auto_grouping`` is set to ``True``, the ``add_to_group`` setting will be ignored.

            Default: None, such that the current value of this setting is used.

        end_with_detector : bool
            Whether to only generate sequences that end with a detector.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.NscSequenceGenerationOutput`
            The output of the sequence generation execution.
        """
        return super().run(
            name=name,
            show_progress=show_progress,
            clear_existing=clear_existing,
            enable_auto_grouping=enable_auto_grouping,
            add_to_group=add_to_group,
            end_with_detector=end_with_detector,
        )

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        enable_auto_grouping: bool | None = None,
        add_to_group: str | None = None,
        end_with_detector: bool | None = None,
        **_,
    ) -> SettingsView:
        """Specify / retrieve values for the sequence generation settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        enable_auto_grouping : bool
            Whether to automatically group the generated sequences.

            Default: None, meaning this setting will not be updated.

        add_to_group : str
            The name of an existing group to add generated sequences to. If the specified group does not
            exist, a new group with the specified name will be created and the generated sequences will be
            added to it.

            If ``enable_auto_grouping`` is set to ``True``, the ``add_to_group`` setting will be ignored.

            Default: None, meaning this setting will not be updated.

        end_with_detector : bool
            Whether to only generate sequences that end with a detector.

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        settings : :class:`.SettingsView`
            A view object of the underlying settings.
        """
        return super().settings(
            lock=lock,
            **filter_none_to_dict(
                enable_auto_grouping=enable_auto_grouping,
                add_to_group=add_to_group,
                end_with_detector=end_with_detector,
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        enable_auto_grouping: bool | None = None,
        add_to_group: str | None = None,
        end_with_detector: bool | None = None,
        **_,
    ) -> Generator[SettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        enable_auto_grouping : bool
            Whether to automatically group the generated sequences.

            Default: None, meaning this setting will not be updated.

        add_to_group : str
            The name of an existing group to add generated sequences to. If the specified group does not
            exist, a new group with the specified name will be created and the generated sequences will be
            added to it.

            If ``enable_auto_grouping`` is set to ``True``, the ``add_to_group`` setting will be ignored.

            Default: None, meaning this setting will not be updated.

        end_with_detector : bool
            Whether to only generate sequences that end with a detector.

            Default: None, meaning this setting will not be updated.

        Yields
        ------
        :class:`.SettingsView`
            A view object of the underlying settings.
        """
        with super().temp_settings(
            lock=lock,
            **filter_none_to_dict(
                enable_auto_grouping=enable_auto_grouping,
                add_to_group=add_to_group,
                end_with_detector=end_with_detector,
            ),
        ) as settings_view:
            yield settings_view


_Ty_SortByType = Literal[
    "TotalEndingFlux",
    "NumberOfObjectsStruck",
    "NumberOfBranches",
    "LastObjectStruck",
    "NumberOfUniqueObjectsStruct",
    "AverageOpticalPathLength",
    "NumberOfDiffractionEvents",
]


def _validate_zrd_file(value, opsys, *_):
    if not value:
        return opsys.filepath.with_suffix(".ZRD").name

    if has_path(value):
        raise ValueError("ZRD file is not allowed to have a path component")

    if isinstance(value, str):
        if value.casefold() == "default":
            value = opsys.filepath.with_suffix(".ZRD").name

    pvalue = opsys.filepath.parent / value
    if not pvalue.is_file():
        raise FileNotFoundError(
            f"ZRD file '{value}' does not exist in the same directory as the lens file '{opsys.filepath}'"
        )

    return pvalue.name


def _validate_relative_min_flux(value, *_):
    qv = dimensionless_quantity(value).m
    if qv < 0 or qv > 1:
        raise ValueError("Relative minimum flux must be between 0 and 1")
    return qv


class NscSequenceGeneratorViaRayDatabaseTool(NscSequenceGeneratorToolBase):
    """A class representing Via ZRD or PAF generation mode of the Sequence Selector tool."""

    _setting_metadata = {
        **NscSequenceGeneratorToolBase._setting_metadata,
        "zrd_file": _SettingInfo("RayDatabaseFile", validator=_validate_zrd_file),
        "ray_filter": _SettingInfo("FilterString"),
        "relative_min_flux": _SettingInfo("RelativeMinimumFlux", validator=_validate_relative_min_flux),
        "sort_by": _SettingInfo("SortBy"),
    }

    def __init__(self, opsys=None):
        """Initialize the tool."""
        super().__init__("SelectViaZRDOrPAFGeneration", opsys=opsys)

    @property
    def zrd_file(self) -> Path:
        """The ZRD file to use for generation."""
        return self.settings_view.zrd_file

    @zrd_file.setter
    def zrd_file(self, value: str | Path):
        self.settings_view.zrd_file = value

    @property
    def ray_filter(self) -> str:
        """The ray filter string to apply when reading the ZRD file."""
        return self.settings_view.ray_filter

    @ray_filter.setter
    def ray_filter(self, value: str):
        self.settings_view.ray_filter = value

    @property
    def relative_min_flux(self) -> float:
        """The relative minimum flux threshold to apply when reading the ZRD file."""
        return self.settings_view.relative_min_flux

    @relative_min_flux.setter
    def relative_min_flux(self, value: float):
        self.settings_view.relative_min_flux = value

    @property
    def sort_by(self) -> _Ty_SortByType:
        """The metric by which to sort rays when reading the ZRD file."""
        return self.settings_view.sort_by

    @sort_by.setter
    def sort_by(self, value: _Ty_SortByType):
        self.settings_view.sort_by = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        clear_existing: bool = True,
        enable_auto_grouping: bool | None = None,
        add_to_group: str | None = None,
        zrd_file: str | Path | None = None,
        ray_filter: str | None = None,
        relative_min_flux: float | None = None,
        sort_by: _Ty_SortByType | None = None,
        **_,
    ) -> NscSequenceGenerationOutput:
        """Execute the sequence generation with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar of the sequence generation tool progress.

            Default: False

        clear_existing : bool
            Whether to clear existing sequences and groups before generation.

            Default: True

        enable_auto_grouping : bool
            Whether to automatically group the generated sequences.

            Default: None, such that the current value of this setting is used.

        add_to_group : str
            The name of an existing group to add generated sequences to. If the specified group does not
            exist, a new group with the specified name will be created and the generated sequences will be
            added to it.

            If ``enable_auto_grouping`` is set to ``True``, the ``add_to_group`` setting will be ignored.

            Default: None, such that the current value of this setting is used.

        zrd_file : str | pathlib.Path
            The ZRD file to use for generation. Setting this to "default" will result in an attempt to use a
            ZRD file with the same name as the lens file in the same directory.

            Default: None, such that the current value of this setting is used.

        ray_filter : str
            The ray filter string to apply when reading the ZRD file.

            Default: None, such that the current value of this setting is used.

        relative_min_flux : float
            The relative minimum flux threshold to apply when reading the ZRD file.

            Default: None, such that the current value of this setting is used.

        sort_by : {"TotalEndingFlux", "NumberOfObjectsStruck", "NumberOfBranches", "LastObjectStruck",
            "NumberOfUniqueObjectsStruct", "AverageOpticalPathLength", "NumberOfDiffractionEvents"}

            The metric by which to sort sequences generated when reading the ZRD file.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.NscSequenceGenerationOutput`
            The output of the sequence generation execution.
        """
        return super().run(
            name=name,
            show_progress=show_progress,
            clear_existing=clear_existing,
            enable_auto_grouping=enable_auto_grouping,
            add_to_group=add_to_group,
            zrd_file=zrd_file,
            ray_filter=ray_filter,
            relative_min_flux=relative_min_flux,
            sort_by=sort_by,
        )

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        enable_auto_grouping: bool | None = None,
        add_to_group: str | None = None,
        zrd_file: str | Path | None = None,
        ray_filter: str | None = None,
        relative_min_flux: float | None = None,
        sort_by: _Ty_SortByType | None = None,
        **_,
    ) -> SettingsView:
        """Specify / retrieve values for the sequence generation settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        enable_auto_grouping : bool
            Whether to automatically group the generated sequences.

            Default: None, meaning this setting will not be updated.

        add_to_group : str
            The name of an existing group to add generated sequences to. If the specified group does not
            exist, a new group with the specified name will be created and the generated sequences will be
            added to it.

            If ``enable_auto_grouping`` is set to ``True``, the ``add_to_group`` setting will be ignored.

            Default: None, meaning this setting will not be updated.

        zrd_file : str | pathlib.Path
            The ZRD file to use for generation. Setting this to "default" will result in an attempt to use a
            ZRD file with the same name as the lens file in the same directory.

            Default: None, meaning this setting will not be updated.

        ray_filter : str
            The ray filter string to apply when reading the ZRD file.

            Default: None, meaning this setting will not be updated.

        relative_min_flux : float
            The relative minimum flux threshold to apply when reading the ZRD file.

            Default: None, meaning this setting will not be updated.

        sort_by : {"TotalEndingFlux", "NumberOfObjectsStruck", "NumberOfBranches", "LastObjectStruck",
            "NumberOfUniqueObjectsStruct", "AverageOpticalPathLength", "NumberOfDiffractionEvents"}

            The metric by which to sort sequences generated when reading the ZRD file.

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        settings : :class:`.SettingsView`
            A view object of the underlying settings.
        """
        return super().settings(
            lock=lock,
            **filter_none_to_dict(
                enable_auto_grouping=enable_auto_grouping,
                add_to_group=add_to_group,
                zrd_file=zrd_file,
                ray_filter=ray_filter,
                relative_min_flux=relative_min_flux,
                sort_by=sort_by,
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        enable_auto_grouping: bool | None = None,
        add_to_group: str | None = None,
        zrd_file: str | Path | None = None,
        ray_filter: str | None = None,
        relative_min_flux: float | None = None,
        sort_by: _Ty_SortByType | None = None,
        **_,
    ) -> Generator[SettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        enable_auto_grouping : bool
            Whether to automatically group the generated sequences.

            Default: None, meaning this setting will not be updated.

        add_to_group : str
            The name of an existing group to add generated sequences to. If the specified group does not
            exist, a new group with the specified name will be created and the generated sequences will be
            added to it.

            If ``enable_auto_grouping`` is set to ``True``, the ``add_to_group`` setting will be ignored.

            Default: None, meaning this setting will not be updated.

        zrd_file : str | pathlib.Path
            The ZRD file to use for generation. Setting this to "default" will result in an attempt to use a
            ZRD file with the same name as the lens file in the same directory.

            Default: None, meaning this setting will not be updated.

        ray_filter : str
            The ray filter string to apply when reading the ZRD file.

            Default: None, meaning this setting will not be updated.

        relative_min_flux : float
            The relative minimum flux threshold to apply when reading the ZRD file.

            Default: None, meaning this setting will not be updated.

        sort_by : {"TotalEndingFlux", "NumberOfObjectsStruck", "NumberOfBranches", "LastObjectStruck",
            "NumberOfUniqueObjectsStruct", "AverageOpticalPathLength", "NumberOfDiffractionEvents"}

            The metric by which to sort sequences generated when reading the ZRD file.

            Default: None, meaning this setting will not be updated.

        Yields
        ------
        :class:`.SettingsView`
            A view object of the underlying settings.
        """
        with super().temp_settings(
            lock=lock,
            **filter_none_to_dict(
                enable_auto_grouping=enable_auto_grouping,
                add_to_group=add_to_group,
                zrd_file=zrd_file,
                ray_filter=ray_filter,
                relative_min_flux=relative_min_flux,
                sort_by=sort_by,
            ),
        ) as settings_view:
            yield settings_view
