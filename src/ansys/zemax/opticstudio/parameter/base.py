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

"""Base parameter types."""

import abc
from collections.abc import Callable
from contextlib import contextmanager
from dataclasses import dataclass, field
from enum import Enum
from functools import reduce, wraps
import logging
import math
import numbers
from typing import TYPE_CHECKING, Any, ClassVar, Generic, Optional, Type, cast
import warnings
import weakref

from pint.facets.plain import PlainQuantity, PlainUnit

from .. import Quantity, Unit
from .._typing import TypeVar
from ..enums.logs import ActionSystemStatusLogVerbosity
from ..enums.parameters import ParameterCategory, ParameterSolveType
from ..env import _DETAIL_LOG_LEVEL, logdetail, logtrace
from ..utilities._type_aliases import (
    ConvertableToRealScalarQuantityTy,
    RealQuantityTy,
    RealValueOrQuantityTy,
)
from ..utilities.misc import PrintableBase, classproperty, is_iterable
from ..utilities.net import raise_if_disconnected, raise_if_owner_destroyed
from ..utilities.refs import get_owning_opsys
from ..utilities.strings import quoted
from ..utilities.units import get_lens_units, to_quantity, value_magnitude
from .solvers.base import BaseParameterSolver

if TYPE_CHECKING:
    from ..model_dep_base import OpticalModelDependentBase, T_ModelDependentData, T_Owner

logger = logging.getLogger(__name__)

_Ty_Param_Converter = Callable[[RealValueOrQuantityTy | str], RealValueOrQuantityTy | str]

_Ty_Param_Validator = Callable[[str, ConvertableToRealScalarQuantityTy | Any], RealQuantityTy | float | str | Any]


class ParameterDataType(Enum):
    """Enumeration of supported parameter data types."""

    Integer = 0
    Double = 1
    String = 2


class _CheckEnabledParamDecorator(abc.ABCMeta):
    """Decorator specific to :class:`.Parameter` for handling get / set of disabled parameters."""

    def __init__(cls, name, bases, dct):
        """Construct the decorator meta-class."""
        super().__init__(name, bases, dct)
        for attr_name, attr_value in dct.items():
            if isinstance(attr_value, property) and attr_name == "value":
                # Here we do some python magic to automatically wrap the value getter / setter
                # of target class with the specific decorators. This will ensure that these
                # decorator functions always get called in any derived class of target when
                # the value property is called.
                getter = cls.onget_invalidate_if_disabled(attr_value.fget)
                setter = cls.onset_warn_if_disabled(attr_value.fset)
                decorated_property = property(getter, setter, attr_value.fdel, attr_value.__doc__)
                setattr(cls, attr_name, decorated_property)

    @staticmethod
    def onget_invalidate_if_disabled(prop):
        """Decorate parameter value getters to check if parameter is disabled."""

        @wraps(prop)
        def wrapper(param: "Parameter"):
            value = prop(param)
            if not param.is_enabled:
                match param.data_type:
                    case ParameterDataType.Double | ParameterDataType.Integer:
                        if isinstance(value, Quantity):
                            value = Quantity(math.nan, value.units)
                        else:
                            value = math.nan
                    case ParameterDataType.String:
                        value = ""
            return value

        return wrapper

    @staticmethod
    def onset_warn_if_disabled(prop):
        """Decorate parameter value setters to check if parameter is disabled."""

        @wraps(prop)
        def wrapper(param: "Parameter", value):
            if not param.is_enabled:
                warnings.warn(f"Parameter '{param.name}' is disabled, value setter has no effect.")
            elif param.is_read_only:
                warnings.warn(f"Parameter '{param.name}' is read-only, value setter has no effect.")
            else:
                return prop(param, value)

        return wrapper


T_ValueType = TypeVar("T_ValueType", float, int, PlainQuantity[float], PlainQuantity[int], str)
T_SolverType = TypeVar("T_SolverType", bound=BaseParameterSolver, default=BaseParameterSolver, covariant=True)


