"""Surface thickness parameter classes."""

from .base import LensQuantityParameter


# TODO (sjr) Define the available solve types for this class
class ThicknessParameter(LensQuantityParameter):
    """A surface thickness type parameter."""

    _name = "Thickness"


class FocalLengthParameter(LensQuantityParameter):
    """A focal length type parameter."""

    _name = "Focal Length"
