"""Enums for file types and formats."""

from enum import Enum, auto
from typing import Literal


class ZRDFormatType(Enum):
    """The format of a ZRD file."""

    UncompressedFullData = 0
    CompressedBasicData = auto()
    CompressedFullData = auto()

    @staticmethod
    def from_str(
        name: Literal[
            "UFD", "CBD", "CFD", "UncompressedFullData", "CompressedBasicData", "CompressedFullData"
        ]
    ):
        """Get a :class:`.ZRDFormatType` literal by string `name`.

        The `name` can, in addition to being the string names of the enum literals,
        be "UFD", "CBD", or "CFD". These auto-translate to "UncompressedFullData",
        "CompressedBasicData", and "CompressedFullData", respectively.

        Parameters
        ----------
        name : Literal["UFD", "CBD", "CFD", "UncompressedFullData", "CompressedBasicData", "CompressedFullData"]
            String name / alias of underlying enum literal.

        Returns
        -------
        zrd_format : :class:`.ZRDFormatType`
            The ZRD format type literal.
        """
        if name == "UFD":
            name = "UncompressedFullData"
        elif name == "CBD":
            name = "CompressedBasicData"
        elif name == "CFD":
            name = "CompressedFullData"

        return ZRDFormatType[name]
