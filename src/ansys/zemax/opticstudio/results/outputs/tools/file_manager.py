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
    """Name of the file."""
    known_folder: KnownFolder
    """Known folder where the file is located."""
    relative_path: str
    """Relative path of the file within the known folder."""
    source: FileSource
    """Source of the file."""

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
    """Indicates whether the file should be overwritten."""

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
    """List of files currently in use."""
    additional_files: list[File]
    """List of additional files managed by the tool."""
    all_to: str
    """Destination folder for all files."""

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
        """Initialize the output."""
        super().__init__(ToolType.FileManager, metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """Brief description of the output."""
        return "File Manager Tool Execution"


@dataclass(frozen=True, eq=False)
class ConvertProjectToFileExecMetadata(BaseExecMetadata):
    """Metadata for the execution of the Convert Project to File tool."""

    output_folder: Path
    """Path to the output folder."""
    files_in_use: list[FileWithOverwrite]
    """List of files currently in use, with their overwrite status."""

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
        """Initialize the output."""
        super().__init__(ToolType.ProjectToFileConverter, metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """Brief description of the output."""
        return "Convert Project to File Tool Execution"
