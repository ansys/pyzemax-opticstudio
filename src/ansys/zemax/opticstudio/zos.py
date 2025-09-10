"""Wrappers around the OpticStudio instance."""

from datetime import date
import logging
import numbers
from pathlib import Path
from typing import Literal

from .analyses.ops import AnalysesInterface
from .enums.conn import LicenseType, ZOSConnectionType
from .opsys import NscSystem, SeqSystem
from .tools.ops import ToolsInterface
from .utilities.data import BaseFrozenData, derived_frozen_dataclass
from .utilities.misc import PrintableBase, timed_op
from .utilities.net import raise_if_disconnected
from .utilities.strings import indent, quoted
from .versioning import AZOSVersion

logger = logging.getLogger(__name__)


@derived_frozen_dataclass
class ZOSApplicationMetadata(BaseFrozenData):
    """Meta-data associated with an OpticStudio application instance."""

    zos_version: AZOSVersion
    zos_license: LicenseType
    is_subscription: bool
    expiration_date: date
    program_dir: Path
    data_dir: Path

    _name_formatter = {
        **BaseFrozenData._name_formatter,
        "zos_version": "Version",
        "zos_license": "License Status",
        "is_subscription": "Is Subscription License",
        "program_dir": "Program Directory",
        "data_dir": "Data Directory",
    }

    _value_formatter = {
        **BaseFrozenData._value_formatter,
        "zos_version": lambda v: str(v.info),
        "zos_license": lambda v: v.name.replace("Edition", " Edition"),
        "is_subscription": lambda v: v,
        "program_dir": quoted,
        "data_dir": quoted,
    }


