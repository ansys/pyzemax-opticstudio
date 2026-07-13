# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
#
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

"""Utilities relating to units."""

import numbers
from typing import TYPE_CHECKING, Optional, overload

import numpy as np
from pint.facets.plain import PlainUnit

from .. import Quantity, Unit
from ._type_aliases import (
    ConvertableToRealScalarQuantityTy,
    DoubleArrayQuantityTy,
    DoubleArrayTy,
    RealArrayQuantityTy,
    RealArrayTy,
    RealFlexTy,
    RealQuantityTy,
    RealValueOrQuantityTy,
)

if TYPE_CHECKING:
    from ..opsys import OpticalSystem


@overload
def to_quantity(value: ConvertableToRealScalarQuantityTy, units: str | PlainUnit) -> RealQuantityTy: ...
@overload
def to_quantity(value: DoubleArrayTy | DoubleArrayQuantityTy, units: str | PlainUnit) -> DoubleArrayQuantityTy: ...
@overload
def to_quantity(value: RealArrayTy | RealArrayQuantityTy, units: str | PlainUnit) -> RealArrayQuantityTy: ...
def to_quantity(value, units: str | PlainUnit):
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

    if q.units == Unit(""):
        return Quantity(q.m, units)
    return q.to(units)


def to_array_quantity(value: RealFlexTy, units: str | PlainUnit) -> RealArrayQuantityTy:
    """Make a :class:`pint.Quantity` instance with specified `units`, ensuring the magnitude is an array.

    Parameters
    ----------
    value : :class:`pint.Quantity` | float | int | str | list | :class:`numpy.ndarray`
        The value to convert to a quantity with the specified units.

    Returns
    -------
    q : :class:`pint.Quantity`
        Quantity converted from `value`, in specified units, with a magnitude that is a :class:`numpy.ndarray`.
    """
    q = to_quantity(value, units)
    if not isinstance(q.m, np.ndarray):
        q = Quantity(np.array([q.m]), q.units)
    return q  # pyright: ignore[reportReturnType]


@overload
def dimensionless_quantity(value: ConvertableToRealScalarQuantityTy) -> RealQuantityTy: ...
@overload
def dimensionless_quantity(value: DoubleArrayTy | DoubleArrayQuantityTy) -> DoubleArrayQuantityTy: ...
@overload
def dimensionless_quantity(value: RealArrayTy | RealArrayQuantityTy) -> RealArrayQuantityTy: ...
def dimensionless_quantity(value):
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


def get_lens_units(opsys: Optional["OpticalSystem"] = None) -> PlainUnit:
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
    from ..launcher import get_zos

    if opsys is None:
        opsys = get_zos().primary_system

    return opsys.lens_units


# fmt: off
@overload
def lens_quantity(value: ConvertableToRealScalarQuantityTy, opsys: Optional["OpticalSystem"] = None) -> RealQuantityTy: ... # noqa: E501
@overload
def lens_quantity(value: DoubleArrayTy | DoubleArrayQuantityTy, opsys: Optional["OpticalSystem"] = None) -> DoubleArrayQuantityTy: ... # noqa: E501
@overload
def lens_quantity(value: RealArrayTy | RealArrayQuantityTy, opsys: Optional["OpticalSystem"] = None) -> RealArrayQuantityTy: ... # noqa: E501
# fmt: on
def lens_quantity(value, opsys: Optional["OpticalSystem"] = None):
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


def array_lens_quantity(value: RealFlexTy, opsys: Optional["OpticalSystem"] = None) -> RealArrayQuantityTy:
    """Make an array :class:`pint.Quantity` instance with units equal to the system lens units.

    Parameters
    ----------
    value : :class:`pint.Quantity` | float | int | str | list | :class:`numpy.ndarray`
        The value to convert to a quantity with lens units.

    opsys : :class:`.SeqSystem` | :class:`.NscSystem`
        The optical system to open the analysis on. If not given then this will default
        to the primary system as given by :attr:`.ZOS.primary_system`.

    Returns
    -------
    q : :class:`pint.Quantity`
        Quantity converted from `value`, in lens units, with a magnitude that is a :class:`numpy.ndarray`.
    """
    return to_array_quantity(value, get_lens_units(opsys))


@overload
def value_magnitude(value: RealValueOrQuantityTy) -> float | int: ...
@overload
def value_magnitude(value: RealArrayQuantityTy | RealArrayTy) -> RealArrayTy: ...
@overload
def value_magnitude(value: str) -> str: ...
def value_magnitude(value):
    """Get the magnitude of a value if it is a :class:`pint.Quantity`, else the value itself.

    Parameters
    ----------
    value : :class:`pint.Quantity` | float | int | :class:`numpy.ndarray`
        The value to get the magnitude of.

    Returns
    -------
    mag : float | int | :class:`numpy.ndarray`
        The magnitude of the value.
    """
    return value.m if isinstance(value, Quantity) else value
