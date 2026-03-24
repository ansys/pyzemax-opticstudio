"""Useful functions related to non-sequential objects."""

import logging

from ..enums import NscObjectType
from ..env import are_nyi_warnings_enabled
from .detectors.rectangle import DetectorColorObject, DetectorRectangleObject
from .nullobj import NullObject
from .plane_geometries import AnnulusObject, EllipseObject, RectangleObject, TriangleObject
from .sources.ellipse import SourceEllipseObject
from .sources.point import SourcePointObject
from .sources.volume import SourceVolumeEllipseObject
from .standard import StandardLensObject, StandardSurfaceObject
from .stops import StopEllipticalObject, StopRectangularObject

logger = logging.getLogger(__name__)


def get_nsc_object_class(obj_type: NscObjectType):
    """Get the derived :class:`.NscObject` type corresponding to `obj_type`."""
    match obj_type:
        case NscObjectType.Annulus:
            return AnnulusObject
        case NscObjectType.DetectorRectangle:
            return DetectorRectangleObject
        case NscObjectType.DetectorColor:
            return DetectorColorObject
        case NscObjectType.Ellipse:
            return EllipseObject
        case NscObjectType.NullObject:
            return NullObject
        case NscObjectType.Rectangle:
            return RectangleObject
        case NscObjectType.SourceEllipse:
            return SourceEllipseObject
        case NscObjectType.SourcePoint:
            return SourcePointObject
        case NscObjectType.SourceVolumeElliptical:
            return SourceVolumeEllipseObject
        case NscObjectType.StandardLens:
            return StandardLensObject
        case NscObjectType.StandardSurface:
            return StandardSurfaceObject
        case NscObjectType.StopElliptical:
            return StopEllipticalObject
        case NscObjectType.StopRectangular:
            return StopRectangularObject
        case NscObjectType.Triangle:
            return TriangleObject
        case _:
            raise NotImplementedError(f"Wrapper class for {obj_type} not yet implemented")


def wrap_nsc_object(NCERow, opsys):
    """Construct the appropriate :class:`.NscObject`-derived wrapper from an ``INCERow`` object."""
    try:
        return get_nsc_object_class(NscObjectType(int(NCERow.Type)))(NCERow, opsys)
    except NotImplementedError as ex:
        if are_nyi_warnings_enabled():
            logger.warning(str(ex) + ", returning a NullObject by default. Some things may not work as expected.")
        return NullObject(NCERow, opsys)
