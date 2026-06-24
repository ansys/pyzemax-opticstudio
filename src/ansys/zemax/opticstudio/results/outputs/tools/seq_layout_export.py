"""Result classes for sequential layout image exporting."""

from dataclasses import dataclass
import logging

from ....enums.tools import ToolType
from ....sysdata.field import FieldData
from ....sysdata.wavelength import WavelengthData
from .layout_export import LayoutExportExecMetadata, LayoutExportOutput

logger = logging.getLogger(__name__)


@dataclass(frozen=True, eq=False)
class SeqLayoutExportExecMetadata(LayoutExportExecMetadata):
    """Execution metadata for sequential layout export tool executions."""

    fields: dict[str, FieldData]
    waves: dict[str, WavelengthData]


@dataclass(frozen=True, eq=False)
class SeqCrossSectionExportExecMetadata(SeqLayoutExportExecMetadata):
    """Execution metadata for sequential cross-section export tool executions."""

    pass


class SeqCrossSectionExportOutput(LayoutExportOutput[SeqCrossSectionExportExecMetadata]):
    """Output for sequential cross-section export tool executions."""

    def __init__(self, metadata: SeqCrossSectionExportExecMetadata, *args, **kwargs):
        """Initialize the sequential cross-section export output with the given metadata."""
        super().__init__(ToolType.CrossSectionExport, metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """Description of the output."""
        return "Sequential Cross-Section Export"


@dataclass(frozen=True, eq=False)
class Seq3DViewExportExecMetadata(SeqLayoutExportExecMetadata):
    """Execution metadata for sequential 3D view export tool executions."""

    pass


class Seq3DViewExportOutput(LayoutExportOutput[Seq3DViewExportExecMetadata]):
    """Output for sequential 3D view export tool executions."""

    def __init__(self, metadata: Seq3DViewExportExecMetadata, *args, **kwargs):
        """Initialize the sequential 3D view export output with the given metadata."""
        super().__init__(ToolType.Seq3DViewerExport, metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """Description of the output."""
        return "Sequential 3D View Export"


@dataclass(frozen=True, eq=False)
class SeqShadedModelExportExecMetadata(SeqLayoutExportExecMetadata):
    """Execution metadata for sequential shaded model export tool executions."""

    pass


class SeqShadedModelExportOutput(LayoutExportOutput[SeqShadedModelExportExecMetadata]):
    """Output for sequential shaded model export tool executions."""

    def __init__(self, metadata: SeqShadedModelExportExecMetadata, *args, **kwargs):
        """Initialize the sequential shaded model export output with the given metadata."""
        super().__init__(ToolType.SeqShadedModelExport, metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """Description of the output."""
        return "Sequential Shaded Model Export"
