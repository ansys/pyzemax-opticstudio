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

"""Result classes for Zemax Project Archive (ZPRJ) tool executions."""

from dataclasses import dataclass
import logging
from pathlib import Path

from ....enums.tools import ToolType
from ....utilities.strings import quoted
from ..base import BaseExecMetadata
from .file_manager import FileWithOverwrite, _format_files_meta_overwrite
from .generic import ToolOutput

logger = logging.getLogger(__name__)


@dataclass(frozen=True, eq=False)
class CreateProjectArchiveExecMetadata(BaseExecMetadata):
    """Create Zemax Project Archive execution metadata."""

    zprj_file: Path
    use_data_compression: bool
    overwrite: bool

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "zprj_file": "The Zemax Project File",
        "use_data_compression": "Use Data Compression",
        "overwrite": "Overwrite Existing File",
    }

    _value_formatter = {
        **BaseExecMetadata._value_formatter,
        "zprj_file": quoted,
        "overwrite": lambda v: "Yes" if v else "No",
    }


class CreateProjectArchiveOutput(ToolOutput[CreateProjectArchiveExecMetadata]):
    """Results from the execution of :meth:`.CreateZPRJTool.run`."""

    def __init__(self, metadata: CreateProjectArchiveExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(ToolType.CreateProject, metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """Brief description of the output."""
        return "Create the Zemax Project Archive Execution"

    @property
    def zprj_file(self) -> Path:
        """The created Zemax Project Archive file."""
        return self.metadata.zprj_file


@dataclass(frozen=True, eq=False)
class RestoreProjectArchiveExecMetadata(BaseExecMetadata):
    """Restore Zemax Project Archive execution metadata."""

    zprj_file: Path
    output_folder: Path
    files_in_use: list[FileWithOverwrite]
    additional_files: list[FileWithOverwrite]
    all_to: str

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "zprj_file": "The Zemax Project Archive File",
        "output_folder": "The Output Folder for Restored Files",
        "files_in_use": "Statuses of Files in Use",
        "additional_files": "Statuses of Additional Files",
        "all_to": "All To",
    }

    _value_formatter = {
        **BaseExecMetadata._value_formatter,
        "zprj_file": quoted,
        "output_folder": quoted,
        "files_in_use": _format_files_meta_overwrite,
        "additional_files": _format_files_meta_overwrite,
        "all_to": quoted,
    }


class RestoreProjectArchiveOutput(ToolOutput[RestoreProjectArchiveExecMetadata]):
    """Results from the execution of :meth:`.RestoreZPRJTool.run`."""

    def __init__(self, metadata: RestoreProjectArchiveExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(ToolType.RestoreProject, metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """Brief description of the output."""
        return "Restore the Zemax Project Archive Execution"

    @property
    def zprj_file(self) -> Path:
        """The Zemax Project Archive file that was restored."""
        return self.metadata.zprj_file

    @property
    def output_folder(self) -> Path:
        """The output folder where the files were restored."""
        return self.metadata.output_folder

    @property
    def files_in_use(self) -> list[FileWithOverwrite]:
        """The list of file statuses for files in use."""
        return self.metadata.files_in_use

    @property
    def additional_files(self) -> list[FileWithOverwrite]:
        """The list of file statuses for additional files."""
        return self.metadata.additional_files

    @property
    def all_to(self) -> str:
        """The destination for all files."""
        return self.metadata.all_to
