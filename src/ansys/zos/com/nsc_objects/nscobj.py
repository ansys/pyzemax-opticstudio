"""Base NSC object type and associated logic."""

import abc
from dataclasses import dataclass, fields
import importlib
import logging
from typing import Any
import warnings
import weakref

import numpy as np

from .. import Quantity
from ..enums import NscObjectType
from ..parameter.base import Parameter
from ..parameter.coord import PositionParameter, TiltParameter
from ..parameter.material import MaterialParameter
from ..utilities.com import raise_if_disconnected, raise_if_owner_destroyed
from ..utilities.misc import PrintableBase, classproperty, get_key
from ..utilities.units import lens_quantity, to_quantity

logger = logging.getLogger(__name__)


@dataclass(init=False, frozen=True)
class NscObjectData(abc.ABC, PrintableBase):
    """Data common to all non-sequential objects."""

    material: str = ""
    x: Quantity = Quantity(0.0, "mm")
    y: Quantity = Quantity(0.0, "mm")
    z: Quantity = Quantity(0.0, "mm")
    tx: Quantity = Quantity(0.0, "deg")
    ty: Quantity = Quantity(0.0, "deg")
    tz: Quantity = Quantity(0.0, "deg")

    _obj_type = NscObjectType.NullObject

    def __init__(
        self,
        material: str = "",
        x: Quantity | float | str = 0.0,
        y: Quantity | float | str = 0.0,
        z: Quantity | float | str = 0.0,
        tx: Quantity | float | str = 0.0,
        ty: Quantity | float | str = 0.0,
        tz: Quantity | float | str = 0.0,
    ):
        """Construct the object data."""
        # Note: have to use use object.__setattr__ here to bypass immutability
        #       otherwise enforced by using frozen=True in dataclass declaration
        object.__setattr__(self, "material", material)
        object.__setattr__(self, "x", lens_quantity(x))
        object.__setattr__(self, "y", lens_quantity(y))
        object.__setattr__(self, "z", lens_quantity(z))
        object.__setattr__(self, "tx", to_quantity(tx, "deg"))
        object.__setattr__(self, "ty", to_quantity(ty, "deg"))
        object.__setattr__(self, "tz", to_quantity(tz, "deg"))

    def __str__(self) -> str:
        """Make a string representation of the object data."""
        return f"""{self.obj_type.name}
    X            : {self.x:~P}
    Y            : {self.y:~P}
    Z            : {self.z:~P}
    Tilt About X : {self.tx:~P}
    Tilt About Y : {self.ty:~P}
    Tilt About Z : {self.tz:~P}
    Material     : {self.material}
    """

    @classproperty
    def obj_type(cls) -> NscObjectType:
        """Retrieve the :class:`.NscObjectType` literal."""
        return cls._obj_type

    def asdict(self) -> dict[str, Quantity | Any]:
        """Construct a dict of all the members of this NSC object data-class.

        Returns
        -------
        d : dict[str, :class:`.Quantity` | Any]
            A dict mapping the names of each member to its current value.
        """
        d = {}
        for field in fields(self):
            d[field.name] = getattr(self, field.name)
        return d