class Parameter(Generic[T_ValueType, T_SolverType], PrintableBase, metaclass=_CheckEnabledParamDecorator):
    """Abstract base class for a parameter of an optical system."""

    _name: ClassVar[str] = "Null"
    _linked_name: ClassVar[Optional[str]] = None

    _category: ClassVar[ParameterCategory] = ParameterCategory.Misc

    _static_cell_proxy_name: ClassVar[Optional[str]] = None
    _static_cell_proxy_attr: ClassVar[Optional[str]] = None

    _value_severity: ClassVar[ActionSystemStatusLogVerbosity] = ActionSystemStatusLogVerbosity.MinorValueChanges

    _solver_class_type: ClassVar[Optional[Type[BaseParameterSolver]]] = None

    _default_cmap_dark: ClassVar[str] = "cet_cwr"
    _default_cmap_light: ClassVar[str] = "cet_bkr"
    _cmap_cutoffs: ClassVar[tuple[float, ...]] = ()

    def __init__(
        self,
        owner: "OpticalModelDependentBase[T_ModelDependentData, T_Owner]",
        cell: str,
        cell_func_args: tuple | None = None,
        converter: list[_Ty_Param_Converter] | _Ty_Param_Converter | None = None,
        validator: list[_Ty_Param_Validator] | _Ty_Param_Validator | None = None,
        enabled: bool = True,
    ):
        """Construct from the underlying editor cell object."""
        self.__owner = weakref.ref(owner)

        if cell.startswith("<") and cell.endswith(">"):
            if self._static_cell_proxy_name is None:
                raise AssertionError(
                    f"Parameter '{self.name}' is configured to use a static cell proxy, but no "
                    "static cell proxy attribute has been specified. Please report this as an issue."
                )
            noncell_type = cell[1:-1].strip().capitalize()
            self.__api_cell_name = None
            self.__api_cell_args = tuple()
            self.__TheCell = None
            self.__data_type = ParameterDataType[noncell_type]
            self.__is_read_only = False
        else:
            if "." not in cell:
                cell = "TheRow." + cell
            self.__api_cell_name = cell
            self.__api_cell_args = cell_func_args or tuple()

            TheCellHandle: Any = reduce(getattr, self.__api_cell_name.split("."), owner)
            if self.__api_cell_args:
                TheCellHandle = TheCellHandle(*self.__api_cell_args)
            self.__TheCell = TheCellHandle
            self.__data_type = ParameterDataType(int(self.TheCell.DataType))
            self.__is_read_only: bool = self.TheCell.IsReadOnly

        converters: list[_Ty_Param_Converter] = []
        if converter is not None:
            converters.extend(
                converter if is_iterable(converter) else [converter]  # pyright: ignore[reportArgumentType]
            )
        if self._default_converter not in converters:
            converters.append(self._default_converter)  # pyright: ignore[reportArgumentType]
        self.__converters: list[_Ty_Param_Converter] = converters

        validators: list[_Ty_Param_Validator] = []
        if validator is not None:
            validators.extend(
                validator if is_iterable(validator) else [validator]  # pyright: ignore[reportArgumentType]
            )
        if self._default_validator not in validators:
            validators.append(self._default_validator)  # pyright: ignore[reportArgumentType]
        self.__validators: list[_Ty_Param_Validator] = validators

        self.__solver: Optional[T_SolverType] = (
            cast(T_SolverType, self._solver_class_type(self))
            if self._solver_class_type is not None and not self.is_auxiliary
            else None
        )

        self.__enabled = enabled
        self._name_suffix = ""

    def __hash__(self) -> int:
        """Hash value for the parameter, guaranteed to be unique for each instance."""
        return id(self)

    def __repr__(self) -> str:
        """Make a representation of the parameter."""
        value = self.value
        value_str = f"{value:~P}" if isinstance(value, Quantity) else str(value)
        if not value_str:
            value_str = "None"
        return f"<{type(self).__name__} object, '{self.name}' = {value_str}, at {hex(id(self))}>"

    def __str__(self) -> str:
        """Make a string representation of the parameter."""
        special = " [DISABLED]" if not self.is_enabled else ""
        value = self.value
        value_str = f"{value:~P}" if isinstance(value, Quantity) else str(value)
        return f"{self.name} : {value_str}{special}"

    @classproperty
    def category(cls) -> ParameterCategory:
        """Get the parameter category."""
        return cls._category

    @classproperty
    def default_cmap_dark(cls) -> str:
        """Get the default dark mode colormap name for the parameter."""
        return cls._default_cmap_dark

    @classproperty
    def default_cmap_light(cls) -> str:
        """Get the default light mode colormap name for the parameter."""
        return cls._default_cmap_light

    @classproperty
    def cmap_cutoffs(cls) -> tuple[float, ...]:
        """Get the colormap cutoff values for this parameter."""
        return cls._cmap_cutoffs

    @property
    def data_type(self) -> ParameterDataType:
        """Data type of the parameter."""
        return self.__data_type

    @property
    def editor_column_number(self) -> Optional[int]:
        """Get the column number of the parameter in the underlying editor, if applicable."""
        if TheCell := self.TheCell:
            return int(TheCell.Col)
        return None

    @property
    def is_auxiliary(self) -> bool:
        """Whether the parameter is an auxiliary parameter.

        An auxiliary parameter is one which is linked to another primary parameter,
        such as a curvature parameter being linked to a radius parameter.
        """
        return self._linked_name is not None

    @property
    def is_enabled(self) -> bool:
        """Whether the parameter is enabled.

        This will be false for a parameter of a surface which is not used, such
        as the radius parameter of a :class:`.CoordinateBreak` type surface.

        Disabled parameters will always store ``NaN`` in the value magnitude, and
        attempting to set the parameter value will result in a warning with no
        other side-effects.
        """
        return self.__enabled

    @property
    def is_numeric(self) -> bool:
        """Whether the parameter is numeric (float or int)."""
        return self.__data_type != ParameterDataType.String

    @property
    def is_read_only(self) -> bool:
        """Whether the parameter is read-only.

        Attempting to set the value of a read-only parameter will raise a warning.
        """
        return self.__is_read_only

    @property
    def is_solvable(self) -> bool:
        """Whether the parameter is solvable (i.e., has an associated :attr:`.Parameter.solver`)."""
        return self.__solver is not None

    @property
    def is_fixed(self) -> bool:
        """Whether the parameter is currently set as fixed in its solver."""
        return self.__solver is not None and self.__solver.settings.is_fixed

    @property
    def is_variable(self) -> bool:
        """Whether the parameter is currently set as variable in its solver."""
        return self.__solver is not None and self.__solver.settings.is_variable

    @property
    def can_be_variable(self) -> bool:
        """Whether the parameter can be set as variable in a solver."""
        return self.__solver is not None and self.__solver.supports(ParameterSolveType.Variable)

    @property
    def has_active_solver(self) -> bool:
        """Whether the parameter currently has an active solver applied to it."""
        return self.__solver is not None and bool(self.__solver.settings)

    @property
    def name(self) -> str:
        """Name of the parameter."""
        return f"{self.owner.name} {self._name + self._name_suffix}"

    @property
    def linked_name(self) -> Optional[str]:
        """Linked name of the underlying parameter, if applicable."""
        if self._linked_name is not None:
            return f"{self.owner.name} {self._linked_name + self._name_suffix}"
        return None

    @property
    @raise_if_owner_destroyed("component", "parameter")
    def owner(self) -> "OpticalModelDependentBase":
        """The :class:`.OpticalModelDependentBase` which owns this parameter."""
        return self.__owner()  # pyright: ignore[reportReturnType]

    @property
    def value(self) -> T_ValueType:
        """Get and set the value of the parameter."""
        proxy_value = self._get_cell_proxy_value()
        match self.__data_type:
            case ParameterDataType.Double:
                if proxy_value is not None:
                    value = self._convert_value(float(proxy_value))
                else:
                    value = self._convert_value(float(self.TheCell.DoubleValue))
            case ParameterDataType.Integer:
                if proxy_value is not None:
                    value = self._convert_value(int(proxy_value))
                else:
                    value = self._convert_value(int(self.TheCell.IntegerValue))
            case ParameterDataType.String:
                if proxy_value is not None:
                    value = self._convert_value(str(proxy_value))
                else:
                    value = self._convert_value(str(self.TheCell.Value))
        return cast(T_ValueType, value)

    @value.setter
    def value(self, value: RealValueOrQuantityTy | str):
        pname = self.linked_name or self.name
        if self.has_active_solver:
            msg = (
                f"Cannot set value of parameter '{self.name}' to {value} while it has an "
                f"active solver. Please clear the solver before setting the value."
            )
            logger.error(msg)
            raise RuntimeError(msg)

        curr_value = self._validate_value(self.value) if self.is_auxiliary else self.value
        validated_value = self._validate_value(value)
        if validated_value == curr_value:
            logtrace(
                logger,
                "Parameter '%s'%s value set to same value: %s, no change made.",
                pname,
                f" (via auxiliary '{self.name}')" if self.is_auxiliary else "",
                validated_value,
            )
            return

        self.unsafe_set_value(validated_value)

        new_value = self._validate_value(self.value) if self.is_auxiliary else self.value
        was_updated = new_value == validated_value or (
            abs(value_magnitude(new_value) - value_magnitude(validated_value)) < 1e-13  # type: ignore
            if self.is_numeric
            else False
        )
        if not was_updated:
            logger.warning(
                "Failed to set parameter '%s'%s to value: %s. Current value is: %s",
                pname,
                f" (via auxiliary '{self.name}')" if self.is_auxiliary else "",
                validated_value,
                new_value,
            )
            return

        if logger.isEnabledFor(_DETAIL_LOG_LEVEL):
            logdetail(
                logger,
                "Set parameter '%s'%s to value: %s",
                pname,
                f" (via auxiliary '{self.name}')" if self.is_auxiliary else "",
                (
                    f"{validated_value:~P}"
                    if isinstance(validated_value, Quantity)
                    else (quoted(validated_value) if isinstance(validated_value, str) else validated_value)
                ),
            )

        self._mark_changed()

    @property
    def solver(self) -> T_SolverType:
        """The solver associated with this parameter, if applicable."""
        if self.__solver is None:
            msg = f"Parameter '{self.name}' does not have an associated solver."
            if self.is_auxiliary:
                msg += (
                    f" Solvers cannot currently be applied to auxiliary parameters - please use the linked "
                    f"primary parameter '{self.linked_name}' instead to modify the solve type."
                )
            raise AttributeError(msg)
        return self.__solver

    @property
    @raise_if_disconnected
    def TheCell(self) -> Any:
        """The underlying editor cell object.

        Type: ``ZOSAPI.Editors.IEditorCell``
        """
        return self.__TheCell

    @property
    def _has_cell_proxy(self) -> bool:
        return self._static_cell_proxy_name is not None

    def _get_cell_proxy(self) -> Any | None:
        if self._static_cell_proxy_name is None:
            return None
        TheCellProxy: Any = reduce(getattr, self._static_cell_proxy_name.split("."), self)
        return TheCellProxy

    def _get_cell_proxy_value(self) -> Any | None:
        cell_proxy = self._get_cell_proxy()
        if cell_proxy is None:
            return None
        return getattr(cell_proxy, self._static_cell_proxy_attr) if self._static_cell_proxy_attr else cell_proxy

    def _set_cell_proxy_value(self, value):
        if hasattr(self, "_static_cell_proxy_setter"):
            self._static_cell_proxy_setter(value)  # pyright: ignore[reportAttributeAccessIssue]
        else:
            if cell_proxy := self._get_cell_proxy():
                if self._static_cell_proxy_attr:
                    setattr(cell_proxy, self._static_cell_proxy_attr, value)
                else:
                    cell_proxy = value

    def _mark_changed(self, check_status: bool = True):
        self.owner._mark_param_changed(self)
        opsys = get_owning_opsys(self)
        opsys._mark_param_changed(self)
        if check_status:
            opsys._auto_check_status(severity=self._value_severity)

    def _reset_cell_handle(self):
        if cell_name := self.__api_cell_name:
            TheCellHandle: Any = reduce(getattr, cell_name.split("."), self.owner)
            if self.__api_cell_args:
                TheCellHandle = TheCellHandle(*self.__api_cell_args)
            self.__TheCell = TheCellHandle

    def _default_converter(self, value: float | int | str) -> RealValueOrQuantityTy | str:
        """Convert the value retrieved from the underlying editor cell."""
        return value

    def _default_validator(
        self, name: str, value: ConvertableToRealScalarQuantityTy | Any
    ) -> ConvertableToRealScalarQuantityTy | Any:
        """Validate the value before sending it to the underlying editor cell."""
        return value

    def _convert_value(self, api_value: float | int | str) -> RealValueOrQuantityTy | str:
        """Run the value through all converters."""
        value = api_value
        for converter in self.__converters:
            value = converter(value)
        logtrace(
            logger,
            "Converted parameter '%s' from value: %s to value: %s",
            self.name,
            api_value,
            value,
        )
        return value

    def _validate_value(self, orig_value: ConvertableToRealScalarQuantityTy | Any) -> RealValueOrQuantityTy | str:
        """Run the value through all validators."""
        value = orig_value
        for validator in self.__validators:
            value = validator(self.name, value)
        logtrace(
            logger,
            "Validated parameter '%s' from value: %s to value: %s",
            self.name,
            orig_value,
            value,
        )
        return value

    @contextmanager
    def temp_value(self, value: ConvertableToRealScalarQuantityTy | None = None, fractional: bool = False):
        """Use temporary values for the parameter in a context-managed scope.

        Any changes to the parameter inside the context block will be reversed (to its initial
        value) on exit from the scope. Use :meth:`.OpticalSystem.temp_params` for temporarily
        modifying multiple parameters of a system in a context-managed block.

        Parameters
        ----------
        value : :class:`pint.Quantity` | str | float
            New value to set the parameter to temporarily. You can also just modify the parameter
            inside the context block as usual, so you don't have to specify a value on calling
            this method.

            Default: None, such that no change is yet made to the parameter.

        fractional : bool
            Whether to interpret the `value` as a fractional change to the current value.

            Default: False, meaning the `value` is an absolute value to set the parameter to.

        Yields
        ------
        self : :class:`Parameter`
            The parameter with the temporary value applied.

        Raises
        ------
        TypeError
            If `fractional` is True and the parameter is not numeric.

        Examples
        --------
        Temporarily change the thickness of a lens:

        .. code:: python

            front = opsys["front"]
            with front.thickness.temp_value(2.0) as fr_thick:
                # Do some calculations...

                # Can also further modify this parameter in the block, it will still
                # get reset to its initial value on exit from the scope
                fr_thick.value = "3 inch"

            # Value of front.thickness reset now
        """
        if fractional and not self.is_numeric:
            raise TypeError("Fractional temporary values can only be used with numeric parameters.")

        initial = self.value
        try:
            if value is not None:
                if fractional:
                    self.value = initial * value  # pyright: ignore[reportOperatorIssue]
                else:
                    self.value = value
            yield self
        finally:
            self.value = initial
            logger.debug("Reset parameter: %s", self)

    def unsafe_set_value(self, value: ConvertableToRealScalarQuantityTy):
        """Set the parameter value without any checks or conversions, directly on the underlying editor cell.

        .. warning::

            This method should be used with caution, as it bypasses all validation and conversion logic, as well
            as other safeguards and status checks that occur in the normal :attr:`.value` setter. This could lead
            to unexpected behavior if the value being set is not compatible with the underlying editor cell or the
            expected parameter value type. It is recommended only for use cases where faster setting of the parameter
            value is desired and the caller can guarantee the correctness of the value being set.

            Use of this method will also not trigger any of the usual logging messages, regardless of the logging
            level configured for the current session.

        Parameters
        ----------
        value : :class:`pint.Quantity` | str | float
            The value to set the parameter to.
        """
        match self.__data_type:
            case ParameterDataType.Double:
                if self._has_cell_proxy:
                    self._set_cell_proxy_value(float(value_magnitude(value)))
                else:
                    self.TheCell.DoubleValue = float(value_magnitude(value))
            case ParameterDataType.Integer:
                if self._has_cell_proxy:
                    self._set_cell_proxy_value(int(value_magnitude(value)))
                else:
                    self.TheCell.IntegerValue = int(value_magnitude(value))
            case ParameterDataType.String:
                validated_value = str(value)
                if self._has_cell_proxy:
                    self._set_cell_proxy_value(validated_value)
                else:
                    self.TheCell.Value = validated_value


