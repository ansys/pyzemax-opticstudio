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
