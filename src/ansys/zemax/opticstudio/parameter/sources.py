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

"""Parameters associated with non-sequential source objects."""

from typing import Literal

from pint.facets.plain import PlainQuantity

from ..utilities.refs import get_owning_opsys
from .base import (
    DimensionlessFloatParameter,
    IntegerParameter,
    LensQuantityParameter,
    QuantityParameter,
)
from .solvers.base import CommonParameterSolver
from .validation import _BoundsValidator


class NumRaysParameter(IntegerParameter[CommonParameterSolver[int]]):
    """A number of rays type parameter."""

    _name = "Num"

    _solver_class_type = CommonParameterSolver[int]

    def __init__(self, rays_type: str, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(vmin=0, *args, **kwargs)
        self._name_suffix = f" {rays_type} rays"


class PowerParameter(QuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A power type parameter."""

    _name = "Power"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__("W", *args, **kwargs)


class WavenumberParameter(IntegerParameter[CommonParameterSolver[int]]):
    """A wave-number type parameter."""

    _name = "Wave Number"

    _solver_class_type = CommonParameterSolver[int]

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(
            vmin=0,
            vmax=lambda: get_owning_opsys(self).system_data.wavelengths.num,
            *args,
            **kwargs,
        )


class SourceDistanceParameter(LensQuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A parameter representing distance along the local z-axis from source point to object."""

    _name = "Source Distance"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]


class CosineExponentParameter(DimensionlessFloatParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A parameter representing power on cosine term of cosine distribution for a source."""

    _name = "Cn"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]


class GaussDistributionParameter(DimensionlessFloatParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A parameter representing a term in a Gaussian distribution for a source."""

    _name = "Gauss"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, axis: Literal["x", "y"], *args, **kwargs):
        """Construct from the underlying cell object."""
        super().__init__(*args, **kwargs)
        self.__axis: Literal["x", "y"] = axis
        self._name_suffix = f" {self.axis}"

    @property
    def axis(self) -> Literal["x", "y"]:
        """The axis, either 'x' or 'y'."""
        return self.__axis


class DirectionCosineParameter(DimensionlessFloatParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A parameter representing a source ray direction cosine."""

    _name = "Direction Cosine"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, cosine: Literal["l", "m", "n"], *args, **kwargs):
        """Construct from the underlying cell object."""
        kwargs.setdefault("validator", _BoundsValidator(-1.0, 1.0))
        super().__init__(*args, **kwargs)
        self.__cosine: Literal["l", "m", "n"] = cosine
        self._name_suffix = f" {self.cosine}"

    @property
    def cosine(self) -> Literal["l", "m", "n"]:
        """The direction cosine component, either 'l', 'm', or 'n'."""
        return self.__cosine


class ConeAngleParameter(QuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A cone angle type parameter."""

    _name = "Cone angle"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__("degrees", *args, **kwargs)