T_NumericValueType = TypeVar("T_NumericValueType", float, int, PlainQuantity[float], PlainQuantity[int], default=float)


class NumericParameter(Parameter[T_NumericValueType, T_SolverType]):
    """Abstract base class for a numeric parameter of an optical system."""

    def __float__(self):
        """Convert the parameter value magnitude to a float."""
        value = self.value
        if isinstance(value, Quantity):
            return float(value.m)
        return float(value)

    def _get_units(self) -> PlainUnit:
        """Get the units associated with the parameter.

        By default, numeric parameters are assumed to be dimensionless.
        """
        return Unit("")


class IntegerParameter(Parameter[int, T_SolverType]):
    """Specialization of :class:`.Parameter` for an integer parameter."""

    def __init__(
        self,
        vmin: int | Callable[[], int] | None = None,
        vmax: int | Callable[[], int] | None = None,
        *args,
        **kwargs,
    ):
        """Construct from the underlying editor cell object."""
        super().__init__(*args, **kwargs)
        self.__vmin = vmin
        self.__vmax = vmax

    def __int__(self) -> int:
        """Convert the parameter value magnitude to an int."""
        return int(self.value)

    def _default_converter(self, value):
        return int(value)

    def _default_validator(self, name: str, value: ConvertableToRealScalarQuantityTy) -> int:
        if not isinstance(value, numbers.Integral):
            raise ValueError(f"Parameter ({name}) value must be an integer, got {type(value)}.")
        value = int(value)
        vmin = self.__vmin() if callable(self.__vmin) else self.__vmin
        if vmin is not None and value < vmin:
            raise ValueError(f"Parameter ({name}) value must be >= {vmin}, got {value}.")
        vmax = self.__vmax() if callable(self.__vmax) else self.__vmax
        if vmax is not None and value > vmax:
            raise ValueError(f"Parameter ({name}) value must be <= {vmax}, got {value}.")
        return value


