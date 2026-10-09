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

"""Logic relating to the creation of a connection to the ZOS-API."""

from dataclasses import dataclass
import datetime
import logging
import os
from pathlib import Path
import platform
from types import ModuleType
from typing import TYPE_CHECKING, Any, Literal, Optional, cast
import warnings

from ansys.tools.common.path import get_available_ansys_installations
from packaging.version import Version

from . import __version__
from ._backend import PythonNetBackend, ZOSConnectionBackend
from .enums.conn import LicenseType, ZOSConnectionType
from .enums.logs import ActionSystemStatusLogVerbosity
from .utilities._type_aliases import ConvertableToRealScalarQuantityTy
from .utilities.data import BaseFrozenData
from .utilities.misc import is_path_like, timed_op
from .utilities.net import raise_if_disconnected, suppress_remoting_exception
from .utilities.strings import indent, quoted
from .utilities.windows import get_windows_file_property
from .versioning import AZOSVersion, get_unsupported_opticstudio_version_warning, is_supported_opticstudio_version
from .zos import ZOS

if TYPE_CHECKING:
    from pyvista.jupyter import JupyterBackendOptions

# NOTE (sjr) This file must not eagerly import any modules which themselves
#            eagerly import the SESSION singleton instantiated in __init__.py

logger = logging.getLogger(__name__)


@dataclass(frozen=True, eq=False)
class SessionMetadata(BaseFrozenData):
    """Meta-data associated with the PyZemax session."""

    platform_version: str
    """Platform version of the running environment."""
    python_version: Version
    """Python version of the running environment."""
    pyzemax_version: Version
    """PyZemax version of the running environment."""

    _name_formatter = {
        **BaseFrozenData._name_formatter,
        "pyzemax_version": "PyZemax Version",
    }

    _value_formatter = {
        **BaseFrozenData._value_formatter,
        "platform_version": quoted,
        "python_version": quoted,
        "pyzemax_version": quoted,
    }


