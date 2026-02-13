"""Logic relating to the creation of a connection to the ZOS-API."""

from dataclasses import dataclass
import datetime
import importlib
import logging
import os
from pathlib import Path
import platform
import time
from types import ModuleType
from typing import Any, Literal, cast
import warnings

import clr
from packaging.version import Version

from . import Quantity, __version__
from .enums.conn import ZOSConnectionType
from .enums.logs import ActionSystemStatusLogVerbosity
from .env import logtrace
from .utilities.data import BaseFrozenData
from .utilities.misc import is_path_like
from .utilities.net import raise_if_disconnected, suppress_remoting_exception
from .utilities.strings import indent, quoted
from .versioning import AZOSVersion
from .zos import ZOS

# NOTE (sjr) This file must not eagerly import any modules which themselves
#            eagerly import the SESSION singleton instantiated in __init__.py

logger = logging.getLogger(__name__)


@dataclass(frozen=True, eq=False)
class SessionMetadata(BaseFrozenData):
    """Meta-data associated with the PyZemax session."""

    platform_version: str
    python_version: Version
    pyzemax_version: Version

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
        self.__dll_path = None
        self.__TheConnection: Any = None  # ZOS-API connection object
        self.__conn_type = ZOSConnectionType.NotConnected
        self.__attempting_connection = False
        self.__is_being_deleted = False
        self.__ZOSAPI: ModuleType | None = None
        self.__zos = None  # The ZOS object
        self.__defined_types = tuple()

        self.__cache = {}

        self.__meta = SessionMetadata(
            platform_version=platform.platform(),
            python_version=Version(platform.python_version()),
            pyzemax_version=Version(__version__),
        )

        self.system_status_log_verbosity = ActionSystemStatusLogVerbosity.Off
        self.enable_not_yet_impl_log_warnings = True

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
    def COM_defined_types(self):
        """Type info for all the types exposed by the ZOSAPI_Interfaces assembly."""
        return self.__defined_types

    @property
    def metadata(self) -> SessionMetadata:
        return self.__meta

    @property
    @raise_if_disconnected
    def TheConnection(self):
        """A reference to the underlying connection object.

        Type: ``ZOSAPI.IZOSAPI_Connection``
        """
        return self.__TheConnection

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
        return self.__ZOSAPI  # pyright: ignore[reportReturnType]

    def __load_defined_types(self, interfaces_path: Path):
        clr.AddReference("System.Reflection")  # pyright: ignore[reportAttributeAccessIssue]
        Reflection = importlib.import_module("System.Reflection")

        interfaces_ref = Reflection.Assembly.LoadFile(str(interfaces_path))
        self.__defined_types = tuple(interfaces_ref.DefinedTypes)

    def open(
        self,
        version: str | Path | AZOSVersion,
        is_standalone: bool,
        instance_id: int | None = None,
    ) -> ZOS:
        """Open a connection to the ZOS-API."""
        rversion, dll_path = self.determine_dll_path(version)

        try:
            self.__attempting_connection = True
            start = time.time()
            logger.info("Opening connection to ZOS-API.")

            if self.__dll_path is not None and dll_path != self.__dll_path:
                raise RuntimeError(
                    "Cannot launch a new session using a different version of AZOS to the one "
                    "already launched during this Python kernel run-time."
                )
            self.__dll_path = dll_path

            zosapi_path = dll_path / "ZOSAPI.dll"
            if not zosapi_path.is_file():
                raise FileNotFoundError(f"Could not locate '{zosapi_path}'!")

            zosapi_interfaces_path = dll_path / "ZOSAPI_Interfaces.dll"
            if not zosapi_interfaces_path.is_file():
                raise FileNotFoundError(f"Could not locate '{zosapi_interfaces_path}'!")

            logger.debug("Using ZOS-API DLL path: '%s'", zosapi_path)
            clr.AddReference(str(zosapi_path))  # pyright: ignore[reportAttributeAccessIssue]
            clr.AddReference(str(zosapi_interfaces_path))  # pyright: ignore[reportAttributeAccessIssue]
            self.__ZOSAPI = importlib.import_module("ZOSAPI")
            logtrace(logger, "Successfully imported ZOSAPI module.")

            self.__TheConnection = self.ZOSAPI.ZOSAPI_Connection()
            if self.TheConnection is None:
                raise RuntimeError("Unable to initialize .NET connection to ZOSAPI")
            self.__conn_type = ZOSConnectionType.Standalone if is_standalone else ZOSConnectionType.Interactive
            dur = Quantity(time.time() - start, "s")
            logger.info(f"Successfully connected to ZOS-API in {dur:.3f~#P}")

            self.__load_defined_types(zosapi_interfaces_path)

            # Make the ZOS instance
            self.__zos = ZOS(rversion, instance_id=instance_id)
            if self.connection_type == ZOSConnectionType.Interactive:
                from .analyses import Analysis

                opsys = self.__zos.primary_system
                for i in range(opsys.TheSystem.Analyses.NumberOfAnalyses):
                    if TheAnalysis := opsys.TheSystem.Analyses.Get_AnalysisAtIndex(i + 1):
                        an = Analysis._from_existing(TheAnalysis, opsys)
                        logger.debug("Loaded existing analysis %s into system '%s'", an.name, opsys.name)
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
            self.__defined_types = tuple()
            self.__TheConnection = None
            if not self.__is_being_deleted:
                logger.info("Successfully closed connection to ZOS-API.")
        self.__conn_type = ZOSConnectionType.NotConnected

    @classmethod
    def determine_dll_path(cls, version: str | Path | AZOSVersion) -> tuple[AZOSVersion | datetime.date, Path]:
        if is_path_like(version):  # pyright: ignore[reportArgumentType]
            dll_path = Path(version).expanduser().resolve()  # pyright: ignore[reportArgumentType]
            if not dll_path.exists():
                raise ValueError(f"The specified version path '{dll_path}' does not exist!")
            if not dll_path.is_dir():
                raise ValueError(f"The specified version path '{dll_path}' is not a directory!")

            try:
                # Attempt to parse the version from the final path component
                rversion = AZOSVersion(dll_path.name)
            except:
                # otherwise just determine the modified date of the ZOSAPI.dll file
                # in the directory, this will then be used later on in ZOS.__init__
                # to construct an AZOSVersion object using the app version info
                zosapi_dll = dll_path / "ZOSAPI.dll"
                if zosapi_dll.is_file():
                    rversion = datetime.datetime.fromtimestamp(zosapi_dll.stat().st_mtime).date()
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

        versions = {
            ver: path
            for ver, path in sorted(
                (
                    (AZOSVersion(sd.name), sd)
                    for sd in Path(program_files).iterdir()
                    if sd.is_dir() and sd.name.casefold().startswith("ansys zemax opticstudio")
                ),
                # sort versions in descending order
                key=lambda x: x[0],
                reverse=True,
            )
        }
        match only:
            case "stable":
                return {v: p for v, p in versions.items() if v.is_stable}
            case "pre-release":
                return {v: p for v, p in versions.items() if v.is_prerelease}

        return versions
