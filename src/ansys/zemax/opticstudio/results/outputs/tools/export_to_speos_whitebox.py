"""Result classes for Export to Speos Whitebox tool executions."""

from dataclasses import dataclass
from pathlib import Path

from ....enums.tools import ToolType
from ....utilities._type_aliases import RealQuantityTy
from ....utilities.strings import quoted
from ..base import BaseExecMetadata
from .generic import ToolOutput


@dataclass(frozen=True, eq=False)
class ExportToSpeosWhiteboxExecMetadata(BaseExecMetadata):
    """Execution metadata for Export to Speos Whitebox tool executions."""

    output_file: Path
    output_file_size: RealQuantityTy
    error_code: int

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "output_file": "Output File",
        "output_file_size": "Output File Size",
        "error_code": "Error Code",
    }

    _value_formatter = {
        **BaseExecMetadata._value_formatter,
        "output_file": quoted,
        "output_file_size": "~#P",
    }


class ExportToSpeosWhiteboxOutput(ToolOutput[ExportToSpeosWhiteboxExecMetadata]):
    """Output for Export to Speos Whitebox tool executions."""

    def __init__(self, metadata: ExportToSpeosWhiteboxExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(ToolType.ExportToSpeosWhitebox, metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """Description of the output."""
        return "Export to Speos Whitebox"

    def delete_output_file(self) -> bool:
        """Delete the exported Whitebox file.

        Returns
        -------
        success : bool
            True if the file was deleted, False otherwise.
        """
        if not self.metadata.output_file.is_file():
            return False

        self.metadata.output_file.unlink()
        return not self.metadata.output_file.exists()
