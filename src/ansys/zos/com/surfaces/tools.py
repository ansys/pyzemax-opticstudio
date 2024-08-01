"""Useful functions related to surfaces."""

import logging

from ..enums import SurfaceType
from .asphere import EvenAsphere, OddAsphere
from .coordbrk import CoordinateBreak
from .standard import Standard

logger = logging.getLogger(__name__)


def get_surface_class(surf_type: SurfaceType):
    """Get the derived :class:`.Surface` type corresponding to `surf_type`."""
    match surf_type:
        case SurfaceType.Standard:
            return Standard
        case SurfaceType.EvenAspheric:
            return EvenAsphere
        case SurfaceType.OddAsphere:
            return OddAsphere
        case SurfaceType.CoordinateBreak:
            return CoordinateBreak
        case _:
            raise NotImplementedError(f"Wrapper class for {surf_type} not yet implemented")


# TODO (sjr) This is really only for internal use, so maybe better to have this as some
#            hidden function in opsys.py or something.
def wrap_surface(LDERow, opsys):
    """Construct the appropriate :class:`.Surface`-derived wrapper from an ``ILDERow`` object."""
    match SurfaceType(int(LDERow.Type)):
        case SurfaceType.Standard:
            return Standard(LDERow, opsys)
        case SurfaceType.EvenAspheric:
            return EvenAsphere(LDERow, opsys)
        case SurfaceType.OddAsphere:
            return OddAsphere(LDERow, opsys)
        case SurfaceType.CoordinateBreak:
            return CoordinateBreak(LDERow, opsys)
        case _:
            logger.warn(
                "Wrapper class for %s not yet implemented, returning a Standard surface "
                "by default. Some things may not work as expected.",
                LDERow.Type,
            )
            return Standard(LDERow, opsys)
