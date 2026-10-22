# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
#
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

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
        """Get a :class:`.ZRDFormatType` literal by string ``name``.

        The ``name`` can, in addition to being the string names of the enum literals,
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
