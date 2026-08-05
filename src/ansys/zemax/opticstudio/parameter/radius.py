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

"""Radius of curvature, and related, parameter classes."""

from typing import Literal

from pint.facets.plain import PlainQuantity

from ..enums.parameters import ParameterCategory
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ..utilities.math import curv_from_radius, radius_from_curv
from ..utilities.refs import get_owning_opsys
from ..utilities.units import get_lens_units
from .base import DimensionlessFloatParameter, LensQuantityParameter, QuantityParameter, T_SolverType
from .solvers.base import CommonParameterSolver
from .solvers.curvature import SeqCurvatureParameterSolver


class RadiusOfCurvParameter(LensQuantityParameter[T_SolverType]):
    """A radius of curvature type parameter."""

    _name = "Radius"

    _category = ParameterCategory.Curvature
    _cmap_cutoffs = (0.0,)

    def __init__(self, axis: Literal["x", "y"] | None = None, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(*args, **kwargs)
        self.__axis: Literal["x", "y"] | None = axis
        if self.axis is not None:
            self._name_suffix = f" {self.axis}"

    @property
    def axis(self) -> Literal["x", "y"] | None:
        """The axis this radius of curvature applies to, if applicable."""
        return self.__axis


class SeqRadiusOfCurvParameter(RadiusOfCurvParameter[SeqCurvatureParameterSolver]):
    """A radius of curvature parameter on a sequential surface."""

    _solver_class_type = SeqCurvatureParameterSolver


class NscRadiusOfCurvParameter(RadiusOfCurvParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A radius of curvature parameter on a non-sequential surface."""

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]


class CurvatureAuxParameter(QuantityParameter[T_SolverType]):
    """A curvature type parameter.

    This is effectively the reciprocal of a :class:`.RadiusOfCurvParameter`, in which
    the same underlying cell will be used with the inversion operations applied
    automatically in the value property getter / setter.
    """

    _name = "Curvature"
    _linked_name = "Radius"

    _category = ParameterCategory.Curvature
    _cmap_cutoffs = (0.0,)

    def __init__(self, axis: Literal["x", "y"] | None = None, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(lambda: get_lens_units(get_owning_opsys(self)) ** -1, *args, **kwargs)
        self.__axis: Literal["x", "y"] | None = axis
        if self.axis is not None:
            self._name_suffix = f" {self.axis}"

    @property
    def axis(self) -> Literal["x", "y"] | None:
        """The axis this curvature applies to, if applicable."""
        return self.__axis

    def _default_converter(self, value) -> RealQuantityTy:
        return curv_from_radius(value, opsys=get_owning_opsys(self))

    def _default_validator(self, name: str, value: ConvertableToRealScalarQuantityTy) -> RealQuantityTy:
        return radius_from_curv(super()._default_validator(name, value), opsys=get_owning_opsys(self))


class SeqCurvatureAuxParameter(CurvatureAuxParameter[SeqCurvatureParameterSolver]):
    """A curvature parameter on a sequential surface."""

    _solver_class_type = SeqCurvatureParameterSolver


class NscCurvatureAuxParameter(CurvatureAuxParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A curvature parameter on a non-sequential surface."""

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]


class CurvatureParameter(QuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A non-auxiliary curvature type parameter."""

    _name = "Curvature"

    _category = ParameterCategory.Curvature

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, axis: Literal["x", "y"] | None = None, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(lambda: get_lens_units(get_owning_opsys(self)) ** -1, *args, **kwargs)
        self.__axis: Literal["x", "y"] | None = axis
        if self.axis is not None:
            self._name_suffix = f" {self.axis}"

    @property
    def axis(self) -> Literal["x", "y"] | None:
        """The axis this curvature applies to, if applicable."""
        return self.__axis


class OpticalPowerParameter(QuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """An optical power type parameter."""

    _name = "Optical Power"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, axis: Literal["x", "y"] | None = None, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(lambda: get_lens_units(get_owning_opsys(self)) ** -1, *args, **kwargs)
        self.__axis: Literal["x", "y"] | None = axis
        if self.axis is not None:
            self._name_suffix = f" {self.axis}"

    @property
    def axis(self) -> Literal["x", "y"] | None:
        """The axis this optical power applies to, if applicable."""
        return self.__axis


class ConicParameter(DimensionlessFloatParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A conic constant type parameter."""

    _name = "Conic"

    _category = ParameterCategory.SurfaceProfile

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, axis: Literal["x", "y"] | None = None, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(*args, **kwargs)
        self.__axis: Literal["x", "y"] | None = axis
        if self.axis is not None:
            self._name_suffix = f" {self.axis}"

    @property
    def axis(self) -> Literal["x", "y"] | None:
        """The axis this conic constant applies to, if applicable."""
        return self.__axis
