import logging
from typing import TYPE_CHECKING

from ....env import are_nyi_warnings_enabled
from ....utilities.net import get_zosapi_symbol
from .base import (
    BaseParameterSolveSettings,
    FixedParameterSolveSettings,
    NscObjectPickupParameterSolveSettings,
    SurfacePickupParameterSolveSettings,
    VariableParameterSolveSettings,
    ZPLMacroParameterSolveSettings,
)
from .curvature import (
    AplanaticParameterSolveSettings,
    ChiefRayAngleParameterSolveSettings,
    ChiefRayNormalParameterSolveSettings,
    ConcentricRadiusParameterSolveSettings,
    ConcentricSurfaceParameterSolveSettings,
    ElementPowerParameterSolveSettings,
    FNumberParameterSolveSettings,
    MarginalRayAngleParameterSolveSettings,
    MarginalRayNormalParameterSolveSettings,
)
from .material import (
    MaterialModelParameterSolveSettings,
    MaterialOffsetParameterSolveSettings,
    MaterialSubstituteParameterSolveSettings,
)
from .sdia import (
    AutomaticSDIASolveSettings,
    MaximumSDIASolveSettings,
)
from .thickness import (
    CenterOfCurvatureParameterSolveSettings,
    ChiefRayHeightParameterSolveSettings,
    CompensatorParameterSolveSettings,
    EdgeThicknessParameterSolveSettings,
    MarginalRayHeightParameterSolveSettings,
    OPDParameterSolveSettings,
    PositionParameterSolveSettings,
    PupilPositionParameterSolveSettings,
)

if TYPE_CHECKING:
    from ...base import Parameter

logger = logging.getLogger(__name__)


def _get_solve_settings_class(solve_type: str):
    """Get the parameter solve settings class corresponding to the given solve type string."""
    match solve_type.casefold().replace(" ", ""):
        case "none":
            return BaseParameterSolveSettings
        case "fixed":
            return FixedParameterSolveSettings
        case "variable":
            return VariableParameterSolveSettings
        case "surfacepickup":
            return SurfacePickupParameterSolveSettings
        case "objectpickup":
            return NscObjectPickupParameterSolveSettings
        case "zplmacro" | "zpl" | "macro":
            return ZPLMacroParameterSolveSettings
        case "marginalrayangle":
            return MarginalRayAngleParameterSolveSettings
        case "chiefrayangle":
            return ChiefRayAngleParameterSolveSettings
        case "marginalraynormal":
            return MarginalRayNormalParameterSolveSettings
        case "chiefraynormal":
            return ChiefRayNormalParameterSolveSettings
        case "aplanatic":
            return AplanaticParameterSolveSettings
        case "power" | "elementpower":
            return ElementPowerParameterSolveSettings
        case "concentricradius":
            return ConcentricRadiusParameterSolveSettings
        case "concentricsurface":
            return ConcentricSurfaceParameterSolveSettings
        case "f/#" | "fnumber":
            return FNumberParameterSolveSettings
        case "marginalrayheight":
            return MarginalRayHeightParameterSolveSettings
        case "chiefrayheight":
            return ChiefRayHeightParameterSolveSettings
        case "edgethickness":
            return EdgeThicknessParameterSolveSettings
        case "centerofcurvature" | "coc":
            return CenterOfCurvatureParameterSolveSettings
        case "pupilposition":
            return PupilPositionParameterSolveSettings
        case "position":
            return PositionParameterSolveSettings
        case "opd" | "opticalpathdifference":
            return OPDParameterSolveSettings
        case "compensator":
            return CompensatorParameterSolveSettings
        case "automatic":
            return AutomaticSDIASolveSettings
        case "maximum":
            return MaximumSDIASolveSettings
        case "model" | "materialmodel":
            return MaterialModelParameterSolveSettings
        case "offset" | "materialoffset":
            return MaterialOffsetParameterSolveSettings
        case "substitute" | "materialsubstitute":
            return MaterialSubstituteParameterSolveSettings
        case _:
            raise NotImplementedError(f"Unrecognized parameter solve type '{solve_type}'.")


def _wrap_solve_settings(SolveData, owner: "Parameter", as_new: bool = False):
    try:
        return _get_solve_settings_class(str(SolveData.Type))(owner=owner, NewSolveData=SolveData if as_new else None)
    except NotImplementedError as ex:
        if are_nyi_warnings_enabled():
            logger.warning(str(ex) + f" Returning a generic fixed parameter solve settings object by default.")
        return FixedParameterSolveSettings(owner=owner, NewSolveData=SolveData if as_new else None)


def _map_solve_type(solve_type: str):
    ZST = get_zosapi_symbol("Editors.SolveType")
    settings_cls = _get_solve_settings_class(solve_type)
    return getattr(ZST, settings_cls.data_class_type._solve_type)  # pyright: ignore[reportAttributeAccessIssue]
