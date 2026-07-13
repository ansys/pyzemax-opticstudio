# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
#
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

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
        name: Literal["UFD", "CBD", "CFD", "UncompressedFullData", "CompressedBasicData", "CompressedFullData"],
    ) -> "ZRDFormatType":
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
