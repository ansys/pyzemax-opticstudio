"""Generic interface for accessing any tool."""

from .base import Tools
from .nsc import NscTools
from .seq import SeqTools


class ToolsInterface:
    """An interface through which to run both sequential and non-sequential tools."""

    open = Tools.open
    run = Tools.run

    seq = SeqTools
    nsc = NscTools
