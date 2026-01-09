"""ZAR tool related classes."""

from contextlib import contextmanager
import logging
from pathlib import Path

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
        self.__zar_file = Path(opsys.filepath).with_suffix(".ZAR")
        self._initialize(self.TheTool, has_interface=True)

    @property
    def zar_file(self) -> Path:
        """The Zemax Archive file to create."""
        return self.__zar_file

    @zar_file.setter
    def zar_file(self, value: str | Path):
        self.settings_view.zar_file = value
        self.__zar_file = Path(value).with_suffix(".ZAR")
        self.TheTool.SetArchiveFileName(str(self.__zar_file))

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
        name: str = None,
        *,
        show_progress: bool = False,
        zar_file: str | Path = None,
        use_data_compression: bool = None,
        overwrite: bool = None,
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

        if file.exists():
            if self.overwrite:
                logger.warning(
                    f"The file '{file.resolve()}' exists, the operation will overwrite it."
                )
            else:
                raise FileExistsError(f"The file '{file}' exists and overwrite is set to False.")

        base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(use_data_compression=use_data_compression),
        )

        meta = CreateArchiveExecMetadata(
            **base_meta.asdict(),
            zar_file=self.last_settings.get("zar_file") or file,
            use_data_compression=self.settings_view.use_data_compression,
            overwrite=self.overwrite,
        )

        return CreateArchiveOutput(meta, name=name)

    def settings(
        self,
        lock=False,
        zar_file: str | Path = None,
        use_data_compression: bool = None,
        overwrite: bool = None,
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
        self.overwrite = overwrite if overwrite is not None else self.overwrite
        self.zar_file = zar_file if zar_file is not None else self.zar_file
        res = super().settings(
            lock,
            **filter_none_to_dict(
                zar_file=zar_file, use_data_compression=use_data_compression, overwrite=overwrite
            ),
        )
        return res

    @contextmanager
    def temp_settings(
        self,
        lock=False,
        zar_file: str | Path = None,
        use_data_compression: bool = None,
        overwrite: bool = None,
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
        pre_overwrite = self.overwrite
        pre_zar_file = self.zar_file

        self.overwrite = overwrite if overwrite is not None else self.overwrite
        self.zar_file = zar_file if zar_file is not None else self.zar_file

        with super().temp_settings(
            lock,
            **filter_none_to_dict(use_data_compression=use_data_compression),
        ):
            yield

        self.overwrite = pre_overwrite
        self.zar_file = pre_zar_file


class RestoreZARTool(Tool):
    """Tool to restore an OpticStudio system from a Zemax Archive."""

    _setting_metadata = {
        "output_folder": _SettingInfo("OutputFolder"),
        "files": _SettingInfo("FileOverwriteStatuses"),
        "to_project_directory": _SettingInfo("ExtractAllFilesToProjectDirectory"),
    }

    _unreadable_settings = ("output_folder", "files")

    def __init__(self, opsys=None):
        """Construct the tool."""
        super().__init__(ToolType.RestoreZAR, opsys, defer_sview_init=True)
        self.__output_folder = Path(opsys.filepath).parent
        self._initialize(self.TheTool, has_interface=True)
        self.__files = []

    def _initialize_file_status(self):
        """Initialize the internal file status list from the tool."""
        for i in range(self.TheTool.NumberOfFilesInArchive):
            self.__files.append(
                ArchivedFileOverwriteStatus(
                    filename=self.TheTool.GetFileNameInArchive(i), overwritten=False
                ),
            )
        logger.debug(f"The files in archive:\n\t{'\n\t'.join([f.filename for f in self.__files])}")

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
        self.__zar_file = Path(value).with_suffix(".ZAR")
        self.TheTool.SetFileName(str(self.__zar_file))
        self._initialize_file_status()

    @property
    def output_folder(self) -> Path:
        """The output folder to restore files to."""
        self.__output_folder = Path(self.TheTool.GetOutputFolder())
        return self.__output_folder

    @output_folder.setter
    def output_folder(self, value: str | Path):
        self.settings_view.output_folder = value
        self.__output_folder = Path(value)
        self.TheTool.SetOutputFolder(str(Path(value)))

    @property
    def files(self) -> list[ArchivedFileOverwriteStatus]:
        """The list of files in the Zemax Archive."""
        return self.__files

    def set_overwrite_file(self, file: ArchivedFileOverwriteStatus | str, overwrite: bool = None):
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
        self.TheTool.SetFileOverwriteStatus(filenumber, overwrite)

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
        name: str = None,
        *,
        show_progress: bool = False,
        zar_file: str | Path = None,
        output_folder: str | Path = None,
        to_project_directory: bool = None,
        overwrite: bool = None,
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

        overwrite : bool, optional
            Whether to overwrite existing files during restore, by default None

        Returns
        -------
        RestoreArchiveOutput
            The output associated with the Restore Zemax Archive execution.
        """
        if zar_file is not None:
            self.zar_file = zar_file

        self.output_folder = output_folder or self.output_folder
        if overwrite is not None:
            if overwrite:
                self.set_all_overwrite()
            else:
                self.set_no_overwrite()

        base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(to_project_directory=to_project_directory),
            **kwargs,
        )

        meta = RestoreArchiveExecMetadata(
            **base_meta.asdict(),
            zar_file=self.zar_file,
            output_folder=self.output_folder,
            file_status=self.files,
            to_project_directory=self.settings_view.to_project_directory,
        )

        return RestoreArchiveOutput(meta, name=name)

    def settings(
        self,
        lock=False,
        zar_file: str | Path = None,
        file_status: list[ArchivedFileOverwriteStatus] = None,
        output_folder: str | Path = None,
        to_project_directory: bool = None,
    ) -> SettingsView:
        """Specify / retrieve values for the Zemax Archive Creator settings.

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
                file_status=file_status,
                output_folder=output_folder,
                to_project_directory=to_project_directory,
            ),
        )
        return res

    @contextmanager
    def temp_settings(
        self,
        lock=False,
        zar_file: str | Path = None,
        file_status: list[ArchivedFileOverwriteStatus] = None,
        output_folder: str | Path = None,
        to_project_directory: bool = None,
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
        ):
            yield
