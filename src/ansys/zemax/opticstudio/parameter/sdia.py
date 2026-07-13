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

"""Semi-diameter type parameter classes."""

from typing import Literal

from pint.facets.plain import PlainQuantity

from ..enums.parameters import ParameterCategory
from .base import LensQuantityParameter, T_SolverType
from .solvers.base import CommonParameterSolver
from .solvers.sdia import ChipZoneParameterSolver, ClearSDIAParameterSolver, MechanicalSDIAParameterSolver


class ChipZoneParameter(LensQuantityParameter[ChipZoneParameterSolver]):
    """A chip zone type parameter."""

    _name = "Chip Zone"

    _category = ParameterCategory.SDIA

    _solver_class_type = ChipZoneParameterSolver


class TransverseLengthParameter(LensQuantityParameter[T_SolverType]):
    """Base class for half-width, semi-diameter, and aperture type parameters."""

    def __init__(self, axis: Literal["x", "y"] | None = None, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(*args, **kwargs)
        self.__axis: Literal["x", "y"] | None = axis
        if self.axis is not None:
            self._name_suffix = f" {self.axis}"

    @property
    def axis(self) -> Literal["x", "y"] | None:
        """The axis, either 'x' or 'y', or ``None``."""
        return self.__axis


class MinApertureParameter(TransverseLengthParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A minimum aperture type parameter."""

    _name = "Min. Aperture"

    _category = ParameterCategory.Aperture

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]


class MaxApertureParameter(TransverseLengthParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A maximum aperture type parameter."""

    _name = "Max. Aperture"

    _category = ParameterCategory.Aperture

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]


class ClearSDIAParameter(TransverseLengthParameter[ClearSDIAParameterSolver]):
    """A clear semi-diameter type parameter."""

    _name = "Clear SDIA"

    _category = ParameterCategory.SDIA

    _solver_class_type = ClearSDIAParameterSolver


class MechSDIAParameter(TransverseLengthParameter[MechanicalSDIAParameterSolver]):
    """A mechanical semi-diameter type parameter."""

    _name = "Mech SDIA"

    _category = ParameterCategory.SDIA

    _solver_class_type = MechanicalSDIAParameterSolver


class HalfWidthParameter(TransverseLengthParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A half-width type parameter."""

    _name = "Half Width"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]


class ZHalfWidthParameter(LensQuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A Z half-width type parameter."""

    _name = "Half Width"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(*args, **kwargs)
        self._name_suffix = f" {self.axis}"

    @property
    def axis(self) -> Literal["z"]:
        """The z-axis."""
        return "z"


class ClearHalfWidthParameter(HalfWidthParameter):
    """A clear half-width type parameter."""

    _name = "Clear Half Width"

    _category = ParameterCategory.SDIA


class MechHalfWidthParameter(HalfWidthParameter):
    """A mechanical half-width type parameter."""

    _name = "Mech Half Width"

    _category = ParameterCategory.SDIA


class MinHalfWidthParameter(HalfWidthParameter):
    """A half-width type parameter."""

    _name = "Min. Half Width"

    _category = ParameterCategory.SDIA


class MaxHalfWidthParameter(HalfWidthParameter):
    """A half-width type parameter."""

    _name = "Max. Half Width"

    _category = ParameterCategory.SDIA


class RadialSizeParameter(LensQuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A parameter representing the radial size of a spherical or cylindrical object."""

    _name = "Radial Size"

    _category = ParameterCategory.SDIA

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]
