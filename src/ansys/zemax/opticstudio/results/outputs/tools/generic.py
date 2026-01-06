"""Generic tool output classes."""

import logging

from .. import Output
from ....enums.tools import ToolType
from ..base import T_ExecMetaData

logger = logging.getLogger(__name__)


class ToolOutput(Output[T_ExecMetaData]):
    """Base class for storing tool results."""

    def __init__(self, tool_type: ToolType, *args, **kwargs):
        """Construct the output."""
        super().__init__(*args, **kwargs)

        self.__tool_type = tool_type

    @property
    def description(self) -> str:
        """A brief, one-liner description of what the output represents."""
        return f"{self.tool_type.name} Execution"

    @property
    def tool_type(self) -> ToolType:
        """The tool type which produced this output."""
        return self.__tool_type
