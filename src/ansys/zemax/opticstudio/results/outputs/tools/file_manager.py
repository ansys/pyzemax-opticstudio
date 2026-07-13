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

"""Result classes for File Manager tool executions."""

from collections import defaultdict
from dataclasses import dataclass
import logging
from pathlib import Path

from ....enums.file_manager import FileSource, KnownFolder
from ....enums.tools import ToolType
from ....utilities.strings import quoted
from ..base import BaseExecMetadata
from .generic import ToolOutput

logger = logging.getLogger(__name__)


@dataclass
class File:
    """A file in the context of the File Manager tool."""

    name: str
    known_folder: KnownFolder
    relative_path: str
    source: FileSource

    def __post_init__(self):
        """Convert string inputs to enums."""
        if isinstance(self.known_folder, str):
            self.known_folder = KnownFolder[self.known_folder]
        if isinstance(self.source, str):
            self.source = FileSource[self.source]

    def asdict(self) -> dict:
        """Return a JSON-serializable dict representation of this file."""
        return {
            "name": self.name,
            "known_folder": self.known_folder.name,
            "relative_path": self.relative_path,
            "source": self.source.name,
        }


@dataclass
class FileWithOverwrite(File):
    """A file with an overwrite status."""

    overwrite: bool

    def asdict(self) -> dict:
        """Return a JSON-serializable dict representation of this file."""
        return {**super().asdict(), "overwrite": self.overwrite}


def _format_files(files: list[File]) -> str:
    """Format the list of files for display."""
    formatted = defaultdict(list)
    for i, file in enumerate(files):
        formatted[file.known_folder].append(
            f"  - {i} {Path(KnownFolder.to_path(file.known_folder)) / file.relative_path / file.name}:"
            f" {file.source.name}"
        )
    result = []
    for folder, entries in formatted.items():
        result.append(f"  {folder.name}:")
        result.extend(entries)
    return "\n".join(result)


def _format_files_meta(files: list[File]) -> str:
    """Format the list of files for metadata display."""
    return f"\n{_format_files(files)}"


def _format_files_meta_overwrite(files: list[FileWithOverwrite]) -> str:
    """Format the list of files with overwrite status for metadata display."""
    formatted = defaultdict(list)
    for i, file in enumerate(files):
        formatted[file.known_folder].append(
            f"  - {i} {Path(KnownFolder.to_path(file.known_folder)) / file.relative_path / file.name}:"
            f" Overwrite? {'Yes' if file.overwrite else 'No'}"
        )
    result = []
    for folder, entries in formatted.items():
        result.append(f"  {folder.name}:")
        result.extend(entries)
    formatted_result = "\n".join(result)
    return f"\n{formatted_result}"


@dataclass(frozen=True, eq=False)
class FileManagerExecMetadata(BaseExecMetadata):
    """Metadata for the execution of the File Manager tool."""

    files_in_use: list[File]
    additional_files: list[File]
    all_to: str

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "files_in_use": "Files in Use",
        "additional_files": "Additional Files",
    }

    _value_formatter = {
        **BaseExecMetadata._value_formatter,
        "files_in_use": _format_files_meta,
        "additional_files": _format_files_meta,
    }


class FileManagerOutput(ToolOutput[FileManagerExecMetadata]):
    """Results from the execution of File Manager tool operations."""

    def __init__(self, metadata: FileManagerExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(ToolType.FileManager, metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """Brief description of the output."""
        return "File Manager Tool Execution"


@dataclass(frozen=True, eq=False)
class ConvertProjectToFileExecMetadata(BaseExecMetadata):
    """Metadata for the execution of the Convert Project to File tool."""

    output_folder: Path
    files_in_use: list[FileWithOverwrite]

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "output_folder": "Output Folder",
        "files_in_use": "Files in Use",
    }

    _value_formatter = {
        **BaseExecMetadata._value_formatter,
        "output_folder": quoted,
        "files_in_use": _format_files_meta_overwrite,
    }


class ConvertProjectToFileOutput(ToolOutput[ConvertProjectToFileExecMetadata]):
    """Results from the execution of Convert Project to File tool operations."""

    def __init__(self, metadata: ConvertProjectToFileExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(ToolType.ProjectToFileConverter, metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """Brief description of the output."""
        return "Convert Project to File Tool Execution"
