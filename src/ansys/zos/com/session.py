"""Logic relating to the creation of a connection to the ZOS-API."""

import importlib
import logging
from pathlib import Path
import time
import warnings
import winreg

import clr

from . import Quantity
from .enums.conn import ZOSConnectionType
from .utilities.com import raise_if_disconnected
from .zos import ZOS

# NOTE (sjr) This file must not eagerly import any modules which themselves
#            eagerly import the SESSION singleton instantiated in __init__.py

logger = logging.getLogger(__name__)


class _ZOSSession:
    """A singleton class initialized on import of pyzos.

    This enables a connection to the .NET API to be opened and closed, as well as holding
    a reference to the current ZOS (wrapper around the OpticStudio instance) object.
    """

    def __init__(self):
        self.__net_helper_path = None
        self.__TheConnection = None  # ZOS-API connection object
        self.__conn_type = ZOSConnectionType.NotConnected
        self.__attempting_connection = False
        self.__is_being_deleted = False
        self.__ZOSAPI = None
        self.__zos = None  # The ZOS object
        self.__defined_types = tuple()

    def __del__(self):
        self.__is_being_deleted = True
        self.close()

    @property
    def active(self):
        """Whether the ZOS session is currently active."""
        return self.zos is not None

    @property
    def attempting_connection(self):
        """Whether a connection to the API is currently being attempted."""
        return self.__attempting_connection

    @property
    def connection_type(self) -> ZOSConnectionType:
        """Mode of connection to the API."""
        return self.__conn_type

    @property
    def COM_defined_types(self):
        """Type info for all the types exposed by the ZOSAPI_Interfaces assembly."""
        return self.__defined_types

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

    def open(
        self, is_standalone: bool, dll_path: str | Path = None, instance_id: int = None
    ) -> ZOS:
        """Open a connection to the ZOS-API."""
        try:
            self.__attempting_connection = True
            start = time.time()
            logger.info("Attempting to open connection to ZOS-API.")
            if dll_path:
                dll_path = Path(dll_path).resolve()
                net_helper_path = dll_path / "ZOSAPI_NetHelper.dll"
            else:
                # Attempt to determine location of default ZOSAPI_NetHelper.dll automatically
                hkey = winreg.OpenKey(
                    winreg.ConnectRegistry(None, winreg.HKEY_CURRENT_USER),
                    r"Software\Zemax",
                    reserved=0,
                    access=winreg.KEY_READ,
                )
                zemax_data_path, _ = winreg.QueryValueEx(hkey, "ZemaxRoot")
                net_helper_path = Path(zemax_data_path) / "ZOS-API/Libraries/ZOSAPI_NetHelper.dll"
                winreg.CloseKey(hkey)

            # Some sanity checks on the DLLs attempting to be loaded
            _check_dll_file_exists(net_helper_path, dll_path is not None)
            if self.__net_helper_path is not None and net_helper_path != self.__net_helper_path:
                raise RuntimeError(
                    "Cannot launch a new session using a different DLL path than the "
                    "first launch during the same Python kernel run-time."
                )
            self.__net_helper_path = net_helper_path
            logger.debug("Using NetHelper path: %s", self.__net_helper_path)

            clr.AddReference(str(self.__net_helper_path))
            ZOSAPI_NetHelper = importlib.import_module("ZOSAPI_NetHelper")
            logger.debug("Successfully imported ZOSAPI_NetHelper module.")

            # Find the installed version of OpticStudio and determine the ZOS root directory
            if dll_path:
                api_path = dll_path
            elif ZOSAPI_NetHelper.ZOSAPI_Initializer.Initialize():
                api_path = Path(ZOSAPI_NetHelper.ZOSAPI_Initializer.GetZemaxDirectory())
            else:
                raise RuntimeError(
                    "Unable to locate Ansys Zemax OpticStudio! Try specifying 'azos_version', "
                    "or 'dll_path', in the launch call."
                )

            zosapi_path = api_path / "ZOSAPI.dll"
            _check_dll_file_exists(zosapi_path, dll_path is not None)

            zosapi_interfaces_path = api_path / "ZOSAPI_Interfaces.dll"
            _check_dll_file_exists(zosapi_interfaces_path, dll_path is not None)

            logger.debug("Using ZOS-API DLL path: %s", zosapi_path)
            clr.AddReference(str(zosapi_path))
            clr.AddReference(str(zosapi_interfaces_path))
            self.__ZOSAPI = importlib.import_module("ZOSAPI")
            logger.debug("Successfully imported ZOSAPI module.")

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
            self.__zos._initialize()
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
            if self.zos:
                self.zos._shutdown()
            self.__zos = None
            self.__defined_types = tuple()
            self.__TheConnection = None
            if not self.__is_being_deleted:
                logger.info("Successfully closed connection to ZOS-API.")
        self.__conn_type = ZOSConnectionType.NotConnected


def _check_dll_file_exists(path: Path, explicit_dll: bool):
    if not path.is_file():
        if explicit_dll:
            suggest = "ensure the dll_path argument was set correctly."
        else:
            suggest = "try specifying an explicit dll_path."

        raise FileNotFoundError(f"Could not locate {path.name}, " + suggest)
