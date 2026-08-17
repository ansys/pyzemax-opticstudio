# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
#
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

"""Useful functions related to non-sequential objects."""

import logging

from ..enums import NscObjectType
from ..env import are_nyi_warnings_enabled
from .detectors.polar import DetectorPolarObject
from .detectors.rectangle import DetectorColorObject, DetectorRectangleObject
from .nscobj import ProxyNscObject
from .nullobj import NullObject
from .plane_geometries import AnnulusObject, EllipseObject, RectangleObject, TriangleObject
from .sources.ellipse import SourceEllipseObject
from .sources.point import SourcePointObject
from .sources.ray import SourceRayObject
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
        case NscObjectType.DetectorPolar:
            return DetectorPolarObject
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
        case NscObjectType.SourceRay:
            return SourceRayObject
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
            return ProxyNscObject


def wrap_nsc_object(NCERow, opsys):
    """Construct the appropriate :class:`.NscObject`-derived wrapper from an ``INCERow`` object."""
    obj_type = NscObjectType(int(NCERow.Type))
    cls = get_nsc_object_class(obj_type)
    if cls is ProxyNscObject:
        if are_nyi_warnings_enabled():
            logger.warning(
                "Wrapper class for '%s' not yet implemented, returning a ProxyNscObject object instead. See "
                "the documentation (Getting Started -> Accessing the Underlying ZOS-API -> Working with Proxy "
                "Surfaces and Objects) for details on working with these objects.",
                obj_type.name,
            )
    return cls(NCERow, opsys)
