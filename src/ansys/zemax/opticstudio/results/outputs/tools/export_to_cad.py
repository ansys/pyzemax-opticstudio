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

"""Result classes for Export CAD tool executions."""

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from ....enums.tools import ToolType
from ....utilities._type_aliases import RealQuantityTy
from ....utilities.strings import quoted
from ..base import BaseExecMetadata
from .generic import ToolOutput


@dataclass(frozen=True, eq=False)
class ExportToCADExecMetadata(BaseExecMetadata):
    """Execution metadata for Export CAD tool executions."""

    output_file: Path
    file_type: str
    file_size: RealQuantityTy
    configuration_mode: Literal["current", "single", "all-by-file", "all-by-layer", "all-at-once"]
    configuration: int | None
    wavelength: int | Literal["all"]
    field: int | Literal["all"]
    first_surface: int | None
    last_surface: int | None
    first_object: int | None
    last_object: int | None

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "output_file": "Output File",
        "file_type": "File Type",
        "configuration_mode": "Configuration Mode",
        "configuration": "Configuration",
        "first_surface": "First Surface",
        "last_surface": "Last Surface",
        "first_object": "First Object",
        "last_object": "Last Object",
    }

    _value_formatter = {
        **BaseExecMetadata._value_formatter,
        "output_file": quoted,
        "file_size": "~#P",
    }


class ExportToCADOutput(ToolOutput[ExportToCADExecMetadata]):
    """Output for Export CAD tool executions."""

    def __init__(self, metadata: ExportToCADExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(ToolType.ExportCAD, metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """Description of the output."""
        return "Export CAD"

    def delete_output_file(self) -> bool:
        """Delete the exported CAD file.

        Returns
        -------
        success : bool
            True if the file was deleted, False otherwise.
        """
        if not self.metadata.output_file.is_file():
            return False

        self.metadata.output_file.unlink()
        return not self.metadata.output_file.exists()
