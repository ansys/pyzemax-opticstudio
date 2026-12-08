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

"""Wrappers around the OpticStudio instance."""

from collections import defaultdict
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date
from difflib import SequenceMatcher
from io import StringIO
import logging
import numbers
from pathlib import Path
from typing import Any, Literal, cast, overload

from rich.console import Console

from .analyses import Analysis
from .analyses.ops import AnalysesInterface
from .enums.conn import LicenseType, ZOSConnectionType
from .env import _DETAIL_LOG_LEVEL, are_nyi_warnings_enabled, logdetail
from .opsys import NscSystem, SeqSystem
from .task import Task
from .tools import Tool
from .tools.ops import ToolsInterface
from .utilities.data import BaseFrozenData
from .utilities.help_files import get_pyzemax_doc_link
from .utilities.misc import PrintableBase, timed_op
from .utilities.net import get_zosapi_symbol, raise_if_disconnected, suppress_remoting_exception
from .utilities.reqs import requires_zos_version
from .utilities.strings import indent, quoted
from .versioning import AZOSVersion

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ZOSApplicationMetadata(BaseFrozenData):
    """Meta-data associated with an OpticStudio application instance."""

    zos_version: AZOSVersion
    """The version of the OpticStudio application."""
    zos_license: LicenseType
    """The license type of the OpticStudio application."""
    instance_id: int
    """The instance ID of the OpticStudio application."""
    is_subscription: bool
    """Indicates whether the OpticStudio application is using a subscription license."""
    expiration_date: date
    """The expiration date of the OpticStudio application's license."""
    program_dir: Path
    """The program directory of the OpticStudio application."""
    data_dir: Path
    """The data directory of the OpticStudio application."""

    _name_formatter = {
        **BaseFrozenData._name_formatter,
        "zos_version": "Version",
        "zos_license": "License Status",
        "instance_id": "Instance ID",
        "is_subscription": "Is Subscription License",
        "program_dir": "Program Directory",
        "data_dir": "Data Directory",
    }

    _value_formatter = {
        **BaseFrozenData._value_formatter,
        "zos_version": lambda v: str(v.info),
        "zos_license": lambda v: v.name.replace("Edition", " Edition"),
        "instance_id": lambda v: f"{v:0>4d}",
        "is_subscription": lambda v: v,
        "program_dir": quoted,
        "data_dir": quoted,
    }