class _ZOSSession:
    """A singleton class initialized on import of zmx.

    This enables a connection to the .NET API to be opened and closed, as well as holding
    a reference to the current ZOS (wrapper around the OpticStudio instance) object.
    """

    _instance = None

    def __new__(cls, *args, **kwargs):
        """Create, or get, the session singleton."""
        if cls._instance is None:
            cls._instance = super(_ZOSSession, cls).__new__(cls, *args, **kwargs)

        return cls._instance

    def __init__(self):
        self.__backend: ZOSConnectionBackend | None = None

        self.__api_path = None
        self.__conn_type = ZOSConnectionType.NotConnected
        self.__attempting_connection = False
        self.__is_being_deleted = False
        self.__zos = None  # The ZOS object

        self.__cache = {}

        self.__meta = SessionMetadata(
            platform_version=platform.platform(),
            python_version=Version(platform.python_version()),
            pyzemax_version=Version(__version__),
        )

        self.theme: Optional[Literal["dark", "light"]] = None
        self.system_status_log_verbosity = ActionSystemStatusLogVerbosity.Off
        self.enable_not_yet_impl_log_warnings = True
        self.pyvista_jupyter_backend: Optional["JupyterBackendOptions"] = None

    @suppress_remoting_exception
    def __del__(self):
        self.__is_being_deleted = True
        self.close()

    def __str__(self) -> str:
        """Make a string of meta-data associated with the running PyZemax session."""
        return "PyZemax session meta-data:\n" + indent(self.metadata)

    @property
    def active(self):
        """Whether the ZOS session is currently active."""
        return self.zos is not None

    @property
    def attempting_connection(self):
        """Whether a connection to the API is currently being attempted."""
        return self.__attempting_connection

    @property
    def cache(self) -> dict[str, Any]:
        """Cache of items to store after connection closed."""
        return self.__cache

    @property
    def connection_type(self) -> ZOSConnectionType:
        """Mode of connection to the API."""
        return self.__conn_type

    @property
    def metadata(self) -> SessionMetadata:
        return self.__meta

    @property
    @raise_if_disconnected
    def TheConnection(self) -> Any:
        """A reference to the underlying connection object.

        Type: ``ZOSAPI.IZOSAPI_Connection``
        """
        return self.__backend.connection if self.__backend else None

    @property
    def zos(self) -> ZOS | None:
        """The :class:`.ZOS` object associated with the session.

        This will be `None` if :attr:`._ZOSSession.active` is False.
        """
        return self.__zos

    @property
    @raise_if_disconnected
    def ZOSAPI(self) -> ModuleType:
        """A handle to the underlying `ZOSAPI` namespace / module.

        Type: ``ZOSAPI``
        """
        return cast(ModuleType, self.__backend.zosapi if self.__backend else None)

    def _select_backend(self, version: AZOSVersion) -> ZOSConnectionBackend:
        """Select the backend to use for the session."""
        # For now we only have one backend, but this method allows for future expansion and scope
        # for selecting an appropriate backend based on the OpticStudio version specified
        if self.__backend is None:
            self.__backend = PythonNetBackend()

        logger.debug("Selected ZOS-API connection backend: %s", type(self.__backend).__name__)
        return self.__backend

    def open(
        self,
        version: str | Path | AZOSVersion,
        is_standalone: bool,
        timeout: ConvertableToRealScalarQuantityTy | None = None,
        instance_id: int | None = None,
    ) -> ZOS:
        """Open a connection to the ZOS-API."""
        rversion, api_path = self.determine_api_path(version)

        try:
            self.__attempting_connection = True
            logger.info("Opening connection to ZOS-API.")

            backend = self._select_backend(rversion)

            if (
                not backend.supports_changed_version_in_session
                and self.__api_path is not None
                and api_path != self.__api_path
            ):
                raise RuntimeError(
                    f"Cannot change ZOS-API version within the same session. Current API path: '{self.__api_path}'; "
                    f"requested API path: '{api_path}'. To connect to a different version, you must start a new "
                    "session (e.g. by restarting the Python interpreter / kernel or creating a new process)."
                )
            self.__api_path = api_path

            dur, _ = timed_op(lambda: backend.initialize(api_path))
            logger.info(f"Successfully connected to ZOS-API in {dur:.3f~#P}")

            if is_standalone:
                app = backend.create_standalone_application(timeout=timeout)
                self.__conn_type = ZOSConnectionType.Standalone
            else:
                app = backend.connect_as_extension(instance_id=instance_id)
                self.__conn_type = ZOSConnectionType.Interactive

            if not app.IsValidLicenseForAPI:
                license_type = LicenseType(int(app.LicenseStatus))
                msg = f"License '{license_type.name}' is not valid for ZOS-API use!"
                if self.__conn_type == ZOSConnectionType.Interactive:
                    msg += (
                        "\n\nHint: Remember to launch OpticStudio and put it in Interactive Mode "
                        "via Programming -> Interactive Extension, before calling link_zos."
                    )
                raise RuntimeError(msg)

            # Make the ZOS instance
            self.__zos = ZOS(app, rversion)
            if not is_supported_opticstudio_version(self.__zos.version):
                msg = get_unsupported_opticstudio_version_warning(self.__zos.version)
                warnings.warn(msg, stacklevel=2)
                logger.warning(msg, stacklevel=2)
            self.__zos._post_init()
        finally:
            self.__attempting_connection = False

        return cast(ZOS, self.zos)

    def close(self):
        if not self.active:
            if not self.__is_being_deleted:
                warnings.warn("Skipping attempt to close an API connection which was already closed.")
        else:
            zos = cast(ZOS, self.zos)
            if not self.__is_being_deleted:
                logger.info("Closing connection to ZOS-API.")

                self.__cache["license"] = zos.license_type
                self.__cache["zos_version"] = zos.version
            if zos:
                zos._shutdown()
            self.__zos = None
            if self.__backend:
                self.__backend.close()
            if not self.__is_being_deleted:
                logger.info("Successfully closed connection to ZOS-API.")
        self.__conn_type = ZOSConnectionType.NotConnected

    @classmethod
    def determine_api_path(cls, version: str | Path | AZOSVersion) -> tuple[AZOSVersion, Path]:
        if is_path_like(version):  # pyright: ignore[reportArgumentType]
            dll_path = Path(version).expanduser().resolve()  # pyright: ignore[reportArgumentType]
            if not dll_path.exists():
                raise ValueError(f"The specified version path '{dll_path}' does not exist!")
            if not dll_path.is_dir():
                raise ValueError(f"The specified version path '{dll_path}' is not a directory!")

            try:
                # First, attempt to parse the version from the final path component
                rversion = AZOSVersion(dll_path.name)
            except:
                logger.debug(
                    "Failed to parse version from path component '%s'; attempting to read from exe.",
                    dll_path.name,
                )
                # If that fails, next try to get the version from the exe file
                rversion = AZOSVersion(_get_zos_version_str_from_exe(dll_path / "OpticStudio.exe"))
                logger.debug("Determined version from exe: %s", rversion)

                if _is_zos_path_dev_version(dll_path):
                    zosapi_dll = dll_path / "ZOSAPI.dll"
                    if zosapi_dll.is_file():
                        dll_mod_date = datetime.datetime.fromtimestamp(zosapi_dll.stat().st_mtime).date()
                        rversion = AZOSVersion(str(rversion) + " ALPHA " + str(dll_mod_date))
                        logger.debug(
                            "Version path seems to be a development version, updating version to "
                            "include pre-release information: %s",
                            rversion,
                        )
                    else:
                        raise ValueError(
                            f"Could not determine version from path '{dll_path}'; " "ZOSAPI.dll not found in directory."
                        )
        else:
            versions = cls.where_zos_versions()
            if not versions:
                raise RuntimeError(
                    "There are no versions in the Program Files directory. Try specifying a "
                    "manual path as the version argument if you have OpticStudio version(s) "
                    "installed in a non-standard location."
                )
            logger.debug(
                "Detected versions: %s; installed in '%s'",
                ", ".join((str(v.info) for v in versions)),
                Path(os.environ.get("ProgramFiles")),  # pyright: ignore[reportArgumentType]
            )

            match version:
                case "stable":
                    match = next(((v, p) for v, p in versions.items() if v.is_stable), None)
                    if not match:
                        raise ValueError(
                            "No 'stable' versions are installed; only pre-releases! The following "
                            "installed versions were detected: " + ", ".join((str(v.info) for v in versions))
                        )
                    rversion, dll_path = match
                case "latest":
                    rversion, dll_path = next(p for p in versions.items())
                case _:
                    if not isinstance(version, AZOSVersion):
                        rversion = AZOSVersion(str(version))
                    else:
                        rversion = version

                    dll_path = versions.get(rversion)
                    if not dll_path:
                        raise ValueError(
                            f"Could not locate {version}. The following installed versions "
                            "were detected: " + ", ".join((str(v.info) for v in versions))
                        )

            logger.debug(
                "Determined DLL path '%s' for requested version: '%s'",
                dll_path,
                version,
            )

        return rversion, Path(dll_path).resolve()

    @staticmethod
    def where_zos_versions(
        only: Literal["stable", "pre-release"] | None = None,
    ) -> dict[AZOSVersion, Path]:
        program_files = os.environ.get("ProgramFiles")
        if not program_files:
            raise RuntimeError("Could not locate Program Files directory!")

        def _parse_version(folder: Path, ver_name: str | None = None) -> tuple[AZOSVersion, Path] | None:
            try:
                return AZOSVersion(ver_name or folder.name), folder
            except ValueError:
                logger.warning(
                    "Could not parse version from directory name '%s'; skipping this directory in version detection. "
                    "To use this version, you will need to specify the full path, e.g.:  zmx.launch_zos('%s')",
                    folder.name,
                    folder.as_posix(),
                )
                return None

        version_list: list[tuple[AZOSVersion, Path]] = []
        for sd in Path(program_files).iterdir():
            if not sd.is_dir():
                continue

            # Check for standalone OpticStudio installations
            if sd.name.casefold().startswith("ansys zemax opticstudio"):
                if parsed := _parse_version(sd):
                    version_list.append(parsed)

        # Check for OpticStudio versions installed via automated installer
        try:
            for vnum, path in get_available_ansys_installations().items():
                zos_path = Path(path) / "Zemax OpticStudio"
                if vnum <= 0 or not zos_path.is_dir():
                    continue

                if parsed := _parse_version(zos_path, _get_zos_version_str_from_exe(zos_path / "OpticStudio.exe")):
                    version_list.append(parsed)
        except Exception as e:
            logger.warning("Could not detect OpticStudio versions installed via the Ansys automated installer: %s", e)

        version_list.sort(key=lambda x: x[0], reverse=True)  # sort versions in descending order

        versions = {ver: path for ver, path in version_list}
        match only:
            case "stable":
                return {v: p for v, p in versions.items() if v.is_stable}
            case "pre-release":
                return {v: p for v, p in versions.items() if v.is_prerelease}

        return versions


def _get_zos_version_str_from_exe(path: str | Path) -> str:
    version_str = get_windows_file_property(path, "ProductVersion")
    if not version_str:
        raise RuntimeError(f"Could not determine version from file: '{path}'")

    epoch, major, sp, _ = map(int, version_str.split("."))
    return f"{epoch}R{major}.{sp:0>2d}"


def _is_zos_path_dev_version(path: str | Path) -> bool:
    path = Path(path).expanduser().resolve()
    if not path.is_dir():
        return False

    return (path / "runtimes").is_dir()
