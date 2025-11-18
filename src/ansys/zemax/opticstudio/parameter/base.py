"""Base parameter types."""

import abc
from collections.abc import Callable
from contextlib import contextmanager
from dataclasses import dataclass
from functools import reduce, wraps
import logging
import math
from typing import Any, ClassVar, Type
import warnings
import weakref

from .. import Quantity, Unit
from ..utilities._type_aliases import (
    ConvertableToRealScalarQuantityTy,
    QuantityTy,
    RealQuantityTy,
    RealValueOrQuantityTy,
)
from ..utilities.misc import PrintableBase
from ..utilities.net import raise_if_disconnected, raise_if_owner_destroyed
from ..utilities.refs import get_owning_opsys
from ..utilities.units import get_lens_units, to_quantity

logger = logging.getLogger(__name__)


class CheckEnabledParamDecorator(abc.ABCMeta):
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
        def wrapper(param):
            value = prop(param)
            if not param.is_enabled:
                if isinstance(value, Quantity):
                    value = Quantity(math.nan, value.units)
                elif isinstance(value, str):
                    value = ""
                else:
                    raise TypeError(
                        f"Received unexpected type '{type(value)}' from parameter value"
                    )
            return value

        return wrapper

    @staticmethod
    def onset_warn_if_disabled(prop):
        """Decorate parameter value setters to check if parameter is disabled."""

        @wraps(prop)
        def wrapper(param, value):
            if not param.is_enabled:
                warnings.warn(f"Parameter '{param.name}' is disabled, value setter has no effect.")
            else:
                return prop(param, value)

        return wrapper


