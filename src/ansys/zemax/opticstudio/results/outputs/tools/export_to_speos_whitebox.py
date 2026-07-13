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

"""Result classes for Export to Speos Whitebox tool executions."""

from dataclasses import dataclass
from pathlib import Path

from ....enums.tools import ToolType
from ....utilities._type_aliases import RealQuantityTy
from ....utilities.strings import quoted
from ..base import BaseExecMetadata
from .generic import ToolOutput


@dataclass(frozen=True, eq=False)
class ExportToSpeosWhiteboxExecMetadata(BaseExecMetadata):
    """Execution metadata for Export to Speos Whitebox tool executions."""

    output_file: Path
    output_file_size: RealQuantityTy
    error_code: int

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "output_file": "Output File",
        "output_file_size": "Output File Size",
        "error_code": "Error Code",
    }

    _value_formatter = {
        **BaseExecMetadata._value_formatter,
        "output_file": quoted,
        "output_file_size": "~#P",
    }


class ExportToSpeosWhiteboxOutput(ToolOutput[ExportToSpeosWhiteboxExecMetadata]):
    """Output for Export to Speos Whitebox tool executions."""

    def __init__(self, metadata: ExportToSpeosWhiteboxExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(ToolType.ExportToSpeosWhitebox, metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """Description of the output."""
        return "Export to Speos Whitebox"

    def delete_output_file(self) -> bool:
        """Delete the exported Whitebox file.

        Returns
        -------
        success : bool
            True if the file was deleted, False otherwise.
        """
        if not self.metadata.output_file.is_file():
            return False

        self.metadata.output_file.unlink()
        return not self.metadata.output_file.exists()
