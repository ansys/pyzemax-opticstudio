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

"""Enums relating to detector NSC objects."""

from enum import Enum
from typing import Literal


class DetectorPolarizationMode(Enum):
    """Polarization modes for relevant NSC detector objects.

    Mapping to underlying integer flag:
    - 0  : ignore (ignore polarization, consider all rays)
    - 1  : x_with_phase (X component, include phase in OPL)
    - 2  : y_with_phase (Y component, include phase in OPL)
    - 3  : z_with_phase (Z component, include phase in OPL)
    - 4  : xy_no_phase (X and Y components, ignore phase)
    - 5  : xz_no_phase (X and Z components, ignore phase)
    - 6  : yz_no_phase (Y and Z components, ignore phase)
    - 7  : x_no_phase (X component, ignore phase)
    - 8  : y_no_phase (Y component, ignore phase)
    - 9  : z_no_phase (Z component, ignore phase)
    """

    IGNORE = 0
    X_WITH_PHASE = 1
    Y_WITH_PHASE = 2
    Z_WITH_PHASE = 3
    XY_NO_PHASE = 4
    XZ_NO_PHASE = 5
    YZ_NO_PHASE = 6
    X_NO_PHASE = 7
    Y_NO_PHASE = 8
    Z_NO_PHASE = 9

    @staticmethod
    def from_string(value: str) -> "DetectorPolarizationMode":
        """Convert a string to a DetectorPolarizationMode enum member."""
        v = value.strip().lower().replace("-", "_")
        aliases = {
            "ignore": DetectorPolarizationMode.IGNORE,
            "x_with_phase": DetectorPolarizationMode.X_WITH_PHASE,
            "y_with_phase": DetectorPolarizationMode.Y_WITH_PHASE,
            "z_with_phase": DetectorPolarizationMode.Z_WITH_PHASE,
            "xy_no_phase": DetectorPolarizationMode.XY_NO_PHASE,
            "xz_no_phase": DetectorPolarizationMode.XZ_NO_PHASE,
            "yz_no_phase": DetectorPolarizationMode.YZ_NO_PHASE,
            "x_no_phase": DetectorPolarizationMode.X_NO_PHASE,
            "y_no_phase": DetectorPolarizationMode.Y_NO_PHASE,
            "z_no_phase": DetectorPolarizationMode.Z_NO_PHASE,
        }
        if v in aliases:
            return aliases[v]
        raise ValueError(f"Invalid polarization string. Use one of: {', '.join(aliases.keys())}")


_TY_POLARIZATION_MODE = Literal[
    "ignore",
    "x_with_phase",
    "y_with_phase",
    "z_with_phase",
    "xy_no_phase",
    "xz_no_phase",
    "yz_no_phase",
    "x_no_phase",
    "y_no_phase",
    "z_no_phase",
]


class DetectorMirroringMode(Enum):
    """Mirroring modes for relevant NSC detector objects.

    Mapping to underlying integer flag:
    - 0 : off (no mirroring)
    - 1 : left_right (mirror about x axis)
    - 2 : up_down (mirror about y axis)
    - 3 : both (mirror about both x and y axes)
    """

    OFF = 0
    LEFT_RIGHT = 1
    UP_DOWN = 2
    BOTH = 3

    @staticmethod
    def from_string(value: str) -> "DetectorMirroringMode":
        """Convert a string to a DetectorMirroringMode enum member."""
        v = value.strip().lower().replace("-", "_")
        aliases = {
            "off": DetectorMirroringMode.OFF,
            "left_right": DetectorMirroringMode.LEFT_RIGHT,
            "up_down": DetectorMirroringMode.UP_DOWN,
            "both": DetectorMirroringMode.BOTH,
        }
        if v in aliases:
            return aliases[v]
        raise ValueError(f"Invalid mirroring mode string. Use one of: {', '.join(aliases.keys())}")


_TY_MIRRORING_MODE = Literal[
    "off",
    "left_right",
    "up_down",
    "both",
]
