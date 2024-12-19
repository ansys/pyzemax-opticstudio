"""Sequential optical system wrapper class and associated logic."""

from collections.abc import Callable
from dataclasses import dataclass
import logging
import numbers
from typing import Literal
import warnings

import numpy as np
import rich
from rich import box as _rich_Box
from rich.table import Table as _rich_Table
from rich.text import Text as _rich_Text

from .. import Quantity
from ..enums import SurfaceType
from ..enums.apertures import SystemApertureType
from ..enums.fields import FieldType
from ..surfaces import Surface, SurfaceData
from ..surfaces.tools import wrap_surface
from ..sysdata import SeqSystemData
from ..sysdata.field import Field
from ..utilities.com import raise_if_disconnected
from ..utilities.data import BaseFrozenData
from ..utilities.misc import classproperty, get_key
from ..utilities.units import lens_quantity, to_quantity
from .base import OpticalSystem

logger = logging.getLogger(__name__)


_ADD_REMOVE_WARNING_MSG = (
    "There are currently known limitations when adding / inserting / removing surfaces "
    "via PyZemax. You may find that Surface objects which you previously cached will not "
    "be updated correctly, and aliases may point to a different Surface than the one "
    "which was previously set. This warning will be removed once these issues are resolved."
)


@dataclass(frozen=True)
class SeqFirstOrderData(BaseFrozenData):
    """First order data describing a sequential lens system."""

    efl: Quantity
    parax_wfnum: float
    real_wfnum: float
    parax_im_height: Quantity
    parax_magnif: float

    _name_formatter = {
        **BaseFrozenData._name_formatter,
        "efl": "Estimated Focal Length",
        "parax_wfnum": "Paraxial Working f#",
        "real_wfnum": "Real Working f#",
        "parax_im_height": "Paraxial Image Height",
        "parax_magnif": "Paraxial Magnification",
    }


