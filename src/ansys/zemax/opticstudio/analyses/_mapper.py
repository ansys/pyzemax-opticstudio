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

"""Internal use module to map AnalysisType to Analysis subclasses."""

from ..enums.analyses import AnalysisType
from .analysis import Analysis
from .color import ChromaticFocalShiftAnalysis, LateralColorAnalysis
from .fans import FullFieldAberrationAnalysis, OpticalPathFanAnalysis, PupilAberrationFanAnalysis, RayFanAnalysis
from .fieldcur import FieldCurvatureAndDistortionAnalysis
from .image_simulation import ImageSimulationAnalysis
from .longitudinal import LongitudinalAberrationAnalysis
from .mtf import (
    FftMtfAnalysis,
    FftMtfVsFieldAnalysis,
    FftThroughFocusMtfAnalysis,
    GeometricMtfAnalysis,
    GeometricMtfVsFieldAnalysis,
    GeometricThroughFocusMtfAnalysis,
    HuygensMtfAnalysis,
    HuygensMtfVsFieldAnalysis,
    HuygensThroughFocusAnalysis,
)
from .nscmtf import NscGeometricMtfAnalysis
from .nscspot import NscSpotAnalysis
from .nscsurf import NscSurfaceSagAnalysis
from .psf import FftPsfAnalysis, FftPsfLineEdgeSpreadAnalysis, HuygensPsfAnalysis
from .ri import RelativeIlluminationAnalysis
from .rms import RmsFieldAnalysis, RmsFocusAnalysis, RmsWavelengthAnalysis
from .seidel import SeidelCoefficientsAnalysis
from .seqsrt import SingleRayTraceAnalysis
from .spot import StandardSpotAnalysis
from .surface import (
    SurfaceCurvatureAnalysis,
    SurfaceCurvatureCrossAnalysis,
    SurfacePhaseAnalysis,
    SurfacePhaseCrossAnalysis,
    SurfacePhaseSlopeAnalysis,
    SurfacePhaseSlopeCrossAnalysis,
    SurfaceSagAnalysis,
    SurfaceSagCrossAnalysis,
    SurfaceSlopeAnalysis,
    SurfaceSlopeCrossAnalysis,
)
from .wavefront import WavefrontMapAnalysis


def _get_analysis_cls_from_type(analysis_type: AnalysisType):
    """Get the Analysis subclass corresponding to analysis_type."""
    match analysis_type:
        case AnalysisType.FftMtf:
            return FftMtfAnalysis
        case AnalysisType.FftThroughFocusMtf:
            return FftThroughFocusMtfAnalysis
        case AnalysisType.FftMtfvsField:
            return FftMtfVsFieldAnalysis
        case AnalysisType.FftPsf:
            return FftPsfAnalysis
        case AnalysisType.FftPsfLineEdgeSpread:
            return FftPsfLineEdgeSpreadAnalysis
        case AnalysisType.GeometricMtf:
            return GeometricMtfAnalysis
        case AnalysisType.GeometricThroughFocusMtf:
            return GeometricThroughFocusMtfAnalysis
        case AnalysisType.GeometricMtfvsField:
            return GeometricMtfVsFieldAnalysis
        case AnalysisType.HuygensMtf:
            return HuygensMtfAnalysis
        case AnalysisType.HuygensThroughFocusMtf:
            return HuygensThroughFocusAnalysis
        case AnalysisType.HuygensMtfvsField:
            return HuygensMtfVsFieldAnalysis
        case AnalysisType.HuygensPsf:
            return HuygensPsfAnalysis
        case AnalysisType.FieldCurvatureAndDistortion:
            return FieldCurvatureAndDistortionAnalysis
        case AnalysisType.FullFieldAberration:
            return FullFieldAberrationAnalysis
        case AnalysisType.LateralColor:
            return LateralColorAnalysis
        case AnalysisType.FocalShiftDiagram:
            return ChromaticFocalShiftAnalysis
        case AnalysisType.LongitudinalAberration:
            return LongitudinalAberrationAnalysis
        case AnalysisType.NSCSurfaceSag:
            return NscSurfaceSagAnalysis
        case AnalysisType.NSCGeometricMtf:
            return NscGeometricMtfAnalysis
        case AnalysisType.NSCSpotStandardNative:
            return NscSpotAnalysis
        case AnalysisType.OpticalPathFan:
            return OpticalPathFanAnalysis
        case AnalysisType.PupilAberrationFan:
            return PupilAberrationFanAnalysis
        case AnalysisType.RayFan:
            return RayFanAnalysis
        case AnalysisType.RMSField:
            return RmsFieldAnalysis
        case AnalysisType.RMSFocus:
            return RmsFocusAnalysis
        case AnalysisType.RMSLambdaDiagram:
            return RmsWavelengthAnalysis
        case AnalysisType.RayTrace:
            return SingleRayTraceAnalysis
        case AnalysisType.SeidelCoefficients | AnalysisType.SeidelDiagram:
            return SeidelCoefficientsAnalysis
        case AnalysisType.StandardSpot:
            return StandardSpotAnalysis
        case AnalysisType.SurfaceCurvature:
            return SurfaceCurvatureAnalysis
        case AnalysisType.SurfaceCurvatureCross:
            return SurfaceCurvatureCrossAnalysis
        case AnalysisType.SurfacePhase:
            return SurfacePhaseAnalysis
        case AnalysisType.SurfacePhaseCross:
            return SurfacePhaseCrossAnalysis
        case AnalysisType.SurfacePhaseSlope:
            return SurfacePhaseSlopeAnalysis
        case AnalysisType.SurfaceSlope:
            return SurfaceSlopeAnalysis
        case AnalysisType.SurfacePhaseSlopeCross:
            return SurfacePhaseSlopeCrossAnalysis
        case AnalysisType.SurfaceSag:
            return SurfaceSagAnalysis
        case AnalysisType.SurfaceSagCross:
            return SurfaceSagCrossAnalysis
        case AnalysisType.SurfaceSlopeCross:
            return SurfaceSlopeCrossAnalysis
        case AnalysisType.WavefrontMap:
            return WavefrontMapAnalysis
        case AnalysisType.ImageSimulation:
            return ImageSimulationAnalysis
        case AnalysisType.RelativeIllumination:
            return RelativeIlluminationAnalysis
        case _:
            return Analysis
