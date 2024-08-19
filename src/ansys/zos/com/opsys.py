"""Optical system wrapper classes."""

import abc
from collections.abc import Callable
from contextlib import contextmanager
from copy import deepcopy
import logging
import numbers
import os
from pathlib import Path
import warnings

from .enums import SurfaceType
from .enums.apertures import SystemApertureType
from .enums.fields import FieldType
from .parameter.base import Parameter
from .surfaces import Surface, SurfaceData
from .surfaces.tools import wrap_surface
from .sysdata import NsqSystemData, SeqSystemData
from .sysdata.field import Field
from .sysdata.wavelength import Wavelength
from .utilities.com import raise_if_disconnected
from .utilities.misc import get_key, timed_op

logger = logging.getLogger(__name__)


class OpticalSystem(abc.ABC):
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
        from . import _SESSION

        return self.TheSystem.Mode == _SESSION.ZOSAPI.SystemType.Sequential

    @property
    def is_primary(self) -> bool:
        """Whether this optical system is the primary one.

        Equivalent to: ``opsys is zos.primary_system``.
        """
        from . import _SESSION

        return self is _SESSION.zos.primary_system

    @property
    def is_nsq(self):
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
        from . import _SESSION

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
    @abc.abstractmethod
    def system_data(self) -> SeqSystemData | NsqSystemData:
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
        from . import _SESSION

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

            .. python::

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

            .. python::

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
        opsys : :class:`.SeqSystem` | :class:`.NsqSystem`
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
                logger.warn("File '%s' already exists, this will be overwritten.", filename)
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


