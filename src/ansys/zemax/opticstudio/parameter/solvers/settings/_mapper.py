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

import logging
from typing import TYPE_CHECKING

from ....enums.parameters import ParameterSolveType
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


def _get_solve_settings_class(solve_type: ParameterSolveType):
    """Get the parameter solve settings class corresponding to the given solve type string."""
    match solve_type:
        case ParameterSolveType.NoSolve:
            return BaseParameterSolveSettings
        case ParameterSolveType.Fixed:
            return FixedParameterSolveSettings
        case ParameterSolveType.Variable:
            return VariableParameterSolveSettings
        case ParameterSolveType.SurfacePickup:
            return SurfacePickupParameterSolveSettings
        case ParameterSolveType.ObjectPickup:
            return NscObjectPickupParameterSolveSettings
        case ParameterSolveType.ZPLMacro:
            return ZPLMacroParameterSolveSettings
        case ParameterSolveType.MarginalRayAngle:
            return MarginalRayAngleParameterSolveSettings
        case ParameterSolveType.ChiefRayAngle:
            return ChiefRayAngleParameterSolveSettings
        case ParameterSolveType.MarginalRayNormal:
            return MarginalRayNormalParameterSolveSettings
        case ParameterSolveType.ChiefRayNormal:
            return ChiefRayNormalParameterSolveSettings
        case ParameterSolveType.Aplanatic:
            return AplanaticParameterSolveSettings
        case ParameterSolveType.ElementPower:
            return ElementPowerParameterSolveSettings
        case ParameterSolveType.ConcentricRadius:
            return ConcentricRadiusParameterSolveSettings
        case ParameterSolveType.ConcentricSurface:
            return ConcentricSurfaceParameterSolveSettings
        case ParameterSolveType.FNumber:
            return FNumberParameterSolveSettings
        case ParameterSolveType.MarginalRayHeight:
            return MarginalRayHeightParameterSolveSettings
        case ParameterSolveType.ChiefRayHeight:
            return ChiefRayHeightParameterSolveSettings
        case ParameterSolveType.EdgeThickness:
            return EdgeThicknessParameterSolveSettings
        case ParameterSolveType.CenterOfCurvature:
            return CenterOfCurvatureParameterSolveSettings
        case ParameterSolveType.PupilPosition:
            return PupilPositionParameterSolveSettings
        case ParameterSolveType.Position:
            return PositionParameterSolveSettings
        case ParameterSolveType.OpticalPathDifference:
            return OPDParameterSolveSettings
        case ParameterSolveType.Compensator:
            return CompensatorParameterSolveSettings
        case ParameterSolveType.Automatic:
            return AutomaticSDIASolveSettings
        case ParameterSolveType.Maximum:
            return MaximumSDIASolveSettings
        case ParameterSolveType.MaterialModel:
            return MaterialModelParameterSolveSettings
        case ParameterSolveType.MaterialOffset:
            return MaterialOffsetParameterSolveSettings
        case ParameterSolveType.MaterialSubstitute:
            return MaterialSubstituteParameterSolveSettings
        case _:
            raise NotImplementedError(f"Unrecognized parameter solve type '{solve_type}'.")


def _wrap_solve_settings(SolveData, owner: "Parameter", as_new: bool = False):
    try:
        return _get_solve_settings_class(ParameterSolveType(int(SolveData.Type)))(
            owner=owner, NewSolveData=SolveData if as_new else None
        )
    except NotImplementedError as ex:
        if are_nyi_warnings_enabled():
            logger.warning(str(ex) + f" Returning a generic fixed parameter solve settings object by default.")
        return FixedParameterSolveSettings(owner=owner, NewSolveData=SolveData if as_new else None)
