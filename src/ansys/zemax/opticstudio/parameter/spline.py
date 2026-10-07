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

"""Cubic spline surface parameter classes."""

from pint.facets.plain import PlainQuantity

from ..enums.parameters import ParameterCategory
from .base import IntegerParameter, LensQuantityParameter
from .solvers.base import CommonParameterSolver


class CubicSplineSagParameter(LensQuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A sag sample parameter on a cubic spline surface."""

    _name = "Sag @"

    _category = ParameterCategory.SurfaceProfile

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, eighth: int, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(*args, **kwargs)
        self.__eighth = int(eighth)
        self._name_suffix = f" {self.eighth}/8 SDIA"

    @property
    def eighth(self) -> int:
        """Index of the sag sample, measured in eighths of the clear semi-diameter."""
        return self.__eighth


class NumSplineStepsParameter(IntegerParameter):
    """A parameter for the number of spline steps."""

    _name = "Number of Steps"

    _category = ParameterCategory.SurfaceProfile

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(vmin=4, vmax=240, *args, **kwargs)


class SplineStepSizeParameter(LensQuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A step size parameter on a spline surface."""

    _name = "Step Size"

    _category = ParameterCategory.SurfaceProfile

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]


class ExtendedCubicSplineSagParameter(LensQuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A sag sample parameter on an extended cubic spline surface."""

    _name = "Sag"

    _category = ParameterCategory.SurfaceProfile

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, step_number: int, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(*args, **kwargs)
        self.__step_number = int(step_number)
        self._name_suffix = f" ({self.step_number})"

    @property
    def step_number(self) -> int:
        """1-based sag sample index."""
        return self.__step_number
