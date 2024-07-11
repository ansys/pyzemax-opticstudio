"""Enums for sequential fields."""

from enum import Enum, auto


class FieldType(Enum):
    """Available sequential mode field types."""

    Angle = 0
    ObjectHeight = auto()
    ParaxialImageHeight = auto()
    RealImageHeight = auto()
    TheodoliteAngle = auto()


class FieldNormType(Enum):
    """Sequential mode field normalization types."""

    Radial = 0
    Rectangular = auto()
