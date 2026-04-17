"""Result classes for Zemax Archive tool executions."""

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

    id: int
    name: str
    known_folder: KnownFolder
    relative_path: str
    source: FileSource


def _format_files(files: dict[str, list[File]]) -> str:
    """Format the list of files for display."""
    formatted = []
    for k, v in files.items():
        formatted.append(
            f" - {k}:\n"
            + "\n".join(
                f"   {i.id}: {Path(KnownFolder.to_path(i.known_folder)) / i.relative_path / i.name}: {i.source.name}"
                for i in v
            )
        )
    return "\n".join(formatted)


def _format_files_meta(files: dict[str, list[File]]) -> str:
    """Format the list of files for metadata display."""
    return f"\n{_format_files(files)}"


@dataclass(frozen=True, eq=False)
class FileManagerExecMetadata(BaseExecMetadata):
    """Metadata for the execution of the File Manager tool."""

    files_in_use: dict[str, list[File]]
    additional_files: dict[str, list[File]]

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
