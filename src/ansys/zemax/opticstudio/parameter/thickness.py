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

"""Surface thickness parameter classes."""

from ..enums.parameters import ParameterCategory
from .base import LensQuantityParameter
from .solvers.thickness import ThicknessParameterSolver


class ThicknessParameter(LensQuantityParameter[ThicknessParameterSolver]):
    """A surface thickness type parameter."""

    _name = "Thickness"

    _category = ParameterCategory.Thickness

    _solver_class_type = ThicknessParameterSolver


class FocalLengthParameter(LensQuantityParameter):
    """A focal length type parameter."""

    _name = "Focal Length"
