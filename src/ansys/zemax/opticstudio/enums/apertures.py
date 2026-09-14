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
