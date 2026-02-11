"""Base classes and logic for editor row-like objects."""

import abc
from contextlib import contextmanager
from dataclasses import dataclass, fields
from enum import Enum
from functools import reduce
import logging
from typing import Any, ClassVar, Generic, Type, cast
import warnings
import weakref

import numpy as np

from . import Quantity
from ._typing import Self, TypeVar
from .env import logtrace
from .parameter.base import Parameter, _ParameterInfo
from .utilities._type_aliases import RealValueOrQuantityTy
from .utilities.data import BaseFrozenData
from .utilities.misc import PrintableBase, classproperty
from .utilities.net import raise_if_disconnected, raise_if_owner_destroyed
from .utilities.refs import get_owning_opsys
from .utilities.strings import indent, quoted

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class EditorRowData(BaseFrozenData, abc.ABC):
    """Abstract dataclass for editor row-like data objects."""

    @property
    @abc.abstractmethod
    def description(self) -> str:
        """A brief, one-liner description of the data."""
        pass


T_RowData = TypeVar("T_RowData", bound=EditorRowData, covariant=True)
T_RowOwner = TypeVar("T_RowOwner")


@dataclass(frozen=True)
class BasicEditorRowInfo(BaseFrozenData):
    """Basic metadata associated with a row-like object."""

    number: int
    name: str
    label: str
    description: str


