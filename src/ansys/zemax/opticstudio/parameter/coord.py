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

"""Coordinate break parameter classes."""

import math
from typing import Literal

from pint.facets.plain import PlainQuantity

from .. import Unit
from ..enums.parameters import ParameterCategory
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ..utilities.units import dimensionless_quantity
from .base import DimensionlessFloatParameter, LensQuantityParameter, QuantityParameter
from .solvers.base import CommonParameterSolver


# TODO (sjr) Define the available solve types for this class
class DecenterParameter(LensQuantityParameter):
    """A decenter type parameter."""

    _name = "Dec"

    _category = ParameterCategory.Decenter

    _default_cmap = "cet_CET_CBTD1"

    def __init__(self, axis: Literal["x", "y"], *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(*args, **kwargs)
        self.__axis: Literal["x", "y"] = axis
        self._name_suffix = f"-{self.axis}"

    @property
    def axis(self) -> Literal["x", "y"]:
        """The direction, either 'x' or 'y', of the decenter."""
        return self.__axis


class PositionParameter(LensQuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A coordinate position type parameter."""

    _name = ""

    _category = ParameterCategory.Position

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, axis: Literal["x", "y", "z"], number: int | None = None, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(*args, **kwargs)
        self.__axis: Literal["x", "y", "z"] = axis
        self.__number: int | None = number
        self._name_suffix = f"{self.axis}"
        if self.number is not None:
            self._name_suffix += f"{self.number}"

    @property
    def axis(self) -> Literal["x", "y", "z"]:
        """The axis, either 'x','y' or 'z'."""
        return self.__axis

    @property
    def number(self) -> int | None:
        """The number of the position parameter, if applicable."""
        return self.__number


# TODO (sjr) May need a separate tilt parameter class for sequential coordinate breaks, as the
#            available solve types may differ quite a bit.
class TiltParameter(QuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A tilt angle type parameter."""

    _name = "Tilt"

    _category = ParameterCategory.TiltAngle

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    _default_cmap = "cet_CET_CBTD1"

    def __init__(self, axis: Literal["x", "y", "z"], *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(Unit("degrees"), *args, **kwargs)
        self.__axis: Literal["x", "y", "z"] = axis
        self._name_suffix = f"-{self.axis}"

    @property
    def axis(self) -> Literal["x", "y", "z"]:
        """The axis about which the tilt applies, one of 'x', 'y', or 'z'."""
        return self.__axis


class TransverseAngleParameter(QuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A transverse angle type parameter."""

    _name = "Angle"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, axis: Literal["x", "y"], *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(Unit("degrees"), *args, **kwargs)
        self.__axis: Literal["x", "y"] = axis
        self._name_suffix = f" {self.axis}"

    @property
    def axis(self) -> Literal["x", "y"]:
        """The axis, either 'x' or 'y'."""
        return self.__axis


class MinTransverseAngleParameter(TransverseAngleParameter):
    """A minimum transverse angle type parameter."""

    _name = "Min. Angle"


class MaxTransverseAngleParameter(TransverseAngleParameter):
    """A maximum transverse angle type parameter."""

    _name = "Max. Angle"


class MaxPolarAngleParameter(QuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A maximum polar angle type parameter."""

    _name = "Max. Polar Angle"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(Unit("degrees"), *args, **kwargs)


class TangentAngleParameter(DimensionlessFloatParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A tangent of an angle type parameter."""

    _name = "Tan \u03b8"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    _default_cmap = "cet_CET_CBTD1"

    def __init__(self, axis: Literal["x", "y"], *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(*args, **kwargs)
        self.__axis: Literal["x", "y"] = axis
        self._name_suffix = f" {self.axis}"

    @property
    def axis(self) -> Literal["x", "y"]:
        """The axis, either 'x' or 'y'."""
        return self.__axis


class AngleFromTangentAuxParameter(QuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """An angle from tangent type parameter."""

    _name = "Angle"
    _linked_name = "Tan \u03b8"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    _default_cmap = "cet_CET_CBTD1"

    def __init__(self, axis: Literal["x", "y"], *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(Unit("degrees"), *args, **kwargs)
        self.__axis: Literal["x", "y"] = axis
        self._name_suffix = f" {self.axis}"

    def _default_converter(self, value) -> RealQuantityTy:
        tan_theta = dimensionless_quantity(value)
        return super()._default_converter(math.degrees(math.atan(tan_theta.m)))

    def _default_validator(self, name: str, value: ConvertableToRealScalarQuantityTy) -> RealQuantityTy:
        theta = super()._default_validator(name, value)
        return dimensionless_quantity(math.tan(math.radians(theta.m)))

    @property
    def axis(self) -> Literal["x", "y"]:
        """The axis, either 'x' or 'y'."""
        return self.__axis
