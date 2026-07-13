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

"""Diffraction-related parameters."""

import math

from pint.facets.plain import PlainQuantity

from .. import Unit
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ..utilities.units import to_quantity
from .base import IntegerParameter, QuantityParameter
from .solvers.base import CommonParameterSolver


class GratingFrequencyParameter(QuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A grating frequency type parameter."""

    _name = "Grating Frequency"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(Unit("1/um"), *args, **kwargs)


class GratingSpacingAuxParameter(QuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A grating spacing auxiliary type parameter.

    This is effectively the reciprocal of a :class:`.GratingFrequencyParameter`, in which
    the same underlying cell will be used with the inversion operations applied
    automatically in the value property getter / setter.
    """

    _name = "Grating Spacing"
    _linked_name = "Grating Frequency"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(Unit("um"), *args, **kwargs)

    def _default_converter(self, value) -> RealQuantityTy:
        gd = to_quantity(value, self._get_units() ** -1)
        return 1.0 / gd if gd != 0.0 else to_quantity(math.inf, self._get_units())

    def _default_validator(self, name: str, value: ConvertableToRealScalarQuantityTy) -> RealQuantityTy:
        qv = super()._default_validator(name, value)
        return 1.0 / qv if qv != 0.0 else to_quantity(math.inf, self._get_units() ** -1)


class DiffractionOrderParameter(IntegerParameter[CommonParameterSolver[int]]):
    """A diffraction order type parameter."""

    _name = "Diffraction Order"

    _solver_class_type = CommonParameterSolver[int]
