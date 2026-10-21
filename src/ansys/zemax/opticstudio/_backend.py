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

"""ZOS-API connection backends."""

from abc import ABC, abstractmethod
import importlib
import logging
import os
from pathlib import Path
from types import ModuleType
from typing import Any, cast

from .enums.conn import LicenseType
from .env import logtrace
from .utilities._type_aliases import ConvertableToRealScalarQuantityTy
from .utilities.misc import classproperty, timed_op
from .utilities.units import to_quantity

logger = logging.getLogger(__name__)


class ZOSConnectionBackend(ABC):
    """Abstract interface for connecting to the ZOS-API."""

    def __init__(self):
        """Initialize the backend."""
        self._zosapi = None
        self._connection = None

    @classproperty
    def supports_changed_version_in_session(cls) -> bool:
        """Whether the backend supports changing the ZOS-API version within a session."""
        return False

    @abstractmethod
    def initialize(self, api_path: Path) -> None:
        """Load necessary resources for the backend."""
        ...

    @abstractmethod
    def create_standalone_application(self, timeout: ConvertableToRealScalarQuantityTy | None = None) -> Any:
        """Launch a new OpticStudio application instance."""
        ...

    @abstractmethod
    def connect_as_extension(self, instance_id: int | None = None) -> Any:
        """Connect to a running OpticStudio instance."""
        ...

    def close(self) -> None:
        """Tear down the connection."""
        self._connection = None

    @property
    def connection(self) -> Any:
        """Return the current ZOS-API connection object."""
        return self._connection

    @property
    def zosapi(self) -> ModuleType:
        """Return the ZOS-API namespace/module."""
        return cast(ModuleType, self._zosapi)


