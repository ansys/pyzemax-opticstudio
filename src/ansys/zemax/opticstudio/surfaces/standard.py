"""Standard surface type and associated logic."""

from dataclasses import dataclass

from ..enums import SurfaceType
from ..utilities._type_aliases import BooleanArrayTy, RealFlexTy, RealQuantityMaybeArrayTy
from .surface import Surface, SurfaceData

# Note: Standard surface has no additional data on top of base Surface, so classes
#       below are kept purposefully minimal.


@dataclass(init=False, frozen=True)
class StandardData(SurfaceData):
    """Data associated with a sequential standard lens surface."""

    _surf_type = SurfaceType.Standard


class Standard(Surface[StandardData]):
    """A sequential standard lens surface type."""

    data_class_type = StandardData

    _api_data_name = "Standard"

    def sag(self, x: RealFlexTy | str, y: RealFlexTy | str) -> RealQuantityMaybeArrayTy:
        """Sag of the standard surface, as measured from the vertex along the local z-axis.

        See :meth:`.Surface.sag` for parameter and return object details.
        """
        return self._std_sag(x, y)

    def sag_mask(self, nx: int, ny: int) -> BooleanArrayTy:
        """Boolean mask indicating valid sag points within the standard surface aperture.

        See :meth:`.Surface.sag_mask` for parameter and return object details.
        """
        return self._std_sag_mask(nx, ny)