class SeqSystem(OpticalSystem):
    """A sequential optical system.

    Surfaces can be accessed via dict-like lookup, specifying either an integer (for surface number) or
    a string (for an alias to the surface). The alias string for a surface can be set via this class, using
    :meth:`.SeqSystem.alias_surface`. Some example patterns for getting surfaces follow:

    .. code:: python

        opsys: zmx.typing.SeqSystem = zos.primary_system

        opsys[3] # gets the 4th surface (index = 3)
        opsys["second lens back surf"] # gets a surface by possible Comment Cell string

        # Set an alias name for a surface, in this case the second surface in the system
        opsys.alias_surface("first_lens", 1)
        opsys["first_lens"] # now you can access this with the alias

        # Convenience properties also exist for accessing the key surfaces:
        opsys.object_surface # gets the OBJECT surface
        opsys.stop_surface   # gets the STOP surface
        opsys.image_surface  # gets the IMAGE surface

    This class supports iteration via generator expressions, such that looping over an instance of this
    class will yield each surface object in-turn (in the order in which they are defined in the underlying
    LDE). This then allows complex filtering and other related Pythonic patterns. For example, if you wanted
    a list of all non-flat surfaces which have positive radius of curvature you could simply do:

    .. code:: python

        conc_lenses = [surf for surf in zos.primary_system if surf.radius > 0 and not surf.is_flat]

    You can also combine with other functions such as sort, e.g. here we can easily get a list of
    all the surfaces representing gaps between lenses, sorted in order of ascending thickness:

    .. code:: python

        asc_gaps = sorted(
            filter(lambda surf: not surf.has_material, zos.primary_system),
            key=lambda surf: surf.thickness.value
        )
    """

    __reserved_surf_names = ("object", "stop", "image")

    def __init__(self, TheSystem):
        """Construct the sequential system."""
        super().__init__(TheSystem)
        self._aliases: dict[str, Surface] = {}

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

        LDERow = self.LDE.GetSurfaceAt(key)
        if LDERow is None:
            raise RuntimeError(f"Could not retrieve LDE Row number: {key}")

        return wrap_surface(LDERow, self)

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
        s += f"\n\n" + str(self.first_order_data)
        for surf in self:
            s += "\n\n"
            # Check if this surface has an alias name...
            if alias := get_key(self._aliases, lambda s: s.number == surf.number):
                # ... and prepend it in ["<alias>"] format if so
                s += f'["{alias}"] '
            s += str(surf)
        return s

    def _ipython_key_completions_(self):
        return tuple(self._aliases.keys()) + self.__reserved_surf_names

    @property
    def analyses(self):
        """An interface to open and run sequential analyses on the optical system."""
        from ..analyses import SeqSystemAnalyses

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
    def first_order_data(self) -> SeqFirstOrderData:
        """First order data associated with the system."""
        efl, pwfn, rwfn, pih, pm = self.LDE.GetFirstOrderData()
        return SeqFirstOrderData(
            efl=lens_quantity(efl, opsys=self),
            parax_wfnum=pwfn,
            real_wfnum=rwfn,
            parax_im_height=lens_quantity(pih, opsys=self),
            parax_magnif=pm,
        )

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

    @classproperty
    def reserved_aliases(cls):
        """Reserved names for surfaces, these cannot be used as custom aliases."""
        return cls.__reserved_surf_names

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
            prev_type = SurfaceType(int(LDERow.Type))
            LDERow.ChangeType(LDERow.GetSurfaceTypeSettings(type(LDERow.Type)(surf_type.value)))
            logger.trace(
                "Changed LDERow number %d from %s -> %s",
                LDERow.SurfaceNumber,
                prev_type.name,
                surf_type.name,
            )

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

        Raises
        ------
        ex_v : ValueError
            If both `surf_type` and `data` are given as not-None arguments.

        ex_r : RuntimeError
            If the surface could not be added via the underlying ZOS-API.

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
            surf = opsys.add_surface(data=zmx.surfaces.StandardData(radius=10, thickness=2.5))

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

        if surf_type:
            if isinstance(surf_type, str):
                surf_type = getattr(SurfaceType, surf_type)
        else:
            surf_type = data.surf_type if data else SurfaceType.Standard

        LDERow = self.LDE.AddSurface()
        if LDERow is None:
            raise RuntimeError(f"Failed to add {surf_type.name} surface to system '{self.name}'")

        logger.warning(_ADD_REMOVE_WARNING_MSG)

        logger.trace("Added LDERow object to system '%s'", self.name)
        self._change_LDERow_type(LDERow, surf_type)

        surf = wrap_surface(LDERow, self).setdata(data, **kwargs)
        logger.info("Added a new %s surface at the end of system '%s'", surf_type.name, self.name)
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

        Raises
        ------
        ex_v : ValueError
            If `key` is one of the reserved surface names.

            If `surface` is a number which is not in the expected range.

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

    def construct_global_matrix(self, key: str | int) -> tuple[np.ndarray[float], Quantity]:
        """Make the rotation matrix and offset vector for converting to global coordinates at a surface.

        Parameters
        ----------
        key : str | int
            The surface alias name, surface number, or surface comment.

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
        surf = self[key]

        flag, R11, R12, R13, R21, R22, R23, R31, R32, R33, x, y, z = self.LDE.GetGlobalMatrix(
            surf.number
        )
        if not flag:
            raise RuntimeError(f"Failed to retrieve global matrix for surface number {surf.number}")

        return (
            np.array([[R11, R12, R13], [R21, R22, R23], [R31, R32, R33]]),
            lens_quantity(np.array([x, y, z]), opsys=self),
        )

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

        Raises
        ------
        ex_t : TypeError
            If the given `predicate` is not a callable object.

        Examples
        --------
        Find the first non-flat surface:

        .. code:: python

            first_lens = opsys.find(lambda surf: not surf.is_flat)

        Get the first surface which is not a Standard surface:

        .. code:: python

            first_non_std = opsys.find(lambda surf: surf.surf_type != zmx.SurfaceType.Standard)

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

        Raises
        ------
        ex_v : ValueError
            If `index` is a number which is not in the expected range.

            If both `surf_type` and `data` are given as not-None arguments.

        ex_r : RuntimeError
            If the surface could not be inserted via the underlying ZOS-API.
        """
        if index < 0 or index >= self.num_surfaces:
            raise ValueError(f"Index {index} is not in surface range [0, {self.num_surfaces})")

        if surf_type and data:
            raise ValueError("Cannot specify both 'surf_type' and 'data'!")

        if surf_type:
            if isinstance(surf_type, str):
                surf_type = getattr(SurfaceType, surf_type)
        else:
            surf_type = data.surf_type if data else SurfaceType.Standard

        LDERow = self.LDE.InsertNewSurfaceAt(index)
        if LDERow is None:
            raise RuntimeError(
                f"Failed to insert {surf_type.name} surface at index {index} of system '{self.name}'",
            )

        logger.warning(_ADD_REMOVE_WARNING_MSG)

        logger.trace(
            "Inserted LDERow object at index %d of system '%s'",
            index,
            self.name,
        )
        self._change_LDERow_type(LDERow, surf_type)

        surf = wrap_surface(LDERow, self).setdata(data, **kwargs)
        logger.info(
            "Inserted a new %s surface at index %d of system '%s'", surf_type.name, index, self.name
        )
        if key:
            self.alias_surface(key, surf)

        return surf

    def make_focal(self, focal_length: float | Quantity | str):
        """Scale the lens system to the desired focal length.

        Parameters
        ----------
        focal_length : :class:`pint.Quantity` | float | str
            The desired focal length.

        Raises
        ------
        ex_r : RuntimeError
            If the execution of the Make Focal tool failed.
        """
        from .. import _SESSION

        focal_length = lens_quantity(focal_length, opsys=self).m
        status = self.LDE.RunTool_MakeFocal(focal_length)
        if status and status.ErrorCode != _SESSION.ZOSAPI.Analysis.ErrorType.Success:
            raise RuntimeError(
                f"Execution of Make Focal tool, on system '{self.name}', "
                f"failed with message: {status.Text}"
            )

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
            A copy of the data associated with the removed surface.

        Raises
        ------
        ex_v : ValueError
            If `surface` is a number which is not in the expected range.

        ex_r : RuntimeError
            If the surface could not be removed via the underlying ZOS-API.
        """
        if isinstance(surface, Surface):
            surface = surface.number

        if surface < 0 or surface >= self.num_surfaces:
            raise ValueError(f"Surface number {surface} is not in range [0, {self.num_surfaces})")

        while k := get_key(self._aliases, lambda s: s.number == surface):
            self._aliases.pop(k)

        data = self[surface].getdata()
        if not self.LDE.RemoveSurfaceAt(surface):
            raise RuntimeError(
                f"Failed to remove surface number {surface} from system '{self.name}'"
            )

        logger.warning(_ADD_REMOVE_WARNING_MSG)

        logger.info("Removed surface number %d from system '%s'", surface, self.name)
        return data

    def transform_elements(
        self,
        first: Surface | int,
        last: Surface | int,
        order: Literal["decenter_tilt", "tilt_decenter"] = "decenter_tilt",
        global_coords: bool = False,
        dec_x: Quantity | float | str = 0,
        dec_y: Quantity | float | str = 0,
        tilt_x: Quantity | float | str = 0,
        tilt_y: Quantity | float | str = 0,
        tilt_z: Quantity | float | str = 0,
        pivot_x: Quantity | float | str = 0,
        pivot_y: Quantity | float | str = 0,
        pivot_z: Quantity | float | str = 0,
    ):
        """Apply coordinate transformations to a range of surfaces via the Tilt/Decenter Element tool.

        Parameters
        ----------
        first : :class:`.Surface` | int
            First surface in range to transform.

        last : :class:`.Surface` | int
            Last surface in range to transform.

        order : Literal["decenter_tilt", "tilt_decenter"]
            Order of coordinate transformation operations.

            Default: "decenter_tilt", such that decenter is applied first then tilt.

        global_coords : bool
            Whether to use global coordinates.

            Default: False

        dec_x : :class:`pint.Quantity` | float | str
            Decenter in x-direction.

            Default: 0

        dec_y : :class:`pint.Quantity` | float | str
            Decenter in y-direction.

            Default: 0

        tilt_x : :class:`pint.Quantity` | float | str
            Tilt angle about the x-axis.

            Default: 0

        tilt_y : :class:`pint.Quantity` | float | str
            Tilt angle about the y-axis.

            Default: 0

        tilt_z : :class:`pint.Quantity` | float | str
            Tilt angle about the z-axis.

            Default: 0

        pivot_x : :class:`pint.Quantity` | float | str
            Point of rotation x-coordinate (either local or global depending on `global_coords`).

            Default: 0

        pivot_y : :class:`pint.Quantity` | float | str
            Point of rotation y-coordinate (either local or global depending on `global_coords`).

            Default: 0

        pivot_z : :class:`pint.Quantity` | float | str
            Point of rotation z-coordinate (either local or global depending on `global_coords`).

            Default: 0
        """
        from .. import _SESSION

        if isinstance(first, Surface):
            first = first.number
        if isinstance(last, Surface):
            last = last.number

        # TODO (sjr) Error handling of invalid first, last numbers

        match order:
            case "decenter_tilt":
                order_type = _SESSION.ZOSAPI.Editors.LDE.TiltDecenterOrderType.Decenter_Tilt
            case "tilt_decenter":
                order_type = _SESSION.ZOSAPI.Editors.LDE.TiltDecenterOrderType.Tilt_Decenter
            case _:
                raise ValueError(
                    f"Expected order to be either 'decenter_tilt' or 'tilt_decenter', but got {order}"
                )

        ToolSettings = self.LDE.GetTool_TiltDecenterElements()
        ToolSettings.FirstSurface = first
        ToolSettings.LastSurface = last
        ToolSettings.Order = order_type
        ToolSettings.GlobalCoordinates = global_coords
        ToolSettings.DecenterX = lens_quantity(dec_x, opsys=self).m
        ToolSettings.DecenterY = lens_quantity(dec_y, opsys=self).m
        ToolSettings.TiltX = to_quantity(tilt_x, "deg").m
        ToolSettings.TiltY = to_quantity(tilt_y, "deg").m
        ToolSettings.TiltZ = to_quantity(tilt_z, "deg").m
        ToolSettings.PivotX = lens_quantity(pivot_x, opsys=self).m
        ToolSettings.PivotY = lens_quantity(pivot_y, opsys=self).m
        ToolSettings.PivotZ = lens_quantity(pivot_z, opsys=self).m

        status = self.LDE.RunTool_TiltDecenterElements(ToolSettings)
        if status and status.ErrorCode != _SESSION.ZOSAPI.Analysis.ErrorType.Success:
            raise RuntimeError(
                f"Execution of Tilt/Decenter Element tool, on system '{self.name}', "
                f"failed with message: {status.Text}"
            )

    def tabulate(
        self,
        surf_type: SurfaceType | str = SurfaceType.Standard,
        sort_by: Literal["radius", "thickness", "clear_sdia", "mech_sdia", "conic"] = None,
        show: bool = True,
        double_fmt=".3f",
        **kwargs,
    ):
        """Construct a table of the surface data.

        Parameters
        ----------
        surf_type : :class:`.SurfaceType` | str
            The type of surface data to tabulate.

            Default: `SurfaceType.Standard`

        sort_by : str | None
            An optional attribute by which to sort the table data.

            Default: None, such that the order is the same as the underlying LDE order.

        show : bool
            Whether to display the generated table via a :func:`rich.print` call.

            Default: True

        double_fmt : str
            The format specifier for displaying floating point values in the table.

            Default: ``".3f"``

        kwargs: Keyword Arguments
            Arguments to forward to the :class:`rich.table.Table` constructor.

        Returns
        -------
        table : :class:`rich.table.Table`
            The generated table.
        """
        import matplotlib.cm as cm

        if surf_type != SurfaceType.Standard:
            raise NotImplementedError()

        kwargs.setdefault("box", _rich_Box.SIMPLE)
        kwargs.setdefault("leading", 1)

        lu = self.lens_units

        table = _rich_Table(title=f"{surf_type.name} data in '{self.name}'", **kwargs)
        table.add_column("Name", justify="right", no_wrap=True)
        table.add_column("Type")
        table.add_column(f"Radius \[{lu:~P}]")
        table.add_column(f"Thickness \[{lu:~P}]")
        table.add_column("Material")
        table.add_column("Coating")
        table.add_column(f"Clear SDIA \[{lu:~P}]")
        table.add_column(f"Chip Zone \[{lu:~P}]")
        table.add_column(f"Mech SDIA \[{lu:~P}]")
        table.add_column(f"Conic")
        table.add_column(f"TCE x 1E-6")

        radius_cm = cm.get_cmap("coolwarm")
        thick_cm = cm.get_cmap("Reds")
        csdia_cm = cm.get_cmap("Oranges")
        msdia_cm = cm.get_cmap("Oranges")

        min_radius = float("inf")
        max_radius = -1 * float("inf")
        min_z = float("inf")
        max_z = -1 * float("inf")
        min_csdia = float("inf")
        max_csdia = -1 * float("inf")
        min_msdia = float("inf")
        max_msdia = -1 * float("inf")
        for surf in self:
            if not surf.is_flat:
                radius = surf.radius.value.m
                min_radius = min(min_radius, radius)
                max_radius = max(max_radius, radius)

            if not surf.is_inf_thick:
                z = surf.thickness.value.m
                min_z = min(min_z, z)
                max_z = max(max_z, z)

            if surf.has_finite_extent:
                csdia = surf.clear_sdia.value.m
                min_csdia = min(min_csdia, csdia)
                max_csdia = max(max_csdia, csdia)
                msdia = surf.mech_sdia.value.m
                min_msdia = min(min_msdia, msdia)
                max_msdia = max(max_msdia, msdia)

        def _make_rgb_style(cmap, norm_x):
            r, g, b = cmap(norm_x, bytes=True)[:3]
            return f"rgb({r},{g},{b})"

        for surf in (
            self
            if not sort_by
            else sorted(self, key=lambda surf: getattr(getattr(surf, sort_by), "value"))
        ):
            special = ""
            if surf.is_object:
                special = ", OBJECT"
            elif surf.is_stop:
                special = ", STOP"
            elif surf.is_image:
                special = ", IMAGE"

            radius_style = ""
            if not surf.is_flat:
                if max_radius > min_radius:
                    norm_radius = (surf.radius.value.m - min_radius) / (max_radius - min_radius)
                    radius_style = _make_rgb_style(radius_cm, norm_radius)

            thick_style = ""
            if not surf.is_inf_thick:
                if max_z > min_z:
                    norm_z = (surf.thickness.value.m - min_z) / (max_z - min_z)
                    thick_style = _make_rgb_style(thick_cm, norm_z)

            csdia_style = ""
            msdia_style = ""
            if surf.has_finite_extent:
                if max_csdia > min_csdia:
                    norm_csdia = (surf.clear_sdia.value.m - min_csdia) / (max_csdia - min_csdia)
                    csdia_style = _make_rgb_style(csdia_cm, norm_csdia)

                if max_msdia > min_msdia:
                    norm_msdia = (surf.mech_sdia.value.m - min_msdia) / (max_msdia - min_msdia)
                    msdia_style = _make_rgb_style(msdia_cm, norm_msdia)

            row_style = None
            if surf.is_object:
                row_style = "bold on grey23"
            elif surf.is_image:
                row_style = "bold on grey27"
            elif surf.is_stop:
                row_style = "italic on grey46"

            table.add_row(
                surf.name + special,
                surf.surf_type.name,
                _rich_Text(f"{surf.radius.value.m:{double_fmt}}", style=radius_style),
                _rich_Text(f"{surf.thickness.value.m:{double_fmt}}", style=thick_style),
                surf.material.value if surf.has_material else "",
                surf.coating.value if surf.has_coating else "",
                _rich_Text(f"{surf.clear_sdia.value.m:{double_fmt}}", style=csdia_style),
                f"{surf.chip_zone.value.m:{double_fmt}}",
                _rich_Text(f"{surf.mech_sdia.value.m:{double_fmt}}", style=msdia_style),
                f"{surf.conic.value.m:{double_fmt}}",
                f"{surf.tce.value.m:{double_fmt}}",
                style=row_style,
            )

        if show:
            rich.print(table)

        return table
