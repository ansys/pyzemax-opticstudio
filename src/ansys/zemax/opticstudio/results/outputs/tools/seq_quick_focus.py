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

"""Result classes for Sequential Quick Focus tool executions."""

from dataclasses import dataclass

from ....enums.tools import ToolType
from ....utilities._type_aliases import RealQuantityTy
from ..base import BaseExecMetadata
from .generic import ToolOutput


@dataclass(frozen=True, eq=False)
class SeqQuickFocusExecMetadata(BaseExecMetadata):
    """Sequential quick focus execution metadata."""

    criterion: str
    """Criterion used for the quick focus."""
    use_centroid: bool
    """Whether the centroid was used for the quick focus."""
    initial_back_thickness: RealQuantityTy
    """Initial back surface thickness before quick focus."""
    final_back_thickness: RealQuantityTy
    """Final back surface thickness after quick focus."""

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "use_centroid": "Used Centroid",
    }


class SeqQuickFocusOutput(ToolOutput[SeqQuickFocusExecMetadata]):
    """Results from the execution of :meth:`.SeqQuickFocus.run`."""

    def __init__(self, metadata: SeqQuickFocusExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(ToolType.QuickFocus, metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """Brief description of the output."""
        return "Sequential Quick Focus Execution"

    def delta_back_thickness(self) -> RealQuantityTy:
        """Get the change in back surface thickness due to quick focus.

        Returns
        -------
        delta : :class:`pint.Quantity`[float]
            The change in back surface thickness.
        """
        return self.metadata.final_back_thickness - self.metadata.initial_back_thickness
