"""Base surface type and associated logic."""

import abc
from dataclasses import dataclass, fields
import importlib
import logging
import math
from typing import Any
import warnings
import weakref

import numpy as np

from .. import Quantity
from ..enums import SurfaceType
from ..parameter.base import Parameter
from ..parameter.coating import CoatingParameter
from ..parameter.material import MaterialParameter
from ..parameter.radius import ConicParameter, CurvatureParameter, RadiusOfCurvParameter
from ..parameter.sdia import ChipZoneParameter, ClearSDIAParameter, MechSDIAParameter
from ..parameter.tce import TCEParameter
from ..parameter.thickness import ThicknessParameter
from ..utilities.com import raise_if_disconnected, raise_if_owner_destroyed
from ..utilities.math import curv_from_radius, radius_from_curv
from ..utilities.misc import PrintableBase, classproperty, get_key
from ..utilities.units import dimensionless_quantity, get_lens_units, lens_quantity, to_quantity

logger = logging.getLogger(__name__)


@dataclass(init=False, frozen=True)
class SurfaceData(abc.ABC, PrintableBase):
    """Data common to all sequential surfaces."""

    chip_zone: Quantity = Quantity(0.0, "mm")
    clear_sdia: Quantity = Quantity(0.0, "mm")
    coating: str = ""
    conic: Quantity = Quantity(0.0)
    curv: Quantity = Quantity(0.0, "1/mm")
    material: str = ""
    mech_sdia: Quantity = Quantity(0.0, "mm")
    radius: Quantity = Quantity(math.inf, "mm")
    tce: Quantity = Quantity(0.0)
    thickness: Quantity = Quantity(0.0, "mm")

    _surf_type = SurfaceType.Standard

    def __init__(
        self,
        chip_zone: Quantity | float | str = 0.0,
        clear_sdia: Quantity | float | str = 0.0,
        coating: str = "",
        conic: Quantity | float = 0.0,
        curv: Quantity | float | str = 0.0,
        material: str = "",
        mech_sdia: Quantity | float | str = 0.0,
        radius: Quantity | float | str = math.inf,
        tce: Quantity | float = 0.0,
        thickness: Quantity | float | str = 0.0,
    ):
        """Construct the surface data."""
        curv = to_quantity(curv, 1 / get_lens_units())
        radius = lens_quantity(radius)

        if curv.m != 0 and not math.isinf(radius.m):
            raise ValueError("Cannot specify both curv and radius arguments!")
        using_curv = curv.m != 0

        # Note: have to use use object.__setattr__ here to bypass immutability
        #       otherwise enforced by using frozen=True in dataclass declaration
        object.__setattr__(self, "chip_zone", lens_quantity(chip_zone))
        object.__setattr__(self, "clear_sdia", lens_quantity(clear_sdia))
        object.__setattr__(self, "coating", coating)
        object.__setattr__(self, "conic", dimensionless_quantity(conic))
        object.__setattr__(self, "curv", curv if using_curv else curv_from_radius(radius))
        object.__setattr__(self, "material", material)
        object.__setattr__(self, "mech_sdia", lens_quantity(mech_sdia))
        object.__setattr__(self, "radius", radius if not using_curv else radius_from_curv(curv))
        object.__setattr__(self, "tce", dimensionless_quantity(tce))
        object.__setattr__(self, "thickness", lens_quantity(thickness))

    def __str__(self) -> str:
        """Make a string representation of the surface data."""
        return f"""{self.surf_type.name}
    Radius      : {self.radius:~P}
    Curvature   : {self.curv:~P}
    Thickness   : {self.thickness:~P}
    Material    : {self.material}
    Coating     : {self.coating}
    Clear SDIA  : {self.clear_sdia:~P}
    Mech  SDIA  : {self.mech_sdia:~P}
    Chip Zone   : {self.chip_zone:~P}
    Conic       : {self.conic:~P}
    TCE         : {self.tce:~P}"""

    @classproperty
    def surf_type(cls) -> SurfaceType:
        """Retrieve the :class:`.SurfaceType` literal."""
        return cls._surf_type

    def asdict(self) -> dict[str, Quantity | Any]:
        """Construct a dict of all the members of this surface data-class.

        Returns
        -------
        d : dict[str, :class:`.Quantity` | Any]
            A dict mapping the names of each member to its current value.
        """
        d = {}
        for field in fields(self):
            d[field.name] = getattr(self, field.name)
        return d