class ZOS(PrintableBase):
    """The main point of interaction, this class represents the OpticStudio instance as a Python wrapper.

    Construction of this object occurs automatically when calling :func:`.launch_zos`. Manual
    instantiation of classes of this type should never be required nor desired.
    """

    def __init__(self, TheApplication: Any, version: AZOSVersion):
        """Initialize the ZOS instance."""
        self.__TheApplication: Any = TheApplication
        App = self.TheApplication
        version_str = f"{App.ZOSMajorVersion}R{App.ZOSMinorVersion}.{App.ZOSSPVersion:0>2d}"
        if version.is_prerelease:
            version_str += f"{version.pre_spec} {version.pre_build_date}"

        self.__meta = ZOSApplicationMetadata(
            zos_version=AZOSVersion(version_str),
            zos_license=self.license_type,
            instance_id=int(App.OpticStudioInstance) - 1,
            is_subscription=self.is_subscription_license,
            expiration_date=date(App.ExpirationYear, App.ExpirationMonth, App.ExpirationDay),
            program_dir=Path(App.ProgramDir),
            data_dir=Path(App.ZemaxDataDir),
        )

        logger.info("%s", self)

        TheSystem = self.TheApplication.PrimarySystem
        if TheSystem is None:
            raise RuntimeError("Unable to acquire Primary System!")

        self._systems = {"Primary": _wrap_system(TheSystem, "Primary")}
        self._open_tasks: defaultdict[str, list[Task]] = defaultdict(list)
        self.__tasks_garbage_collector: list[Task] = []

        self.__mode_before_unlock: int | None = None

    def _post_init(self):
        """Post-initialization method to perform any necessary setup after the main constructor."""
        if self.connection_type == ZOSConnectionType.Interactive:
            # We may be connecting to a non-empty file with analyses already open,
            # so need to load those analyses into our tracking framework here
            opsys = self.primary_system
            for i in range(opsys.TheSystem.Analyses.NumberOfAnalyses):
                if TheAnalysis := opsys.TheSystem.Analyses.Get_AnalysisAtIndex(i + 1):
                    an = Analysis._from_existing(TheAnalysis, opsys)
                    logger.debug("Loaded existing analysis %s into system '%s'", an.name, opsys.name)

    @suppress_remoting_exception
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
        return f"Ansys Zemax OpticStudio (connected in {self.connection_type.name} mode)\n" + indent(self.metadata)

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
    def data_dir(self) -> Path:
        """The path to the Zemax Data directory of the OpticStudio installation."""
        return self.metadata.data_dir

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

        This is a :class:`.SeqSystem` instance if the system mode is
        sequential, otherwise it is a :class:`.NscSystem` object.
        """
        return self._systems.get("Primary")  # pyright: ignore[reportReturnType]

    @property
    def samples_dir(self) -> Path:
        """The path to the Samples directory of the OpticStudio installation."""
        return Path(self.TheApplication.SamplesDir)

    @property
    def objects_dir(self) -> Path:
        """The path to the Objects directory of the OpticStudio installation."""
        return Path(self.TheApplication.ObjectsDir)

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
        """A reference to the underlying ``IOpticalSystem`` instance of the :attr:`.ZOS.primary_system`.

        Type: ``ZOSAPI.IOpticalSystem``
        """
        return self.primary_system.TheSystem

    @property
    def ZOSAPI(self):
        """A handle to the underlying ``ZOSAPI`` namespace / module.

        Type: ``ZOSAPI``
        """
        from . import _SESSION

        return _SESSION.ZOSAPI

    def _check_name(self, name: str):
        if not isinstance(name, str) or not name:
            raise ValueError("Name must not be a non-empty string.")
        if exist_sys := self._systems.get(name):
            raise ValueError(
                f"A system ({repr(exist_sys)}) with name '{name}' already exists. System " "names must be unique."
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
        elif conn_type == ZOSConnectionType.Interactive:
            if self.TheApplication is not None:
                logger.info("Closing the interactive OpticStudio application link.")
                self.TheApplication.CloseApplication()
                logger.info("Successfully closed the interactive OpticStudio application link.")

        self.__TheApplication = None
        self._systems.clear()
        self._open_tasks.clear()

    def close(self):
        """Close the current connection to this Ansys Zemax OpticStudio application.

        Calling this method is identical to calling :func:`.close_zos`.
        """
        from .launcher import close_zos

        close_zos()

    def close_all_analyses(self) -> int:
        """Close all open analyses for all optical systems.

        Returns
        -------
        num_closed : int
            The number of analyses which were successfully closed.
        """
        num_closed = 0
        for analyses in self.get_open_analyses().values():
            for an in analyses:
                an.close()
                num_closed += 1

        logger.info("Closed %d open analyses across all optical systems.", num_closed)
        return num_closed

    def find_sample(self, pattern: str) -> Path:
        """Return the closest matching sample file.

        Parameters
        ----------
        pattern : str
            A case-insensitive glob pattern, as accepted by :meth:`.ZOS.find_samples`.

        Returns
        -------
        sample : pathlib.Path
            The first path yielded by :meth:`.ZOS.find_samples`.

        Raises
        ------
        ex_f : FileNotFoundError
            If no sample file matches the pattern.
        """
        try:
            return next(self.find_samples(pattern))
        except StopIteration:
            raise FileNotFoundError(
                f"No sample files matching pattern '{pattern}' found in '{self.samples_dir}'."
            ) from None

    def find_samples(self, pattern: str) -> Iterator[Path]:
        """Find sample files recursively, ordered from closest to least similar.

        Parameters
        ----------
        pattern : str
            A case-insensitive glob pattern relative to :attr:`.ZOS.samples_dir`,
            such as ``"*gauss*.zmx"``. Directory components are supported.
            If the pattern does not end in ``".zmx"`` (ignoring case), ``"*.zmx"``
            is appended, reusing any trailing wildcard.

        Yields
        ------
        sample : pathlib.Path
            Paths to matching files, excluding directories.

        Notes
        -----
        Matches are ranked by descending :class:`difflib.SequenceMatcher` similarity
        between the case-folded filename and the filename component of the normalized
        pattern, including its wildcard characters. Ties are ordered by case-folded path.
        """
        if not pattern.casefold().endswith(".zmx"):
            pattern = pattern.rstrip("*") + "*.zmx"
        filename_pattern = Path(pattern).name.casefold()
        matches = (path for path in self.samples_dir.rglob(pattern, case_sensitive=False) if path.is_file())
        yield from sorted(
            matches,
            key=lambda path: (
                -SequenceMatcher(None, filename_pattern, path.name.casefold()).ratio(),
                str(path).casefold(),
            ),
        )

    def get_open_analyses(self) -> defaultdict[str, list[Analysis]]:
        """Get all open analyses for each optical system.

        Returns
        -------
        open_analyses : defaultdict[str, list[:class:`.Analysis`]]
            A dictionary mapping optical system names to a list of all open analysis
            instances for that system.
        """
        open_analyses: defaultdict[str, list[Analysis]] = defaultdict(list)
        for opsys_name, tasks in self._open_tasks.items():
            for task in tasks:
                if isinstance(task, Analysis) and task.is_open:
                    open_analyses[opsys_name].append(task)

        return open_analyses

    def get_open_tools(self) -> defaultdict[str, list[Tool]]:
        """Get all open tools for each optical system.

        Returns
        -------
        open_tools : defaultdict[str, list[:class:`.Tool`]]
            A dictionary mapping optical system names to a list of all open tool
            instances for that system.
        """
        open_tools: defaultdict[str, list[Tool]] = defaultdict(list)
        for opsys_name, task_refs in self._open_tasks.items():
            for task in task_refs:
                if task and isinstance(task, Tool) and task.is_open:
                    open_tools[opsys_name].append(task)

        return open_tools

    def get_system(self, key: str | int) -> SeqSystem | NscSystem:
        """Get the optical system by name or index.

        Parameters
        ----------
        key : str | int
            The :attr:`.OpticalSystem.name` of the system, or an index which corresponds
            to the order in which the system was opened (e.g., 1 if it was the first new
            system opened, after the primary system).

            Note that `key = 0` always returns the :attr:`.ZOS.primary_system`.

        Returns
        -------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem`
            The retrieved optical system.

        Raises
        ------
        ex_t : TypeError
            If ``key`` is not of integral or string type.

        ex_k : KeyError
            If ``key`` is a string and no open system with corresponding name exists.

        ex_v : ValueError
            If ``key`` is not in range [0, :attr:`.ZOS.num_systems`).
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
        self,
        filename: str | Path,
        opsys: str | int | SeqSystem | NscSystem | None = None,
        no_analyses: bool = False,
    ) -> SeqSystem | NscSystem:
        """Load a lens system file into ``opsys`` (defaults as :attr:`.ZOS.primary_system`).

        Parameters
        ----------
        filename : str | pathlib.Path
            The name of the lens file (if in current working directory), or path to it. This
            path can include directories in either Windows or *nix form.

        opsys : str | int | :class:`.SeqSystem` | :class:`.NscSystem`
            The optical system to load into. If a string or integer is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name or index.

            Default: None, such that :attr:`.ZOS.primary_system` is used.

        no_analyses : bool
            If True, any analyses present in the loaded file are closed immediately after loading.

            Default: False.

        Returns
        -------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem`
            The loaded optical system, which is the same object as the parameter ``opsys``.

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

        logger.debug(
            "Number of open analyses on system '%s' before load: %d",
            opsys.name,
            opsys.analyses.count_open,
        )

        prev_mode = int(opsys.TheSystem.Mode)
        logger.info("Loading the lens file '%s' into system '%s'", filename, opsys.name)
        opsys_ = opsys  # to capture in lambda (for improved type checking support)
        dur, success = timed_op(lambda: opsys_.TheSystem.LoadFile(str(filename), False))
        if not success:
            raise RuntimeError(f"The file '{filename}' could not be loaded.")
        logger.info(f"Lens file loaded in {dur:.3f~#P}")
        if proj_dir := opsys.project_directory:
            logger.info("Project directory for loaded system: %s", quoted(proj_dir))

        prev_nyi_state = are_nyi_warnings_enabled()
        are_nyi_warnings_enabled(False)
        if int(opsys.TheSystem.Mode) != prev_mode:
            opsys._switch_cls_type()
        opsys._refresh_all_containers()
        self.__tasks_garbage_collector.extend(self._open_tasks[opsys.name])
        self._open_tasks[opsys.name].clear()

        if no_analyses:
            while opsys.TheSystem.Analyses.NumberOfAnalyses > 0:
                opsys.TheSystem.Analyses.CloseAnalysis(1)
        else:
            for i in range(opsys.TheSystem.Analyses.NumberOfAnalyses):
                if TheAnalysis := opsys.TheSystem.Analyses.Get_AnalysisAtIndex(i + 1):
                    an = Analysis._from_existing(TheAnalysis, opsys)
                    logger.debug("Loaded existing analysis %s into system '%s'", an.name, opsys.name)
            logger.debug(
                "Number of open analyses on system '%s' after load: %d",
                opsys.name,
                opsys.analyses.count_open,
            )

        if proxy_warn := _make_proxy_comps_warning(opsys):
            logger.warning(proxy_warn)

        if logger.isEnabledFor(_DETAIL_LOG_LEVEL):
            try:
                tables = opsys.tabulate(show=False, strip_zero_columns=True, leading=0)
                console = Console(file=StringIO(), record=True)
                console.print(*tables.values())
                rendered = console.export_text()
                logdetail(logger, "%s", rendered, extra={"renderable": True})
            except Exception as ex:
                logger.warning("Failed to tabulate system '%s': %s", opsys.name, ex)

        opsys._auto_check_status("FullSystemChanges")
        are_nyi_warnings_enabled(prev_nyi_state)
        return opsys

    def load_sample(
        self,
        filename: str | Path,
        opsys: str | int | SeqSystem | NscSystem | None = None,
        **kwargs,
    ) -> SeqSystem | NscSystem:
        """Load a lens system file from the Zemax/Samples directory into ``opsys``.

        Parameters
        ----------
        filename : str | pathlib.Path
            The name (including relative path) to the sample file to load.

        opsys : str | int | :class:`.SeqSystem` | :class:`.NscSystem`
            The optical system to load into. If a string or integer is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name or index.

            Default: None, such that :attr:`.ZOS.primary_system` is used.

        kwargs : Keyword Arguments
            Additional keyword arguments to pass to :meth:`.ZOS.load`.

        Returns
        -------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem`
            The loaded optical system, which is the same object as the parameter ``opsys``.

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
        return self.load(self.samples_dir / filename, opsys=opsys, **kwargs)

    def load_seq_sample(
        self,
        filename: str | Path,
        opsys: str | int | SeqSystem | None = None,
        **kwargs,
    ) -> SeqSystem:
        """Load a sequential lens system file from the Zemax/Samples directory into ``opsys``.

        Parameters
        ----------
        filename : str | pathlib.Path
            The name (including relative path) to the sample file to load.

        opsys : str | int | :class:`.SeqSystem`
            The optical system to load into. If a string or integer is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name or index.

            Default: None, such that :attr:`.ZOS.primary_system` is used.

        kwargs : Keyword Arguments
            Additional keyword arguments to pass to :meth:`.ZOS.load`.

        Returns
        -------
        opsys : :class:`.SeqSystem`
            The loaded optical system, which is the same object as the parameter ``opsys``.

        Raises
        ------
        ex_f : FileNotFoundError
            If the specified file could not be found.

        ex_r : RuntimeError
            If the specified file could not be loaded.
        """
        opsys_ = self.load(self.samples_dir / filename, opsys=opsys, **kwargs)
        if not isinstance(opsys_, SeqSystem):
            logger.warning(
                "The loaded sample file '%s' is not in sequential mode as expected, this may cause "
                "issues with type inference and auto-completion if you are using any such engines.",
                filename,
            )
        return cast(SeqSystem, opsys_)

    def load_nsc_sample(
        self,
        filename: str | Path,
        opsys: str | int | NscSystem | None = None,
        **kwargs,
    ) -> NscSystem:
        """Load a non-sequential lens system file from the Zemax/Samples directory into ``opsys``.

        Parameters
        ----------
        filename : str | pathlib.Path
            The name (including relative path) to the sample file to load.

        opsys : str | int | :class:`.NscSystem`
            The optical system to load into. If a string or integer is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name or index.

            Default: None, such that :attr:`.ZOS.primary_system` is used.

        kwargs : Keyword Arguments
            Additional keyword arguments to pass to :meth:`.ZOS.load`.

        Returns
        -------
        opsys : :class:`.NscSystem`
            The loaded optical system, which is the same object as the parameter ``opsys``.

        Raises
        ------
        ex_f : FileNotFoundError
            If the specified file could not be found.

        ex_r : RuntimeError
            If the specified file could not be loaded.
        """
        opsys_ = self.load(self.samples_dir / filename, opsys=opsys, **kwargs)
        if not isinstance(opsys_, NscSystem):
            logger.warning(
                "The loaded sample file '%s' is not in non-sequential mode as expected, this may cause "
                "issues with type inference and auto-completion if you are using any such engines.",
                filename,
            )
        return cast(NscSystem, opsys_)

    def load_new_system(
        self,
        filename: str | Path,
        name: str,
        no_analyses: bool = False,
    ) -> SeqSystem | NscSystem:
        """Load a lens system (.zmx) file into a new optical system.

        Parameters
        ----------
        filename : str | pathlib.Path
            The name of the lens file (if in current working directory), or path to it. This
            path can include directories in either Windows or *nix form.

        name : str
            Name to assign to the optical system. This allows you to retrieve
            the system from this class via :meth:`.ZOS.get_system`.

        no_analyses : bool
            If True, any analyses present in the loaded file are closed immediately after loading.

            Default: False.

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

        prev_nyi_state = are_nyi_warnings_enabled()
        are_nyi_warnings_enabled(False)
        opsys = _wrap_system(TheSystem, name)
        self._systems[opsys.name] = opsys

        if no_analyses:
            while opsys.TheSystem.Analyses.NumberOfAnalyses > 0:
                opsys.TheSystem.Analyses.CloseAnalysis(1)
        else:
            for i in range(opsys.TheSystem.Analyses.NumberOfAnalyses):
                if TheAnalysis := opsys.TheSystem.Analyses.Get_AnalysisAtIndex(i + 1):
                    an = Analysis._from_existing(TheAnalysis, opsys)
                    logger.debug("Loaded existing analysis %s into system '%s'", an.name, opsys.name)

        logger.info(f"Lens file loaded into system with name '{opsys.name}' in {dur:.3f~#P}")
        if proxy_warn := _make_proxy_comps_warning(opsys):
            logger.warning(proxy_warn)

        if logger.isEnabledFor(_DETAIL_LOG_LEVEL):
            try:
                tables = opsys.tabulate(show=False, strip_zero_columns=True, leading=0)
                console = Console(file=StringIO(), record=True)
                console.print(*tables.values())
                rendered = console.export_text()
                logdetail(logger, "%s", rendered, extra={"renderable": True})
            except Exception as ex:
                logger.warning("Failed to tabulate system '%s': %s", opsys.name, ex)

        are_nyi_warnings_enabled(prev_nyi_state)
        return opsys

    def load_new_sample_system(self, filename: str | Path, name: str, **kwargs) -> SeqSystem | NscSystem:
        """Load a lens system file from the Zemax/Samples directory into a new optical system.

        Parameters
        ----------
        filename : str | pathlib.Path
            The name (including relative path) to the sample file to load.

        name : str
            Name to assign to the optical system. This allows you to retrieve
            the system from this class via :meth:`.ZOS.get_system`.

        kwargs : Keyword Arguments
            Additional keyword arguments to pass to :meth:`.ZOS.load_new_system`.

        Returns
        -------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem`
            The newly loaded optical system. You can also access this system using
            its name via :meth:`.ZOS.get_system`.
        """
        return self.load_new_system(self.samples_dir / filename, name=name, **kwargs)

    # fmt: off
    @overload
    def make_new_system(self, mode: Literal["seq"], name: str) -> SeqSystem: ...
    @overload
    def make_new_system(self, mode: Literal["nsc"], name: str) -> NscSystem: ...
    # fmt: on

    def make_new_system(self, mode: Literal["seq", "nsc"], name: str) -> SeqSystem | NscSystem:
        """Construct a new empty optical system in the specified mode.

        Parameters
        ----------
        mode : {"seq", "nsc"}
            The system type mode.

        name : str
            Name to assign to the optical system. This allows you to retrieve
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
                logger.info("Created new sequential system with name '%s'", opsys.name)
            case "nsc":
                opsys = NscSystem(TheApp.CreateNewSystem(ZAPI.SystemType.NonSequential), name)
                logger.info("Created new non-sequential system with name '%s'", opsys.name)
            case _:
                raise ValueError(f"Unexpected value for argument mode: {mode}")

        self._systems[opsys.name] = opsys
        return opsys

    def remove_system(self, key: str | int):
        """Remove an optical system by name or index.

        This is exactly equivalent to:

        .. code:: python

            zos.get_system(key).close()

        .. warning::

            Attempting to close the :attr:`.ZOS.primary_system` results in
            a ``RuntimeError`` being raised, with no further effects.

        Parameters
        ----------
        key : str | int
            The :attr:`.OpticalSystem.name` of the system, or an index which corresponds
            to the order in which the system was opened (e.g., 1 if it was the first new
            system opened, after the primary system).
        """
        self.get_system(key).close()

    # fmt: off
    @overload
    def reset_system(self, opsys: SeqSystem | NscSystem | str | int | None = ..., *, mode: Literal["seq"]) -> SeqSystem: ... # noqa: E501
    @overload
    def reset_system(self, opsys: SeqSystem | NscSystem | str | int | None = ..., *, mode: Literal["nsc"]) -> NscSystem: ... # noqa: E501
    @overload
    def reset_system(self, opsys: SeqSystem | NscSystem | str | int | None = ..., mode: None = None) -> SeqSystem | NscSystem: ... # noqa: E501
    # fmt: on

    def reset_system(
        self,
        opsys: str | int | SeqSystem | NscSystem | None = None,
        mode: Literal["seq", "nsc"] | None = None,
    ) -> SeqSystem | NscSystem:
        """Reset the specified optical system to a default state in its current mode.

        Parameters
        ----------
        opsys : str | int | :class:`.SeqSystem` | :class:`.NscSystem`
            The optical system to reset. If a string or integer is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name or index.

            Default: None, such that :attr:`.ZOS.primary_system` is used.

        mode : {"seq", "nsc"} | None
            The system type mode to reset to.

            Default: None, such that current mode of ``opsys`` is used.

        Returns
        -------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem`
            The reset optical system.
        """
        if opsys is None:
            opsys = self.primary_system
        if not isinstance(opsys, (SeqSystem, NscSystem)):
            opsys = self.get_system(opsys)

        opsys.reset(mode=mode)
        return opsys

    @requires_zos_version("27R1")
    def unlock_ui(self):
        """Unlock the OpticStudio user interface.

        .. note::

            This method can only be called when OpticStudio is running in interactive mode.

        Raises
        ------
        RuntimeError
            If the method is called when OpticStudio is not running in interactive mode, or
            if the attempt to unlock the UI fails.
        """
        if self.connection_type != ZOSConnectionType.Interactive:
            raise RuntimeError("Cannot unlock UI when not in interactive mode.")

        if bool(self.TheApplication.ExtensionTools.EndUITask()):
            logger.info("OpticStudio UI unlocked, you can now interact with the application.")
            self.__mode_before_unlock = int(self.primary_system.TheSystem.Mode)
        else:
            raise RuntimeError("Failed to unlock OpticStudio UI.")

    @requires_zos_version("27R1")
    def lock_ui(self):
        """Lock the OpticStudio user interface.

        .. note::

            This method can only be called when OpticStudio is running in interactive mode.

        Raises
        ------
        RuntimeError
            If the method is called when OpticStudio is not running in interactive mode, or
            if the attempt to lock the UI fails.
        """
        if self.connection_type != ZOSConnectionType.Interactive:
            raise RuntimeError("Cannot lock UI when not in interactive mode.")

        status = self.TheApplication.ExtensionTools.StartUITask()
        if status is not None and status.ErrorCode != get_zosapi_symbol("Analysis.ErrorType.Success"):
            raise RuntimeError(f"Failed to lock OpticStudio UI, message: {status.Text}")
        else:
            logger.info("OpticStudio UI locked, user access to the application is now restricted.")

            opsys = self.primary_system
            if int(opsys.TheSystem.Mode) != self.__mode_before_unlock:
                opsys._switch_cls_type()
            opsys._refresh_all_containers()
            self.__tasks_garbage_collector.extend(self._open_tasks[opsys.name])
            self._open_tasks[opsys.name].clear()
            opsys._auto_check_status("FullSystemChanges")

    @contextmanager
    def ui_unlocked(self):
        """Context manager to temporarily unlock the OpticStudio UI.

        .. hint::

            Use this context manager when you need to perform operations that require the UI to be unlocked,
            and ensures that the UI is locked again after the operations are completed. This may be useful
            for agentic workflows in which the agent(s) need to interact with the UI directly.

            The following pattern can be used:

            .. code-block:: python

                with zos.ui_unlocked():
                    # Execute python-based agentic workflow which drives the UI directly
                    pass
        """
        self.unlock_ui()
        try:
            yield
        finally:
            self.lock_ui()


def _wrap_system(TheSystem, name: str):
    from . import _SESSION

    if TheSystem.Mode == _SESSION.ZOSAPI.SystemType.Sequential:
        return SeqSystem(TheSystem, name)

    return NscSystem(TheSystem, name)


def _make_proxy_comps_warning(opsys: SeqSystem | NscSystem):
    from .nsc_objects.nscobj import ProxyNscObject
    from .surfaces.surface import ProxySurface

    proxy_types = set(comp.data_type for comp in opsys if isinstance(comp, (ProxySurface, ProxyNscObject)))
    if not proxy_types:
        return None

    link = get_pyzemax_doc_link(
        section="user_guide", page="accessing_zos_api", topic="work-with-proxy-surfaces-and-objects"
    )
    return (
        f"The loaded system contains component types ({', '.join(quoted(t.name) for t in proxy_types)}) which "
        "have not yet been directly wrapped in PyZemax. They will be represented as proxy objects instead. See "
        f"the documentation ({link}) for details on working with these objects."
    )
