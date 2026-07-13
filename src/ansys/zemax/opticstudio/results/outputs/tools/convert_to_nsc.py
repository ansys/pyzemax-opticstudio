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
    num_detectors: int
    num_grid_sag_surfs: int
    stop_object: BasicEditorRowInfo | None

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "num_sources": "Number of Sources",
        "num_detectors": "Number of Detectors",
        "num_grid_sag_surfs": "Number of Grid Sag Surfaces",
    }


class ConvertToNscOutput(ToolOutput[ConvertToNscExecMetadata]):
    """Results from the execution of :meth:`.ConvertToNSCTool.run`."""

    def __init__(self, opsys: NscSystem, metadata: ConvertToNscExecMetadata, *args, **kwargs):
        """Construct the output."""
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
