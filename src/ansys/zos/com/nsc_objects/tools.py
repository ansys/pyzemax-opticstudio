"""Useful functions related to non-sequential objects."""

import logging

from ..enums import NscObjectType
from .nullobj import NullObject
from .standard import StandardLensObject, StandardSurfaceObject

logger = logging.getLogger(__name__)


def get_nsc_object_class(obj_type: NscObjectType):
    """Get the derived :class:`.NscObject` type corresponding to `obj_type`."""
    match obj_type:
        case NscObjectType.NullObject:
            return NullObject
        case NscObjectType.StandardSurface:
            return StandardSurfaceObject
        case NscObjectType.StandardLens:
            return StandardLensObject
        case _:
            raise NotImplementedError(f"Wrapper class for {obj_type} not yet implemented")


def wrap_nsc_object(NCERow, opsys):
    """Construct the appropriate :class:`.NscObject`-derived wrapper from an ``INCERow`` object."""
    try:
        return get_nsc_object_class(NscObjectType(int(NCERow.Type)))(NCERow, opsys)
    except NotImplementedError as ex:
        logger.warn(
            str(ex) + ", returning a NullObject by default. Some things may not work as expected."
        )
        return NullObject(NCERow, opsys)
