"""Utilities relating to units."""

import numbers

from .. import Quantity, Unit
from ._type_aliases import QuantityMaybeArrayTy, RealFlexTy, RealQuantityMaybeArrayTy


def dimensionless_quantity(value: RealFlexTy | str) -> QuantityMaybeArrayTy:
    """Make a :class:`pint.Quantity` instance with no units.

    This will raise a ``ValueError`` if the value passed in is a non-dimensionless
    quantity, or converts to a non-dimensionless quantity.

    Parameters
    ----------
    value : :class:`pint.Quantity` | float | int | str
        The value to convert to a dimensionless quantity.

    Returns
    -------
    q : :class:`pint.Quantity`
        Quantity converted from `value`.
    """
    if isinstance(value, Quantity):
        q = value
    else:
        q = Quantity(value)

    if not q.dimensionless:
        raise ValueError("Expected dimensionless quantity!")

    return q


def get_lens_units(opsys=None) -> Unit:
    """Get the system lens units associated with the optical system.

    Parameters
    ----------
    opsys : :class:`.SeqSystem` | :class:`.NscSystem`
        The optical system to open the analysis on. If not given then this will default
        to the primary system as given by :attr:`.ZOS.primary_system`.

    Returns
    -------
    unit : :class:`pint.Unit`
        The unit instance corresponding to the system lens units.
    """
    from .. import _SESSION

    if opsys is None:
        opsys = _SESSION.zos.primary_system

    return opsys.lens_units


def lens_quantity(value: RealFlexTy | str, opsys=None) -> RealQuantityMaybeArrayTy:
    """Make a :class:`pint.Quantity` instance with units equal to the system lens units.

    Parameters
    ----------
    value : :class:`pint.Quantity` | float | int | str
        The value to convert to a quantity with lens units.

    opsys : :class:`.SeqSystem` | :class:`.NscSystem`
        The optical system to open the analysis on. If not given then this will default
        to the primary system as given by :attr:`.ZOS.primary_system`.

    Returns
    -------
    q : :class:`pint.Quantity`
        Quantity converted from `value`, in lens units.
    """
    return to_quantity(value, get_lens_units(opsys))


def to_quantity(value: RealFlexTy | str, units) -> QuantityMaybeArrayTy:
    """Make a :class:`pint.Quantity` instance with specified `units`.

    Parameters
    ----------
    value : :class:`pint.Quantity` | float | int | str
        The value to convert to a quantity with the specified units.

    Returns
    -------
    q : :class:`pint.Quantity`
        Quantity converted from `value`, in specified units.
    """
    if isinstance(value, Quantity):
        q = value
    elif isinstance(value, numbers.Number):
        q = Quantity(value, units)
    else:
        q = Quantity(value)

    if q.dimensionless:
        return Quantity(q.m, units)
    return q.to(units)
