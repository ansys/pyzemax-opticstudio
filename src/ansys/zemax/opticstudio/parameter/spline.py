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
