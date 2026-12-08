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

"""Generic analysis launchers and executors."""

import importlib
import logging
from typing import TYPE_CHECKING, ClassVar, Generic, cast
import weakref

from ..._typing import TypeVar
from ...enums.analyses import AnalysisType
from ...opsys import NscSystem, OpticalSystem, SeqSystem
from ...utilities.net import raise_if_owner_destroyed
from ..analysis import Analysis

if TYPE_CHECKING:
    from ...results.outputs.analyses.generic import AnalysisOutput

logger = logging.getLogger(__name__)


class Analyses:
    """An interface through which to open and run analyses on any open optical system."""

    __specialized: ClassVar[dict[AnalysisType, tuple[str, str]]] = {
        AnalysisType.DetectorViewer: ("detector._open_detector_viewer", "detector_viewer"),
        AnalysisType.PhysicalOpticsPropagation: (
            "pop.PhysicalOpticsPropagationAnalysis",
            "physical_optics_propagation",
        ),
        AnalysisType.RayTrace: ("seqsrt.SingleRayTraceAnalysis", "single_ray_trace"),
        AnalysisType.SeidelCoefficients: ("seidel.SeidelCoefficientsAnalysis", "seidel_coefficients"),
        AnalysisType.SeidelDiagram: ("seidel.SeidelCoefficientsAnalysis", "seidel_coefficients"),
        AnalysisType.StandardSpot: ("spot.StandardSpotAnalysis", "standard_spot"),
        AnalysisType.OpticalPathFan: ("fans.OpticalPathFanAnalysis", "opd_fan"),
        AnalysisType.PupilAberrationFan: (
            "fans.PupilAberrationFanAnalysis",
            "pupil_aberration_fan",
        ),
        AnalysisType.FullFieldAberration: ("fans.FullFieldAberrationAnalysis", "full_field_aberration"),
        AnalysisType.RayFan: ("fans.RayFanAnalysis", "ray_fan"),
        AnalysisType.FieldCurvatureAndDistortion: (
            "fieldcur.FieldCurvatureAndDistortionAnalysis",
            "field_curvature_and_distortion",
        ),
        AnalysisType.LongitudinalAberration: (
            "longitudinal.LongitudinalAberrationAnalysis",
            "longitudinal_aberration",
        ),
        AnalysisType.LateralColor: ("color.LateralColorAnalysis", "lateral_color"),
        AnalysisType.FocalShiftDiagram: (
            "color.ChromaticFocalShiftAnalysis",
            "chromatic_focal_shift",
        ),
        AnalysisType.FftMtf: ("mtf.FftMtfAnalysis", "fft_mtf"),
        AnalysisType.FftThroughFocusMtf: ("mtf.FftThroughFocusMtfAnalysis", "fft_tfm"),
        AnalysisType.FftMtfvsField: ("mtf.FftMtfVsFieldAnalysis", "fft_mtf_vs_field"),
        AnalysisType.HuygensMtf: ("mtf.HuygensMtfAnalysis", "huygens_mtf"),
        AnalysisType.HuygensThroughFocusMtf: ("mtf.HuygensThroughFocusMtfAnalysis", "huygens_tfm"),
        AnalysisType.HuygensMtfvsField: ("mtf.HuygensMtfVsFieldAnalysis", "huygens_mtf_vs_field"),
        AnalysisType.GeometricMtf: ("mtf.GeometricMtfAnalysis", "geometric_mtf"),
        AnalysisType.GeometricMtfvsField: ("mtf.GeometricMtfVsFieldAnalysis", "geometric_mtf_vs_field"),
        AnalysisType.GeometricThroughFocusMtf: ("mtf.GeometricThroughFocusMtfAnalysis", "geometric_tfm"),
        AnalysisType.FftPsf: ("psf.FftPsfAnalysis", "fft_psf"),
        AnalysisType.FftPsfLineEdgeSpread: ("psf.FftPsfLineEdgeSpreadAnalysis", "fft_psf_line_edge_spread"),
        AnalysisType.RMSField: ("rms.RmsFieldAnalysis", "rms_field"),
        AnalysisType.RMSFocus: ("rms.RmsFocusAnalysis", "rms_focus"),
        AnalysisType.RMSLambdaDiagram: ("rms.RmsWavelengthAnalysis", "rms_wavelength"),
        AnalysisType.RayTrace: ("seqsrt.SingleRayTraceAnalysis", "single_ray_trace"),
        AnalysisType.ImageSimulation: ("image_simulation.ImageSimulationAnalysis", "image_simulation"),
        AnalysisType.RelativeIllumination: ("ri.RelativeIlluminationAnalysis", "relative_illumination"),
        AnalysisType.WavefrontMap: ("wavefront.WavefrontMapAnalysis", "wavefront_map"),
        AnalysisType.NSCGeometricMtf: ("nscmtf.NscGeometricMtfAnalysis", "nsc_geometric_mtf"),
        AnalysisType.NSCSpotStandardNative: ("nscspot.NscSpotAnalysis", "nsc_spot"),
        AnalysisType.NSCSurfaceSag: ("nscsurf.NscSurfaceSagAnalysis", "nsc_surface_sag"),
        AnalysisType.SurfaceSag: ("surface.SurfaceSagAnalysis", "surface_sag"),
        AnalysisType.SurfaceSagCross: ("surface.SurfaceSagCrossAnalysis", "surface_sag_cross"),
        AnalysisType.SurfaceSlope: ("surface.SurfaceSlopeAnalysis", "surface_slope"),
        AnalysisType.SurfaceCurvature: ("surface.SurfaceCurvatureAnalysis", "surface_curvature"),
        AnalysisType.SurfaceCurvatureCross: (
            "surface.SurfaceCurvatureCrossAnalysis",
            "surface_curvature_cross",
        ),
        AnalysisType.SurfaceSlopeCross: (
            "surface.SurfaceSlopeCrossAnalysis",
            "surface_slope_cross",
        ),
        AnalysisType.SurfacePhase: ("surface.SurfacePhaseAnalysis", "surface_phase"),
        AnalysisType.SurfacePhaseCross: (
            "surface.SurfacePhaseCrossAnalysis",
            "surface_phase_cross",
        ),
        AnalysisType.SurfacePhaseSlope: (
            "surface.SurfacePhaseSlopeAnalysis",
            "surface_phase_slope",
        ),
        AnalysisType.SurfacePhaseSlopeCross: (
            "surface.SurfacePhaseSlopeCrossAnalysis",
            "surface_phase_slope_cross",
        ),
        AnalysisType.ReflectionvsAngle: ("coating.CoatingReflectionVsAngleAnalysis", "coating_reflection_vs_angle"),
        AnalysisType.ReflectionvsWavelength: (
            "coating.CoatingReflectionVsWavelengthAnalysis",
            "coating_reflection_vs_wavelength",
        ),
        AnalysisType.TransmissionvsAngle: (
            "coating.CoatingTransmissionVsAngleAnalysis",
            "coating_transmission_vs_angle",
        ),
        AnalysisType.TransmissionvsWavelength: (
            "coating.CoatingTransmissionVsWavelengthAnalysis",
            "coating_transmission_vs_wavelength",
        ),
        AnalysisType.AbsorptionvsWavelength: (
            "coating.CoatingAbsorptionVsWavelengthAnalysis",
            "coating_absorption_vs_wavelength",
        ),
        AnalysisType.AbsorptionvsAngle: ("coating.CoatingAbsorptionVsAngleAnalysis", "coating_absorption_vs_angle"),
    }

    @staticmethod
    def _get_opsys(opsys: SeqSystem | NscSystem | str | None = None) -> OpticalSystem:
        from ...launcher import get_zos

        zos = get_zos()
        if opsys:  # Use a specified optical system
            if isinstance(opsys, str):
                opsys_name = opsys
                opsys = zos.get_system(opsys_name)
                if opsys is None:
                    raise ValueError(f"No optical system of name '{opsys_name}' exists!")

            if not isinstance(opsys, OpticalSystem):
                raise TypeError("Expected opsys argument to be of type OpticalSystem.")
        else:  # Default to the primary system
            opsys = zos.primary_system

        return opsys

    @classmethod
    def count_open(cls, opsys: SeqSystem | NscSystem | str | None = None) -> int:
        """Get the number of currently open analyses.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem` | str
            Optical system to check. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name or index.

            Default: None, such that :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        count : int
            The number of currently open analyses.
        """
        return len(cls._get_opsys(opsys).get_open_analyses())

    @classmethod
    def close_all(cls, opsys: SeqSystem | NscSystem | str | None = None) -> int:
        """Close all currently open analyses.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem` | str
            Optical system to close analyses on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name or index.

            Default: None, such that :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        num_closed : int
            The number of analyses which were successfully closed.
        """
        opsys_ = cls._get_opsys(opsys)
        analyses = opsys_.get_open_analyses()
        num_analyses = len(analyses)
        for an in analyses:
            an.close()

        logger.info("Closed %d open analyses on system '%s'.", num_analyses, opsys_.name)
        return num_analyses

    @classmethod
    def open(cls, analysis_type: AnalysisType | str, opsys: SeqSystem | NscSystem | str | None = None) -> Analysis:
        """Open a new analysis of the specified type.

        Use :meth:`.Analysis.close` to close the returned analysis object once you
        are finished with it. Alternatively, and the recommended way, call this method
        in a context-managed scope (via a ``with`` block) to do this automatically.

        .. note::

            This is a generic, catch-all method for opening any analysis type; returning
            a base :class:`.Analysis` instance. If a specific method exists for the analysis
            type you need, then you should use that as it provides a more
            tailored API for that analysis. For example, to open a FFT-MTF analysis you
            should call :meth:`.SeqAnalyses.open_fft_mtf` instead of calling this method
            with the corresponding type specified.

        Parameters
        ----------
        analysis_type : :class:`.AnalysisType` | str
            The type of analysis to open.

        opsys : :class:`.SeqSystem` | :class:`.NscSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.Analysis`
            The newly instantiated analysis object.
        """
        if isinstance(analysis_type, str):
            analysis_type = getattr(AnalysisType, analysis_type)
        if not isinstance(analysis_type, AnalysisType):
            raise TypeError("Expected analysis_type to be of type AnalysisType or str.")
        if spec := cls.__specialized.get(analysis_type):
            qualcls, intername = spec
            logger.warning(
                "A specialized Analysis class exists for %s analyses, automatically redirecting "
                "to this. Note that you can use the specific open_%s and run_%s methods, instead "
                "of the generic open and run methods, to get, e.g., better auto-complete "
                "suggestions (and to avoid seeing this warning).",
                analysis_type.name,
                intername,
                intername,
            )
            mod_name, class_name = qualcls.rsplit(".", 1)
            module = importlib.import_module(f"ansys.zemax.opticstudio.analyses.{mod_name}")
            return getattr(module, class_name)(opsys)

        return Analysis(analysis_type, opsys=opsys)

    @classmethod
    def run(
        cls, analysis_type: AnalysisType | str, opsys: SeqSystem | NscSystem | str | None = None, **kwargs
    ) -> "AnalysisOutput":
        """Execute a new analysis of the specified type, with settings given via keyword arguments.

        .. note::

            This is a generic, catch-all method for running any analysis type. If a specific method
            exists for the analysis type you need, then you should use that as it provides
            a more tailored API for that analysis. For example, to run a FFT-MTF analysis you
            should call :meth:`.SeqAnalyses.run_fft_mtf` instead of calling this method with the
            corresponding type specified.

        Parameters
        ----------
        analysis_type : :class:`.AnalysisType` | str
            The type of analysis to open.

        opsys : :class:`.SeqSystem` | :class:`.NscSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        kwargs : Keyword Arguments
            Settings to pass to the analysis before execution.

        Returns
        -------
        out : :class:`.AnalysisOutput`
            An object containing the results from the analysis execution.
        """
        if analysis_type in (AnalysisType.DetectorViewer, "DetectorViewer"):
            from ..detector import _run_detector_viewer

            return _run_detector_viewer(opsys, **kwargs)
        with cls.open(analysis_type, opsys=opsys) as an:
            return an.run(**kwargs)


