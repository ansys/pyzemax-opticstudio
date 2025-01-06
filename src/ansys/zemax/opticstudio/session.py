"""Logic relating to the creation of a connection to the ZOS-API."""

import importlib
import logging
from pathlib import Path
import platform
import time
import warnings

import clr

from . import Quantity, __version__
from .enums.conn import ZOSConnectionType
from .utilities.com import raise_if_disconnected
from .utilities.data import BaseFrozenData, derived_frozen_dataclass
from .utilities.strings import indent, quoted
from .zos import ZOS

# NOTE (sjr) This file must not eagerly import any modules which themselves
#            eagerly import the SESSION singleton instantiated in __init__.py

logger = logging.getLogger(__name__)


@derived_frozen_dataclass
class SessionMetadata(BaseFrozenData):
    """Meta-data associated with the PyZemax session."""

    platform_version: str
    python_version: str
    pyzemax_version: str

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
        self.__TheConnection = None  # ZOS-API connection object
        self.__conn_type = ZOSConnectionType.NotConnected
        self.__attempting_connection = False
        self.__is_being_deleted = False
        self.__ZOSAPI = None
        self.__zos = None  # The ZOS object
        self.__defined_types = tuple()

        self.__cache = {}

        self.__meta = SessionMetadata(
            platform_version=platform.platform(),
            python_version=platform.python_version(),
            pyzemax_version=__version__,
        )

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
    def cache(self) -> dict[str]:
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
    def zos(self) -> ZOS:
        """The :class:`.ZOS` object associated with the session.

        This will be `None` if :attr:`._ZOSSession.active` is False.
        """
        return self.__zos

    @property
    @raise_if_disconnected
    def ZOSAPI(self):
        """A handle to the underlying `ZOSAPI` namespace / module.

        Type: ``ZOSAPI``
        """
        return self.__ZOSAPI

    def __load_defined_types(self, interfaces_path: Path):
        clr.AddReference("System.Reflection")
        Reflection = importlib.import_module("System.Reflection")

        interfaces_ref = Reflection.Assembly.LoadFile(str(interfaces_path))
        self.__defined_types = tuple(interfaces_ref.DefinedTypes)

    def open(self, dll_path: Path, is_standalone: bool, instance_id: int = None) -> ZOS:
        """Open a connection to the ZOS-API."""
        try:
            self.__attempting_connection = True
            start = time.time()
            logger.info("Opening connection to ZOS-API.")

            dll_path = Path(dll_path).resolve()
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
            clr.AddReference(str(zosapi_path))
            clr.AddReference(str(zosapi_interfaces_path))
            self.__ZOSAPI = importlib.import_module("ZOSAPI")
            logger.trace("Successfully imported ZOSAPI module.")

            self.__TheConnection = self.ZOSAPI.ZOSAPI_Connection()
            if self.TheConnection is None:
                raise RuntimeError("Unable to initialize .NET connection to ZOSAPI")
            self.__conn_type = (
                ZOSConnectionType.Standalone if is_standalone else ZOSConnectionType.Interactive
            )
            dur = Quantity(time.time() - start, "s")
            logger.info(f"Successfully connected to ZOS-API in {dur:.3f~#P}")

            self.__load_defined_types(zosapi_interfaces_path)

            # Make the ZOS instance
            self.__zos = ZOS(instance_id=instance_id)
        finally:
            self.__attempting_connection = False

        return self.zos

    def close(self):
        if not self.active:
            if not self.__is_being_deleted:
                warnings.warn(
                    "Skipping attempt to close an API connection which was already closed."
                )
        else:
            if not self.__is_being_deleted:
                logger.info("Closing connection to ZOS-API.")

                self.__cache["license"] = self.zos.license_type
                self.__cache["zos_version"] = self.zos.version
            if self.zos:
                self.zos._shutdown()
            self.__zos = None
            self.__defined_types = tuple()
            self.__TheConnection = None
            if not self.__is_being_deleted:
                logger.info("Successfully closed connection to ZOS-API.")
        self.__conn_type = ZOSConnectionType.NotConnected
