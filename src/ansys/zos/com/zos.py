"""Wrappers around the OpticStudio instance."""

import logging
import os

from .analyses.ops import AnalysesInterface
from .opsys import NsqSystem, SeqSystem, _wrap_primary_system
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
        from .session import _ZOSConnectionType

        if _SESSION.connection_type == _ZOSConnectionType.Standalone:
            logger.info("Launching a new OpticStudio application instance.")
            dur, self.__TheApplication = timed_op(
                lambda: _SESSION.TheConnection.CreateNewApplication()
            )
            logger.info(
                f"Successfully launched new OpticStudio application instance in {dur:.3f~#P}"
            )
        elif _SESSION.connection_type == _ZOSConnectionType.Interactive:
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
            raise RuntimeError("License is not valid for ZOS-API use!")

        logger.info("%s", self)

        TheSystem = self.TheApplication.PrimarySystem
        if TheSystem is None:
            raise RuntimeError("Unable to acquire Primary System!")

        self.__opsys = _wrap_primary_system(TheSystem, is_zos_constructed=False)
        self._systems = {"primary": self.__opsys}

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
        from .launcher import close_zos

        close_zos()

    def __str__(self) -> str:
        """Make a string of meta-data associated with the running OpticStudio instance."""
        from . import _SESSION

        App = self.TheApplication
        return f"""Ansys Zemax OpticStudio (connected in {_SESSION.connection_type.name} mode)
    Version                 : {App.ZOSMajorVersion}R{App.ZOSMinorVersion}.0{App.ZOSSPVersion}
    License Status          : {str(App.LicenseStatus)}
    Is Subscription License : {App.IsSubscriptionLicense}
    Expiration Date         : {App.ExpirationYear}/{App.ExpirationMonth:0>2d}/{App.ExpirationDay:0>2d}
    Program Directory       : {App.ProgramDir}
    Data Directory          : {App.ZemaxDataDir}"""

    @property
    def analyses(self):
        """An interface to open and run analyses on any existing optical system."""
        return AnalysesInterface

    @property
    def primary_system(self) -> SeqSystem | NsqSystem:
        """The primary optical system.

        This will be a :class:`.SeqSystem` instance if the system mode is
        sequential, otherwise it will be a :class:`.NsqSystem` object.
        """
        opsys = self.__opsys
        if opsys is not None and not opsys.name:  # make sure the system has a name assigned to it
            opsys.name = "primary"
        return opsys

    @property
    def optical_systems(self) -> dict[str, SeqSystem | NsqSystem]:
        """A dict of each optical system name mapping to the :class:`.OpticalSystem` itself."""
        return self._systems.copy()

    @property
    def tools(self):
        """An interface to open and run tools on any existing optical system."""
        return ToolsInterface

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
        from . import _SESSION
        from .session import _ZOSConnectionType

        if _SESSION.connection_type == _ZOSConnectionType.Standalone:
            if self.TheApplication is not None:
                logger.info("Closing the OpticStudio application instance.")
                self.TheApplication.CloseApplication()
                logger.info("Successfully closed the OpticStudio application instance.")
            self.__TheApplication = None

        self.__opsys = None
        self._systems.clear()

    def get_system(self, name: str) -> SeqSystem | NsqSystem | None:
        """Get the optical system with the specified `name`."""
        return self._systems.get(name)

    def load(self, filename: str):
        """Load a lens system (.zmx) file into the primary optical system :attr:`.ZOS.primary_system`.

        Parameters
        ----------
        filename : str
            The name of the lens file (if in current working directory), or path to it. This
            path can include directories in either Windows or *nix form.

        Raises
        ------
        ex_f : FileNotFoundError
            If the specified file could not be found.

        ex_r : RuntimeError
            If the specified file could not be loaded.
        """
        if not filename.casefold().endswith((".zmx", ".zos")):
            filename += ".zmx"

        filename = os.path.normpath(os.path.abspath(filename))
        if not os.path.isfile(filename):
            raise FileNotFoundError(f"The file '{filename}' could not be found.")

        prev_name = self.primary_system.name
        prev_mode = int(self.primary_system.TheSystem.Mode)
        logger.info("Loading the lens file: %s", filename)
        dur, success = timed_op(lambda: self.primary_system.TheSystem.LoadFile(filename, False))
        if not success:
            raise RuntimeError(f"The file '{filename}' could not be loaded.")
        logger.info(f"Lens file loaded in {dur:.3f~#P}")

        if int(self.primary_system.TheSystem.Mode) != prev_mode:
            del self._systems[prev_name]
            self.__opsys = _wrap_primary_system(self.primary_system.TheSystem)
            self._systems[self.primary_system.name] = self.primary_system

    def load_sample(self, filename: str):
        """Load a lens system (.zmx) file from the Zemax/Samples directory (or any sub-directory of this).

        Parameters
        ----------
        filename : str
            The name (including relative path) to the sample file to load.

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

            import ansys.zos.core as pyzos

            zos = pyzos.launch_zos()
            zos.load_sample("Sequential/Objectives/Doublet.zmx")
        """
        filename = os.path.join(self.TheApplication.SamplesDir, filename)
        self.load(filename)

    def load_new_system(self, filename: str, name: str = None) -> SeqSystem | NsqSystem:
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
        opsys : :class:`.SeqSystem` | :class:`.NsqSystem`
            The newly loaded optical system. You can also access this system using
            its name via :meth:`.ZOS.get_system`.
        """
        from . import _SESSION

        if not filename.casefold().endswith((".zmx", ".zos")):
            filename += ".zmx"

        filename = os.path.normpath(os.path.abspath(filename))
        if not os.path.isfile(filename):
            raise FileNotFoundError(f"The file '{filename}' could not be found.")

        logger.info("Loading the lens file '%s' into a new system.", filename)
        dur, TheSystem = timed_op(lambda: self.TheApplication.LoadNewSystem(filename))
        if TheSystem is None:
            raise RuntimeError(f"The file '{filename}' could not be loaded into a new system.")

        if TheSystem.Mode == _SESSION.ZOSAPI.SystemType.Sequential:
            opsys = SeqSystem(TheSystem)
        else:
            opsys = NsqSystem(TheSystem)

        if name:
            opsys.name = name

        logger.info(f"Lens file loaded into system with name '{opsys.name}' in {dur:.3f~#P}")
        return self._systems.setdefault(opsys.name, self)

    def make_new_system(self, mode: str, name: str) -> SeqSystem | NsqSystem:
        """Construct a new empty optical system in the specified mode.

        Parameters
        ----------
        mode : str
            The system type mode, can be either "seq" (for sequential mode)
            or "nsq" / "nsc" (for non-sequential mode).

        name : str
            Name to assign to the optical system. This will allow you to retrieve
            the system from this class via :meth:`.ZOS.get_system`.

        Returns
        -------
        opsys : :class:`.SeqSystem` | :class:`.NsqSystem`
            The newly constructed optical system.
        """
        from . import _SESSION

        TheApp = self.TheApplication
        mode = mode.casefold()
        if mode in ("seq", "sequential"):
            opsys = SeqSystem(TheApp.CreateNewSystem(_SESSION.ZOSAPI.SystemType.Sequential))
        elif mode in ("nsq", "nsc", "non-sequential", "nonseq"):
            opsys = NsqSystem(TheApp.CreateNewSystem(_SESSION.ZOSAPI.SystemType.NonSequential))

        opsys.name = name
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

    def make_new_nsc_system(self, name: str) -> NsqSystem:
        """Construct a new empty optical system in non-sequential mode.

        Parameters
        ----------
        name : str
            Name to assign to the optical system. This will allow you to retrieve
            the system from this class via :meth:`.ZOS.get_system`.

        Returns
        -------
        opsys : :class:`.NsqSystem`
            The newly constructed non-sequential mode optical system.
        """
        return self.make_new_system("nsq", name)

    def save(self, filename: str = None):
        """Save the primary system.

        Parameters
        ----------
        filename : str, optional
            The name of the file (if in current working directory), or path to it, to save the system
            to. If not specified then the current :attr:`.ZOS.primary_system.filepath` will be used.
        """
        self.primary_system.save(filename)
