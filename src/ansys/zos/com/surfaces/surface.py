"""Base surface type and associated logic."""

import abc
from dataclasses import dataclass, fields
from functools import wraps
import math
import warnings
import weakref

import numpy as np

from .. import Quantity
from ..enums import SurfaceType
from ..parameter.base import Parameter
from ..parameter.radius import ConicParameter, RadiusOfCurvParameter
from ..parameter.sdia import ChipZoneParameter, ClearSDIAParameter, MechSDIAParameter
from ..parameter.tce import TCEParameter
from ..parameter.thickness import ThicknessParameter
from ..utilities.misc import classproperty, get_key
from ..utilities.units import dimensionless_quantity, lens_quantity


def onget_warn_if_disabled(prop):
    """Decorate surface parameter property getters to check if parameter is disabled."""

    @wraps(prop)
    def wrapper(self):
        name = prop.__name__
        if name in self._disabled_params:
            warnings.warn(
                f"Parameter '{name}' is disabled for {self.surf_type.name} surfaces, "
                f"{type(self).__name__}.{name} will always return None."
            )
            return None
        return prop(self)

    return wrapper


def onset_warn_if_disabled(prop):
    """Decorate surface parameter property setters to check if parameter is disabled."""

    @wraps(prop)
    def wrapper(self, value):
        name = prop.__name__
        if name in self._disabled_params:
            warnings.warn(
                f"Parameter '{name}' is disabled for {self.surf_type.name} surfaces, "
                f"setting {type(self).__name__}.{name} has no effect."
            )
        else:
            return prop(self, value)

    return wrapper


