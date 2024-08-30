"""Base parameter types."""

import abc
from contextlib import contextmanager
from functools import wraps
import logging
import math
import warnings
import weakref

from .. import Quantity
from ..utilities.com import raise_if_disconnected, raise_if_owner_destroyed
from ..utilities.misc import PrintableBase
from ..utilities.refs import get_owning_opsys
from ..utilities.units import lens_quantity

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
                # TODO (sjr) Need to include info about what the parameter is and which
                #            surface owns it here. Should get that for free once I've
                #            properly implemented a name property for Parameter class.
                warnings.warn(f"Parameter is disabled, value setter has no effect.")
            else:
                return prop(param, value)

        return wrapper


class Parameter(PrintableBase, metaclass=CheckEnabledParamDecorator):
    """Abstract base class for a parameter of an optical system."""

    _name: str = "Null"

    def __init__(self, owning_surface, TheCell, enabled: bool = True):
        """Construct from the underlying editor cell object."""
        self.__owner = weakref.ref(owning_surface)
        self.__TheCell = TheCell
        self.__enabled = enabled
        self._name_suffix = ""

    def __hash__(self):
        """Hash value for the parameter, guaranteed to be unique for each instance."""
        return id(self)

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

    # TODO (sjr) Update docstrings to include auto-link to NSC object base class once implemented
    @property
    @raise_if_owner_destroyed("surface", "parameter")
    def owner(self):
        """The :class:`.Surface` or NSC object which owns this parameter."""
        return self.__owner()

    @property
    @abc.abstractmethod
    def value(self) -> Quantity | str:
        """Get and set the value of the parameter."""
        pass

    @value.setter
    @abc.abstractmethod
    def value(self, value: Quantity | str):
        pass

    @property
    @raise_if_disconnected
    def TheCell(self):
        """The underlying editor cell object.

        Type: ``ZOSAPI.Editors.IEditorCell``
        """
        return self.__TheCell

    @contextmanager
    def temp_value(self, value: Quantity | str = None):
        """Use temporary values for the parameter in a context-managed scope.

        Any changes to the parameter inside the context block will be reversed (to its initial
        value) on exit from the scope. Use :meth:`.SeqSystem.temp_params` for temporarily
        modifying multiple parameters of a system in a context-managed block.

        Parameters
        ----------
        value : :class:`pint.Quantity` | str
            New value to set the parameter to temporarily. You can also just modify the parameter
            inside the context block as usual, so you don't have to specify a value on calling
            this method.

            Default: None, such that no change is yet made to the parameter.

        Examples
        --------
        Temporarily change the thickness of a lens:

        .. code:: python

            front = opsys["front"]
            with front.thickness.temp_value(2.0):
                # Do some calculations...

                # Can also further modify this parameter in the block, it will still
                # get reset to its initial value on exit from the scope
                front.thickness = "3 inch"

            # Value of front.thickness reset now
        """
        initial = self.value
        try:
            if value:
                self.value = value
            yield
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
    def value(self) -> Quantity:
        """Get and set the :class:`pint.Quantity` representing the value."""
        return Quantity(float(self.TheCell.DoubleValue))

    @value.setter
    def value(self, value: float | Quantity):
        if isinstance(value, Quantity):
            if not value.dimensionless:
                raise ValueError()

            value = value.m

        self.TheCell.DoubleValue = float(value)


class LensQuantityParameter(NumericParameter):
    """Specialization of :class:`.NumericParameter` for a parameter with lens units."""

    @property
    def value(self) -> Quantity:
        """Get and set the :class:`pint.Quantity` representing the value."""
        return lens_quantity(float(self.TheCell.DoubleValue), opsys=get_owning_opsys(self))

    @value.setter
    def value(self, value: float | Quantity | str):
        self.TheCell.DoubleValue = float(lens_quantity(value, opsys=get_owning_opsys(self)).m)
