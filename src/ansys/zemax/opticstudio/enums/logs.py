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

"""Logging-related enums."""

from enum import IntEnum
from typing import Literal


class ActionSystemStatusLogVerbosity(IntEnum):
    """Verbosity levels for action on system status logs."""

    Off = 0
    FullSystemChanges = 10
    StructuralChanges = 20
    MajorValueChanges = 30
    MinorValueChanges = 40
    All = 50


_Ty_ActionSystemStatusLogVerbosity = Literal[
    "Off",
    "FullSystemChanges",
    "StructuralChanges",
    "MajorValueChanges",
    "MinorValueChanges",
    "All",
]
