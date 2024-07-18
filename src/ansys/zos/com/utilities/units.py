"""Utilities relating to units."""

import numbers

from .. import Quantity, Unit


def dimensionless_quantity(value: Quantity | numbers.Number) -> Quantity:
    """Make a :class:`pint.Quantity` instance with no units.

    This will raise a ``ValueError`` if the value passed in is a non-dimensionless
    quantity, or converts to a non-dimensionless quantity.

    Parameters
    ----------
    value : :class:`pint.Quantity` | float | int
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


def get_lens_units() -> Unit:
    """Get the system lens units associated with the current optical system.

    Returns
    -------
    unit : :class:`pint.Unit`
        The unit instance corresponding to the system lens units.
    """
    from .. import _SESSION

    return _SESSION.zos.optical_system.lens_units


def lens_quantity(value: Quantity | numbers.Number | str) -> Quantity:
    """Make a :class:`pint.Quantity` instance with units equal to the system lens units.

    Parameters
    ----------
    value : :class:`pint.Quantity` | float | int | str
        The value to convert to a quantity with lens units.

    Returns
    -------
    q : :class:`pint.Quantity`
        Quantity converted from `value`, in lens units.
    """
    return to_quantity(value, get_lens_units())


def to_quantity(value: Quantity | numbers.Number | str, units) -> Quantity:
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
