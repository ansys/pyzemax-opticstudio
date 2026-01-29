"""Logging-related enums."""

from enum import IntEnum
from typing import Literal


class ActionSystemStatusLogVerbosity(IntEnum):
    """Verbosity levels for action on system status logs."""

    Off = 0
    FullSystemChanges = 10
    StructuralChanges = 20
    MajorValueChanges = 30
    MinorValueChanges = 40
    All = 50


_Ty_ActionSystemStatusLogVerbosity = Literal[
    "Off",
    "FullSystemChanges",
    "StructuralChanges",
    "MajorValueChanges",
    "MinorValueChanges",
    "All",
]
