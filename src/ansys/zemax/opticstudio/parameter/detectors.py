"""Parameters associated with non-sequential detector objects."""

import numbers
from typing import Literal

from .base import NumericParameter


class NumPixelsParameter(NumericParameter):
    """A number of pixels type parameter."""

    _name = "Num"

    def __init__(self, axis: Literal["x", "y"], *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(*args, **kwargs)
        self.__axis = axis
        self._name_suffix = f" {axis} pixels"

    def __int__(self):
        """Convert the parameter value directly to an integer."""
        return self.value

    @property
    def axis(self) -> Literal["x", "y"]:
        """Get the axis associated with the number of pixels parameter."""
        return self.__axis

    @property
    def value(self) -> int:
        """Get and set the number of pixels value."""
        return int(self.TheCell.IntegerValue)

    @value.setter
    def value(self, value: int):
        if not isinstance(value, numbers.Integral) or value <= 0:
            raise ValueError("Number of pixels value must be a positive integer.")

        self.TheCell.IntegerValue = int(value)
