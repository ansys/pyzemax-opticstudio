"""Base parameter types."""

import abc

from .. import Quantity
from ..utilities.units import lens_quantity


# TODO (sjr) Might need to make another derived class NumericParameter, and just have Parameter
#            wrap the Cell. Then can have CatalogParameter / StrParameter for things like
#            coatings, materials.
class Parameter(abc.ABC):
    """Abstract base class for a parameter of an optical system."""

    def __init__(self, TheCell):
        """Construct from the underlying editor cell object."""
        self.__TheCell = TheCell

    def __str__(self):
        """Make a string representation of the parameter."""
        # TODO (sjr) Improve this, include the name of the parameter
        return f"{self.value:~P}"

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

    @property
    @abc.abstractmethod
    def value(self) -> Quantity:
        """Get and set the :class:`pint.Quantity` representing the value."""
        pass

    @value.setter
    @abc.abstractmethod
    def value(self, value):
        pass

    @property
    def TheCell(self):
        """The underlying editor cell object.

        Type: ``ZOSAPI.Editors.IEditorCell``
        """
        return self.__TheCell


class DimensionlessFloatParameter(Parameter):
    """Specialization of :class:`.Parameter` for a dimensionless floating-point parameter."""

    def __init__(self, TheCell):
        """Construct from the underlying editor cell object."""
        super().__init__(TheCell)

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


class LensQuantityParameter(Parameter):
    """Specialization of :class:`.Parameter` for a parameter with lens units."""

    def __init__(self, TheCell):
        """Construct from the underlying editor cell object."""
        super().__init__(TheCell)

    @property
    def value(self) -> Quantity:
        """Get and set the :class:`pint.Quantity` representing the value."""
        return lens_quantity(float(self.TheCell.DoubleValue))

    @value.setter
    def value(self, value: float | Quantity | str):
        self.TheCell.DoubleValue = float(lens_quantity(value).m)
