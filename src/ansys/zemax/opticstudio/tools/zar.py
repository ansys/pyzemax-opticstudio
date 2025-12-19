"""ZAR tool related classes."""

from contextlib import contextmanager
import logging
from pathlib import Path

from .._setting_info import _SettingInfo
from ..enums.tools import ToolType
from ..results.outputs.tools.zar import (
    CreateArchiveExecMetadata,
    CreateArchiveOutput,
)
from ..task import SettingsView, Task
from ..utilities.misc import filter_none_to_dict
from .tool import Tool

logger = logging.getLogger(__name__)


def _validate_zar_file(value, *_):
    filepath = Path(value).with_suffix(".ZAR").resolve()
    return str(filepath)


def _convert_zar_file(value, *_):
    filepath = Path(value).with_suffix(".ZAR").resolve()
    return str(filepath)


class CreateZARTool(Tool):
    """Tool to create a Zemax Archive from an OpticStudio system."""

    _setting_metadata = {
        "zar_file": _SettingInfo(
            "ZARFile", validator=_validate_zar_file, converter=_convert_zar_file
        ),
        "use_data_compression": _SettingInfo("UseDataCompression"),
        "overwrite": _SettingInfo("OverwriteExistingFile"),
    }

    _unreadable_settings = ("zar_file", "overwrite")

    def __init__(self, opsys=None):
        """Construct the tool."""
        super().__init__(ToolType.CreateZAR, opsys, defer_sview_init=True)
        self.__overwrite = False
        self._initialize(self.TheTool, has_interface=True)

    @property
    def zar_file(self) -> Path:
        """The Zemax Archive file to create."""
        if self.TheTool.GetArchiveFileName() == "":
            logger.info(
                "No Zemax Archive file specified in ZOS, defaulting to system file path with .ZAR extension."
            )
            file = _convert_zar_file(self.opsys.filepath.with_suffix(".ZAR").resolve())
            self.TheTool.SetArchiveFileName(file)
        else:
            file = self.TheTool.GetArchiveFileName()

        return Path(file)

    @zar_file.setter
    def zar_file(self, value: str | Path):
        self.settings_view.zar_file = value
        file = _convert_zar_file(value)
        self.TheTool.SetArchiveFileName(file)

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

        if file.exists() and not self.overwrite:
            logger.error(
                f"""The file '{file}' exists, the operation is not
                executed. If you would like to overwrite it, please set the
                'overwrite' parameter to True and try again."""
            )
            return None

        if file.exists():
            logger.warning(f"The file '{file}' exists, the operation will overwrite it.")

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
