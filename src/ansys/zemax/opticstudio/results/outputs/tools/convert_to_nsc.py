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

"""Result classes for sequential to non-sequential conversion tool executions."""

from dataclasses import dataclass

from ....editor_row_base import BasicEditorRowInfo
from ....enums.tools import ToolType
from ....opsys.nsc import NscSystem
from ..base import BaseExecMetadata
from .generic import ToolOutput


@dataclass(frozen=True, eq=False)
class ConvertToNscExecMetadata(BaseExecMetadata):
    """Sequential to non-sequential conversion execution metadata."""

    num_sources: int
    """Number of source objects generated during the sequential to non-sequential conversion."""
    num_detectors: int
    """Number of detector objects generated during the sequential to non-sequential conversion."""
    num_grid_sag_surfs: int
    """Number of grid sag surfaces generated during the sequential to non-sequential conversion."""
    stop_object: BasicEditorRowInfo | None
    """Information about a possible STOP object generated during the sequential to non-sequential conversion."""

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "num_sources": "Number of Sources",
        "num_detectors": "Number of Detectors",
        "num_grid_sag_surfs": "Number of Grid Sag Surfaces",
    }


class ConvertToNscOutput(ToolOutput[ConvertToNscExecMetadata]):
    """Results from the execution of :meth:`.ConvertToNSCTool.run`."""

    def __init__(self, opsys: NscSystem, metadata: ConvertToNscExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(ToolType.ConvertToNSCGroup, metadata, *args, **kwargs)
        self.__opsys = opsys

    @property
    def description(self) -> str:
        """Brief description of the output."""
        return "Sequential to Non-Sequential Conversion Execution"

    @property
    def opsys(self) -> NscSystem:
        """The non-sequential system resulting from the conversion."""
        return self.__opsys
