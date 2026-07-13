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

"""Atmospheric surface parameter classes."""

from pint.facets.plain import PlainQuantity

from .. import Unit
from ..enums.parameters import ParameterCategory
from .base import DimensionlessFloatParameter, QuantityParameter
from .solvers.base import CommonParameterSolver


class ZenithParameter(QuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A zenith angle parameter."""

    _name = "Zenith"

    _category = ParameterCategory.TiltAngle

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(Unit("degrees"), *args, **kwargs)


class AtmosphericHeightParameter(QuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """An observer height parameter."""

    _name = "Height"

    _category = ParameterCategory.Position

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(Unit("m"), *args, **kwargs)


class AtmosphericTemperatureParameter(QuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """An ambient temperature parameter."""

    _name = "Temperature"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(Unit("K"), *args, **kwargs)


class AtmosphericPressureParameter(QuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """An atmospheric pressure parameter."""

    _name = "Pressure"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(Unit("millibar"), *args, **kwargs)


class AtmosphericHumidityParameter(DimensionlessFloatParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """A relative humidity parameter."""

    _name = "Humidity"

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]


class AtmosphericLatitudeParameter(QuantityParameter[CommonParameterSolver[PlainQuantity[float]]]):
    """An observer latitude parameter."""

    _name = "Latitude"

    _category = ParameterCategory.TiltAngle

    _solver_class_type = CommonParameterSolver[PlainQuantity[float]]

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(Unit("degrees"), *args, **kwargs)
