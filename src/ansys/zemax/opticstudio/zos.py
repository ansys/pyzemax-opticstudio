"""Wrappers around the OpticStudio instance."""

import logging
import numbers
from pathlib import Path
from typing import Literal
import warnings

from .analyses.ops import AnalysesInterface
from .enums.conn import LicenseType, ZOSConnectionType
from .opsys import NscSystem, SeqSystem
from .tools.ops import ToolsInterface
from .utilities.com import raise_if_disconnected
from .utilities.misc import timed_op

logger = logging.getLogger(__name__)


class ZOS:
    """The main point of interaction, this class represents the OpticStudio instance as a Python wrapper.

    Construction of this object occurs automatically when calling :func:`.launch_zos`. Manual
    instantiation of classes of this type should never be required nor desired.
    """

    def __init__(self, instance_id=None):
        """Construct the ZOS instance."""
        from . import _SESSION

        if _SESSION.connection_type == ZOSConnectionType.Standalone:
            logger.info("Launching a new OpticStudio application instance.")
            dur, self.__TheApplication = timed_op(
                lambda: _SESSION.TheConnection.CreateNewApplication()
            )
            logger.info(
                f"Successfully launched new OpticStudio application instance in {dur:.3f~#P}"
            )
        elif _SESSION.connection_type == ZOSConnectionType.Interactive:
            zemax_id = 0 if not instance_id else int(instance_id)
            if zemax_id:
                logger.info("Connecting to running OpticStudio application instance %d", zemax_id)
            else:
                logger.info("Connecting to first available OpticStudio application instance")
            self.__TheApplication = _SESSION.TheConnection.ConnectAsExtension(zemax_id)
            logger.info("Successfully established connection to OpticStudio instance.")
        else:  # shouldn't happen but check anyway
            raise RuntimeError(
                "Connection to API is not open! Make sure you create a connection with "
                "the recommended launch_zos and / or link_zos functions, rather than "
                "trying to instantiate a ZOS object manually."
            )

        if self.TheApplication is None:
            raise RuntimeError("Unable to acquire ZOS-API application!")

        if not self.TheApplication.IsValidLicenseForAPI:
            raise RuntimeError(f"License '{self.license_type.name}' is not valid for ZOS-API use!")

        logger.info("%s", self)

        TheSystem = self.TheApplication.PrimarySystem
        if TheSystem is None:
            raise RuntimeError("Unable to acquire Primary System!")

        self.__opsys = _wrap_system(TheSystem)
        self._systems: dict[str, SeqSystem | NscSystem] = {}

    def _initialize(self):
        """Carry out any necessary set-up required after initialization of the ZOS object."""
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            self.primary_system.name = "primary"
        self._systems.setdefault(self.primary_system.name, self.primary_system)

    def __del__(self):
        """Shuts down the ZOS application on deletion."""
        try:
            self._shutdown()
        except TypeError:  # already deleted, so things could already be None
            pass

    def __enter__(self):
        """Context-manager entry point, returns this instance."""
        return self

    def __exit__(self, *exc):
        """Context-manager exit point, closes connection to application."""
        self.close()

    def __str__(self) -> str:
        """Make a string of meta-data associated with the running OpticStudio instance."""
        App = self.TheApplication
        return f"""Ansys Zemax OpticStudio (connected in {self.connection_type.name} mode)
    Version                 : {self.version}
    License Status          : {self.license_type.name}
    Is Subscription License : {self.is_subscription_license}
    Expiration Date         : {App.ExpirationYear}/{App.ExpirationMonth:0>2d}/{App.ExpirationDay:0>2d}
    Program Directory       : '{App.ProgramDir}'
    Data Directory          : '{App.ZemaxDataDir}'"""

    @property
    def analyses(self):
        """An interface to open and run analyses on any existing optical system."""
        return AnalysesInterface

    @property
    def connection_type(self) -> ZOSConnectionType:
        """Mode of connection to the API and application."""
        from . import _SESSION

        return _SESSION.connection_type

    @property
    def is_subscription_license(self) -> bool:
        """Whether the license is of subscription type."""
        return bool(self.TheApplication.IsSubscriptionLicense)

    @property
    def license_type(self) -> LicenseType:
        """Type or status of the Ansys Zemax OpticStudio instance license."""
        return LicenseType(int(self.TheApplication.LicenseStatus))

    @property
    def num_systems(self) -> int:
        """The number of open optical systems."""
        return len(self._systems)

    @property
    def optical_systems(self) -> dict[str, SeqSystem | NscSystem]:
        """A dict of each optical system name mapping to the :class:`.OpticalSystem` itself."""
        return self._systems.copy()

    @property
    def primary_system(self) -> SeqSystem | NscSystem:
        """The primary optical system.

        This will be a :class:`.SeqSystem` instance if the system mode is
        sequential, otherwise it will be a :class:`.NscSystem` object.
        """
        return self.__opsys

    @property
    def tools(self):
        """An interface to open and run tools on any existing optical system."""
        return ToolsInterface

    @property
    def version(self) -> str:
        """The version of the Ansys Zemax OpticStudio instance."""
        App = self.TheApplication
        return f"{App.ZOSMajorVersion}R{App.ZOSMinorVersion}.{App.ZOSSPVersion:0>2d}"

    @property
    @raise_if_disconnected
    def TheApplication(self):
        """A reference to the underlying application object.

        Type: ``ZOSAPI.IZOSAPI_Application``
        """
        return self.__TheApplication

    @property
    def ZOSAPI(self):
        """A handle to the underlying `ZOSAPI` namespace / module.

        Type: ``ZOSAPI``
        """
        from . import _SESSION

        return _SESSION.ZOSAPI

    def _shutdown(self):
        try:
            conn_type = self.connection_type
        except ImportError:
            conn_type = ZOSConnectionType.NotConnected

        if conn_type == ZOSConnectionType.Standalone:
            if self.TheApplication is not None:
                logger.info("Closing the OpticStudio application instance.")
                self.TheApplication.CloseApplication()
                logger.info("Successfully closed the OpticStudio application instance.")
            self.__TheApplication = None

        self.__opsys = None
        self._systems.clear()

    def close(self):
        """Close the current connection to this Ansys Zemax OpticStudio application.

        Calling this method is identical to calling :func:`.close_zos`.
        """
        from .launcher import close_zos

        close_zos()

    def get_system(self, key: str | int) -> SeqSystem | NscSystem:
        """Get the optical system by name or index.

        Parameters
        ----------
        key : str | int
            The :attr:`.OpticalSystem.name` of the system, or an index which corresponds
            to the order in which the system was opened (e.g., 1 if it was the first new
            system opened, after the primary system).

            Note that `key = 0` will always return the :attr:`.ZOS.primary_system`.

        Returns
        -------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem`
            The retrieved optical system.

        Raises
        ------
        ex_t : TypeError
            If `key` is not of integral or string type.

        ex_k : KeyError
            If `key` is a string and no open system with corresponding name exists.

        ex_v : ValueError
            If `key` is not in range [0, :attr:`.ZOS.num_systems`).
        """
        if isinstance(key, str):
            return self._systems[key]

        if not isinstance(key, numbers.Integral):
            raise TypeError(f"Unexpected key type: {type(key)}")

        if key < 0 or key >= self.num_systems:
            raise ValueError(f"Index {key} is not in systems range [0, {self.num_systems})")

        return list(self._systems.values())[key]

    def load(
        self, filename: str | Path, opsys: str | int | SeqSystem | NscSystem = None
    ) -> SeqSystem | NscSystem:
        """Load a lens system file into `opsys` (defaults as :attr:`.ZOS.primary_system`).

        Parameters
        ----------
        filename : str | Path
            The name of the lens file (if in current working directory), or path to it. This
            path can include directories in either Windows or *nix form.

        opsys : str | int | :class:`.SeqSystem` | :class:`.NscSystem`
            The optical system to load into. If not given then this will default to the primary
            system as given by :attr:`.ZOS.primary_system`.

            If a string or integer is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

            Default: None, such that :attr:`.ZOS.primary_system` will be used.

        Raises
        ------
        ex_f : FileNotFoundError
            If the specified file could not be found.

        ex_r : RuntimeError
            If the specified file could not be loaded.
        """
        filename = Path(filename).with_suffix(".zmx").resolve()
        if not filename.is_file():
            raise FileNotFoundError(f"The file '{filename}' could not be found.")

        is_primary = opsys is None
        if opsys is None:
            opsys = self.primary_system
        if not isinstance(opsys, (SeqSystem, NscSystem)):
            opsys = self.get_system(opsys)

        prev_name = opsys.name
        prev_mode = int(opsys.TheSystem.Mode)
        logger.info("Loading the lens file '%s' into system '%s'", filename, prev_name)
        dur, success = timed_op(lambda: opsys.TheSystem.LoadFile(str(filename), False))
        if not success:
            raise RuntimeError(f"The file '{filename}' could not be loaded.")
        logger.info(f"Lens file loaded in {dur:.3f~#P}")

        default_name = "primary" if is_primary else prev_name
        if int(opsys.TheSystem.Mode) != prev_mode:
            opsys = _wrap_system(opsys.TheSystem)
            if is_primary:
                self.__opsys = opsys

            # Preserve the original ordering of the systems dict, just updating the
            # old key name to the new name and updated primary system wrapper. This
            # is vital for ensuring that each system maintains an up-to-date index.
            refreshed_systems: dict[str, SeqSystem | NscSystem] = {}
            for name, system in self._systems.items():
                if name == prev_name:
                    refreshed_systems[opsys.name or default_name] = opsys
                else:
                    refreshed_systems[name] = system
            self._systems = refreshed_systems
        else:
            opsys._refresh_all_containers()

        if not opsys.name:
            opsys.name = default_name

        return opsys

    def load_sample(
        self, filename: str, opsys: str | int | SeqSystem | NscSystem = None
    ) -> SeqSystem | NscSystem:
        """Load a lens system file from the Zemax/Samples directory into `opsys`.

        Parameters
        ----------
        filename : str
            The name (including relative path) to the sample file to load.

        opsys : str | int | :class:`.SeqSystem` | :class:`.NscSystem`
            The optical system to load into. If not given then this will default to the primary
            system as given by :attr:`.ZOS.primary_system`.

            If a string or integer is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

            Default: None, such that :attr:`.ZOS.primary_system` will be used.

        Raises
        ------
        ex_f : FileNotFoundError
            If the specified file could not be found.

        ex_r : RuntimeError
            If the specified file could not be loaded.

        Examples
        --------
        To load the file "<ZemaxData>/Samples/Sequential/Objectives/Doublet.zmx", one can simply do:

        .. code:: python

            import ansys.zemax.opticstudio as zmx

            zos = zmx.launch_zos()
            zos.load_sample("Sequential/Objectives/Doublet.zmx")
        """
        return self.load(Path(self.TheApplication.SamplesDir) / filename, opsys=opsys)

    def load_new_system(self, filename: str | Path, name: str = None) -> SeqSystem | NscSystem:
        """Load a lens system (.zmx) file into a new optical system.

        Parameters
        ----------
        filename : str
            The name of the lens file (if in current working directory), or path to it. This
            path can include directories in either Windows or *nix form.

        name : str
            Name to assign to the optical system. This will allow you to retrieve
            the system from this class via :meth:`.ZOS.get_system`.

            Default: None, such that the underlying name of the loaded system is used.

        Returns
        -------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem`
            The newly loaded optical system. You can also access this system using
            its name via :meth:`.ZOS.get_system`.
        """
        filename = Path(filename).with_suffix(".zmx").resolve()
        if not filename.is_file():
            raise FileNotFoundError(f"The file '{filename}' could not be found.")

        logger.info("Loading the lens file '%s' into a new system.", filename)
        dur, TheSystem = timed_op(lambda: self.TheApplication.LoadNewSystem(str(filename)))
        if TheSystem is None:
            raise RuntimeError(f"The file '{filename}' could not be loaded into a new system.")

        if TheSystem.Mode == self.ZOSAPI.SystemType.Sequential:
            opsys = SeqSystem(TheSystem)
        else:
            opsys = NscSystem(TheSystem)

        if name:
            opsys.name = name

        if not opsys.name:
            logger.error(
                "The loaded system has no name, and a name was not passed to load_new_system. All "
                "systems must have a non-empty string name, so the new system has been closed. Please "
                "re-call load_new_system with a name argument specified."
            )
            self.TheApplication.CloseSystemAt(len(self._systems), False)
        else:
            logger.info(f"Lens file loaded into system with name '{opsys.name}' in {dur:.3f~#P}")
            return self._systems.setdefault(opsys.name, self)

    def load_new_sample_system(self, filename: str | Path, name: str = None):
        """Load a lens system file from the Zemax/Samples directory into a new optical system.

        Parameters
        ----------
        filename : str
            The name (including relative path) to the sample file to load.

        name : str
            Name to assign to the optical system. This will allow you to retrieve
            the system from this class via :meth:`.ZOS.get_system`.

            Default: None, such that the underlying name of the loaded system is used.

        Returns
        -------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem`
            The newly loaded optical system. You can also access this system using
            its name via :meth:`.ZOS.get_system`.
        """
        return self.load_new_system(Path(self.TheApplication.SamplesDir) / filename, name=name)

    def make_new_system(
        self, mode: Literal["seq", "sequential", "nsc", "nsq", "nonseq"], name: str
    ) -> SeqSystem | NscSystem:
        """Construct a new empty optical system in the specified mode.

        .. hint::

            It is better to explicitly use :meth:`.ZOS.make_new_seq_system` if you want a new sequential system,
            or :meth:`.ZOS.make_new_nsc_system` if you want a new non-sequential system, as you will then get
            type hints and auto-completion on the exact system class rather than it being either or.

        Parameters
        ----------
        mode : Literal["seq", "sequential", "nsc", "nsq", "nonseq"]
            The system type mode.

        name : str
            Name to assign to the optical system. This will allow you to retrieve
            the system from this class via :meth:`.ZOS.get_system`.

        Returns
        -------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem`
            The newly constructed optical system.
        """
        TheApp = self.TheApplication
        mode = mode.casefold()
        if mode in ("seq", "sequential"):
            opsys = SeqSystem(TheApp.CreateNewSystem(self.ZOSAPI.SystemType.Sequential))
        elif mode in ("nsq", "nsc", "nonseq"):
            opsys = NscSystem(TheApp.CreateNewSystem(self.ZOSAPI.SystemType.NonSequential))

        try:
            opsys.name = name
        except ValueError:
            TheApp.CloseSystemAt(len(self._systems), False)
            raise

        return opsys

    def make_new_seq_system(self, name: str) -> SeqSystem:
        """Construct a new empty optical system in sequential mode.

        Parameters
        ----------
        name : str
            Name to assign to the optical system. This will allow you to retrieve
            the system from this class via :meth:`.ZOS.get_system`.

        Returns
        -------
        opsys : :class:`.SeqSystem`
            The newly constructed sequential mode optical system.
        """
        return self.make_new_system("seq", name)

    def make_new_nsc_system(self, name: str) -> NscSystem:
        """Construct a new empty optical system in non-sequential mode.

        Parameters
        ----------
        name : str
            Name to assign to the optical system. This will allow you to retrieve
            the system from this class via :meth:`.ZOS.get_system`.

        Returns
        -------
        opsys : :class:`.NscSystem`
            The newly constructed non-sequential mode optical system.
        """
        return self.make_new_system("nsq", name)

    def remove_system(self, key: str | int):
        """Remove an optical system by name or index.

        This is exactly equivalent to:

        .. code:: python

            zos.get_system(key).close()

        .. warning::

            Attempting to close the :attr:`.ZOS.primary_system` will result in
            a ``RuntimeError`` being raised, with no further effects.

        Parameters
        ----------
        key : str | int
            The :attr:`.OpticalSystem.name` of the system, or an index which corresponds
            to the order in which the system was opened (e.g., 1 if it was the first new
            system opened, after the primary system).
        """
        self.get_system(key).close()

    def save(self, filename: str | Path = None, opsys: str | int | SeqSystem | NscSystem = None):
        """Save the specified optical system (defaults as :attr:`.ZOS.primary_system`).

        Parameters
        ----------
        filename : str
            The name of the file (if in current working directory), or path to it, to save
            the system to.

            Default: None, such that current filename of `opsys` will be used.

        opsys : str | int | :class:`.SeqSystem` | :class:`.NscSystem`
            The optical system to save. If not given then this will default to the primary
            system as given by :attr:`.ZOS.primary_system`.

            If a string or integer is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

            Default: None, such that :attr:`.ZOS.primary_system` will be used.
        """
        if opsys is None:
            opsys = self.primary_system
        if not isinstance(opsys, (SeqSystem, NscSystem)):
            opsys = self.get_system(opsys)

        opsys.save(filename)


def _wrap_system(TheSystem):
    from . import _SESSION

    if TheSystem.Mode == _SESSION.ZOSAPI.SystemType.Sequential:
        return SeqSystem(TheSystem)

    return NscSystem(TheSystem)
