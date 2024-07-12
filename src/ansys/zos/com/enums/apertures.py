"""Enums for apertures."""

from enum import Enum, auto


class SystemApertureType(Enum):
    """Sequential mode system aperture types."""

    EntrancePupilDiameter = 0
    ImageSpaceFNum = auto()
    ObjectSpaceNA = auto()
    FloatByStopSize = auto()
    ParaxialWorkingFNum = auto()
    ObjectConeAngle = auto()


class ApodizationType(Enum):
    """Sequential mode system apodization types."""

    Uniform = 0
    Gaussian = auto()
    CosineCubed = auto()
