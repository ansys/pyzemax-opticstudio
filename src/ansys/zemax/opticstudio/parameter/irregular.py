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
