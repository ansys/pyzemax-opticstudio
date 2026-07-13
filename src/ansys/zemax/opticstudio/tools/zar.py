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

"""ZAR tool related classes."""

from contextlib import contextmanager
import logging
from pathlib import Path
from typing import Iterable

from .._setting_info import _SettingInfo
from ..enums.tools import ToolType
from ..results.outputs.tools.zar import (
    ArchivedFileOverwriteStatus,
    CreateArchiveExecMetadata,
    CreateArchiveOutput,
    RestoreArchiveExecMetadata,
    RestoreArchiveOutput,
)
from ..task import SettingsView, Task
from ..utilities.misc import filter_none_to_dict
from .tool import Tool

logger = logging.getLogger(__name__)


class CreateZARTool(Tool):
    """Tool to create a Zemax Archive from an OpticStudio system."""

    _setting_metadata = {
        "zar_file": _SettingInfo("ZARFile"),
        "use_data_compression": _SettingInfo("UseDataCompression"),
        "overwrite": _SettingInfo("OverwriteExistingFile"),
    }

    _unreadable_settings = ("zar_file", "overwrite")

    def __init__(self, opsys=None):
        """Construct the tool."""
        super().__init__(ToolType.CreateZAR, opsys, defer_sview_init=True)
        self.__overwrite = False
        self.__zar_file = Path(self.TheTool.GetArchiveFileName())

        if self.__zar_file == Path("."):
            self.zar_file = Path(self.opsys.filepath).with_suffix(".ZAR")
        else:
            self.zar_file = self.__zar_file.with_suffix(".ZAR")
        self._initialize(self.TheTool, has_interface=True)

    @property
    def zar_file(self) -> Path:
        """The Zemax Archive file to create."""
        return self.__zar_file

    @zar_file.setter
    def zar_file(self, value: str | Path):
        self.__zar_file = Path(value).with_suffix(".ZAR")
        if self.__zar_file.exists():
            logger.warning(
                f"The file '{self.__zar_file.resolve()}' already exists. "
                "The tool will overwrite it if the overwrite is set to True."
            )

        self.TheTool.SetArchiveFileName(str(self.__zar_file))

        result = Path(self.TheTool.GetArchiveFileName())

        try:
            result_norm = result.resolve()
        except:
            result_norm = result

        try:
            expect_norm = self.__zar_file.resolve()
        except:
            expect_norm = self.__zar_file

        if result_norm != expect_norm:
            raise ValueError(f"Failed to set the ZAR file to '{self.__zar_file}'. Please make sure the path is valid.")

    @property
    def use_data_compression(self) -> bool:
        """Whether to use data compression in the Zemax Archive file."""
        return self.settings_view.use_data_compression

    @use_data_compression.setter
    def use_data_compression(self, value: bool):
        self.settings_view.use_data_compression = value

    @property
    def overwrite(self) -> bool:
        """Whether to overwrite an existing Zemax Archive file."""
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
        zar_file: str | Path | None = None,
        use_data_compression: bool | None = None,
        overwrite: bool | None = None,
        **_,
    ) -> CreateArchiveOutput:
        """Run the Create Zemax Archive tool.

        Parameters
        ----------
        name : str, optional
            Name for the output, by default None

        show_progress : bool, optional
            Whether to show progress during execution, by default False

        zar_file : str | Path, optional
            Path to the Zemax Archive file to create, by default None

        use_data_compression : bool, optional
            Whether to use data compression in the Zemax Archive file, by default None

        overwrite : bool, optional
            Whether to overwrite the existing Zemax Archive file, by default None

        Returns
        -------
        CreateArchiveOutput
            The output associated with the Create Zemax Archive execution.
        """
        if overwrite is not None:
            self.overwrite = overwrite

        if zar_file is not None:
            self.zar_file = zar_file

        file = self.zar_file

        if file.exists() and not self.overwrite:
            raise FileExistsError(f"The file '{file}' exists and overwrite is set to False.")

        base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(use_data_compression=use_data_compression),
        )
        settings_cache = self.get_last_settings()
        meta = CreateArchiveExecMetadata(
            **base_meta.asdict(),
            zar_file=settings_cache["zar_file"],
            use_data_compression=settings_cache["use_data_compression"],
            overwrite=settings_cache["overwrite"],
        )

        return CreateArchiveOutput(meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        zar_file: str | Path | None = None,
        use_data_compression: bool | None = None,
        overwrite: bool | None = None,
        **_,
    ) -> SettingsView:
        """Specify / retrieve values for the Zemax Archive Creator settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        zar_file : str | Path, optional
            The Zemax Archive file path.

            Default: None, meaning this setting will not updated.

        use_data_compression : bool, optional
            Whether to use data compression in the Zemax Archive file.

            Default: None, meaning this setting will not updated.

        overwrite : bool, optional
            Whether to overwrite the existing Zemax Archive file.

            Default: None, meaning this setting will not updated.

        Returns
        -------
        settings : :class:`.SettingsView`
            A view object of the underlying settings.
        """
        res = super().settings(
            lock,
            **filter_none_to_dict(zar_file=zar_file, use_data_compression=use_data_compression, overwrite=overwrite),
        )
        return res

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        zar_file: str | Path | None = None,
        use_data_compression: bool | None = None,
        overwrite: bool | None = None,
        **_,
    ):
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        zar_file : str | Path, optional
            The Zemax Archive file path.

            Default: None, meaning this setting will not updated.

        use_data_compression : bool, optional
            Whether to use data compression in the Zemax Archive file.

            Default: None, meaning this setting will not updated.

        overwrite : bool, optional
            Whether to overwrite the existing Zemax Archive file.

            Default: None, meaning this setting will not updated.

        Returns
        -------
        values : dict[str, Any]
            A dict of all the setting names and their corresponding values. Includes aliases
            as keys.
        """
        with super().temp_settings(
            lock,
            **filter_none_to_dict(zar_file=zar_file, use_data_compression=use_data_compression, overwrite=overwrite),
        ) as settings_view:
            yield settings_view


class RestoreZARTool(Tool):
    """Tool to restore an OpticStudio system from a Zemax Archive."""

    _setting_metadata = {
        "zar_file": _SettingInfo("ArchiveFile"),
        "to_project_directory": _SettingInfo("ExtractAllFilesToProjectDirectory"),
        "output_folder": _SettingInfo("OutputFolder"),
        "file_status": _SettingInfo("FileOverwriteStatus"),
    }

    _unreadable_settings = ("zar_file", "output_folder", "file_status")

    def __init__(self, opsys=None):
        """Construct the tool."""
        super().__init__(ToolType.RestoreZAR, opsys, defer_sview_init=True)
        self.__output_folder = Path(self.opsys.filepath).parent
        self.__files: list[ArchivedFileOverwriteStatus] = []
        self.__zar_file = Path(self.TheTool.ArchiveFile)
        self._initialize(self.TheTool, has_interface=True)

    def _initialize_file_status(self):
        """Initialize the internal file status list from the tool."""
        self.__files = [
            ArchivedFileOverwriteStatus(filename=self.TheTool.GetFileNameInArchive(i), overwritten=False)
            for i in range(self.TheTool.NumberOfFilesInArchive)
        ]

    def _update_all_files_status(self, overwrite: bool = False):
        """Update the internal file status list from the tool."""
        for file in self.__files:
            file.overwritten = overwrite

    @property
    def zar_file(self) -> Path:
        """The Zemax Archive file to restore from."""
        return Path(self.TheTool.ArchiveFile)

    @zar_file.setter
    def zar_file(self, value: str | Path):
        val = Path(value)
        if val == Path("."):
            self.__zar_file = val
            logger.warning(
                "Setting the ZAR file to the current directory '.' won't change the ZAR file. "
                "Note: If you are using the reset_settings method, the ZAR file will not be "
                "reset to the current directory."
            )
        else:
            self.__zar_file = val.with_suffix(".ZAR")
        self.TheTool.SetFileName(str(self.__zar_file))
        self._initialize_file_status()

    @property
    def output_folder(self) -> Path:
        """The output folder to restore files to."""
        return self.__output_folder

    @output_folder.setter
    def output_folder(self, value: str | Path):
        self.__output_folder = Path(value)
        self.TheTool.SetOutputFolder(str(Path(value)))

    @property
    def file_status(self) -> list[ArchivedFileOverwriteStatus]:
        """The list of files in the Zemax Archive."""
        return self.__files

    @file_status.setter
    def file_status(self, value: list[ArchivedFileOverwriteStatus] | dict[str, bool] | None):
        if value is not None:
            if isinstance(value, dict):
                for filename, overwrite in value.items():
                    self.set_overwrite_file(filename, overwrite)
            elif isinstance(value, list):
                for file in value:
                    self.set_overwrite_file(file)
            else:
                raise TypeError(
                    "'file_status' must be either a list of ArchivedFileOverwriteStatus "
                    "or a dict mapping filenames to overwrite booleans."
                )

    @property
    def to_project_directory(self) -> bool:
        """Whether to restore all files to the project directory."""
        return self.settings_view.to_project_directory

    @to_project_directory.setter
    def to_project_directory(self, value: bool):
        self.settings_view.to_project_directory = value

    def set_overwrite_file(self, file: ArchivedFileOverwriteStatus | str, overwrite: bool | None = None):
        """Set whether to overwrite a specific file during restore.

        Parameters
        ----------
        file : ArchivedFileOverwriteStatus | str
            Either an ArchivedFileOverwriteStatus object containing the filename and overwrite
            status, or a string representing the filename in the archive.

        overwrite : bool, optional
            Whether to overwrite the file if it exists. Required when `file` is a string,
            ignored when `file` is an ArchivedFileOverwriteStatus object.

            Default: None

        Raises
        ------
        ValueError
            If `file` is a string and `overwrite` is not specified.

        TypeError
            If `file` is neither an ArchivedFileOverwriteStatus nor a string.

        """
        if isinstance(file, ArchivedFileOverwriteStatus):
            filename = file.filename
            overwrite = file.overwritten
        elif isinstance(file, str):
            filename = file
            if overwrite is None:
                raise ValueError("Must specify 'overwrite' when providing a filename string.")
        else:
            raise TypeError("'file' must be either an ArchivedFileOverwriteStatus or a string.")

        filenumber = self.__files.index(next(f for f in self.__files if f.filename == filename))

        self.__files[filenumber].overwritten = overwrite
        self.TheTool.SetFileOverwrite(filenumber, overwrite)

    def set_all_overwrite(self):
        """Overwrite all files during restore."""
        self.TheTool.SetFilesAllOverwrite()
        self._update_all_files_status(overwrite=True)

    def set_no_overwrite(self):
        """Do not overwrite any files during restore."""
        self.TheTool.SetFilesNoOverwrite()
        self._update_all_files_status(overwrite=False)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        zar_file: str | Path | None = None,
        output_folder: str | Path | None = None,
        to_project_directory: bool | None = None,
        overwrite_all: bool | None = None,
        **kwargs,
    ) -> RestoreArchiveOutput:
        """Run the Restore Zemax Archive tool.

        Parameters
        ----------
        name : str, optional
            Name for the output, by default None

        show_progress : bool, optional
            Whether to show progress during execution, by default False

        zar_file : str | Path, optional
            The Zemax Archive file to restore from, by default None

        to_project_directory : bool, optional
            Whether to restore files to the project directory, by default None

        overwrite_all : bool, optional
            Whether to overwrite existing files during restore, by default None

        Returns
        -------
        RestoreArchiveOutput
            The output associated with the Restore Zemax Archive execution.
        """
        if zar_file is not None:
            self.zar_file = zar_file

        if output_folder is not None:
            self.output_folder = output_folder

        if overwrite_all is not None:
            if overwrite_all:
                self.set_all_overwrite()
            else:
                self.set_no_overwrite()

        base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(to_project_directory=to_project_directory),
            **kwargs,
        )

        settings_cache = self.get_last_settings()
        meta = RestoreArchiveExecMetadata(
            **base_meta.asdict(),
            zar_file=self.zar_file,
            output_folder=self.output_folder,
            file_status=self.file_status,
            to_project_directory=settings_cache["to_project_directory"],
        )

        return RestoreArchiveOutput(meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        zar_file: str | Path | None = None,
        file_status: list[ArchivedFileOverwriteStatus] | dict[str, bool] | None = None,
        output_folder: str | Path | None = None,
        to_project_directory: bool | None = None,
        **_,
    ) -> SettingsView:
        """Specify / retrieve values for the Restore Zemax Archive settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        zar_file : str | Path, optional
            The Zemax Archive file path.

            Default: None, meaning this setting will not updated.

        file_status : list[ArchivedFileOverwriteStatus], optional
            The overwrite status for archived files.

            Default: None, meaning this setting will not updated.

        to_project_directory : bool, optional
            Whether to overwrite the existing Zemax Archive file.

            Default: None, meaning this setting will not updated.

        output_folder : str | Path, optional
            The output folder for restored files.

            Default: None, meaning this setting will not updated.

        Returns
        -------
        settings : :class:`.SettingsView`
            A view object of the underlying settings.
        """
        res = super().settings(
            lock,
            **filter_none_to_dict(
                zar_file=zar_file,
                output_folder=output_folder,
                file_status=file_status,
                to_project_directory=to_project_directory,
            ),
        )
        return res

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        zar_file: str | Path | None = None,
        file_status: list[ArchivedFileOverwriteStatus] | dict[str, bool] | None = None,
        output_folder: str | Path | None = None,
        to_project_directory: bool | None = None,
        **_,
    ):
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        zar_file : str | Path, optional
            The Zemax Archive file path.

            Default: None, meaning this setting will not be updated.

        file_status : list[ArchivedFileOverwriteStatus], optional
            The overwrite status for archived files.

            Default: None, meaning this setting will not be updated.

        output_folder : str | Path, optional
            The output folder for restored files.

            Default: None, meaning this setting will not be updated.

        to_project_directory : bool, optional
            Whether to extract all files to the project directory.

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        values : dict[str, Any]
            A dict of all the setting names and their corresponding values. Includes aliases
            as keys.
        """
        with super().temp_settings(
            lock,
            **filter_none_to_dict(
                zar_file=zar_file,
                file_status=file_status,
                output_folder=output_folder,
                to_project_directory=to_project_directory,
            ),
        ) as settings_view:
            yield settings_view
