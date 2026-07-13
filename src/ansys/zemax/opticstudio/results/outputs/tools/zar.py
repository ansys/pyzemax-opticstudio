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
    use_data_compression: bool
    overwrite: bool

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
        """Construct the output."""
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
    overwritten: bool

    def to_string(self) -> str:
        """Convert to string representation of the overwrite status."""
        status = "Yes" if self.overwritten else "No"
        return f"{quoted(self.filename)}: {status}"


@dataclass(frozen=True, eq=False)
class RestoreArchiveExecMetadata(BaseExecMetadata):
    """Restore Zemax Archive execution metadata."""

    zar_file: Path
    output_folder: Path
    file_status: list[ArchivedFileOverwriteStatus]
    to_project_directory: bool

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
        """Construct the output."""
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
