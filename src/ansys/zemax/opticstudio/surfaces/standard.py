"""Standard surface type and associated logic."""

from dataclasses import dataclass

import numpy as np

from .. import Quantity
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

    _api_data_name = "Standard"

    def sag(self, x: Quantity | float | np.ndarray, y: Quantity | float | np.ndarray) -> Quantity:
        """Sag of the standard surface, as measured from the vertex along the local z-axis.

        See :meth:`.Surface.sag` for parameter and return object details.
        """
        return self._std_sag(x, y)
