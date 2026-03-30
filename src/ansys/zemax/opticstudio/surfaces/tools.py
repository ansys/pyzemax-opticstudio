"""Useful functions related to surfaces."""

import logging

from ..enums import SurfaceType
from ..env import are_nyi_warnings_enabled
from .asphere import EvenAsphere, ExtendedEvenAsphere, ExtendedOddAsphere, FresnelSurface, OddAsphere, QTypeAsphere
from .blackbox import BlackBoxSurface
from .coordbrk import CoordinateBreak
from .geometries import TiltedSurface
from .grating import DiffractionGratingSurface
from .paraxial import ParaxialSurface, ParaxialXYSurface
from .polynomial import ExtendedPolynomialSurface, PolynomialSurface
from .standard import BiconicSurface, Standard

logger = logging.getLogger(__name__)


def get_surface_class(surf_type: SurfaceType):
    """Get the derived :class:`.Surface` type corresponding to `surf_type`."""
    match surf_type:
        case SurfaceType.Standard:
            return Standard
        case SurfaceType.Biconic:
            return BiconicSurface
        case SurfaceType.BlackBoxLens:
            return BlackBoxSurface
        case SurfaceType.EvenAspheric:
            return EvenAsphere
        case SurfaceType.ExtendedAsphere:
            return ExtendedEvenAsphere
        case SurfaceType.OddAsphere:
            return OddAsphere
        case SurfaceType.ExtendedOddAsphere:
            return ExtendedOddAsphere
        case SurfaceType.Fresnel:
            return FresnelSurface
        case SurfaceType.QTypeAsphere:
            return QTypeAsphere
        case SurfaceType.DiffractionGrating:
            return DiffractionGratingSurface
        case SurfaceType.Paraxial:
            return ParaxialSurface
        case SurfaceType.ParaxialXY:
            return ParaxialXYSurface
        case SurfaceType.Polynomial:
            return PolynomialSurface
        case SurfaceType.ExtendedPolynomial:
            return ExtendedPolynomialSurface
        case SurfaceType.Tilted:
            return TiltedSurface
        case SurfaceType.CoordinateBreak:
            return CoordinateBreak
        case _:
            raise NotImplementedError(f"Wrapper class for {surf_type} not yet implemented")


# TODO (sjr) This is really only for internal use, so maybe better to have this as some
#            hidden function in opsys.py or something.
def wrap_surface(LDERow, opsys):
    """Construct the appropriate :class:`.Surface`-derived wrapper from an ``ILDERow`` object."""
    try:
        return get_surface_class(SurfaceType(int(LDERow.Type)))(LDERow, opsys)
    except NotImplementedError as ex:
        if are_nyi_warnings_enabled():
            logger.warning(str(ex) + ", returning a Standard surface by default. Some things may not work as expected.")
        return Standard(LDERow, opsys)
