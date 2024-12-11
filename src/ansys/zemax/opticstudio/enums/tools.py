"""Enums for tool types."""

from enum import Enum, auto


class ToolType(Enum):
    """The type of an tool."""

    # TODO (sjr) Add literals for other tools here. Note that these must be named such
    #            that doing TheSystem.Tools.Open<tool_type.name>() will work.
    NSCRayTrace = 0
    RayDatabaseReader = auto()
