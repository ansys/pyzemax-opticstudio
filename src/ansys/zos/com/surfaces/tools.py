"""Useful functions related to surfaces."""

import logging

from ..enums import SurfaceType
from .asphere import EvenAsphere
from .standard import Standard

logger = logging.getLogger(__name__)


# TODO (sjr) This is really only for internal use, so maybe better to have this as some
#            hidden function in opsys.py or something.
def wrap_surface(LDERow, opsys):
    """Construct the appropriate :class:`.Surface`-derived wrapper from an ``ILDERow`` object."""
    match SurfaceType(int(LDERow.Type)):
        case SurfaceType.Standard:
            return Standard(LDERow, opsys)
        case SurfaceType.EvenAspheric:
            return EvenAsphere(LDERow, opsys)
        case _:
            logger.warn(
                "Wrapper class for %s not yet implemented, returning a Standard surface "
                "by default. Some things may not work as expected.",
                LDERow.Type,
            )
            return Standard(LDERow, opsys)
