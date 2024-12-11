"""Aspheric coefficient parameter classes."""

from .. import Quantity
from ..utilities.refs import get_owning_opsys
from ..utilities.units import get_lens_units, to_quantity
from .base import NumericParameter


# TODO (sjr) Define the available solve types for this class
class AsphereCoeffParameter(NumericParameter):
    """An aspheric surface coefficient type parameter."""

    _name = "Alpha"

    def __init__(self, surf, TheCell, radial_order: int, enabled: bool = True):
        """Construct from the underlying editor cell object."""
        super().__init__(surf, TheCell, enabled=enabled)
        self.__order = radial_order
        # Asphere coefficients must have units <lens_units>^{1 - n} where
        # n is the corresponding order of the radial term, in order for
        # the coeff * r^n to have units equal to <lens_units>
        self.__units = get_lens_units(get_owning_opsys(self)) ** (1 - self.__order)
        self._name_suffix = f" {self.order}"

    @property
    def order(self) -> int:
        """The radial order associated with this term."""
        return self.__order

    @property
    def value(self) -> Quantity:
        """Get and set the :class:`pint.Quantity` representing the value."""
        return Quantity(float(self.TheCell.DoubleValue), self.__units)

    @value.setter
    def value(self, value: float | Quantity | str):
        self.TheCell.DoubleValue = float(to_quantity(value, self.__units).m)
