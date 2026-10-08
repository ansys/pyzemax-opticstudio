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
    """Name of the parameter which was adjusted."""
    criterion: str
    """Criterion used for the quick adjust."""
    initial_value: RealQuantityTy
    """Initial value of the parameter before quick adjust."""
    final_value: RealQuantityTy
    """Final value of the parameter after quick adjust."""


class SeqQuickAdjustOutput(ToolOutput[SeqQuickAdjustExecMetadata]):
    """Results from the execution of :meth:`.SeqQuickAdjustTool.run`."""

    def __init__(self, metadata: SeqQuickAdjustExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(ToolType.QuickAdjust, metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """Brief description of the output."""
        return "Sequential Quick Adjust Execution"

    def delta_parameter(self) -> RealQuantityTy:
        """Get the change in the adjusted parameter due to quick adjust.

        Returns
        -------
        delta : :class:`pint.Quantity`[float]
            The change in the adjusted parameter.
        """
        return self.metadata.final_value - self.metadata.initial_value
