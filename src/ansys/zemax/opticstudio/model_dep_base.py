"""Base classes for model-dependent objects."""

import abc
from contextlib import contextmanager
from dataclasses import dataclass, fields
from enum import Enum
import logging
from typing import TYPE_CHECKING, ClassVar, Generic, Optional, Type, cast
import warnings
import weakref

import numpy as np

from . import Quantity
from ._typing import Self, TypeVar
from .env import logtrace
from .utilities._type_aliases import ParameterValueTy
from .utilities.data import BaseFrozenData
from .utilities.misc import PrintableBase, classproperty
from .utilities.net import raise_if_owner_destroyed
from .utilities.strings import indent

if TYPE_CHECKING:
    from .parameter.base import Parameter, _ParameterInfo

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class OpticalModelDependentData(BaseFrozenData, abc.ABC):
    """Base frozen data for optical model dependent objects."""

    @property
    @abc.abstractmethod
    def description(self) -> str:
        """A brief, one-liner description of the data."""
        pass


T_ModelDependentData = TypeVar("T_ModelDependentData", bound=OpticalModelDependentData, covariant=True)
T_Owner = TypeVar("T_Owner")


class OpticalModelDependentBase(Generic[T_ModelDependentData, T_Owner], PrintableBase, abc.ABC):
    """Base class for optical model dependent objects."""

    data_class_type: ClassVar[Type[OpticalModelDependentData]] = OpticalModelDependentData

    _type_name: ClassVar[Optional[str]] = None

    _param_metadata: ClassVar[dict[str, "_ParameterInfo"]] = {}

    @classproperty
    def _disabled_params(cls) -> tuple[str, ...]:
        return cls.data_class_type._exclude_from_auto_str

    @classproperty
    def type_name(cls) -> str:
        """The type name of this model-dependent object, used for logging."""
        return cls._type_name or cls.__name__

    def __init__(self, owner: T_Owner):
        """Initialize the model-dependent object."""
        self.__owner = weakref.ref(owner)

        self._dynamic_param_metadata: dict[str, "_ParameterInfo"] = {}
        self._init_params()

        self.__temp_params_changed: set["Parameter"] | None = None

    def __str__(self):
        return f"{self.type_name} of {self.name}:\n" + indent(self.getdata())

    def _init_params(self):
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
            param: "Parameter" = getattr(self, name)
            param._reset_cell_handle()
            logtrace(logger, "Updated %s '%s' %s parameter cell handle", self.type_name, self.name, name)

        for name in self._dynamic_param_metadata.keys():
            param: "Parameter" = getattr(self, name)
            param._reset_cell_handle()
            logtrace(logger, "Updated %s '%s' %s dynamic parameter cell handle", self.type_name, self.name, name)

    @property
    def name(self) -> str:
        """The name of this model-dependent object."""
        return getattr(self.owner, "name", type(self).__name__)

    @property
    @raise_if_owner_destroyed("system", "model-dependent object")
    def owner(self) -> T_Owner:
        """The owner of this model-dependent object."""
        return cast(T_Owner, self.__owner())

    def get_params(self) -> tuple["Parameter", ...]:
        """Get a tuple containing all the :class:`.Parameter` objects owned by this component.

        Returns
        -------
        params : tuple[:class:`.Parameter`]
            All the :class:`.Parameter` instances associated with this component.
        """
        return tuple(self.get_params_dict().values())

    def get_params_dict(self) -> dict[str, "Parameter"]:
        """Get a dictionary containing all the :class:`.Parameter` objects owned by this component.

        Returns
        -------
        params : dict[str, :class:`.Parameter`]
            All the :class:`.Parameter` instances associated with this component, keyed by their names.
        """
        # fmt: off
        base: dict[str, "Parameter"] = {
            **{name: getattr(self, f"_{name}") for name in self._param_metadata.keys()},
            **{name: getattr(self, f"_{name}") for name in self._dynamic_param_metadata.keys()},
        }
        # fmt: on
        for param in list(base.values()):
            if param.is_solvable:
                base.update(param.solver.settings.get_params_dict())
        for attr in self.__dict__.values():
            if isinstance(attr, OpticalModelDependentBase):
                base.update(attr.get_params_dict())
        return base

    def _mark_param_changed(self, param: "Parameter"):
        if self.__temp_params_changed is not None:
            self.__temp_params_changed.add(param)

    @contextmanager
    def temp_params(self):
        """Use temporary parameter values within a context-managed scope.

        Any changes to :class:`.Parameter` values, associated with this component, inside the
        context block will be reversed (to their initial values) on exit from the scope.
        """
        self.__temp_params_changed = set()
        initial_param_values: dict["Parameter", ParameterValueTy] = {}
        try:
            for p in self.get_params():
                initial_param_values[p] = p.value

            yield
        finally:
            for p in self.__temp_params_changed:
                if p.is_enabled:
                    value = initial_param_values.get(p)
                    if value is None:
                        logger.error(
                            "Parameter '%s' was changed during temp_params scope, but its initial value "
                            "could not be found! This parameter will not be reset. Please report this as "
                            "an issue on the PyZemax GitHub repository.",
                            p.name,
                        )
                    else:
                        p.value = value
                        logger.debug("Reset parameter '%s' to original value %s", p.name, value)

            self.__temp_params_changed = None

    def _skip_getdata_member(self, name: str) -> bool:
        param = getattr(self, f"_{name}", None)
        return name in self._disabled_params or getattr(param, "is_auxiliary", False)

    def _skip_setdata_member(self, name: str) -> bool:
        param = getattr(self, f"_{name}", None)
        return name in self._disabled_params or getattr(param, "is_auxiliary", False)

    def getdata(self) -> T_ModelDependentData:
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
                from .parameter.base import Parameter

                if isinstance(member, np.ndarray) and member.size > 0:
                    if all(isinstance(v, Parameter) for v in member):
                        if isinstance(member[0].value, Quantity):
                            kwargs[field.name] = Quantity(np.array([v.value.m for v in member]), member[0].value.u)
                        else:
                            kwargs[field.name] = np.array([v.value for v in member])
                else:
                    kwargs[field.name] = getattr(member, "value", member)

        return cast(T_ModelDependentData, self.data_class_type(**kwargs))

    def setdata(self, data: T_ModelDependentData | None = None, **kwargs) -> Self:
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
