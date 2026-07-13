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

"""Irregular surface parameter classes."""

from pint.facets.plain import PlainQuantity

from .. import Unit
from .base import LensQuantityParameter, QuantityParameter
from .solvers.base import CommonParameterSolver


class IrregularSphericalParameter(LensQuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """Spherical aberration coefficient parameter for an Irregular surface."""

    _name = "Zs"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]


class IrregularAstigmatismParameter(LensQuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """Astigmatism coefficient parameter for an Irregular surface."""

    _name = "Za"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]


class IrregularComaParameter(LensQuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """Coma coefficient parameter for an Irregular surface."""

    _name = "Zc"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]


class IrregularAngleParameter(QuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """Orientation angle parameter for an Irregular surface."""

    _name = "Angle"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(Unit("degrees"), *args, **kwargs)
