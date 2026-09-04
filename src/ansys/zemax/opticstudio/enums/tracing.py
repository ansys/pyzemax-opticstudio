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

"""Enums associated with ray tracing data."""

from enum import Enum, IntEnum, auto
from typing import Literal


class RayStatus(IntEnum):
    """Status of the ray segment from a NSC Ray Trace."""

    Parent = 0x00000000
    Terminated = 0x00000001
    Reflected = 0x00000002
    Transmitted = 0x00000004
    Scattered = 0x00000008
    Diffracted = 0x00000010
    GhostedFrom = 0x00000020
    DiffractedFrom = 0x00000040
    ScatteredFrom = 0x00000080
    RayError = 0x00000100
    BulkScattered = 0x00000200
    WaveShifted = 0x00000400
    TIR = 0x00000800
    OrdinaryRay = 0x00010000
    ExtraordinaryRay = 0x00020000
    WaveShiftPL = 0x00040000

    @classmethod
    def from_value(cls, value: int):
        """Get the appropriate :class:`.RayStatus` literal by integer value.

        Parameters
        ----------
        value : int
            Integer value. If this is greater than the maximum literal in
            this enum, then ``None`` will be returned.

        Returns
        -------
        status : :class:`.RayStatus`
            The first status literal with integer value at least as large as `value`.
        """
        return next((x for x in cls if x >= value), None)


class BatchRayTraceMode(Enum):
    """The type of batch ray trace to perform."""

    NormalizedPupilUnpolarized = auto()
    DirectUnpolarized = auto()
    NormalizedPupilPolarized = auto()
    DirectPolarized = auto()

    @property
    def is_polarized(self) -> bool:
        """Whether this ray trace mode is polarized."""
        return self == BatchRayTraceMode.NormalizedPupilPolarized or self == BatchRayTraceMode.DirectPolarized


_Ty_BatchRayTraceMode = Literal[
    "NormalizedPupilUnpolarized",
    "DirectUnpolarized",
    "NormalizedPupilPolarized",
    "DirectPolarized",
]
