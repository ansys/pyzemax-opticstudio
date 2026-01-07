"""Common optical system wrapper logic for both sequential and non-sequential systems."""

import abc
from collections.abc import Callable
from contextlib import contextmanager
from copy import deepcopy
import logging
import os
from pathlib import Path
from typing import Any, ClassVar, Generic, Iterator, Literal, cast

import numpy as np
from pint.facets.plain import PlainUnit

from .._typing import Self, TypeVar
from ..component import Component, ComponentData
from ..enums.analyses import AnalysisType
from ..env import _TRACE_LOG_LEVEL, logdetail, logtrace
from ..parameter.base import Parameter
from ..sysdata import NscSystemData, SeqSystemData
from ..sysdata.wavelength import Wavelength
from ..utilities._type_aliases import DoubleArrayQuantityTy, DoubleArrayTy, ParameterValueTy
from ..utilities.misc import PrintableBase, classproperty, timed_op
from ..utilities.net import raise_if_disconnected
from ..utilities.strings import indent, quoted
from ..utilities.units import lens_quantity

logger = logging.getLogger(__name__)


T_Component = TypeVar("T_Component", bound=Component)
T_CompData = TypeVar("T_CompData", bound=ComponentData)
T_SysData = TypeVar("T_SysData", SeqSystemData, NscSystemData)


