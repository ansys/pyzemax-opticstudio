import logging
from typing import TYPE_CHECKING

from ....env import are_nyi_warnings_enabled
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
        case "elementpower":
            return ElementPowerParameterSolveSettings
        case "concentricradius":
            return ConcentricRadiusParameterSolveSettings
        case "concentric":
            return ConcentricSurfaceParameterSolveSettings
        case "fnumber":
            return FNumberParameterSolveSettings
        case _:
            raise NotImplementedError(f"Unrecognized parameter solve type '{solve_type}'.")


def _wrap_solve_settings(SolveData, owner: "Parameter", as_new: bool = False):
    try:
        return _get_solve_settings_class(str(SolveData.Type))(owner=owner, NewSolveData=SolveData if as_new else None)
    except NotImplementedError as ex:
        if are_nyi_warnings_enabled():
            logger.warning(str(ex) + f" Returning a generic fixed parameter solve settings object by default.")
        return FixedParameterSolveSettings(owner=owner, NewSolveData=SolveData if as_new else None)
