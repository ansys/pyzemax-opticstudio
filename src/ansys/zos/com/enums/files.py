"""Enums for file types and formats."""

from enum import Enum, auto


class ZRDFormatType(Enum):
    """The format of a ZRD file."""

    UncompressedFullData = 0
    CompressedBasicData = auto()
    CompressedFullData = auto()
