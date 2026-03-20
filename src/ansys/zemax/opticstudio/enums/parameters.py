"""Enums for PyZemax parameter categories and types."""

from enum import Enum, auto


class ParameterCategory(Enum):
    """Category of parameter, used for grouping and filtering parameters."""

    Misc = 0
    Curvature = auto()
    SurfaceProfile = auto()
    Thickness = auto()
    SDIA = auto()
    Material = auto()
    Coating = auto()
    TiltAngle = auto()
    Decenter = auto()
    Position = auto()
    Wavelength = auto()
    FieldOfView = auto()
    Aperture = auto()
    Thermal = auto()