class EditorRowBase(Generic[T_RowData, T_RowOwner], PrintableBase, abc.ABC):
    """Abstract base type for editor row-like classes."""

    data_class_type: ClassVar[Type[EditorRowData]] = EditorRowData

    _type_name: ClassVar[str]

    _api_editor_name: ClassVar[str]
    _api_row_getter: ClassVar[str]

    _param_metadata: ClassVar[dict[str, _ParameterInfo]] = {}

    @classproperty
    def type_name(cls) -> str:
        """Name of the class type."""
        return cls._type_name

    @classproperty
    def _attr_name(cls):
        return cls.type_name

    @classproperty
    def _disabled_params(cls) -> tuple[str, ...]:
        return cls.data_class_type._exclude_from_auto_str

    def __init__(self, Row, owner: T_RowOwner) -> None:
        """Construct the row base."""
        self.__TheRow: Any = Row
        self.__owner = weakref.ref(owner)
        self.__alias: str | None = None

        self.__invalid = False

        self._dynamic_param_metadata: dict[str, _ParameterInfo] = {}
        self._init_params()

    def _init_params(self):
        # TODO (sjr) Wrap this in something like with self.__cached_data_handle(), so
        #            that TheData returns a temporarily cached value instead of needing
        #            to retrieve this handle for each parameter. Do same in _reset below.
        for name, info in self._param_metadata.items():
            setattr(
                self,
                f"_{name}",
                info.ptype(
                    owner=self,
                    cell=info.cell or str(),
                    cell_func_args=info.cell_func_args,
                    converter=info.converter,
                    validator=info.validator,
                    enabled=name not in self._disabled_params,
                    **info.kwargs,
                ),
            )

        old_dynamic_param_names = set(self._dynamic_param_metadata.keys())
        self._reset_dynamic_param_metadata()
        for name in old_dynamic_param_names:
            if hasattr(self, f"_{name}") and name not in self._param_metadata:
                delattr(self, f"_{name}")
        for name, info in self._dynamic_param_metadata.items():
            setattr(
                self,
                f"_{name}",
                info.ptype(
                    owner=self,
                    cell=info.cell or str(),
                    cell_func_args=info.cell_func_args,
                    converter=info.converter,
                    validator=info.validator,
                    enabled=name not in self._disabled_params,
                    **info.kwargs,
                ),
            )

    def _reset_dynamic_param_metadata(self):
        self._dynamic_param_metadata = {}

    def _reset_param_handles(self):
        for name in self._param_metadata.keys():
            param: Parameter = getattr(self, name)
            param._reset_cell_handle()
            logtrace(logger, "Updated %s '%s' %s parameter cell handle", self.type_name, self.name, name)

        for name in self._dynamic_param_metadata.keys():
            param: Parameter = getattr(self, name)
            param._reset_cell_handle()
            logtrace(logger, "Updated %s '%s' %s dynamic parameter cell handle", self.type_name, self.name, name)

    def __getattribute__(self, attr):
        """Intercept access to attributes, checking if the row has been removed."""
        if attr == "_EditorRowBase__invalid":
            return super().__getattribute__(attr)

        if self.__invalid:
            raise RuntimeError(
                f"{self.type_name} {repr(self)} has been removed from system "
                f"'{get_owning_opsys(self).name}', and is now unusable."
            )

        return super().__getattribute__(attr)

    def __str__(self) -> str:
        """Make a string representation of the row-like object."""
        alias = f'["{self.__alias}"] ' if self.has_alias else ""

        comment = ""
        if comm := getattr(self, "comment", None):
            comment = f' ("{comm}")'

        data_type = ""
        if dt := getattr(self, "data_type", None):
            data_type = f" {getattr(dt, 'name', dt)}"

        return f"{alias}{self.type_name} {self.number}{self._special_str}{comment}:{data_type}\n" + indent(
            self.getdata()
        )

    @property
    def _special_str(self) -> str:
        return ""

    @property
    def description(self) -> str:
        """A brief, one-liner description of the row-like object."""
        return f"{self.type_name} {self.number}, {self.label} " + self.getdata().description

    @property
    def has_alias(self) -> bool:
        """Whether an alias string has been assigned to the row object."""
        return self.__alias is not None

    @property
    def label(self) -> str:
        """Short label descriptor for the row-like object, typically used in automated plotting."""
        return quoted(self.name) + self._special_str

    @property
    def name(self) -> str:
        """Name of the row object."""
        return self.__alias or f"{self._attr_name[0]}{self.number}"

    @name.setter
    def name(self, value: str | None):
        if not value:
            if alias := self.__alias:
                logger.info(
                    "Removed alias '%s' from %s number %d in system '%s'",
                    alias,
                    self.type_name,
                    self.number,
                    get_owning_opsys(self).name,
                )
            self.__alias = None
        else:
            if not isinstance(value, str):
                raise TypeError("Expected name to be a string.")

            owner = self.owner
            reserved = getattr(owner, "reserved_aliases", ())

            if value.casefold() in reserved:
                raise ValueError(
                    f"Cannot use any of the following reserved names for {self.type_name} "
                    f"aliases: {', '.join(reserved)}"
                )

            if obj := owner.get(value):  # pyright: ignore[reportAttributeAccessIssue]
                obj.name = None
                logger.warning(
                    "Key '%s' currently aliases %s number %d, re-assigning " "this alias to %s number %d",
                    value,
                    self.type_name,
                    obj.number,
                    self.type_name,
                    self.number,
                )

            self.__alias = value
            logger.info(
                "%s number %d can now be aliased with '%s' in system '%s'",
                self.type_name,
                self.number,
                value,
                get_owning_opsys(self).name,
            )

    @property
    def number(self) -> int:
        """Number of the object in the underlying editor."""
        return int(getattr(self.TheRow, f"{self._attr_name}Number"))

    @property
    @raise_if_owner_destroyed("system", "editor row")
    def owner(self) -> T_RowOwner:
        """The owner of the editor row-like object."""
        return cast(T_RowOwner, self.__owner())

    @property
    @raise_if_disconnected
    def TheRow(self):
        """The underlying editor row-like object."""
        return self.__TheRow

    def _invalidate(self):
        self.__invalid = True

    def _reset_row_handle(self, off: int):
        prev_num = self.number
        new_num = self.number + off

        Getter = reduce(getattr, self._api_row_getter.split("."), self.owner)
        assert callable(Getter)

        NewRow = Getter(new_num)
        if NewRow is None:
            raise RuntimeError(f"Could not retrieve {self.type_name} number: {new_num}")
        self.__TheRow = NewRow

        logger.debug(
            "Updated %s '%s' from row number %d -> %d",
            self.type_name,
            self.name,
            prev_num,
            new_num,
        )

        self._reset_param_handles()

    def _skip_getdata_member(self, name: str) -> bool:
        param = getattr(self, f"_{name}", None)
        return name in self._disabled_params or getattr(param, "is_auxiliary", False)

    def _skip_setdata_member(self, name: str) -> bool:
        param = getattr(self, f"_{name}", None)
        return name in self._disabled_params or getattr(param, "is_auxiliary", False)

    def get_basic_info(self) -> BasicEditorRowInfo:
        """Get basic metadata associated with the row-like object.

        Returns
        -------
        info : :class:`.BasicEditorRowInfo`
            The info data object.
        """
        return BasicEditorRowInfo(
            number=self.number,
            name=self.name,
            label=self.label,
            description=self.description,
        )

    def get_params(self) -> tuple[Parameter, ...]:
        """Get a tuple containing all the :class:`.Parameter` objects owned by this component.

        Returns
        -------
        params : tuple[:class:`.Parameter`]
            All the :class:`.Parameter` instances associated with this component.
        """
        # fmt: off
        return (
            tuple(getattr(self, f"_{name}") for name in self._param_metadata.keys()) +
            tuple(getattr(self, f"_{name}") for name in self._dynamic_param_metadata.keys())
        )
        # fmt: on

    def get_params_dict(self) -> dict[str, Parameter]:
        """Get a dictionary containing all the :class:`.Parameter` objects owned by this component.

        Returns
        -------
        params : dict[str, :class:`.Parameter`]
            All the :class:`.Parameter` instances associated with this component, keyed by their names.
        """
        # fmt: off
        return {
            **{name: getattr(self, f"_{name}") for name in self._param_metadata.keys()},
            **{name: getattr(self, f"_{name}") for name in self._dynamic_param_metadata.keys()},
        }
        # fmt: on

    @contextmanager
    def temp_params(self):
        """Use temporary parameter values within a context-managed scope.

        Any changes to :class:`.Parameter` values, associated with this component, inside the
        context block will be reversed (to their initial values) on exit from the scope.
        """
        initial_param_values: dict[Parameter, RealValueOrQuantityTy | str] = {}
        try:
            for p in self.get_params():
                initial_param_values[p] = p.value

            yield
        finally:
            for p, v in initial_param_values.items():
                # Setting the value may force lens update, so only reset
                # the parameters which were actually changed
                if p.is_enabled and p.value != v:
                    logger.debug("Resetting parameter %s original value %s", p, v)
                    p.value = v

    def getdata(self) -> T_RowData:
        """Get a frozen copy of the data associated with the row-like object.

        Returns
        -------
        data : :class:`.EditorRowData`
            The derived row object data.
        """
        kwargs = {}
        for field in fields(self.data_class_type):
            if self._skip_getdata_member(field.name):
                continue

            member = getattr(self, field.name)
            if isinstance(member, Enum):
                kwargs[field.name] = member
            else:
                if isinstance(member, np.ndarray) and member.size > 0:
                    if all(isinstance(v, Parameter) for v in member):
                        if isinstance(member[0].value, Quantity):
                            kwargs[field.name] = Quantity(np.array([v.value.m for v in member]), member[0].value.u)
                        else:
                            kwargs[field.name] = np.array([v.value for v in member])
                else:
                    kwargs[field.name] = getattr(member, "value", member)

        return cast(T_RowData, self.data_class_type(**kwargs))

    def setdata(self, data: T_RowData | None = None, **kwargs) -> Self:
        """Assign values to multiple properties of the row-like object.

        Parameters
        ----------
        data : :class:`.EditorRowData`
            The derived row object data.

            Default: None

        kwargs : Keyword Arguments
            Arguments corresponding to parameters of the object.

        Returns
        -------
        self : :class:`.EditorRowBase`
            This object.
        """
        if data is not None:
            if type(data) != self.data_class_type:
                data_typename = data.__class__.__name__
                dc_typename = self.data_class_type.__name__
                raise ValueError(
                    f"Mismatch between specified data type ({data_typename}) and the "
                    f"type expected by this object ({dc_typename})."
                )

            for field in fields(data):
                if self._skip_setdata_member(field.name):
                    continue

                if field.name in kwargs:
                    warnings.warn(
                        f"{field.name} given in both data and keyword args, the entry of the "
                        "former will be overridden by the entry in the latter."
                    )
                setattr(self, field.name, getattr(data, field.name))

        for arg, value in kwargs.items():
            if not hasattr(self, arg):
                warnings.warn(f"Ignoring invalid keyword argument '{arg}' passed to setdata")
            else:
                setattr(self, arg, value)

        return self
