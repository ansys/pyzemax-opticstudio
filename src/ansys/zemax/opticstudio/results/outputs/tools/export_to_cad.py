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
    """Path to the exported CAD file."""
    file_type: str
    """Type of the exported CAD file."""
    file_size: RealQuantityTy
    """Size of the exported CAD file."""
    configuration_mode: Literal["current", "single", "all-by-file", "all-by-layer", "all-at-once"]
    """Mode used for the export configuration."""
    configuration: int | None
    """Specific configuration used for the export, if applicable."""
    wavelength: int | Literal["all"]
    """Wavelength used for the export, or 'all' if all wavelengths are included."""
    field: int | Literal["all"]
    """Field used for the export, or 'all' if all fields are included."""
    first_surface: int | None
    """Index of the first surface included in the export, if applicable."""
    last_surface: int | None
    """Index of the last surface included in the export, if applicable."""
    first_object: int | None
    """Index of the first object included in the export, if applicable."""
    last_object: int | None
    """Index of the last object included in the export, if applicable."""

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
        """Initialize the output."""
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
            True if the file existed and was deleted, False otherwise.
        """
        if not self.metadata.output_file.is_file():
            return False

        self.metadata.output_file.unlink()
        return not self.metadata.output_file.exists()
