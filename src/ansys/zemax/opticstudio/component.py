"""Base objects for components of an optical system."""

import abc
from dataclasses import dataclass, fields
import importlib
import logging
from typing import ClassVar, Literal
import warnings
import weakref

import numpy as np

from .parameter.base import Parameter
from .utilities.com import raise_if_disconnected, raise_if_owner_destroyed
from .utilities.data import BaseFrozenData
from .utilities.misc import PrintableBase, get_key
from .utilities.strings import quoted

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ComponentData(BaseFrozenData, abc.ABC):
    """Abstract dataclass for Surface and NSC Object data."""

    _value_formatter = {
        **BaseFrozenData._value_formatter,
        "material": lambda v: quoted(v) if v and v.casefold() != "none" else None,
    }

    @property
    @abc.abstractmethod
    def description(self) -> str:
        """A brief description of the component data."""
        pass


@dataclass(frozen=True)
class BasicComponentInfo(BaseFrozenData):
    """Basic metadata associated with a component."""

    number: int
    label: str
    description: str


class Component(abc.ABC, PrintableBase):
    """Abstract base type for Surface and NSC Objects."""

    data_class_type = ComponentData

    _type_name: ClassVar[Literal["Surface", "NSC Object"]] = None
    _attr_name: ClassVar[Literal["Surface", "Object"]] = None

    _disabled_params: ClassVar[tuple[str]] = ()

    def __init__(self, Row, opsys):
        """Construct the component."""
        self.__TheRow = Row
        self.__opsys = weakref.ref(opsys)

        self._init_params()

    def __eq__(self, other: "Component") -> bool:
        """Check equality of component objects."""
        if type(self) == type(other):
            return (
                self.opsys is other.opsys
                and self.number == other.number
                and self.id_number == other.id_number
                and self.data_class_type == other.data_class_type
            )
        return False

    @abc.abstractmethod
    def _init_params(self):
        pass

    @property
    def comment(self):
        """Comment label given to the component."""
        return str(self.TheRow.Comment)

    @comment.setter
    def comment(self, value: str):
        self.TheRow.Comment = str(value)

    @property
    def description(self) -> str:
        """A brief description of the component object."""
        return f"{self._type_name} {self.number}, {self.label} " + self.getdata().description

    @property
    def id_number(self) -> int:
        """Integer ID value for the component."""
        return int(getattr(self.TheRow, f"{self._attr_name}Id"))

    @property
    def label(self) -> str:
        """Label descriptor for the component."""
        return quoted(self.name)

    @property
    def name(self) -> str:
        """Name of the component."""
        return (
            get_key(self.opsys._aliases, lambda surf: surf is self or surf.number == self.number)
            or f"{self._attr_name[0]}{self.number}"
        )

    @property
    def number(self) -> int:
        """Number of the component in the underlying Data Editor."""
        return int(getattr(self.TheRow, f"{self._attr_name}Number"))

    @property
    @raise_if_owner_destroyed("system", "component")
    def opsys(self):
        """The :class:`.OpticalSystem` which owns this component."""
        return self.__opsys()

    @property
    @raise_if_disconnected
    def TheRow(self):
        """The underlying component editor row object."""
        return self.__TheRow

    def get_params(self) -> tuple[Parameter]:
        """Get a tuple containing all the :class:`.Parameter` objects owned by this component.

        Returns
        -------
        params : tuple[:class:`.Parameter`]
            All the :class:`.Parameter` instances associated with this component.
        """
        return tuple(p for p in self.__dict__.values() if isinstance(p, Parameter))

    def get_refractive_index(self) -> dict[str, float]:
        """Extract refractive index data for the component.

        Returns
        -------
        data : dict[str, float]
            Refractive index values of the component for each system wavelength name.
        """
        System = importlib.import_module("System")

        opsys = self.opsys
        Editor = opsys.LDE if opsys.is_seq else opsys.NCE

        N = len(opsys.system_data.wavelengths)
        data = np.zeros(N, dtype=np.float64)

        data_NET = System.Array[System.Double](data)
        count = Editor.GetIndex(self.number, N, data_NET)
        if count != N:
            logger.warning(
                "Only %d index data entries were successfully read; expected %d "
                "reads as this is the number of defined system wavelengths",
                count,
                N,
            )

        data = np.array(data_NET)
        return {wave.name: float(nr) for wave, nr in zip(opsys.system_data.wavelengths, data)}

    def get_basic_info(self) -> BasicComponentInfo:
        """Get basic metadata associated with the component.

        Returns
        -------
        info : :class:`.BasicComponentInfo`
            The info data object.
        """
        return BasicComponentInfo(
            number=self.number,
            label=self.label,
            description=self.description,
        )

    @abc.abstractmethod
    def getdata(self) -> ComponentData:
        """Get a frozen copy of the data associated with the component.

        Returns
        -------
        data : :class:`.ComponentData`
            The derived component data object specific to this component type.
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

    def setdata(self, data: ComponentData = None, **kwargs) -> "Component":
        """Assign values to multiple properties in one call.

        Parameters
        ----------
        data : Any
            The derived component data object specific to this component type.

        kwargs : Keyword Arguments
            Arguments corresponding to parameters of the object.

        Returns
        -------
        obj : :class:`.Component`
            This component (`self`).
        """
        if data is not None:
            type_ = "surf_type" if self._type_name == "Surface" else "obj_type"

            if getattr(data, type_) != getattr(self, type_):
                raise ValueError(
                    f"{self._type_name} type ('{getattr(data, type_).name}') of data arg does not "
                    f"match the type ('{getattr(self, type_).name}') of this {self._type_name}."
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
