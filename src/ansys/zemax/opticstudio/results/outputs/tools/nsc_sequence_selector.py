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
    groups: list[str]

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
        """Construct the output."""
        super().__init__(ToolType.SequenceSelector, metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """Brief description of the output."""
        return "NSC Sequence Generation Execution"