class SeqSystem(OpticalSystem):
    """A sequential optical system.

    Surfaces can be accessed via the subscript-operator ``[]`` using both list and dict type indexing
    patterns. Passing an integer to this will get the surface by its number (i.e., index) in the underlying
    lens data editor. Alternatively, one can pass a string to access a surface by "alias" or by the comment
    value in the editor. The alias string can be set via this class, using :meth:`.SeqSystem.alias_surface`.
    Some example patterns for getting surfaces follow:

    .. code:: python

        opsys = zos.primary_system

        opsys[3] # gets the 4th surface (index = 3)
        opsys["second lens back surf"] # gets a surface by possible Comment

        # Set an alias name for a surface, in this case the second surface in the system
        opsys.alias_surface("first_lens", 1)
        opsys["first_lens"] # now you can access this with the alias

        # Convenience properties also exist for accessing the key surfaces:
        opsys.object_surface # gets the OBJECT surface
        opsys.stop_surface   # gets the STOP surface
        opsys.image_surface  # gets the IMAGE surface

    This class supports iteration via generator expressions, such that looping over an instance of this
    class will yield each surface object in-turn. This then allows complex filtering and other related
    Pythonic patterns. For example, if you wanted a list of all non-flat surfaces which have positive radius
    of curvature you could simply do:

    .. code:: python

        conc_lenses = [surf for surf in zos.primary_system if surf.radius > 0 and not surf.is_flat]

        # You can also combine with other functions such as sort, e.g. here we can easily get a list of
        # all the surfaces representing gaps between lenses, sorted in order of ascending thickness
        asc_gaps = sorted(
            filter(lambda surf: not surf.has_material, zos.primary_system),
            key=lambda surf: surf.thickness
        )
    """

    __reserved_surf_names = ("object", "stop", "image")

    def __init__(self, TheSystem):
        """Construct the sequential system."""
        super().__init__(TheSystem)
        self._aliases: dict[str, Surface] = {}
        # Keep a cache of Surface objects which will be populated on-demand. This keeps these surface
        # objects alive (required for, e.g., parameter owner references to work properly), but avoids
        # us needing to store a "parallel" list of all surfaces on which we would need to do book-keeping.
        self.__surface_cache: list[Surface] = []

        self.__sysdata = SeqSystemData(self.TheSystem.SystemData, self)

    def __getitem__(self, key: str | int) -> Surface:
        """Access a surface by its LDE number, aliased name, or comment."""
        if isinstance(key, str):
            key_cf = key.casefold()
            if key_cf == "object":
                return self.object_surface
            if key_cf == "stop":
                return self.stop_surface
            if key_cf == "image":
                return self.image_surface

            if sk := self._aliases.get(key):
                return sk

            try:
                return next(filter(lambda s: s.comment == key, self))
            except StopIteration:
                raise KeyError(
                    f"Could not find any surface with alias / comment '{key}' in system '{self.name}'"
                )

        try:
            key = int(key)
        except ValueError:
            raise TypeError(f"Expected key to be of type str | int, but got: {type(key)}")

        if key < 0 or key >= self.num_surfaces:
            raise ValueError(f"Index {key} is not in surface range [0, {self.num_surfaces})")

        if cached_surf := next((surf for surf in self.__surface_cache if surf.number == key), None):
            return cached_surf

        surf = wrap_surface(self.LDE.GetSurfaceAt(key), self)
        self.__surface_cache.append(surf)
        return surf

    def __delitem__(self, key: str | int):
        """Remove a surface from the system by its LDE number, aliased name, or comment."""
        self.remove_surface(self[key])

    def __iter__(self):
        """Enable iterable support via a generator over all surfaces."""
        for i in range(self.num_surfaces):
            yield self[i]

    def __reversed__(self):
        """Enable iterable support via a generator over all surfaces in reverse order."""
        for i in range(self.num_surfaces - 1, -1, -1):
            yield self[i]

    def __len__(self) -> int:
        """Get the number of surfaces in the system."""
        return self.num_surfaces

    def __str__(self) -> str:
        """Make a string representation of all surfaces in the system, in order."""
        s = super().__str__()
        for surf in self:
            s += "\n\n"
            # Check if this surface has an alias name...
            if alias := get_key(self._aliases, lambda s: s.number == surf.number):
                # ... and prepend it in ["<alias>"] format if so
                s += f'["{alias}"] '
            s += str(surf)
        return s

    @property
    def analyses(self):
        """An interface to open and run sequential analyses on the optical system."""
        from .analyses import SeqSystemAnalyses

        return SeqSystemAnalyses(self)

    @property
    def aperture_type(self) -> SystemApertureType:
        """Get and set the aperture type definition for this system.

        This is a short-hand for :attr:`.SystemAperture.aper_type`, which is
        accessed in long-form via ``opsys.system_data.aperture.aper_type``.
        """
        return self.system_data.aperture.aper_type

    @aperture_type.setter
    def aperture_type(self, value: SystemApertureType | str):
        self.system_data.aperture.aper_type = value

    @property
    def aperture_value(self) -> float:
        """Get and set the system aperture value for this system.

        This is a short-hand for :attr:`.SystemAperture.value`, which is
        accessed in long-form via ``opsys.system_data.aperture.value``.
        """
        return self.system_data.aperture.value

    @aperture_value.setter
    def aperture_value(self, value: float):
        self.system_data.aperture.value = value

    @property
    def field_type(self) -> FieldType:
        """Get and set the field type definition used by all fields in this system.

        This is a short-hand for :attr:`.SystemFields.field_type`, which is
        accessed in long-form via ``opsys.system_data.fields.field_type``.
        """
        return self.system_data.fields.field_type

    @field_type.setter
    def field_type(self, value: FieldType | str):
        self.system_data.fields.field_type = value

    @property
    def image_surface(self) -> Surface:
        """Get the Image surface."""
        return self[self.num_surfaces - 1]

    @property
    def last_surface(self) -> Surface:
        """Get the surface immediately before the Image surface."""
        return self[self.num_surfaces - 2]

    @property
    def num_surfaces(self) -> int:
        """Number of surfaces in the system."""
        return int(self.LDE.NumberOfSurfaces)

    @property
    def object_surface(self) -> Surface:
        """Get the Object surface."""
        return self[0]

    @property
    def stop_surface(self) -> Surface | None:
        """Get the Stop surface."""
        return next(filter(lambda s: s.is_stop, self), None)

    @property
    def system_data(self) -> SeqSystemData:
        """Get the wrapped system explorer data."""
        return self.__sysdata

    @property
    def tools(self):
        """An interface to open and run sequential tools on the optical system."""
        raise NotImplementedError()

    @property
    @raise_if_disconnected
    def LDE(self):
        """The underlying Lens Data Editor object.

        Type: ``ZOSAPI.Editors.LDE.ILensDataEditor``
        """
        return self.TheSystem.LDE

    @staticmethod
    def _change_LDERow_type(LDERow, surf_type: SurfaceType):
        if surf_type.value != int(LDERow.Type):
            LDERow.ChangeType(LDERow.GetSurfaceTypeSettings(type(LDERow.Type)(surf_type.value)))

    def add_surface(
        self,
        surf_type: SurfaceType | str = None,
        data: SurfaceData = None,
        key: str = None,
        **kwargs,
    ):
        """Append a new surface at the end of the optical system.

        If neither `surf_type` nor `data` are specified, then the surface type of the added
        surface will default to a :class:`.Standard` surface.

        Parameters
        ----------
        surf_type : :class:`.SurfaceType` | str
            Optional type of surface to add. Use this alongside the relevant `kwargs` to
            add a specific surface.

        data : :class:`.SurfaceData`
            Optional surface specific data. Specifying this will change the added surface
            type to correspond to the type associated with the surface data. This is an
            alternative to giving `surf_type` and `kwargs`.

        key : str, optional
            Optional alias / key to assign to the surface.

        kwargs : Keyword Arguments
            Keyword arguments to use alongside the specified `surf_type` for setting
            surface specific data for the added surface.

        Returns
        -------
        surface : :class:`.Surface`
            The surface which was added.

        Examples
        --------
        Add a Standard surface with default values:

        .. code:: python

            surf = opsys.add_surface()

            # giving a key will also automatically alias the new surface:
            opsys.add_surface(key="S")
            surf = opsys["S"]

        Add a Standard surface with radius and thickness overridden:

        .. code:: python

            # 1. via kwargs:
            surf = opsys.add_surface(radius=10, thickness=2.5)
            # 2. via Data object (can be more convenient as the <Type>Data classes
            #    implicitly "know" what fields the surface has, so will auto-complete):
            surf = opsys.add_surface(data=pyzos.surfaces.StandardData(radius=10, thickness=2.5))

            # can also specify appropriate units for any parameter:
            surf = opsys.add_surface(radius="5.5 cm", thickness="1 in")

        Add a surface with the same data (a copy) of an existing surface:

        .. code:: python

            # here "S_front" is an alias to an existing surface in the system
            surf = opsys.add_surface(data=opsys["S_front"].getdata())

        For all of the above, one can also easily modify the added surface after
        it has been appended to the system:

        .. code:: python

            surf = opsys.add_surface()
            surf.radius = -33
            surf.conic = 0.1
        """
        if surf_type and data:
            raise ValueError("Cannot specify both 'surf_type' and 'data'!")
        surf_type = surf_type or (data.surf_type if data else None)

        LDERow = self.LDE.AddSurface()
        if surf_type:
            if isinstance(surf_type, str):
                surf_type = getattr(SurfaceType, surf_type)
            self._change_LDERow_type(LDERow, surf_type)

        surf_type = surf_type or SurfaceType.Standard
        logger.info("Added a new %s surface at the end of system '%s'", surf_type.name, self.name)
        surf = wrap_surface(LDERow, self).setdata(data, **kwargs)
        self.__surface_cache.append(surf)
        if key:
            self.alias_surface(key, surf)

        return surf

    def alias_surface(self, key: str, surface: Surface | int):
        """Set an alias / key for the specified surface.

        This method enables convenient access to any surface via a dict-like
        interface to this class.

        Parameters
        ----------
        key : str
            Alias name to use as a key for looking up the surface in the future.

        surface : :class:`.Surface` | int
            The surface, or number of the surface, to associate with the key.

        Examples
        --------
        Alias the first non-flat surface:

        .. code:: python

            opsys.alias("first_lens", opsys.find(lambda surf: not surf.is_flat))
            # can now access this surface with:
            fl_surf = opsys["first_lens"]
            # or
            fl_surf = opsys.get("first_lens")
        """
        if key.casefold() in self.__reserved_surf_names:
            raise ValueError(
                "Cannot use any of the following reserved names for surface "
                f"aliases: {', '.join(self.__reserved_surf_names)}"
            )

        if isinstance(surface, numbers.Integral):
            if surface < 0 or surface >= self.num_surfaces:
                raise ValueError(
                    f"Surface number {surface} is not in range [0, {self.num_surfaces})"
                )

            surface = self[surface]

        if surf := self._aliases.get(key):
            warnings.warn(
                f"Key '{key}' currently aliases surface number {surf.number}, "
                f"replacing this with surface number {surface.number}."
            )

        self._aliases[key] = surface
        logger.info(
            "Surface number %d can now be aliased with: '%s' in system '%s'",
            surface.number,
            key,
            self.name,
        )

    def clear_aliases(self):
        """Remove all surface aliases."""
        self._aliases.clear()

    def find(self, predicate: Callable[[Surface], bool]) -> Surface | None:
        """Find the first surface for which the unary `predicate` returns true.

        This is functionally equivalent to:

        .. code:: python

            opsys = zos.primary_system
            surf = next((surf for surf in opsys if predicate(surf)), None)

        Parameters
        ----------
        predicate : Callable[[Surface], bool]
            A unary predicate, taking a single :class:`.Surface` instance and returning
            a bool value.

        Returns
        -------
        surface : :class:`.Surface`
            The surface object, or ``None`` if `predicate` was false for all surfaces.

        Examples
        --------
        Find the first non-flat surface:

        .. code:: python

            first_lens = opsys.find(lambda surf: not surf.is_flat)

        Get the first surface which is not a Standard surface:

        .. code:: python

            first_non_std = opsys.find(lambda surf: surf.surf_type != pyzos.SurfaceType.Standard)

        First surface with a positive radius of curvature, which has an applied material:

        .. code:: python

            surf = opsys.find(lambda surf: surf.radius.value > 0 and surf.has_material)
        """
        if not callable(predicate):
            raise TypeError(
                "The predicate must be a unary function taking Surface and returning bool"
            )

        return next(filter(predicate, self), None)

    def get(self, key: str | int | Callable[[Surface], bool]) -> Surface | None:
        """Get a surface by its alias, number, comment, or by a unary predicate.

        This is an alternative to using the ``[]`` operator, where (like a dict) this method
        will return ``None`` if `key` is invalid rather than raising an exception.

        Parameters
        ----------
        key : str | int | Callable[[Surface], bool]
            The alias name, surface number, surface comment, or a unary predicate. If the latter
            is used, the function call will be equivalent to :meth:`.SeqSystem.find`.

        Returns
        -------
        surface : :class:`.Surface`
            The surface object, or ``None`` if `key` was invalid.
        """
        if callable(key):
            return self.find(key)
        try:
            return self[key]
        except:
            return None

    def get_field(self, key: str | int | Callable[[Field], bool]) -> Field | None:
        """Get the :class:`.Field` object pointed to by key.

        Exactly equivalent to ``opsys.system_data.fields.get(key)``.

        Parameters
        ----------
        key : str | int | Callable[[Field], bool]
            The alias name, field number, or a unary predicate. If the latter is used, this
            function must take a single :class:`.Field` instance and return a bool - the
            result is such that the first field for which this predicate is true is returned.

        Returns
        -------
        field : :class:`.Field`
            The field object, or ``None`` if `key` was invalid.
        """
        return self.system_data.fields.get(key)

    def insert_surface(
        self,
        index: int,
        surf_type: SurfaceType | str = None,
        data: SurfaceData = None,
        key: str = None,
        **kwargs,
    ):
        """Insert a new surface at the specified index of the optical system.

        If neither `surf_type` nor `data` are specified, then the surface type of the inserted
        surface will default to a :class:`.Standard` surface.

        Parameters
        ----------
        index : int
            Surface number at which to insert the new surface.

        surf_type : :class:`.SurfaceType` | str
            Optional type of surface to add. Use this alongside the relevant `kwargs` to
            add a specific surface.

        data : :class:`.SurfaceData`
            Optional surface specific data. Specifying this will change the inserted surface
            type to correspond to the type associated with the surface data.

        key : str, optional
            Optional alias / key to assign to the surface.

        kwargs : Keyword Arguments
            Keyword arguments to use alongside the specified `surf_type` for setting
            surface specific data for the added surface.

        Returns
        -------
        surface : :class:`.Surface`
            The surface which was inserted.
        """
        if index < 0 or index >= self.num_surfaces:
            raise ValueError(f"Index {index} is not in surface range [0, {self.num_surfaces})")

        if surf_type and data:
            raise ValueError("Cannot specify both 'surf_type' and 'data'!")
        surf_type = surf_type or (data.surf_type if data else None)

        LDERow = self.LDE.InsertNewSurfaceAt(index)
        if surf_type:
            if isinstance(surf_type, str):
                surf_type = getattr(SurfaceType, surf_type)
            self._change_LDERow_type(LDERow, surf_type)

        surf_type = surf_type or SurfaceType.Standard
        logger.info(
            "Inserted a new %s surface at index %d of system '%s'", surf_type.name, index, self.name
        )
        surf = wrap_surface(LDERow, self).setdata(data, **kwargs)
        self.__surface_cache.append(surf)
        if key:
            self.alias_surface(key, surf)

        return surf

    def remove_surface(self, surface: Surface | int) -> SurfaceData:
        """Remove a surface from the system.

        .. hint::

            You can also use the ``del`` statement on the system to remove a surface. For
            example:

            .. code:: python

                del opsys[5]
                # is equivalent to
                opsys.remove_surface(5)

                del opsys["rear"]
                # is equivalent to
                opsys.remove_surface(opsys["rear"])

        Parameters
        ----------
        surface : :class:`.Surface` | int
            The surface, or number of the surface, to remove.

        Returns
        -------
        data : :class:`.SurfaceData`
            The data associated with the removed surface if it was removed
            successfully, otherwise None.
        """
        if isinstance(surface, Surface):
            surface = surface.number

        if surface < 0 or surface >= self.num_surfaces:
            raise ValueError(f"Surface number {surface} is not in range [0, {self.num_surfaces})")

        while k := get_key(self._aliases, lambda s: s.number == surface):
            self._aliases.pop(k)

        self.__surface_cache.remove(
            next((surf for surf in self.__surface_cache if surf.number == surface))
        )

        data = self[surface].getdata()
        return data if self.LDE.RemoveSurfaceAt(surface) else None

    # TODO (sjr) This can probably be moved to the base OpticalSystem class once NsqSystem
    #            is developed further. Will need to make sure to be consistent with how
    #            stuff is implemented in NsqSystem.
    @contextmanager
    def temp_params(self):
        """Use temporary parameter values in a context-managed scope.

        Any changes to :class:`.Parameter` values, associated with this system, inside the
        context block will be reversed (to their initial values) on exit from the scope.

        Examples
        --------
        Temporarily change the radius of a lens, and the thickness of another:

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


# TODO (sjr) This is just barebones atm, obviously lots to do here but will wait until SeqSystem is
#            mostly done as will likely have a better idea of how NsqSystem can be implemented then.
class NsqSystem(OpticalSystem):
    """A non-sequential optical system."""

    def __init__(self, TheSystem):
        """Construct the non-sequential optical system."""
        super().__init__(TheSystem)

        self.__sysdata = NsqSystemData(self.TheSystem.SystemData, self)

    def __len__(self) -> int:
        """Get the number of NSC objects in the system."""
        return self.num_objects

    @property
    def analyses(self):
        """An interface to open and run non-sequential analyses on the optical system."""
        from .analyses import NscSystemAnalyses

        return NscSystemAnalyses(self)

    @property
    def num_objects(self):
        """Number of NSC objects in the system."""
        return int(self.NCE.NumberOfObjects)

    @property
    def system_data(self) -> NsqSystemData:
        """Get the wrapped system explorer data."""
        return self.__sysdata

    @property
    def tools(self):
        """An interface to open and run non-sequential tools on the optical system."""
        from .tools import NscSystemTools

        return NscSystemTools(self)

    @property
    @raise_if_disconnected
    def NCE(self):
        """The underlying Non-Sequential Component Editor object.

        Type: ``ZOSAPI.Editors.NCE.INonSeqEditor``
        """
        return self.TheSystem.NCE
