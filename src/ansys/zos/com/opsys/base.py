"""Common optical system wrapper logic for both sequential and non-sequential systems."""

import abc
from collections.abc import Callable
from contextlib import contextmanager
from copy import deepcopy
import logging
import os
from pathlib import Path
import warnings

from ..parameter.base import Parameter
from ..sysdata import NscSystemData, SeqSystemData
from ..sysdata.wavelength import Wavelength
from ..utilities.com import raise_if_disconnected
from ..utilities.misc import PrintableBase, timed_op

logger = logging.getLogger(__name__)


class OpticalSystem(abc.ABC, PrintableBase):
    """Abstract base class for optical systems."""

    def __init__(self, TheSystem):
        """Construct the system."""
        self.__TheSystem = TheSystem
        self.__ncopies: int = 0
        self._making_copy: bool = False
        self.__closed: str = None

    def __enter__(self):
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
        copy_sys = type(self)(self.TheSystem.CopySystem())
        copy_sys._making_copy = True
        self.__ncopies += 1
        copy_sys.name = f"{self.name} Copy {self.__ncopies}"
        logger.info("Created optical system copy: %s", copy_sys.name)
        memo[id(self)] = copy_sys
        # TODO (sjr) Handle the copying of all aliases, including in the SystemData
        #            objects. Could be quite tricky.
        logger.warning(
            "Copying of aliases has not yet been implemented. The copied system "
            "will, currently, have no aliases defined."
        )
        copy_sys._making_copy = False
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
        special = "(Primary) " if self.is_primary else ""
        stype = "Sequential" if self.is_seq else "Non-sequential"
        holds = "surfaces" if self.is_seq else "objects"
        return f"{special}{stype} system '{self.name}', {len(self)} {holds}"

    @property
    @abc.abstractmethod
    def analyses(self):
        """An interface to open and run analyses on the optical system."""
        pass

    @property
    def filepath(self):
        """Path to the current file associated with the optical system."""
        return Path(self.TheSystem.SystemFile)

    @property
    def is_seq(self):
        """Whether the system is in sequential mode."""
        from .. import _SESSION

        return self.TheSystem.Mode == _SESSION.ZOSAPI.SystemType.Sequential

    @property
    def is_primary(self) -> bool:
        """Whether this optical system is the primary one.

        Equivalent to: ``opsys is zos.primary_system``.
        """
        from .. import _SESSION

        return self is _SESSION.zos.primary_system

    @property
    def is_nsc(self):
        """Whether the system is in non-sequential mode."""
        return not self.is_seq

    @property
    def lens_units(self):
        """Get and set the lens units used by this system.

        This is a short-hand for :attr:`.SystemUnits.lens_units`, which is
        accessed in long-form via ``opsys.system_data.units.lens_units``.
        """
        return self.system_data.units.lens_units

    @lens_units.setter
    def lens_units(self, value):
        self.system_data.units.lens_units = value

    @property
    def name(self) -> str:
        """Name of the optical system.

        This can be used to access any open optical system through :meth:`.ZOS.get_system`.
        """
        return str(self.TheSystem.SystemName)

    @name.setter
    def name(self, value: str):
        from .. import _SESSION

        curr_name = self.name
        new_name = str(value)
        if not new_name:
            raise ValueError("System name must not be an empty string.")
        if new_name == curr_name:
            warnings.warn(f"System is already named '{curr_name}', doing nothing")
        else:
            systems = _SESSION.zos._systems

            if exist_sys := systems.get(new_name):
                if exist_sys is not self:
                    raise ValueError(
                        f"A system named '{new_name}' already exists, system names must be unique"
                    )

            if not self._making_copy and curr_name in systems:
                refreshed_systems = {}
                for name, system in systems.items():
                    if name == curr_name:
                        refreshed_systems[new_name] = system
                    else:
                        refreshed_systems[name] = system
                _SESSION.zos._systems = refreshed_systems
            else:
                systems[new_name] = self

            self.TheSystem.SystemName = new_name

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
    @abc.abstractmethod
    def system_data(self) -> SeqSystemData | NscSystemData:
        """Get the wrapped system explorer data."""
        pass

    @property
    @abc.abstractmethod
    def tools(self):
        """An interface to open and run tools on the optical system."""
        pass

    @property
    @raise_if_disconnected
    def TheSystem(self):
        """A reference to the underlying `IOpticalSystem` object.

        Type: ``ZOSAPI.IOpticalSystem``
        """
        return self.__TheSystem

    def close(self):
        """Close the system."""
        from .. import _SESSION

        if self.is_primary:
            raise RuntimeError("Closing the primary system is not permitted.")

        name = self.name
        if self.TheSystem.Close(False):
            self.__closed = name
            del _SESSION.zos._systems[name]
        else:
            raise RuntimeError(f"Attempt to close system '{name}' failed.")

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

    def make_copy(self, name: str = None):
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
                        if surf.surf_type == pyzos.SurfaceType.Standard:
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
        copy_sys = deepcopy(self)
        if name:
            copy_sys.name = name
            logger.info("Optical system copy name updated to: %s", copy_sys.name)

        return copy_sys

    def save(self, filename: str | Path = None):
        """Save the current system.

        Parameters
        ----------
        filename : str | Path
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
        initial_param_values: dict[Parameter] = {}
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
