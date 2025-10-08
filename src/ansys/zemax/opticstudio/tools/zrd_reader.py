"""NSC ray database reader tool related classes."""

from contextlib import contextmanager
from pathlib import Path
from typing import Iterable

from .._setting_info import _SettingInfo
from ..enums.files import ZRDFormatType
from ..enums.tools import ToolType
from ..results.outputs.tools.zrd import ZRDReaderExecMetadata, ZRDResultsReader
from ..task import SettingsView, Task
from ..utilities.misc import filter_none_to_dict
from ..utilities.reqs import requires_zos_version, unavailable_in_zos_version
from .tool import Tool


def _validate_zrd_file(value, opsys, *_):
    if isinstance(value, str) and value.casefold() == "default":
        value = opsys.filepath

    filepath = Path(value).with_suffix(".ZRD").resolve()
    if not filepath.is_file():
        raise FileNotFoundError(f"The file '{filepath}' could not be found.")

    return str(filepath)


class RayDatabaseReaderTool(Tool):
    """A non-sequential ZRD file reader tool."""

    _setting_metadata = {
        "zrd_file": _SettingInfo("ZRDFile", validator=_validate_zrd_file),
        "ray_filter": _SettingInfo("Filter"),
    }
    _unreadable_settings = ("zrd_file",)

    _only_enabled_for = "nsc"

    @requires_zos_version("24R1", feature_name="RayDatabaseReaderTool")
    @unavailable_in_zos_version(
        "25R1",
        feature_name="RayDatabaseReaderTool",
        reason="a critical issue with reading ZRD files via the ZOS-API",
    )
    def __init__(self, opsys=None):
        """Construct the tool."""
        super().__init__(ToolType.RayDatabaseReader, opsys, defer_sview_init=True)
        self.__zrd_file = Path(opsys.filepath).with_suffix(".ZRD")
        self._zrd_format = ZRDFormatType.CompressedFullData
        self._initialize(self.TheTool, has_interface=True)

    @property
    def zrd_file(self) -> Path:
        """The ZRD file to read from."""
        return Path(self.__zrd_file)

    @zrd_file.setter
    def zrd_file(self, value: str | Path):
        self.settings_view.zrd_file = value
        self.__zrd_file = _validate_zrd_file(value, self.opsys)

    @property
    def ray_filter(self) -> str:
        """A filter to apply to the ray trees."""
        return self.settings_view.ray_filter

    @ray_filter.setter
    def ray_filter(self, value: str):
        self.settings_view.ray_filter = value

    @Task._wraps_run
    def run(
        self,
        name: str = None,
        *,
        show_progress: bool = False,
        zrd_file: str | Path = None,
        ray_filter: str = None,
    ):
        """Execute the ray database reader with the specified settings.

        Parameters
        ----------
        show_progress : bool
            Whether to display a progress bar of the ray database reader tool progress.

            Default: False

        zrd_file : str | Path
            The ZRD file to read rays from. Setting this to "default" will result in an attempt
            to read from a ZRD file with the same name as the lens file in the same directory.

            Default: None, such that the current value as given by :attr:`.RayDatabaseReaderTool.zrd_file` is used.

        ray_filter : str
            Optional filter to apply to the read ray trees.

            Default: None, such that the current value as given by :attr:`.RayDatabaseReaderTool.ray_filter` is used.

        Returns
        -------
        reader : :class:`.ZRDResultsReader`
            A results object with generator-based iterator support over rays and their segments.
        """
        settings_cache = filter_none_to_dict(zrd_file=zrd_file)
        base_meta = self._base_run(
            show_progress=show_progress,
            settings_cache=settings_cache,
            **filter_none_to_dict(zrd_file=zrd_file, ray_filter=ray_filter),
        )

        meta = ZRDReaderExecMetadata(
            **base_meta.asdict(),
            zrd_file=settings_cache.get("zrd_file") or self.zrd_file,
            zrd_format=self._zrd_format,
        )
        return ZRDResultsReader(self.TheTool.GetResults(), meta, self, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        zrd_file: str | Path = None,
        ray_filter: str = None,
    ) -> SettingsView:
        """Specify / retrieve values for the Ray Database Reader settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        zrd_file : str | Path
            The ZRD file to read rays from.

            Default: None, meaning this setting will not updated.

        ray_filter : str
            Optional filter to apply to the read ray trees.

            Default: None, meaning this setting will not updated.

        Returns
        -------
        settings : :class:`.SettingsView`
            A view object of the underlying settings.
        """
        return super().settings(
            lock=lock, **filter_none_to_dict(zrd_file=zrd_file, ray_filter=ray_filter)
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        zrd_file: str | Path = None,
        ray_filter: str = None,
    ):
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        zrd_file : str | Path
            The ZRD file to read rays from.

            Default: None, meaning this setting will not updated.

        ray_filter : str
            Optional filter to apply to the read ray trees.

            Default: None, meaning this setting will not updated.

        Returns
        -------
        values : dict[str, Any]
            A dict of all the setting names and their corresponding values. Includes aliases
            as keys.
        """
        with super().temp_settings(
            lock=lock, **filter_none_to_dict(zrd_file=zrd_file, ray_filter=ray_filter)
        ):
            yield
