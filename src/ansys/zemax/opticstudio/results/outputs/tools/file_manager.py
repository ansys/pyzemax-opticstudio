"""Result classes for File Manager tool executions."""

from collections import defaultdict
from dataclasses import dataclass
import logging
from pathlib import Path

from ....enums.file_manger import FileSource, KnownFolder
from ....enums.tools import ToolType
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


class FileManagerOutput(ToolOutput[BaseExecMetadata]):
    """Results from the execution of File Manager tool operations."""

    def __init__(self, metadata: BaseExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(ToolType.FileManager, metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """Brief description of the output."""
        return "File Manager Tool Execution"
