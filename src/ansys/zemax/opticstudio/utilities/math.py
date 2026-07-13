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

"""Mathematical utility functions."""

import math
from typing import Literal

from ._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from .units import get_lens_units, lens_quantity, to_quantity


def curv_from_radius(radius: ConvertableToRealScalarQuantityTy | str, opsys=None) -> RealQuantityTy:
    """Compute the curvature from a radius value.

    This will return an infinite-valued quantity if `radius` is zero.

    Parameters
    ----------
    radius : :class:`pint.Quantity` | float | str
        The radius value to compute the curvature from.

    opsys : :class:`.SeqSystem` | :class:`.NscSystem`
        The optical system to open the analysis on. If not given then this will default
        to the primary system as given by :attr:`.ZOS.primary_system`.

    Returns
    -------
    curv : :class:`pint.Quantity`
        Curvature quantity computed from `radius`, in the reciprocal of `opsys` lens units.
    """
    radius = lens_quantity(radius, opsys=opsys)
    return 1.0 / radius if radius != 0.0 else to_quantity(math.inf, 1 / get_lens_units(opsys))


def radius_from_curv(curv: ConvertableToRealScalarQuantityTy | str, opsys=None) -> RealQuantityTy:
    """Compute the radius from a curvature value.

    This will return an infinite-valued quantity if `curv` is zero.

    Parameters
    ----------
    curv : :class:`pint.Quantity` | float | str
        The curvature value to compute the radius from.

    opsys : :class:`.SeqSystem` | :class:`.NscSystem`
        The optical system to open the analysis on. If not given then this will default
        to the primary system as given by :attr:`.ZOS.primary_system`.

    Returns
    -------
    radius : :class:`pint.Quantity`
        Radius quantity computed from `curv`, in `opsys` lens units.
    """
    qcurv = to_quantity(curv, 1 / get_lens_units(opsys))
    return 1.0 / qcurv if qcurv != 0.0 else lens_quantity(math.inf, opsys)


def sign(x) -> Literal[-1, 0, 1]:
    """Compute the sign of a number.

    Parameters
    ----------
    x : Any
        A value which supports comparisons.

    Returns
    -------
    sgn : int
        The sign of `x`.
    """
    return (x > 0) - (x < 0)
