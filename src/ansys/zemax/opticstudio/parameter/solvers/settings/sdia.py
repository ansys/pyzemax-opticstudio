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

"""Semi-diameter parameter solver settings."""

from dataclasses import dataclass

from ....enums.parameters import ParameterSolveType
from .base import (
    BaseParameterSolveSettings,
    BaseParameterSolveSettingsData,
)


@dataclass(frozen=True)
class AutomaticSDIASolveSettingsData(BaseParameterSolveSettingsData):
    """Data class for automatic SDIA solve settings."""

    _solve_type = ParameterSolveType.Automatic


class AutomaticSDIASolveSettings(BaseParameterSolveSettings[AutomaticSDIASolveSettingsData]):
    """Settings for automatically solving for a surface's semi-diameter."""

    data_class_type = AutomaticSDIASolveSettingsData


@dataclass(frozen=True)
class MaximumSDIASolveSettingsData(BaseParameterSolveSettingsData):
    """Data class for maximum SDIA solve settings."""

    _solve_type = ParameterSolveType.Maximum


class MaximumSDIASolveSettings(BaseParameterSolveSettings[MaximumSDIASolveSettingsData]):
    """Settings for solving for a surface's semi-diameter by maximizing it."""

    data_class_type = MaximumSDIASolveSettingsData
