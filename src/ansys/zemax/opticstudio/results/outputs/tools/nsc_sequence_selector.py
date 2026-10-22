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

"""Result classes for NSC sequence selector tool executions."""

from dataclasses import dataclass
import logging

from ....enums.tools import ToolType
from ....utilities.strings import quoted
from ..base import BaseExecMetadata
from .generic import ToolOutput

logger = logging.getLogger(__name__)


@dataclass(frozen=True, eq=False)
class NscSequenceGenerationExecMetadata(BaseExecMetadata):
    """Non-sequential sequence generation execution metadata."""

    num_sequences: int
    """Number of sequences generated."""
    groups: list[str]
    """List of names of groups generated."""

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "num_sequences": "Number of Sequences Generated",
        "groups": "Groups Generated",
    }

    _value_formatter = {
        **BaseExecMetadata._value_formatter,
        "groups": lambda groups: ", ".join(quoted(group) for group in groups),
    }


class NscSequenceGenerationOutput(ToolOutput[NscSequenceGenerationExecMetadata]):
    """Results from the execution of sequence generation."""

    def __init__(self, metadata: NscSequenceGenerationExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(ToolType.SequenceSelector, metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """Brief description of the output."""
        return "NSC Sequence Generation Execution"
