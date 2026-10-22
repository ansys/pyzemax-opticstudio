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

"""Result classes for Export to Speos Lens System tool executions."""

from dataclasses import dataclass
from pathlib import Path

from ....enums.tools import ToolType
from ....utilities._type_aliases import RealQuantityTy
from ....utilities.strings import quoted
from ..base import BaseExecMetadata
from .generic import ToolOutput


@dataclass(frozen=True, eq=False)
class ExportToSpeosLensSystemExecMetadata(BaseExecMetadata):
    """Execution metadata for Export to Speos Lens System tool executions."""

    output_file: Path
    """Path to the exported Speos Lens System file."""
    output_file_size: RealQuantityTy
    """Size of the exported Speos Lens System file."""
    sensor_width: RealQuantityTy
    """Width of the sensor in the exported Speos Lens System file."""
    sensor_height: RealQuantityTy
    """Height of the sensor in the exported Speos Lens System file."""
    configuration: int
    """Configuration used for the export."""
    file_format_version: int
    """Version of the file format used for the export."""

    _value_formatter = {
        **BaseExecMetadata._value_formatter,
        "output_file": quoted,
        "output_file_size": "~#P",
        "sensor_width": "~#P",
        "sensor_height": "~#P",
    }


class ExportToSpeosLensSystemOutput(ToolOutput[ExportToSpeosLensSystemExecMetadata]):
    """Output for Export to Speos Lens System tool executions."""

    def __init__(self, metadata: ExportToSpeosLensSystemExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(ToolType.ExportToSpeosLensSystem, metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """Description of the output."""
        return "Export to Speos Lens System"

    def delete_output_file(self) -> bool:
        """Delete the exported .OPTDistortion file.

        Returns
        -------
        success : bool
            True if the file existed and was deleted, False otherwise.
        """
        if not self.metadata.output_file.is_file():
            return False

        self.metadata.output_file.unlink()
        return not self.metadata.output_file.exists()