class PythonNetBackend(ZOSConnectionBackend):
    """ZOS-API connection backend using Python.NET."""

    def initialize(self, api_path: Path) -> None:
        """Load necessary DLLs/modules for the backend.

        Parameters
        ----------
        api_path : pathlib.Path
            The path to the ZOS-API installation directory.
        """
        zosapi_path = api_path / "ZOSAPI.dll"
        if not zosapi_path.is_file():
            raise FileNotFoundError(f"Could not locate '{zosapi_path}'!")
        logger.debug("Using ZOS-API DLL path: '%s'", zosapi_path)

        zosapi_interfaces_path = api_path / "ZOSAPI_Interfaces.dll"
        if not zosapi_interfaces_path.is_file():
            raise FileNotFoundError(f"Could not locate '{zosapi_interfaces_path}'!")

        runtime_config_path = api_path / "ZOSAPI.runtimeconfig.json"
        if not runtime_config_path.is_file():  # .NET Framework < 5.0
            logger.debug(
                "No .NET runtime config file found at '%s', assuming .NET Framework < 5.0 runtime.",
                runtime_config_path,
            )
            import clr
        else:  # .NET Core / .NET 5+
            logger.debug(
                "Detected .NET runtime config file at '%s', assuming .NET Core / .NET 5+ runtime.",
                runtime_config_path,
            )

            os.environ["PYTHONNET_RUNTIME"] = "coreclr"
            import clr_loader
            import pythonnet

            logtrace(logger, "Loading CoreCLR runtime with config: '%s'", runtime_config_path)
            rt = clr_loader.get_coreclr(runtime_config=runtime_config_path)
            logtrace(logger, "Initialized CoreCLR runtime object: %s", rt)

            logtrace(logger, "Registering CoreCLR runtime with pythonnet.")
            pythonnet.set_runtime(rt)
            logtrace(logger, "Successfully registered CoreCLR runtime with pythonnet.")

            import clr

        clr.AddReference(str(zosapi_path))  # pyright: ignore[reportAttributeAccessIssue]
        clr.AddReference(str(zosapi_interfaces_path))  # pyright: ignore[reportAttributeAccessIssue]

        if logger.isEnabledFor(logging.DEBUG):
            try:
                from System import AppDomain, Environment  # pyright: ignore[reportMissingImports]
                from System.Runtime.InteropServices import RuntimeInformation  # pyright: ignore[reportMissingImports]

                logger.debug("System.Environment.Version: %s", Environment.Version)
                logger.debug("RuntimeInformation.FrameworkDescription: %s", RuntimeInformation.FrameworkDescription)

                logger.debug(
                    "Assemblies in current AppDomain:\n  - %s",
                    "\n  - ".join(assembly.FullName for assembly in AppDomain.CurrentDomain.GetAssemblies()),
                )

            except Exception as e:
                logger.warning("Error during diagnostics: %s", e)

        self._zosapi = importlib.import_module("ZOSAPI")
        logtrace(logger, "Successfully imported ZOSAPI module.")

        self._connection = self.zosapi.ZOSAPI_Connection()
        if self._connection is None:
            raise RuntimeError("Unable to initialize .NET connection to ZOSAPI")

    def create_standalone_application(self, timeout: ConvertableToRealScalarQuantityTy | None = None) -> Any:
        """Launch a new OpticStudio application instance.

        Parameters
        ----------
        timeout : :class:`pint.Quantity` | float | int | str | None
            The maximum time to wait for the application instance to launch. If ``None``, the default
            connection timeout is used.

            If a value is specified without units, it is assumed to be in seconds.

            Default: None

        Returns
        -------
        app : Any
            The newly created OpticStudio application instance.
        """
        if timeout is not None:
            qtimeout = min(to_quantity(timeout, "s"), to_quantity(1, "hr")).to("s")
            if qtimeout.m > 0:
                self.connection.ConnectionTimeoutSeconds = float(qtimeout.m)
                if qtimeout.m > 10:
                    logger.debug(f"Set new application instance connection timeout to {qtimeout:.3f~#P}.")
                else:
                    logger.warning(
                        f"Set new application instance connection timeout to {qtimeout:.3f~#P}, however this value "
                        "may be too low and cause connection failures. Consider increasing the timeout."
                    )
            else:
                logger.warning("Specified timeout %s is non-positive, ignoring.", qtimeout)
        else:
            qtimeout = to_quantity(float(self.connection.ConnectionTimeoutSeconds), "s").to("minute")
            if qtimeout.m > 0:
                logger.debug(f"Using default application instance connection timeout of {qtimeout:~#P}.")

        logger.info("Launching a new OpticStudio application instance.")
        dur, app = timed_op(lambda: self.connection.CreateNewApplication())
        if app is None:
            raise RuntimeError("Failed to create new OpticStudio application instance.")

        if dur >= qtimeout and LicenseType(int(app.LicenseStatus)) in (LicenseType.Unknown, LicenseType.Timeout):
            raise RuntimeError(
                f"Failed to connect to new OpticStudio application instance within the "
                f"specified timeout of {qtimeout:.3f~#P}."
            )

        logger.info(f"Successfully launched new OpticStudio application instance in {dur:.3f~#P}")
        return app

    def connect_as_extension(self, instance_id: int | None = None) -> Any:
        """Connect to a running OpticStudio instance.

        Parameters
        ----------
        instance_id : int | None
            The ID of the running OpticStudio instance to connect to. If ``None``, the default
            instance ID of 0 is used.

            Default: None

        Returns
        -------
        app : Any
            The connected OpticStudio application instance.
        """
        zemax_id = int(0 if instance_id is None else instance_id)
        logger.info("Connecting to running OpticStudio instance with ID %d", zemax_id)
        dur, app = timed_op(lambda: self.connection.ConnectAsExtension(zemax_id))
        if app is None:
            raise RuntimeError(f"Failed to connect to OpticStudio instance with ID {zemax_id}.")
        logger.info(f"Successfully connected to OpticStudio instance with ID {zemax_id} in {dur:.3f~#P}")
        return app
