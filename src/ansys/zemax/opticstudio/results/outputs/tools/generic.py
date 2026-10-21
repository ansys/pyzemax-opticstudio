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

"""Generic tool output classes."""

import logging

from .. import Output
from ....enums.tools import ToolType
from ..base import T_ExecMetaData

logger = logging.getLogger(__name__)


class ToolOutput(Output[T_ExecMetaData]):
    """Base class for storing tool results."""

    def __init__(self, tool_type: ToolType, *args, **kwargs):
        """Initialize the output."""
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
