# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
#
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Useful functions related to non-sequential objects."""

import logging

from ..enums import NscObjectType
from ..env import are_nyi_warnings_enabled
from ..utilities.help_files import get_pyzemax_doc_link
from .detectors.polar import DetectorPolarObject
from .detectors.rectangle import DetectorColorObject, DetectorRectangleObject
from .nscobj import ProxyNscObject
from .nullobj import NullObject
from .plane_geometries import AnnulusObject, EllipseObject, RectangleObject, TriangleObject
from .sources.diffractive import SourceDiffractiveObject
from .sources.diode import SourceDiodeObject
from .sources.ellipse import SourceEllipseObject
from .sources.filament import SourceFilamentObject
from .sources.file import (
    SourceDLLObject,
    SourceEULUMDATFileObject,
    SourceFileObject,
    SourceIESNAFileObject,
    SourceImportedObject,
)
from .sources.gauss import SourceGaussianObject
from .sources.point import SourcePointObject
from .sources.radial import SourceRadialObject
from .sources.ray import SourceRayObject
from .sources.rectangle import SourceRectangleObject
from .sources.reference import SourceReferenceObject
from .sources.tube import SourceTubeObject
from .sources.two_angle import SourceTwoAngleObject
from .sources.volume import SourceVolumeCylindricalObject, SourceVolumeEllipseObject, SourceVolumeRectangularObject
from .standard import StandardLensObject, StandardSurfaceObject
from .stops import StopEllipticalObject, StopRectangularObject

logger = logging.getLogger(__name__)


def get_nsc_object_class(obj_type: NscObjectType):
    """Get the derived :class:`.NscObject` type corresponding to ``obj_type``."""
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
        case NscObjectType.SourceDiffractive:
            return SourceDiffractiveObject
        case NscObjectType.SourceDiode:
            return SourceDiodeObject
        case NscObjectType.SourceDLL:
            return SourceDLLObject
        case NscObjectType.SourceEllipse:
            return SourceEllipseObject
        case NscObjectType.SourceEULUMDATFile:
            return SourceEULUMDATFileObject
        case NscObjectType.SourceFilament:
            return SourceFilamentObject
        case NscObjectType.SourceFile:
            return SourceFileObject
        case NscObjectType.SourceGaussian:
            return SourceGaussianObject
        case NscObjectType.SourceIESNAFile:
            return SourceIESNAFileObject
        case NscObjectType.SourceImported:
            return SourceImportedObject
        case NscObjectType.SourcePoint:
            return SourcePointObject
        case NscObjectType.SourceRadial:
            return SourceRadialObject
        case NscObjectType.SourceRay:
            return SourceRayObject
        case NscObjectType.SourceObject:
            return SourceReferenceObject
        case NscObjectType.SourceRectangle:
            return SourceRectangleObject
        case NscObjectType.SourceTube:
            return SourceTubeObject
        case NscObjectType.SourceTwoAngle:
            return SourceTwoAngleObject
        case NscObjectType.SourceVolumeCylindrical:
            return SourceVolumeCylindricalObject
        case NscObjectType.SourceVolumeElliptical:
            return SourceVolumeEllipseObject
        case NscObjectType.SourceVolumeRectangular:
            return SourceVolumeRectangularObject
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
            link = get_pyzemax_doc_link(
                section="user_guide", page="accessing_zos_api", topic="work-with-proxy-surfaces-and-objects"
            )
            logger.warning(
                "Wrapper class for '%s' not yet implemented, returning a ProxyNscObject object instead. See "
                "the documentation (%s) for details on working with these objects.",
                obj_type.name,
                link,
            )
    return cls(NCERow, opsys)