T_SystemType = TypeVar("T_SystemType", SeqSystem, NscSystem)


class SystemAnalyses(Generic[T_SystemType]):
    """An interface through which to open and run analyses on a specific optical system."""

    def __init__(self, opsys: T_SystemType):
        """Initialize an interface instance for a specific optical system.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem`
            The optical system to associate with this analyses interface.
        """
        self.__opsys = weakref.ref(opsys)

    @property
    @raise_if_owner_destroyed("optical system", "analyses interface")
    def opsys(self) -> T_SystemType:
        """The :class:`.OpticalSystem` associated with this analyses interface."""
        return cast(T_SystemType, self.__opsys())

    @property
    def count_open(self) -> int:
        """Get the number of currently open analyses on the associated optical system."""
        return Analyses.count_open(opsys=self.opsys)

    def close_all(self) -> int:
        """Close all currently open analyses on the associated optical system.

        Returns
        -------
        num_closed : int
            The number of analyses which were successfully closed.
        """
        return Analyses.close_all(opsys=self.opsys)

    def open(self, analysis_type: AnalysisType | str) -> Analysis:
        """Open a new analysis of the specified type.

        Use :meth:`.Analysis.close` to close the returned analysis object once you
        are finished with it. Alternatively, and the recommended way, call this method
        in a context-managed scope (via a ``with`` block) to do this automatically.

        .. note::

            This is a generic, catch-all method for opening any analysis type; returning
            a base :class:`.Analysis` instance. If a specific method exists for the analysis
            type you need, then you should use that as it provides a more
            tailored API for that analysis. For example, to open a FFT-MTF analysis you
            should call :meth:`.SeqSystemAnalyses.open_fft_mtf` instead of calling this method
            with the corresponding type specified.

        Parameters
        ----------
        analysis_type : :class:`.AnalysisType` | str
            The type of analysis to open.

        Returns
        -------
        analysis : :class:`.Analysis`
            The newly instantiated analysis object.
        """
        return Analyses.open(analysis_type, opsys=self.opsys)

    def run(self, analysis_type: AnalysisType | str, **kwargs) -> "AnalysisOutput":
        """Execute a new analysis of the specified type, with settings given via keyword arguments.

        .. note::

            This is a generic, catch-all method for running any analysis type. If a specific method
            exists for the analysis type you need, then you should use that as it provides
            a more tailored API for that analysis. For example, to run a FFT-MTF analysis you
            should call :meth:`.SeqSystemAnalyses.run_fft_mtf` instead of calling this method with the
            corresponding type specified.

        Parameters
        ----------
        analysis_type : :class:`.AnalysisType` | str
            The type of analysis to open.

        kwargs : Keyword Arguments
            Settings to pass to the analysis before execution.

        Returns
        -------
        out : :class:`.AnalysisOutput`
            An object containing the results from the analysis execution.
        """
        return Analyses.run(analysis_type, opsys=self.opsys, **kwargs)
