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

"""NSC ray database reader tool related classes."""

from contextlib import contextmanager
from pathlib import Path
from typing import Generator, Iterable

from .. import Quantity
from .._setting_info import _SettingInfo
from ..enums.files import ZRDFormatType
from ..enums.logs import ActionSystemStatusLogVerbosity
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

    _action_severity = ActionSystemStatusLogVerbosity.Off  # this tool does not modify the system

    @requires_zos_version("24R1", feature_name="RayDatabaseReaderTool")
    @unavailable_in_zos_version(
        "25R1",
        feature_name="RayDatabaseReaderTool",
        reason="a critical issue with reading ZRD files via the ZOS-API",
    )
    def __init__(self, opsys=None):
        """Initialize the tool."""
        super().__init__(ToolType.RayDatabaseReader, opsys, defer_sview_init=True)
        self.__zrd_file = Path(self.opsys.filepath).with_suffix(".ZRD")
        self._zrd_format = ZRDFormatType.CompressedFullData
        self._initialize(self.TheTool, has_interface=True)

    @property
    def zrd_file(self) -> Path:
        """The ZRD file to read from."""
        return Path(self.__zrd_file)

    @zrd_file.setter
    def zrd_file(self, value: str | Path):
        self.__zrd_file = _validate_zrd_file(value, self.opsys)
        self.TheTool.ZRDFile = str(self.__zrd_file)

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
        name: str | None = None,
        *,
        show_progress: bool = False,
        zrd_file: str | Path | None = None,
        ray_filter: str | None = None,
        **_,
    ) -> ZRDResultsReader:
        """Execute the ray database reader with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar of the ray database reader tool progress.

            Default: False

        zrd_file : str | pathlib.Path
            The ZRD file to read rays from. Setting this to "default" will result in an attempt
            to read from a ZRD file with the same name as the lens file in the same directory.

            Default: None, such that the current value of this setting is used.

        ray_filter : str
            Optional filter to apply to the read ray trees.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        reader : :class:`.ZRDResultsReader`
            A results object providing reader methods to process the ray database into structured arrays.
        """
        base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(zrd_file=zrd_file, ray_filter=ray_filter),
        )

        settings_cache = self.get_last_settings()
        stg_zrd_file: Path = settings_cache["zrd_file"]
        meta = ZRDReaderExecMetadata(
            **base_meta.asdict(),
            zrd_file=stg_zrd_file,
            zrd_file_size=Quantity(stg_zrd_file.stat().st_size, "byte"),
            zrd_format=self._zrd_format,
        )
        return ZRDResultsReader(self.TheTool.GetResults(), meta, self, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        zrd_file: str | Path | None = None,
        ray_filter: str | None = None,
        **_,
    ) -> SettingsView:
        """Specify / retrieve values for the Ray Database Reader settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        zrd_file : str | pathlib.Path
            The ZRD file to read rays from.

            Default: None, meaning this setting will not be updated.

        ray_filter : str
            Optional filter to apply to the read ray trees.

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        settings : :class:`.SettingsView`
            A view object of the underlying settings.
        """
        return super().settings(lock=lock, **filter_none_to_dict(zrd_file=zrd_file, ray_filter=ray_filter))

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        zrd_file: str | Path | None = None,
        ray_filter: str | None = None,
        **_,
    ) -> Generator[SettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        zrd_file : str | pathlib.Path
            The ZRD file to read rays from.

            Default: None, meaning this setting will not be updated.

        ray_filter : str
            Optional filter to apply to the read ray trees.

            Default: None, meaning this setting will not be updated.

        Yields
        ------
        :class:`.SettingsView`
            A view object of the underlying settings.
        """
        with super().temp_settings(
            lock=lock, **filter_none_to_dict(zrd_file=zrd_file, ray_filter=ray_filter)
        ) as settings_view:
            yield settings_view