class OpticalSystem(Generic[T_Component, T_CompData, T_SysData], abc.ABC, PrintableBase):
    """Abstract base class for optical systems."""

    _reserved_comp_names: ClassVar[dict[str, str]] = {}

    def __init__(self, TheSystem, name: str):
        """Construct the system."""
        self.__TheSystem = TheSystem
        self.__name = name
        self.__descr: str | None = None

        self._sysdata: T_SysData | None = None
        self._comps: list[T_Component] = []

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
        """Access a component by its name or comment string."""
        if isinstance(key, str):
            if special := self._reserved_comp_names.get(key.casefold()):
                return getattr(self, special)

            try:
                return next(c for c in self if c.name == key or c.comment == key)
            except StopIteration:
                raise KeyError()

        try:
            key = int(key)
        except ValueError:
            raise TypeError(f"Expected key to be of type str | int, but got: {type(key)}")

        return self._comps[self._check_index(key)]

    def __delitem__(self, key: T_Component | str | int):
        """Remove a component from the system."""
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
    def analyses(self) -> Any:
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
        """The project directory if the system is in project directory mode, otherwise None."""
        if self.TheSystem.IsProjectDirectory:
            return self.filepath.parent

    @property
    def system_data(self) -> T_SysData:
        """Get the wrapped system explorer data."""
        return cast(T_SysData, self._sysdata)

    @property
    @abc.abstractmethod
    def tools(self) -> Any:
        """An interface to open and run tools on the optical system."""
        pass

    @property
    @raise_if_disconnected
    def TheSystem(self):
        """A reference to the underlying `IOpticalSystem` object.

        Type: ``ZOSAPI.IOpticalSystem``
        """
        return self.__TheSystem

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

    def _append_component(self, comp: T_Component, key: str | None = None):
        from .. import _SESSION

        self._comps.append(comp)
        if not _SESSION.attempting_connection and logger.isEnabledFor(_TRACE_LOG_LEVEL):
            logtrace(logger, "Appended component (%s) to internal list (size: %d)", comp.description, len(self))
        if key:
            comp.name = key

        return comp

    def _insert_component(self, comp: T_Component, key: str | None = None):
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

        return data

    @abc.abstractmethod
    def append(self, *args, **kwargs) -> T_Component:
        """Append a new component to the end of the optical system."""
        pass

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
            The current status string of the system (if any).
        """
        if status := self.TheSystem.GetCurrentStatus():
            status = str(status).strip()
            logger.warning("System '%s' reported status message: %s", self.name, status)
            return status
        logger.info("System '%s' has no current warning or error status messages.", self.name)
        return None

    def close(self):
        """Close the system."""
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

        off : :class:`pint.Quantity`
            The 3x1 offset vector as a Quantity.

        Raises
        ------
        ex_r : RuntimeError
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

            opsys = zos.primary_system
            comp = next((comp for comp in opsys if predicate(comp)), None)

        Parameters
        ----------
        predicate : Callable[[Component], bool]
            A unary predicate, taking a single :class:`.Component` instance and returning
            a bool value.

        Returns
        -------
        comp : :class:`.Component`
            The component object, or ``None`` if `predicate` was false for all components.

        Raises
        ------
        ex_t : TypeError
            If the given `predicate` is not a callable object.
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
        key : str | int | Callable[[Component], bool]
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

    def get_open_analyses(self, analysis_type: AnalysisType | None = None):
        """Get a list of all open analyses for this optical system.

        Parameters
        ----------
        analysis_type : AnalysisType | None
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

    def get_wavelength(self, key: str | int | Callable[[Wavelength], bool]) -> Wavelength | None:
        """Get the :class:`.Wavelength` object pointed to by key.

        Exactly equivalent to ``opsys.system_data.wavelengths.get(key)``.

        Parameters
        ----------
        key : str | int | Callable[[Wavelength], bool]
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

    def make_copy(self, name: str | None = None) -> "OpticalSystem":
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
        name : str
            Optional name to assign to the copy. If not given, then this will default
            to ``"<opsys.name> Copy <N>"`` where ``opsys`` is this system and ``N`` is
            1 + the number of copies of ``opsys`` already made so far.

        Returns
        -------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem`
            The copy of this system.
        """
        memo = {"custom_copy_name": name}
        copy_sys = deepcopy(self, memo)  # pyright: ignore[reportArgumentType]
        return copy_sys

    @abc.abstractmethod
    def remove(self, comp: T_Component | str | int) -> T_CompData:
        """Remove a component from the optical system."""
        pass

    def reset(self, mode: Literal["nsc", "seq"] | None = None):
        """Clear all data in the system and reset it to a default state.

        Parameters
        ----------
        mode : Literal["nsc", "seq"] | None
            If given, the mode to reset the system to. If ``"nsc"``, the system
            will be reset to non-sequential mode, if ``"seq"``, it will be reset
            to sequential mode. If ``None``, the system will be reset to its
            current mode.

            Default: None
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

    def save(self, filename: str | Path | None = None):
        """Save the current system.

        Parameters
        ----------
        filename : str | Path | None
            The name of the file (if in current working directory), or path to it, to save the system
            to.

            Default: None, such that the current :attr:`.OpticalSystem.filepath` will be used.
        """
        if filename:
            filename = Path(filename).with_suffix(".zmx").resolve()
            if filename.is_file():
                logger.warning("File '%s' already exists, this will be overwritten.", filename)
            func = lambda: self.TheSystem.SaveAs(str(filename))
            mtime = 0.0
        else:
            filename = self.filepath
            func = lambda: self.TheSystem.Save()
            mtime = os.path.getmtime(filename)

        logger.info("Saving the system '%s' to the file: %s", self.name, filename)
        dur, _ = timed_op(func)
        mtime_end = os.path.getmtime(filename)
        if mtime_end > mtime:
            logger.info(f"Save completed in {dur:.3f~#P}")
        else:
            logger.error("Save on system '%s' was unsuccessful!", self.name)

    @contextmanager
    def temp_params(self):
        """Use temporary parameter values in a context-managed scope.

        Any changes to :class:`.Parameter` values, associated with this system, inside the
        context block will be reversed (to their initial values) on exit from the scope.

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
        initial_param_values: dict[Parameter, ParameterValueTy] = {}
        try:
            for surf in self:
                for p in surf.get_params():
                    initial_param_values[p] = p.value

            yield
        finally:
            for p, v in initial_param_values.items():
                # Setting the value may force lens update, so only reset
                # the parameters which were actually changed
                if p.is_enabled and p.value != v:
                    logger.debug("Resetting parameter %s to original value %s", p, v)
                    p.value = v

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
