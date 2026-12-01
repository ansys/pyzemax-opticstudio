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

"""Internal use module to map AnalysisType to Analysis subclasses."""

from ..enums.analyses import AnalysisType
from .analysis import Analysis
from .coatings import (
    SEQAbsorptionVsAngleAnalysis,
    SEQAbsorptionVsWavelengthAnalysis,
    SEQReflectionVsAngleAnalysis,
    SEQReflectionVsWavelengthAnalysis,
    SEQTransmissionVsAngleAnalysis,
    SEQTransmissionVsWavelengthAnalysis,
)
from .color import ChromaticFocalShiftAnalysis, LateralColorAnalysis
from .detector import _get_detector_viewer_class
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
from .pop import PhysicalOpticsPropagationAnalysis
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


def _get_analysis_cls_from_type(analysis_type: AnalysisType, *, opsys=None, existing_analysis_handle=None):
    """Get the Analysis subclass corresponding to analysis_type."""
    match analysis_type:
        case AnalysisType.DetectorViewer:
            if opsys is None:
                raise ValueError("Detector Viewer mapping requires the owning optical system.")
            return _get_detector_viewer_class(opsys, existing_analysis_handle=existing_analysis_handle)
        case AnalysisType.PhysicalOpticsPropagation:
            return PhysicalOpticsPropagationAnalysis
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
        case AnalysisType.ReflectionvsAngle:
            return SEQReflectionVsAngleAnalysis
        case AnalysisType.ReflectionvsWavelength:
            return SEQReflectionVsWavelengthAnalysis
        case AnalysisType.TransmissionvsAngle:
            return SEQTransmissionVsAngleAnalysis
        case AnalysisType.TransmissionvsWavelength:
            return SEQTransmissionVsWavelengthAnalysis
        case AnalysisType.AbsorptionvsWavelength:
            return SEQAbsorptionVsWavelengthAnalysis
        case AnalysisType.AbsorptionvsAngle:
            return SEQAbsorptionVsAngleAnalysis
        case _:
            return Analysis
