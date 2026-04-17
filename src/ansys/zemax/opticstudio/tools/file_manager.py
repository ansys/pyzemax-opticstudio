# pyright: reportReturnType=false

"""File Manager tool related classes."""

from collections import defaultdict
from contextlib import contextmanager
import logging
from typing import Iterable, Literal, overload

from ansys.zemax.opticstudio.utilities.misc import filter_none_to_dict

from .._setting_info import _SettingInfo
from ..enums.file_manger import _TY_KNOWN_FOLDERS, FileSource, KnownFolder
from ..enums.tools import ToolType
from ..results.outputs.tools.file_manager import File, FileManagerExecMetadata, FileManagerOutput, _format_files
from ..task import SettingsView, Task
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
        """Construct the tool."""
        super().__init__(ToolType.FileManager, opsys)
        self._update_file_infos()
        self._initialize(self.TheTool, has_interface=True)

    def _update_files_in_use_info(self):
        """Update the list of files in use."""
        self.TheTool.Operation = get_zosapi_symbol("Tools.FileManager.Operation.GetFilesInUse")
        self.TheTool.RunAndWaitForCompletion()
        self.__files_in_use = defaultdict(list)
        self.__files_in_use_id = {}
        for i in range(1, self.TheTool.NumberOfFiles + 1):
            net_file = self.TheTool.GetFile(i)
            file = File(
                id=i,
                name=net_file.Name,
                known_folder=KnownFolder[net_file.KnownFolder.ToString()],
                relative_path=net_file.RelativePath,
                source=FileSource[net_file.Source.ToString()],
            )
            self.__files_in_use[net_file.KnownFolder.ToString()].append(file)
            self.__files_in_use_id[i] = file
        self.TheTool.Operation = get_zosapi_symbol("Tools.FileManager.Operation.None")

    def _update_additional_files_info(self):
        """Update the list of additional files."""
        self.TheTool.Operation = get_zosapi_symbol("Tools.FileManager.Operation.GetAdditionalFiles")
        self.TheTool.RunAndWaitForCompletion()
        self.__additional_files = defaultdict(list)
        self.__additional_files_id = {}
        for i in range(1, self.TheTool.NumberOfFiles + 1):
            net_file = self.TheTool.GetFile(i)
            file = File(
                id=i,
                name=net_file.Name,
                known_folder=KnownFolder[net_file.KnownFolder.ToString()],
                relative_path=net_file.RelativePath,
                source=FileSource[net_file.Source.ToString()],
            )
            self.__additional_files[net_file.KnownFolder.ToString()].append(file)
            self.__additional_files_id[i] = file
        self.TheTool.Operation = get_zosapi_symbol("Tools.FileManager.Operation.None")

    def _update_file_infos(self):
        """Update the file information from the tool."""
        self._update_files_in_use_info()
        self._update_additional_files_info()

    def show_current_status(self):
        """Log the current file information."""
        logger.info(f"Current files in use:\n{_format_files(self.files_in_use)}")
        logger.info(f"Current additional files:\n{_format_files(self.additional_files)}")

    @property
    def num_of_files(self) -> int:
        """Number of files returned by the last operation."""
        return sum(len(files) for files in self.files_in_use.values()) + sum(
            len(files) for files in self.additional_files.values()
        )

    @property
    def files_in_use(self) -> dict[str, list[File]]:
        """Get the list of files in use."""
        return self.__files_in_use

    @files_in_use.setter
    def files_in_use(self, value):
        """Set the source of each file in use based on the provided mapping.

        Parameters
        ----------
        value : dict[str, list[:class:`.File`]]
            A mapping from known folder name to list of files. Files present in the
            mapping will be set to use the project source; files absent from the
            mapping will be set to use the root source.
        """
        for files in self.__files_in_use.values():
            for file in files:
                if file.known_folder == KnownFolder.Project:
                    logger.warning(
                        f"File '{file.name}' can only be used in the project folder. No action taken for this file."
                    )
                    continue
                if value.get(file.known_folder.name, []) and file in value[file.known_folder.name]:
                    self.TheTool.UseProjectFile(
                        getattr(get_zosapi_symbol("Tools.FileManager.KnownFolder"), file.known_folder.name),
                        file.relative_path,
                        file.name,
                    )
                else:
                    self.TheTool.UseRootFile(
                        getattr(get_zosapi_symbol("Tools.FileManager.KnownFolder"), file.known_folder.name),
                        file.relative_path,
                        file.name,
                    )

    @property
    def additional_files(self) -> dict[str, list[File]]:
        """Get the list of additional files."""
        return self.__additional_files

    @additional_files.setter
    def additional_files(self, value):
        """Set additional files is not supported."""
        logger.warning("Additional files cannot be set. No action taken.")

    def get_file(self, file_id: int) -> File:
        """Get a file by its id from the files in use.

        Parameters
        ----------
        file_id : int
            The id of the file to retrieve.

        Returns
        -------
        file : :class:`.File`
            The file with the given id, or ``None`` if not found.
        """
        return self.__files_in_use_id.get(file_id)

    def get_additional_file(self, file_id: int) -> File:
        """Get a file by its id from the additional files.

        Parameters
        ----------
        file_id : int
            The id of the file to retrieve.

        Returns
        -------
        file : :class:`.File`
            The additional file with the given id, or ``None`` if not found.
        """
        return self.__additional_files_id.get(file_id)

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
        return self.files_in_use.get(known_folder, [])

    @property
    def all_to(self) -> str:
        """Get the current setting for all_to."""
        res_project = []
        for files in self.files_in_use.values():
            for file in files:
                if file.known_folder != KnownFolder.Project:
                    res_project.append(file.source == FileSource.Project)
                else:
                    res_project.append(True)

        res_root = []
        for files in self.files_in_use.values():
            for file in files:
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
            self.set_all_to_project()
        elif value.casefold() == "root":
            self.set_all_to_root()
        elif value.casefold() == "mixed":
            logger.warning("Mixed source cannot be set. No action taken.")
        else:
            raise ValueError(f"Invalid value for all_to: {value}")

    @overload
    def set_project(self, target: File): ...
    @overload
    def set_project(self, target: int): ...

    def set_project(self, target):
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
            target = self.get_file(target)
            if target is None:
                raise ValueError(f"No file found with id {target}")
        elif not isinstance(target, File):
            raise TypeError("target must be of type File or int")

        known_folder = getattr(get_zosapi_symbol("Tools.FileManager.KnownFolder"), target.known_folder.name)

        self.TheTool.UseProjectFile(known_folder, target.relative_path, target.name)
        self._update_files_in_use_info()

    @overload
    def set_root(self, target: File): ...
    @overload
    def set_root(self, target: int): ...

    def set_root(self, target):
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
            target = self.get_file(target)
            if target is None:
                raise ValueError(f"No file found with id {target}")
        elif not isinstance(target, File):
            raise TypeError("target must be of type File or int")

        known_folder = getattr(get_zosapi_symbol("Tools.FileManager.KnownFolder"), target.known_folder.name)
        if target.known_folder == KnownFolder.Project:
            logger.warning(f"File '{target.name}' can only be used in the project folder. No action taken.")
            return
        self.TheTool.UseRootFile(known_folder, target.relative_path, target.name)
        self._update_files_in_use_info()

    def set_group_project(self, target: _TY_KNOWN_FOLDERS):
        """Make all files in the known folder to have their source to project.

        Parameters
        ----------
        target : str
            The known folder name identifying the group of files to update.
        """
        files = self.get_files_in_group(target)
        for i in files:
            if i.known_folder == KnownFolder.Project:
                logger.warning(
                    f"File '{i.name}' can only be used in the project folder. No action taken for this file."
                )
                continue
            self.TheTool.UseProjectFile(
                getattr(get_zosapi_symbol("Tools.FileManager.KnownFolder"), i.known_folder.name),
                i.relative_path,
                i.name,
            )
        self._update_files_in_use_info()

    def set_group_root(self, target: _TY_KNOWN_FOLDERS):
        """Make all files in the known folder to have their source to root.

        Parameters
        ----------
        target : str
            The known folder name identifying the group of files to update.
        """
        files = self.get_files_in_group(target)
        for i in files:
            if i.known_folder == KnownFolder.Project:
                logger.warning(
                    f"File '{i.name}' can only be used in the project folder. No action taken for this file."
                )
                continue
            self.TheTool.UseRootFile(
                getattr(get_zosapi_symbol("Tools.FileManager.KnownFolder"), i.known_folder.name),
                i.relative_path,
                i.name,
            )
        self._update_files_in_use_info()

    def set_all_to_project(self):
        """Set all files in use to use the project source."""
        files = self.__files_in_use
        for i in files.values():
            for j in i:
                if j.known_folder == KnownFolder.Project:
                    logger.warning(
                        f"File '{j.name}' can only be used in the project folder. No action taken for this file."
                    )
                    continue
                self.TheTool.UseProjectFile(
                    getattr(get_zosapi_symbol("Tools.FileManager.KnownFolder"), j.known_folder.name),
                    j.relative_path,
                    j.name,
                )
        self._update_files_in_use_info()

    def set_all_to_root(self):
        """Set all files in use to use the root source."""
        files = self.__files_in_use
        for i in files.values():
            for j in i:
                if j.known_folder == KnownFolder.Project:
                    logger.warning(
                        f"File '{j.name}' can only be used in the project folder. No action taken for this file."
                    )
                    continue
                self.TheTool.UseRootFile(
                    getattr(get_zosapi_symbol("Tools.FileManager.KnownFolder"), j.known_folder.name),
                    j.relative_path,
                    j.name,
                )
        self._update_files_in_use_info()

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
        name : str, optional
            Name for the output.

            Default: None

        show_progress : bool
            Whether to display a progress bar of the progress.

            Default: False

        all_to : {'project', 'root'}, optional
            Whether to set all files to the project or root source before execution.

            Default: None, such that the current file source settings are preserved.

        Returns
        -------
        out : :class:`.FileManagerOutput`
            The output object containing information about the file management operation.
        """
        if all_to is not None:
            if all_to.casefold() == "project":
                self.set_all_to_project()
            elif all_to.casefold() == "root":
                self.set_all_to_root()
            elif all_to.casefold() == "mixed":
                pass
            else:
                raise ValueError(f"Invalid value for all_to: {all_to}")

        self.TheTool.Operation = get_zosapi_symbol("Tools.FileManager.Operation.GetFilesInUse")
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
        lock : bool | str | Iterable[str], optional
            See :meth:`.Task.settings`.

        all_to : {'project', 'root'}, optional
            Whether to set all files to the project or root source.

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        settings : :class:`.SettingsView`
            A view object of the underlying settings.
        """
        res = super().settings(
            lock,
            all_to=all_to,
        )
        return res

    @contextmanager
    def temp_settings(
        self, lock: bool | str | Iterable[str] = False, all_to: Literal["project", "root"] | None = None, **_
    ):
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str], optional
            See :meth:`.Task.temp_settings`.

        all_to : {'project', 'root'}, optional
            Whether to set all files to the project or root source.

            Default: None, meaning this setting will not be updated.
        """
        with super().temp_settings(
            lock,
            **filter_none_to_dict(all_to=all_to),
        ) as settings_view:
            yield settings_view