@dataclass(init=False, frozen=True)
class SurfaceData(abc.ABC):
    """Data common to all sequential surfaces."""

    chip_zone: Quantity = Quantity(0.0, "mm")
    clear_sdia: Quantity = Quantity(0.0, "mm")
    coating: str = ""
    conic: Quantity = Quantity(0.0)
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
        material: str = "",
        mech_sdia: Quantity | float | str = 0.0,
        radius: Quantity | float | str = math.inf,
        tce: Quantity | float = 0.0,
        thickness: Quantity | float | str = 0.0,
    ):
        """Construct the surface data."""
        # Note: have to use use object.__setattr__ here to bypass immutability
        #       otherwise enforced by using frozen=True in dataclass declaration
        object.__setattr__(self, "chip_zone", lens_quantity(chip_zone))
        object.__setattr__(self, "clear_sdia", lens_quantity(clear_sdia))
        object.__setattr__(self, "coating", coating)
        object.__setattr__(self, "conic", dimensionless_quantity(conic))
        object.__setattr__(self, "material", material)
        object.__setattr__(self, "mech_sdia", lens_quantity(mech_sdia))
        object.__setattr__(self, "radius", lens_quantity(radius))
        object.__setattr__(self, "tce", dimensionless_quantity(tce))
        object.__setattr__(self, "thickness", lens_quantity(thickness))

    def __str__(self) -> str:
        """Make a string representation of the surface data."""
        return f"""{self.surf_type.name}
    Radius      : {self.radius:~P}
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


class Surface(abc.ABC):
    """Abstract base type for a sequential mode surface."""

    data_class_type = SurfaceData

    def __init__(self, LDERow, opsys, disable_params: tuple[str] = None):
        """Construct the surface from the underlying ``ILDERow`` object."""
        self.__LDERow = LDERow

        self._disabled_params = disable_params if disable_params else ()

        self.__chip_zone = ChipZoneParameter(self.TheLDERow.ChipZoneCell)
        self.__clear_sdia = ClearSDIAParameter(self.TheLDERow.SemiDiameterCell)
        self.__conic = ConicParameter(self.TheLDERow.ConicCell)
        self.__mech_sdia = MechSDIAParameter(self.TheLDERow.MechanicalSemiDiameterCell)
        self.__radius = RadiusOfCurvParameter(self.TheLDERow.RadiusCell)
        self.__tce = TCEParameter(self.TheLDERow.TCECell)
        self.__thickness = ThicknessParameter(self.TheLDERow.ThicknessCell)

        self.__opsys = weakref.ref(opsys)

        self._init_params()

    @abc.abstractmethod
    def _init_params(self):
        pass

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

        return f"Surface {self.number}{special}{comment}: {str(self.getdata())}"

    def _warn_get_disabled_param(self, name):
        warnings.warn(
            f"Parameter '{name}' is disabled for {self.surf_type.name} surfaces, "
            f"{type(self).__name__}.{name} will always return None."
        )

    def _warn_set_disabled_param(self, name):
        warnings.warn(
            f"Parameter '{name}' is disabled for {self.surf_type.name} surfaces, "
            f"setting {type(self).__name__}.{name} has no effect."
        )

    @property
    @onget_warn_if_disabled
    def chip_zone(self) -> ChipZoneParameter:
        """Chip zone value."""
        return self.__chip_zone

    @chip_zone.setter
    @onset_warn_if_disabled
    def chip_zone(self, value: float | Quantity | str):
        self.__chip_zone.value = value

    @property
    @onget_warn_if_disabled
    def clear_sdia(self) -> ClearSDIAParameter:
        """Clear semi-diameter of the surface."""
        return self.__clear_sdia

    @clear_sdia.setter
    @onset_warn_if_disabled
    def clear_sdia(self, value: float | Quantity | str):
        self.__clear_sdia.value = value

    # TODO (sjr) Coating, and material, should probably be some specialized Parameter types with
    #            pre-filled available lists of options, rather than being an arbitrary string

    @property
    @onget_warn_if_disabled
    def coating(self):
        """Coating applied to the surface."""
        return str(self.TheLDERow.Coating)

    @coating.setter
    @onset_warn_if_disabled
    def coating(self, value: str):
        self.TheLDERow.Coating = str(value)

    @property
    def comment(self):
        """Comment label given to the surface."""
        return str(self.TheLDERow.Comment)

    @comment.setter
    def comment(self, value: str):
        self.TheLDERow.Comment = str(value)

    @property
    @onget_warn_if_disabled
    def conic(self) -> ConicParameter:
        """Conic constant value."""
        return self.__conic

    @conic.setter
    @onset_warn_if_disabled
    def conic(self, value: float | Quantity):
        self.__conic.value = value

    @property
    def has_coating(self):
        """Whether a coating has been applied to the surface."""
        return self.coating is not None and self.coating != ""

    @property
    def has_material(self):
        """Whether a material has been applied to the surface."""
        return self.material is not None and self.material != ""

    @property
    def is_flat(self):
        """Whether the surface is flat (i.e., has infinite-valued :attr:`.Surface.radius`)."""
        return self.radius is None or math.isinf(self.radius)

    @property
    def is_ignored(self):
        """Whether the surface is currently being ignored."""
        return bool(self.TheLDERow.TypeData.IgnoreSurface)

    @property
    def is_image(self):
        """Whether this is the image surface."""
        return bool(self.TheLDERow.IsImage)

    @property
    def is_object(self):
        """Whether this is the object surface."""
        return bool(self.TheLDERow.IsObject)

    @property
    def is_stop(self):
        """Whether this is the stop surface."""
        return bool(self.TheLDERow.IsStop)

    @property
    @onget_warn_if_disabled
    def material(self):
        """Material applied to the surface."""
        return str(self.TheLDERow.Material)

    @material.setter
    @onset_warn_if_disabled
    def material(self, value: str):
        self.TheLDERow.Material = str(value)

    @property
    @onget_warn_if_disabled
    def mech_sdia(self) -> MechSDIAParameter:
        """Mechanical semi-diameter of the surface."""
        return self.__mech_sdia

    @mech_sdia.setter
    @onset_warn_if_disabled
    def mech_sdia(self, value: float | Quantity | str):
        self.__mech_sdia.value = value

    @property
    def name(self) -> str:
        """Name of the surface.

        This will either be the alias defined in the owning :class:`.SeqSystem` or, if
        no alias has been defined, then it will be ``"S<n>"`` where ``n`` is the surface
        number as given by :attr:`.Surface.number`.
        """
        from ..opsys import SeqSystem

        owner: SeqSystem = self.__opsys()
        if owner is None:
            raise RuntimeError()

        return (
            get_key(owner._aliases, lambda surf: surf is self or surf.number == self.number)
            or f"S{self.number}"
        )

    @property
    def number(self):
        """Number of the surface in the underlying Lens Data Editor."""
        return int(self.TheLDERow.SurfaceNumber)

    @property
    @onget_warn_if_disabled
    def radius(self) -> RadiusOfCurvParameter:
        """Radius of curvature of the surface."""
        return self.__radius

    @radius.setter
    @onset_warn_if_disabled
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
    @onget_warn_if_disabled
    def tce(self) -> TCEParameter:
        """TCE value."""
        return self.__tce

    @tce.setter
    @onset_warn_if_disabled
    def tce(self, value: float):
        self.__tce.value = value

    @property
    @onget_warn_if_disabled
    def thickness(self) -> ThicknessParameter:
        """Thickness of the surface."""
        return self.__thickness

    @thickness.setter
    @onset_warn_if_disabled
    def thickness(self, value: float | Quantity | str):
        self.__thickness.value = value

    @property
    def TheLDERow(self):
        """The underlying LDE row object.

        Type: ``ZOSAPI.Editors.LDE.ILDERow``
        """
        return self.__LDERow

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
        self.coating = ""

    def remove_material(self):
        """Remove the material applied to the surface."""
        self.material = ""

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
        x = lens_quantity(x).m
        y = lens_quantity(y).m
        r2 = x**2 + y**2
        R = float(self.radius)
        k = float(self.conic)
        return lens_quantity(r2 / (R * (1 + np.sqrt(1 - (1 + k) * r2 / R**2))))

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
            if field.name in self._disabled_params:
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
            setattr(self, arg, value)

        return self
