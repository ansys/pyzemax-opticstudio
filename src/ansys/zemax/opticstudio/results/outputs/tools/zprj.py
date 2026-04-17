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