class ZOS(PrintableBase):
    """The main point of interaction, this class represents the OpticStudio instance as a Python wrapper.

    Construction of this object occurs automatically when calling :func:`.launch_zos`. Manual
    instantiation of classes of this type should never be required nor desired.
    """

    def __init__(self, version: AZOSVersion | date, instance_id=None):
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
            msg = f"License '{self.license_type.name}' is not valid for ZOS-API use!"
            if _SESSION.connection_type == ZOSConnectionType.Interactive:
                msg += (
                    "\n\nHint: Remember to launch OpticStudio and put it in Interactive Mode "
                    "via Programming -> Interactive Extension, before calling link_zos."
                )
            raise RuntimeError(msg)

        App = self.TheApplication
        version_str = f"{App.ZOSMajorVersion}R{App.ZOSMinorVersion}.{App.ZOSSPVersion:0>2d}"
        if isinstance(version, date):
            version_str += f"ALPHA {version}"
        else:
            if version.is_prerelease:
                version_str += f"{version.pre_spec} {version.pre_build_date}"

        self.__meta = ZOSApplicationMetadata(
            zos_version=AZOSVersion(version_str),
            zos_license=self.license_type,
            is_subscription=self.is_subscription_license,
            expiration_date=date(App.ExpirationYear, App.ExpirationMonth, App.ExpirationDay),
            program_dir=App.ProgramDir,
            data_dir=App.ZemaxDataDir,
        )

        logger.info("%s", self)

        TheSystem = self.TheApplication.PrimarySystem
        if TheSystem is None:
            raise RuntimeError("Unable to acquire Primary System!")

        self._systems = {"Primary": _wrap_system(TheSystem, "Primary")}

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
        return (
            f"Ansys Zemax OpticStudio (connected in {self.connection_type.name} mode)\n"
            + indent(self.metadata)
        )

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
    def metadata(self) -> ZOSApplicationMetadata:
        """Meta-data associated with the running application."""
        return self.__meta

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
        return self._systems.get("Primary")

    @property
    def tools(self):
        """An interface to open and run tools on any existing optical system."""
        return ToolsInterface

    @property
    def version(self) -> AZOSVersion:
        """The version of the Ansys Zemax OpticStudio instance."""
        return self.metadata.zos_version

    @property
    @raise_if_disconnected
    def TheApplication(self):
        """A reference to the underlying application object.

        Type: ``ZOSAPI.IZOSAPI_Application``
        """
        return self.__TheApplication

    @property
    def TheSystem(self):
        """A reference to the underlying `IOpticalSystem` instance of the :attr:`.ZOS.primary_system`.

        Type: ``ZOSAPI.IOpticalSystem``
        """
        return self.primary_system.TheSystem

    @property
    def ZOSAPI(self):
        """A handle to the underlying `ZOSAPI` namespace / module.

        Type: ``ZOSAPI``
        """
        from . import _SESSION

        return _SESSION.ZOSAPI

    def _check_name(self, name: str):
        if not isinstance(name, str) or not name:
            raise ValueError("Name must not be a non-empty string.")
        if exist_sys := self._systems.get(name):
            raise ValueError(
                f"A system ({repr(exist_sys)}) with name '{name}' already exists. System "
                "names must be unique."
            )
        if name.casefold() == "primary":
            raise ValueError("Name must not be 'primary' (in any combination of cases).")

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
            if key.casefold() == "primary":
                return self.primary_system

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
        filename = Path(filename).expanduser().resolve().with_suffix(".zmx")
        if filename.is_dir():
            raise ValueError(f"The path '{filename}' is a directory, not a file!")
        if not filename.is_file():
            raise FileNotFoundError(f"The file '{filename}' could not be found.")

        if opsys is None:
            opsys = self.primary_system
        if not isinstance(opsys, (SeqSystem, NscSystem)):
            opsys = self.get_system(opsys)

        prev_mode = int(opsys.TheSystem.Mode)
        logger.info("Loading the lens file '%s' into system '%s'", filename, opsys.name)
        dur, success = timed_op(lambda: opsys.TheSystem.LoadFile(str(filename), False))
        if not success:
            raise RuntimeError(f"The file '{filename}' could not be loaded.")
        logger.info(f"Lens file loaded in {dur:.3f~#P}")

        if int(opsys.TheSystem.Mode) != prev_mode:
            opsys = _wrap_system(opsys.TheSystem, opsys.name)
            self._systems[opsys.name] = opsys
        else:
            opsys._refresh_all_containers()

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

    def load_new_system(self, filename: str | Path, name: str) -> SeqSystem | NscSystem:
        """Load a lens system (.zmx) file into a new optical system.

        Parameters
        ----------
        filename : str
            The name of the lens file (if in current working directory), or path to it. This
            path can include directories in either Windows or *nix form.

        name : str
            Name to assign to the optical system. This will allow you to retrieve
            the system from this class via :meth:`.ZOS.get_system`.

        Returns
        -------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem`
            The newly loaded optical system. You can also access this system using
            its name via :meth:`.ZOS.get_system`.
        """
        filename = Path(filename).expanduser().resolve().with_suffix(".zmx")
        if filename.is_dir():
            raise ValueError(f"The path '{filename}' is a directory, not a file!")
        if not filename.is_file():
            raise FileNotFoundError(f"The file '{filename}' could not be found.")

        self._check_name(name)

        logger.info("Loading the lens file '%s' into a new system.", filename)
        dur, TheSystem = timed_op(lambda: self.TheApplication.LoadNewSystem(str(filename)))
        if TheSystem is None:
            raise RuntimeError(f"The file '{filename}' could not be loaded into a new system.")

        opsys = _wrap_system(TheSystem, name)
        self._systems[opsys.name] = opsys

        logger.info(f"Lens file loaded into system with name '{opsys.name}' in {dur:.3f~#P}")
        return opsys

    def load_new_sample_system(self, filename: str | Path, name: str):
        """Load a lens system file from the Zemax/Samples directory into a new optical system.

        Parameters
        ----------
        filename : str
            The name (including relative path) to the sample file to load.

        name : str
            Name to assign to the optical system. This will allow you to retrieve
            the system from this class via :meth:`.ZOS.get_system`.

        Returns
        -------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem`
            The newly loaded optical system. You can also access this system using
            its name via :meth:`.ZOS.get_system`.
        """
        return self.load_new_system(Path(self.TheApplication.SamplesDir) / filename, name=name)

    def make_new_system(self, mode: Literal["seq", "nsc"], name: str) -> SeqSystem | NscSystem:
        """Construct a new empty optical system in the specified mode.

        .. hint::

            It is better to explicitly use :meth:`.ZOS.make_new_seq_system` if you want a new
            sequential system, or :meth:`.ZOS.make_new_nsc_system` if you want a new non-sequential
            system, as you will then get type hints and auto-completion on the exact system class
            rather than it being either or.

        Parameters
        ----------
        mode : Literal["seq", "nsc"]
            The system type mode.

        name : str
            Name to assign to the optical system. This will allow you to retrieve
            the system from this class via :meth:`.ZOS.get_system`.

        Returns
        -------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem`
            The newly constructed optical system.
        """
        self._check_name(name)
        TheApp = self.TheApplication
        ZAPI = self.ZOSAPI
        match mode.casefold():
            case "seq":
                opsys = SeqSystem(TheApp.CreateNewSystem(ZAPI.SystemType.Sequential), name)
            case "nsc":
                opsys = NscSystem(TheApp.CreateNewSystem(ZAPI.SystemType.NonSequential), name)
            case _:
                raise ValueError(f"Unexpected value for argument mode: {mode}")

        self._systems[opsys.name] = opsys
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
        return self.make_new_system("nsc", name)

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

    def reset_system(
        self,
        opsys: str | int | SeqSystem | NscSystem = None,
        mode: Literal["seq", "nsc"] | None = None,
    ) -> SeqSystem | NscSystem:
        """Reset the specified optical system to a default state in its current mode.

        Parameters
        ----------
        opsys : str | int | :class:`.SeqSystem` | :class:`.NscSystem`
            The optical system to reset. If not given then this will default to the primary
            system as given by :attr:`.ZOS.primary_system`.

            If a string or integer is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

            Default: None, such that :attr:`.ZOS.primary_system` will be used.

        mode : Literal["seq", "nsc"]
            The system type mode to reset to.

            Default: None, such that current mode of `opsys` is used.

        Returns
        -------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem`
            The reset optical system.
        """
        if opsys is None:
            opsys = self.primary_system
        if not isinstance(opsys, (SeqSystem, NscSystem)):
            opsys = self.get_system(opsys)

        prev_mode = int(opsys.TheSystem.Mode)
        logger.info("Resetting system '%s' to a default state.", opsys.name)
        opsys.TheSystem.New(False)

        if mode:
            match mode.casefold():
                case "seq":
                    opsys.TheSystem.MakeSequential()
                case "nsc":
                    opsys.TheSystem.MakeNonSequential()
                case _:
                    raise ValueError(f"Unexpected value for argument mode: {mode}")

        if int(opsys.TheSystem.Mode) != prev_mode:
            opsys = _wrap_system(opsys.TheSystem, opsys.name)
            self._systems[opsys.name] = opsys
        else:
            opsys._refresh_all_containers()
        logger.info(
            "System '%s' reset to a default state with file: '%s'", opsys.name, opsys.filepath
        )

        return opsys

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


def _wrap_system(TheSystem, name: str):
    from . import _SESSION

    if TheSystem.Mode == _SESSION.ZOSAPI.SystemType.Sequential:
        return SeqSystem(TheSystem, name)

    return NscSystem(TheSystem, name)
