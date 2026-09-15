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
