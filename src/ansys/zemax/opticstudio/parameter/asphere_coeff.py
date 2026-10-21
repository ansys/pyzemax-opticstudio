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

"""Aspheric coefficient parameter classes."""

from typing import Literal

from pint.facets.plain import PlainQuantity

from ..enums.parameters import ParameterCategory
from ..utilities.refs import get_owning_opsys
from ..utilities.strings import power_superscript
from ..utilities.units import get_lens_units
from .base import IntegerParameter, LensQuantityParameter, QuantityParameter
from .solvers.base import CommonParameterSolver


class NormalizationRadiusParameter(LensQuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A normalization radius type parameter."""

    _name = "Norm Radius"

    _category = ParameterCategory.SurfaceProfile

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]


class NumPolynomialTermsParameter(IntegerParameter):
    """A parameter for the number of polynomial coefficients."""

    _name = "Number of Terms"

    _category = ParameterCategory.SurfaceProfile

    def __init__(self, max_terms: int, min_terms: int = 0, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(vmin=min_terms, vmax=max_terms, *args, **kwargs)


class SurfaceRadialPowerCoeffParameter(QuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """An aspheric surface coefficient type parameter."""

    _name = "Alpha"

    _category = ParameterCategory.SurfaceProfile

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, radial_order: int, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        # Asphere coefficients must have units <lens_units>^{1 - n} where
        # n is the corresponding order of the radial term, in order for
        # the coeff * r^n to have units equal to <lens_units>
        super().__init__(lambda: get_lens_units(get_owning_opsys(self)) ** (1 - radial_order), *args, **kwargs)
        self.__order = radial_order
        self._name_suffix = f" (r{power_superscript(self.order)})"

    @property
    def order(self) -> int:
        """The radial order associated with this term."""
        return self.__order


class NormalizedSurfaceRadialPowerCoeffParameter(LensQuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A normalized aspheric surface coefficient type parameter."""

    _name = "Alpha"

    _category = ParameterCategory.SurfaceProfile

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, radial_order: int, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(*args, **kwargs)
        self.__order = radial_order
        self._name_suffix = f" (r{power_superscript(self.order)})"

    @property
    def order(self) -> int:
        """The radial order associated with this term."""
        return self.__order


class ZernikeStandardCoefficientParameter(LensQuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A Zernike Standard coefficient parameter."""

    _name = "A"

    _category = ParameterCategory.SurfaceProfile

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, term: int, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(*args, **kwargs)
        self.__term = term
        self._name_suffix = f"{self.term}"

    @property
    def term(self) -> int:
        """The Zernike term index associated with this coefficient."""
        return self.__term


class SurfacePolynomialCoeffParameter(QuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A polynomial term coefficient parameter."""

    _name = "Gamma"

    _category = ParameterCategory.SurfaceProfile

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, axis: Literal["x", "y"], order: int, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(lambda: get_lens_units(get_owning_opsys(self)) ** (1 - order), *args, **kwargs)
        self.__axis: Literal["x", "y"] = axis
        self.__order = order
        self._name_suffix = f" ({self.axis}{power_superscript(self.order)})"

    @property
    def axis(self) -> Literal["x", "y"]:
        """The axis associated with this term, either 'x' or 'y'."""
        return self.__axis

    @property
    def order(self) -> int:
        """The order associated with this term."""
        return self.__order


class NormalizedExtendedSurfacePolynomialCoeffParameter(
    LensQuantityParameter[CommonParameterSolver[PlainQuantity[float]]]
):
    """A normalized extended polynomial term coefficient parameter."""

    _name = "A"

    _category = ParameterCategory.SurfaceProfile

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, order_x: int, order_y: int, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(*args, **kwargs)
        self.__order_x = order_x
        self.__order_y = order_y
        if self.order_y == 0:
            if self.order_x == 1:
                self._name_suffix = "(x)"
            else:
                self._name_suffix = f"(x{power_superscript(self.order_x)})"
        elif self.order_x == 0:
            if self.order_y == 1:
                self._name_suffix = "(y)"
            else:
                self._name_suffix = f"(y{power_superscript(self.order_y)})"
        else:
            x_part = "x" if self.order_x == 1 else f"x{power_superscript(self.order_x)}"
            y_part = "y" if self.order_y == 1 else f"y{power_superscript(self.order_y)}"
            self._name_suffix = f"({x_part}{y_part})"

    @property
    def order_x(self) -> int:
        """The x-axis order associated with this term."""
        return self.__order_x

    @property
    def order_y(self) -> int:
        """The y-axis order associated with this term."""
        return self.__order_y
