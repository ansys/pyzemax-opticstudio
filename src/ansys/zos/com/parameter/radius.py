"""Radius of curvature, and related, parameter classes."""

from .. import Quantity
from ..utilities.math import curv_from_radius, radius_from_curv
from ..utilities.refs import get_owning_opsys
from .base import DimensionlessFloatParameter, LensQuantityParameter, NumericParameter


# TODO (sjr) Define the available solve types for this class
class RadiusOfCurvParameter(LensQuantityParameter):
    """A radius of curvature type parameter."""

    _name = "Radius"

    def __init__(self, owner, TheCell, enabled: bool = True):
        """Construct from the underlying editor cell object."""
        super().__init__(owner, TheCell, enabled=enabled)


class CurvatureParameter(NumericParameter):
    """A curvature type parameter.

    This is effectively the reciprocal of a :class:`.RadiusOfCurvParameter`, in which
    the same underlying cell will be used with the inversion operations applied
    automatically in the value property getter / setter.
    """

    _name = "Curvature"

    def __init__(self, owner, TheCell, enabled: bool = True):
        """Construct from the underlying editor radius cell object."""
        super().__init__(owner, TheCell, enabled)

    @property
    def value(self) -> Quantity:
        """Get and set the :class:`pint.Quantity` representing the value."""
        return curv_from_radius(float(self.TheCell.DoubleValue), opsys=get_owning_opsys(self))

    @value.setter
    def value(self, value: float | Quantity | str):
        self.TheCell.DoubleValue = radius_from_curv(value, opsys=get_owning_opsys(self)).m


# TODO (sjr) Define the available solve types for this class
class ConicParameter(DimensionlessFloatParameter):
    """A conic constant type parameter."""

    _name = "Conic"

    def __init__(self, owner, TheCell, enabled: bool = True):
        """Construct from the underlying editor cell object."""
        super().__init__(owner, TheCell, enabled=enabled)
