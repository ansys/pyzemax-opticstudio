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

"""Useful functions related to surfaces."""

import logging

from ..enums import SurfaceType
from ..env import are_nyi_warnings_enabled
from ..utilities.help_files import get_pyzemax_doc_link
from .abcd import ABCDSurface
from .asphere import (
    AlternateEvenAsphere,
    AlternateOddAsphere,
    EvenAsphere,
    ExtendedEvenAsphere,
    ExtendedOddAsphere,
    OddAsphere,
    QTypeAsphere,
)
from .atmospheric import AtmosphericSurface
from .blackbox import BlackBoxSurface
from .coordbrk import CoordinateBreak
from .fresnel import CylinderFresnelSurface, ExtendedFresnelSurface, FresnelSurface, GeneralizedFresnelSurface
from .geometries import TiltedSurface
from .grating import DiffractionGratingSurface
from .gridsag import GridSagSurface
from .irregular import IrregularSurface
from .paraxial import ParaxialSurface, ParaxialXYSurface
from .polarizers import JonesMatrixSurface, MuellerMatrixSurface
from .polynomial import ExtendedPolynomialSurface, PolynomialSurface
from .spline import CubicSpline, ExtendedCubicSpline
from .standard import BiconicSurface, Standard
from .surface import ProxySurface
from .zernike import ZernikeStandardSag

logger = logging.getLogger(__name__)


def get_surface_class(surf_type: SurfaceType):
    """Get the derived :class:`.Surface` type corresponding to ``surf_type``."""
    match surf_type:
        case SurfaceType.ABCD:
            return ABCDSurface
        case SurfaceType.Atmospheric:
            return AtmosphericSurface
        case SurfaceType.Standard:
            return Standard
        case SurfaceType.Biconic:
            return BiconicSurface
        case SurfaceType.BlackBoxLens:
            return BlackBoxSurface
        case SurfaceType.CubicSpline:
            return CubicSpline
        case SurfaceType.ExtendedCubicSpline:
            return ExtendedCubicSpline
        case SurfaceType.EvenAspheric:
            return EvenAsphere
        case SurfaceType.AlternateEven:
            return AlternateEvenAsphere
        case SurfaceType.ExtendedAsphere:
            return ExtendedEvenAsphere
        case SurfaceType.OddAsphere:
            return OddAsphere
        case SurfaceType.AlternateOdd:
            return AlternateOddAsphere
        case SurfaceType.ExtendedOddAsphere:
            return ExtendedOddAsphere
        case SurfaceType.Fresnel:
            return FresnelSurface
        case SurfaceType.ExtendedFresnel:
            return ExtendedFresnelSurface
        case SurfaceType.CylinderFresnel:
            return CylinderFresnelSurface
        case SurfaceType.QTypeAsphere:
            return QTypeAsphere
        case SurfaceType.ZernikeStandardSag:
            return ZernikeStandardSag
        case SurfaceType.GridSag:
            return GridSagSurface
        case SurfaceType.DiffractionGrating:
            return DiffractionGratingSurface
        case SurfaceType.Irregular:
            return IrregularSurface
        case SurfaceType.Paraxial:
            return ParaxialSurface
        case SurfaceType.ParaxialXY:
            return ParaxialXYSurface
        case SurfaceType.JonesMatrix:
            return JonesMatrixSurface
        case SurfaceType.MuellerMatrix:
            return MuellerMatrixSurface
        case SurfaceType.Polynomial:
            return PolynomialSurface
        case SurfaceType.ExtendedPolynomial:
            return ExtendedPolynomialSurface
        case SurfaceType.GeneralizedFresnel:
            return GeneralizedFresnelSurface
        case SurfaceType.Tilted:
            return TiltedSurface
        case SurfaceType.CoordinateBreak:
            return CoordinateBreak
        case _:
            return ProxySurface


def wrap_surface(LDERow, opsys):
    """Construct the appropriate :class:`.Surface`-derived wrapper from an ``ILDERow`` object."""
    surf_type = SurfaceType(int(LDERow.Type))
    cls = get_surface_class(surf_type)
    if cls is ProxySurface:
        if are_nyi_warnings_enabled():
            link = get_pyzemax_doc_link(
                section="user_guide", page="accessing_zos_api", topic="work-with-proxy-surfaces-and-objects"
            )
            logger.warning(
                "Wrapper class for '%s' not yet implemented, returning a ProxySurface object instead. See "
                "the documentation (%s) for details on working with these objects.",
                surf_type.name,
                link,
            )
    return cls(LDERow, opsys)