class QuantityParameter(NumericParameter[PlainQuantity[float], T_SolverType]):
    """Specialization of :class:`.NumericParameter` for a parameter with physical units."""

    def __init__(self, units: PlainUnit | str | Callable[[], PlainUnit], *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(*args, **kwargs)
        self.__units = units

    def _get_units(self) -> PlainUnit:
        if callable(self.__units):
            return self.__units()
        if isinstance(self.__units, str):
            return Unit(self.__units)
        return self.__units

    def _default_converter(self, value: float | int | str) -> RealQuantityTy:
        return to_quantity(value, self._get_units())

    def _default_validator(self, name: str, value: ConvertableToRealScalarQuantityTy) -> RealQuantityTy:
        qv = to_quantity(value, self._get_units())
        if is_iterable(qv.m):
            raise ValueError(
                f"Parameter ({name}) value must be a scalar quantity.\n\n"
                "Hint: If you want to analyze a parameter over multiple values, consider using "
                "one of the scanning functions in ansys.zemax.opticstudio.parameter.actions"
            )
        if issubclass(type(qv.m), complex):
            raise ValueError(f"Parameter ({name}) value cannot be complex.")
        if math.isnan(qv.m):
            raise ValueError(f"Parameter ({name}) value cannot be NaN.")
        return qv


class DimensionlessFloatParameter(QuantityParameter[T_SolverType]):
    """Specialization of :class:`.QuantityParameter` for a dimensionless floating-point parameter."""

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(Unit(""), *args, **kwargs)


class LensQuantityParameter(QuantityParameter[T_SolverType]):
    """Specialization of :class:`.QuantityParameter` for a parameter with lens units."""

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(lambda: get_lens_units(get_owning_opsys(self)), *args, **kwargs)


class StringParameter(Parameter[str, T_SolverType]):
    """Specialization of :class:`.Parameter` for a string parameter."""

    pass


@dataclass(init=False, frozen=True)
class _ParameterInfo:
    """Meta-data associated with dynamic parameter creation."""

    ptype: Type[Parameter]
    cell: str | None = None
    cell_func_args: tuple[Any] | None = None
    converter: _Ty_Param_Converter | None = None
    validator: _Ty_Param_Validator | None = None
    kwargs: dict[str, Any] = field(default_factory=dict)

    def __init__(
        self,
        ptype: Type[Parameter],
        cell: str | None = None,
        cell_func_args: tuple[Any] | Any = None,
        converter: _Ty_Param_Converter | None = None,
        validator: _Ty_Param_Validator | None = None,
        **kwargs,
    ):
        if cell is None and ptype._static_cell_proxy_name is None:
            raise ValueError("Cell must be specified for parameter types without a static cell proxy.")

        object.__setattr__(self, "ptype", ptype)
        object.__setattr__(self, "cell", cell)
        if cell_func_args is not None:
            if not is_iterable(cell_func_args):
                cell_func_args = (cell_func_args,)
        object.__setattr__(self, "cell_func_args", cell_func_args)
        object.__setattr__(self, "converter", converter)
        object.__setattr__(self, "validator", validator)
        object.__setattr__(self, "kwargs", kwargs)
