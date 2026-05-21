"""Parameters associated with non-sequential detector objects."""

from typing import Literal

from .base import IntegerParameter


class NumPixelsParameter(IntegerParameter):
    """A number of pixels type parameter."""

    _name = "Num"

    def __init__(self, axis: Literal["x", "y", "a", "p"], *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(vmin=1, *args, **kwargs)
        self.__axis: Literal["x", "y", "a", "p"] = axis
        if axis == "a":
            self._name_suffix = " angular pixels"
        elif axis == "p":
            self._name_suffix = " radial pixels"
        else:
            self._name_suffix = f" {axis} pixels"

    @property
    def axis(self) -> Literal["x", "y", "a", "p"]:
        """Get the axis associated with the number of pixels parameter."""
        return self.__axis
