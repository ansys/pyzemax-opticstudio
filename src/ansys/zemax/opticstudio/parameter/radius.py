"""Radius of curvature, and related, parameter classes."""

from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ..utilities.math import curv_from_radius, radius_from_curv
from ..utilities.refs import get_owning_opsys
from .base import DimensionlessFloatParameter, LensQuantityParameter, NumericParameter


# TODO (sjr) Define the available solve types for this class
class RadiusOfCurvParameter(LensQuantityParameter):
    """A radius of curvature type parameter."""

    _name = "Radius"


class CurvatureParameter(NumericParameter):
    """A curvature type parameter.

    This is effectively the reciprocal of a :class:`.RadiusOfCurvParameter`, in which
    the same underlying cell will be used with the inversion operations applied
    automatically in the value property getter / setter.
    """

    _name = "Curvature"

    @property
    def value(self) -> RealQuantityTy:
        """Get and set the :class:`pint.Quantity` representing the value."""
        return curv_from_radius(float(self.TheCell.DoubleValue), opsys=get_owning_opsys(self))

    @value.setter
    def value(self, value: ConvertableToRealScalarQuantityTy):
        self.TheCell.DoubleValue = radius_from_curv(value, opsys=get_owning_opsys(self)).m


# TODO (sjr) Define the available solve types for this class
class ConicParameter(DimensionlessFloatParameter):
    """A conic constant type parameter."""

    _name = "Conic"
