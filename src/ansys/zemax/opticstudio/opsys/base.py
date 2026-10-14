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

"""Common optical system wrapper logic for both sequential and non-sequential systems."""

import abc
from collections.abc import Callable
from contextlib import contextmanager
from copy import deepcopy
from enum import Enum
import logging
import math
import numbers
import os
from pathlib import Path
from typing import (
    TYPE_CHECKING,
    Any,
    ClassVar,
    Generator,
    Generic,
    Iterator,
    Literal,
    Optional,
    Sequence,
    Type,
    cast,
    overload,
)

import numpy as np
from pint.facets.plain import PlainUnit
import rich
from rich import box as _rich_Box
from rich.table import Table as _rich_Table
from rich.text import Text as _rich_Text

from .. import Quantity, Unit
from .._typing import Self, TypeVar
from ..component import Component, ComponentData
from ..enums.analyses import AnalysisType
from ..enums.logs import ActionSystemStatusLogVerbosity, _Ty_ActionSystemStatusLogVerbosity
from ..enums.nscobjects import NscObjectType
from ..enums.parameters import ParameterCategory, ParameterSolveType
from ..enums.surfaces import SurfaceType
from ..enums.tools import ToolType
from ..env import (
    _TRACE_LOG_LEVEL,
    action_system_status_log_verbosity,
    are_nyi_warnings_enabled,
    get_current_theme,
    logdetail,
    logtrace,
    tighten_log_level,
)
from ..nsc_objects._mapper import get_nsc_object_class
from ..nsc_objects.nscobj import NscObjectData
from ..parameter.base import Parameter
from ..surfaces._mapper import get_surface_class
from ..surfaces.surface import SurfaceData
from ..sysdata import NscSystemData, SeqSystemData
from ..sysdata.wavelength import SystemWavelengths, Wavelength
from ..utilities._type_aliases import (
    ConvertableToRealScalarQuantityTy,
    DoubleArrayQuantityTy,
    DoubleArrayTy,
    ParameterValueTy,
)
from ..utilities.misc import PrintableBase, classproperty, timed_op
from ..utilities.net import raise_if_disconnected
from ..utilities.plotting import _init_graphics_for_rich_tabulation
from ..utilities.strings import indent, quoted
from ..utilities.units import lens_quantity, value_magnitude

if TYPE_CHECKING:
    from rich.console import OverflowMethod as _rich_OverflowMethod

    from ..analyses.analysis import Analysis
    from ..analyses.ops.base import SystemAnalyses
    from ..tools.ops.base import SystemTools
    from ..tools.optimize.global_search import _TY_FILTERING_LEVEL, GlobalSearchOptimizationOutput
    from ..tools.optimize.hammer import HammerOptimizationOutput
    from ..tools.optimize.local import _TY_OPT_ALG_TYPE, LocalOptimizationOutput
    from ..tools.tool import Tool
    from .nsc import NscSystem
    from .seq import SeqSystem

logger = logging.getLogger(__name__)


T_Component = TypeVar("T_Component", bound=Component)
T_CompData = TypeVar("T_CompData", bound=ComponentData)
T_SysData = TypeVar("T_SysData", SeqSystemData, NscSystemData)


def _normalize_cmap_value(
    value: float, min_value: float, max_value: float, cutoffs: tuple[float, ...] = ()
) -> float | None:
    if not math.isfinite(value):
        return None

    cutoffs = tuple(sorted(set(cutoff for cutoff in cutoffs if math.isfinite(cutoff))))
    if not cutoffs:
        if max_value <= min_value:
            return None
        return min(max((value - min_value) / (max_value - min_value), 0.0), 1.0)

    segment_count = len(cutoffs) + 1
    for index, cutoff in enumerate(cutoffs):
        if value == cutoff:
            return (index + 1) / segment_count
        if value < cutoff:
            segment_index = index
            segment_min = min_value if index == 0 else cutoffs[index - 1]
            segment_max = cutoff
            break
    else:
        segment_index = len(cutoffs)
        segment_min = cutoffs[-1]
        segment_max = max_value

    segment_start = segment_index / segment_count
    segment_end = (segment_index + 1) / segment_count
    if segment_max <= segment_min:
        return segment_start

    norm = segment_start + ((value - segment_min) / (segment_max - segment_min)) * (segment_end - segment_start)
    return min(max(norm, 0.0), 1.0)