class Surface(abc.ABC, PrintableBase):
    """Abstract base type for a sequential mode surface."""

    data_class_type = SurfaceData

    _disabled_params: tuple[str] = ()

    def __init__(self, LDERow, opsys):
        """Construct the surface from the underlying ``ILDERow`` object."""
        self.__LDERow = LDERow
        self.__opsys = weakref.ref(opsys)

        self._init_params()

    def _init_params(self):
        dp = self._disabled_params

        Row = self.TheLDERow
        self.__chip_zone = ChipZoneParameter(self, Row.ChipZoneCell, enabled="chip_zone" not in dp)
        self.__clear_sdia = ClearSDIAParameter(
            self, Row.SemiDiameterCell, enabled="clear_sdia" not in dp
        )
        self.__coating = CoatingParameter(self, enabled="coating" not in dp)
        self.__conic = ConicParameter(self, Row.ConicCell, enabled="conic" not in dp)
        self.__material = MaterialParameter(self, Row.MaterialCell, enabled="material" not in dp)
        self.__mech_sdia = MechSDIAParameter(
            self, Row.MechanicalSemiDiameterCell, enabled="mech_sdia" not in dp
        )
        self.__radius = RadiusOfCurvParameter(self, Row.RadiusCell, enabled="radius" not in dp)
        self.__curvature = CurvatureParameter(self, Row.RadiusCell, enabled=self.radius.is_enabled)
        self.__tce = TCEParameter(self, Row.TCECell, enabled="tce" not in dp)
        self.__thickness = ThicknessParameter(
            self, Row.ThicknessCell, enabled="thickness" not in dp
        )

    # TODO (sjr) Add any other necessary property wrappers, see ILDERow for reference. In particular, need
    #            wrappers for all the <>Data properties now (e.g., ApertureData, TiltDecenterData, ...)

    def __str__(self):
        """Make a string representation of the surface, containing associated surface data."""
        special = ""
        if self.is_object:
            special = ", OBJECT"
        elif self.is_stop:
            special = ", STOP"
        elif self.is_image:
            special = ", IMAGE"
        comment = ""
        if self.comment:
            comment = f' ("{self.comment}")'

        # TODO (sjr) Add self.opsys.name to this string to identify which system owns this surface,
        #            *but* only do that if this wasn't called from opsys.__str__ as it would be too
        #            verbose otherwise. May need to use inspect module for handling this.
        return f"""Surface {self.number}{special}{comment}: {str(self.getdata())}

    Global Position : {self.global_coords:~P}"""

    @property
    def chip_zone(self) -> ChipZoneParameter:
        """Chip zone value."""
        return self.__chip_zone

    @chip_zone.setter
    def chip_zone(self, value: float | Quantity | str):
        self.__chip_zone.value = value

    @property
    def clear_sdia(self) -> ClearSDIAParameter:
        """Clear semi-diameter of the surface."""
        return self.__clear_sdia

    @clear_sdia.setter
    def clear_sdia(self, value: float | Quantity | str):
        self.__clear_sdia.value = value

    @property
    def coating(self) -> CoatingParameter:
        """Coating applied to the surface."""
        return self.__coating

    @coating.setter
    def coating(self, value: str):
        self.__coating.value = value

    @property
    def comment(self):
        """Comment label given to the surface."""
        return str(self.TheLDERow.Comment)

    @comment.setter
    def comment(self, value: str):
        self.TheLDERow.Comment = str(value)

    @property
    def conic(self) -> ConicParameter:
        """Conic constant value."""
        return self.__conic

    @conic.setter
    def conic(self, value: float | Quantity):
        self.__conic.value = value

    @property
    def curv(self) -> CurvatureParameter:
        """Curvature (reciprocal of radius of curvature) of the surface.

        .. note::

            This is an "auxiliary" parameter, as there is no underlying cell in the
            LDE corresponding to curvature. Instead, :attr:`.Parameter.TheCell` property
            of this parameter is the same as for the :attr:`.Surface.radius` (i.e., the
            radius cell). The :attr:`.CurvatureParameter.value` property will apply the
            reciprocal to the value of the underlying cell to get / set the radius from
            the curvature.

            In short, this parameter exists as a convenient way for you to work with
            curvatures instead of radius of curvatures if you so desire.
        """
        return self.__curvature

    @curv.setter
    def curv(self, value: float | Quantity | str):
        self.__curvature.value = value

    @property
    def global_coords(self) -> Quantity:
        """The global coordinates at which the vertex of this surface lies."""
        from ..opsys import SeqSystem

        opsys: SeqSystem = self.opsys
        rot, off = opsys.construct_global_matrix(self.number)
        return rot @ off

    @property
    def has_coating(self):
        """Whether a coating has been applied to the surface."""
        return bool(self.coating)

    @property
    def has_finite_extent(self):
        """Whether the surface has a finite transverse size."""
        return not math.isinf(self.clear_sdia) and not math.isinf(self.mech_sdia)

    @property
    def has_material(self):
        """Whether a material has been applied to the surface."""
        return bool(self.material)

    @property
    def is_flat(self):
        """Whether the surface is flat (i.e., has infinite-valued :attr:`.Surface.radius`)."""
        return not self.radius.is_enabled or math.isinf(self.radius)

    @property
    def is_ignored(self):
        """Whether the surface is currently being ignored."""
        return bool(self.TheLDERow.TypeData.IgnoreSurface)

    @property
    def is_image(self):
        """Whether this is the image surface."""
        return bool(self.TheLDERow.IsImage)

    @property
    def is_inf_thick(self):
        """Whether the surface is infinitely thick."""
        return math.isinf(self.thickness)

    @property
    def is_object(self):
        """Whether this is the object surface."""
        return bool(self.TheLDERow.IsObject)

    @property
    def is_stop(self):
        """Whether this is the stop surface."""
        return bool(self.TheLDERow.IsStop)

    @property
    def label(self) -> str:
        """Label descriptor for the surface.

        This will be the :attr:`.Surface.name`, with any special name (such as "IMAGE" if this
        is the image surface) appended to it.
        """
        special = ""
        if self.is_object:
            special = " (OBJECT)"
        elif self.is_stop:
            special = " (STOP)"
        elif self.is_image:
            special = " (IMAGE)"
        return self.name + special

    @property
    def material(self) -> MaterialParameter:
        """Material applied to the surface."""
        return self.__material

    @material.setter
    def material(self, value: str):
        self.__material.value = value

    @property
    def mech_sdia(self) -> MechSDIAParameter:
        """Mechanical semi-diameter of the surface."""
        return self.__mech_sdia

    @mech_sdia.setter
    def mech_sdia(self, value: float | Quantity | str):
        self.__mech_sdia.value = value

    @property
    def name(self) -> str:
        """Name of the surface.

        This will either be the alias defined in the owning :class:`.SeqSystem` or, if
        no alias has been defined, then it will be ``"S<n>"`` where ``n`` is the surface
        number as given by :attr:`.Surface.number`.
        """
        return (
            get_key(self.opsys._aliases, lambda surf: surf is self or surf.number == self.number)
            or f"S{self.number}"
        )

    @property
    def number(self):
        """Number of the surface in the underlying Lens Data Editor."""
        return int(self.TheLDERow.SurfaceNumber)

    @property
    @raise_if_owner_destroyed("system", "surface")
    def opsys(self):
        """The :class:`.SeqSystem` which owns this surface."""
        return self.__opsys()

    @property
    def radius(self) -> RadiusOfCurvParameter:
        """Radius of curvature of the surface."""
        return self.__radius

    @radius.setter
    def radius(self, value: float | Quantity | str):
        self.__radius.value = value

    @property
    def surf_id(self):
        """Integer ID value."""
        return int(self.TheLDERow.SurfaceId)

    @property
    def surf_type(self) -> SurfaceType:
        """The :class:`.SurfaceType` literal corresponding to this surface."""
        return SurfaceType(int(self.TheLDERow.Type))
        # Note: once all wrappers implemented, can just do this instead:
        # return self.data_class_type.surf_type

    @property
    def tce(self) -> TCEParameter:
        """TCE value."""
        return self.__tce

    @tce.setter
    def tce(self, value: float):
        self.__tce.value = value

    @property
    def thickness(self) -> ThicknessParameter:
        """Thickness of the surface."""
        return self.__thickness

    @thickness.setter
    def thickness(self, value: float | Quantity | str):
        self.__thickness.value = value

    @property
    @raise_if_disconnected
    def TheLDERow(self):
        """The underlying LDE row object.

        Type: ``ZOSAPI.Editors.LDE.ILDERow``
        """
        return self.__LDERow

    def _std_sag(
        self,
        x: Quantity | float | np.ndarray,
        y: Quantity | float | np.ndarray,
    ) -> Quantity:
        opsys = self.opsys
        x = lens_quantity(x, opsys=opsys).m
        y = lens_quantity(y, opsys=opsys).m
        r2 = x**2 + y**2
        R = float(self.radius)
        k = float(self.conic)
        return lens_quantity(r2 / (R * (1 + np.sqrt(1 - (1 + k) * r2 / R**2))), opsys=opsys)

    def change_type(self, new_type: SurfaceType | str):
        """Change the surface type of this surface.

        .. note::

            This will dynamically change the class of the instance to the type corresponding
            to the new surface type. For example, if ``surf`` is a :class:`.Standard` instance,
            and you call ``surf.change_type(pyzos.SurfaceType.EvenAspheric)`` then ``surf`` will
            become a :class:`.EvenAsphere` instance on completion of the call.

        Parameters
        ----------
        new_type : :class:`.SurfaceType` | str
            The surface type to change to.

        Returns
        -------
        surface : :class:`.Surface`
            This surface object (`self`).
        """
        from .tools import get_surface_class

        if isinstance(new_type, str):
            new_type = getattr(SurfaceType, new_type)

        if self.surf_type == new_type:
            warnings.warn(f"Surface {self.name} is already of type {new_type.name}")
        else:
            self.TheLDERow.ChangeType(
                self.TheLDERow.GetSurfaceTypeSettings(type(self.TheLDERow.Type)(new_type.value))
            )
            self.__class__ = get_surface_class(new_type)
            self._init_params()

        return self

    def enable(self):
        """Enable this surface."""
        if not self.TheLDERow.TypeData.IgnoreSurface:
            warnings.warn(f"Surface {self.name} is already enabled")
        else:
            self.TheLDERow.TypeData.IgnoreSurface = False

    def flatten(self):
        """Flatten the surface, setting the :attr:`.Surface.radius` to infinite."""
        self.radius = math.inf

    def get_params(self) -> tuple[Parameter]:
        """Get a tuple containing all the :class:`.Parameter` objects owned by this surface.

        Returns
        -------
        params : tuple[:class:`.Parameter`]
            All the :class:`.Parameter` instances associated with this surface.
        """
        return tuple(p for p in self.__dict__.values() if isinstance(p, Parameter))

    def get_refractive_index(self) -> dict[str, float]:
        """Extract refractive index data for the surface.

        Returns
        -------
        data : dict[str, float]
            Refractive index values of the surface for each system wavelength name.
        """
        System = importlib.import_module("System")

        opsys = self.opsys

        N = len(opsys.system_data.wavelengths)
        data = np.zeros(N, dtype=np.float64)

        data_NET = System.Array[System.Double](data)
        count = opsys.LDE.GetIndex(self.number, N, data_NET)
        if count != N:
            logger.warning(
                "Only %d index data entries were successfully read; expected %d "
                "reads as this is the number of defined system wavelengths",
                count,
                N,
            )

        data = np.array(data_NET)
        return {wave.name: float(nr) for wave, nr in zip(opsys.system_data.wavelengths, data)}

    def ignore(self):
        """Ignore this surface."""
        if self.TheLDERow.TypeData.IgnoreSurface:
            warnings.warn(f"Surface {self.name} is already being ignored")
        else:
            self.TheLDERow.TypeData.IgnoreSurface = True

    def make_mirror(self):
        """Set the surface material to mirror."""
        self.material = "MIRROR"

    def remove_coating(self):
        """Remove the coating applied to the surface."""
        self.coating.clear()

    def remove_material(self):
        """Remove the material applied to the surface."""
        self.material.clear()

    def remove_stop(self):
        """Remove stop attribute from the surface."""
        if not self.is_stop:
            warnings.warn("This surface is not the stop surface, doing nothing.")
        else:
            self.TheLDERow.IsStop = False

    def sag(self, x: Quantity | float | np.ndarray, y: Quantity | float | np.ndarray) -> Quantity:
        """Sag of the surface, as measured from the vertex along the local z-axis.

        Parameters
        ----------
        x : :class:`pint.Quantity` | float | :class:`numpy.ndarray`
            X coordinate to compute sag at. This can be a :class:`numpy.ndarray`, which will result in an
            array of returned sag values.

        y : :class:`pint.Quantity` | float | :class:`numpy.ndarray`
            Y coordinate to compute sag at. This can be a :class:`numpy.ndarray`, which will result in an
            array of returned sag values.

        Returns
        -------
        z : :class:`pint.Quantity`
            The sag value(s) as a quantity in lens units.
        """
        opsys = self.opsys

        def _compute_sag(x_, y_):
            _, z, _ = opsys.LDE.GetSag(self.number, x_, y_)
            return z

        compute_sag = np.vectorize(_compute_sag)

        x = lens_quantity(x, opsys=opsys).m
        y = lens_quantity(y, opsys=opsys).m

        return lens_quantity(compute_sag(x, y), opsys=opsys)

    def sag_map(self, nx: int, ny: int) -> Quantity:
        """Sag profile of the surface, across its full extent as defined by :attr:`.Surface.clear_sdia`.

        Parameters
        ----------
        nx : int
            Resolution of grid in x-direction.

        ny : int
            Resolution of grid in y-direction.

        Returns
        -------
        Z : :class:`pint.Quantity`
            A quantity with a :class:`numpy.ndarray` magnitude of shape ``(nx, ny)``, in lens units.
        """
        if nx <= 0 or ny <= 0:
            raise ValueError("nx, ny arguments must be positive integers")
        sd = float(self.clear_sdia)
        X, Y = np.mgrid[-sd : sd : nx * 1j, -sd : sd : ny * 1j]
        return self.sag(X, Y)

    def set_as_stop(self):
        """Set this surface to be the stop surface."""
        if self.is_stop:
            warnings.warn("This surface is already the stop surface.")
        else:
            if not self.TheLDERow.TypeData.CanBeStop:
                raise RuntimeError(f"Surface number {self.number} cannot be the stop surface!")

            self.TheLDERow.IsStop = True

    def getdata(self) -> SurfaceData:
        """Get a copy of the data associated with the surface.

        Returns
        -------
        data : :class:`.SurfaceData`
            The derived surface data object specific to this surface type.
        """
        kwargs = {}
        for field in fields(self.data_class_type()):
            if field.name in self._disabled_params or field.name == "curv":
                continue

            member = getattr(self, field.name)
            if isinstance(member, Parameter):
                kwargs[field.name] = member.value
            else:
                kwargs[field.name] = member
        return self.data_class_type(**kwargs)

    def setdata(self, data: SurfaceData = None, **kwargs):
        """Assign values to multiple properties in one call.

        Parameters
        ----------
        data : :class:`.SurfaceData`
            The derived surface data object specific to this surface type.

        kwargs : Keyword Arguments
            Arguments corresponding to parameters of the surface.

        Returns
        -------
        surface : :class:`.Surface`
            This surface object (`self`).
        """
        if data is not None:
            if data.surf_type != self.surf_type:
                raise ValueError(
                    f"Surface type ('{data.surf_type.name}') of data arg des not "
                    f"match the surface type ('{self.surf_type.name}') of the surface."
                )

            for field in fields(data):
                if field.name in self._disabled_params:
                    continue

                if field.name in kwargs:
                    warnings.warn(
                        f"{field.name} given in both 'data' and 'kwargs', the entry of the "
                        "former will be overridden by the entry in the latter."
                    )
                setattr(self, field.name, getattr(data, field.name))

        for arg, value in kwargs.items():
            if not hasattr(self, arg):
                warnings.warn(f"Ignoring invalid keyword argument '{arg}' passed to setdata")
            else:
                setattr(self, arg, value)

        return self
