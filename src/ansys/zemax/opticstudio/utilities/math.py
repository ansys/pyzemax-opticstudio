# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
#
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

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
    radius : :class:`pint.Quantity` | float | int | str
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
    curv : :class:`pint.Quantity` | float | int | str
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
