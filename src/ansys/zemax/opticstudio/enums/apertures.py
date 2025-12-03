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
