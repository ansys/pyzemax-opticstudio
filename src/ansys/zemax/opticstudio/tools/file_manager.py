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

"""File Manager tool related classes."""

from contextlib import contextmanager
import logging
from pathlib import Path
from typing import Generator, Iterable, Literal, overload

from .._setting_info import _SettingInfo
from ..enums.file_manager import _CH_TY_KNOWN_FOLDERS, _TY_KNOWN_FOLDERS, FileSource, KnownFolder
from ..enums.tools import ToolType
from ..results.outputs.tools.file_manager import (
    ConvertProjectToFileExecMetadata,
    ConvertProjectToFileOutput,
    File,
    FileManagerExecMetadata,
    FileManagerOutput,
    FileWithOverwrite,
    _format_files,
)
from ..task import SettingsView, Task
from ..utilities.misc import filter_none_to_dict
from ..utilities.net import get_zosapi_symbol
from .tool import Tool

logger = logging.getLogger(__name__)


class FileManager(Tool):
    """Tool for managing files in OpticStudio."""

    _setting_metadata = {
        "files_in_use": _SettingInfo("FilesInUse"),
        "additional_files": _SettingInfo("AdditionalFiles"),
        "all_to": _SettingInfo("AllTo"),
    }

    _unreadable_settings = (
        "files_in_use",
        "additional_files",
        "all_to",
    )

    def __init__(self, opsys=None):
        """Initialize the tool."""
        super().__init__(ToolType.FileManager, opsys, defer_sview_init=True)
        self._update_file_infos()
        self._initialize(self.TheTool, has_interface=True)

    def _update_files_in_use_info(self):
        """Update the list of files in use."""
        self.TheTool.Operation = get_zosapi_symbol("Tools.FileManager.Operation.GetFilesInUse")
        self.TheTool.RunAndWaitForCompletion()
        self.__files_in_use = []
        for i in range(1, self.TheTool.NumberOfFiles + 1):
            net_file = self.TheTool.GetFile(i)
            file = File(
                name=net_file.Name,
                known_folder=KnownFolder[net_file.KnownFolder.ToString()],
                relative_path=net_file.RelativePath,
                source=FileSource[net_file.Source.ToString()],
            )
            self.__files_in_use.append(file)
        self.TheTool.Operation = get_zosapi_symbol("Tools.FileManager.Operation.None")

    def _update_additional_files_info(self):
        """Update the list of additional files."""
        self.TheTool.Operation = get_zosapi_symbol("Tools.FileManager.Operation.GetAdditionalFiles")
        self.TheTool.RunAndWaitForCompletion()
        self.__additional_files = []
        for i in range(1, self.TheTool.NumberOfFiles + 1):
            net_file = self.TheTool.GetFile(i)
            file = File(
                name=net_file.Name,
                known_folder=KnownFolder[net_file.KnownFolder.ToString()],
                relative_path=net_file.RelativePath,
                source=FileSource[net_file.Source.ToString()],
            )
            self.__additional_files.append(file)
        self.TheTool.Operation = get_zosapi_symbol("Tools.FileManager.Operation.None")

    def _update_file_infos(self):
        """Update the file information from the tool."""
        self._update_files_in_use_info()
        self._update_additional_files_info()

    def show_current_cache(self):
        """Check the current tool cache."""
        logger.info(f"Current files in use:\n{_format_files(self.files_in_use)}")
        logger.info(f"Current additional files:\n{_format_files(self.additional_files)}")

    @property
    def num_of_files(self) -> int:
        """Number of files returned by the last operation."""
        return len(self.files_in_use) + len(self.additional_files)

    @property
    def files_in_use(self) -> list[File]:
        """The list of files in use."""
        return self.__files_in_use

    @files_in_use.setter
    def files_in_use(self, value: list[File]):
        """Set the source of each file in use based on the provided mapping.

        Parameters
        ----------
        value : list[:class:`.File`]
            The list of files in use.
        """
        self.__files_in_use = value

    @property
    def additional_files(self) -> list[File]:
        """The list of additional files."""
        return self.__additional_files

    @additional_files.setter
    def additional_files(self, value: list[File]):
        """Set the list of additional files."""
        self.__additional_files = value

    def add_additional_file(self, file: File | Path):
        """Add a file to the list of additional files.

        Parameters
        ----------
        file : :class:`.File` | pathlib.Path
            The file to add. If a Path is provided, it will be converted to a :class:`.File` with the project source.
        """
        if isinstance(file, Path):
            try:
                relative_path = str(file.relative_to(self.opsys.filepath.parent))
                file = File(
                    name=file.name,
                    known_folder=KnownFolder.Project,
                    relative_path=relative_path,
                    source=FileSource.Project,
                )
            except ValueError:
                logger.warning(
                    f"File {file} should be under the project directory "
                    f"to be added as an additional file. No action taken "
                    f"for this file."
                )
                return
        elif not isinstance(file, (File, Path)):
            raise TypeError("file must be of type File or Path")

        self.__additional_files.append(file)

    def remove_additional_file(self, file: File | int):
        """Remove a file from the list of additional files.

        Parameters
        ----------
        file : :class:`.File` | int
            The file or file id to remove. If an integer is provided, it will be treated
            as the file id. The file id can be found in the :attr:`.additional_files` property.
        """
        if isinstance(file, int):
            if 0 <= file < len(self.__additional_files):
                del self.__additional_files[file]
            else:
                raise ValueError(f"No additional file found with id {file}")
        elif isinstance(file, File):
            for i, f in enumerate(self.__additional_files):
                if f == file:
                    del self.__additional_files[i]
                    break
        elif not isinstance(file, (File, int)):
            raise TypeError("file must be of type File or int")

    def get_file(self, file_id: int) -> File | None:
        """Get a file by its id from the files in use.

        Parameters
        ----------
        file_id : int
            The id of the file to retrieve.

        Returns
        -------
        file : :class:`.File` | None
            The file with the given id, or ``None`` if not found.
        """
        return self.__files_in_use[file_id] if 0 <= file_id < len(self.__files_in_use) else None

    def get_additional_file(self, file_id: int) -> File | None:
        """Get a file by its id from the additional files.

        Parameters
        ----------
        file_id : int
            The id of the file to retrieve.

        Returns
        -------
        file : :class:`.File` | None
            The additional file with the given id, or ``None`` if not found.
        """
        return self.__additional_files[file_id] if 0 <= file_id < len(self.__additional_files) else None

    def get_files_in_group(self, known_folder: _TY_KNOWN_FOLDERS) -> list[File]:
        """Get the list of files in use for a given known folder.

        Parameters
        ----------
        known_folder : str
            The known folder name identifying the group of files to retrieve.

        Returns
        -------
        files : list[:class:`.File`]
            The list of files in use for the given known folder.
        """
        return [file for file in self.files_in_use if file.known_folder.name.casefold() == known_folder.casefold()]

    @property
    def all_to(self) -> str:
        """The current file source setting across all files in use.

        Returns ``'project'`` if every file uses the project source,
        ``'root'`` if every file uses the root source, or ``'mixed'`` otherwise.
        """
        res_project = []
        for file in self.files_in_use:
            if file.known_folder.name.casefold() != "project":
                res_project.append(file.source == FileSource.Project)
            else:
                res_project.append(True)

        res_root = []
        for file in self.files_in_use:
            if file.known_folder.name.casefold() != "project":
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
            self.set_all_to_project()
        elif value.casefold() == "root":
            self.set_all_to_root()
        elif value.casefold() == "mixed":
            logger.warning("Mixed source cannot be set. No action taken.")
        else:
            raise ValueError(f"Invalid value for all_to: {value}")

    @overload
    def set_file_to_project(self, target: File): ...
    @overload
    def set_file_to_project(self, target: int): ...

    def set_file_to_project(self, target):
        """Make the in use file's source to project.

        The file can be specified either by providing a :class:`.File` object,
        or by providing the file's id as an integer.
        The file id can be found in the :attr:`.FileManager.files_in_use` property.

        Parameters
        ----------
        target : :class:`.File` | int
            The file or file id to set to the project source.
        """
        if isinstance(target, int):
            file = self.get_file(target)
            if file is None:
                raise ValueError(f"No file found with id {target}")
            file.source = FileSource.Project
            self.__files_in_use[target] = file
        elif isinstance(target, File):
            finished = False
            for i, file in enumerate(self.__files_in_use):
                if file == target:
                    file.source = FileSource.Project
                    self.__files_in_use[i] = file
                    finished = True
                    break
            if not finished:
                raise ValueError("The specified file is not in use")
        elif not isinstance(target, File):
            raise TypeError("target must be of type File or int")

    @overload
    def set_file_to_root(self, target: File): ...
    @overload
    def set_file_to_root(self, target: int): ...

    def set_file_to_root(self, target):
        """Make the in use file's source to root.

        The file can be specified either by providing a :class:`.File` object,
        or by providing the file's id as an integer.

        The file id can be found in the :attr:`.FileManager.files_in_use` property.

        Parameters
        ----------
        target : :class:`.File` | int
            The file or file id to set to the root source.
        """
        if isinstance(target, int):
            file = self.get_file(target)
            if file is None:
                raise ValueError(f"No file found with id {target}")
            file.source = FileSource.Root
            self.__files_in_use[target] = file
        elif isinstance(target, File):
            finished = False
            for i, file in enumerate(self.__files_in_use):
                if file == target:
                    file.source = FileSource.Root
                    self.__files_in_use[i] = file
                    finished = True
                    break
            if not finished:
                raise ValueError("The specified file is not in use")
        elif not isinstance(target, File):
            raise TypeError("target must be of type File or int")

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

        for file in self.__files_in_use:
            if file.known_folder.name.casefold() == target.casefold():
                file.source = FileSource.Project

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

        for file in self.__files_in_use:
            if file.known_folder.name.casefold() == target.casefold():
                file.source = FileSource.Root

    def set_all_to_project(self):
        """Set all files in use to use the project source."""
        files = self.__files_in_use

        for i in files:
            i.source = FileSource.Project

    def set_all_to_root(self):
        """Set all files in use to use the root source."""
        files = self.__files_in_use
        for i in files:
            if i.known_folder == KnownFolder.Project:
                logger.warning(
                    f"File '{i.name}' can only be used in the project folder. No action taken for this file."
                )
                continue
            i.source = FileSource.Root

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        all_to: Literal["project", "root"] | None = None,
        **kwargs,
    ) -> FileManagerOutput:
        """Execute the File Manager with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar of the progress.

            Default: False

        all_to : {'project', 'root'}
            Whether to set all files to the project or root source before execution.

            Default: None, such that the current file source settings are preserved.

        Returns
        -------
        out : :class:`.FileManagerOutput`
            The output object containing information about the file management operation.
        """
        if all_to is not None:
            self.all_to = all_to

        # Run for the files in use
        self.TheTool.Operation = get_zosapi_symbol("Tools.FileManager.Operation.GetFilesInUse")
        self.TheTool.RunAndWaitForCompletion()

        for i in self.__files_in_use:
            known_folder = getattr(get_zosapi_symbol("Tools.FileManager.KnownFolder"), i.known_folder.name)
            if i.source == FileSource.Project:
                self.TheTool.UseProjectFile(known_folder, i.relative_path, i.name)
            elif i.source == FileSource.Root:
                self.TheTool.UseRootFile(known_folder, i.relative_path, i.name)

        # Run for the additional files
        self.TheTool.Operation = get_zosapi_symbol("Tools.FileManager.Operation.GetAdditionalFiles")
        self.TheTool.RunAndWaitForCompletion()

        num_of_additional_files = self.TheTool.NumberOfFiles
        curr_additional_files_list = []
        for i in range(1, num_of_additional_files + 1):
            file = self.TheTool.GetFile(i)
            curr_additional_files_list.append(file)

        for file in curr_additional_files_list:
            self.TheTool.RemoveAdditionalFile(file.KnownFolder, file.RelativePath, file.Name)

        for i in self.__additional_files:
            known_folder = getattr(get_zosapi_symbol("Tools.FileManager.KnownFolder"), i.known_folder.name)
            self.TheTool.AddAdditionalFile(known_folder, i.relative_path, i.name)

        # Run for the base metadata and output construction
        base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                all_to=all_to,
            ),
            **kwargs,
        )

        self._update_file_infos()

        meta = FileManagerExecMetadata(
            **base_meta.asdict(),
            files_in_use=self.files_in_use,
            additional_files=self.additional_files,
            all_to=self.all_to,
        )

        return FileManagerOutput(meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        all_to: Literal["project", "root"] | None = None,
        **_,
    ) -> SettingsView:
        """Specify / retrieve values for the File Manager settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        all_to : {'project', 'root'}
            Whether to set all files to the project or root source.

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        settings : :class:`.SettingsView`
            A view object of the underlying settings.
        """
        res = super().settings(
            lock,
            **filter_none_to_dict(all_to=all_to),
        )
        return res

    @contextmanager
    def temp_settings(
        self, lock: bool | str | Iterable[str] = False, all_to: Literal["project", "root"] | None = None, **_
    ) -> Generator[SettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        all_to : {'project', 'root'}
            Whether to set all files to the project or root source.

            Default: None, meaning this setting will not be updated.

        Yields
        ------
        :class:`.SettingsView`
            A view object of the underlying settings.
        """
        with super().temp_settings(
            lock,
            **filter_none_to_dict(all_to=all_to),
        ) as settings_view:
            yield settings_view


class ProjectToFileConverter(Tool):
    """Tool for converting project files to root files."""

    _setting_metadata = {
        "output_folder": _SettingInfo("OutputFolder"),
        "files_in_use": _SettingInfo("FilesInUse"),
        "overwrite": _SettingInfo("Overwrite"),
    }

    _unreadable_settings = (
        "output_folder",
        "files_in_use",
        "overwrite",
    )

    def __init__(self, opsys=None):
        """Initialize the tool."""
        super().__init__(ToolType.ProjectToFileConverter, opsys, defer_sview_init=True)

        self.__files_in_use: list[FileWithOverwrite] = []

        self._initialize(self.TheTool, has_interface=True)
        self._update_file_infos()

    def _update_file_infos(self):
        """Update the file information from the tool."""
        self.__files_in_use: list[FileWithOverwrite] = []
        for i in range(self.TheTool.NumberOfFilesInUse):
            net_file = self.TheTool.GetFileInUse(i)
            file = FileWithOverwrite(
                name=net_file.Name,
                known_folder=KnownFolder[net_file.KnownFolder.ToString()],
                relative_path=net_file.RelativePath,
                source=FileSource[net_file.Source.ToString()],
                overwrite=False,
            )
            self.__files_in_use.append(file)

    @property
    def files_in_use(self) -> list[FileWithOverwrite]:
        """The list of files in use for the conversion, along with their overwrite status."""
        return self.__files_in_use

    @files_in_use.setter
    def files_in_use(self, value: list[FileWithOverwrite]):
        self.__files_in_use = value

    @property
    def output_folder(self) -> Path:
        """The output folder for the converted files."""
        res = self.TheTool.GetOutputDirectoryName()
        if res is None:
            res = str(self.opsys.filepath.parent)
            self.TheTool.SetOutputDirectoryName(res)
        return Path(res)

    @output_folder.setter
    def output_folder(self, value: str | Path):
        """Set the output folder for the converted files."""
        self.TheTool.SetOutputDirectoryName(str(value))

    @property
    def overwrite(self) -> str:
        """Whether to overwrite existing files during conversion."""
        if all(file.overwrite for file in self.__files_in_use):
            return "all"
        elif not any(file.overwrite for file in self.__files_in_use):
            return "none"
        else:
            return "mixed"

    @overwrite.setter
    def overwrite(self, value: Literal["all", "none"]):
        """Set whether to overwrite existing files during conversion.

        This can be either "all" to overwrite all files, "none" to overwrite no files.
        """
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

    def set_file_overwrite(self, target: int, overwrite: bool):
        """Set whether to overwrite an individual file during conversion.

        Parameters
        ----------
        target : int
            The id of the file to update the overwrite setting for. The file id can be
            found in the :attr:`.files_in_use` property.

        overwrite : bool
            Whether to overwrite the file during conversion.
        """
        if 0 <= target < len(self.__files_in_use):
            self.__files_in_use[target].overwrite = overwrite
            self.TheTool.SetFileOverwrite(target, overwrite)
        else:
            raise ValueError(f"No file found with id {target}")

    def set_group_overwrite(self, target: _TY_KNOWN_FOLDERS, overwrite: bool):
        """Set whether to overwrite all files in a known folder during conversion.

        Parameters
        ----------
        target : str
            The known folder name identifying the group of files to update.

        overwrite : bool
            Whether to overwrite the files during conversion.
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
        output_folder: str | Path | None = None,
        overwrite: Literal["all", "none"] | None = None,
        **kwargs,
    ) -> ConvertProjectToFileOutput:
        """Execute the Convert Project to File tool with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar during execution.

            Default: False

        output_folder : str | pathlib.Path
            The output folder for the converted files.

            Default: None, such that the current value of this setting is used.

        overwrite : {'all', 'none'}
            Whether to overwrite existing files during conversion.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.ConvertProjectToFileOutput`
            The output object containing information about the conversion operation.
        """
        # Run for the base metadata and output construction
        base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(output_folder=output_folder, overwrite=overwrite),
            **kwargs,
        )

        settings_cache = self.get_last_settings()

        meta = ConvertProjectToFileExecMetadata(
            **base_meta.asdict(),
            output_folder=settings_cache["output_folder"],
            files_in_use=settings_cache["files_in_use"],
        )

        return ConvertProjectToFileOutput(meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        output_folder: str | Path | None = None,
        overwrite: Literal["all", "none"] | None = None,
        **_,
    ) -> SettingsView:
        """Specify / retrieve values for the Convert Project to File tool settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        output_folder : str | pathlib.Path
            The output folder for the converted files.

            Default: None, meaning this setting will not be updated.

        overwrite : {'all', 'none'}
            Whether to overwrite existing files during conversion.

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        settings : :class:`.SettingsView`
            A view object of the underlying settings.
        """
        res = super().settings(
            lock,
            **filter_none_to_dict(
                output_folder=output_folder,
                overwrite=overwrite,
            ),
        )
        return res

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        output_folder: str | Path | None = None,
        overwrite: Literal["all", "none"] | None = None,
        **_,
    ) -> Generator[SettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        output_folder : str | pathlib.Path
            The output folder for the converted files.

            Default: None, meaning this setting will not be updated.

        overwrite : {'all', 'none'}
            Whether to overwrite existing files during conversion.

            Default: None, meaning this setting will not be updated.

        Yields
        ------
        :class:`.SettingsView`
            A view object of the underlying settings.
        """
        with super().temp_settings(
            lock,
            **filter_none_to_dict(
                output_folder=output_folder,
                overwrite=overwrite,
            ),
        ) as settings_view:
            yield settings_view
