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

"""Result classes for Zemax Archive tool executions."""

from dataclasses import dataclass
import logging
from pathlib import Path

from ....enums.tools import ToolType
from ....utilities.strings import quoted
from ..base import BaseExecMetadata
from .generic import ToolOutput

logger = logging.getLogger(__name__)


@dataclass(frozen=True, eq=False)
class CreateArchiveExecMetadata(BaseExecMetadata):
    """Create Zemax Archive execution metadata."""

    zar_file: Path
    """The path to the generated Zemax Archive file."""
    use_data_compression: bool
    """Whether data compression was used for the archive."""
    overwrite: bool
    """Whether an existing archive file was overwritten."""

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "zar_file": "The Zemax Archive File",
        "use_data_compression": "Use Data Compression",
        "overwrite": "Overwrite Existing File",
    }

    _value_formatter = {
        **BaseExecMetadata._value_formatter,
        "zar_file": quoted,
        "overwrite": lambda v: "Yes" if v else "No",
    }


class CreateArchiveOutput(ToolOutput[CreateArchiveExecMetadata]):
    """Results from the execution of :meth:`.CreateZARTool.run`."""

    def __init__(self, metadata: CreateArchiveExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(ToolType.CreateZAR, metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """Brief description of the output."""
        return "Create the Zemax Archive Execution"

    @property
    def zar_file(self) -> Path:
        """The created Zemax Archive file."""
        return self.metadata.zar_file


@dataclass
class ArchivedFileOverwriteStatus:
    """Status of a file in a Zemax Archive regarding overwriting."""

    filename: str
    """The name of the file in the Zemax Archive."""
    overwritten: bool
    """Whether the file was overwritten in the Zemax Archive."""

    def to_string(self) -> str:
        """Convert to string representation of the overwrite status."""
        status = "Yes" if self.overwritten else "No"
        return f"{quoted(self.filename)}: {status}"


@dataclass(frozen=True, eq=False)
class RestoreArchiveExecMetadata(BaseExecMetadata):
    """Restore Zemax Archive execution metadata."""

    zar_file: Path
    """The Zemax Archive file which is being restored."""
    output_folder: Path
    """The folder where the restored files will be placed."""
    file_status: list[ArchivedFileOverwriteStatus]
    """The list of files in the archive along with their overwrite status."""
    to_project_directory: bool
    """Whether the files are being restored to the project directory."""

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "zar_file": "The Zemax Archive File",
        "output_folder": "Output Folder",
        "file_status": "Files in the ZAR with Overwrite Status",
        "to_project_directory": "Restore to Project Directory",
    }

    _value_formatter = {
        **BaseExecMetadata._value_formatter,
        "zar_file": quoted,
        "output_folder": quoted,
        "file_status": lambda v: ", ".join(i.to_string() for i in v),
        "to_project_directory": lambda v: "Yes" if v else "No",
    }


class RestoreArchiveOutput(ToolOutput[RestoreArchiveExecMetadata]):
    """Results from the execution of :meth:`.RestoreZARTool.run`."""

    def __init__(self, metadata: RestoreArchiveExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(ToolType.RestoreZAR, metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """Brief description of the output."""
        return "Restore from the Zemax Archive Execution"

    @property
    def zar_file(self) -> Path:
        """The Zemax Archive file restored from."""
        return self.metadata.zar_file

    @property
    def output_folder(self) -> Path:
        """The folder where files were restored to."""
        return self.metadata.output_folder

    @property
    def file_status(self) -> list[ArchivedFileOverwriteStatus]:
        """The list of files restored from the archive."""
        return self.metadata.file_status
