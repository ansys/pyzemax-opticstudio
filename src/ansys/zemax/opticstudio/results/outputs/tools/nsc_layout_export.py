"""Result classes for non-sequential layout image exporting."""

from dataclasses import dataclass
import logging
from pathlib import Path
from typing import ClassVar

from ....enums.tools import ToolType
from ....utilities.strings import quoted
from .layout_export import LayoutExportExecMetadata, LayoutExportOutput

logger = logging.getLogger(__name__)


@dataclass(frozen=True, eq=False)
class NscLayoutExportExecMetadata(LayoutExportExecMetadata):
    """Execution metadata for non-sequential layout export tool executions."""

    zrd_file: Path | None
    ray_filter: str | None

    _name_formatter = {
        **LayoutExportExecMetadata._name_formatter,
        "zrd_file": "ZRD File",
    }

    _value_formatter = {
        **LayoutExportExecMetadata._value_formatter,
        "zrd_file": lambda x: quoted(x) if x is not None else "None (In Memory)",
        "ray_filter": lambda x: quoted(x) if x is not None else None,
    }


@dataclass(frozen=True, eq=False)
class Nsc3DViewExportExecMetadata(NscLayoutExportExecMetadata):
    """Execution metadata for non-sequential 3D view export tool executions."""

    _title_base_levels: ClassVar[int] = 1


class Nsc3DViewExportOutput(LayoutExportOutput[Nsc3DViewExportExecMetadata]):
    """Output for non-sequential 3D view export tool executions."""

    def __init__(self, metadata: Nsc3DViewExportExecMetadata, *args, **kwargs):
        """Initialize the non-sequential 3D view export output with the given metadata."""
        super().__init__(ToolType.Nsc3DViewerExport, metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """Description of the output."""
        return "Non-Sequential 3D View Export"


@dataclass(frozen=True, eq=False)
class NscShadedModelExportExecMetadata(NscLayoutExportExecMetadata):
    """Execution metadata for non-sequential shaded model export tool executions."""

    _title_base_levels: ClassVar[int] = 1


class NscShadedModelExportOutput(LayoutExportOutput[NscShadedModelExportExecMetadata]):
    """Output for non-sequential shaded model export tool executions."""

    def __init__(self, metadata: NscShadedModelExportExecMetadata, *args, **kwargs):
        """Initialize the non-sequential shaded model export output with the given metadata."""
        super().__init__(ToolType.NscShadedModelExport, metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """Description of the output."""
        return "Non-Sequential Shaded Model Export"
