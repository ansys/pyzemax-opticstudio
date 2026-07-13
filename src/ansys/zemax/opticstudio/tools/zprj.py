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

"""ZPRJ tool related classes."""

from contextlib import contextmanager
import logging
from pathlib import Path
from typing import Iterable, Literal

from .._setting_info import _SettingInfo
from ..enums.file_manager import _CH_TY_KNOWN_FOLDERS, _TY_KNOWN_FOLDERS, FileSource, KnownFolder
from ..enums.tools import ToolType
from ..results.outputs.tools.zprj import (
    CreateProjectArchiveExecMetadata,
    CreateProjectArchiveOutput,
    FileWithOverwrite,
    RestoreProjectArchiveExecMetadata,
    RestoreProjectArchiveOutput,
    _format_files_meta_overwrite,
)
from ..task import SettingsView, Task
from ..utilities.misc import filter_none_to_dict
from .tool import Tool

logger = logging.getLogger(__name__)


class CreateZPRJTool(Tool):
    """Tool to create a Zemax Project Archive from an OpticStudio system."""

    _setting_metadata = {
        "zprj_file": _SettingInfo("ZPRJFile"),
        "use_data_compression": _SettingInfo("UseDataCompression"),
        "overwrite": _SettingInfo("OverwriteExistingFile"),
    }

    _unreadable_settings = ("zprj_file", "overwrite")

    def __init__(self, opsys=None):
        """Construct the tool."""
        super().__init__(ToolType.CreateProject, opsys, defer_sview_init=True)
        self.__overwrite = False
        self.__zprj_file = Path(self.TheTool.GetArchiveFileName())

        if self.__zprj_file == Path("."):
            self.zprj_file = self.opsys.filepath.with_suffix(".zprj")
        else:
            self.zprj_file = self.__zprj_file.with_suffix(".zprj")
        self._initialize(self.TheTool, has_interface=True)

    @property
    def zprj_file(self) -> Path:
        """The Zemax Project Archive file to create."""
        return self.__zprj_file

    @zprj_file.setter
    def zprj_file(self, value: str | Path):
        self.__zprj_file = Path(value).with_suffix(".zprj")
        if self.__zprj_file.exists():
            logger.warning(
                f"The file '{self.__zprj_file.resolve()}' already exists. "
                "The tool will overwrite it if the overwrite is set to True."
            )

        self.TheTool.SetArchiveFileName(str(self.__zprj_file))

        result = Path(self.TheTool.GetArchiveFileName())

        try:
            result_norm = result.resolve()
        except:
            result_norm = result

        try:
            expect_norm = self.__zprj_file.resolve()
        except:
            expect_norm = self.__zprj_file

        if result_norm != expect_norm:
            raise ValueError(
                f"Failed to set the ZPRJ file to '{self.__zprj_file}'. Please make sure the path is valid."
            )

    @property
    def use_data_compression(self) -> bool:
        """Whether to use data compression in the Zemax Project Archive file."""
        return self.settings_view.use_data_compression

    @use_data_compression.setter
    def use_data_compression(self, value: bool):
        self.settings_view.use_data_compression = value

    @property
    def overwrite(self) -> bool:
        """Whether to overwrite an existing Zemax Project Archive file."""
        return self.__overwrite

    @overwrite.setter
    def overwrite(self, value: bool):
        self.__overwrite = bool(value)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        zprj_file: str | Path | None = None,
        use_data_compression: bool | None = None,
        overwrite: bool | None = None,
        **_,
    ) -> CreateProjectArchiveOutput:
        """Run the Create Zemax Project Archive tool.

        Parameters
        ----------
        name : str, optional
            Name for the output, by default None

        show_progress : bool, optional
            Whether to show progress during execution, by default False

        zprj_file : str | Path, optional
            Path to the Zemax Archive file to create, by default None

        use_data_compression : bool, optional
            Whether to use data compression in the Zemax Archive file, by default None

        overwrite : bool, optional
            Whether to overwrite the existing Zemax Archive file, by default None

        Returns
        -------
        CreateProjectArchiveOutput
            The output associated with the Create Zemax Project Archive execution.
        """
        if overwrite is not None:
            self.overwrite = overwrite

        if zprj_file is not None:
            self.zprj_file = zprj_file

        file = self.zprj_file

        if file.exists() and not self.overwrite:
            raise FileExistsError(f"The file '{file}' exists and overwrite is set to False.")

        base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(use_data_compression=use_data_compression),
        )
        settings_cache = self.get_last_settings()
        meta = CreateProjectArchiveExecMetadata(
            **base_meta.asdict(),
            zprj_file=settings_cache["zprj_file"],
            use_data_compression=settings_cache["use_data_compression"],
            overwrite=settings_cache["overwrite"],
        )

        return CreateProjectArchiveOutput(meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        zprj_file: str | Path | None = None,
        use_data_compression: bool | None = None,
        overwrite: bool | None = None,
        **_,
    ) -> SettingsView:
        """Specify / retrieve values for the Zemax Project Archive Creator settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        zprj_file : str | Path, optional
            The Zemax Project Archive file path.

            Default: None, meaning this setting will not be updated.

        use_data_compression : bool, optional
            Whether to use data compression in the Zemax Project Archive file.

            Default: None, meaning this setting will not be updated.

        overwrite : bool, optional
            Whether to overwrite the existing Zemax Project Archive file.

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        settings : :class:`.SettingsView`
            A view object of the underlying settings.
        """
        res = super().settings(
            lock,
            **filter_none_to_dict(zprj_file=zprj_file, use_data_compression=use_data_compression, overwrite=overwrite),
        )
        return res

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        zprj_file: str | Path | None = None,
        use_data_compression: bool | None = None,
        overwrite: bool | None = None,
        **_,
    ):
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        zprj_file : str | Path, optional
            The Zemax Project Archive file path.

            Default: None, meaning this setting will not be updated.

        use_data_compression : bool, optional
            Whether to use data compression in the Zemax Project Archive file.

            Default: None, meaning this setting will not be updated.

        overwrite : bool, optional
            Whether to overwrite the existing Zemax Project Archive file.

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        values : dict[str, Any]
            A dict of all the setting names and their corresponding values. Includes aliases
            as keys.
        """
        with super().temp_settings(
            lock,
            **filter_none_to_dict(zprj_file=zprj_file, use_data_compression=use_data_compression, overwrite=overwrite),
        ) as settings_view:
            yield settings_view


class RestoreZPRJTool(Tool):
    """Tool to restore an OpticStudio system from a Zemax Project Archive."""

    _setting_metadata = {
        "zprj_file": _SettingInfo("ZPRJFile"),
        "output_folder": _SettingInfo("OutputFolder"),
        "files_in_use": _SettingInfo("FilesInUse"),
        "additional_files": _SettingInfo("AdditionalFiles"),
        "all_to": _SettingInfo("AllTo"),
        "overwrite": _SettingInfo("OverwriteExistingFiles"),
    }

    _unreadable_settings = ("zprj_file", "output_folder", "files_in_use", "additional_files", "all_to", "overwrite")

    def __init__(self, opsys=None):
        """Construct the tool."""
        super().__init__(ToolType.RestoreProject, opsys, defer_sview_init=True)

        self.__zprj_file = None
        self.__output_folder = None
        self.__files_in_use = []
        self.__additional_files = []

        self._initialize(self.TheTool, has_interface=True)
        self._update_file_infos()

    def _update_files_in_use_info(self):
        """Update the list of files in use."""
        self.__files_in_use = []
        for i in range(self.TheTool.NumberOfFilesInArchive):
            net_file = self.TheTool.GetFile(i)
            file = FileWithOverwrite(
                name=net_file.Name,
                known_folder=KnownFolder[net_file.KnownFolder.ToString()],
                relative_path=net_file.RelativePath,
                source=FileSource[net_file.Source.ToString()],
                overwrite=False,
            )
            self.__files_in_use.append(file)

    def _update_additional_files_info(self):
        """Update the list of additional files."""
        self.__additional_files = []
        for i in range(self.TheTool.NumberOfAdditionalFiles):
            net_file = self.TheTool.GetAdditionalFile(i)
            file = FileWithOverwrite(
                name=net_file.Name,
                known_folder=KnownFolder[net_file.KnownFolder.ToString()],
                relative_path=net_file.RelativePath,
                source=FileSource[net_file.Source.ToString()],
                overwrite=False,
            )
            self.__additional_files.append(file)

    def _update_file_infos(self):
        """Update the file information from the tool."""
        self._update_files_in_use_info()
        self._update_additional_files_info()

    def show_current_cache(self):
        """Log the current file information."""
        logger.info(f"Current files in use:\n{_format_files_meta_overwrite(self.files_in_use)}")
        logger.info(f"Current additional files:\n{_format_files_meta_overwrite(self.additional_files)}")

    @property
    def zprj_file(self) -> Path | None:
        """The Zemax Project Archive file to restore."""
        return self.__zprj_file

    @zprj_file.setter
    def zprj_file(self, value: str | Path | None):
        """ZPRJ file setter.

        Note that setting the zprj file will automatically update the file information in the tool.
        It will set all the file to be not overwritten by default, which can be changed by setting
        the overwrite property or using the set_file_overwrite or set_group_overwrite methods.

        Parameters
        ----------
        value : str | Path | None
            The path to the Zemax Project Archive file.

        Raises
        ------
        ValueError
            If the path is invalid or the file cannot be set.
        """
        if value is None:
            self.__zprj_file = None
            return
        self.__zprj_file = Path(value).with_suffix(".zprj")
        self.TheTool.SetFileName(str(self.__zprj_file))
        result = Path(self.TheTool.ArchiveFile)
        try:
            result_norm = result.resolve()
        except:
            result_norm = result

        try:
            expect_norm = self.__zprj_file.resolve()
        except:
            expect_norm = self.__zprj_file

        if result_norm != expect_norm:
            raise ValueError(
                f"Failed to set the zprj file to '{self.__zprj_file}'. Please make sure the path is valid."
            )

        self._update_file_infos()

    @property
    def output_folder(self) -> Path | None:
        """The output folder where the files will be restored."""
        return self.__output_folder

    @output_folder.setter
    def output_folder(self, value: str | Path | None):
        if value is None:
            self.__output_folder = None
            return
        self.__output_folder = Path(value)
        self.TheTool.SetOutputFolder(str(self.__output_folder))
        result = Path(self.TheTool.GetOutputFolder())
        try:
            result_norm = result.resolve()
        except:
            result_norm = result

        try:
            expect_norm = self.__output_folder.resolve()
        except:
            expect_norm = self.__output_folder

        if result_norm != expect_norm:
            raise ValueError(
                f"Failed to set the output folder to '{self.__output_folder}'. Please make sure the path is valid."
            )

    @property
    def files_in_use(self) -> list[FileWithOverwrite]:
        """The list of files in use."""
        return self.__files_in_use

    @files_in_use.setter
    def files_in_use(self, value: list[FileWithOverwrite]):
        """Set the source of each file in use based on the provided mapping.

        Parameters
        ----------
        value : list[:class:`.FileWithOverwrite`]
            The list of files in use.
        """
        self.__files_in_use = value

    @property
    def additional_files(self) -> list[FileWithOverwrite]:
        """The list of additional files."""
        return self.__additional_files

    @additional_files.setter
    def additional_files(self, value: list[FileWithOverwrite]):
        """Set the list of additional files."""
        self.__additional_files = value

    @property
    def all_to(self) -> str:
        """The current file source setting across all files in use.

        Returns ``'project'`` if every file uses the project source,
        ``'root'`` if every file uses the root source, or ``'mixed'`` otherwise.
        """
        res_project = []
        for file in self.files_in_use:
            if file.known_folder != KnownFolder.Project:
                res_project.append(file.source == FileSource.Project)
            else:
                res_project.append(True)

        res_root = []
        for file in self.files_in_use:
            if file.known_folder != KnownFolder.Project:
                res_root.append(file.source == FileSource.Root)
            else:
                res_root.append(True)

        if all(res_project):
            return "project"
        elif all(res_root):
            return "root"
        else:
            return "mixed"

    @all_to.setter
    def all_to(self, value: Literal["project", "root", "mixed"]):
        """Set all files to have the same source."""
        if value.casefold() == "project":
            self.TheTool.SetAllFilesToProject()
            for file in self.__files_in_use:
                file.source = FileSource.Project
        elif value.casefold() == "root":
            self.TheTool.SetAllFilesToRoot()
            skipped_project_files = []
            for file in self.__files_in_use:
                if file.known_folder == KnownFolder.Project:
                    skipped_project_files.append(file)
                    continue
                file.source = FileSource.Root
            if len(skipped_project_files) > 0:
                logger.warning(
                    f"{len(skipped_project_files)} files in the project folder cannot be set to root source. "
                    "These files are: " + ", ".join((file.name for file in skipped_project_files))
                )
        elif value.casefold() == "mixed":
            logger.warning("Mixed source cannot be set. No action taken.")
        else:
            raise ValueError(f"Invalid value for all_to: {value}")

    @property
    def overwrite(self) -> str:
        """Whether to overwrite existing files during extraction."""
        if all(file.overwrite for file in self.__files_in_use):
            return "all"
        elif not any(file.overwrite for file in self.__files_in_use):
            return "none"
        else:
            return "mixed"

    @overwrite.setter
    def overwrite(self, value: Literal["all", "none"]):
        """Set whether to overwrite existing files during extraction."""
        if value.casefold() == "all":
            self.TheTool.SetFilesAllOverwrite()
            for file_status in self.__files_in_use:
                file_status.overwrite = True
        elif value.casefold() == "none":
            self.TheTool.SetFilesNoOverwrite()
            for file_status in self.__files_in_use:
                file_status.overwrite = False
        elif value.casefold() == "mixed":
            logger.warning("Mixed overwrite status cannot be set. No action taken.")
        else:
            raise ValueError(f"Invalid value for overwrite: {value}")

    def set_group_to_project(self, target: _TY_KNOWN_FOLDERS):
        """Make all files in the known folder to have their source to project.

        Parameters
        ----------
        target : str
            The known folder name identifying the group of files to update.
        """
        if target.casefold() not in _CH_TY_KNOWN_FOLDERS:
            raise ValueError(f"Invalid known folder: {target}")

        if target.casefold() == "project":
            logger.warning(
                "The file in project folder can only be used in the project folder. "
                "No action taken for this group of files."
            )
            return

        for i, file in enumerate(self.__files_in_use):
            if file.known_folder.name.casefold() == target.casefold():
                file.source = FileSource.Project
                self.TheTool.UseProjectFile(i)

    def set_group_to_root(self, target: _TY_KNOWN_FOLDERS):
        """Make all files in the known folder to have their source to root.

        Parameters
        ----------
        target : str
            The known folder name identifying the group of files to update.
        """
        if target.casefold() not in _CH_TY_KNOWN_FOLDERS:
            raise ValueError(f"Invalid known folder: {target}")

        if target.casefold() == "project":
            logger.warning(
                "The file in project folder can only be used in the project folder. "
                "No action taken for this group of files."
            )
            return

        for i, file in enumerate(self.__files_in_use):
            if file.known_folder.name.casefold() == target.casefold():
                file.source = FileSource.Root
                self.TheTool.UseRootFile(i)

    def set_file_overwrite(self, target: int, overwrite: bool):
        """Set whether to overwrite an individual file during extraction.

        Parameters
        ----------
        target : int
            The id of the file to update the overwrite setting for. The file id can be
            found in the :attr:`.files_in_use` property.

        overwrite : bool
            Whether to overwrite the file during extraction.
        """
        if 0 <= target < len(self.__files_in_use):
            self.__files_in_use[target].overwrite = overwrite
            self.TheTool.SetFileOverwrite(target, overwrite)
        else:
            raise ValueError(f"No file found with id {target}")

    def set_group_overwrite(self, target: _TY_KNOWN_FOLDERS, overwrite: bool):
        """Set whether to overwrite all files in a known folder during extraction.

        Parameters
        ----------
        target : str
            The known folder name identifying the group of files to update.

        overwrite : bool
            Whether to overwrite the files during extraction.
        """
        if target.casefold() not in _CH_TY_KNOWN_FOLDERS:
            raise ValueError(f"Invalid known folder: {target}")

        for i, file in enumerate(self.__files_in_use):
            if file.known_folder.name.casefold() == target.casefold():
                file.overwrite = overwrite
                self.TheTool.SetFileOverwrite(i, overwrite)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        zprj_file: str | Path | None = None,
        output_folder: str | Path | None = None,
        overwrite: Literal["all", "none"] | None = None,
        **kwargs,
    ) -> RestoreProjectArchiveOutput:
        """Execute the Restore Project Archive tool with the specified settings.

        Parameters
        ----------
        name : str | None, optional
            The name of the output object.

        show_progress : bool, optional
            Whether to show the progress of the extraction operation.

        zprj_file : str | Path, optional
            The Zemax Project Archive file path.

        output_folder : str | Path, optional
            The output folder where the files will be restored.

        overwrite : ``'all'`` | ``'none'``, optional
            Whether to overwrite existing files during extraction.

        Returns
        -------
        out : :class:`.RestoreProjectArchiveOutput`
            The output object containing information about the extraction operation.
        """
        # Run for the base metadata and output construction
        base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(zprj_file=zprj_file, output_folder=output_folder, overwrite=overwrite),
            **kwargs,
        )
        settings_cache = self.get_last_settings()

        meta = RestoreProjectArchiveExecMetadata(
            **base_meta.asdict(),
            zprj_file=settings_cache["zprj_file"],
            output_folder=settings_cache["output_folder"],
            files_in_use=settings_cache["files_in_use"],
            additional_files=settings_cache["additional_files"],
            all_to=settings_cache["all_to"],
        )

        return RestoreProjectArchiveOutput(meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        zprj_file: str | Path | None = None,
        output_folder: str | Path | None = None,
        overwrite: Literal["all", "none"] | None = None,
        **_,
    ) -> SettingsView:
        """Specify / retrieve values for the Restore Project Archive settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        zprj_file : str | Path, optional
            The Zemax Project Archive file path.

            Default: None, meaning this setting will not be updated.

        output_folder : str | Path, optional
            The output folder where the files will be restored.

            Default: None, meaning this setting will not be updated.

        overwrite : ``'all'`` | ``'none'``, optional
            Whether to overwrite existing files during extraction.

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        settings : :class:`.SettingsView`
            A view object of the underlying settings.
        """
        res = super().settings(
            lock,
            **filter_none_to_dict(zprj_file=zprj_file, output_folder=output_folder, overwrite=overwrite),
        )
        return res

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        zprj_file: str | Path | None = None,
        output_folder: str | Path | None = None,
        overwrite: Literal["all", "none"] | None = None,
        **_,
    ):
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        zprj_file : str | Path, optional
            The Zemax Project Archive file path.

            Default: None, meaning this setting will not be updated.

        output_folder : str | Path, optional
            The output folder where the files will be restored.

            Default: None, meaning this setting will not be updated.

        overwrite : ``'all'`` | ``'none'``, optional
            Whether to overwrite existing files during extraction.

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        values : dict[str, Any]
            A dict of all the setting names and their corresponding values. Includes aliases
            as keys.
        """
        with super().temp_settings(
            lock,
            **filter_none_to_dict(zprj_file=zprj_file, output_folder=output_folder, overwrite=overwrite),
        ) as settings_view:
            yield settings_view
