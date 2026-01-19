"""Aspheric coefficient parameter classes."""

from ..utilities.refs import get_owning_opsys
from ..utilities.units import get_lens_units
from .base import QuantityParameter


# TODO (sjr) Define the available solve types for this class
class AsphereCoeffParameter(QuantityParameter):
    """An aspheric surface coefficient type parameter."""

    _name = "Alpha"

    _default_cmap = "viridis"

    def __init__(self, radial_order: int, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        # Asphere coefficients must have units <lens_units>^{1 - n} where
        # n is the corresponding order of the radial term, in order for
        # the coeff * r^n to have units equal to <lens_units>
        super().__init__(lambda: get_lens_units(get_owning_opsys(self)) ** (1 - radial_order), *args, **kwargs)
        self.__order = radial_order
        self._name_suffix = f" {self.order}"

    @property
    def order(self) -> int:
        """The radial order associated with this term."""
        return self.__order
