"""Standard surface type and associated logic."""

from dataclasses import dataclass

from ..enums import SurfaceType
from .surface import Surface, SurfaceData

# Note: Standard surface has no additional data on top of base Surface, so classes
#       below are kept purposefully minimal.


@dataclass(init=False, frozen=True)
class StandardData(SurfaceData):
    """Data associated with a sequential standard lens surface."""

    _surf_type = SurfaceType.Standard


class Standard(Surface):
    """A sequential standard lens surface type."""

    data_class_type = StandardData

    def _init_params(self):
        pass
