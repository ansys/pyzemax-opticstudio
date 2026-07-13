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

"""Enums for apertures."""

from enum import Enum, auto
from typing import Literal


class SystemApertureType(Enum):
    """Sequential mode system aperture types."""

    EntrancePupilDiameter = 0
    ImageSpaceFNum = auto()
    ObjectSpaceNA = auto()
    FloatByStopSize = auto()
    ParaxialWorkingFNum = auto()
    ObjectConeAngle = auto()


_Ty_SystemApertureType = Literal[
    "EntrancePupilDiameter",
    "ImageSpaceFNum",
    "ObjectSpaceNA",
    "FloatByStopSize",
    "ParaxialWorkingFNum",
    "ObjectConeAngle",
]


class ApodizationType(Enum):
    """Sequential mode system apodization types."""

    Uniform = 0
    Gaussian = auto()
    CosineCubed = auto()


_Ty_ApodizationType = Literal[
    "Uniform",
    "Gaussian",
    "CosineCubed",
]


class PupilApodizationType(Enum):
    """Sequential mode pupil apodization types."""

    Gaussian = 1
    Tangential = auto()


class SurfaceApertureType(Enum):
    """Sequential mode surface aperture types."""

    CircularAperture = 1
    CircularObscuration = 2
    Spider = 3
    RectangularAperture = 4
    RectangularObscuration = 5
    EllipticalAperture = 6
    EllipticalObscuration = 7
    UserAperture = 8
    UserObscuration = 9
    FloatingAperture = 10


_Ty_SurfaceApertureType = Literal[
    "CircularAperture",
    "CircularObscuration",
    "Spider",
    "RectangularAperture",
    "RectangularObscuration",
    "EllipticalAperture",
    "EllipticalObscuration",
    "UserAperture",
    "UserObscuration",
    "FloatingAperture",
]
