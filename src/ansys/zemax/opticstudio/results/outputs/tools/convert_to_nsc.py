"""Result classes for sequential to non-sequential conversion tool executions."""

from ....editor_row_base import BasicEditorRowInfo
from ....enums.tools import ToolType
from ....opsys.nsc import NscSystem
from ....utilities.data import derived_frozen_dataclass
from ..base import BaseExecMetadata
from .generic import ToolOutput


@derived_frozen_dataclass
class ConvertToNscExecMetadata(BaseExecMetadata):
    """Sequential to non-sequential conversion execution metadata."""

    num_sources: int
    num_detectors: int
    num_grid_sag_surfs: int
    stop_object: BasicEditorRowInfo

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "num_sources": "Number of Sources",
        "num_detectors": "Number of Detectors",
        "num_grid_sag_surfs": "Number of Grid Sag Surfaces",
    }


class ConvertToNscOutput(ToolOutput):
    """Results from the execution of :meth:`.ConvertToNSCTool.run`."""

    def __init__(self, opsys: NscSystem, metadata: ConvertToNscExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(ToolType.ConvertToNSCGroup, metadata, *args, **kwargs)
        self.__opsys = opsys

    @property
    def metadata(self) -> ConvertToNscExecMetadata:
        """Meta-data associated with the output."""
        return self._meta

    @property
    def description(self) -> str:
        """Brief description of the output."""
        return "Sequential to Non-Sequential Conversion Execution"

    @property
    def opsys(self) -> NscSystem:
        """The non-sequential system resulting from the conversion."""
        return self.__opsys
