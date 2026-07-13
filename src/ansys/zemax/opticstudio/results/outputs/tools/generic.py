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

"""Generic tool output classes."""

import logging

from .. import Output
from ....enums.tools import ToolType
from ..base import T_ExecMetaData

logger = logging.getLogger(__name__)


class ToolOutput(Output[T_ExecMetaData]):
    """Base class for storing tool results."""

    def __init__(self, tool_type: ToolType, *args, **kwargs):
        """Construct the output."""
        super().__init__(*args, **kwargs)

        self.__tool_type = tool_type

    @property
    def description(self) -> str:
        """A brief, one-liner description of what the output represents."""
        return f"{self.tool_type.name} Execution"

    @property
    def tool_type(self) -> ToolType:
        """The tool type which produced this output."""
        return self.__tool_type