class NscObject(abc.ABC, PrintableBase):
    """Abstract base type for a non-sequential mode object."""

    data_class_type = NscObjectData

    _disabled_params: tuple[str] = ()

    def __init__(self, NCERow, opsys):
        """Construct the NSC object from the underlying ``INCERow`` object."""
        self.__NCERow = NCERow
        self.__opsys = weakref.ref(opsys)

        self._init_params()

    def _init_params(self):
        dp = self._disabled_params

        self.__material = MaterialParameter(
            self, self.TheNCERow.MaterialCell, enabled="material" not in dp
        )
        self.__x = PositionParameter(
            self, self.TheNCERow.XPositionCell, axis="x", enabled="x" not in dp
        )
        self.__y = PositionParameter(
            self, self.TheNCERow.YPositionCell, axis="y", enabled="y" not in dp
        )
        self.__z = PositionParameter(
            self, self.TheNCERow.ZPositionCell, axis="z", enabled="z" not in dp
        )
        self.__tx = TiltParameter(
            self, self.TheNCERow.TiltAboutXCell, direction="x", enabled="tx" not in dp
        )
        self.__ty = TiltParameter(
            self, self.TheNCERow.TiltAboutYCell, direction="y", enabled="ty" not in dp
        )
        self.__tz = TiltParameter(
            self, self.TheNCERow.TiltAboutZCell, direction="z", enabled="tz" not in dp
        )

    def __str__(self):
        """Make a string representation of the NSC object."""
        comment = ""
        if self.comment:
            comment = f' ("{self.comment}")'

        return f"Object {self.number}{comment}: {str(self.getdata())}"

    @property
    def comment(self):
        """Comment label given to the NSC object."""
        return str(self.TheNCERow.Comment)

    @comment.setter
    def comment(self, value: str):
        self.TheNCERow.Comment = str(value)

    @property
    def has_material(self):
        """Whether a material has been applied to the object."""
        return bool(self.material)

    @property
    def is_detector(self) -> bool:
        """Whether the object is a detector."""
        return "Detector" in self.obj_type.name

    @property
    def is_source(self) -> bool:
        """Whether the object is a source."""
        return "Source" in self.obj_type.name

    @property
    def material(self) -> MaterialParameter:
        """Material applied to the object."""
        return self.__material

    @material.setter
    def material(self, value: str):
        self.__material.value = value

    @property
    def name(self) -> str:
        """Name of the NSC object.

        This will either be the alias defined in the owning :class:`.NscSystem` or, if
        no alias has been defined, then it will be ``"O<n>"`` where ``n`` is the object
        number as given by :attr:`.NscObject.number`.
        """
        return (
            get_key(self.opsys._aliases, lambda obj: obj is self or obj.number == self.number)
            or f"O{self.number}"
        )

    @property
    def number(self):
        """Number of the object in the underlying Non-sequential Component Editor."""
        return int(self.TheNCERow.ObjectNumber)

    @property
    def object_id(self):
        """Integer ID value."""
        return int(self.TheNCERow.ObjectId)

    @property
    def obj_type(self) -> NscObjectType:
        """The :class:`.NscObjectType` literal corresponding to this NSC object."""
        return NscObjectType(int(self.TheNCERow.Type))

    @property
    @raise_if_owner_destroyed("system", "nsc object")
    def opsys(self):
        """The :class:`.NscSystem` which owns this NSC object."""
        return self.__opsys()

    @property
    def x(self) -> PositionParameter:
        """Position along the x-axis."""
        return self.__x

    @x.setter
    def x(self, value: float | Quantity | str):
        self.__x.value = value

    @property
    def y(self) -> PositionParameter:
        """Position along the y-axis."""
        return self.__y

    @y.setter
    def y(self, value: float | Quantity | str):
        self.__y.value = value

    @property
    def z(self) -> PositionParameter:
        """Position along the z-axis."""
        return self.__z

    @z.setter
    def z(self, value: float | Quantity | str):
        self.__z.value = value

    @property
    def tx(self) -> TiltParameter:
        """Tilt angle about the x-axis."""
        return self.__tx

    @tx.setter
    def tx(self, value: float | Quantity | str):
        self.__tx.value = value

    @property
    def ty(self) -> TiltParameter:
        """Tilt angle about the y-axis."""
        return self.__ty

    @ty.setter
    def ty(self, value: float | Quantity | str):
        self.__ty.value = value

    @property
    def tz(self) -> TiltParameter:
        """Tilt angle about the z-axis."""
        return self.__tz

    @tz.setter
    def tz(self, value: float | Quantity | str):
        self.__tz.value = value

    @property
    @raise_if_disconnected
    def TheNCERow(self):
        """The underlying NCE row object.

        Type: ``ZOSAPI.Editors.NCE.INCERow``
        """
        return self.__NCERow

    def change_type(self, new_type: NscObjectType | str):
        """Change the NSC object type of this object.

        .. note::

            This will dynamically change the class of the instance to the type corresponding
            to the new object type. For example, if ``obj`` is a :class:`.NullObject` instance,
            and you call ``obj.change_type(pyzos.NscObjectType.StandardLens)`` then ``obj`` will
            become a :class:`.StandardLensObject` instance on completion of the call.

        Parameters
        ----------
        new_type : :class:`.SurfaceType` | str
            The surface type to change to.
        """
        from .tools import get_nsc_object_class

        if isinstance(new_type, str):
            new_type = getattr(NscObjectType, new_type)

        if self.obj_type == new_type:
            warnings.warn(f"Object {self.name} is already of type {new_type.name}")
        else:
            self.TheNCERow.ChangeType(
                self.TheNCERow.GetObjectTypeSettings(type(self.TheNCERow.Type)(new_type.value))
            )
            self.__class__ = get_nsc_object_class(new_type)
            self._init_params()

    def get_params(self) -> tuple[Parameter]:
        """Get a tuple containing all the :class:`.Parameter` objects owned by this surface.

        Returns
        -------
        params : tuple[:class:`.Parameter`]
            All the :class:`.Parameter` instances associated with this surface.
        """
        return tuple(p for p in self.__dict__.values() if isinstance(p, Parameter))

    def get_refractive_index(self) -> dict[str, float]:
        """Extract refractive index data for the object.

        Returns
        -------
        data : dict[str, float]
            Refractive index values of the object for each system wavelength name.
        """
        System = importlib.import_module("System")

        opsys = self.opsys

        N = len(opsys.system_data.wavelengths)
        data = np.zeros(N, dtype=np.float64)

        data_NET = System.Array[System.Double](data)
        count = opsys.NCE.GetIndex(self.number, N, data_NET)
        if count != N:
            logger.warning(
                "Only %d index data entries were successfully read; expected %d "
                "reads as this is the number of defined system wavelengths",
                count,
                N,
            )

        data = np.array(data_NET)
        return {wave.name: float(nr) for wave, nr in zip(opsys.system_data.wavelengths, data)}

    def remove_material(self):
        """Remove the material applied to the surface."""
        self.material.clear()

    def getdata(self) -> NscObjectData:
        """Get a copy of the data associated with the NSC object.

        Returns
        -------
        data : :class:`.NscObjectData`
            The derived object data object specific to this object type.
        """
        kwargs = {}
        for field in fields(self.data_class_type()):
            if field.name in self._disabled_params or field.name.endswith("curv"):
                continue

            member = getattr(self, field.name)
            if isinstance(member, Parameter):
                kwargs[field.name] = member.value
            else:
                kwargs[field.name] = member
        return self.data_class_type(**kwargs)

    def setdata(self, data: NscObjectData = None, **kwargs):
        """Assign values to multiple properties in one call.

        Parameters
        ----------
        data : :class:`.NscObjectData`
            The derived object data object specific to this object type.

        kwargs : Keyword Arguments
            Arguments corresponding to parameters of the object.

        Returns
        -------
        obj : :class:`.NscObject`
            This NSC object (`self`).
        """
        if data is not None:
            if data.obj_type != self.obj_type:
                raise ValueError(
                    f"Object type ('{data.obj_type.name}') of data arg des not "
                    f"match the object type ('{self.obj_type.name}') of the NSC object."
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
