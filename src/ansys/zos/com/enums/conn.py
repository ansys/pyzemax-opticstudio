"""Enums for PyZOS session status."""

from enum import Enum


class ZOSConnectionType(Enum):
    """Mode of connection to OpticStudio."""

    NotConnected = 0
    Standalone = 1
    Interactive = 2
