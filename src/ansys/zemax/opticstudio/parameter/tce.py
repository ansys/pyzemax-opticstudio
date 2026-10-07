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

"""Thermal coefficient of expansion parameter classes."""

from .. import Unit
from ..enums.parameters import ParameterCategory
from .base import QuantityParameter
from .solvers.tce import TCEParameterSolver


class TCEParameter(QuantityParameter[TCEParameterSolver]):
    """A thermal coefficient of expansion parameter type."""

    _name = "TCE"

    _category = ParameterCategory.Thermal

    _solver_class_type = TCEParameterSolver

    def __init__(self, *args, **kwargs):
        """Initialize a TCEParameter instance."""
        super().__init__(Unit("1/MK"), *args, **kwargs)