class OpticalSystem(Generic[T_Component, T_CompData, T_SysData], abc.ABC, PrintableBase):
    """Abstract base class for optical systems."""

    _reserved_comp_names: ClassVar[dict[str, str]] = {}

    def __init__(self, TheSystem, name: str):
        """Initialize the system.

        Parameters
        ----------
        TheSystem : Any
            The underlying ZOS-API ``IOpticalSystem`` object.

        name : str
            The name of the optical system.
        """
        self.__TheSystem = TheSystem
        self.__name = name
        self.__descr: str | None = None

        self._sysdata: T_SysData | None = None
        self._comps: list[T_Component] = []

        self.__temp_params_changed: set[Parameter] | None = None

        self.__ncopies: int = 0

        self.__closed: str | None = None

        self._init_data()

    @abc.abstractmethod
    def _init_data(self):
        pass

    def _switch_cls_type(self):
        from .nsc import NscSystem
        from .seq import SeqSystem

        if self.is_seq:
            self.__class__ = NscSystem  # pyright: ignore[reportAttributeAccessIssue]
        else:
            self.__class__ = SeqSystem  # pyright: ignore[reportAttributeAccessIssue]
        self._init_data()

    def __getitem__(self, key: str | int) -> T_Component:
        """Access a component by its name or comment string.

        Parameters
        ----------
        key : str | int
            The name, comment, or index of the component to access.

        Returns
        -------
        comp : :class:`.Component`
            The component object.

        Raises
        ------
        KeyError
            If no component with the given name or comment exists, or if an integer key is out of range.

        TypeError
            If the key is not a string or integer.
        """
        if isinstance(key, str):
            if special := self._reserved_comp_names.get(key.casefold()):
                return getattr(self, special)

            try:
                return next(c for c in self if c.name == key or c.comment == key)
            except StopIteration:
                raise KeyError(f"No component with name or comment '{key}' found in system '{self.name}'")

        try:
            key = int(key)
        except ValueError:
            raise TypeError(f"Expected key to be of type str | int, but got: {type(key)}")

        return self._comps[self._check_index(key)]

    def __delitem__(self, key: T_Component | str | int):
        """Remove a component from the system.

        Parameters
        ----------
        key : :class:`.Component` | str | int
            The component object, name, comment, or index of the component to remove.
        """
        self.remove(key)

    def __iter__(self) -> Iterator[T_Component]:
        """Get an iterator for the component list."""
        return iter(self._comps)

    def __reversed__(self):
        """Get a reverse iterator for the component list."""
        return reversed(self._comps)

    def __len__(self) -> int:
        """Get the number of components in the system."""
        return len(self._comps)

    def __enter__(self) -> Self:
        """Context-manager entry point, returns this instance."""
        return self

    def __exit__(self, *exc):
        """Context-manager exit point, closes the system."""
        self.close()

    def __copy__(self):
        """Raise an error informing that shallow copying is not permitted."""
        raise RuntimeError(
            "Optical systems cannot be *shallow* copied. To create a deep-copy "
            "of the system you can use the method opsys.make_copy()."
        )

    def __deepcopy__(self, memo):
        """Make a deep-copy of the optical system."""
        from ..launcher import get_zos

        self.__ncopies += 1
        name = memo.get("custom_copy_name") or f"{self.name} Copy {self.__ncopies}"

        copy_sys = type(self)(self.TheSystem.CopySystem(), name)

        logger.info("Created optical system copy: '%s'", copy_sys.name)
        copy_sys.description = self.description

        comp_aliases = tuple(comp.name if comp.has_alias else None for comp in self)
        for comp, alias in zip(copy_sys, comp_aliases):
            comp.name = alias

        wave_aliases = tuple(wave.name if wave.has_alias else None for wave in self.system_data.wavelengths)
        for wave, alias in zip(copy_sys.system_data.wavelengths, wave_aliases):
            wave.name = alias

        if self.is_seq:
            assert isinstance(self.system_data, SeqSystemData)
            assert isinstance(copy_sys.system_data, SeqSystemData)
            field_aliases = tuple(fld.name if fld.has_alias else None for fld in self.system_data.fields)
            for field, alias in zip(copy_sys.system_data.fields, field_aliases):
                field.name = alias

        get_zos()._systems[copy_sys.name] = copy_sys  # pyright: ignore[reportArgumentType]

        memo[id(self)] = copy_sys
        return copy_sys

    def __getattribute__(self, attr):
        """Intercept access to attributes, checking if the system has been closed."""
        if attr == "_OpticalSystem__closed":
            return super().__getattribute__(attr)

        if self.__closed:
            raise RuntimeError(f"System '{self.__closed}' has been closed, and is now unusable.")

        return super().__getattribute__(attr)

    def __str__(self) -> str:
        """Make a string representation of the system."""
        stype = "Sequential" if self.is_seq else "Non-sequential"
        descr = f' ("{self.description}")' if self.description else ""
        holds = "surfaces" if self.is_seq else "objects"
        s = f'["{self.name}"] {stype} system{descr}, {len(self)} {holds}\n'
        s += indent(f"Lens File : {quoted(self.filepath)}") + "\n\n"
        s += "\n\n".join(str(comp) for comp in self)
        return s.strip()

    def _ipython_key_completions_(self) -> tuple[str, ...]:
        return tuple(c.name for c in self) + tuple(self._reserved_comp_names.keys())

    @classproperty
    def reserved_aliases(cls) -> tuple[str, ...]:
        """Reserved names for components, these cannot be used as custom aliases."""
        return tuple(cls._reserved_comp_names.keys())

    @property
    @abc.abstractmethod
    def analyses(self) -> "SystemAnalyses":
        """An interface to open and run analyses on the optical system."""
        pass

    @property
    def author(self) -> str:
        """Get or set the author of the system.

        This is a short-hand for :attr:`.SystemNotes.author`, which is accessed in
        long-form via ``opsys.system_data.notes.author``.
        """
        return self.system_data.notes.author

    @author.setter
    def author(self, value: str):
        self.system_data.notes.author = value

    @property
    def title(self) -> str:
        """Get or set the title of the system.

        This is a short-hand for :attr:`.SystemNotes.title`, which is accessed in
        long-form via ``opsys.system_data.notes.title``.
        """
        return self.system_data.notes.title

    @title.setter
    def title(self, value: str):
        self.system_data.notes.title = value

    @property
    def description(self) -> str:
        """Get or set a description of the system."""
        return self.__descr or str(self.TheSystem.SystemName)

    @description.setter
    def description(self, value: str):
        descr = str(value).strip()
        self.__descr = descr
        self.TheSystem.SystemName = descr

    @property
    def filepath(self) -> Path:
        """Path to the current file associated with the optical system."""
        return Path(self.TheSystem.SystemFile)

    @property
    def has_unsaved_changes(self) -> bool:
        """Whether the system has unsaved changes."""
        return bool(self.TheSystem.NeedsSave)

    @property
    @abc.abstractmethod
    def is_seq(self) -> bool:
        """Whether the system is in sequential mode."""
        pass

    @property
    def is_primary(self) -> bool:
        """Whether this optical system is the primary one.

        Equivalent to: ``opsys is zos.primary_system``.
        """
        from ..launcher import get_zos

        return self is get_zos().primary_system

    @property
    def is_nsc(self) -> bool:
        """Whether the system is in non-sequential mode."""
        return not self.is_seq

    @property
    def lens_units(self) -> PlainUnit:
        """Get and set the lens units used by this system.

        This is a short-hand for :attr:`.SystemUnits.lens_units`, which is
        accessed in long-form via ``opsys.system_data.units.lens_units``.
        """
        return self.system_data.units.lens_units

    @lens_units.setter
    def lens_units(self, value: PlainUnit | str):
        self.system_data.units.lens_units = value

    @property
    def name(self) -> str:
        """Name of the optical system.

        This can be used to access any open optical system through :meth:`.ZOS.get_system`.
        """
        return self.__name

    @property
    def primary_wavelength(self) -> Wavelength:
        """Get the primary wavelength object.

        This is a short-hand for :attr:`.SystemWavelengths.primary`, which is
        accessed in long-form via ``opsys.system_data.wavelengths.primary``.
        """
        return self.system_data.wavelengths.primary

    @property
    def project_directory(self) -> Path | None:
        """The project directory if the system is in project directory mode, otherwise ``None``."""
        if self.TheSystem.IsProjectDirectory:
            return self.filepath.parent

    def convert_to_project_directory(self, folder_path: Path | str):
        """Convert the system to project directory mode, using the given folder as the project directory.

        Parameters
        ----------
        folder_path : pathlib.Path | str
            The path to the folder to use as the project directory. If the folder is not already a
            directory, it will be created. If the system is already in project directory mode, an
            error will be raised.

        Raises
        ------
        RuntimeError
            If the conversion to project directory mode fails.
        """
        if self.project_directory:
            raise RuntimeError(
                f"System '{self.name}' is already in project directory mode, "
                f"with project directory: {quoted(self.project_directory)}"
            )

        folder_path = Path(folder_path).expanduser().resolve()
        folder_path.mkdir(parents=True, exist_ok=True)

        if not self.TheSystem.ConvertToProjectDirectory(str(folder_path)):
            raise RuntimeError(
                f"Failed to convert system '{self.name}' to project directory mode using folder: '{folder_path}'"
            )
        logger.info("Converted system '%s' to project directory mode using folder: '%s'", self.name, folder_path)

    @property
    def system_data(self) -> T_SysData:
        """Get the wrapped system explorer data."""
        return cast(T_SysData, self._sysdata)

    @property
    @abc.abstractmethod
    def tools(self) -> "SystemTools":
        """An interface to open and run tools on the optical system."""
        pass

    @property
    def wavelengths(self) -> SystemWavelengths:
        """Get the wavelengths container for this system, which holds all wavelength definitions.

        This is a short-hand for :attr:`.SystemWavelengths`, which is accessed in long-form via
        ``opsys.system_data.wavelengths``.
        """
        return self.system_data.wavelengths

    @property
    @raise_if_disconnected
    def TheSystem(self):
        """A reference to the underlying `IOpticalSystem` object.

        Type: ``ZOSAPI.IOpticalSystem``
        """
        return self.__TheSystem

    def _auto_check_status(self, severity: ActionSystemStatusLogVerbosity | _Ty_ActionSystemStatusLogVerbosity | int):
        """Optionally check current system status and log any messages based on verbosity level.

        Parameters
        ----------
        severity : ActionSystemStatusLogVerbosity | int
            The severity of the action being performed, used to compare against the
            current system status log verbosity level.
        """
        if isinstance(severity, str):
            severity = ActionSystemStatusLogVerbosity[severity]

        verbosity = action_system_status_log_verbosity()
        if verbosity >= severity:
            if status := self.TheSystem.GetCurrentStatus():
                status = str(status).strip()
                logger.warning("System '%s' reported status message: %s", self.name, status)

    @abc.abstractmethod
    def _check_index(self, index: int) -> int:
        pass

    def _clear_all_containers(self):
        self._clear_container()
        self.system_data.wavelengths._clear_container()
        if self.is_seq:
            assert isinstance(self.system_data, SeqSystemData)
            self.system_data.fields._clear_container()

    def _clear_container(self):
        for comp in self._comps:
            comp._invalidate()
        self._comps.clear()
        logtrace(logger, "Cleared internal component list")

    def _refresh_all_containers(self):
        self._refresh_container()
        self.system_data.wavelengths._refresh_container()
        if self.is_seq:
            assert isinstance(self.system_data, SeqSystemData)
            self.system_data.fields._refresh_container()

    def _refresh_container(self):
        self._clear_container()

    def _append_component(self, comp: T_Component, key: str | None = None) -> T_Component:
        from .. import _SESSION

        self._comps.append(comp)
        if not _SESSION.attempting_connection and logger.isEnabledFor(_TRACE_LOG_LEVEL):
            logtrace(logger, "Appended component (%s) to internal list (size: %d)", comp.description, len(self))
        if key:
            comp.name = key

        comp._on_add()
        self._auto_check_status(ActionSystemStatusLogVerbosity.StructuralChanges)
        return comp

    def _insert_component(self, comp: T_Component, key: str | None = None) -> T_Component:
        index = self._check_index(comp.number)
        for comp_ in self._comps[index:]:  # increment subsequent Row handles
            comp_._reset_row_handle(off=1)
        self._comps.insert(index, comp)
        if logger.isEnabledFor(_TRACE_LOG_LEVEL):
            logtrace(
                logger,
                "Inserted component (%s) at index %d of internal list (size: %d)",
                comp.description,
                index,
                len(self),
            )
        if key:
            comp.name = key

        comp._on_add()
        self._auto_check_status(ActionSystemStatusLogVerbosity.StructuralChanges)
        return comp

    def _remove_component(self, number: int, data: T_CompData) -> T_CompData:
        index = self._check_index(number)
        for comp in self._comps[(index + 1) :]:  # decrement subsequent Row handles
            comp._reset_row_handle(off=-1)
        self._comps[index]._invalidate()
        del self._comps[index]
        if logger.isEnabledFor(_TRACE_LOG_LEVEL):
            logtrace(
                logger,
                "Deleted component (%s) at index %d, from internal list (size: %d)",
                data.description,
                index,
                len(self),
            )

        self._auto_check_status(ActionSystemStatusLogVerbosity.StructuralChanges)
        return data

    def _mark_param_changed(self, param: Parameter):
        if self.__temp_params_changed is not None:
            self.__temp_params_changed.add(param)

    @overload
    def infer_as(self, mode: Literal["seq"]) -> "SeqSystem": ...
    @overload
    def infer_as(self, mode: Literal["nsc"]) -> "NscSystem": ...

    def infer_as(self, mode: Literal["seq", "nsc"]):  # pyright: ignore[reportInconsistentOverload]
        """Infer this system as either a sequential or non-sequential system.

        This does not actually change the system's mode, it only returns the system object
        itself with no modifications or any other operations. It primarily exists as a convenience
        method for type hinting purposes. This is useful for cases where you know the system is in
        a certain mode but a call was not made to any mode-specific methods or properties which would
        allow the type checker to automatically infer the mode.

        Parameters
        ----------
        mode : {"seq", "nsc"}
            The mode to infer this system as.

        Returns
        -------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem`
            This system, but with the type inferred as the given mode.
        """
        return self

    @abc.abstractmethod
    def append(self, *args, **kwargs) -> T_Component:
        """Append a new component to the end of the optical system."""
        pass

    def calculate_merit_function(self) -> float:
        """Calculate the merit function value for the system.

        Returns
        -------
        mf_value : float
            The merit function value for the system.
        """
        with tighten_log_level("WARNING"):
            with self.tools.open(ToolType.MeritFunctionCalculator) as mftool:
                mftool.run()
                return float(mftool.TheTool.MeritFunctionCalculation)

    def check_current_status(self) -> str | None:
        """Check the current status of the optical system.

        .. note::

            This method does not force an update of the system, it only checks
            for any existing warning or error status messages. Use the method
            :meth:`.OpticalSystem.update` to force an update of the system and
            retrieve any status messages generated during that update.

        Returns
        -------
        status : str | None
            The current status message from the system (if any).
        """
        if status := self.TheSystem.GetCurrentStatus():
            status = str(status).strip()
            logger.warning("System '%s' reported status message: %s", self.name, status)
            return status
        logger.info("System '%s' has no current warning or error status messages.", self.name)
        return None

    def clear_variable_params(self) -> int:
        """Clear all variable parameters in the system, clearing their solvers.

        Returns
        -------
        num : int
            The number of variable parameters cleared.
        """
        num_cleared = 0
        with tighten_log_level("WARNING"):
            for param in self.iter_variable_params():
                param.solver.clear()
                num_cleared += 1
        logger.info("Cleared %d variable parameters in system '%s'.", num_cleared, self.name)
        return num_cleared

    def close(self):
        """Close the system.

        Raises
        ------
        RuntimeError
            If an attempt is made to close the primary system, or if the call to the
            underlying ZOS-API method signals a failure.
        """
        from ..launcher import get_zos

        if self.is_primary:
            raise RuntimeError("Closing the primary system is not permitted.")

        name = self.name
        zos = get_zos()
        if self.TheSystem.Close(False):
            self.__closed = name
            del zos._systems[name]
            if name in zos._open_tasks:
                del zos._open_tasks[name]
        else:
            raise RuntimeError(f"Attempt to close system '{name}' failed.")

    def construct_global_matrix(self, key: str | int) -> tuple[DoubleArrayTy, DoubleArrayQuantityTy]:
        """Make the global rotation matrix and offset vector for the vertex of the given component.

        Parameters
        ----------
        key : str | int
            The component alias name, number, or comment.

        Returns
        -------
        rot : :class:`numpy.ndarray`
            The 3x3 rotation matrix.

        off : pint.Quantity
            The 3x1 offset vector as a Quantity.

        Raises
        ------
        RuntimeError
            If the call to the underlying global matrix ZOS-API method signals a failure.
        """
        comp = self[key]

        if self.is_seq:
            Func = self.LDE.GetGlobalMatrix
        else:
            Func = self.NCE.GetMatrix

        flag, R11, R12, R13, R21, R22, R23, R31, R32, R33, x, y, z = Func(comp.number)
        if not flag:
            raise RuntimeError(f"Failed to retrieve global matrix for component number {comp.number}")

        return (
            np.array([[R11, R12, R13], [R21, R22, R23], [R31, R32, R33]]),
            cast(DoubleArrayQuantityTy, lens_quantity(np.array([x, y, z]), opsys=self)),
        )

    def find(self, predicate: Callable[[T_Component], bool]) -> T_Component | None:
        """Find the first component for which the unary `predicate` returns true.

        This is functionally equivalent to:

        .. code:: python

            comp = next((comp for comp in opsys if predicate(comp)), None)

        Parameters
        ----------
        predicate : Callable[[:class:`.Component`], bool]
            A unary predicate, taking a single :class:`.Component` instance and returning
            a bool value.

        Returns
        -------
        comp : :class:`.Component`
            The component object, or ``None`` if `predicate` was false for all components.

        Raises
        ------
        TypeError
            If the given `predicate` is not a callable object.

        Examples
        --------
        Find the first component which has a material applied to it:
        >>> opsys.find(lambda comp: comp.has_material)

        Find the first surface in a sequential system which is non-flat and not the OBJECT surface:
        >>> opsys.find(lambda surf: not surf.is_flat and not surf.is_object)

        Find the first object in a non-sequential system which has a reference object:
        >>> opsys.find(lambda obj: obj.ref_object is not None)
        """
        if not callable(predicate):
            raise TypeError("The predicate must be a unary function taking Component and returning bool")

        return next(filter(predicate, self), None)

    def get(self, key: str | int | Callable[[T_Component], bool]) -> T_Component | None:
        """Get a component by its alias, number, comment, or by a unary predicate.

        This is an alternative to using the ``[]`` dict look-up, where (like a dict) this method
        will return ``None`` if `key` is invalid rather than raising an exception.

        Parameters
        ----------
        key : str | int | Callable[[:class:`.Component`], bool]
            The alias name, component number, component comment, or a unary predicate. If the latter
            is used, the function call will be equivalent to :meth:`.SeqSystem.find`.

        Returns
        -------
        comp : :class:`.Component`
            The component object, or ``None`` if `key` was invalid.
        """
        if callable(key):
            return self.find(key)
        try:
            return self[key]
        except:
            return None

    def get_open_analyses(self, analysis_type: AnalysisType | None = None) -> list["Analysis"]:
        """Get a list of all open analyses for this optical system.

        Parameters
        ----------
        analysis_type : :class:`.AnalysisType` | None
            If given, only open analyses of this type will be returned.

            Default: None

        Returns
        -------
        open_analyses : list[:class:`.Analysis`]
            A list of all open analyses for this optical system.
        """
        from ..launcher import get_zos

        analyses = get_zos().get_open_analyses().get(self.name, [])
        if analysis_type is not None:
            analyses = [a for a in analyses if a.analysis_type == analysis_type]
        return analyses

    def get_open_tools(self, tool_type: ToolType | None = None) -> list["Tool"]:
        """Get a list of all open tools for this optical system.

        Parameters
        ----------
        tool_type : ToolType | None
            If given, only open tools of this type will be returned.

            Default: None

        Returns
        -------
        open_tools : list[:class:`.Tool`]
            A list of all open tools for this optical system.
        """
        from ..launcher import get_zos

        tools = get_zos().get_open_tools().get(self.name, [])
        if tool_type is not None:
            tools = [t for t in tools if t.tool_type == tool_type]
        return tools

    def iter_params(self) -> Generator[Parameter, None, None]:
        """Iterate over all parameters associated with this system.

        Yields
        ------
        param : :class:`.Parameter`
            Each parameter associated with this system, including those from all components,
            wavelengths, and fields (if in sequential mode).

        Examples
        --------
        Retrieve all parameters of category curvature in a system:
        >>> [p for p in opsys.iter_params() if p.category == zmx.ParameterCategory.Curvature]

        Set all thickness parameters in a sequential system as Variable through their solvers:
        >>> for param in opsys.iter_params():
        ...     if param.category == zmx.ParameterCategory.Thickness and param.can_be_variable:
        ...         param.solver.solve("variable")
        """
        for comp in self:
            yield from comp.iter_params()
        for wave in self.wavelengths:
            yield from wave.iter_params()
        if self.is_seq:
            assert isinstance(self.system_data, SeqSystemData)
            for field in self.system_data.fields:
                yield from field.iter_params()

    def iter_variable_params(self) -> Generator[Parameter, None, None]:
        """Iterate over all parameters which are currently set as variable in their solvers.

        Yields
        ------
        param : :class:`.Parameter`
            Each variable parameter associated with this system.
        """
        for param in self.iter_params():
            if param.is_variable:
                yield param

    def get_params(self) -> tuple[Parameter, ...]:
        """Get all parameters associated with this system.

        Returns
        -------
        params : tuple[:class:`.Parameter`, ...]
            A tuple of all parameters associated with this system, including those from all components,
            wavelengths, and fields (if in sequential mode).
        """
        return tuple(self.iter_params())

    def get_variable_params(self) -> tuple[Parameter, ...]:
        """Get all parameters associated with this system which are currently set as variable in their solvers.

        Returns
        -------
        params : tuple[:class:`.Parameter`, ...]
            A tuple of all variable parameters associated with this system.
        """
        return tuple(self.iter_variable_params())

    def get_wavelength(self, key: str | int | Callable[[Wavelength], bool]) -> Wavelength | None:
        """Get the :class:`.Wavelength` object pointed to by key.

        Exactly equivalent to ``opsys.system_data.wavelengths.get(key)``.

        Parameters
        ----------
        key : str | int | Callable[[:class:`.Wavelength`], bool]
            The alias name, wave number, or a unary predicate. If the latter is used, this
            function must take a single :class:`.Wavelength` instance and return a bool - the
            result is such that the first wavelength for which this predicate is true is returned.

        Returns
        -------
        wave : :class:`.Wavelength`
            The wavelength object, or ``None`` if `key` was invalid.
        """
        return self.system_data.wavelengths.get(key)

    @abc.abstractmethod
    def insert(self, index: int, *args, **kwargs) -> T_Component:
        """Insert a new component at the specified index of the optical system."""
        pass

    def make_copy(self, name: str | None = None) -> Self:
        """Create a deep-copy of the optical system.

        .. hint::

            It may be possible to avoid needing to make copies of the system, which can be
            both computationally and memory intensive, in some use cases.

            For example, if you want to perform some operations on the system with a bunch
            of parameters changed you could instead use the :meth:`.OpticalSystem.temp_params`
            method, e.g.:

            .. code:: python

                with opsys.temp_params():
                    for surf in opsys:
                        if surf.surf_type == zmx.SurfaceType.Standard:
                            surf.radius *= 2
                        if coeffs := getattr(surf, "coeffs", None):
                            coeffs *= 1.5

        .. hint::

            If you just want a *temporary* copy of the system, which will be closed
            automatically when you are done with it, use this method in a context
            managed scope:

            .. code:: python

                with opsys.make_copy() as temp_opys_copy:
                    # Do stuff with temp copy

                # The temporary copy will be closed (and resources freed up) on
                # exit from the with block above

        Parameters
        ----------
        name : str | None
            Optional name to assign to the copy. If not given, then this will default
            to ``"<opsys.name> Copy <N>"`` where ``opsys`` is this system and ``N`` is
            1 + the number of copies of ``opsys`` already made so far.

            Default: None

        Returns
        -------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem`
            The copy of this system.
        """
        memo = {"custom_copy_name": name}
        copy_sys = deepcopy(self, memo)  # pyright: ignore[reportArgumentType]
        return copy_sys

    # fmt: off
    @overload
    def optimize(
        self,
        *,
        algorithm: "_TY_OPT_ALG_TYPE" = ...,
        cycles: Literal["auto", "1", "5", "10", "50"] | int = "auto",
        num_cores: int | Literal["auto"] = ...,
        show_variable_changes: bool = ...,
    ) -> "LocalOptimizationOutput": ...
    @overload  # noqa: E301
    def optimize(
        self,
        *,
        algorithm: "_TY_OPT_ALG_TYPE" = ...,
        duration: ConvertableToRealScalarQuantityTy = ...,
        num_cores: int | Literal["auto"] = ...,
        show_variable_changes: bool = ...,
    ) -> "LocalOptimizationOutput": ...
    # fmt: on

    def optimize(
        self,
        *,
        algorithm: "_TY_OPT_ALG_TYPE" = "damped least squares",
        num_cores: int | Literal["auto"] = "auto",
        show_variable_changes: bool = True,
        **kwargs,
    ) -> "LocalOptimizationOutput":
        """Optimize the optical system with a local optimization algorithm.

        Parameters
        ----------
        algorithm : {"damped least squares", "orthogonal descent"}
            The optimization algorithm to use.

            Default: "damped least squares"

        cycles : {"auto", "1", "5", "10", "50", "inf", "infinite"} | int
            The number of optimization cycles to perform.

            Default: "auto"

        duration : :class:`pint.Quantity` | float | int | str
            The maximum duration of the optimization as a value convertible to a real scalar
            quantity in units of time. Only one of ``cycles`` or ``duration`` may be specified; if both
            are given, then ``cycles`` will be ignored.

            If a value is specified without units, it will be assumed to be in seconds.

            Default: None

        num_cores : int | "auto"
            The number of CPU cores to use for the optimization. If "auto", then the tool
            will automatically determine the optimal number of cores to use.

            Default: "auto"

        show_variable_changes : bool
            If True, then the changes in variable parameters will be tabulated and printed to the console
            after the optimization is complete.

            Default: True

        Returns
        -------
        out : :class:`.LocalOptimizationOutput`
            The output of the local optimization execution.
        """
        out = self.tools.run_local_optimization(algorithm=algorithm, num_cores=num_cores, **kwargs)
        if show_variable_changes:
            out.tabulate()
        return out

    def hammer(
        self,
        *,
        algorithm: "_TY_OPT_ALG_TYPE" = "damped least squares",
        num_cores: int | Literal["auto"] = "auto",
        duration: ConvertableToRealScalarQuantityTy = "10 s",
        show_variable_changes: bool = True,
        show_progress: bool = True,
    ) -> "HammerOptimizationOutput":
        """Execute a hammer optimization on the optical system.

        Parameters
        ----------
        algorithm : {"damped least squares", "orthogonal descent"}
            The optimization algorithm to use.

            Default: "damped least squares"

        num_cores : int | "auto"
            The number of CPU cores to use for the optimization. If "auto", then the tool
            will automatically determine the optimal number of cores to use.

            Default: "auto"

        duration : :class:`pint.Quantity` | float | int | str
            The maximum duration of the optimization as a value convertible to a real scalar
            quantity in units of time.

            If a value is specified without units, it will be assumed to be in seconds.

            Default: "10 s"

        show_variable_changes : bool
            If True, then the changes in variable parameters will be tabulated and printed to the console
            after the optimization is complete.

            Default: True

        Returns
        -------
        out : :class:`.HammerOptimizationOutput`
            The output of the hammer optimization execution.
        """
        out = self.tools.run_hammer_optimization(
            algorithm=algorithm, num_cores=num_cores, duration=duration, show_progress=show_progress
        )
        if show_variable_changes:
            out.tabulate()
        return out

    def global_search(
        self,
        *,
        algorithm: "_TY_OPT_ALG_TYPE" = "damped least squares",
        num_cores: int | Literal["auto"] = "auto",
        num_designs: int = 10,
        filtering: "_TY_FILTERING_LEVEL" = "medium",
        output_path: Path | str = "default",
        duration: ConvertableToRealScalarQuantityTy = "1 min",
        load_best_design: bool = True,
        show_designs_summary: bool | int = True,
        show_progress: bool = True,
    ) -> "GlobalSearchOptimizationOutput":
        """Execute a global search optimization on the optical system.

        Parameters
        ----------
        algorithm : {"damped least squares", "orthogonal descent"}
            The optimization algorithm to use.

            Default: "damped least squares"

        num_cores : int | "auto"
            The number of CPU cores to use for the optimization. If "auto", then the tool
            will automatically determine the optimal number of cores to use.

            Default: "auto"

        num_designs : int
            The number of designs to save during the global search.

            Default: 10

        filtering : {"off", "low", "medium", "high", "very high"}
            The filtering level to use during the global search.

            Default: "medium"

        output_path : pathlib.Path | str
            The folder to save the generated designs to.

            Default: "default", such that the designs will be saved to the same folder as the lens file.

        duration : :class:`pint.Quantity` | float | int | str
            The maximum duration of the optimization as a value convertible to a real scalar
            quantity in units of time.

            If a value is specified without units, it will be assumed to be in seconds.

            Default: "1 min"

        load_best_design : bool
            Whether to load the best design found during the optimization into the optical system
            after the optimization is complete.

            Default: True

        show_designs_summary : bool | int
            If True, then a summary of all the designs found during the global search will be tabulated
            and printed to the console after the optimization is complete. If an integer is provided,
            then a summary of that many designs will be tabulated and printed.

            Default: True

        Returns
        -------
        out : :class:`.GlobalSearchOptimizationOutput`
            The output of the global search optimization execution.
        """
        out = self.tools.run_global_optimization(
            algorithm=algorithm,
            num_cores=num_cores,
            num_designs=num_designs,
            duration=duration,
            filtering=filtering,
            output_path=output_path,
            load_best_design=load_best_design,
            show_progress=show_progress,
        )
        if show_designs_summary:
            num_designs = len(out) if show_designs_summary is True else min(show_designs_summary, len(out))
            if num_designs > 0:
                logger.info(f"Producing summary of {num_designs} designs saved during global search optimization:")
                out.process(num=num_designs).tabulate()
        return out

    @abc.abstractmethod
    def remove(self, comp: T_Component | str | int) -> T_CompData:
        """Remove a component from the optical system."""
        pass

    # fmt: off
    @overload
    def reset(self, mode: Literal["seq"]) -> "SeqSystem": ...
    @overload
    def reset(self, mode: Literal["nsc"]) -> "NscSystem": ...
    @overload
    def reset(self, mode: None = None) -> Self: ...
    # fmt: on

    def reset(self, mode: Literal["nsc", "seq"] | None = None):  # pyright: ignore[reportInconsistentOverload]
        """Clear all data in the system and reset it to a default state.

        Parameters
        ----------
        mode : {"nsc", "seq"} | None
            If given, the mode to reset the system to. If ``"nsc"``, the system
            will be reset to non-sequential mode, if ``"seq"``, it will be reset
            to sequential mode. If ``None``, the system will be reset to its
            current mode.

            Default: None

        Returns
        -------
        out : Self
            The reset system.
        """
        nmode = mode
        if nmode is not None:
            nmode = nmode.casefold()
            if nmode not in ("nsc", "seq"):
                raise ValueError("The mode must be one of: 'nsc', 'seq', or None")
            if (nmode == "nsc" and self.is_nsc) or (nmode == "seq" and self.is_seq):
                mode = None
        else:
            nmode = "seq" if self.is_seq else "nsc"

        logdetail(logger, "Resetting system '%s' to default %s state.", self.name, nmode.upper())
        self.TheSystem.New(False)
        match nmode:
            case "seq":
                self.TheSystem.MakeSequential()
            case "nsc":
                self.TheSystem.MakeNonSequential()

        if mode is not None:
            self._switch_cls_type()
        else:
            self._refresh_all_containers()

        logger.info("System '%s' reset to default state in %s mode.", self.name, nmode.upper())
        self._auto_check_status(ActionSystemStatusLogVerbosity.FullSystemChanges)

        return self

    def save(self, filename: str | Path | None = None) -> Path:
        """Save the current system.

        Parameters
        ----------
        filename : str | pathlib.Path | None
            The name of the file (if in current working directory), or path to it, to save the system to. If any
            of the parent directories of `filename` do not exist, they will be created automatically.

            Default: None, such that the current :attr:`.OpticalSystem.filepath` will be used.

        Returns
        -------
        path : pathlib.Path
            The path to the file the system was saved to.
        """
        if filename:
            filename = Path(filename).with_suffix(".zmx").resolve()
            if filename.is_file():
                logger.warning("File '%s' already exists, this will be overwritten.", filename)
            else:
                if not filename.parent.is_dir():
                    logger.warning("Directory '%s' does not exist, it will be created.", filename.parent)
                    filename.parent.mkdir(parents=True, exist_ok=True)
            func = lambda: self.TheSystem.SaveAs(str(filename))
            mtime = 0.0
        else:
            filename = self.filepath
            func = lambda: self.TheSystem.Save()
            mtime = os.path.getmtime(filename)

        logger.info("Saving the system '%s' to the file: '%s'", self.name, filename)
        dur, _ = timed_op(func)
        mtime_end = os.path.getmtime(filename)
        if mtime_end > mtime:
            logger.info(f"Save completed in {dur:.3f~#P}")
        else:
            logger.error("Save on system '%s' was unsuccessful!", self.name)

        return filename

    def set_all_params_variable(
        self,
        clear_existing: bool = False,
        exclude_comps: Sequence[T_Component] | T_Component | None = None,
        exclude_categories: Sequence[ParameterCategory] | ParameterCategory | None = None,
    ) -> int:
        """Set all parameters as variable via their solvers, if they can be set as variable.

        The solve type of any parameters which cannot be set as variable will be left unchanged.

        Parameters
        ----------
        clear_existing : bool
            If True, any existing variable parameters will be cleared before setting parameters as variable.

            Default: False

        exclude_comps : Sequence[:class:`.Component`] | :class:`.Component` | None
            If given, any parameters associated with these components will be excluded from being set as variable.

            Default: None

        exclude_categories : Sequence[:class:`.ParameterCategory`] | :class:`.ParameterCategory` | None
            If given, any parameters of these categories will be excluded from being set as variable.

            Default: None

        Returns
        -------
        num : int
            The number of parameters successfully set as variable.
        """
        if not isinstance(exclude_comps, Sequence):
            exclude_comps = (exclude_comps,) if exclude_comps is not None else ()
        if not isinstance(exclude_categories, Sequence):
            exclude_categories = (exclude_categories,) if exclude_categories is not None else ()

        if clear_existing:
            self.clear_variable_params()

        num_set = 0
        with tighten_log_level("WARNING"):
            for param in self.iter_params():
                if (
                    param.can_be_variable
                    and param.owner not in exclude_comps
                    and param.category not in exclude_categories
                ):
                    param.solver.solve(ParameterSolveType.Variable)
                    num_set += 1
        logger.info("Set %d parameters as variable in system '%s'.", num_set, self.name)
        return num_set

    @contextmanager
    def temp_params(self) -> Generator[None, None, None]:
        """Use temporary parameter values in a context-managed scope.

        Any changes to :class:`.Parameter` values, associated with this system, inside the
        context block will be reversed (to their initial values) on exit from the scope.

        Yields
        ------
        None
            Nothing is yielded, but the context ensures that any changes to parameter values are temporary.

        Examples
        --------
        Temporarily change the radius of a lens, and the thickness of another in a sequential system:

        .. code:: python

            with opsys.temp_params():
                opsys["front"].radius = 20
                opsys["rear].thickness = 4.5

                # Do some calculations with new temporary parameters, e.g. run
                # a FFT-MTF analysis:
                out = zos.analyses.run_fft_mtf(wave=opsys.primary_wavelength)

            # Values of opsys["front"].radius and opsys["rear"].thickness will
            # be reset to their initial values on exit from the context

        Temporarily alter several parameters of a lens of interest:

        .. code:: python

            lens = opsys["interesting_lens"]
            # Calculate sag values of the current full extent of lens on a 257x257 grid
            Z1 = lens.sag_map(257, 257)

            with opsys.temp_params():
                lens.clear_sdia *= 1.25
                lens.radius *= 0.9
                lens.a1 = 1e-6 # first aspheric term
                lens.a4 = -3e7 # fourth aspheric term

                # Re-compute the sag values with new, temporary lens parameters
                Z2 = lens.sag_map(257, 257)
        """
        self.__temp_params_changed = set()
        initial_param_values: dict[Parameter, ParameterValueTy] = {p: p.value for p in self.iter_params()}
        try:
            yield
        finally:
            for p in self.__temp_params_changed:
                if p.is_enabled:
                    value = initial_param_values.get(p)
                    if value is None:
                        logger.error(
                            "Parameter '%s' was changed during temp_params scope, but its initial value "
                            "could not be found! This parameter will not be reset. Please report this as "
                            "an issue on the PyZemax GitHub repository.",
                            p.name,
                        )
                    else:
                        p.value = value
                        logger.debug("Reset parameter '%s' to original value %s", p.name, value)

            self.__temp_params_changed = None

    def update(self) -> str | None:
        """Force an update of the optical system.

        Returns
        -------
        status : str | None
            The status string after the update (if any).
        """
        if status := self.TheSystem.UpdateStatus():
            status = str(status).strip()
            logger.warning("System '%s' update reported status message: %s", self.name, status)
            return status
        logger.info(
            "System '%s' updated successfully with no warning or error status messages.",
            self.name,
        )
        return None

    def _tabulate_base(
        self,
        enable_cmaps: bool = True,
        strip_zero_columns: bool = False,
        overflow: "_rich_OverflowMethod" = "fold",
        categories: Optional[dict[str, Type[T_CompData]]] = None,
        row_styler: Optional[Callable[[T_Component], str]] = None,
        show: bool = True,
        double_fmt: str = ".5g",
        **kwargs,
    ) -> dict[SurfaceType | str, _rich_Table] | dict[NscObjectType | str, _rich_Table]:
        if enable_cmaps:
            enable_cmaps = _init_graphics_for_rich_tabulation()
        curr_theme = get_current_theme(default="dark")

        def _format_rich_table_header(header: str, value: Any) -> str:
            if isinstance(value, Quantity) and value.units != Unit(""):
                return rf"{header} \[{value.units:~P}]"
            return header

        kwargs.setdefault("box", _rich_Box.SIMPLE)

        tables: dict[SurfaceType | NscObjectType | str, _rich_Table] = {}

        var_limits: dict[str, tuple[float, float]] = {}
        if enable_cmaps:
            for comp in self:
                for pname, param in comp.get_params_dict(shallow=True).items():
                    if not param.is_enabled or not param.is_numeric:
                        continue

                    if pname not in var_limits:
                        var_limits[pname] = (float("inf"), -1 * float("inf"))

                    val = float(value_magnitude(param.value))
                    min_val, max_val = var_limits[pname]
                    if not math.isinf(val):
                        min_val = min(min_val, val)
                        max_val = max(max_val, val)
                    var_limits[pname] = (min_val, max_val)

        all_zero_cols: dict[str, bool] = {}
        non_param_zerolike = (None, "", "None", "none", 0, 0.0, False)

        def _skip_column(name: str) -> bool:
            if strip_zero_columns:
                if name in all_zero_cols:
                    return all_zero_cols[name]

                all_zero = True
                for comp in self:
                    if val := getattr(comp, name, getattr(comp, f"_{name}", None)):
                        if isinstance(val, Parameter):
                            if val.is_enabled:
                                if val.is_numeric:
                                    v = float(value_magnitude(val.value))
                                    if not math.isclose(v, 0.0) and not math.isinf(v):
                                        all_zero = False
                                        break
                                else:
                                    if val.value not in non_param_zerolike:
                                        all_zero = False
                                        break
                        else:
                            if val not in non_param_zerolike:
                                all_zero = False
                                break

                all_zero_cols[name] = all_zero
                return all_zero
            return False

        def _make_value_text(value, comp, name: str) -> _rich_Text:
            param: Parameter | None = getattr(comp, f"_{name}", None)
            if param is not None and not param.is_enabled:
                return _rich_Text("-")

            if isinstance(value, Enum):
                return _rich_Text(value.name)
            if isinstance(value, bool):
                return _rich_Text("Yes" if value else "No", style="green" if value else "red")
            if isinstance(value, complex):
                return _rich_Text(f"{value.real:{double_fmt}} + {value.imag:{double_fmt}}j")
            if isinstance(value, (Quantity, numbers.Number)):
                val = float(value_magnitude(value))  # type: ignore
                if math.isinf(val):
                    return _rich_Text("\u221e")  # infinity symbol

                style = ""
                if enable_cmaps and param is not None and name in var_limits:
                    from matplotlib.colors import LinearSegmentedColormap
                    import matplotlib.pyplot as plt

                    min_v, max_v = var_limits[name]
                    norm_v = _normalize_cmap_value(val, min_v, max_v, param.cmap_cutoffs)
                    if norm_v is not None:

                        default_cmap = param.default_cmap_dark if curr_theme == "dark" else param.default_cmap_light
                        try:
                            full_cmap = plt.get_cmap(default_cmap)
                        except ValueError:
                            full_cmap = plt.get_cmap()
                            logger.warning(
                                "Colormap '%s' specified for parameter '%s' is not recognized by matplotlib, "
                                "falling back to default colormap instead.",
                                default_cmap,
                                param.name,
                            )
                        # Truncate the colormap to avoid very light or dark colors
                        # which may be hard to read on the table
                        cmap = LinearSegmentedColormap.from_list(
                            f"norm_{default_cmap}",
                            full_cmap(np.linspace(0.1, 0.9, full_cmap.N)),
                        )

                        r, g, b = cmap(norm_v, bytes=True)[:3]
                        style = f"rgb({r},{g},{b})"
                return _rich_Text(f"{val:{double_fmt}}", style=style)
            return _rich_Text(str(value))

        if self.is_seq:
            base_data_fields = SurfaceData.only_class_fields()
        else:
            base_data_fields = NscObjectData.only_class_fields()

        base_table = _rich_Table(title=f"Base data in '{self.name}'", **kwargs)
        base_table.add_column("#", justify="right", no_wrap=True, overflow=overflow)
        base_table.add_column("Name", justify="right", no_wrap=True, overflow=overflow)
        base_table.add_column("Type", overflow=overflow)
        if not self.is_seq and not _skip_column("ref_object"):
            base_table.add_column("Ref Object", overflow=overflow)

        dummy_comp_data = next(iter(self)).getdata()
        for field in base_data_fields:
            if _skip_column(field.name):
                continue
            base_table.add_column(dummy_comp_data._format_rich_table_header(field.name), overflow=overflow)
        tables["*"] = base_table

        if categories is not None:
            for key, cat in categories.items():
                comps = [comp for comp in self if issubclass(comp.data_class_type, cat)]
                if not comps:
                    continue

                table = _rich_Table(title=f"{cat.__name__} in '{self.name}'", **kwargs)
                table.add_column("#", justify="right", no_wrap=True, overflow=overflow)
                table.add_column("Name", justify="right", no_wrap=True, overflow=overflow)
                table.add_column("Type", overflow=overflow)

                cat_data_fields = cat.only_class_fields()
                dummy_cat_comp_data = comps[0].getdata()
                for field in cat_data_fields:
                    if split := dummy_cat_comp_data._split_field_table_columns.get(field.name):
                        value = getattr(dummy_cat_comp_data, field.name)
                        headers = split(value) if callable(split) else split
                        for spname, header in headers:
                            if _skip_column(spname):
                                continue
                            table.add_column(_format_rich_table_header(header, value), overflow=overflow)
                    else:
                        if _skip_column(field.name):
                            continue
                        table.add_column(dummy_cat_comp_data._format_rich_table_header(field.name), overflow=overflow)
                tables[key] = table

                for comp in comps:
                    comp_data = comp.getdata()
                    row_values = [
                        str(comp.number) + comp._special_str,
                        comp.name,
                        getattr(comp, "surf_type").name if self.is_seq else getattr(comp, "obj_type").name,
                    ]
                    for field in cat_data_fields:
                        value = getattr(comp_data, field.name)
                        if split := comp_data._split_field_table_columns.get(field.name):
                            headers = split(value) if callable(split) else split
                            for (spname, _), v in zip(headers, value):
                                if _skip_column(spname):
                                    continue
                                row_values.append(_make_value_text(v, comp, field.name))
                        else:
                            if _skip_column(field.name):
                                continue
                            row_values.append(_make_value_text(value, comp, field.name))
                    table.add_row(*row_values, style=row_styler(comp) if row_styler else "")

        for comp in self:
            comp_type: NscObjectType | SurfaceType = (
                getattr(comp, "surf_type") if self.is_seq else getattr(comp, "obj_type")
            )

            common_row_values: list[str | _rich_Text] = [
                str(comp.number) + comp._special_str,
                comp.name,
            ]
            base_row_values = common_row_values + [comp_type.name]
            if not self.is_seq and not _skip_column("ref_object"):
                if ref_obj := comp.ref_object:
                    base_row_values.append(ref_obj.name if ref_obj.has_alias else str(ref_obj.number))
                else:
                    base_row_values.append("-")
            comp_data = comp.getdata()
            for field in base_data_fields:
                if _skip_column(field.name):
                    continue
                value = getattr(comp_data, field.name)
                base_row_values.append(_make_value_text(value, comp, field.name))
            base_table.add_row(*base_row_values, style=row_styler(comp) if row_styler else "")

            if self.is_seq:
                if comp_type == SurfaceType.Standard:
                    continue
            else:
                if comp_type == NscObjectType.NullObject:
                    continue

            try:
                _ = get_surface_class(comp_type) if self.is_seq else get_nsc_object_class(comp_type)  # type: ignore
            except NotImplementedError:
                if are_nyi_warnings_enabled():
                    logger.warning(
                        "Cannot create detailed table for component %s (type: %s) - "
                        "no wrapper class implemented for this component yet.",
                        comp.name,
                        comp_type.name,
                    )
                continue

            detail_data_fields = comp_data.only_class_fields()
            if not detail_data_fields:
                continue

            table = tables.get(comp_type)
            if table is None:
                table = _rich_Table(title=f"{comp_type.name} data in '{self.name}'", **kwargs)
                table.add_column("#", justify="right", no_wrap=True, overflow=overflow)
                table.add_column("Name", justify="right", no_wrap=True, overflow=overflow)
                for field in detail_data_fields:
                    if split := comp_data._split_field_table_columns.get(field.name):
                        value = getattr(comp_data, field.name)
                        headers = split(value) if callable(split) else split
                        for spname, header in headers:
                            if _skip_column(spname):
                                continue
                            table.add_column(_format_rich_table_header(header, value), overflow=overflow)
                    else:
                        if _skip_column(field.name):
                            continue
                        table.add_column(comp_data._format_rich_table_header(field.name), overflow=overflow)
                tables[comp_type] = table

            detail_row_values = common_row_values
            for field in detail_data_fields:
                value = getattr(comp_data, field.name)
                if split := comp_data._split_field_table_columns.get(field.name):
                    headers = split(value) if callable(split) else split
                    for (spname, _), v in zip(headers, value):
                        if _skip_column(spname):
                            continue
                        detail_row_values.append(_make_value_text(v, comp, field.name))
                else:
                    if _skip_column(field.name):
                        continue
                    detail_row_values.append(_make_value_text(value, comp, field.name))
            table.add_row(*detail_row_values, style=row_styler(comp) if row_styler else "")

        if show:
            rich.print(*tables.values())

        return tables  # pyright: ignore[reportReturnType]
