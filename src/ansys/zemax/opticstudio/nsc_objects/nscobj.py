"""Base NSC object type and associated logic."""

import abc
from dataclasses import dataclass
import logging
import warnings

from .. import Quantity
from ..component import Component, ComponentData
from ..enums import NscObjectType
from ..parameter.coord import PositionParameter, TiltParameter
from ..parameter.material import MaterialParameter
from ..utilities.com import raise_if_disconnected
from ..utilities.misc import classproperty, get_key
from ..utilities.strings import indent, quoted
from ..utilities.units import lens_quantity, to_quantity

logger = logging.getLogger(__name__)


@dataclass(init=False, frozen=True)
class NscObjectData(ComponentData, abc.ABC):
    """Data common to all non-sequential objects."""

    x: Quantity = Quantity(0.0, "mm")
    y: Quantity = Quantity(0.0, "mm")
    z: Quantity = Quantity(0.0, "mm")
    tx: Quantity = Quantity(0.0, "deg")
    ty: Quantity = Quantity(0.0, "deg")
    tz: Quantity = Quantity(0.0, "deg")
    material: str = ""

    _obj_type = NscObjectType.NullObject

    _name_formatter = {
        **ComponentData._name_formatter,
        "tx": "Tilt about X",
        "ty": "Tilt about Y",
        "tz": "Tilt about Z",
    }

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
        object.__setattr__(self, "x", lens_quantity(x))
        object.__setattr__(self, "y", lens_quantity(y))
        object.__setattr__(self, "z", lens_quantity(z))
        object.__setattr__(self, "tx", to_quantity(tx, "deg"))
        object.__setattr__(self, "ty", to_quantity(ty, "deg"))
        object.__setattr__(self, "tz", to_quantity(tz, "deg"))
        object.__setattr__(self, "material", material)

    @classproperty
    def obj_type(cls) -> NscObjectType:
        """Retrieve the :class:`.NscObjectType` literal."""
        return cls._obj_type

    @property
    def description(self) -> str:
        """A brief description of the object data."""
        xs = self.format_value("x", spec=".3f")
        ys = self.format_value("y", spec=".3f")
        zs = self.format_value("z", spec=".3f")
        ms = self.format_value("material")
        return f"[{self.obj_type.name}]: (x, y, z) = ({xs}, {ys}, {zs}), material = {ms}"


class NscObject(Component, abc.ABC):
    """Abstract base type for a non-sequential mode object."""

    data_class_type = NscObjectData
    _type_name = "NSC Object"

    def __init__(self, NCERow, opsys):
        """Construct the NSC object from the underlying ``INCERow`` object."""
        self.__NCERow = NCERow
        super().__init__(opsys)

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

        data = self.getdata()
        return f"Object {self.number}{comment}: {data.obj_type.name}\n" + indent(data)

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
    def label(self) -> str:
        """Label descriptor for the NSC object."""
        return quoted(self.name)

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

    @property
    @raise_if_disconnected
    def TheRow(self):
        """The underlying NCE row object.

        Type: ``ZOSAPI.Editors.NCE.INCERow``
        """
        return self.__NCERow

    def change_type(self, new_type: NscObjectType | str):
        """Change the NSC object type of this object.

        .. note::

            This will dynamically change the class of the instance to the type corresponding
            to the new object type. For example, if ``obj`` is a :class:`.NullObject` instance,
            and you call ``obj.change_type(zmx.NscObjectType.StandardLens)`` then ``obj`` will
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

    def remove_material(self):
        """Remove the material applied to the surface."""
        self.material.clear()

    def getdata(self) -> NscObjectData:
        """Get a frozen copy of the data associated with the NSC object.

        Returns
        -------
        data : :class:`.NscObjectData`
            The derived object data object specific to this object type.
        """
        return super().getdata()

    def setdata(self, data: NscObjectData = None, **kwargs) -> "NscObject":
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
        return super().setdata(data, **kwargs)
