"""Useful functions related to surfaces."""

from ..enums import SurfaceType
from .standard import Standard


# TODO (sjr) This is really only for internal use, so maybe better to have this as some
#            hidden function in opsys.py or something.
def wrap_surface(LDERow, opsys):
    """Construct the appropriate :class:`.Surface`-derived wrapper from an ``ILDERow`` object."""
    match SurfaceType(int(LDERow.Type)):
        case SurfaceType.Standard:
            return Standard(LDERow, opsys)