class Parameter(PrintableBase, metaclass=CheckEnabledParamDecorator):
    """Abstract base class for a parameter of an optical system."""

    _name: ClassVar[str] = "Null"

    def __init__(self, owner, cell: str, cell_func_args: tuple = None, enabled: bool = True):
        """Construct from the underlying editor cell object."""
        from ..component import Component

        owner: Component = owner
        self.__owner = weakref.ref(owner)

        if "." not in cell:
            cell = "TheRow." + cell
        self.__api_cell_name = cell
        self.__api_cell_args = cell_func_args or tuple()

        TheCellHandle = reduce(getattr, self.__api_cell_name.split("."), owner)
        if self.__api_cell_args:
            TheCellHandle = TheCellHandle(*self.__api_cell_args)
        self.__TheCell = TheCellHandle

        self.__enabled = enabled
        self._name_suffix = ""

    def __hash__(self):
        """Hash value for the parameter, guaranteed to be unique for each instance."""
        return id(self)

    def __repr__(self):
        """Make a representation of the parameter."""
        value = self.value
        value_str = f"{value:~P}" if isinstance(value, Quantity) else str(value)
        if not value_str:
            value_str = "None"
        return f"<{type(self).__name__} object, '{self.name}' = {value_str}, at {hex(id(self))}>"

    def __str__(self):
        """Make a string representation of the parameter."""
        special = " [DISABLED]" if not self.is_enabled else ""
        value = self.value
        value_str = f"{value:~P}" if isinstance(value, Quantity) else str(value)
        return f"{self.name} : {value_str}{special}"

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
    def name(self) -> str:
        """Name of the parameter."""
        return f"{self.owner.name} {self._name + self._name_suffix}"

    @property
    @raise_if_owner_destroyed("component", "parameter")
    def owner(self):
        """The :class:`.Surface` or :class:`.NscObject` which owns this parameter."""
        return self.__owner()

    @property
    @abc.abstractmethod
    def value(self) -> QuantityTy | str:
        """Get and set the value of the parameter."""
        pass

    @value.setter
    @abc.abstractmethod
    def value(self, value: QuantityTy | str):
        pass

    @property
    @raise_if_disconnected
    def TheCell(self):
        """The underlying editor cell object.

        Type: ``ZOSAPI.Editors.IEditorCell``
        """
        return self.__TheCell

    def _reset_cell_handle(self):
        TheCellHandle = reduce(getattr, self.__api_cell_name.split("."), self.owner)
        if self.__api_cell_args:
            TheCellHandle = TheCellHandle(*self.__api_cell_args)
        self.__TheCell = TheCellHandle

    @contextmanager
    def temp_value(self, value: ConvertableToRealScalarQuantityTy = None, fractional: bool = False):
        """Use temporary values for the parameter in a context-managed scope.

        Any changes to the parameter inside the context block will be reversed (to its initial
        value) on exit from the scope. Use :meth:`.SeqSystem.temp_params` for temporarily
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
        initial = self.value
        try:
            if value is not None:
                if fractional:
                    self.value = initial * value
                else:
                    self.value = value
            yield self
        finally:
            self.value = initial
            logger.debug("Reset parameter: %s", self)


class NumericParameter(Parameter):
    """Abstract base class for a numeric parameter of an optical system."""

    def __float__(self):
        """Convert the parameter value magnitude to a float."""
        return float(self.value.m)

    # TODO (sjr) Need to be careful with units handling for these special
    #            methods. Have to ensure self.value cannot change units.

    def __iadd__(self, other: Quantity | float | int):
        """Add a value to the parameter."""
        if hasattr(other, "value"):
            other = other.value

        self.value += other
        return self

    def __isub__(self, other: Quantity | float | int):
        """Subtract a value from the parameter."""
        if hasattr(other, "value"):
            other = other.value

        self.value -= other
        return self

    def __imul__(self, other: Quantity | float | int):
        """Multiply the parameter by a value."""
        if hasattr(other, "value"):
            other = other.value

        self.value *= other
        return self

    def __itruediv__(self, other: Quantity | float | int):
        """Divide the parameter by a value."""
        if hasattr(other, "value"):
            other = other.value

        self.value /= other
        return self

    # TODO (sjr) Re-evaluate whether we want these comparator methods defined for Parameter. We cannot
    #            implement a similar __eq__ method which compares self.value == other, as two objects
    #            which compare equal *must* have the same hash value - this won't be the case for this
    #            class as we want unique hash values for each Parameter instance to avoid issues. It may
    #            just be better to remove these comparators and document to user that any parameter value
    #            comparison should be done via getting the value property of the parameter.

    def __lt__(self, other: Quantity | float | int) -> bool:
        """Whether the value of this parameter is less than `other`."""
        if hasattr(other, "value"):
            other = other.value

        return self.value < other

    def __le__(self, other: Quantity | float | int) -> bool:
        """Whether the value of this parameter is less than or equal to `other`."""
        if hasattr(other, "value"):
            other = other.value

        return self.value <= other

    def __gt__(self, other: Quantity | float | int) -> bool:
        """Whether the value of this parameter is greater than `other`."""
        if hasattr(other, "value"):
            other = other.value

        return self.value > other

    def __ge__(self, other: Quantity | float | int) -> bool:
        """Whether the value of this parameter is greater than or equal to `other`."""
        if hasattr(other, "value"):
            other = other.value

        return self.value >= other


class DimensionlessFloatParameter(NumericParameter):
    """Specialization of :class:`.NumericParameter` for a dimensionless floating-point parameter."""

    @property
    def value(self) -> RealQuantityTy:
        """Get and set the :class:`pint.Quantity` representing the value."""
        return Quantity(float(self.TheCell.DoubleValue))

    @value.setter
    def value(self, value: RealValueOrQuantityTy):
        if isinstance(value, Quantity):
            if not value.dimensionless:
                raise ValueError()

            value = value.m

        self.TheCell.DoubleValue = float(value)


class QuantityParameter(NumericParameter):
    """Specialization of :class:`.NumericParameter` for a parameter with physical units."""

    def __init__(self, units: Unit | str | Callable[[], Unit], *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(*args, **kwargs)
        self.__units = units

    def __get_units(self) -> Unit:
        if callable(self.__units):
            return self.__units()
        if isinstance(self.__units, str):
            return Unit(self.__units)
        return self.__units

    @property
    def value(self) -> RealQuantityTy:
        """Get and set the :class:`pint.Quantity` representing the value."""
        return to_quantity(float(self.TheCell.DoubleValue), self.__get_units())

    @value.setter
    def value(self, value: ConvertableToRealScalarQuantityTy):
        self.TheCell.DoubleValue = float(to_quantity(value, self.__get_units()).m)


class LensQuantityParameter(QuantityParameter):
    """Specialization of :class:`.NumericParameter` for a parameter with lens units."""

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(lambda: get_lens_units(get_owning_opsys(self)), *args, **kwargs)


@dataclass(init=False, frozen=True)
class _ParameterInfo:
    """Meta-data associated with dynamic parameter creation."""

    ptype: Type[Parameter]
    cell: str
    cell_func_args: tuple[Any] = None
    kwargs: dict[str] = None

    def __init__(self, ptype: Type[Parameter], cell: str, *args, **kwargs):
        object.__setattr__(self, "ptype", ptype)
        object.__setattr__(self, "cell", cell)
        object.__setattr__(self, "cell_func_args", args)
        object.__setattr__(self, "kwargs", kwargs)
