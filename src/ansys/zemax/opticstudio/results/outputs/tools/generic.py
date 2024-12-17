"""Generic tool output classes."""

import logging

from .. import Output
from ....enums.tools import ToolType

logger = logging.getLogger(__name__)


class ToolOutput(Output):
    """Base class for storing tool results."""

    def __init__(self, tool_type: ToolType, *args, **kwargs):
        """Construct the output."""
        super().__init__(*args, **kwargs)

        self.__tool_type = tool_type

    @property
    def tool_type(self) -> ToolType:
        """The tool type which produced this output."""
        return self.__tool_type
