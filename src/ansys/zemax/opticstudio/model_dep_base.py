# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
#
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

"""Base classes for model-dependent objects."""

import abc
from contextlib import contextmanager
from dataclasses import Field, dataclass, fields
from enum import Enum
import logging
from typing import TYPE_CHECKING, ClassVar, Generator, Generic, Optional, Type, cast
import warnings
import weakref

import numpy as np

from . import Quantity
from ._typing import Self, TypeVar
from .env import logtrace
from .utilities._type_aliases import ParameterValueTy
from .utilities.data import BaseFrozenData
from .utilities.misc import PrintableBase, _NoNewAttributesMixin, classproperty
from .utilities.net import raise_if_owner_destroyed
from .utilities.strings import indent

if TYPE_CHECKING:
    from .parameter.base import Parameter, _ParameterInfo

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class OpticalModelDependentData(BaseFrozenData, abc.ABC):
    """Base frozen data for optical model dependent objects."""

    _auxiliary_properties: ClassVar[tuple[str, ...]] = ()

    @property
    @abc.abstractmethod
    def description(self) -> str:
        """A brief, one-liner description of the data."""
        pass

    @classproperty
    def inactive_properties(cls) -> tuple[str, ...]:
        """Get a tuple of field names that are inactive for this data class."""
        return cls._exclude_from_auto_str

    @classmethod
    def active_nonaux_fields(cls) -> tuple[Field, ...]:
        """Get a tuple of dataclass fields that are active and not auxiliary for this data class."""
        return tuple(
            f
            for f in fields(cls)
            if f.name not in cls._exclude_from_auto_str and f.name not in cls._auxiliary_properties
        )


T_ModelDependentData = TypeVar("T_ModelDependentData", bound=OpticalModelDependentData, covariant=True)
T_Owner = TypeVar("T_Owner")


class OpticalModelDependentBase(Generic[T_ModelDependentData, T_Owner], _NoNewAttributesMixin, PrintableBase):
    """Base class for optical model dependent objects."""

    data_class_type: ClassVar[Type[OpticalModelDependentData]] = OpticalModelDependentData

    _type_name: ClassVar[Optional[str]] = None

    _param_metadata: ClassVar[dict[str, "_ParameterInfo"]] = {}

    @classproperty
    def _disabled_params(cls) -> tuple[str, ...]:
        return cls.data_class_type._exclude_from_auto_str

    @classproperty
    def type_name(cls) -> str:
        """Get the type name of this model-dependent object, used for logging."""
        return cls._type_name or cls.__name__

    def __init__(self, owner: T_Owner):
        """Initialize the model-dependent object."""
        self.__owner = weakref.ref(owner)

        self._dynamic_param_metadata: dict[str, "_ParameterInfo"] = {}
        self._init_params()

        self.__temp_params_changed: set["Parameter"] | None = None

    def __str__(self):
        """Make a string representation of this model-dependent object, including its type name, name, and data."""
        return f"{self.type_name} of {self.name}:\n" + indent(self.getdata())

    def _init_params(self, old_param_names: Optional[set[str]] = None):
        if old_param_names:
            for name in old_param_names:
                if hasattr(self, f"_{name}"):
                    delattr(self, f"_{name}")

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

    def __iter_params_base(self, shallow: bool = False):
        for name in self._param_metadata.keys():
            param: "Parameter" = getattr(self, f"_{name}")
            yield name, param
            if not shallow and param.is_solvable:
                yield from param.solver.settings.iter_named_params()

        for name in self._dynamic_param_metadata.keys():
            param: "Parameter" = getattr(self, f"_{name}")
            yield name, param
            if not shallow and param.is_solvable:
                yield from param.solver.settings.iter_named_params()

        if not shallow:
            for attr in self.__dict__.values():
                if isinstance(attr, OpticalModelDependentBase):
                    yield from attr.iter_named_params()

    def iter_params(self, shallow: bool = False) -> Generator["Parameter", None, None]:
        """Iterate over all :class:`.Parameter` objects owned by this component.

        If `shallow` is False (the default), this will include any parameters associated with
        sub-components (e.g., parameters of a solver settings object associated with a parameter
        of this component).

        Parameters
        ----------
        shallow : bool, optional
            If True, only yield parameters directly associated with this component, and not any
            parameters associated with sub-components.

            Default: False

        Yields
        ------
        param : :class:`.Parameter`
            Each :class:`.Parameter` instance associated with this component.
        """
        yield from (p for _, p in self.__iter_params_base(shallow=shallow))

    def iter_named_params(self, shallow: bool = False) -> Generator[tuple[str, "Parameter"], None, None]:
        """Iterate over all :class:`.Parameter` objects owned by this component, along with their names.

        If `shallow` is False (the default), this will include any parameters associated with
        sub-components (e.g., parameters of a solver settings object associated with a parameter
        of this component).

        Parameters
        ----------
        shallow : bool, optional
            If True, only yield parameters directly associated with this component, and not any
            parameters associated with sub-components.

            Default: False

        Yields
        ------
        name, param : tuple[str, :class:`.Parameter`]
            Each :class:`.Parameter` instance associated with this component, along with its attribute name.
        """
        yield from self.__iter_params_base(shallow=shallow)

    def get_params(self, shallow: bool = False) -> tuple["Parameter", ...]:
        """Get a tuple containing all the :class:`.Parameter` objects owned by this component.

        If `shallow` is False (the default), this will include any parameters associated with
        sub-components (e.g., parameters of a solver settings object associated with a parameter
        of this component).

        Parameters
        ----------
        shallow : bool, optional
            If True, only yield parameters directly associated with this component, and not any
            parameters associated with sub-components.

            Default: False

        Returns
        -------
        params : tuple[:class:`.Parameter`]
            All the :class:`.Parameter` instances associated with this component.
        """
        return tuple(self.iter_params(shallow=shallow))

    def get_params_dict(self, shallow: bool = False) -> dict[str, "Parameter"]:
        """Get a dictionary containing all the :class:`.Parameter` objects owned by this component.

        If `shallow` is False (the default), this will include any parameters associated with
        sub-components (e.g., parameters of a solver settings object associated with a parameter
        of this component).

        Parameters
        ----------
        shallow : bool, optional
            If True, only yield parameters directly associated with this component, and not any
            parameters associated with sub-components.

            Default: False

        Returns
        -------
        params : dict[str, :class:`.Parameter`]
            All the :class:`.Parameter` instances associated with this component, keyed by their attribute names.
        """
        return {name: param for name, param in self.iter_named_params(shallow=shallow)}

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
            for p in self.iter_params():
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
