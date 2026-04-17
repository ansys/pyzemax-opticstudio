# pyright: reportReturnType=false

"""ZPRJ tool related classes."""

from contextlib import contextmanager
import logging
from pathlib import Path
from typing import Iterable

from .._setting_info import _SettingInfo
from ..enums.tools import ToolType
from ..results.outputs.tools.zprj import (
    CreateProjectArchiveExecMetadata,
    CreateProjectArchiveOutput,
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
            self.zprj_file = Path(self.opsys.filepath).with_suffix(".ZPRJ")
        else:
            self.zprj_file = self.__zprj_file.with_suffix(".ZPRJ")
        self._initialize(self.TheTool, has_interface=True)

    @property
    def zprj_file(self) -> Path:
        """The Zemax Project Archive file to create."""
        return self.__zprj_file

    @zprj_file.setter
    def zprj_file(self, value: str | Path):
        self.__zprj_file = Path(value).with_suffix(".ZPRJ")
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

            Default: None, meaning this setting will not updated.

        use_data_compression : bool, optional
            Whether to use data compression in the Zemax Project Archive file.

            Default: None, meaning this setting will not updated.

        overwrite : bool, optional
            Whether to overwrite the existing Zemax Project Archive file.

            Default: None, meaning this setting will not updated.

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

            Default: None, meaning this setting will not updated.

        use_data_compression : bool, optional
            Whether to use data compression in the Zemax Project Archive file.

            Default: None, meaning this setting will not updated.

        overwrite : bool, optional
            Whether to overwrite the existing Zemax Project Archive file.

            Default: None, meaning this setting will not updated.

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
