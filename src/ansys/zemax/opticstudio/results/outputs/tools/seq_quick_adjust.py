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

"""Result classes for Sequential Quick Adjust tool executions."""

from dataclasses import dataclass

from ....enums.tools import ToolType
from ....utilities._type_aliases import RealQuantityTy
from ..base import BaseExecMetadata
from .generic import ToolOutput


@dataclass(frozen=True, eq=False)
class SeqQuickAdjustExecMetadata(BaseExecMetadata):
    """Sequential quick adjust execution metadata."""

    parameter: str
    criterion: str
    initial_value: RealQuantityTy
    final_value: RealQuantityTy


class SeqQuickAdjustOutput(ToolOutput[SeqQuickAdjustExecMetadata]):
    """Results from the execution of :meth:`.SeqQuickAdjustTool.run`."""

    def __init__(self, metadata: SeqQuickAdjustExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(ToolType.QuickAdjust, metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """Brief description of the output."""
        return "Sequential Quick Adjust Execution"

    def delta_parameter(self) -> RealQuantityTy:
        """Get the change in the adjusted parameter due to quick adjust.

        Returns
        -------
        delta : :class:`pint.Quantity`
            The change in the adjusted parameter.
        """
        return self.metadata.final_value - self.metadata.initial_value
