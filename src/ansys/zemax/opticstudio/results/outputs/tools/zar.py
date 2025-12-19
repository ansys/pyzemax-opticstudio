"""Result classes for Zemax Archive tool executions."""

import logging
from pathlib import Path

from ....enums.tools import ToolType
from ....utilities.data import derived_frozen_dataclass
from ....utilities.strings import quoted
from ..base import BaseExecMetadata
from .generic import ToolOutput

logger = logging.getLogger(__name__)


@derived_frozen_dataclass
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


class CreateArchiveOutput(ToolOutput):
    """Results from the execution of :meth:`.CreateZARTool.run`."""

    def __init__(self, metadata: CreateArchiveExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(ToolType.CreateZAR, metadata, *args, **kwargs)

    @property
    def metadata(self) -> CreateArchiveExecMetadata:
        """Meta-data associated with the output."""
        return self._meta

    @property
    def description(self) -> str:
        """Brief description of the output."""
        return "Create the Zemax Archive Execution"
