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

"""Sequential analysis launchers and executors."""

from pathlib import Path
from types import EllipsisType
from typing import TYPE_CHECKING, Literal

from ...opsys import SeqSystem
from ...surfaces import Surface
from ...sysdata.field import Field
from ...sysdata.wavelength import Wavelength
from ...utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealValueOrQuantityTy
from ...utilities.misc import filter_none_to_dict
from ...versioning import AZOSVersion
from ..coatings import (
    SEQAbsorptionVsAngleAnalysis,
    SEQAbsorptionVsWavelengthAnalysis,
    SEQReflectionVsAngleAnalysis,
    SEQReflectionVsWavelengthAnalysis,
    SEQTransmissionVsAngleAnalysis,
    SEQTransmissionVsWavelengthAnalysis,
)
from ..color import ChromaticFocalShiftAnalysis, LateralColorAnalysis
from ..fans import (
    _TY_FFA_ABERRATION_TYPE,
    _TY_FFA_DECOMPOSITION,
    _TY_FFA_DISPLAY,
    _TY_FFA_FIELD_SHAPE,
    _TY_FFA_PUPIL_SAMPLING,
    FullFieldAberrationAnalysis,
    OpticalPathFanAnalysis,
    PupilAberrationFanAnalysis,
    RayFanAnalysis,
)
from ..fieldcur import (
    _TY_DISTORTION_TYPE,
    FieldCurvatureAndDistortionAnalysis,
)
from ..image_simulation import ImageSimulationAnalysis
from ..image_simulation import _TY_ABERRATIONS as _TY_IMAGE_SIMULATION_ABERRATIONS
from ..image_simulation import _TY_FLIP as _TY_IMAGE_SIMULATION_FLIP
from ..image_simulation import _TY_IS_SAMPLING as _TY_IMAGE_SIMULATION_IS_SAMPLING
from ..image_simulation import _TY_REFERENCE as _TY_IMAGE_SIMULATION_REFERENCE
from ..image_simulation import _TY_ROTATION as _TY_IMAGE_SIMULATION_ROTATION
from ..image_simulation import _TY_SAMPLING as _TY_IMAGE_SIMULATION_SAMPLING
from ..longitudinal import LongitudinalAberrationAnalysis
from ..mtf import (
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
from ..mtf import _TY_SAMPLING as _TY_MTF_SAMPLING
from ..mtf import _TY_SCAN_TYPE as _TY_MTF_SCAN_TYPE
from ..mtf import _TY_SCAN_TYPE_THEODOLITE as _TY_MTF_SCAN_TYPE_THEODOLITE
from ..pop import PhysicalOpticsPropagationAnalysis, PhysicalOpticsPropagationOutput
from ..pop import _BEAM_PARAMETERS as _POP_BEAM_PARAMETERS
from ..pop import _TY_BEAM as _TY_POP_BEAM
from ..pop import _TY_DATA as _TY_POP_DATA
from ..pop import _TY_FIBER as _TY_POP_FIBER
from ..pop import _TY_PARAMETERS as _TY_POP_PARAMETERS
from ..pop import _TY_PROJECTION as _TY_POP_PROJECTION
from ..psf import (
    FftPsfAnalysis,
    FftPsfLineEdgeSpreadAnalysis,
    HuygensPsfAnalysis,
)
from ..psf import (
    _TY_AX_PSF_TYPE,
)
from ..psf import _TY_SAMPLING as _TY_PSF_SAMPLING
from ..ri import RelativeIlluminationAnalysis
from ..ri import _TY_SCAN_TYPE as _TY_RI_SCAN_TYPE
from ..ri import _TY_SCAN_TYPE_THEODOLITE as _TY_RI_SCAN_TYPE_THEODOLITE
from ..rms import (
    _TY_FLD_DENS,
    _TY_FOCUS_DENS,
    _TY_RAY_DENS_GQ,
    _TY_RAY_DENS_RA,
    _TY_WAVE_DENS,
    RmsFieldAnalysis,
    RmsFieldMapAnalysis,
    RmsFocusAnalysis,
    RmsWavelengthAnalysis,
)
from ..seidel import SeidelCoefficientsAnalysis
from ..seqsrt import SingleRayTraceAnalysis
from ..seqsrt import _TY_RAY_TRACE_TYPE as _TY_SINGLE_RAY_TRACE_TYPE
from ..spot import StandardSpotAnalysis
from ..spot import _TY_PATTERN as _TY_SPOT_PATTERN
from ..spot import _TY_REFER_TO as _TY_SPOT_REFER_TO
from ..surface import (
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
from ..surface import (
    _TY_CROSS_SAMPLING,
    _TY_DATA,
)
from ..surface import _TY_SAMPLING as _TY_SF_SAMPLING
from ..wavefront import WavefrontMapAnalysis
from ..wavefront import _TY_POLARIZATION as _TY_WM_POLARIZATION
from ..wavefront import _TY_SAMPLING as _TY_WM_SAMPLING
from .base import Analyses, SystemAnalyses

if TYPE_CHECKING:
    from ...results.outputs.analyses.coatings import (
        SEQAbsorptionVsAngleOutput,
        SEQAbsorptionVsWavelengthOutput,
        SEQReflectionVsAngleOutput,
        SEQReflectionVsWavelengthOutput,
        SEQTransmissionVsAngleOutput,
        SEQTransmissionVsWavelengthOutput,
    )
    from ...results.outputs.analyses.color import ChromaticFocalShiftOutput, LateralColorOutput
    from ...results.outputs.analyses.fans import (
        FullFieldAberrationOutput,
        OpticalPathFanOutput,
        PupilAberrationFanOutput,
        RayFanOutput,
    )
    from ...results.outputs.analyses.fieldcur import FieldCurvatureAndDistortionOutput
    from ...results.outputs.analyses.image_simulation import ImageSimulationOutput
    from ...results.outputs.analyses.longitudinal import LongitudinalAberrationOutput
    from ...results.outputs.analyses.mtf import (
        FftMtfOutput,
        FftMtfVsFieldOutput,
        FftThroughFocusMtfOutput,
        GeometricMtfOutput,
        GeometricMtfVsFieldOutput,
        GeometricThroughFocusMtfOutput,
        HuygensMtfOutput,
        HuygensMtfVsFieldOutput,
        HuygensThroughFocusMtfOutput,
    )
    from ...results.outputs.analyses.psf import FftPsfLineEdgeSpreadOutput, FftPsfOutput, HuygensPsfOutput
    from ...results.outputs.analyses.ri import RelativeIlluminationOutput
    from ...results.outputs.analyses.rms import RmsFieldMapOutput, RmsFieldOutput, RmsFocusOutput, RmsWavelengthOutput
    from ...results.outputs.analyses.seidel import SeidelCoefficientsOutput
    from ...results.outputs.analyses.seqsrt import SingleRayTraceOutput
    from ...results.outputs.analyses.spot import StandardSpotOutput
    from ...results.outputs.analyses.surface import (
        SurfaceCurvatureCrossOutput,
        SurfaceCurvatureOutput,
        SurfacePhaseCrossOutput,
        SurfacePhaseOutput,
        SurfacePhaseSlopeCrossOutput,
        SurfacePhaseSlopeOutput,
        SurfaceSagCrossOutput,
        SurfaceSagOutput,
        SurfaceSlopeCrossOutput,
        SurfaceSlopeOutput,
    )
    from ...results.outputs.analyses.wavefront import WavefrontMapOutput


_POP_BEAM_PARAMETER_DEFAULTS = {
    "waist_x": "5 um",
    "waist_y": "5 um",
    "decenter_x": 0,
    "decenter_y": 0,
    "aperture_x": 0,
    "aperture_y": 0,
    "order_x": 0,
    "order_y": 0,
    "angle_x": "1 deg",
    "angle_y": "1 deg",
    "size_x": "10 um",
    "size_y": "10 um",
    "seed": 1,
    "scale": 1.0,
    "waist_position_x": 0,
    "waist_position_y": 0,
}


class SeqAnalyses(Analyses):
    """An interface through which to open and run sequential mode analyses on any open system."""

    #### Coating RTA #####

    @staticmethod
    def open_coating_reflection_vs_angle(opsys: SeqSystem | str | None = None) -> SEQReflectionVsAngleAnalysis:
        """Open a new Coating Reflection vs Angle analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.SEQReflectionVsAngleAnalysis`
            The newly instantiated analysis object.
        """
        return SEQReflectionVsAngleAnalysis(opsys)

    @classmethod
    def run_coating_reflection_vs_angle(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        surf: Surface | str | int = 1,
        wave: Wavelength | str | int = "primary",
        min_angle: ConvertableToRealScalarQuantityTy = 0,
        max_angle: ConvertableToRealScalarQuantityTy = 90,
    ) -> "SEQReflectionVsAngleOutput":
        """Execute a new Coating Reflection vs Angle analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the coating reflection vs angle is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: 1, such that the :attr:`.SeqSystem.front_surface` is used.

        wave : :class:`.Wavelength` | str | int
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)

            Default: "primary", such that the primary wavelength is used.

        min_angle : :class:`pint.Quantity` | float | int | str
            Minimum angle for which to compute reflection vs angle data.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0

        max_angle : :class:`pint.Quantity` | float | int | str
            Maximum angle for which to compute reflection vs angle data.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 90

        Returns
        -------
        out : :class:`.SEQReflectionVsAngleOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_coating_reflection_vs_angle(opsys) as an:
            return an.run(
                name=name,
                surf=surf,
                wave=wave,
                min_angle=min_angle,
                max_angle=max_angle,
            )

    @staticmethod
    def open_coating_transmission_vs_angle(opsys: SeqSystem | str | None = None) -> SEQTransmissionVsAngleAnalysis:
        """Open a new Coating Transmission vs Angle analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.SEQTransmissionVsAngleAnalysis`
            The newly instantiated analysis object.
        """
        return SEQTransmissionVsAngleAnalysis(opsys)

    @classmethod
    def run_coating_transmission_vs_angle(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        surf: Surface | str | int = 1,
        wave: Wavelength | str | int = "primary",
        min_angle: ConvertableToRealScalarQuantityTy = 0,
        max_angle: ConvertableToRealScalarQuantityTy = 90,
    ) -> "SEQTransmissionVsAngleOutput":
        """Execute a new Coating Transmission vs Angle analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the coating transmission vs angle is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: 1, such that the :attr:`.SeqSystem.front_surface` is used.

        wave : :class:`.Wavelength` | str | int
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)

            Default: "primary", such that the primary wavelength is used.

        min_angle : :class:`pint.Quantity` | float | int | str
            Minimum angle for which to compute transmission vs angle data.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0

        max_angle : :class:`pint.Quantity` | float | int | str
            Maximum angle for which to compute transmission vs angle data.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 90

        Returns
        -------
        out : :class:`.SEQTransmissionVsAngleOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_coating_transmission_vs_angle(opsys) as an:
            return an.run(
                name=name,
                surf=surf,
                wave=wave,
                min_angle=min_angle,
                max_angle=max_angle,
            )

    @staticmethod
    def open_coating_absorption_vs_angle(opsys: SeqSystem | str | None = None) -> SEQAbsorptionVsAngleAnalysis:
        """Open a new Coating Absorption vs Angle analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.SEQAbsorptionVsAngleAnalysis`
            The newly instantiated analysis object.
        """
        return SEQAbsorptionVsAngleAnalysis(opsys)

    @classmethod
    def run_coating_absorption_vs_angle(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        surf: Surface | str | int = 1,
        wave: Wavelength | str | int = "primary",
        min_angle: ConvertableToRealScalarQuantityTy = 0,
        max_angle: ConvertableToRealScalarQuantityTy = 90,
    ) -> "SEQAbsorptionVsAngleOutput":
        """Execute a new Coating Absorption vs Angle analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the coating absorption vs angle is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: 1, such that the :attr:`.SeqSystem.front_surface` is used.

        wave : :class:`.Wavelength` | str | int
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)

            Default: "primary", such that the primary wavelength is used.

        min_angle : :class:`pint.Quantity` | float | int | str
            Minimum angle for which to compute absorption vs angle data.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0

        max_angle : :class:`pint.Quantity` | float | int | str
            Maximum angle for which to compute absorption vs angle data.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 90

        Returns
        -------
        out : :class:`.SEQAbsorptionVsAngleOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_coating_absorption_vs_angle(opsys) as an:
            return an.run(
                name=name,
                surf=surf,
                wave=wave,
                min_angle=min_angle,
                max_angle=max_angle,
            )

    @staticmethod
    def open_coating_reflection_vs_wavelength(
        opsys: SeqSystem | str | None = None,
    ) -> SEQReflectionVsWavelengthAnalysis:
        """Open a new Coating Reflection vs Wavelength analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.SEQReflectionVsWavelengthAnalysis`
            The newly instantiated analysis object.
        """
        return SEQReflectionVsWavelengthAnalysis(opsys)

    @classmethod
    def run_coating_reflection_vs_wavelength(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        surf: Surface | str | int = 1,
        min_wave: ConvertableToRealScalarQuantityTy = 0.4,
        max_wave: ConvertableToRealScalarQuantityTy = 0.7,
        angle: ConvertableToRealScalarQuantityTy = 0,
    ) -> "SEQReflectionVsWavelengthOutput":
        """Execute a new Coating Reflection vs Wavelength analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the coating reflection vs wavelength is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: 1, such that the :attr:`.SeqSystem.front_surface` is used.

        min_wave : :class:`pint.Quantity` | float | int | str
            Minimum wavelength for which to compute reflection vs wavelength data.

            If a value is specified without units, it is assumed to be in micrometers.

            Default: 0.4

        max_wave : :class:`pint.Quantity` | float | int | str
            Maximum wavelength for which to compute reflection vs wavelength data.

            If a value is specified without units, it is assumed to be in micrometers.

            Default: 0.7

        angle : :class:`pint.Quantity` | float | int | str
            Angle of incidence at which to evaluate the reflection vs wavelength data.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0

        Returns
        -------
        out : :class:`.SEQReflectionVsWavelengthOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_coating_reflection_vs_wavelength(opsys) as an:
            return an.run(
                name=name,
                surf=surf,
                min_wave=min_wave,
                max_wave=max_wave,
                angle=angle,
            )

    @staticmethod
    def open_coating_transmission_vs_wavelength(
        opsys: SeqSystem | str | None = None,
    ) -> SEQTransmissionVsWavelengthAnalysis:
        """Open a new Coating Transmission vs Wavelength analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.SEQTransmissionVsWavelengthAnalysis`
            The newly instantiated analysis object.
        """
        return SEQTransmissionVsWavelengthAnalysis(opsys)

    @classmethod
    def run_coating_transmission_vs_wavelength(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        surf: Surface | str | int = 1,
        min_wave: ConvertableToRealScalarQuantityTy = 0.4,
        max_wave: ConvertableToRealScalarQuantityTy = 0.7,
        angle: ConvertableToRealScalarQuantityTy = 0,
    ) -> "SEQTransmissionVsWavelengthOutput":
        """Execute a new Coating Transmission vs Wavelength analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the coating transmission vs wavelength is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: 1, such that the :attr:`.SeqSystem.front_surface` is used.

        min_wave : :class:`pint.Quantity` | float | int | str
            Minimum wavelength for which to compute transmission vs wavelength data.

            If a value is specified without units, it is assumed to be in micrometers.

            Default: 0.4

        max_wave : :class:`pint.Quantity` | float | int | str
            Maximum wavelength for which to compute transmission vs wavelength data.

            If a value is specified without units, it is assumed to be in micrometers.

            Default: 0.7

        angle : :class:`pint.Quantity` | float | int | str
            Angle of incidence at which to evaluate the transmission vs wavelength data.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0

        Returns
        -------
        out : :class:`.SEQTransmissionVsWavelengthOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_coating_transmission_vs_wavelength(opsys) as an:
            return an.run(
                name=name,
                surf=surf,
                min_wave=min_wave,
                max_wave=max_wave,
                angle=angle,
            )

    @staticmethod
    def open_coating_absorption_vs_wavelength(
        opsys: SeqSystem | str | None = None,
    ) -> SEQAbsorptionVsWavelengthAnalysis:
        """Open a new Coating Absorption vs Wavelength analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.SEQAbsorptionVsWavelengthAnalysis`
            The newly instantiated analysis object.
        """
        return SEQAbsorptionVsWavelengthAnalysis(opsys)

    @classmethod
    def run_coating_absorption_vs_wavelength(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        surf: Surface | str | int = 1,
        min_wave: ConvertableToRealScalarQuantityTy = 0.4,
        max_wave: ConvertableToRealScalarQuantityTy = 0.7,
        angle: ConvertableToRealScalarQuantityTy = 0,
    ) -> "SEQAbsorptionVsWavelengthOutput":
        """Execute a new Coating Absorption vs Wavelength analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the coating absorption vs wavelength is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: 1, such that the :attr:`.SeqSystem.front_surface` is used.

        min_wave : :class:`pint.Quantity` | float | int | str
            Minimum wavelength for which to compute absorption vs wavelength data.

            If a value is specified without units, it is assumed to be in micrometers.

            Default: 0.4

        max_wave : :class:`pint.Quantity` | float | int | str
            Maximum wavelength for which to compute absorption vs wavelength data.

            If a value is specified without units, it is assumed to be in micrometers.

            Default: 0.7

        angle : :class:`pint.Quantity` | float | int | str
            Angle of incidence at which to evaluate the absorption vs wavelength data.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0

        Returns
        -------
        out : :class:`.SEQAbsorptionVsWavelengthOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_coating_absorption_vs_wavelength(opsys) as an:
            return an.run(
                name=name,
                surf=surf,
                min_wave=min_wave,
                max_wave=max_wave,
                angle=angle,
            )

    #### Single Ray Trace #####

    @staticmethod
    def open_single_ray_trace(opsys: SeqSystem | str | None = None) -> SingleRayTraceAnalysis:
        """Open a new Single Ray Trace analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.SingleRayTraceAnalysis`
            The newly instantiated analysis object.
        """
        return SingleRayTraceAnalysis(opsys)

    @classmethod
    def run_single_ray_trace(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        field: Field | str | int | Literal["arbitrary"] | None = None,
        wave: Wavelength | str | int | None = "primary",
        use_global: bool = False,
        ray_trace_type: _TY_SINGLE_RAY_TRACE_TYPE = "DirectionCosines",
        hx: float | None = 0.0,
        hy: float | None = 0.0,
        px: float | None = 0.0,
        py: float | None = 1.0,
    ) -> "SingleRayTraceOutput":
        """Execute a new Single Ray Trace analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        field : :class:`.Field` | str | int | {"arbitrary"}
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "arbitrary" to specify an arbitrary field point via ``hx`` and ``hy``

            Default: None, such that an arbitrary field point is used.

        wave : :class:`.Wavelength` | str | int
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)

            Default: "primary", such that the primary wavelength is used.

        use_global : bool
            Whether ray coordinates are given in global (vs local) coordinates.

            Default: False

        ray_trace_type : {"DirectionCosines", "TangentAngle", "YmUmYcUc"}
            The type of single ray trace calculation to perform.

            Default: "DirectionCosines"

        hx, hy : float
            The normalized field point coordinates for an arbitrary field point specification. These are only
            considered if ``field`` is set to "arbitrary" or None.

            Default: 0.0, 0.0

        px, py : float
            The normalized pupil point coordinates. These are only considered if ``ray_trace_type`` is
            set to "DirectionCosines" or "TangentAngle".

            Default: 0.0, 1.0

        Returns
        -------
        out : :class:`.SingleRayTraceOutput`
            An object containing the results from the analysis execution.
        """
        if field is None:
            field = "arbitrary"
        with cls.open_single_ray_trace(opsys) as an:
            return an.run(
                name=name,
                field=field,
                wave=wave,
                use_global=use_global,
                ray_trace_type=ray_trace_type,
                hx=hx,
                hy=hy,
                px=px,
                py=py,
            )

    ##### Seidel Coefficients #####

    @staticmethod
    def open_seidel_coefficients(opsys: SeqSystem | str | None = None) -> SeidelCoefficientsAnalysis:
        """Open a new Seidel coefficients analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.SeidelCoefficientsAnalysis`
            The newly instantiated analysis object.
        """
        return SeidelCoefficientsAnalysis(opsys)

    @classmethod
    def run_seidel_coefficients(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        wave: Wavelength | str | int = "primary",
    ) -> "SeidelCoefficientsOutput":
        """Execute a new Seidel coefficients analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        wave : :class:`.Wavelength` | str | int
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)

            Default: "primary", such that the primary wavelength is used.

        Returns
        -------
        out : :class:`.SeidelCoefficientsOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_seidel_coefficients(opsys) as an:
            return an.run(name=name, wave=wave)

    ##### Spot #####

    @staticmethod
    def open_standard_spot(opsys: SeqSystem | str | None = None) -> StandardSpotAnalysis:
        """Open a new Standard Spot analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.StandardSpotAnalysis`
            The newly instantiated analysis object.
        """
        return StandardSpotAnalysis(opsys)

    @classmethod
    def run_standard_spot(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        surf: Surface | str | int = "image",
        field: Field | str | int | Literal["all"] = "all",
        wave: Wavelength | str | int | Literal["all"] = "all",
        ray_density: int = 6,
        pattern: _TY_SPOT_PATTERN = "hexapolar",
        refer_to: _TY_SPOT_REFER_TO = "chief",
        use_direction_cosines: bool = False,
        use_pol: bool = False,
        scatter_rays: bool = False,
    ) -> "StandardSpotOutput":
        """Execute a new Standard Spot analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the Spot analysis is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: "image", such that the image surface (:attr:`.SeqSystem.image_surface`) is used.

        field : :class:`.Field` | str | int | {"all"}
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: "all", such that all fields in the system are considered.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that all wavelengths in the system are considered.

        ray_density : int
            Density / sampling of the ray grid.

            Default: 6

        pattern : {"square", "hexapolar", "dithered"}
            The pattern of rays as they appear in a pupil plane.

            Default: "hexapolar"

        refer_to : {"chief", "centroid", "middle", "vertex"}
            The reference point for the calculations.

            Default: "chief"

        use_direction_cosines : bool
            Whether to compute ray direction cosines instead of spatial coordinates.

            Default: False

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        scatter_rays : bool
            Whether rays are statistically scattered where appropriate.

            Default: False

        Returns
        -------
        out : :class:`.StandardSpotOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_standard_spot(opsys) as an:
            return an.run(
                name=name,
                surf=surf,
                field=field,
                wave=wave,
                ray_density=ray_density,
                pattern=pattern,
                refer_to=refer_to,
                use_direction_cosines=use_direction_cosines,
                use_pol=use_pol,
                scatter_rays=scatter_rays,
            )

    ##### Fans #####

    @staticmethod
    def open_opd_fan(opsys: SeqSystem | str | None = None) -> OpticalPathFanAnalysis:
        """Open a new OPD Fan analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.OpticalPathFanAnalysis`
            The newly instantiated analysis object.
        """
        return OpticalPathFanAnalysis(opsys)

    @classmethod
    def run_opd_fan(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        surf: Surface | str | int = "image",
        field: Field | str | int | Literal["all"] = "all",
        wave: Wavelength | str | int | Literal["all"] = "all",
        num_rays: int = 20,
        vignette_pupil: bool = True,
        check_aper: bool = True,
    ) -> "OpticalPathFanOutput":
        """Execute a new OPD Fan analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the OPD is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: "image", such that the image surface (:attr:`.SeqSystem.image_surface`) is used.

        field : :class:`.Field` | str | int | {"all"}
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: "all", such that all fields in the system are considered.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that all wavelengths in the system are considered.

        num_rays : int
            Number of rays traced per quadrant. This results in a pupil axis resolution of ``2 * num_rays + 1``.

            Default: 20, such that the pupil axis size is 41.

        vignette_pupil : bool
            Whether the pupil data is scaled to the unvignetted pupil.

            Default: True

        check_aper : bool
            Whether to check if rays pass all surface apertures.

            Default: True

        Returns
        -------
        out : :class:`.OpticalPathFanOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_opd_fan(opsys) as an:
            return an.run(
                name=name,
                surf=surf,
                field=field,
                wave=wave,
                num_rays=num_rays,
                vignette_pupil=vignette_pupil,
                check_aper=check_aper,
            )

    @staticmethod
    def open_pupil_aberration_fan(opsys: SeqSystem | str | None = None) -> PupilAberrationFanAnalysis:
        """Open a Pupil Aberration Fan analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.PupilAberrationFanAnalysis`
            The newly instantiated analysis object.
        """
        return PupilAberrationFanAnalysis(opsys)

    @classmethod
    def run_pupil_aberration_fan(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        field: Field | str | int | Literal["all"] = "all",
        wave: Wavelength | str | int | Literal["all"] = "all",
        num_rays: int = 20,
        vignette_pupil: bool = True,
        check_aper: bool = True,
    ) -> "PupilAberrationFanOutput":
        """Execute a new Pupil Aberration Fan analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        field : :class:`.Field` | str | int | {"all"}
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: "all", such that all fields in the system are considered.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that all wavelengths in the system are considered.

        num_rays : int
            Number of rays traced per quadrant. This results in a pupil axis resolution of ``2 * num_rays + 1``.

            Default: 20, such that the pupil axis size is 41.

        vignette_pupil : bool
            Whether the pupil data is scaled to the unvignetted pupil.

            Default: True

        check_aper : bool
            Whether to check if rays pass all surface apertures.

            Default: True

        Returns
        -------
        out : :class:`.PupilAberrationFanOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_pupil_aberration_fan(opsys) as an:
            return an.run(
                name=name,
                field=field,
                wave=wave,
                num_rays=num_rays,
                vignette_pupil=vignette_pupil,
                check_aper=check_aper,
            )

    @staticmethod
    def open_full_field_aberration(opsys: SeqSystem | str | None = None) -> FullFieldAberrationAnalysis:
        """Open a new Full Field Aberration analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.FullFieldAberrationAnalysis`
            The newly instantiated analysis object.
        """
        return FullFieldAberrationAnalysis(opsys)

    @classmethod
    def run_full_field_aberration(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        field: Field | str | int = 1,
        wave: Wavelength | str | int = "primary",
        field_shape: _TY_FFA_FIELD_SHAPE = "elliptical",
        x_field_width: ConvertableToRealScalarQuantityTy = "auto",
        y_field_width: ConvertableToRealScalarQuantityTy = "auto",
        x_field_sampling: int = 11,
        y_field_sampling: int = 11,
        pupil_sampling: _TY_FFA_PUPIL_SAMPLING = "32x32",
        display: _TY_FFA_DISPLAY = "absolute",
        decomposition: _TY_FFA_DECOMPOSITION = "zernike_terms",
        maximum_term: int = 37,
        aberration_type: _TY_FFA_ABERRATION_TYPE = "defocus",
        aberration_number: int = 0,
    ) -> "FullFieldAberrationOutput":
        """Execute a new Full Field Aberration analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        field : :class:`.Field` | str | int
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            Default: 1

        wave : :class:`.Wavelength` | str | int
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)

            Default: "primary", such that the primary wavelength is used.

        field_shape : {"rectangular", "elliptical"}
            The shape of the sampled field region.

            Default: "elliptical"

        x_field_width : :class:`pint.Quantity` | float | int | str
            The width of the sampled field region in the x direction.

            Default: "auto"

        y_field_width : :class:`pint.Quantity` | float | int | str
            The width of the sampled field region in the y direction.

            Default: "auto"

        x_field_sampling : int
            The number of samples in the x direction for the sampled field region.

            Default: 11

        y_field_sampling : int
            The number of samples in the y direction for the sampled field region.

            Default: 11

        pupil_sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Resolution of the ray grid used to sample the pupil.

            Default: "32x32"

        display : {"absolute", "relative", "average"}
            Aberration display normalization type.

            Default: "absolute"

        decomposition : {"zernike_terms"}
            Aberration decomposition basis.

            Default: "zernike_terms"

        maximum_term : int | None
            The maximum Zernike term to include in the decomposition.

            Default: 37

        aberration_type : {"defocus", "primary_astigmatism", "primary_coma", "specified_term"}
            The type of aberration to analyze.

            Default: "defocus"

        aberration_number : int | None
            The specific aberration number to analyze when aberration_type is "specified_term".

            Default: 0

        Returns
        -------
        out : :class:`.FullFieldAberrationOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_full_field_aberration(opsys) as an:
            return an.run(
                name=name,
                field=field,
                wave=wave,
                field_shape=field_shape,
                x_field_width=None if x_field_width == "auto" else x_field_width,
                y_field_width=None if y_field_width == "auto" else y_field_width,
                x_field_sampling=x_field_sampling,
                y_field_sampling=y_field_sampling,
                pupil_sampling=pupil_sampling,
                display=display,
                decomposition=decomposition,
                maximum_term=maximum_term,
                aberration_type=aberration_type,
                aberration_number=aberration_number,
            )

    @staticmethod
    def open_ray_fan(opsys: SeqSystem | str | None = None) -> RayFanAnalysis:
        """Open a new Ray Aberration analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.RayFanAnalysis`
            The newly instantiated analysis object.
        """
        return RayFanAnalysis(opsys)

    @classmethod
    def run_ray_fan(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        surf: Surface | str | int = "image",
        field: Field | str | int | Literal["all"] = "all",
        wave: Wavelength | str | int | Literal["all"] = "all",
        num_rays: int = 20,
        vignette_pupil: bool = True,
        check_aper: bool = True,
        tangential: Literal["x", "y"] = "y",
        sagittal: Literal["x", "y"] = "x",
    ) -> "RayFanOutput":
        """Execute a new Ray Aberration Fan analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the Ray Aberration Fan is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: "image", such that the image surface (:attr:`.SeqSystem.image_surface`) is used.

        field : :class:`.Field` | str | int | {"all"}
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: "all", such that all fields in the system are considered.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that all wavelengths in the system are considered.

        num_rays : int
            Number of rays traced per quadrant. This results in a pupil axis resolution of ``2 * num_rays + 1``.

            Default: 20, such that the pupil axis size is 41.

        vignette_pupil : bool
            Whether the pupil data is scaled to the unvignetted pupil.

            Default: True

        check_aper : bool
            Whether to check if rays pass all surface apertures.

            Default: True

        tangential : {"x", "y"}
            Tangential fan aberration component.

            Default: "y"

        sagittal : {"x", "y"}
            Sagittal fan aberration component.

            Default: "x"

        Returns
        -------
        out : :class:`.RayFanOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_ray_fan(opsys) as an:
            return an.run(
                name=name,
                surf=surf,
                field=field,
                wave=wave,
                num_rays=num_rays,
                vignette_pupil=vignette_pupil,
                check_aper=check_aper,
                tangential=tangential,
                sagittal=sagittal,
            )

    ##### Aberration #####

    @staticmethod
    def open_field_curvature_and_distortion(
        opsys: SeqSystem | str | None = None,
    ) -> FieldCurvatureAndDistortionAnalysis:
        """Open a new Field Curvature and Distortion analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.FieldCurvatureAndDistortionAnalysis`
            The newly instantiated analysis object.
        """
        return FieldCurvatureAndDistortionAnalysis(opsys)

    @classmethod
    def run_field_curvature_and_distortion(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        wave: Wavelength | str | int | Literal["all"] = "all",
        orientation: Literal["-x", "+x", "-y", "+y"] = "+y",
        distortion_type: _TY_DISTORTION_TYPE = "ftan-theta",
        use_relative_distortion: bool = True,
        ignore_vignetting: bool = True,
        reference_field: Field | str | int | None = None,
        field_aspect_ratio: RealValueOrQuantityTy = 1.0,
    ) -> "FieldCurvatureAndDistortionOutput":
        """Execute a new field curvature and distortion analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that all wavelengths in the system are considered.

        orientation : {"-x", "+x", "-y", "+y"}
            Direction of field to analyze. "-x" and "+x" correspond to the horizontal direction, while
            "-y" and "+y" correspond to the vertical direction.

            Default: "+y"

        distortion_type : {"ftan-theta", "ftheta", "calibrated-ftan-theta", "calibrated-ftheta", "smia-tv"}
            Type of distortion to analyze.

            Default: "ftan-theta"

        use_relative_distortion : bool
            Whether to report distortion as a percentage of the field height. If False, distortion is
            reported in the same units as the field curvature.

            Default: True

        ignore_vignetting : bool
            Whether to ignore vignetted rays in the analysis.

            Default: True

        reference_field : :class:`.Field` | str | int | None
            The reference field to use for SMIA-TV distortion analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            This setting is only used for the "smia-tv" distortion type, and is ignored for other distortion types.

            Default: None

        field_aspect_ratio : float
            The aspect ratio of the field of view, defined as the ratio of the field height to the field width.

            This setting is only used for the "smia-tv" distortion type, and is ignored for other distortion types.

            Default: 1.0

        Returns
        -------
        out : :class:`.FieldCurvatureAndDistortionOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_field_curvature_and_distortion(opsys) as an:
            return an.run(
                name=name,
                wave=wave,
                orientation=orientation,
                distortion_type=distortion_type,
                use_relative_distortion=use_relative_distortion,
                ignore_vignetting=ignore_vignetting,
                reference_field=reference_field,
                field_aspect_ratio=field_aspect_ratio,
            )

    @staticmethod
    def open_longitudinal_aberration(opsys: SeqSystem | str | None = None) -> LongitudinalAberrationAnalysis:
        """Open a new Longitudinal Aberration analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.LongitudinalAberrationAnalysis`
            The newly instantiated analysis object.
        """
        return LongitudinalAberrationAnalysis(opsys)

    @classmethod
    def run_longitudinal_aberration(
        cls, opsys: SeqSystem | str | None = None, name: str | None = None
    ) -> "LongitudinalAberrationOutput":
        """Execute a new Longitudinal Aberration analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        Returns
        -------
        out : :class:`.LongitudinalAberrationOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_longitudinal_aberration(opsys) as an:
            return an.run(name=name)

    @staticmethod
    def open_lateral_color(opsys: SeqSystem | str | None = None) -> LateralColorAnalysis:
        """Open a new Lateral Color analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.LateralColorAnalysis`
            The newly instantiated analysis object.
        """
        return LateralColorAnalysis(opsys)

    @classmethod
    def run_lateral_color(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        all_waves: bool = False,
        use_real_rays: bool = True,
        include_airy_disk: bool = True,
    ) -> "LateralColorOutput":
        """Execute a new Lateral Color analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        all_waves : bool
            Whether to compute lateral color for all wavelengths.

            If False, then the difference between the shortest and longest wavelength rays is used.

            Default: False

        use_real_rays : bool
            Whether to use real or paraxial rays.

            Default: True

        include_airy_disk : bool
            Whether to include the Airy disk radius in the results data.

            Default: True

        Returns
        -------
        out : :class:`.LateralColorOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_lateral_color(opsys) as an:
            return an.run(
                name=name,
                all_waves=all_waves,
                use_real_rays=use_real_rays,
                include_airy_disk=include_airy_disk,
            )

    @staticmethod
    def open_chromatic_focal_shift(opsys: SeqSystem | str | None = None) -> ChromaticFocalShiftAnalysis:
        """Open a new Chromatic Focal Shift analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.ChromaticFocalShiftAnalysis`
            The newly instantiated analysis object.
        """
        return ChromaticFocalShiftAnalysis(opsys)

    @classmethod
    def run_chromatic_focal_shift(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        ref_wave: Wavelength | ConvertableToRealScalarQuantityTy | None = None,
        pupil_zone: float = 0.0,
    ) -> "ChromaticFocalShiftOutput":
        """Execute a new Chromatic Focal Shift analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        ref_wave : :class:`.Wavelength` | :class:`pint.Quantity` | float | int | str
            The reference wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - a value that converts to a :class:`pint.Quantity` representing a wavelength override, if no
                  units are specified then microns are assumed.

            Default: None, meaning the current primary wavelength value is used.

        pupil_zone : float
            The normalized radius of the pupil zone to consider for the analysis. Must be in the range [0, 1].

            Default: 0.0

        Returns
        -------
        out : :class:`.ChromaticFocalShiftOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_chromatic_focal_shift(opsys) as an:
            return an.run(
                name=name,
                ref_wave=ref_wave,
                pupil_zone=pupil_zone,
            )

    ##### MTF #####

    @staticmethod
    def open_fft_mtf(opsys: SeqSystem | str | None = None) -> FftMtfAnalysis:
        """Open a new FFT-MTF analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.FftMtfAnalysis`
            The newly instantiated analysis object.
        """
        return FftMtfAnalysis(opsys)

    @classmethod
    def run_fft_mtf(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        surf: Surface | str | int = "image",
        field: Field | str | int | Literal["all"] = "all",
        wave: Wavelength | str | int | Literal["all"] = "all",
        mtf_type: Literal["modulation", "real", "imag", "phase", "square"] = "modulation",
        sampling: _TY_MTF_SAMPLING = "128x128",
        show_diff_lim: bool = False,
        use_pol: bool = False,
        max_freq: ConvertableToRealScalarQuantityTy | None = None,
    ) -> "FftMtfOutput":
        """Execute a new FFT-MTF analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the MTF is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: "image", such that the image surface (:attr:`.SeqSystem.image_surface`) is used.

        field : :class:`.Field` | str | int | {"all"}
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: "all", such that all fields in the system are considered.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that all wavelengths in the system are considered.

        mtf_type : {"modulation", "real", "imag", "phase", "square"}
            Type of response.

            Default: "modulation"

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: "128x128"

        show_diff_lim : bool
            Whether to also compute the diffraction-limited MTF data.

            Default: False

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        max_freq : :class:`pint.Quantity` | float | int | str
            The maximum frequency. If not given then this is determined automatically. If a value is given
            then it is automatically converted to the :attr:`.SystemUnits.mtf_units` of the associated
            optical system.

            Default: None, such that this is determined automatically.

        Returns
        -------
        out : :class:`.FftMtfOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_fft_mtf(opsys) as an:
            return an.run(
                name=name,
                surf=surf,
                field=field,
                wave=wave,
                mtf_type=mtf_type,
                sampling=sampling,
                show_diff_lim=show_diff_lim,
                use_pol=use_pol,
                max_freq=max_freq,
            )

    @staticmethod
    def open_fft_tfm(opsys: SeqSystem | str | None = None) -> FftThroughFocusMtfAnalysis:
        """Open a new FFT Through Focus MTF analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.FftThroughFocusMtfAnalysis`
            The newly instantiated analysis object.
        """
        return FftThroughFocusMtfAnalysis(opsys)

    @classmethod
    def run_fft_tfm(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        field: Field | str | int | Literal["all"] = "all",
        wave: Wavelength | str | int | Literal["all"] = "all",
        mtf_type: Literal["modulation", "real", "imag", "phase", "square"] = "modulation",
        sampling: _TY_MTF_SAMPLING = "128x128",
        use_pol: bool = False,
        delta_focus: ConvertableToRealScalarQuantityTy = 0.1,
        freq: ConvertableToRealScalarQuantityTy = 20.0,
        num_of_steps: int | str = 5,
    ) -> "FftThroughFocusMtfOutput":
        """Execute a new FFT Through Focus MTF analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        field : :class:`.Field` | str | int | {"all"}
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: "all", such that all fields in the system are considered.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that all wavelengths in the system are considered.

        mtf_type : {"modulation", "real", "imag", "phase", "square"}
            Type of response.

            Default: "modulation"

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: "128x128"

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        delta_focus: :class:`pint.Quantity` | float | int | str
            For focal systems, delta focus is the ± Z-axis range of the plot in lens units. For afocal
            systems, delta focus is the ± optical power range of the plot in diopters.

            Default: 0.1

        freq : :class:`pint.Quantity` | float | int | str
            The maximum frequency. If not given then this is determined automatically. If a value is given
            then it is automatically converted to the :attr:`.SystemUnits.mtf_units` of the associated
            optical system.

            Default: 20.0

        num_of_steps : int | str
            The number of focal planes at which the data is computed. A smooth curve is drawn through the
            computed points. More steps yield higher accuracy and longer computation times. In the text
            output, the 101 points at each selected field point are sampled from the smooth spline curve
            based on the "# Steps" calculated data points.

            Default: 5

        Returns
        -------
        out : :class:`.FftThroughFocusMtfOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_fft_tfm(opsys) as an:
            return an.run(
                name=name,
                field=field,
                wave=wave,
                mtf_type=mtf_type,
                sampling=sampling,
                use_pol=use_pol,
                delta_focus=delta_focus,
                freq=freq,
                num_of_steps=num_of_steps,
            )

    @staticmethod
    def open_fft_mtf_vs_field(opsys: SeqSystem | str | None = None) -> FftMtfVsFieldAnalysis:
        """Open a new FFT-MTF vs Field analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.FftMtfVsFieldAnalysis`
            The newly instantiated analysis object.
        """
        return FftMtfVsFieldAnalysis(opsys)

    @classmethod
    def run_fft_mtf_vs_field(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        wave: Wavelength | str | int | Literal["all"] = "all",
        sampling: _TY_MTF_SAMPLING = "128x128",
        scan_type: _TY_MTF_SCAN_TYPE | _TY_MTF_SCAN_TYPE_THEODOLITE = "+y",
        use_pol: bool = False,
        remove_vignetting: bool = False,
        field_density: int = 10,
        freq_1: ConvertableToRealScalarQuantityTy = 10.0,
        freq_2: ConvertableToRealScalarQuantityTy = 20.0,
        freq_3: ConvertableToRealScalarQuantityTy = 30.0,
        freq_4: ConvertableToRealScalarQuantityTy = 40.0,
        freq_5: ConvertableToRealScalarQuantityTy = 50.0,
        freq_6: ConvertableToRealScalarQuantityTy = 60.0,
    ) -> "FftMtfVsFieldOutput":
        """Execute a new FFT-MTF vs Field analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that all wavelengths in the system are considered.

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: "128x128"

        scan_type : {"+y", "+x", "-y", "-x"} | {"+Elevation", "+Azimuth", "-Elevation", "-Azimuth"}
            The scan type to use. Can be "+y", "+x", "-y", "-x" for standard systems, or
            "+Elevation", "+Azimuth", "-Elevation", "-Azimuth" for theodolite systems.

            Default: "+y"

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        remove_vignetting : bool
            Whether vignetting is removed in the calculation.

            Default: False

        field_density : int
            The field density, controlling the number of field points sampled.

            Default: 10

        freq_1 : :class:`pint.Quantity` | float | int | str
            The first frequency to analyze. Value is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 10.0

        freq_2 : :class:`pint.Quantity` | float | int | str
            The second frequency to analyze. Value is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 20.0

        freq_3 : :class:`pint.Quantity` | float | int | str
            The third frequency to analyze. Value is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 30.0

        freq_4 : :class:`pint.Quantity` | float | int | str
            The fourth frequency to analyze. Value is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 40.0

        freq_5 : :class:`pint.Quantity` | float | int | str
            The fifth frequency to analyze. Value is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 50.0

        freq_6 : :class:`pint.Quantity` | float | int | str
            The sixth frequency to analyze. Value is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 60.0

        Returns
        -------
        out : :class:`.FftMtfVsFieldOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_fft_mtf_vs_field(opsys) as an:
            return an.run(
                name=name,
                wave=wave,
                sampling=sampling,
                scan_type=scan_type,
                use_pol=use_pol,
                remove_vignetting=remove_vignetting,
                field_density=field_density,
                freq_1=freq_1,
                freq_2=freq_2,
                freq_3=freq_3,
                freq_4=freq_4,
                freq_5=freq_5,
                freq_6=freq_6,
            )

    @staticmethod
    def open_huygens_mtf(opsys: SeqSystem | str | None = None) -> HuygensMtfAnalysis:
        """Open a new Huygens MTF analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.HuygensMtfAnalysis`
            The newly instantiated analysis object.
        """
        return HuygensMtfAnalysis(opsys)

    @classmethod
    def run_huygens_mtf(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        field: Field | str | int | Literal["all"] = "all",
        wave: Wavelength | str | int | Literal["all"] = "all",
        image_sampling: _TY_MTF_SAMPLING = "128x128",
        pupil_sampling: _TY_MTF_SAMPLING = "128x128",
        image_delta: ConvertableToRealScalarQuantityTy = 0,
        use_pol: bool = False,
        max_freq: ConvertableToRealScalarQuantityTy | None = None,
    ) -> "HuygensMtfOutput":
        """Execute a new Huygens MTF analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        field : :class:`.Field` | str | int | {"all"}
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: "all", such that all fields in the system are considered.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that all wavelengths in the system are considered.

        image_sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: "128x128"

        pupil_sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: "128x128"

        image_delta : :class:`pint.Quantity` | float | int | str
            Distance between points in image space.

            If zero, a default spacing is used. If negative, the image delta is set to the
            maximum allowed value and the full sampling grid is used.

            Default: 0

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        max_freq : :class:`pint.Quantity` | float | int | str
            The maximum frequency. If not given then this is determined automatically. If a value is given
            then it is automatically converted to the :attr:`.SystemUnits.mtf_units` of the associated
            optical system.

            Default: None, such that this is determined automatically.

        Returns
        -------
        out : :class:`.HuygensMtfOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_huygens_mtf(opsys) as an:
            return an.run(
                name=name,
                field=field,
                wave=wave,
                image_sampling=image_sampling,
                pupil_sampling=pupil_sampling,
                image_delta=image_delta,
                use_pol=use_pol,
                max_freq=max_freq,
            )

    @staticmethod
    def open_huygens_tfm(opsys: SeqSystem | str | None = None) -> HuygensThroughFocusAnalysis:
        """Open a new Huygens Through Focus MTF analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.HuygensThroughFocusAnalysis`
            The newly instantiated analysis object.
        """
        return HuygensThroughFocusAnalysis(opsys)

    @classmethod
    def run_huygens_tfm(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        field: Field | str | int | Literal["all"] = "all",
        wave: Wavelength | str | int | Literal["all"] = "all",
        image_sampling: _TY_MTF_SAMPLING = "128x128",
        pupil_sampling: _TY_MTF_SAMPLING = "128x128",
        image_delta: ConvertableToRealScalarQuantityTy = 0,
        use_pol: bool = False,
        delta_focus: ConvertableToRealScalarQuantityTy = 0.1,
        freq: ConvertableToRealScalarQuantityTy = 20.0,
        num_of_steps: int | str = 5,
    ) -> "HuygensThroughFocusMtfOutput":
        """Execute a new Huygens Through Focus MTF analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        field : :class:`.Field` | str | int | {"all"}
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: "all", such that all fields in the system are considered.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that all wavelengths in the system are considered.

        image_sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: "128x128"

        pupil_sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: "128x128"

        image_delta : :class:`pint.Quantity` | float | int | str
            Distance between points in image space.

            If zero, a default spacing is used. If negative, the image delta is set to the
            maximum allowed value and the full sampling grid is used.

            Default: 0

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        delta_focus: :class:`pint.Quantity` | float | int | str
            For focal systems, delta focus is the ± Z-axis range of the plot in lens units. For afocal
            systems, delta focus is the ± optical power range of the plot in diopters.

            Default: 0.1

        freq : :class:`pint.Quantity` | float | int | str
            The frequency. If not given then this is determined automatically. If a value is given
            then it is automatically converted to the :attr:`.SystemUnits.mtf_units` of the associated
            optical system.

            Default: 20.0

        num_of_steps : int | str
            The number of focal planes at which the data is computed. A smooth curve is drawn through the
            computed points. More steps yield higher accuracy and longer computation times. In the text
            output, the 101 points at each selected field point are sampled from the smooth spline curve
            based on the "# Steps" calculated data points.

            Default: 5

        Returns
        -------
        out : :class:`.HuygensThroughFocusMtfOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_huygens_tfm(opsys) as an:
            return an.run(
                name=name,
                field=field,
                wave=wave,
                image_sampling=image_sampling,
                pupil_sampling=pupil_sampling,
                image_delta=image_delta,
                use_pol=use_pol,
                delta_focus=delta_focus,
                freq=freq,
                num_of_steps=num_of_steps,
            )

    @staticmethod
    def open_huygens_mtf_vs_field(opsys: SeqSystem | str | None = None) -> HuygensMtfVsFieldAnalysis:
        """Open a new Huygens MTF vs Field analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.HuygensMtfVsFieldAnalysis`
            The newly instantiated analysis object.
        """
        return HuygensMtfVsFieldAnalysis(opsys)

    @classmethod
    def run_huygens_mtf_vs_field(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        wave: Wavelength | str | int | Literal["all"] = "all",
        sampling: _TY_MTF_SAMPLING = "64x64",
        image_delta: ConvertableToRealScalarQuantityTy = 0,
        scan_type: _TY_MTF_SCAN_TYPE | _TY_MTF_SCAN_TYPE_THEODOLITE = "+y",
        use_pol: bool = False,
        remove_vignetting: bool = True,
        field_density: int = 10,
        freq_1: ConvertableToRealScalarQuantityTy = 10.0,
        freq_2: ConvertableToRealScalarQuantityTy = 20.0,
        freq_3: ConvertableToRealScalarQuantityTy = 30.0,
        freq_4: ConvertableToRealScalarQuantityTy = 40.0,
        freq_5: ConvertableToRealScalarQuantityTy = 50.0,
        freq_6: ConvertableToRealScalarQuantityTy = 60.0,
    ) -> "HuygensMtfVsFieldOutput":
        """Execute a new Huygens MTF vs Field analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that all wavelengths in the system are considered.

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: "64x64"

        image_delta : :class:`pint.Quantity` | float | int | str
            Distance between points in image space.

            If zero, a default spacing is used. If negative, the image delta is set to the
            maximum allowed value and the full sampling grid is used.

            Default: 0, such that a default spacing is used.

        scan_type : {"+y", "+x", "-y", "-x"} | {"+Elevation", "+Azimuth", "-Elevation", "-Azimuth"}
            The scan type to use. Can be "+y", "+x", "-y", "-x" for standard systems, or
            "+Elevation", "+Azimuth", "-Elevation", "-Azimuth" for theodolite systems.

            Default: "+y"

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        remove_vignetting : bool
            Whether vignetting is removed in the calculation.

            Default: True

        field_density : int
            The field density, controlling the number of field points sampled.

            Default: 10

        freq_1 : :class:`pint.Quantity` | float | int | str
            The first frequency to analyze. Value is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 10.0

        freq_2 : :class:`pint.Quantity` | float | int | str
            The second frequency to analyze. Value is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 20.0

        freq_3 : :class:`pint.Quantity` | float | int | str
            The third frequency to analyze. Value is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 30.0

        freq_4 : :class:`pint.Quantity` | float | int | str
            The fourth frequency to analyze. Value is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 40.0

        freq_5 : :class:`pint.Quantity` | float | int | str
            The fifth frequency to analyze. Value is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 50.0

        freq_6 : :class:`pint.Quantity` | float | int | str
            The sixth frequency to analyze. Value is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 60.0

        Returns
        -------
        out : :class:`.HuygensMtfVsFieldOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_huygens_mtf_vs_field(opsys) as an:
            return an.run(
                name=name,
                wave=wave,
                sampling=sampling,
                image_delta=image_delta,
                scan_type=scan_type,
                use_pol=use_pol,
                remove_vignetting=remove_vignetting,
                field_density=field_density,
                freq_1=freq_1,
                freq_2=freq_2,
                freq_3=freq_3,
                freq_4=freq_4,
                freq_5=freq_5,
                freq_6=freq_6,
            )

    @staticmethod
    def open_geometric_mtf(opsys: SeqSystem | str | None = None) -> GeometricMtfAnalysis:
        """Open a new Geometric MTF analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.GeometricMtfAnalysis`
            The newly instantiated analysis object.
        """
        return GeometricMtfAnalysis(opsys)

    @classmethod
    def run_geometric_mtf(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        field: Field | str | int | Literal["all"] = "all",
        wave: Wavelength | str | int | Literal["all"] = "all",
        sampling: _TY_MTF_SAMPLING = "128x128",
        multiply_by_diff_lim: bool = True,
        use_pol: bool = False,
        scatter_rays: bool = False,
        max_freq: ConvertableToRealScalarQuantityTy | None = None,
    ) -> "GeometricMtfOutput":
        """Execute a new Geometric MTF analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        field : :class:`.Field` | str | int | {"all"}
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: "all", such that all fields in the system are considered.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that all wavelengths in the system are considered.

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: "128x128"

        multiply_by_diff_lim : bool
            Whether MTF data is scaled by diffraction-limited MTF.

            Default: True

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        scatter_rays : bool
            Whether rays is statistically scattered where appropriate.

            Default: False

        max_freq : :class:`pint.Quantity` | float | int | str
            The maximum frequency. If not given then this is determined automatically. If a value is given
            then it is automatically converted to the :attr:`.SystemUnits.mtf_units` of the associated
            optical system.

            Default: None, such that this is determined automatically.

        Returns
        -------
        out : :class:`.GeometricMtfOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_geometric_mtf(opsys) as an:
            return an.run(
                name=name,
                field=field,
                wave=wave,
                sampling=sampling,
                multiply_by_diff_lim=multiply_by_diff_lim,
                use_pol=use_pol,
                scatter_rays=scatter_rays,
                max_freq=max_freq,
            )

    @staticmethod
    def open_geometric_tfm(opsys: SeqSystem | str | None = None) -> GeometricThroughFocusMtfAnalysis:
        """Open a new Geometric Through Focus MTF analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.GeometricThroughFocusMtfAnalysis`
            The newly instantiated analysis object.
        """
        return GeometricThroughFocusMtfAnalysis(opsys)

    @classmethod
    def run_geometric_tfm(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        field: Field | str | int | Literal["all"] = "all",
        wave: Wavelength | str | int | Literal["all"] = "all",
        sampling: _TY_MTF_SAMPLING = "128x128",
        multiply_by_diff_lim: bool = True,
        use_pol: bool = False,
        scatter_rays: bool = False,
        delta_focus: ConvertableToRealScalarQuantityTy = 0.1,
        freq: ConvertableToRealScalarQuantityTy = 20.0,
        num_of_steps: int | str = 5,
    ) -> "GeometricThroughFocusMtfOutput":
        """Execute a new Geometric Through Focus MTF analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        field : :class:`.Field` | str | int | {"all"}
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: "all", such that all fields in the system are considered.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that all wavelengths in the system are considered.

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: "128x128"

        multiply_by_diff_lim : bool
            Whether MTF data is scaled by diffraction-limited MTF.

            Default: True

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        scatter_rays : bool
            Whether rays is statistically scattered where appropriate.

            Default: False

        delta_focus: :class:`pint.Quantity` | float | int | str
            For focal systems, delta focus is the ± Z-axis range of the plot in lens units. For afocal
            systems, delta focus is the ± optical power range of the plot in diopters.

            Default: 0.1

        freq : :class:`pint.Quantity` | float | int | str
            The frequency. If not given then this is determined automatically. If a value is given
            then it is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 20.0

        num_of_steps : int | str
            The number of focal planes at which the data is computed. A smooth curve is drawn through the
            computed points. More steps yield higher accuracy and longer computation times. In the text
            output, the 101 points at each selected field point are sampled from the smooth spline curve
            based on the "# Steps" calculated data points.

            Default: 5

        Returns
        -------
        out : :class:`.GeometricThroughFocusMtfOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_geometric_tfm(opsys) as an:
            return an.run(
                name=name,
                field=field,
                wave=wave,
                sampling=sampling,
                multiply_by_diff_lim=multiply_by_diff_lim,
                use_pol=use_pol,
                scatter_rays=scatter_rays,
                delta_focus=delta_focus,
                freq=freq,
                num_of_steps=num_of_steps,
            )

    @staticmethod
    def open_geometric_mtf_vs_field(opsys: SeqSystem | str | None = None) -> GeometricMtfVsFieldAnalysis:
        """Open a new Geometric MTF vs Field analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.GeometricMtfVsFieldAnalysis`
            The newly instantiated analysis object.
        """
        return GeometricMtfVsFieldAnalysis(opsys)

    @classmethod
    def run_geometric_mtf_vs_field(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        wave: Wavelength | str | int | Literal["all"] = "all",
        sampling: _TY_MTF_SAMPLING = "64x64",
        multiply_by_diff_lim: bool = True,
        scatter_rays: bool = False,
        scan_type: _TY_MTF_SCAN_TYPE | _TY_MTF_SCAN_TYPE_THEODOLITE = "+y",
        use_pol: bool = False,
        remove_vignetting: bool = True,
        field_density: int = 10,
        freq_1: ConvertableToRealScalarQuantityTy = 10.0,
        freq_2: ConvertableToRealScalarQuantityTy = 20.0,
        freq_3: ConvertableToRealScalarQuantityTy = 30.0,
        freq_4: ConvertableToRealScalarQuantityTy = 40.0,
        freq_5: ConvertableToRealScalarQuantityTy = 50.0,
        freq_6: ConvertableToRealScalarQuantityTy = 60.0,
    ) -> "GeometricMtfVsFieldOutput":
        """Execute a new Geometric MTF vs Field analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that all wavelengths in the system are considered.

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: "64x64"

        multiply_by_diff_lim : bool
            Whether to multiply the MTF by the diffraction limit.

            Default: True

        scatter_rays : bool
            Whether to scatter rays in the calculation.

            Default: False

        scan_type : {"+y", "+x", "-y", "-x"} | {"+Elevation", "+Azimuth", "-Elevation", "-Azimuth"}
            The scan type to use. Can be "+y", "+x", "-y", "-x" for standard systems, or
            "+Elevation", "+Azimuth", "-Elevation", "-Azimuth" for theodolite systems.

            Default: "+y"

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        remove_vignetting : bool
            Whether vignetting is removed in the calculation.

            Default: True

        field_density : int
            The field density, controlling the number of field points sampled.

            Default: 10

        freq_1 : :class:`pint.Quantity` | float | int | str
            The first frequency to analyze. Value is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 10.0

        freq_2 : :class:`pint.Quantity` | float | int | str
            The second frequency to analyze. Value is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 20.0

        freq_3 : :class:`pint.Quantity` | float | int | str
            The third frequency to analyze. Value is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 30.0

        freq_4 : :class:`pint.Quantity` | float | int | str
            The fourth frequency to analyze. Value is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 40.0

        freq_5 : :class:`pint.Quantity` | float | int | str
            The fifth frequency to analyze. Value is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 50.0

        freq_6 : :class:`pint.Quantity` | float | int | str
            The sixth frequency to analyze. Value is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 60.0

        Returns
        -------
        out : :class:`.GeometricMtfVsFieldOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_geometric_mtf_vs_field(opsys) as an:
            return an.run(
                name=name,
                wave=wave,
                sampling=sampling,
                multiply_by_diff_lim=multiply_by_diff_lim,
                scatter_rays=scatter_rays,
                scan_type=scan_type,
                use_pol=use_pol,
                remove_vignetting=remove_vignetting,
                field_density=field_density,
                freq_1=freq_1,
                freq_2=freq_2,
                freq_3=freq_3,
                freq_4=freq_4,
                freq_5=freq_5,
                freq_6=freq_6,
            )

    ##### PSF #####

    @staticmethod
    def open_fft_psf(opsys: SeqSystem | str | None = None) -> FftPsfAnalysis:
        """Open a new FFT-PSF analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.FftPsfAnalysis`
            The newly instantiated analysis object.
        """
        return FftPsfAnalysis(opsys)

    @classmethod
    def run_fft_psf(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        surf: Surface | str | int = "image",
        field: Field | str | int = 1,
        wave: Wavelength | str | int | Literal["all"] = "all",
        psf_type: Literal["intensity", "phase", "real", "imag"] = "intensity",
        sampling: _TY_PSF_SAMPLING = "128x128",
        rotation: Literal[0, 90, 180, 270] = 0,
        image_delta: ConvertableToRealScalarQuantityTy = 0,
        use_pol: bool = False,
        normalize: bool = False,
    ) -> "FftPsfOutput":
        """Execute a new FFT-PSF analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the PSF is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: "image", such that the image surface (:attr:`.SeqSystem.image_surface`) is used.

        field : :class:`.Field` | str | int
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            Default: 1, such that the first field defined in the system is used.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that all wavelengths in the system are considered.

        psf_type : {"intensity", "phase", "real", "imag"}
            Type of data computed.

            Default: "intensity"

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: "128x128"

        image_delta : :class:`pint.Quantity` | float | int | str
            Distance between points in image space.

            If zero, a default spacing is used. If negative, the image delta is set to the
            maximum allowed value and the full sampling grid is used.

            Default: 0

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        normalize : bool
            Whether peak intensity is normalized to unity.

            Default: False

        Returns
        -------
        out : :class:`.FftPsfOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_fft_psf(opsys) as an:
            return an.run(
                name=name,
                surf=surf,
                field=field,
                wave=wave,
                psf_type=psf_type,
                sampling=sampling,
                rotation=rotation,
                image_delta=image_delta,
                use_pol=use_pol,
                normalize=normalize,
            )

    @staticmethod
    def open_fft_psf_line_edge_spread(opsys: SeqSystem | str | None = None) -> FftPsfLineEdgeSpreadAnalysis:
        """Open a new FFT-PSF line edge spread analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.FftPsfLineEdgeSpreadAnalysis`
            The newly instantiated analysis object.
        """
        return FftPsfLineEdgeSpreadAnalysis(opsys)

    @classmethod
    def run_fft_psf_line_edge_spread(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        field: Field | str | int = 1,
        wave: Wavelength | str | int | Literal["all"] = "all",
        spread: Literal["line", "edge"] = "line",
        psf_type: _TY_AX_PSF_TYPE = "x-intensity",
        sampling: _TY_PSF_SAMPLING = "64x64",
        use_pol: bool = False,
        use_coherence: bool = False,
    ) -> "FftPsfLineEdgeSpreadOutput":
        """Execute a new FFT-PSF line edge spread analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        field : :class:`.Field` | str | int
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            Default: 1, such that the first field defined in the system is used.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that all wavelengths in the system are considered.

        spread : {"line", "edge"}
            Whether to compute the line spread function or edge spread function.

            Default: "line"

        psf_type : {"x-intensity", "x-phase", "x-real", "x-imag", "y-intensity", "y-phase", "y-real", "y-imag"}
            Type of data computed.

            Default: "x-intensity"

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: "64x64"

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        use_coherence : bool
            Whether coherent PSF is used in the calculation.

            Default: False

        Returns
        -------
        out : :class:`.FftPsfLineEdgeSpreadOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_fft_psf_line_edge_spread(opsys) as an:
            return an.run(
                name=name,
                field=field,
                wave=wave,
                spread=spread,
                psf_type=psf_type,
                sampling=sampling,
                use_pol=use_pol,
                use_coherence=use_coherence,
            )

    @classmethod
    def run_fft_psf_line_spread(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        field: Field | str | int = 1,
        wave: Wavelength | str | int | Literal["all"] = "all",
        psf_type: _TY_AX_PSF_TYPE = "x-intensity",
        sampling: _TY_PSF_SAMPLING = "64x64",
        use_pol: bool = False,
        use_coherence: bool = False,
    ) -> "FftPsfLineEdgeSpreadOutput":
        """Execute a new FFT-PSF line spread analysis with the specified settings.

        See :meth:`.run_fft_psf_line_edge_spread` for parameter and return value descriptions.
        """
        with cls.open_fft_psf_line_edge_spread(opsys) as an:
            return an.run(
                name=name,
                field=field,
                wave=wave,
                spread="line",
                psf_type=psf_type,
                sampling=sampling,
                use_pol=use_pol,
                use_coherence=use_coherence,
            )

    @classmethod
    def run_fft_psf_edge_spread(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        field: Field | str | int = 1,
        wave: Wavelength | str | int | Literal["all"] = "all",
        psf_type: _TY_AX_PSF_TYPE = "x-intensity",
        sampling: _TY_PSF_SAMPLING = "64x64",
        use_pol: bool = False,
        use_coherence: bool = False,
    ) -> "FftPsfLineEdgeSpreadOutput":
        """Execute a new FFT-PSF edge spread analysis with the specified settings.

        See :meth:`.run_fft_psf_line_edge_spread` for parameter and return value descriptions.
        """
        with cls.open_fft_psf_line_edge_spread(opsys) as an:
            return an.run(
                name=name,
                field=field,
                wave=wave,
                spread="edge",
                psf_type=psf_type,
                sampling=sampling,
                use_pol=use_pol,
                use_coherence=use_coherence,
            )

    @staticmethod
    def open_huygens_psf(opsys: SeqSystem | str | None = None) -> HuygensPsfAnalysis:
        """Open a new Huygens PSF analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.HuygensPsfAnalysis`
            The newly instantiated analysis object.
        """
        return HuygensPsfAnalysis(opsys)

    @classmethod
    def run_huygens_psf(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        field: Field | str | int = 1,
        wave: Wavelength | str | int | Literal["all"] = "all",
        psf_type: Literal["intensity", "phase", "real", "imag"] = "intensity",
        image_sampling: _TY_PSF_SAMPLING = "128x128",
        pupil_sampling: _TY_PSF_SAMPLING = "128x128",
        rotation: Literal[0, 90, 180, 270] = 0,
        image_delta: ConvertableToRealScalarQuantityTy = 0,
        use_pol: bool = False,
        normalize: bool = False,
        use_centroid: bool = False,
    ) -> "HuygensPsfOutput":
        """Execute a new Huygens PSF analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        field : :class:`.Field` | str | int
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            Default: 1, such that the first field defined in the system is used.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that all wavelengths in the system are considered.

        psf_type : {"intensity", "phase", "real", "imag"}
            Type of data computed.

            Default: "intensity"

        image_sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the grid on which diffraction image intensity is computed.

            Default: "128x128"

        pupil_sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: "128x128"

        image_delta : :class:`pint.Quantity` | float | int | str
            Distance between points in image space.

            If zero, a default spacing is used. If negative, the image delta is set to the
            maximum allowed value and the full sampling grid is used.

            Default: 0

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        normalize : bool
            Whether peak intensity is normalized to unity.

            Default: False

        use_centroid : bool
            Whether to center on the geometric image centroid, or the chief ray.

            Default: False

        Returns
        -------
        out : :class:`.HuygensPsfOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_huygens_psf(opsys) as an:
            return an.run(
                name=name,
                field=field,
                wave=wave,
                psf_type=psf_type,
                image_sampling=image_sampling,
                pupil_sampling=pupil_sampling,
                rotation=rotation,
                image_delta=image_delta,
                use_pol=use_pol,
                normalize=normalize,
                use_centroid=use_centroid,
            )

    ##### RMS #####

    @staticmethod
    def open_rms_field(opsys: SeqSystem | str | None = None) -> RmsFieldAnalysis:
        """Open a new RMS vs Field analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.RmsFieldAnalysis`
            The newly instantiated analysis object.
        """
        return RmsFieldAnalysis(opsys)

    @classmethod
    def run_rms_field(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        wave: Wavelength | str | int | Literal["all"] = "all",
        data_type: Literal["wavefront", "spot", "xspot", "yspot", "strehl"] = "wavefront",
        field_density: _TY_FLD_DENS = 75,
        ray_density: _TY_RAY_DENS_GQ | _TY_RAY_DENS_RA = 10,
        refer_to: Literal["chief", "centroid"] = "centroid",
        method: Literal["gauss_quad", "rect_array"] = "gauss_quad",
        orientation: Literal["-x", "+x", "-y", "+y"] = "+y",
        show_diff_lim: bool = False,
        use_pol: bool = False,
        remove_vign: bool = True,
    ) -> "RmsFieldOutput":
        """Execute a new RMS vs Field analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that polychromatic calculations are performed.

        data_type : {"wavefront", "spot", "xspot", "yspot", "strehl"}
            Type of RMS data to compute.

            If "strehl" is specified, and ``wave`` is "all", ``wave`` is automatically set to the
            primary wavelength of the system.

            Default: "wavefront"

        field_density : int
            An integer multiple of 5 in [5, 100], representing the number of points between zero degrees
            and the maximum field angle.

            Default: 75

        ray_density : str | int
            If the ``method`` is Gaussian Quadrature, then the ray density specifies the number of radial rays
            to be traced. Can be any integer value in [1, 20].

            If the ``method`` is Rectangular Array, then the ray density indicates the grid size. Can be any of:
            "32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192",
            "16384x16384".

            Default: 10

        refer_to : {"chief", "centroid"}
            Either chief ray or centroid reference. For monochromatic calculations, the specified wavelength
            is used for reference. For polychromatic calculations, the primary wavelength of the system is
            used for reference. Both reference methods subtract out wavefront piston. The centroid reference
            mode also subtracts out the tilt of the wavefront.

            Default: "centroid"

        method : {"gauss_quad", "rect_array"}
            Either Gaussian Quadrature or Rectangular Array.

            Default: "gauss_quad"

        orientation : {"-x", "+x", "-y", "+y"}
            Field direction. Note the data is only computed to the limits of the defined system fields
            in the selected direction.

            Default: "+x"

        show_diff_lim : bool
            Whether to also compute the diffraction-limited response.

            Default: False

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        remove_vign : bool
            Whether to remove vignetting factors.

            Default: True

        Returns
        -------
        out : :class:`.RmsFieldOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_rms_field(opsys) as an:
            return an.run(
                name=name,
                wave=wave,
                data_type=data_type,
                field_density=field_density,
                ray_density=ray_density,
                refer_to=refer_to,
                method=method,
                orientation=orientation,
                show_diff_lim=show_diff_lim,
                use_pol=use_pol,
                remove_vign=remove_vign,
            )

    @staticmethod
    def open_rms_focus(opsys: SeqSystem | str | None = None) -> RmsFocusAnalysis:
        """Open a new RMS vs Focus analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.RmsFocusAnalysis`
            The newly instantiated analysis object.
        """
        return RmsFocusAnalysis(opsys)

    @classmethod
    def run_rms_focus(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        wave: Wavelength | str | int | Literal["all"] = "all",
        data_type: Literal["wavefront", "spot", "xspot", "yspot", "strehl"] = "wavefront",
        focus_density: _TY_FOCUS_DENS = 15,
        ray_density: _TY_RAY_DENS_GQ | _TY_RAY_DENS_RA = 10,
        refer_to: Literal["chief", "centroid"] = "centroid",
        method: Literal["gauss_quad", "rect_array"] = "gauss_quad",
        min_defocus: ConvertableToRealScalarQuantityTy = -0.01,
        max_defocus: ConvertableToRealScalarQuantityTy = 0.01,
        show_diff_lim: bool = False,
        use_pol: bool = False,
    ) -> "RmsFocusOutput":
        """Execute a new RMS vs Focus analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that polychromatic calculations are performed.

        data_type : {"wavefront", "spot", "xspot", "yspot", "strehl"}
            Type of RMS data to compute.

            If "strehl" is specified, and ``wave`` is "all", ``wave`` is automatically set to the
            primary wavelength of the system.

            Default: "wavefront"

        focus_density : int
            An integer multiple of 5 in [5, 100], representing the number of points between the minimum and
            maximum defocus.

            Default: 15

        ray_density : str | int
            If the ``method`` is Gaussian Quadrature, then the ray density specifies the number of radial rays
            to be traced. Can be any integer value in [1, 20].

            If the ``method`` is Rectangular Array, then the ray density indicates the grid size. Can be any of:
            "32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192",
            "16384x16384".

            Default: 10

        refer_to : {"chief", "centroid"}
            Either chief ray or centroid reference. For monochromatic calculations, the specified wavelength
            is used for reference. For polychromatic calculations, the primary wavelength of the system is
            used for reference. Both reference methods subtract out wavefront piston. The centroid reference
            mode also subtracts out the tilt of the wavefront.

            Default: "centroid"

        method : {"gauss_quad", "rect_array"}
            Either Gaussian Quadrature or Rectangular Array.

            Default: "gauss_quad"

        min_defocus : :class:`pint.Quantity` | float | int | str
            Minimum value by which to defocus.

            Default: -0.01 in :attr:`.OpticalSystem.lens_units`.

        max_defocus : :class:`pint.Quantity` | float | int | str
            Maximum value by which to defocus.

            Default: +0.01 in :attr:`.OpticalSystem.lens_units`.

        show_diff_lim : bool
            Whether to also compute the diffraction-limited response.

            Default: False

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        Returns
        -------
        out : :class:`.RmsFocusOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_rms_focus(opsys) as an:
            return an.run(
                name=name,
                wave=wave,
                data_type=data_type,
                focus_density=focus_density,
                ray_density=ray_density,
                refer_to=refer_to,
                method=method,
                min_defocus=min_defocus,
                max_defocus=max_defocus,
                show_diff_lim=show_diff_lim,
                use_pol=use_pol,
            )

    @staticmethod
    def open_rms_wavelength(opsys: SeqSystem | str | None = None) -> RmsWavelengthAnalysis:
        """Open a new RMS vs Wavelength analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.RmsWavelengthAnalysis`
            The newly instantiated analysis object.
        """
        return RmsWavelengthAnalysis(opsys)

    @classmethod
    def run_rms_wavelength(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        field: Field | str | int | Literal["all"] = "all",
        data_type: Literal["wavefront", "spot", "xspot", "yspot", "strehl"] = "wavefront",
        wave_density: _TY_WAVE_DENS = 75,
        ray_density: _TY_RAY_DENS_GQ | _TY_RAY_DENS_RA = 10,
        refer_to: Literal["chief", "centroid"] = "centroid",
        method: Literal["gauss_quad", "rect_array"] = "gauss_quad",
        show_diff_lim: bool = False,
        use_pol: bool = False,
    ) -> "RmsWavelengthOutput":
        """Execute a new RMS vs Field analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        field : :class:`.Field` | str | int | {"all"}
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: "all", such that all fields in the system are considered.

        data_type : {"wavefront", "spot", "xspot", "yspot", "strehl"}
            Type of RMS data to compute.

            If "strehl" is specified, and ``wave`` is "all", ``wave`` is automatically set to the
            primary wavelength of the system.

            Default: "wavefront"

        wave_density : int
            An integer multiple of 5 in [5, 100], representing the number of points between the minimum and
            maximum defined system wavelengths (see :attr:`.SystemWavelengths.minimum` and
            :attr:`.SystemWavelengths.maximum`).

            Default: 75

        ray_density : str | int
            If the ``method`` is Gaussian Quadrature, then the ray density specifies the number of radial rays
            to be traced. Can be any integer value in [1, 20].

            If the ``method`` is Rectangular Array, then the ray density indicates the grid size. Can be any of:
            "32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192",
            "16384x16384".

            Default: 10

        refer_to : {"chief", "centroid"}
            Either chief ray or centroid reference. For monochromatic calculations, the specified wavelength
            is used for reference. For polychromatic calculations, the primary wavelength of the system is
            used for reference. Both reference methods subtract out wavefront piston. The centroid reference
            mode also subtracts out the tilt of the wavefront.

            Default: "centroid"

        method : {"gauss_quad", "rect_array"}
            Either Gaussian Quadrature or Rectangular Array.

            Default: "gauss_quad"

        show_diff_lim : bool
            Whether to also compute the diffraction-limited response.

            Default: False

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        Returns
        -------
        out : :class:`.RmsWavelengthOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_rms_wavelength(opsys) as an:
            return an.run(
                name=name,
                field=field,
                data_type=data_type,
                wave_density=wave_density,
                ray_density=ray_density,
                refer_to=refer_to,
                method=method,
                show_diff_lim=show_diff_lim,
                use_pol=use_pol,
            )

    @staticmethod
    def open_rms_field_map(opsys: SeqSystem | str | None = None) -> RmsFieldMapAnalysis:
        """Open a new RMS vs Field Map analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.RmsFieldMapAnalysis`
            The newly instantiated analysis object.
        """
        return RmsFieldMapAnalysis(opsys)

    @classmethod
    def run_rms_field_map(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        wave: Wavelength | str | int | Literal["all"] = "all",
        ref_field: Field | str | int = 1,
        surf: Surface | str | int = "image",
        data_type: Literal["wavefront", "spot", "xspot", "yspot", "strehl"] = "wavefront",
        ray_density: _TY_RAY_DENS_GQ | _TY_RAY_DENS_RA = 10,
        x_field_size: ConvertableToRealScalarQuantityTy = "auto",
        y_field_size: ConvertableToRealScalarQuantityTy = "auto",
        x_field_sampling: int = 33,
        y_field_sampling: int = 33,
        refer_to: Literal["chief", "centroid"] = "centroid",
        method: Literal["gauss_quad", "rect_array"] = "gauss_quad",
        show_diff_lim: bool = False,
        use_pol: bool = False,
        remove_vign: bool = True,
    ) -> "RmsFieldMapOutput":
        """Execute a new RMS vs Field Map analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that polychromatic calculations are performed.

        ref_field : :class:`.Field` | str | int
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            Default: 1, meaning the first field is used as the reference.

        surf : :class:`.Surface` | str | int
            Surface at which the RMS metric is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: "image", meaning the image surface is used.

        data_type : {"wavefront", "spot", "xspot", "yspot", "strehl"}
            Type of RMS data to compute.

            If "strehl" is specified, and ``wave`` is "all", ``wave`` is automatically set to the
            primary wavelength of the system.

            Default: "wavefront"

        ray_density : str | int
            If the ``method`` is Gaussian Quadrature, then the ray density specifies the number of radial rays
            to be traced. Can be any integer value in [1, 20].

            If the ``method`` is Rectangular Array, then the ray density indicates the grid size. Can be any of:
            "32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192",
            "16384x16384".

            Default: 10

        x_field_size : :class:`pint.Quantity` | float | int | str
            Half-width of the field in the X direction.

            Default: "auto", meaning this setting is automatically determined.

        y_field_size : :class:`pint.Quantity` | float | int | str
            Half-width of the field in the Y direction.

            Default: "auto", meaning this setting is automatically determined.

        x_field_sampling : int
            Number of field samples in the X direction.

            Default: 33

        y_field_sampling : int
            Number of field samples in the Y direction.

            Default: 33

        refer_to : {"chief", "centroid"}
            Either chief ray or centroid reference. For monochromatic calculations, the specified wavelength
            is used for reference. For polychromatic calculations, the primary wavelength of the system is
            used for reference. Both reference methods subtract out wavefront piston. The centroid reference
            mode also subtracts out the tilt of the wavefront.

            Default: "centroid"

        method : {"gauss_quad", "rect_array"}
            Either Gaussian Quadrature or Rectangular Array.

            Default: "gauss_quad", meaning Gaussian Quadrature is used.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        remove_vign : bool
            Whether to remove vignetting factors.

            Default: True

        Returns
        -------
        out : :class:`.RmsFieldMapOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_rms_field_map(opsys) as an:
            return an.run(
                name=name,
                wave=wave,
                ref_field=ref_field,
                surf=surf,
                data_type=data_type,
                ray_density=ray_density,
                x_field_size=x_field_size if x_field_size != "auto" else None,
                y_field_size=y_field_size if y_field_size != "auto" else None,
                x_field_sampling=x_field_sampling,
                y_field_sampling=y_field_sampling,
                refer_to=refer_to,
                method=method,
                show_diff_lim=show_diff_lim,
                use_pol=use_pol,
                remove_vign=remove_vign,
            )

    ##### Wavefront #####

    @staticmethod
    def open_wavefront_map(opsys: SeqSystem | str | None = None) -> WavefrontMapAnalysis:
        """Open a new Wavefront Map analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.WavefrontMapAnalysis`
            The newly instantiated analysis object.
        """
        return WavefrontMapAnalysis(opsys)

    @classmethod
    def run_wavefront_map(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        surf: Surface | str | int = "image",
        field: Field | str | int = 1,
        wave: Wavelength | str | int = "primary",
        sampling: _TY_WM_SAMPLING = "128x128",
        polarization: _TY_WM_POLARIZATION | None = None,
        ref_to_primary: bool = False,
        use_exit_pupil: bool = True,
        remove_tilt: bool = False,
        subaper_x: float = 0,
        subaper_y: float = 0,
        subaper_r: float = 1,
    ) -> "WavefrontMapOutput":
        """Execute a new Wavefront Map analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the wavefront is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: "image", such that the image surface (:attr:`.SeqSystem.image_surface`) is used.

        field : :class:`.Field` | str | int
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            Default: 1, meaning the first field defined in the system is used.

        wave : :class:`.Wavelength` | str | int
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)

            Default: "primary", such that the primary wavelength is used.

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: "128x128"

        polarization : {"ex", "ey", "ez"} | None
            Type of polarization to consider in the calculations.

            Default: None

        ref_to_primary : bool
            Whether to use the primary wavelength reference sphere.

            Default: False

        use_exit_pupil : bool
            Whether to distort the shape of the pupil to show approximate shape of exit pupil.

            Default: True

        remove_tilt : bool
            Whether to remove linear x and y tilt from the data.

            Default: False

        subaper_x : float
            The x value of a sub-aperture origin.

            Default: 0

        subaper_y : float
            The y value of a sub-aperture origin.

            Default: 0

        subaper_r : float
            The normalized radius value of a sub-aperture origin.

            Default: 1, such that if subaper_x and subaper_y are both zero then no sub-aperture is used.

        Returns
        -------
        out : :class:`.WavefrontMapOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_wavefront_map(opsys) as an:
            return an.run(
                name=name,
                surf=surf,
                field=field,
                wave=wave,
                sampling=sampling,
                polarization=polarization,
                ref_to_primary=ref_to_primary,
                use_exit_pupil=use_exit_pupil,
                remove_tilt=remove_tilt,
                subaper_x=subaper_x,
                subaper_y=subaper_y,
                subaper_r=subaper_r,
            )

    ##### Surface #####

    @staticmethod
    def open_surface_sag(opsys: SeqSystem | str | None = None) -> SurfaceSagAnalysis:
        """Open a new Surface Sag analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.SurfaceSagAnalysis`
            The newly instantiated analysis object.
        """
        return SurfaceSagAnalysis(opsys)

    @classmethod
    def run_surface_sag(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        surf: Surface | str | int = "image",
        sampling: _TY_SF_SAMPLING = "129x129",
        remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"] = "none",
        criterion: Literal["minimum_volume", "minimum_rms", "minimum_rms_with_offset"] = "minimum_volume",
        consider_off_axis_aperture: bool = False,
        reversed: bool = False,
    ) -> "SurfaceSagOutput":
        """Execute a new Surface Sag analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the surface sag is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: "image", such that the image surface (:attr:`.SeqSystem.image_surface`) is used.

        sampling : {"33x33", "65x65", "129x129", "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193", "16385x16385"}
            Size of the ray grid used to sample the pupil.

            Default: "129x129"

        remove_option : {"none", "radius", "bfs", "base_sag", "composite_sag"}
            The remove selection gives the option to remove specific components of the surface sag.

            If "radius" is selected, the base radius of curvature of the surface is subtracted from the
            current sag, and the difference is reported.

            If "bfs" is selected, then the ``criterion`` argument applies.

            If "Base Sag" is selected, the analysis displays:

                - in case STAR data is applied to the surface, the sag difference between the surface with
                STAR effects applied and the original surface. This is useful to visualize small changes in
                sag due to the FEA data.

                - in case the surface is a Composite Base or Add-on, the sum of sag profiles of any composite
                Add-on surfaces up to and including the surface above the one considered. This is useful to
                visualize Composite Add-on profiles that are added to the Composite Base.

            If "Composite Sag" is selected, the analysis displays the sag profile of the surface being considered,
            ignoring any Composite Add-on surfaces added to it.

            Default: "none", which means not to remove any sag values.

        criterion : {"minimum_volume", "minimum_rms", "minimum_rms_with_offset"}
            The criterion selection applies when removing the best-fit sphere from the surface sag.

            When "minimum_volume" is selected, a new option "reversed" is used. It changes the sign on the
            radius of curvature of the best-fit sphere. This results in fitting, for example, a concave best fit
            sphere instead of a convex best fit sphere. These selections indicate where the best fit sphere is
            subtracted from the surface.

            Default: "minimum_volume", which means to remove the sag value where the volume between the surface and
            the removed sag is the smallest. Note that this default only applies when the remove option is set to "bfs",
            otherwise it is ignored.

        consider_off_axis_aperture : bool
            If ``True``, the analysis considers any apertures associated with the surface.

            The origin of the coordinate system for the sag computation lies at the vertex of the off-axis part.

            Valid apertures for this option are: Circular Aperture, Rectangular Aperture, Elliptical Aperture,
            User Aperture, and Floating Aperture.

            Default: False

        reversed : bool
            This is only used when the criterion is "minimum_volume".

            Default: False

        Returns
        -------
        out : :class:`.SurfaceSagOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_surface_sag(opsys) as an:
            return an.run(
                name=name,
                surf=surf,
                sampling=sampling,
                remove_option=remove_option,
                criterion=criterion,
                consider_off_axis_aperture=consider_off_axis_aperture,
                reversed=reversed,
            )

    @staticmethod
    def open_surface_sag_cross(opsys: SeqSystem | str | None = None) -> SurfaceSagCrossAnalysis:
        """Open a new Surface Sag Cross analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.SurfaceSagCrossAnalysis`
            The newly instantiated analysis object.
        """
        return SurfaceSagCrossAnalysis(opsys)

    @classmethod
    def run_surface_sag_cross(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        surf: Surface | str | int = "image",
        sampling: _TY_CROSS_SAMPLING = "129",
        angle: ConvertableToRealScalarQuantityTy = 0.0,
        remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"] = "none",
        criterion: Literal["minimum_volume", "minimum_rms", "minimum_rms_with_offset"] = "minimum_volume",
        consider_off_axis_aperture: bool = False,
        reversed: bool = False,
    ) -> "SurfaceSagCrossOutput":
        """Execute a new Surface Sag Cross analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the surface sag is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: "image", such that the image surface (:attr:`.SeqSystem.image_surface`) is used.

        sampling : {"33", "65", "129", "257", "513", "1025", "2049", "4097", "8193", "16385"}
            Size of the ray grid used to sample the pupil.

            Default: "129"

        angle : :class:`pint.Quantity` | float | int | str
            Choose the orientation angle in degrees relative to the local x axis for the cross section.

            Default: 0.0

        remove_option : {"none", "radius", "bfs", "base_sag", "composite_sag"}
            The remove selection gives the option to remove specific components of the surface sag.

            If "radius" is selected, the base radius of curvature of the surface is subtracted from the
            current sag, and the difference is reported.

            If "bfs" is selected, then the ``criterion`` argument applies.

            If "Base Sag" is selected, the analysis displays:

                - in case STAR data is applied to the surface, the sag difference between the surface with
                STAR effects applied and the original surface. This is useful to visualize small changes in
                sag due to the FEA data.

                - in case the surface is a Composite Base or Add-on, the sum of sag profiles of any composite
                Add-on surfaces up to and including the surface above the one considered. This is useful to
                visualize Composite Add-on profiles that are added to the Composite Base.

            If "Composite Sag" is selected, the analysis displays the sag profile of the surface being considered,
            ignoring any Composite Add-on surfaces added to it.

            Default: "none", which means not to remove any sag values.

        criterion : {"minimum_volume", "minimum_rms", "minimum_rms_with_offset"}
            The criterion selection applies when removing the best-fit sphere from the surface sag.

            When "minimum_volume" is selected, a new option "reversed" is used. It changes the sign on the
            radius of curvature of the best-fit sphere. This results in fitting, for example, a concave best fit
            sphere instead of a convex best fit sphere. These selections indicate where the best fit sphere is
            subtracted from the surface.

            Default: "minimum_volume", which means to remove the sag value where the volume between the surface and
            the removed sag is the smallest. Note that this default only applies when the remove option is set to "bfs",
            otherwise it is ignored.

        consider_off_axis_aperture : bool
            If ``True``, the analysis considers any apertures associated with the surface.

            The origin of the coordinate system for the sag computation lies at the vertex of the off-axis part.

            Valid apertures for this option are: Circular Aperture, Rectangular Aperture, Elliptical Aperture,
            User Aperture, and Floating Aperture.

            Default: False

        reversed : bool
            This is only used when the criterion is "minimum_volume".

            Default: False

        Returns
        -------
        out : :class:`.SurfaceSagCrossOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_surface_sag_cross(opsys) as an:
            return an.run(
                name=name,
                surf=surf,
                sampling=sampling,
                angle=angle,
                remove_option=remove_option,
                criterion=criterion,
                consider_off_axis_aperture=consider_off_axis_aperture,
                reversed=reversed,
            )

    @staticmethod
    def open_surface_slope(opsys: SeqSystem | str | None = None) -> SurfaceSlopeAnalysis:
        """Open a new Surface Slope analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.SurfaceSlopeAnalysis`
            The newly instantiated analysis object.
        """
        return SurfaceSlopeAnalysis(opsys)

    @classmethod
    def run_surface_slope(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        surf: Surface | str | int = "image",
        sampling: _TY_SF_SAMPLING = "129x129",
        data: _TY_DATA = "tangential",
        remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"] = "none",
        criterion: Literal["minimum_volume", "minimum_rms", "minimum_rms_with_offset"] = "minimum_volume",
        consider_off_axis_aperture: bool = False,
        reversed: bool = False,
    ) -> "SurfaceSlopeOutput":
        """Execute a new Surface Slope analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the surface slope is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: "image", such that the image surface (:attr:`.SeqSystem.image_surface`) is used.

        sampling : {"33x33", "65x65", "129x129", "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193", "16385x16385"}
            Size of the ray grid used to sample the pupil.

            Default: "129x129"

        data : {"tangential", "sagittal", "x", "y", "modulus"}
            Choose "tangential", "sagittal", "x", "y", or "modulus". Modulus is defined as the maximum length
            of the slope vector.

            Default: "tangential"

        remove_option : {"none", "radius", "bfs", "base_sag", "composite_sag"}
            The remove selection gives the option to remove specific components of the surface sag.

            If "radius" is selected, the base radius of curvature of the surface is subtracted from the
            current sag, and the difference is reported.

            If "bfs" is selected, then the ``criterion`` argument applies.

            If "Base Sag" is selected, the analysis displays:

                - in case STAR data is applied to the surface, the sag difference between the surface with
                STAR effects applied and the original surface. This is useful to visualize small changes in
                sag due to the FEA data.

                - in case the surface is a Composite Base or Add-on, the sum of sag profiles of any composite
                Add-on surfaces up to and including the surface above the one considered. This is useful to
                visualize Composite Add-on profiles that are added to the Composite Base.

            If "Composite Sag" is selected, the analysis displays the sag profile of the surface being considered,
            ignoring any Composite Add-on surfaces added to it.

            Default: "none", which means not to remove any sag values.

        criterion : {"minimum_volume", "minimum_rms", "minimum_rms_with_offset"}
            The criterion selection applies when removing the best-fit sphere from the surface sag.

            When "minimum_volume" is selected, a new option "reversed" is used. It changes the sign on the
            radius of curvature of the best-fit sphere. This results in fitting, for example, a concave best fit
            sphere instead of a convex best fit sphere. These selections indicate where the best fit sphere is
            subtracted from the surface.

            Default: "minimum_volume", which means to remove the sag value where the volume between the surface and
            the removed sag is the smallest. Note that this default only applies when the remove option is set to "bfs",
            otherwise it is ignored.

        consider_off_axis_aperture : bool
            If ``True``, the analysis considers any apertures associated with the surface.

            The origin of the coordinate system for the sag computation lies at the vertex of the off-axis part.

            Valid apertures for this option are: Circular Aperture, Rectangular Aperture, Elliptical Aperture,
            User Aperture, and Floating Aperture.

            Default: False

        reversed : bool
            This is only used when the criterion is "minimum_volume".

            Default: False

        Returns
        -------
        out : :class:`.SurfaceSlopeOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_surface_slope(opsys) as an:
            return an.run(
                name=name,
                surf=surf,
                sampling=sampling,
                data=data,
                remove_option=remove_option,
                criterion=criterion,
                consider_off_axis_aperture=consider_off_axis_aperture,
                reversed=reversed,
            )

    @staticmethod
    def open_surface_slope_cross(opsys: SeqSystem | str | None = None) -> SurfaceSlopeCrossAnalysis:
        """Open a new Surface Slope Cross analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.SurfaceSlopeCrossAnalysis`
            The newly instantiated analysis object.
        """
        return SurfaceSlopeCrossAnalysis(opsys)

    @classmethod
    def run_surface_slope_cross(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        surf: Surface | str | int = "image",
        sampling: _TY_CROSS_SAMPLING = "129",
        data: _TY_DATA = "tangential",
        angle: ConvertableToRealScalarQuantityTy = 0.0,
        remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"] = "none",
        criterion: Literal["minimum_volume", "minimum_rms", "minimum_rms_with_offset"] = "minimum_volume",
        consider_off_axis_aperture: bool = False,
        reversed: bool = False,
    ) -> "SurfaceSlopeCrossOutput":
        """Execute a new Surface Slope Cross analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the surface sag is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: "image", such that the image surface (:attr:`.SeqSystem.image_surface`) is used.

        sampling : {"33", "65", "129", "257", "513", "1025", "2049", "4097", "8193", "16385"}
            Size of the ray grid used to sample the pupil.

            Default: "129"

        data : {"tangential", "sagittal", "x", "y", "modulus"}
            Choose "tangential", "sagittal", "x", "y", or "modulus". Modulus is defined as the maximum length
            of the slope vector.

            Default: "tangential"

        angle : :class:`pint.Quantity` | float | int | str
            Choose the orientation angle in degrees relative to the local x axis for the cross section.

            Default: 0.0

        remove_option : {"none", "radius", "bfs", "base_sag", "composite_sag"}
            The remove selection gives the option to remove specific components of the surface sag.

            If "radius" is selected, the base radius of curvature of the surface is subtracted from the
            current sag, and the difference is reported.

            If "bfs" is selected, then the ``criterion`` argument applies.

            If "Base Sag" is selected, the analysis displays:

                - in case STAR data is applied to the surface, the sag difference between the surface with
                STAR effects applied and the original surface. This is useful to visualize small changes in
                sag due to the FEA data.

                - in case the surface is a Composite Base or Add-on, the sum of sag profiles of any composite
                Add-on surfaces up to and including the surface above the one considered. This is useful to
                visualize Composite Add-on profiles that are added to the Composite Base.

            If "Composite Sag" is selected, the analysis displays the sag profile of the surface being considered,
            ignoring any Composite Add-on surfaces added to it.

            Default: "none", which means not to remove any sag values.

        criterion : {"minimum_volume", "minimum_rms", "minimum_rms_with_offset"}
            The criterion selection applies when removing the best-fit sphere from the surface sag.

            When "minimum_volume" is selected, a new option "reversed" is used. It changes the sign on the
            radius of curvature of the best-fit sphere. This results in fitting, for example, a concave best fit
            sphere instead of a convex best fit sphere. These selections indicate where the best fit sphere is
            subtracted from the surface.

            Default: "minimum_volume", which means to remove the sag value where the volume between the surface and
            the removed sag is the smallest. Note that this default only applies when the remove option is set to "bfs",
            otherwise it is ignored.

        consider_off_axis_aperture : bool
            If ``True``, the analysis considers any apertures associated with the surface.

            The origin of the coordinate system for the sag computation lies at the vertex of the off-axis part.

            Valid apertures for this option are: Circular Aperture, Rectangular Aperture, Elliptical Aperture,
            User Aperture, and Floating Aperture.

            Default: False

        reversed : bool
            This is only used when the criterion is "minimum_volume".

            Default: False

        Returns
        -------
        out : :class:`.SurfaceSlopeCrossOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_surface_slope_cross(opsys) as an:
            return an.run(
                name=name,
                surf=surf,
                sampling=sampling,
                data=data,
                angle=angle,
                remove_option=remove_option,
                criterion=criterion,
                consider_off_axis_aperture=consider_off_axis_aperture,
                reversed=reversed,
            )

    @staticmethod
    def open_surface_curvature(opsys: SeqSystem | str | None = None) -> SurfaceCurvatureAnalysis:
        """Open a new Surface Curvature analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.SurfaceCurvatureAnalysis`
            The newly instantiated analysis object.
        """
        return SurfaceCurvatureAnalysis(opsys)

    @classmethod
    def run_surface_curvature(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        surf: Surface | str | int = "image",
        sampling: _TY_SF_SAMPLING = "129x129",
        data: _TY_DATA = "tangential",
        remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"] = "none",
        criterion: Literal["minimum_volume", "minimum_rms", "minimum_rms_with_offset"] = "minimum_volume",
        consider_off_axis_aperture: bool = False,
        reversed: bool = False,
    ) -> "SurfaceCurvatureOutput":
        """Execute a new Surface Curvature analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the surface sag is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: "image", such that the image surface (:attr:`.SeqSystem.image_surface`) is used.

        sampling : {"33x33", "65x65", "129x129", "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193", "16385x16385"}
            Size of the ray grid used to sample the pupil.

            Default: "129x129"

        data : {"tangential", "sagittal", "x", "y", "modulus"}
            Choose "tangential", "sagittal", "x", "y", or "modulus". Modulus is defined as the maximum length
            of the curvature vector.

            Default: "tangential"

        remove_option : {"none", "radius", "bfs", "base_sag", "composite_sag"}
            The remove selection gives the option to remove specific components of the surface sag.

            If "radius" is selected, the base radius of curvature of the surface is subtracted from the
            current sag, and the difference is reported.

            If "bfs" is selected, then the ``criterion`` argument applies.

            If "Base Sag" is selected, the analysis displays:

                - in case STAR data is applied to the surface, the sag difference between the surface with
                STAR effects applied and the original surface. This is useful to visualize small changes in
                sag due to the FEA data.

                - in case the surface is a Composite Base or Add-on, the sum of sag profiles of any composite
                Add-on surfaces up to and including the surface above the one considered. This is useful to
                visualize Composite Add-on profiles that are added to the Composite Base.

            If "Composite Sag" is selected, the analysis displays the sag profile of the surface being considered,
            ignoring any Composite Add-on surfaces added to it.

            Default: "none", which means not to remove any sag values.

        criterion : {"minimum_volume", "minimum_rms", "minimum_rms_with_offset"}
            The criterion selection applies when removing the best-fit sphere from the surface sag.

            When "minimum_volume" is selected, a new option "reversed" is used. It changes the sign on the
            radius of curvature of the best-fit sphere. This results in fitting, for example, a concave best fit
            sphere instead of a convex best fit sphere. These selections indicate where the best fit sphere is
            subtracted from the surface.

            Default: "minimum_volume", which means to remove the sag value where the volume between the surface and
            the removed sag is the smallest. Note that this default only applies when the remove option is set to "bfs",
            otherwise it is ignored.

        consider_off_axis_aperture : bool
            If ``True``, the analysis considers any apertures associated with the surface.

            The origin of the coordinate system for the sag computation lies at the vertex of the off-axis part.

            Valid apertures for this option are: Circular Aperture, Rectangular Aperture, Elliptical Aperture,
            User Aperture, and Floating Aperture.

            Default: False

        reversed : bool
            This is only used when the criterion is "minimum_volume".

            Default: False

        Returns
        -------
        out : :class:`.SurfaceCurvatureOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_surface_curvature(opsys) as an:
            return an.run(
                name=name,
                surf=surf,
                sampling=sampling,
                data=data,
                remove_option=remove_option,
                criterion=criterion,
                consider_off_axis_aperture=consider_off_axis_aperture,
                reversed=reversed,
            )

    @staticmethod
    def open_surface_curvature_cross(opsys: SeqSystem | str | None = None) -> SurfaceCurvatureCrossAnalysis:
        """Open a new Surface Curvature Cross analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.SurfaceCurvatureCrossAnalysis`
            The newly instantiated analysis object.
        """
        return SurfaceCurvatureCrossAnalysis(opsys)

    @classmethod
    def run_surface_curvature_cross(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        surf: Surface | str | int = "image",
        sampling: _TY_CROSS_SAMPLING = "129",
        data: _TY_DATA = "tangential",
        angle: ConvertableToRealScalarQuantityTy = 0.0,
        remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"] = "none",
        criterion: Literal["minimum_volume", "minimum_rms", "minimum_rms_with_offset"] = "minimum_volume",
        consider_off_axis_aperture: bool = False,
        reversed: bool = False,
    ) -> "SurfaceCurvatureCrossOutput":
        """Execute a new Surface Curvature Cross analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the surface sag is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: "image", such that the image surface (:attr:`.SeqSystem.image_surface`) is used.

        sampling : {"33", "65", "129", "257", "513", "1025", "2049", "4097", "8193", "16385"}
            Size of the ray grid used to sample the pupil.

            Default: "129"

        data : {"tangential", "sagittal", "x", "y", "modulus"}
            Choose "tangential", "sagittal", "x", "y", or "modulus". Modulus is defined as the maximum length
            of the curvature vector.

            Default: "tangential"

        angle : :class:`pint.Quantity` | float | int | str
            Choose the orientation angle in degrees relative to the local x axis for the cross section.

            Default: 0.0

        remove_option : {"none", "radius", "bfs", "base_sag", "composite_sag"}
            The remove selection gives the option to remove specific components of the surface sag.

            If "radius" is selected, the base radius of curvature of the surface is subtracted from the
            current sag, and the difference is reported.

            If "bfs" is selected, then the ``criterion`` argument applies.

            If "Base Sag" is selected, the analysis displays:

                - in case STAR data is applied to the surface, the sag difference between the surface with
                STAR effects applied and the original surface. This is useful to visualize small changes in
                sag due to the FEA data.

                - in case the surface is a Composite Base or Add-on, the sum of sag profiles of any composite
                Add-on surfaces up to and including the surface above the one considered. This is useful to
                visualize Composite Add-on profiles that are added to the Composite Base.

            If "Composite Sag" is selected, the analysis displays the sag profile of the surface being considered,
            ignoring any Composite Add-on surfaces added to it.

            Default: "none", which means not to remove any sag values.

        criterion : {"minimum_volume", "minimum_rms", "minimum_rms_with_offset"}
            The criterion selection applies when removing the best-fit sphere from the surface sag.

            When "minimum_volume" is selected, a new option "reversed" is used. It changes the sign on the
            radius of curvature of the best-fit sphere. This results in fitting, for example, a concave best fit
            sphere instead of a convex best fit sphere. These selections indicate where the best fit sphere is
            subtracted from the surface.

            Default: "minimum_volume", which means to remove the sag value where the volume between the surface and
            the removed sag is the smallest. Note that this default only applies when the remove option is set to "bfs",
            otherwise it is ignored.

        consider_off_axis_aperture : bool
            If ``True``, the analysis considers any apertures associated with the surface.

            The origin of the coordinate system for the sag computation lies at the vertex of the off-axis part.

            Valid apertures for this option are: Circular Aperture, Rectangular Aperture, Elliptical Aperture,
            User Aperture, and Floating Aperture.

            Default: False

        reversed : bool
            This is only used when the criterion is "minimum_volume".

            Default: False

        Returns
        -------
        out : :class:`.SurfaceCurvatureCrossOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_surface_curvature_cross(opsys) as an:
            return an.run(
                name=name,
                surf=surf,
                sampling=sampling,
                data=data,
                angle=angle,
                remove_option=remove_option,
                criterion=criterion,
                consider_off_axis_aperture=consider_off_axis_aperture,
                reversed=reversed,
            )

    @staticmethod
    def open_surface_phase(opsys: SeqSystem | str | None = None) -> SurfacePhaseAnalysis:
        """Open a new Surface Phase analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.SurfacePhaseAnalysis`
            The newly instantiated analysis object.
        """
        return SurfacePhaseAnalysis(opsys)

    @classmethod
    def run_surface_phase(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        surf: Surface | str | int = "image",
        sampling: _TY_SF_SAMPLING = "129x129",
        remove_piston: bool = False,
        remove_tilt_x: bool = False,
        remove_tilt_y: bool = False,
        remove_power: bool = False,
    ) -> "SurfacePhaseOutput":
        """Execute a new Surface Phase analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the surface sag is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: "image", such that the image surface (:attr:`.SeqSystem.image_surface`) is used.

        sampling : {"33x33", "65x65", "129x129", "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193", "16385x16385"}
            Size of the ray grid used to sample the pupil.

            Default: "129x129"

        remove_piston : bool
            Whether to remove piston from the data.

            Default: False

        remove_tilt_x : bool
            Whether to remove X-tilt from the data.

            Default: False

        remove_tilt_y : bool
            Whether to remove Y-tilt from the data.

            Default: False

        remove_power : bool
            Whether to remove power term from the data.

            Default: False

        Returns
        -------
        out : :class:`.SurfacePhaseOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_surface_phase(opsys) as an:
            return an.run(
                name=name,
                surf=surf,
                sampling=sampling,
                remove_piston=remove_piston,
                remove_tilt_x=remove_tilt_x,
                remove_tilt_y=remove_tilt_y,
                remove_power=remove_power,
            )

    @staticmethod
    def open_surface_phase_cross(opsys: SeqSystem | str | None = None) -> SurfacePhaseCrossAnalysis:
        """Open a new Surface Phase Cross analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.SurfacePhaseCrossAnalysis`
            The newly instantiated analysis object.
        """
        return SurfacePhaseCrossAnalysis(opsys)

    @classmethod
    def run_surface_phase_cross(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        surf: Surface | str | int = "image",
        sampling: _TY_CROSS_SAMPLING = "129",
        angle: ConvertableToRealScalarQuantityTy = 0.0,
        remove_piston: bool = False,
        remove_tilt_x: bool = False,
        remove_tilt_y: bool = False,
        remove_power: bool = False,
    ) -> "SurfacePhaseCrossOutput":
        """Execute a new Surface Phase Cross analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the surface sag is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: "image", such that the image surface (:attr:`.SeqSystem.image_surface`) is used.

        sampling : {"33", "65", "129", "257", "513", "1025", "2049", "4097", "8193", "16385"}
            Size of the ray grid used to sample the pupil.

            Default: "129"

        angle : :class:`pint.Quantity` | float | int | str
            Choose the orientation angle in degrees relative to the local x axis for the cross section.

            Default: 0.0

        remove_piston : bool
            Whether to remove piston from the data.

            Default: False

        remove_tilt_x : bool
            Whether to remove X-tilt from the data.

            Default: False

        remove_tilt_y : bool
            Whether to remove Y-tilt from the data.

            Default: False

        remove_power : bool
            Whether to remove power term from the data.

            Default: False

        Returns
        -------
        out : :class:`.SurfacePhaseCrossOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_surface_phase_cross(opsys) as an:
            return an.run(
                name=name,
                surf=surf,
                sampling=sampling,
                angle=angle,
                remove_piston=remove_piston,
                remove_tilt_x=remove_tilt_x,
                remove_tilt_y=remove_tilt_y,
                remove_power=remove_power,
            )

    @staticmethod
    def open_surface_phase_slope(opsys: SeqSystem | str | None = None) -> SurfacePhaseSlopeAnalysis:
        """Open a new Surface Phase Slope analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.SurfacePhaseSlopeAnalysis`
            The newly instantiated analysis object.
        """
        return SurfacePhaseSlopeAnalysis(opsys)

    @classmethod
    def run_surface_phase_slope(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        surf: Surface | str | int = "image",
        sampling: _TY_SF_SAMPLING = "129x129",
        data: _TY_DATA = "tangential",
        remove_piston: bool = False,
        remove_tilt_x: bool = False,
        remove_tilt_y: bool = False,
        remove_power: bool = False,
    ) -> "SurfacePhaseSlopeOutput":
        """Execute a new Surface Phase Slope analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the surface sag is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: "image", such that the image surface (:attr:`.SeqSystem.image_surface`) is used.

        sampling : {"33x33", "65x65", "129x129", "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193", "16385x16385"}
            Size of the ray grid used to sample the pupil.

            Default: "129x129"

        data : {"tangential", "sagittal", "x", "y", "modulus"}
            The data of the surface slope.

            Default: "tangential"

        remove_piston : bool
            Whether to remove piston from the data.

            Default: False

        remove_tilt_x : bool
            Whether to remove X-tilt from the data.

            Default: False

        remove_tilt_y : bool
            Whether to remove Y-tilt from the data.

            Default: False

        remove_power : bool
            Whether to remove power term from the data.

            Default: False

        Returns
        -------
        out : :class:`.SurfacePhaseSlopeOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_surface_phase_slope(opsys) as an:
            return an.run(
                name=name,
                surf=surf,
                sampling=sampling,
                data=data,
                remove_piston=remove_piston,
                remove_tilt_x=remove_tilt_x,
                remove_tilt_y=remove_tilt_y,
                remove_power=remove_power,
            )

    @staticmethod
    def open_surface_phase_slope_cross(opsys: SeqSystem | str | None = None) -> SurfacePhaseSlopeCrossAnalysis:
        """Open a new Surface Phase Slope Cross analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.SurfacePhaseSlopeCrossAnalysis`
            The newly instantiated analysis object.
        """
        return SurfacePhaseSlopeCrossAnalysis(opsys)

    @classmethod
    def run_surface_phase_slope_cross(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        surf: Surface | str | int = "image",
        sampling: _TY_CROSS_SAMPLING = "129",
        angle: ConvertableToRealScalarQuantityTy = 0.0,
        data: _TY_DATA = "tangential",
        remove_piston: bool = False,
        remove_tilt_x: bool = False,
        remove_tilt_y: bool = False,
        remove_power: bool = False,
    ) -> "SurfacePhaseSlopeCrossOutput":
        """Execute a new Surface Phase Slope Cross analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the surface sag is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: "image", such that the image surface (:attr:`.SeqSystem.image_surface`) is used.

        sampling : {"33", "65", "129", "257", "513", "1025", "2049", "4097", "8193", "16385"}
            Size of the ray grid used to sample the pupil.

            Default: "129"

        angle : :class:`pint.Quantity` | float | int | str
            Choose the orientation angle in degrees relative to the local x axis for the cross section.

            Default: 0.0

        data : {"tangential", "sagittal", "x", "y", "modulus"}
            The data of the surface slope.

            Default: "tangential"

        remove_piston : bool
            Whether to remove piston from the data.

            Default: False

        remove_tilt_x : bool
            Whether to remove X-tilt from the data.

            Default: False

        remove_tilt_y : bool
            Whether to remove Y-tilt from the data.

            Default: False

        remove_power : bool
            Whether to remove power term from the data.

            Default: False

        Returns
        -------
        out : :class:`.SurfacePhaseSlopeCrossOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_surface_phase_slope_cross(opsys) as an:
            return an.run(
                name=name,
                surf=surf,
                sampling=sampling,
                data=data,
                angle=angle,
                remove_piston=remove_piston,
                remove_tilt_x=remove_tilt_x,
                remove_tilt_y=remove_tilt_y,
                remove_power=remove_power,
            )

    @staticmethod
    def open_relative_illumination(opsys: SeqSystem | str | None = None) -> RelativeIlluminationAnalysis:
        """Open a new Relative Illumination analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.RelativeIlluminationAnalysis`
            The newly instantiated analysis object.
        """
        return RelativeIlluminationAnalysis(opsys)

    @classmethod
    def run_relative_illumination(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        wave: Wavelength | str | int = "primary",
        scan_type: _TY_RI_SCAN_TYPE | _TY_RI_SCAN_TYPE_THEODOLITE = "+y",
        ray_density: int = 10,
        field_density: int = 20,
        use_pol: bool = False,
        remove_vignetting: bool = True,
    ) -> "RelativeIlluminationOutput":
        """Execute a new Relative Illumination analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        wave : :class:`.Wavelength` | str | int
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)

            Default: "primary", such that the primary wavelength defined in the system is used.

        scan_type : {"+y", "+x", "-y", "-x"} | {"+Elevation", "+Azimuth", "-Elevation", "-Azimuth"}
            Direction of field scan. For theodolite angle field types, use
            {"+Elevation", "+Azimuth", "-Elevation", "-Azimuth"}.

            Default: "+y", such that the positive Y field direction is scanned.

        ray_density : int
            Number of rays traced per field point. Must be an integer in the range [5, 99].

            Default: 10

        field_density : int
            Number of field points sampled along the scan direction. Must be an integer in the
            range [5, 100].

            Default: 20

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        remove_vignetting : bool
            Whether to remove the vignetting factor from the calculation.

            Default: True

        Returns
        -------
        out : :class:`.RelativeIlluminationOutput`
            An object containing the results from the analysis execution.
        """
        with cls.open_relative_illumination(opsys) as an:
            return an.run(
                name=name,
                wave=wave,
                scan_type=scan_type,
                ray_density=ray_density,
                field_density=field_density,
                use_pol=use_pol,
                remove_vignetting=remove_vignetting,
            )

    @staticmethod
    def open_image_simulation(opsys: SeqSystem | str | None = None) -> ImageSimulationAnalysis:
        """Open a new Image Simulation analysis.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        Returns
        -------
        analysis : :class:`.ImageSimulationAnalysis`
            The newly instantiated analysis object.
        """
        return ImageSimulationAnalysis(opsys)

    @classmethod
    def run_image_simulation(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        cache_image_data: bool = True,
        input_file: str | Path = "GRID_OF_LINES.BMP",
        wavelength: Wavelength | str | int = "rgb",
        field: Field | str | int = 1,
        field_height: ConvertableToRealScalarQuantityTy = "auto",
        flip_source: _TY_IMAGE_SIMULATION_FLIP = "none",
        rotation_source: _TY_IMAGE_SIMULATION_ROTATION = 0,
        oversampling: _TY_IMAGE_SIMULATION_IS_SAMPLING = "none",
        guard_band: _TY_IMAGE_SIMULATION_IS_SAMPLING = "none",
        pupil_sampling: _TY_IMAGE_SIMULATION_SAMPLING = "32x32",
        image_sampling: _TY_IMAGE_SIMULATION_SAMPLING = "32x32",
        aberrations: _TY_IMAGE_SIMULATION_ABERRATIONS = "geometric",
        psf_x_points: int = 3,
        psf_y_points: int = 3,
        use_polarization: bool = False,
        apply_fixed_apertures: bool = True,
        use_relative_illumination: bool = True,
        reference: _TY_IMAGE_SIMULATION_REFERENCE = "chief_ray",
        flip_image: _TY_IMAGE_SIMULATION_FLIP = "none",
        pixel_size: ConvertableToRealScalarQuantityTy = 0.0,
        xpixels: int = 0,
        ypixels: int = 0,
        suppress_frame: bool = False,
        output_file: Path | str = "temp",
    ) -> "ImageSimulationOutput":
        """Execute a new Image Simulation analysis with the specified settings.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        cache_image_data : bool
            Whether to cache the image data in memory. If False, the image data is not cached and is read
            from the output file each time it is accessed.

            If output_file is set to "temp", then this is automatically set to True as the temporary file is
            deleted after the analysis is complete.

        input_file : str | pathlib.Path
            Input image file name or path. A file name is resolved by OpticStudio against its image file locations.

            Default: "GRID_OF_LINES.BMP"

        wavelength : :class:`.Wavelength` | str | int
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - a string representing a wavelength group (for example, "rgb" or "123")

            Default: "rgb"

        field : :class:`.Field` | str | int
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            Default: 1, such that the first field defined in the system is used.

        field_height : :class:`pint.Quantity` | float | int | str
            Field height for the source image, interpreted in the system field units when no units are supplied. Use
            ``"auto"`` to keep the current OpticStudio default for the opened analysis.

            Default: ``"auto"``.

        flip_source : {"none", "top_bottom", "left_right", "top_bottom_left_right"}
            How to flip the source image.

            Default: ``"none"``.

        rotation_source : {0, 90, 180, 270}
            Source image rotation in degrees.

            Default: 0.

        oversampling : {"none", "2x", "4x", "8x", "16x", "32x", "64x"}
            Source image oversampling factor.

            Default: ``"none"``.

        guard_band : {"none", "2x", "4x", "8x", "16x", "32x", "64x"}
            Source image guard-band factor.

            Default: ``"none"``.

        pupil_sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Resolution of ray grid used to sample the pupil.

            Default: ``"32x32"``.

        image_sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Resolution used to sample the image.

            Default: ``"32x32"``.

        aberrations : {"none", "geometric", "diffraction"}
            Aberration model used in the calculation.

            Default: ``"geometric"``.

        psf_x_points : int
            Number of PSF points in the x direction.

            Default: 3.

        psf_y_points : int
            Number of PSF points in the y direction.

            Default: 3.

        use_polarization : bool
            Whether polarization is considered in the calculation.

            Default: False.

        apply_fixed_apertures : bool
            Whether fixed apertures are applied in the calculation.

            Default: True.

        use_relative_illumination : bool
            Whether relative illumination is applied in the calculation.

            Default: True.

        reference : {"chief_ray", "vertex", "primary_chief", "centroid"}
            Reference point for the calculation.

            Default: ``"chief_ray"``.

        flip_image : {"none", "top_bottom", "left_right", "top_bottom_left_right"}
            How to flip the simulated image.

            Default: ``"none"``.

        pixel_size : float
            Image pixel size.

            Default: 0.0, such that this is determined automatically.

        xpixels : int
            Number of pixels in the x direction.

            Default: 0, which defaults to the number of x pixels in the input image file.

        ypixels : int
            Number of pixels in the y direction.

            Default: 0, which defaults to the number of y pixels in the input image file.

        suppress_frame : bool
            Whether to suppress the image frame.

            Default: False.

        output_file : pathlib.Path | str
            Final output image file path.

            Use:

            - ``"default"`` to save the image to the default output file path based on current project file name.
            - ``"temp"`` to save the image to a temporary file, which is deleted when the output object
            is deleted.

            Default: ``"temp"``.

        Returns
        -------
        out : :class:`.ImageSimulationOutput`
            Output object containing the generated image file path and image data.
        """
        with cls.open_image_simulation(opsys) as an:
            return an.run(
                name=name,
                cache_image_data=cache_image_data,
                input_file=input_file,
                wavelength=wavelength,
                field=field,
                field_height=None if field_height == "auto" else field_height,
                flip_source=flip_source,
                rotation_source=rotation_source,
                oversampling=oversampling,
                guard_band=guard_band,
                pupil_sampling=pupil_sampling,
                image_sampling=image_sampling,
                aberrations=aberrations,
                psf_x_points=psf_x_points,
                psf_y_points=psf_y_points,
                use_polarization=use_polarization,
                apply_fixed_apertures=apply_fixed_apertures,
                use_relative_illumination=use_relative_illumination,
                reference=reference,
                flip_image=flip_image,
                pixel_size=pixel_size,
                xpixels=xpixels,
                ypixels=ypixels,
                suppress_frame=suppress_frame,
                output_file=output_file,
            )

    ##### POP #####

    @staticmethod
    def open_physical_optics_propagation(opsys: SeqSystem | str | None = None) -> PhysicalOpticsPropagationAnalysis:
        """Open POP on the specified system, or on the primary system if omitted."""
        return PhysicalOpticsPropagationAnalysis(opsys)

    @classmethod
    def run_physical_optics_propagation(
        cls,
        opsys: SeqSystem | str | None = None,
        name: str | None = None,
        *,
        start_surf: Surface | str | int = 1,
        end_surf: Surface | str | int = "image",
        field: Field | str | int = 1,
        wave: Wavelength | str | int = "primary",
        surface_to_beam: ConvertableToRealScalarQuantityTy = 0,
        use_pol: bool = False,
        separate_xy: bool = False,
        use_disk_storage: bool = False,
        beam_type: _TY_POP_BEAM = "gaussian_waist",
        beam_file: str | Path | None = None,
        beam_parameters: _TY_POP_PARAMETERS | None = None,
        x_sampling: int | str = 256,
        y_sampling: int | str = 256,
        x_width: ConvertableToRealScalarQuantityTy | Literal["auto"] = "auto",
        y_width: ConvertableToRealScalarQuantityTy | Literal["auto"] = "auto",
        total_power: ConvertableToRealScalarQuantityTy | None | EllipsisType = ...,
        peak_irradiance: ConvertableToRealScalarQuantityTy | None = None,
        data_type: _TY_POP_DATA = "irradiance",
        projection: _TY_POP_PROJECTION = "along_beam",
        zoom: Literal[1, 2, 4, 8, 16] = 1,
        zero_phase_level: float = 0.001,
        output_beam_file: str | Path | Literal[True] | None = None,
        save_beam_at_all_surfaces: bool = False,
        ignore_fiber_pol: bool = True,
        fiber_type: _TY_POP_FIBER | None = None,
        fiber_file: str | Path | None = None,
        fiber_parameters: _TY_POP_PARAMETERS | None = None,
        fiber_position: Literal["chief_ray", "surface_vertex"] = "chief_ray",
        fiber_tilt_about_x: ConvertableToRealScalarQuantityTy = 0,
        fiber_tilt_about_y: ConvertableToRealScalarQuantityTy = 0,
        fiber_waist_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_waist_y: ConvertableToRealScalarQuantityTy | None = None,
        fiber_decenter_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_decenter_y: ConvertableToRealScalarQuantityTy | None = None,
        fiber_aperture_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_aperture_y: ConvertableToRealScalarQuantityTy | None = None,
        fiber_order_x: int | None = None,
        fiber_order_y: int | None = None,
        fiber_angle_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_angle_y: ConvertableToRealScalarQuantityTy | None = None,
        fiber_size_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_size_y: ConvertableToRealScalarQuantityTy | None = None,
        fiber_waist_position_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_waist_position_y: ConvertableToRealScalarQuantityTy | None = None,
        waist_x: ConvertableToRealScalarQuantityTy | None = None,
        waist_y: ConvertableToRealScalarQuantityTy | None = None,
        decenter_x: ConvertableToRealScalarQuantityTy | None = None,
        decenter_y: ConvertableToRealScalarQuantityTy | None = None,
        aperture_x: ConvertableToRealScalarQuantityTy | None = None,
        aperture_y: ConvertableToRealScalarQuantityTy | None = None,
        order_x: int | None = None,
        order_y: int | None = None,
        angle_x: ConvertableToRealScalarQuantityTy | None = None,
        angle_y: ConvertableToRealScalarQuantityTy | None = None,
        size_x: ConvertableToRealScalarQuantityTy | None = None,
        size_y: ConvertableToRealScalarQuantityTy | None = None,
        seed: int | None = None,
        scale: float | None = None,
        waist_position_x: ConvertableToRealScalarQuantityTy | None = None,
        waist_position_y: ConvertableToRealScalarQuantityTy | None = None,
    ) -> PhysicalOpticsPropagationOutput:
        """Execute a new Physical Optics Propagation analysis with the specified settings.

        The analysis is closed automatically after extracting its results.
        Explicit defaults provide a 256 by 256 irradiance calculation with a
        Gaussian-waist input beam. Named beam defaults are applied only to
        parameters supported by the selected beam type. File- and plugin-specific
        inputs must be supplied where needed.

        Parameters
        ----------
        opsys : :class:`.SeqSystem` | str
            Optical system to open the analysis on. If a string is given, the :meth:`.ZOS.get_system` method
            is used to look up the system by name.

            Default: None, such that the :attr:`.ZOS.primary_system` is used.

        name : str
            Name to assign to the resulting output object.

            Default: None

        start_surf : :class:`.Surface` | str | int
            Surface at which propagation starts.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.front_surface``)
                - a string representing the surface name (for example, "front")
                - an integer surface number (0-based indexing)
                - the string ``"entrance_pupil"`` to start at the entrance pupil

            Default: 1

        end_surf : :class:`.Surface` | str | int
            Surface just after which propagation terminates.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: "image"

        field : :class:`.Field` | str | int
            Field whose chief ray aligns the initial beam.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            Only one field can be specified; ``"all"`` is not supported.

            Default: 1

        wave : :class:`.Wavelength` | str | int
            Propagation wavelength of the beam.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)

            Only one wavelength can be specified; ``"all"`` is not supported.

            Default: "primary"

        surface_to_beam : :class:`pint.Quantity` | float | int | str
            Distance from the starting surface to the initial beam position.

            Negative distances place the beam to the left of the starting surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: 0

        use_pol : bool
            Whether to propagate X and Y polarization components. An input
            beam file can also determine the polarization state. Unpolarized
            input can produce zero phase even when this option is enabled.

            Default: False

        separate_xy : bool
            Whether to propagate X and Y independently, for example for
            astigmatic beams or cylindrical optics.

            Default: False

        use_disk_storage : bool
            Whether to use disk storage to reduce memory requirements, at
            the cost of slower propagation.

            Default: False

        beam_type : {"gaussian_waist", "gaussian_angle", "gaussian_size_angle", "top_hat", "file", "dll", "multimode", "astigmatic_gaussian"}
            Initial beam distribution. The selected type determines the
            available beam parameters.

            Default: "gaussian_waist"

        beam_file : str | pathlib.Path
            Beam, DLL, or multimode filename for the selected beam type.
            See :meth:`.PhysicalOpticsPropagationAnalysis.get_beam_files`.

            Default: None. Supply a filename for file, DLL, or multimode beams.

        beam_parameters : Mapping[str | int, float]
            Dynamic DLL beam parameters only. Keys are DLL-defined names or
            zero-based indices, and values use the DLL's native units. Built-in
            beam types use the individual named beam arguments instead.

            Default: None. DLL-specific values are not inferred by the wrapper.

        x_sampling : int | str
            Number of X samples, as a power of two from 32 through
            1,073,741,824. Accepts integers or strings such as ``"256"``. If either axis
            exceeds 16,384, execution automatically uses ``RunHighSamplingPOP``.

            Default: 256

        y_sampling : int | str
            Number of Y samples, as a power of two from 32 through
            1,073,741,824. Accepts integers or strings such as ``"256"``. If either axis
            exceeds 16,384, execution automatically uses ``RunHighSamplingPOP``.

            Default: 256

        x_width : :class:`pint.Quantity` | float | int | str | "auto"
            Positive initial X extent of the beam array, not the beam waist.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            A value of ``"auto"`` results in the width being calculated automatically.

            Default: "auto"

        y_width : :class:`pint.Quantity` | float | int | str | "auto"
            Positive initial Y extent of the beam array, not the beam waist.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            A value of ``"auto"`` results in the width being calculated automatically.

            Default: "auto"

        total_power : :class:`pint.Quantity` | float | int | str | None
            Initial beam power in system source units.

            A non-None value requests total-power normalization; None does not request this mode.
            For file beams, ``"auto"`` reads the total power from the selected beam file.

            Quantities are converted to system source units; bare numbers use those units.

            Default: Ellipsis, selecting "auto" for file beams and 1.0 otherwise.

        peak_irradiance : :class:`pint.Quantity` | float | int | str | None
            Initial peak irradiance in source-power units per square lens unit.
            The detector-analysis area-unit setting does not change POP irradiance units.

            A non-None value requests peak-irradiance normalization, which takes precedence
            when ``total_power`` is also non-None.

            Quantities are converted to source-power units per square lens unit;
            bare numbers use those units.

            Default: None

        data_type : {"irradiance", "ex_irradiance", "ey_irradiance", "phase", "ex_phase", "ey_phase", "transfer_magnitude", "transfer_phase"}
            Data to calculate. Phase is in radians relative to the pilot-beam
            reference plane or sphere, not absolute optical path. Transfer
            magnitude and phase describe the final surface only.

            Default: "irradiance"

        projection : {"along_beam", "along_normal", "along_local_z"}
            Viewing direction for the output plane. Saved ZBF beam files
            always use the plane normal to the beam.

            Default: "along_beam"

        zoom : {1, 2, 4, 8, 16}
            Native display magnification. Use 1 for no zoom.

            Default: 1

        zero_phase_level : float
            Relative irradiance threshold below which phase is set to zero
            to suppress meaningless phase values in low-irradiance regions.

            Default: 0.001

        output_beam_file : str | pathlib.Path | True | None
            Output beam filename, not a directory or full path.

            A non-None value enables saving; None disables it. True uses the lens filename
            from :attr:`.OpticalSystem.filepath` with a ``.zbf`` suffix and requires a named lens file.

            OpticStudio writes user-requested files in its POP beamfiles folder. These
            files remain after the run and are not removed by the wrapper.

            Default: None

        save_beam_at_all_surfaces : bool
            Whether to save surface-suffixed beam files at each propagated
            surface. Requires a non-None ``output_beam_file``.

            Default: False

        ignore_fiber_pol : bool
            Whether to treat the receiving mode as unpolarized, even if the
            propagated beam is polarized.

            Default: True

        fiber_type : {"gaussian_waist", "gaussian_angle", "gaussian_size_angle", "top_hat", "file", "dll", "astigmatic_gaussian"} | None
            Receiving mode distribution, which determines the available parameters.

            A non-None value enables fiber coupling and reports system, receiver,
            and combined coupling efficiencies. None disables fiber coupling.

            Default: None

        fiber_file : str | pathlib.Path
            Data or DLL filename defining the receiving mode for the selected
            fiber type. See :meth:`.PhysicalOpticsPropagationAnalysis.get_fiber_files`.

            Default: None. Supply a filename when the receiving mode requires one.

        fiber_parameters : Mapping[str | int, float]
            Receiving mode parameters in the selected type's API-defined
            units. Keys accept normalized names, native names, or zero-based
            indices. Only supplied values are changed, after applying the
            fiber type and file.

            Default: None, leaving the native receiving-mode parameters unchanged.
            Fiber coupling is disabled by default.

        fiber_position : {"chief_ray", "surface_vertex"}
            Reference position of the receiving fiber mode.

            Default: "chief_ray"

        fiber_tilt_about_x : :class:`pint.Quantity` | float | int | str
            Receiving mode tilt about X relative to the beam, in degrees.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0

        fiber_tilt_about_y : :class:`pint.Quantity` | float | int | str
            Receiving mode tilt about Y relative to the beam, in degrees.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0

        fiber_waist_x : :class:`pint.Quantity` | float | int | str
            X waist radius for Gaussian-waist or astigmatic receiving fibers, or X half-width for top-hat receiving fibers.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, leaving this fiber parameter unchanged.

        fiber_waist_y : :class:`pint.Quantity` | float | int | str
            Y waist radius for Gaussian-waist or astigmatic receiving fibers, or Y half-width for top-hat receiving fibers.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, leaving this fiber parameter unchanged.

        fiber_decenter_x : :class:`pint.Quantity` | float | int | str
            Initial receiving fiber decenter along X.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, leaving this fiber parameter unchanged.

        fiber_decenter_y : :class:`pint.Quantity` | float | int | str
            Initial receiving fiber decenter along Y.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, leaving this fiber parameter unchanged.

        fiber_aperture_x : :class:`pint.Quantity` | float | int | str
            Gaussian-waist truncation aperture along X. Zero disables truncation.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, leaving this fiber parameter unchanged.

        fiber_aperture_y : :class:`pint.Quantity` | float | int | str
            Gaussian-waist truncation aperture along Y. Zero disables truncation.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, leaving this fiber parameter unchanged.

        fiber_order_x : int
            Gaussian-waist Hermite mode order along X. The fundamental mode has order zero.

            Default: None, leaving this fiber parameter unchanged.

        fiber_order_y : int
            Gaussian-waist Hermite mode order along Y. The fundamental mode has order zero.

            Default: None, leaving this fiber parameter unchanged.

        fiber_angle_x : :class:`pint.Quantity` | float | int | str
            Far-field divergence half-angle in air along X for Gaussian-angle and Gaussian-size-angle receiving fibers.

            If a value is specified without units, it is assumed to be in degrees.

            Default: None, leaving this fiber parameter unchanged.

        fiber_angle_y : :class:`pint.Quantity` | float | int | str
            Far-field divergence half-angle in air along Y for Gaussian-angle and Gaussian-size-angle receiving fibers.

            If a value is specified without units, it is assumed to be in degrees.

            Default: None, leaving this fiber parameter unchanged.

        fiber_size_x : :class:`pint.Quantity` | float | int | str
            Initial Gaussian-size-angle receiving fiber radius along X, not its waist radius.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, leaving this fiber parameter unchanged.

        fiber_size_y : :class:`pint.Quantity` | float | int | str
            Initial Gaussian-size-angle receiving fiber radius along Y, not its waist radius.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, leaving this fiber parameter unchanged.

        fiber_waist_position_x : :class:`pint.Quantity` | float | int | str
            Astigmatic X-waist position relative to the initial receiving fiber. Negative positions place the waist to the left.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, leaving this fiber parameter unchanged.

        fiber_waist_position_y : :class:`pint.Quantity` | float | int | str
            Astigmatic Y-waist position relative to the initial receiving fiber. Negative positions place the waist to the left.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, leaving this fiber parameter unchanged.

        waist_x : :class:`pint.Quantity` | float | int | str
            X waist radius for Gaussian-waist or astigmatic beams, or X half-width for top-hat beams.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: "5 um", for beam types that support this parameter.
            None selects this beam-type-specific default.

        waist_y : :class:`pint.Quantity` | float | int | str
            Y waist radius for Gaussian-waist or astigmatic beams, or Y half-width for top-hat beams.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: "5 um", for beam types that support this parameter.
            None selects this beam-type-specific default.

        decenter_x : :class:`pint.Quantity` | float | int | str
            Initial beam decenter along X.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: 0, for beam types that support this parameter.
            None selects this beam-type-specific default.

        decenter_y : :class:`pint.Quantity` | float | int | str
            Initial beam decenter along Y.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: 0, for beam types that support this parameter.
            None selects this beam-type-specific default.

        aperture_x : :class:`pint.Quantity` | float | int | str
            Gaussian-waist truncation aperture along X. Zero disables truncation.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: 0, for beam types that support this parameter.
            None selects this beam-type-specific default.

        aperture_y : :class:`pint.Quantity` | float | int | str
            Gaussian-waist truncation aperture along Y. Zero disables truncation.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: 0, for beam types that support this parameter.
            None selects this beam-type-specific default.

        order_x : int
            Gaussian-waist Hermite mode order along X. The fundamental mode has order zero.

            Default: 0, for beam types that support this parameter.
            None selects this beam-type-specific default.

        order_y : int
            Gaussian-waist Hermite mode order along Y. The fundamental mode has order zero.

            Default: 0, for beam types that support this parameter.
            None selects this beam-type-specific default.

        angle_x : :class:`pint.Quantity` | float | int | str
            Far-field divergence half-angle in air along X for Gaussian-angle and Gaussian-size-angle beams.

            If a value is specified without units, it is assumed to be in degrees.

            Default: "1 deg", for beam types that support this parameter.
            None selects this beam-type-specific default.

        angle_y : :class:`pint.Quantity` | float | int | str
            Far-field divergence half-angle in air along Y for Gaussian-angle and Gaussian-size-angle beams.

            If a value is specified without units, it is assumed to be in degrees.

            Default: "1 deg", for beam types that support this parameter.
            None selects this beam-type-specific default.

        size_x : :class:`pint.Quantity` | float | int | str
            Initial Gaussian-size-angle beam radius along X, not its waist radius.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: "10 um", for beam types that support this parameter.
            None selects this beam-type-specific default.

        size_y : :class:`pint.Quantity` | float | int | str
            Initial Gaussian-size-angle beam radius along Y, not its waist radius.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: "10 um", for beam types that support this parameter.
            None selects this beam-type-specific default.

        seed : int
            Integer seed for the multimode beam's random-number generator.

            Default: 1, for beam types that support this parameter.
            None selects this beam-type-specific default.

        scale : float
            Dimensionless multimode transverse scale factor. Zero leaves the beam file's transverse dimensions
            unchanged.

            Default: 1.0, for beam types that support this parameter.
            None selects this beam-type-specific default.

        waist_position_x : :class:`pint.Quantity` | float | int | str
            Astigmatic X-waist position relative to the initial beam. Negative positions place the waist to the left.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: 0, for beam types that support this parameter.
            None selects this beam-type-specific default.

        waist_position_y : :class:`pint.Quantity` | float | int | str
            Astigmatic Y-waist position relative to the initial beam. Negative positions place the waist to the left.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: 0, for beam types that support this parameter.
            None selects this beam-type-specific default.

        Returns
        -------
        out : :class:`.PhysicalOpticsPropagationOutput`
            Owned grid, cached text, and available beam, fiber-coupling, and
            pilot-beam data. Parsed results remain usable after closing the analysis.

        Notes
        -----
        High-sampling output has the precision of the native text export and
        does not have a ``TheResults`` handle. Large grids can require substantial
        memory, execution time, and temporary disk space. Extended sampling
        settings can be exported as JSON, but not as an ordinary CFG file.
        """
        if beam_type not in _POP_BEAM_PARAMETERS:
            raise ValueError(f"Unknown POP beam type: {beam_type!r}")
        if isinstance(total_power, EllipsisType):
            total_power = "auto" if beam_type == "file" else 1.0
        if isinstance(output_beam_file, bool) and not output_beam_file:
            raise TypeError("output_beam_file must be a filename, True, or None.")
        beam_arguments = filter_none_to_dict(
            waist_x=waist_x,
            waist_y=waist_y,
            decenter_x=decenter_x,
            decenter_y=decenter_y,
            aperture_x=aperture_x,
            aperture_y=aperture_y,
            order_x=order_x,
            order_y=order_y,
            angle_x=angle_x,
            angle_y=angle_y,
            size_x=size_x,
            size_y=size_y,
            seed=seed,
            scale=scale,
            waist_position_x=waist_position_x,
            waist_position_y=waist_position_y,
        )
        for parameter in _POP_BEAM_PARAMETERS[beam_type]:
            beam_arguments.setdefault(parameter, _POP_BEAM_PARAMETER_DEFAULTS[parameter])

        with cls.open_physical_optics_propagation(opsys) as an:
            if output_beam_file is True:
                from ...launcher import get_zos

                lens_file = an.opsys.filepath
                if not lens_file.name:
                    raise ValueError(
                        "Automatic POP output beam naming requires a lens filename; "
                        "save the lens or supply an explicit output_beam_file."
                    )

                if get_zos().version >= AZOSVersion("26R1.01"):
                    output_beam_file = lens_file.with_suffix(".zbf2").name
                else:
                    output_beam_file = lens_file.with_suffix(".zbf").name
            return an.run(
                name=name,
                **filter_none_to_dict(
                    start_surf=start_surf,
                    end_surf=end_surf,
                    field=field,
                    wave=wave,
                    surface_to_beam=surface_to_beam,
                    use_pol=use_pol,
                    separate_xy=separate_xy,
                    use_disk_storage=use_disk_storage,
                    beam_type=beam_type,
                    beam_file=beam_file,
                    beam_parameters=beam_parameters,
                    x_sampling=x_sampling,
                    y_sampling=y_sampling,
                    x_width=x_width,
                    y_width=y_width,
                    use_total_power=total_power is not None,
                    total_power=total_power,
                    use_peak_irradiance=peak_irradiance is not None,
                    peak_irradiance=peak_irradiance,
                    data_type=data_type,
                    projection=projection,
                    zoom=zoom,
                    zero_phase_level=zero_phase_level,
                    save_output_beam=output_beam_file is not None,
                    output_beam_file=output_beam_file,
                    save_beam_at_all_surfaces=save_beam_at_all_surfaces,
                    compute_fiber_coupling=fiber_type is not None,
                    ignore_fiber_pol=ignore_fiber_pol,
                    fiber_type=fiber_type,
                    fiber_file=fiber_file,
                    fiber_parameters=fiber_parameters,
                    fiber_position=fiber_position,
                    fiber_tilt_about_x=fiber_tilt_about_x,
                    fiber_tilt_about_y=fiber_tilt_about_y,
                    fiber_waist_x=fiber_waist_x,
                    fiber_waist_y=fiber_waist_y,
                    fiber_decenter_x=fiber_decenter_x,
                    fiber_decenter_y=fiber_decenter_y,
                    fiber_aperture_x=fiber_aperture_x,
                    fiber_aperture_y=fiber_aperture_y,
                    fiber_order_x=fiber_order_x,
                    fiber_order_y=fiber_order_y,
                    fiber_angle_x=fiber_angle_x,
                    fiber_angle_y=fiber_angle_y,
                    fiber_size_x=fiber_size_x,
                    fiber_size_y=fiber_size_y,
                    fiber_waist_position_x=fiber_waist_position_x,
                    fiber_waist_position_y=fiber_waist_position_y,
                ),
                **beam_arguments,
            )


class SeqSystemAnalyses(SystemAnalyses[SeqSystem]):
    """An interface through which to open and run sequential mode analyses on a specific system."""

    def __init__(self, opsys: SeqSystem):
        """Construct an interface instance for a specific optical system."""
        super().__init__(opsys)

    ##### Coating RTA #####

    def open_coating_reflection_vs_angle(self) -> SEQReflectionVsAngleAnalysis:
        """Open a new Coating Reflection vs Angle analysis.

        Returns
        -------
        analysis : :class:`.SEQReflectionVsAngleAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_coating_reflection_vs_angle(self.opsys)

    def run_coating_reflection_vs_angle(
        self,
        name: str | None = None,
        *,
        surf: Surface | str | int = 1,
        wave: Wavelength | str | int = "primary",
        min_angle: ConvertableToRealScalarQuantityTy = 0,
        max_angle: ConvertableToRealScalarQuantityTy = 90,
    ) -> "SEQReflectionVsAngleOutput":
        """Execute a new Coating Reflection vs Angle analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the coating reflection vs angle is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: 1, such that the :attr:`.SeqSystem.front_surface` is used.

        wave : :class:`.Wavelength` | str | int
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)

            Default: "primary", such that the primary wavelength is used.

        min_angle : :class:`pint.Quantity` | float | int | str
            Minimum angle for which to compute reflection vs angle data.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0

        max_angle : :class:`pint.Quantity` | float | int | str
            Maximum angle for which to compute reflection vs angle data.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 90

        Returns
        -------
        out : :class:`.SEQReflectionVsAngleOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_coating_reflection_vs_angle(
            self.opsys,
            name=name,
            surf=surf,
            wave=wave,
            min_angle=min_angle,
            max_angle=max_angle,
        )

    def open_coating_transmission_vs_angle(self) -> SEQTransmissionVsAngleAnalysis:
        """Open a new Coating Transmission vs Angle analysis.

        Returns
        -------
        analysis : :class:`.SEQTransmissionVsAngleAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_coating_transmission_vs_angle(self.opsys)

    def run_coating_transmission_vs_angle(
        self,
        name: str | None = None,
        *,
        surf: Surface | str | int = 1,
        wave: Wavelength | str | int = "primary",
        min_angle: ConvertableToRealScalarQuantityTy = 0,
        max_angle: ConvertableToRealScalarQuantityTy = 90,
    ) -> "SEQTransmissionVsAngleOutput":
        """Execute a new Coating Transmission vs Angle analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the coating transmission vs angle is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: 1, such that the :attr:`.SeqSystem.front_surface` is used.

        wave : :class:`.Wavelength` | str | int
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)

            Default: "primary", such that the primary wavelength is used.

        min_angle : :class:`pint.Quantity` | float | int | str
            Minimum angle for which to compute transmission vs angle data.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0

        max_angle : :class:`pint.Quantity` | float | int | str
            Maximum angle for which to compute transmission vs angle data.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 90

        Returns
        -------
        out : :class:`.SEQTransmissionVsAngleOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_coating_transmission_vs_angle(
            self.opsys,
            name=name,
            surf=surf,
            wave=wave,
            min_angle=min_angle,
            max_angle=max_angle,
        )

    def open_coating_absorption_vs_angle(self) -> SEQAbsorptionVsAngleAnalysis:
        """Open a new Coating Absorption vs Angle analysis.

        Returns
        -------
        analysis : :class:`.SEQAbsorptionVsAngleAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_coating_absorption_vs_angle(self.opsys)

    def run_coating_absorption_vs_angle(
        self,
        name: str | None = None,
        *,
        surf: Surface | str | int = 1,
        wave: Wavelength | str | int = "primary",
        min_angle: ConvertableToRealScalarQuantityTy = 0,
        max_angle: ConvertableToRealScalarQuantityTy = 90,
    ) -> "SEQAbsorptionVsAngleOutput":
        """Execute a new Coating Absorption vs Angle analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the coating absorption vs angle is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: 1, such that the :attr:`.SeqSystem.front_surface` is used.

        wave : :class:`.Wavelength` | str | int
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)

            Default: "primary", such that the primary wavelength is used.

        min_angle : :class:`pint.Quantity` | float | int | str
            Minimum angle for which to compute absorption vs angle data.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0

        max_angle : :class:`pint.Quantity` | float | int | str
            Maximum angle for which to compute absorption vs angle data.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 90

        Returns
        -------
        out : :class:`.SEQAbsorptionVsAngleOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_coating_absorption_vs_angle(
            self.opsys,
            name=name,
            surf=surf,
            wave=wave,
            min_angle=min_angle,
            max_angle=max_angle,
        )

    def open_coating_reflection_vs_wavelength(self) -> SEQReflectionVsWavelengthAnalysis:
        """Open a new Coating Reflection vs Wavelength analysis.

        Returns
        -------
        analysis : :class:`.SEQReflectionVsWavelengthAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_coating_reflection_vs_wavelength(self.opsys)

    def run_coating_reflection_vs_wavelength(
        self,
        name: str | None = None,
        *,
        surf: Surface | str | int = 1,
        min_wave: ConvertableToRealScalarQuantityTy = 0.4,
        max_wave: ConvertableToRealScalarQuantityTy = 0.7,
        angle: ConvertableToRealScalarQuantityTy = 0,
    ) -> "SEQReflectionVsWavelengthOutput":
        """Execute a new Coating Reflection vs Wavelength analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the coating reflection vs wavelength is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: 1, such that the :attr:`.SeqSystem.front_surface` is used.

        min_wave : :class:`pint.Quantity` | float | int | str
            Minimum wavelength for which to compute reflection vs wavelength data.

            If a value is specified without units, it is assumed to be in micrometers.

            Default: 0.4

        max_wave : :class:`pint.Quantity` | float | int | str
            Maximum wavelength for which to compute reflection vs wavelength data.

            If a value is specified without units, it is assumed to be in micrometers.

            Default: 0.7

        angle : :class:`pint.Quantity` | float | int | str
            Angle of incidence at which to evaluate the reflection vs wavelength data.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0

        Returns
        -------
        out : :class:`.SEQReflectionVsWavelengthOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_coating_reflection_vs_wavelength(
            self.opsys,
            name=name,
            surf=surf,
            min_wave=min_wave,
            max_wave=max_wave,
            angle=angle,
        )

    def open_coating_transmission_vs_wavelength(self) -> SEQTransmissionVsWavelengthAnalysis:
        """Open a new Coating Transmission vs Wavelength analysis.

        Returns
        -------
        analysis : :class:`.SEQTransmissionVsWavelengthAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_coating_transmission_vs_wavelength(self.opsys)

    def run_coating_transmission_vs_wavelength(
        self,
        name: str | None = None,
        *,
        surf: Surface | str | int = 1,
        min_wave: ConvertableToRealScalarQuantityTy = 0.4,
        max_wave: ConvertableToRealScalarQuantityTy = 0.7,
        angle: ConvertableToRealScalarQuantityTy = 0,
    ) -> "SEQTransmissionVsWavelengthOutput":
        """Execute a new Coating Transmission vs Wavelength analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the coating transmission vs wavelength is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: 1, such that the :attr:`.SeqSystem.front_surface` is used.

        min_wave : :class:`pint.Quantity` | float | int | str
            Minimum wavelength for which to compute transmission vs wavelength data.

            If a value is specified without units, it is assumed to be in micrometers.

            Default: 0.4

        max_wave : :class:`pint.Quantity` | float | int | str
            Maximum wavelength for which to compute transmission vs wavelength data.

            If a value is specified without units, it is assumed to be in micrometers.

            Default: 0.7

        angle : :class:`pint.Quantity` | float | int | str
            Angle of incidence at which to evaluate the transmission vs wavelength data.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0

        Returns
        -------
        out : :class:`.SEQTransmissionVsWavelengthOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_coating_transmission_vs_wavelength(
            self.opsys,
            name=name,
            surf=surf,
            min_wave=min_wave,
            max_wave=max_wave,
            angle=angle,
        )

    def open_coating_absorption_vs_wavelength(self) -> SEQAbsorptionVsWavelengthAnalysis:
        """Open a new Coating Absorption vs Wavelength analysis.

        Returns
        -------
        analysis : :class:`.SEQAbsorptionVsWavelengthAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_coating_absorption_vs_wavelength(self.opsys)

    def run_coating_absorption_vs_wavelength(
        self,
        name: str | None = None,
        *,
        surf: Surface | str | int = 1,
        min_wave: ConvertableToRealScalarQuantityTy = 0.4,
        max_wave: ConvertableToRealScalarQuantityTy = 0.7,
        angle: ConvertableToRealScalarQuantityTy = 0,
    ) -> "SEQAbsorptionVsWavelengthOutput":
        """Execute a new Coating Absorption vs Wavelength analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the coating absorption vs wavelength is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: 1, such that the :attr:`.SeqSystem.front_surface` is used.

        min_wave : :class:`pint.Quantity` | float | int | str
            Minimum wavelength for which to compute absorption vs wavelength data.

            If a value is specified without units, it is assumed to be in micrometers.

            Default: 0.4

        max_wave : :class:`pint.Quantity` | float | int | str
            Maximum wavelength for which to compute absorption vs wavelength data.

            If a value is specified without units, it is assumed to be in micrometers.

            Default: 0.7

        angle : :class:`pint.Quantity` | float | int | str
            Angle of incidence at which to evaluate the absorption vs wavelength data.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0

        Returns
        -------
        out : :class:`.SEQAbsorptionVsWavelengthOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_coating_absorption_vs_wavelength(
            self.opsys,
            name=name,
            surf=surf,
            min_wave=min_wave,
            max_wave=max_wave,
            angle=angle,
        )

    ##### Single Ray Trace #####

    def open_single_ray_trace(self) -> SingleRayTraceAnalysis:
        """Open a new Single Ray Trace analysis.

        Returns
        -------
        analysis : :class:`.SingleRayTraceAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_single_ray_trace(self.opsys)

    def run_single_ray_trace(
        self,
        name: str | None = None,
        *,
        field: Field | str | int | Literal["arbitrary"] | None = None,
        wave: Wavelength | str | int | None = "primary",
        use_global: bool = False,
        ray_trace_type: _TY_SINGLE_RAY_TRACE_TYPE = "DirectionCosines",
        hx: float | None = 0.0,
        hy: float | None = 0.0,
        px: float | None = 0.0,
        py: float | None = 1.0,
    ) -> "SingleRayTraceOutput":
        """Execute a new Single Ray Trace analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        field : :class:`.Field` | str | int | {"arbitrary"}
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "arbitrary" to specify an arbitrary field point via ``hx`` and ``hy``

            Default: None, such that an arbitrary field point is used.

        wave : :class:`.Wavelength` | str | int
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)

            Default: "primary", such that the primary wavelength is used.

        use_global : bool
            Whether ray coordinates are given in global (vs local) coordinates.

            Default: False

        ray_trace_type : {"DirectionCosines", "TangentAngle", "YmUmYcUc"}
            The type of single ray trace calculation to perform.

            Default: "DirectionCosines"

        hx, hy : float
            The normalized field point coordinates for an arbitrary field point specification. These are only
            considered if ``field`` is set to "arbitrary" or None.

            Default: 0.0, 0.0

        px, py : float
            The normalized pupil point coordinates. These are only considered if ``ray_trace_type`` is
            set to "DirectionCosines" or "TangentAngle".

            Default: 0.0, 1.0

        Returns
        -------
        out : :class:`.SingleRayTraceOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_single_ray_trace(
            self.opsys,
            name=name,
            field=field,
            wave=wave,
            use_global=use_global,
            ray_trace_type=ray_trace_type,
            hx=hx,
            hy=hy,
            px=px,
            py=py,
        )

    ##### Seidel Coefficients #####

    def open_seidel_coefficients(self) -> SeidelCoefficientsAnalysis:
        """Open a new Seidel coefficients analysis.

        Returns
        -------
        analysis : :class:`.SeidelCoefficientsAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_seidel_coefficients(self.opsys)

    def run_seidel_coefficients(
        self,
        name: str | None = None,
        *,
        wave: Wavelength | str | int = "primary",
    ) -> "SeidelCoefficientsOutput":
        """Execute a new Seidel coefficients analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        wave : :class:`.Wavelength` | str | int
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)

            Default: "primary", such that the primary wavelength is used.

        Returns
        -------
        out : :class:`.SeidelCoefficientsOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_seidel_coefficients(self.opsys, name=name, wave=wave)

    ##### Spot #####

    def open_standard_spot(self) -> StandardSpotAnalysis:
        """Open a new Standard Spot analysis.

        Returns
        -------
        analysis : :class:`.StandardSpotAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_standard_spot(self.opsys)

    def run_standard_spot(
        self,
        name: str | None = None,
        *,
        surf: Surface | str | int = "image",
        field: Field | str | int | Literal["all"] = "all",
        wave: Wavelength | str | int | Literal["all"] = "all",
        ray_density: int = 6,
        pattern: _TY_SPOT_PATTERN = "hexapolar",
        refer_to: _TY_SPOT_REFER_TO = "chief",
        use_direction_cosines: bool = False,
        use_pol: bool = False,
        scatter_rays: bool = False,
    ) -> "StandardSpotOutput":
        """Execute a new Standard Spot analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the Spot analysis is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: "image", such that the image surface (:attr:`.SeqSystem.image_surface`) is used.

        field : :class:`.Field` | str | int | {"all"}
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: "all", such that all fields in the system are considered.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that all wavelengths in the system are considered.

        ray_density : int
            Density / sampling of the ray grid.

            Default: 6

        pattern : {"square", "hexapolar", "dithered"}
            The pattern of rays as they appear in a pupil plane.

            Default: "hexapolar"

        refer_to : {"chief", "centroid", "middle", "vertex"}
            The reference point for the calculations.

            Default: "chief"

        use_direction_cosines : bool
            Whether to compute ray direction cosines instead of spatial coordinates.

            Default: False

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        scatter_rays : bool
            Whether rays are statistically scattered where appropriate.

            Default: False

        Returns
        -------
        out : :class:`.StandardSpotOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_standard_spot(
            self.opsys,
            name=name,
            surf=surf,
            field=field,
            wave=wave,
            ray_density=ray_density,
            pattern=pattern,
            refer_to=refer_to,
            use_direction_cosines=use_direction_cosines,
            use_pol=use_pol,
            scatter_rays=scatter_rays,
        )

    ##### Fans #####

    def open_opd_fan(self) -> OpticalPathFanAnalysis:
        """Open a new OPD Fan analysis.

        Returns
        -------
        analysis : :class:`.OpticalPathFanAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_opd_fan(self.opsys)

    def run_opd_fan(
        self,
        name: str | None = None,
        *,
        surf: Surface | str | int = "image",
        field: Field | str | int | Literal["all"] = "all",
        wave: Wavelength | str | int | Literal["all"] = "all",
        num_rays: int = 20,
        vignette_pupil: bool = True,
        check_aper: bool = True,
    ) -> "OpticalPathFanOutput":
        """Execute a new OPD Fan analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the OPD is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: "image", such that the image surface (:attr:`.SeqSystem.image_surface`) is used.

        field : :class:`.Field` | str | int | {"all"}
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: "all", such that all fields in the system are considered.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that all wavelengths in the system are considered.

        num_rays : int
            Number of rays traced per quadrant. This results in a pupil axis resolution of ``2 * num_rays + 1``.

            Default: 20, such that the pupil axis size is 41.

        vignette_pupil : bool
            Whether the pupil data is scaled to the unvignetted pupil.

            Default: True

        check_aper : bool
            Whether to check if rays pass all surface apertures.

            Default: True

        Returns
        -------
        out : :class:`.OpticalPathFanOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_opd_fan(
            self.opsys,
            name=name,
            surf=surf,
            field=field,
            wave=wave,
            num_rays=num_rays,
            vignette_pupil=vignette_pupil,
            check_aper=check_aper,
        )

    def open_pupil_aberration_fan(self) -> PupilAberrationFanAnalysis:
        """Open a new Pupil Aberration Fan analysis.

        Returns
        -------
        analysis : :class:`.PupilAberrationFanAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_pupil_aberration_fan(self.opsys)

    def run_pupil_aberration_fan(
        self,
        name: str | None = None,
        *,
        field: Field | str | int | Literal["all"] = "all",
        wave: Wavelength | str | int | Literal["all"] = "all",
        num_rays: int = 20,
        vignette_pupil: bool = True,
        check_aper: bool = True,
    ) -> "PupilAberrationFanOutput":
        """Execute a new Pupil Aberration Fan analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        field : :class:`.Field` | str | int | {"all"}
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: "all", such that all fields in the system are considered.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that all wavelengths in the system are considered.

        num_rays : int
            Number of rays traced per quadrant. This results in a pupil axis resolution of ``2 * num_rays + 1``.

            Default: 20, such that the pupil axis size is 41.

        vignette_pupil : bool
            Whether the pupil data is scaled to the unvignetted pupil.

            Default: True

        check_aper : bool
            Whether to check if rays pass all surface apertures.

            Default: True

        Returns
        -------
        out : :class:`.PupilAberrationFanOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_pupil_aberration_fan(
            self.opsys,
            name=name,
            field=field,
            wave=wave,
            num_rays=num_rays,
            vignette_pupil=vignette_pupil,
            check_aper=check_aper,
        )

    def open_full_field_aberration(self) -> FullFieldAberrationAnalysis:
        """Open a new Full Field Aberration analysis.

        Returns
        -------
        analysis : :class:`.FullFieldAberrationAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_full_field_aberration(self.opsys)

    def run_full_field_aberration(
        self,
        name: str | None = None,
        *,
        field: Field | str | int = 1,
        wave: Wavelength | str | int = "primary",
        field_shape: _TY_FFA_FIELD_SHAPE = "elliptical",
        x_field_width: ConvertableToRealScalarQuantityTy = "auto",
        y_field_width: ConvertableToRealScalarQuantityTy = "auto",
        x_field_sampling: int = 11,
        y_field_sampling: int = 11,
        pupil_sampling: _TY_FFA_PUPIL_SAMPLING = "32x32",
        display: _TY_FFA_DISPLAY = "absolute",
        decomposition: _TY_FFA_DECOMPOSITION = "zernike_terms",
        maximum_term: int = 37,
        aberration_type: _TY_FFA_ABERRATION_TYPE = "defocus",
        aberration_number: int = 0,
    ) -> "FullFieldAberrationOutput":
        """Execute a new Full Field Aberration analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        field : :class:`.Field` | str | int
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            Default: 1

        wave : :class:`.Wavelength` | str | int
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)

            Default: "primary", such that the primary wavelength is used.

        field_shape : {"rectangular", "elliptical"}
            The shape of the sampled field region.

            Default: "elliptical"

        x_field_width : :class:`pint.Quantity` | float | int | str
            The width of the sampled field region in the x direction.

            Default: "auto"

        y_field_width : :class:`pint.Quantity` | float | int | str
            The width of the sampled field region in the y direction.

            Default: "auto"

        x_field_sampling : int
            The number of samples in the x direction for the sampled field region.

            Default: 11

        y_field_sampling : int
            The number of samples in the y direction for the sampled field region.

            Default: 11

        pupil_sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Resolution of the ray grid used to sample the pupil.

            Default: "32x32"

        display : {"absolute", "relative", "average"}
            Aberration display normalization type.

            Default: "absolute"

        decomposition : {"zernike_terms"}
            Aberration decomposition basis.

            Default: "zernike_terms"

        maximum_term : int | None
            The maximum Zernike term to include in the decomposition.

            Default: 37

        aberration_type : {"defocus", "primary_astigmatism", "primary_coma", "specified_term"}
            The type of aberration to analyze.

            Default: "defocus"

        aberration_number : int | None
            The specific aberration number to analyze when aberration_type is "specified_term".

            Default: 0

        Returns
        -------
        out : :class:`.FullFieldAberrationOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_full_field_aberration(
            self.opsys,
            name=name,
            field=field,
            wave=wave,
            field_shape=field_shape,
            x_field_width=x_field_width,
            y_field_width=y_field_width,
            x_field_sampling=x_field_sampling,
            y_field_sampling=y_field_sampling,
            pupil_sampling=pupil_sampling,
            display=display,
            decomposition=decomposition,
            maximum_term=maximum_term,
            aberration_type=aberration_type,
            aberration_number=aberration_number,
        )

    def open_ray_fan(self) -> RayFanAnalysis:
        """Open a new Ray Aberration Fan analysis.

        Returns
        -------
        analysis : :class:`.RayFanAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_ray_fan(self.opsys)

    def run_ray_fan(
        self,
        name: str | None = None,
        *,
        surf: Surface | str | int = "image",
        field: Field | str | int | Literal["all"] = "all",
        wave: Wavelength | str | int | Literal["all"] = "all",
        num_rays: int = 20,
        vignette_pupil: bool = True,
        check_aper: bool = True,
        tangential: Literal["x", "y"] = "y",
        sagittal: Literal["x", "y"] = "x",
    ) -> "RayFanOutput":
        """Execute a new Ray Aberration Fan analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the Ray Aberration Fan is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: "image", such that the image surface (:attr:`.SeqSystem.image_surface`) is used.

        field : :class:`.Field` | str | int | {"all"}
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: "all", such that all fields in the system are considered.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that all wavelengths in the system are considered.

        num_rays : int
            Number of rays traced per quadrant. This results in a pupil axis resolution of ``2 * num_rays + 1``.

            Default: 20, such that the pupil axis size is 41.

        vignette_pupil : bool
            Whether the pupil data is scaled to the unvignetted pupil.

            Default: True

        check_aper : bool
            Whether to check if rays pass all surface apertures.

            Default: True

        tangential : {"x", "y"}
            Tangential fan aberration component.

            Default: "y"

        sagittal : {"x", "y"}
            Sagittal fan aberration component.

            Default: "x"

        Returns
        -------
        out : :class:`.RayFanOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_ray_fan(
            self.opsys,
            name=name,
            surf=surf,
            field=field,
            wave=wave,
            num_rays=num_rays,
            vignette_pupil=vignette_pupil,
            check_aper=check_aper,
            tangential=tangential,
            sagittal=sagittal,
        )

    ##### Aberration #####

    def open_field_curvature_and_distortion(self) -> FieldCurvatureAndDistortionAnalysis:
        """Open a new Field Curvature and Distortion analysis.

        Returns
        -------
        analysis : :class:`.FieldCurvatureAndDistortionAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_field_curvature_and_distortion(self.opsys)

    def run_field_curvature_and_distortion(
        self,
        name: str | None = None,
        *,
        wave: Wavelength | str | int | Literal["all"] = "all",
        orientation: Literal["-x", "+x", "-y", "+y"] = "+y",
        distortion_type: _TY_DISTORTION_TYPE = "ftan-theta",
        use_relative_distortion: bool = True,
        ignore_vignetting: bool = True,
        reference_field: Field | str | int | None = None,
        field_aspect_ratio: RealValueOrQuantityTy = 1.0,
    ) -> "FieldCurvatureAndDistortionOutput":
        """Execute a new field curvature and distortion analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that all wavelengths in the system are considered.

        orientation : {"-x", "+x", "-y", "+y"}
            Direction of field to analyze. "-x" and "+x" correspond to the horizontal direction, while
            "-y" and "+y" correspond to the vertical direction.

            Default: "+y"

        distortion_type : {"ftan-theta", "ftheta", "calibrated-ftan-theta", "calibrated-ftheta", "smia-tv"}
            Type of distortion to analyze.

            Default: "ftan-theta"

        use_relative_distortion : bool
            Whether to report distortion as a percentage of the field height. If False, distortion is
            reported in the same units as the field curvature.

            Default: True

        ignore_vignetting : bool
            Whether to ignore vignetted rays in the analysis.

            Default: True

        reference_field : :class:`.Field` | str | int | None
            The reference field to use for SMIA-TV distortion analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            This setting is only used for the "smia-tv" distortion type, and is ignored for other distortion types.

            Default: None

        field_aspect_ratio : float
            The aspect ratio of the field of view, defined as the ratio of the field height to the field width.

            This setting is only used for the "smia-tv" distortion type, and is ignored for other distortion types.

            Default: 1.0

        Returns
        -------
        out : :class:`.FieldCurvatureAndDistortionOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_field_curvature_and_distortion(
            self.opsys,
            name=name,
            wave=wave,
            orientation=orientation,
            distortion_type=distortion_type,
            use_relative_distortion=use_relative_distortion,
            ignore_vignetting=ignore_vignetting,
            reference_field=reference_field,
            field_aspect_ratio=field_aspect_ratio,
        )

    def open_longitudinal_aberration(self) -> LongitudinalAberrationAnalysis:
        """Open a new Longitudinal Aberration analysis.

        Returns
        -------
        analysis : :class:`.LongitudinalAberrationAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_longitudinal_aberration(self.opsys)

    def run_longitudinal_aberration(self, name: str | None = None) -> "LongitudinalAberrationOutput":
        """Execute a new Longitudinal Aberration analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        Returns
        -------
        out : :class:`.LongitudinalAberrationOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_longitudinal_aberration(self.opsys, name=name)

    def open_lateral_color(self) -> LateralColorAnalysis:
        """Open a new Lateral Color analysis.

        Returns
        -------
        analysis : :class:`.LateralColorAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_lateral_color(self.opsys)

    def run_lateral_color(
        self,
        name: str | None = None,
        *,
        all_waves: bool = False,
        use_real_rays: bool = True,
        include_airy_disk: bool = True,
    ) -> "LateralColorOutput":
        """Execute a new Lateral Color analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        all_waves : bool
            Whether to compute lateral color for all wavelengths.

            If False, then the difference between the shortest and longest wavelength rays is used.

            Default: False

        use_real_rays : bool
            Whether to use real or paraxial rays.

            Default: True

        include_airy_disk : bool
            Whether to include the Airy disk radius in the results data.

            Default: True

        Returns
        -------
        out : :class:`.LateralColorOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_lateral_color(
            self.opsys,
            name=name,
            all_waves=all_waves,
            use_real_rays=use_real_rays,
            include_airy_disk=include_airy_disk,
        )

    def open_chromatic_focal_shift(self) -> ChromaticFocalShiftAnalysis:
        """Open a new Chromatic Focal Shift analysis.

        Returns
        -------
        analysis : :class:`.ChromaticFocalShiftAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_chromatic_focal_shift(self.opsys)

    def run_chromatic_focal_shift(
        self,
        name: str | None = None,
        *,
        ref_wave: Wavelength | ConvertableToRealScalarQuantityTy | None = None,
        pupil_zone: float = 0.0,
    ) -> "ChromaticFocalShiftOutput":
        """Execute a new Chromatic Focal Shift analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        ref_wave : :class:`.Wavelength` | :class:`pint.Quantity` | float | int | str
            The reference wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - a value that converts to a :class:`pint.Quantity` representing a wavelength override, if no
                  units are specified then microns are assumed.

            Default: None, meaning the current primary wavelength value is used.

        pupil_zone : float
            The normalized radius of the pupil zone to consider for the analysis. Must be in the range [0, 1].

            Default: 0.0

        Returns
        -------
        out : :class:`.ChromaticFocalShiftOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_chromatic_focal_shift(
            self.opsys,
            name=name,
            ref_wave=ref_wave,
            pupil_zone=pupil_zone,
        )

    ##### MTF #####

    def open_fft_mtf(self) -> FftMtfAnalysis:
        """Open a new FFT-MTF analysis.

        Returns
        -------
        analysis : :class:`.FftMtfAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_fft_mtf(self.opsys)

    def run_fft_mtf(
        self,
        name: str | None = None,
        *,
        surf: Surface | str | int = "image",
        field: Field | str | int | Literal["all"] = "all",
        wave: Wavelength | str | int | Literal["all"] = "all",
        mtf_type: Literal["modulation", "real", "imag", "phase", "square"] = "modulation",
        sampling: _TY_MTF_SAMPLING = "128x128",
        show_diff_lim: bool = False,
        use_pol: bool = False,
        max_freq: ConvertableToRealScalarQuantityTy | None = None,
    ) -> "FftMtfOutput":
        """Execute a new FFT-MTF analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the MTF is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: "image", such that the image surface (:attr:`.SeqSystem.image_surface`) is used.

        field : :class:`.Field` | str | int | {"all"}
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: "all", such that all fields in the system are considered.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that all wavelengths in the system are considered.

        mtf_type : {"modulation", "real", "imag", "phase", "square"}
            Type of response.

            Default: "modulation"

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: "128x128"

        show_diff_lim : bool
            Whether to also compute the diffraction-limited MTF data.

            Default: False

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        max_freq : :class:`pint.Quantity` | float | int | str
            The maximum frequency. If not given then this is determined automatically. If a value is given
            then it is automatically converted to the :attr:`.SystemUnits.mtf_units` of the associated
            optical system.

            Default: None, such that this is determined automatically.

        Returns
        -------
        out : :class:`.FftMtfOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_fft_mtf(
            self.opsys,
            name=name,
            surf=surf,
            field=field,
            wave=wave,
            mtf_type=mtf_type,
            sampling=sampling,
            show_diff_lim=show_diff_lim,
            use_pol=use_pol,
            max_freq=max_freq,
        )

    def open_fft_tfm(self) -> FftThroughFocusMtfAnalysis:
        """Open a new FFT Through Focus MTF analysis.

        Returns
        -------
        analysis : :class:`.FftThroughFocusMtfAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_fft_tfm(self.opsys)

    def run_fft_tfm(
        self,
        name: str | None = None,
        *,
        field: Field | str | int | Literal["all"] = "all",
        wave: Wavelength | str | int | Literal["all"] = "all",
        mtf_type: Literal["modulation", "real", "imag", "phase", "square"] = "modulation",
        sampling: _TY_MTF_SAMPLING = "128x128",
        use_pol: bool = True,
        delta_focus: ConvertableToRealScalarQuantityTy = 0.1,
        freq: ConvertableToRealScalarQuantityTy = 20.0,
        num_of_steps: int | str = 5,
    ) -> "FftThroughFocusMtfOutput":
        """Execute a new FFT Through Focus MTF analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        field : :class:`.Field` | str | int | {"all"}
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: "all", such that all fields in the system are considered.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that all wavelengths in the system are considered.

        mtf_type : {"modulation", "real", "imag", "phase", "square"}
            Type of response.

            Default: "modulation"

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: "128x128"

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        delta_focus: :class:`pint.Quantity` | float | int | str
            For focal systems, delta focus is the ± Z-axis range of the plot in lens units. For afocal
            systems, delta focus is the ± optical power range of the plot in diopters.

            Default: 0.1

        freq : :class:`pint.Quantity` | float | int | str
            The maximum frequency. If not given then this is determined automatically. If a value is given
            then it is automatically converted to the :attr:`.SystemUnits.mtf_units` of the associated
            optical system.

            Default: 20.0

        num_of_steps : int | str
            The number of focal planes at which the data is computed. A smooth curve is drawn through the
            computed points. More steps yield higher accuracy and longer computation times. In the text
            output, the 101 points at each selected field point are sampled from the smooth spline curve
            based on the "# Steps" calculated data points.

            Default: 5

        Returns
        -------
        out : :class:`.FftThroughFocusMtfOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_fft_tfm(
            self.opsys,
            name=name,
            field=field,
            wave=wave,
            mtf_type=mtf_type,
            sampling=sampling,
            use_pol=use_pol,
            delta_focus=delta_focus,
            freq=freq,
            num_of_steps=num_of_steps,
        )

    def open_fft_mtf_vs_field(self) -> FftMtfVsFieldAnalysis:
        """Open a new FFT MTF vs Field analysis.

        Returns
        -------
        analysis : :class:`.FftMtfVsFieldAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_fft_mtf_vs_field(self.opsys)

    def run_fft_mtf_vs_field(
        self,
        name: str | None = None,
        *,
        wave: Wavelength | str | int | Literal["all"] = "all",
        sampling: _TY_MTF_SAMPLING = "128x128",
        scan_type: _TY_MTF_SCAN_TYPE | _TY_MTF_SCAN_TYPE_THEODOLITE = "+y",
        use_pol: bool = False,
        remove_vignetting: bool = False,
        field_density: int = 10,
        freq_1: ConvertableToRealScalarQuantityTy = 10.0,
        freq_2: ConvertableToRealScalarQuantityTy = 20.0,
        freq_3: ConvertableToRealScalarQuantityTy = 30.0,
        freq_4: ConvertableToRealScalarQuantityTy = 40.0,
        freq_5: ConvertableToRealScalarQuantityTy = 50.0,
        freq_6: ConvertableToRealScalarQuantityTy = 60.0,
    ) -> "FftMtfVsFieldOutput":
        """Execute a new FFT-MTF vs Field analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that all wavelengths in the system are considered.

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: "128x128"

        scan_type : {"+y", "+x", "-y", "-x"} | {"+Elevation", "+Azimuth", "-Elevation", "-Azimuth"}
            The scan type to use. Can be "+y", "+x", "-y", "-x" for standard systems, or
            "+Elevation", "+Azimuth", "-Elevation", "-Azimuth" for theodolite systems.

            Default: "+y"

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        remove_vignetting : bool
            Whether vignetting is removed in the calculation.

            Default: False

        field_density : int
            The field density, controlling the number of field points sampled.

            Default: 10

        freq_1 : :class:`pint.Quantity` | float | int | str
            The first frequency to analyze. Value is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 10.0

        freq_2 : :class:`pint.Quantity` | float | int | str
            The second frequency to analyze. Value is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 20.0

        freq_3 : :class:`pint.Quantity` | float | int | str
            The third frequency to analyze. Value is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 30.0

        freq_4 : :class:`pint.Quantity` | float | int | str
            The fourth frequency to analyze. Value is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 40.0

        freq_5 : :class:`pint.Quantity` | float | int | str
            The fifth frequency to analyze. Value is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 50.0

        freq_6 : :class:`pint.Quantity` | float | int | str
            The sixth frequency to analyze. Value is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 60.0

        Returns
        -------
        out : :class:`.FftMtfVsFieldOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_fft_mtf_vs_field(
            self.opsys,
            name=name,
            wave=wave,
            sampling=sampling,
            scan_type=scan_type,
            use_pol=use_pol,
            remove_vignetting=remove_vignetting,
            field_density=field_density,
            freq_1=freq_1,
            freq_2=freq_2,
            freq_3=freq_3,
            freq_4=freq_4,
            freq_5=freq_5,
            freq_6=freq_6,
        )

    def open_huygens_mtf(self) -> HuygensMtfAnalysis:
        """Open a new Huygens MTF analysis.

        Returns
        -------
        analysis : :class:`.HuygensMtfAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_huygens_mtf(self.opsys)

    def run_huygens_mtf(
        self,
        name: str | None = None,
        *,
        field: Field | str | int | Literal["all"] = "all",
        wave: Wavelength | str | int | Literal["all"] = "all",
        image_sampling: _TY_MTF_SAMPLING = "128x128",
        pupil_sampling: _TY_MTF_SAMPLING = "128x128",
        image_delta: ConvertableToRealScalarQuantityTy = 0,
        use_pol: bool = False,
        max_freq: ConvertableToRealScalarQuantityTy | None = None,
    ) -> "HuygensMtfOutput":
        """Execute a new Huygens MTF analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        field : :class:`.Field` | str | int | {"all"}
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: "all", such that all fields in the system are considered.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that all wavelengths in the system are considered.

        image_sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: "128x128"

        pupil_sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: "128x128"

        image_delta : :class:`pint.Quantity` | float | int | str
            Distance between points in image space.

            If zero, a default spacing is used. If negative, the image delta is set to the
            maximum allowed value and the full sampling grid is used.

            Default: 0

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        max_freq : :class:`pint.Quantity` | float | int | str
            The maximum frequency. If not given then this is determined automatically. If a value is given
            then it is automatically converted to the :attr:`.SystemUnits.mtf_units` of the associated
            optical system.

            Default: None, such that this is determined automatically.

        Returns
        -------
        out : :class:`.HuygensMtfOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_huygens_mtf(
            self.opsys,
            name=name,
            field=field,
            wave=wave,
            image_sampling=image_sampling,
            pupil_sampling=pupil_sampling,
            image_delta=image_delta,
            use_pol=use_pol,
            max_freq=max_freq,
        )

    def open_huygens_tfm(self) -> HuygensThroughFocusAnalysis:
        """Open a new Huygens Through Focus MTF analysis.

        Returns
        -------
        analysis : :class:`.HuygensThroughFocusAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_huygens_tfm(self.opsys)

    def run_huygens_tfm(
        self,
        name: str | None = None,
        *,
        field: Field | str | int | Literal["all"] = "all",
        wave: Wavelength | str | int | Literal["all"] = "all",
        image_sampling: _TY_MTF_SAMPLING = "128x128",
        pupil_sampling: _TY_MTF_SAMPLING = "128x128",
        image_delta: ConvertableToRealScalarQuantityTy = 0,
        use_pol: bool = False,
        delta_focus: ConvertableToRealScalarQuantityTy = 0.1,
        freq: ConvertableToRealScalarQuantityTy = 20.0,
        num_of_steps: int | str = 5,
    ) -> "HuygensThroughFocusMtfOutput":
        """Execute a new Huygens Through Focus MTF analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        field : :class:`.Field` | str | int | {"all"}
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: "all", such that all fields in the system are considered.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that all wavelengths in the system are considered.

        image_sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: "128x128"

        pupil_sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: "128x128"

        image_delta : :class:`pint.Quantity` | float | int | str
            Distance between points in image space.

            If zero, a default spacing is used. If negative, the image delta is set to the
            maximum allowed value and the full sampling grid is used.

            Default: 0

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        delta_focus: :class:`pint.Quantity` | float | int | str
            For focal systems, delta focus is the ± Z-axis range of the plot in lens units. For afocal
            systems, delta focus is the ± optical power range of the plot in diopters.

            Default: 0.1

        freq : :class:`pint.Quantity` | float | int | str
            The frequency. If not given then this is determined automatically. If a value is given
            then it is automatically converted to the :attr:`.SystemUnits.mtf_units` of the associated
            optical system.

            Default: 20.0

        num_of_steps : int | str
            The number of focal planes at which the data is computed. A smooth curve is drawn through the
            computed points. More steps yield higher accuracy and longer computation times. In the text
            output, the 101 points at each selected field point are sampled from the smooth spline curve
            based on the "# Steps" calculated data points.

            Default: 5

        Returns
        -------
        out : :class:`.HuygensThroughFocusMtfOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_huygens_tfm(
            self.opsys,
            name=name,
            field=field,
            wave=wave,
            image_sampling=image_sampling,
            pupil_sampling=pupil_sampling,
            image_delta=image_delta,
            use_pol=use_pol,
            delta_focus=delta_focus,
            freq=freq,
            num_of_steps=num_of_steps,
        )

    def open_huygens_mtf_vs_field(self) -> HuygensMtfVsFieldAnalysis:
        """Open a new Huygens MTF vs Field analysis.

        Returns
        -------
        analysis : :class:`.HuygensMtfVsFieldAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_huygens_mtf_vs_field(self.opsys)

    def run_huygens_mtf_vs_field(
        self,
        name: str | None = None,
        *,
        wave: Wavelength | str | int | Literal["all"] = "all",
        sampling: _TY_MTF_SAMPLING = "64x64",
        image_delta: ConvertableToRealScalarQuantityTy = 0,
        scan_type: _TY_MTF_SCAN_TYPE | _TY_MTF_SCAN_TYPE_THEODOLITE = "+y",
        use_pol: bool = False,
        remove_vignetting: bool = True,
        field_density: int = 10,
        freq_1: ConvertableToRealScalarQuantityTy = 10.0,
        freq_2: ConvertableToRealScalarQuantityTy = 20.0,
        freq_3: ConvertableToRealScalarQuantityTy = 30.0,
        freq_4: ConvertableToRealScalarQuantityTy = 40.0,
        freq_5: ConvertableToRealScalarQuantityTy = 50.0,
        freq_6: ConvertableToRealScalarQuantityTy = 60.0,
    ) -> "HuygensMtfVsFieldOutput":
        """Execute a new Huygens MTF vs Field analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that all wavelengths in the system are considered.

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: "64x64"

        image_delta : :class:`pint.Quantity` | float | int | str
            Distance between points in image space.

            If zero, a default spacing is used. If negative, the image delta is set to the
            maximum allowed value and the full sampling grid is used.

            Default: 0, such that a default spacing is used.

        scan_type : {"+y", "+x", "-y", "-x"} | {"+Elevation", "+Azimuth", "-Elevation", "-Azimuth"}
            The scan type to use. Can be "+y", "+x", "-y", "-x" for standard systems, or
            "+Elevation", "+Azimuth", "-Elevation", "-Azimuth" for theodolite systems.

            Default: "+y"

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        remove_vignetting : bool
            Whether vignetting is removed in the calculation.

            Default: True

        field_density : int
            The field density, controlling the number of field points sampled.

            Default: 10

        freq_1 : :class:`pint.Quantity` | float | int | str
            The first frequency to analyze. Value is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 10.0

        freq_2 : :class:`pint.Quantity` | float | int | str
            The second frequency to analyze. Value is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 20.0

        freq_3 : :class:`pint.Quantity` | float | int | str
            The third frequency to analyze. Value is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 30.0

        freq_4 : :class:`pint.Quantity` | float | int | str
            The fourth frequency to analyze. Value is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 40.0

        freq_5 : :class:`pint.Quantity` | float | int | str
            The fifth frequency to analyze. Value is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 50.0

        freq_6 : :class:`pint.Quantity` | float | int | str
            The sixth frequency to analyze. Value is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 60.0

        Returns
        -------
        out : :class:`.HuygensMtfVsFieldOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_huygens_mtf_vs_field(
            self.opsys,
            name=name,
            wave=wave,
            sampling=sampling,
            image_delta=image_delta,
            scan_type=scan_type,
            use_pol=use_pol,
            remove_vignetting=remove_vignetting,
            field_density=field_density,
            freq_1=freq_1,
            freq_2=freq_2,
            freq_3=freq_3,
            freq_4=freq_4,
            freq_5=freq_5,
            freq_6=freq_6,
        )

    def open_geometric_mtf(self) -> GeometricMtfAnalysis:
        """Open a new Geometric MTF analysis.

        Returns
        -------
        analysis : :class:`.GeometricMtfAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_geometric_mtf(self.opsys)

    def run_geometric_mtf(
        self,
        name: str | None = None,
        *,
        field: Field | str | int | Literal["all"] = "all",
        wave: Wavelength | str | int | Literal["all"] = "all",
        sampling: _TY_MTF_SAMPLING = "128x128",
        multiply_by_diff_lim: bool = True,
        use_pol: bool = False,
        scatter_rays: bool = False,
        max_freq: ConvertableToRealScalarQuantityTy | None = None,
    ) -> "GeometricMtfOutput":
        """Execute a new Geometric MTF analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        field : :class:`.Field` | str | int | {"all"}
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: "all", such that all fields in the system are considered.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that all wavelengths in the system are considered.

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: "128x128"

        multiply_by_diff_lim : bool
            Whether MTF data is scaled by diffraction-limited MTF.

            Default: True

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        scatter_rays : bool
            Whether rays is statistically scattered where appropriate.

            Default: False

        max_freq : :class:`pint.Quantity` | float | int | str
            The maximum frequency. If not given then this is determined automatically. If a value is given
            then it is automatically converted to the :attr:`.SystemUnits.mtf_units` of the associated
            optical system.

            Default: None, such that this is determined automatically.

        Returns
        -------
        out : :class:`.GeometricMtfOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_geometric_mtf(
            self.opsys,
            name=name,
            field=field,
            wave=wave,
            sampling=sampling,
            multiply_by_diff_lim=multiply_by_diff_lim,
            use_pol=use_pol,
            scatter_rays=scatter_rays,
            max_freq=max_freq,
        )

    def open_geometric_tfm(self) -> GeometricThroughFocusMtfAnalysis:
        """Open a new Geometric Through Focus MTF analysis.

        Returns
        -------
        analysis : :class:`.GeometricThroughFocusMtfAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_geometric_tfm(self.opsys)

    def run_geometric_tfm(
        self,
        name: str | None = None,
        *,
        field: Field | str | int | Literal["all"] = "all",
        wave: Wavelength | str | int | Literal["all"] = "all",
        sampling: _TY_MTF_SAMPLING = "128x128",
        multiply_by_diff_lim: bool = True,
        use_pol: bool = False,
        scatter_rays: bool = False,
        delta_focus: ConvertableToRealScalarQuantityTy = 0.1,
        freq: ConvertableToRealScalarQuantityTy = 20.0,
        num_of_steps: int | str = 5,
    ) -> "GeometricThroughFocusMtfOutput":
        """Execute a new Geometric Through Focus MTF analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        field : :class:`.Field` | str | int | {"all"}
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: "all", such that all fields in the system are considered.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that all wavelengths in the system are considered.

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: "128x128"

        multiply_by_diff_lim : bool
            Whether MTF data is scaled by diffraction-limited MTF.

            Default: True

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        scatter_rays : bool
            Whether rays is statistically scattered where appropriate.

            Default: False

        delta_focus: :class:`pint.Quantity` | float | int | str
            For focal systems, delta focus is the ± Z-axis range of the plot in lens units. For afocal
            systems, delta focus is the ± optical power range of the plot in diopters.

            Default: 0.1

        freq : :class:`pint.Quantity` | float | int | str
            The frequency. If not given then this is determined automatically. If a value is given
            then it is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 20.0

        num_of_steps : int | str
            The number of focal planes at which the data is computed. A smooth curve is drawn through the
            computed points. More steps yield higher accuracy and longer computation times. In the text
            output, the 101 points at each selected field point are sampled from the smooth spline curve
            based on the "# Steps" calculated data points.

            Default: 5

        Returns
        -------
        out : :class:`.GeometricThroughFocusMtfOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_geometric_tfm(
            self.opsys,
            name=name,
            field=field,
            wave=wave,
            sampling=sampling,
            multiply_by_diff_lim=multiply_by_diff_lim,
            use_pol=use_pol,
            scatter_rays=scatter_rays,
            delta_focus=delta_focus,
            freq=freq,
            num_of_steps=num_of_steps,
        )

    def open_geometric_mtf_vs_field(self) -> GeometricMtfVsFieldAnalysis:
        """Open a new Geometric MTF vs Field analysis.

        Returns
        -------
        analysis : :class:`.GeometricMtfVsFieldAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_geometric_mtf_vs_field(self.opsys)

    def run_geometric_mtf_vs_field(
        self,
        name: str | None = None,
        *,
        wave: Wavelength | str | int | Literal["all"] = "all",
        sampling: _TY_MTF_SAMPLING = "64x64",
        multiply_by_diff_lim: bool = True,
        scatter_rays: bool = False,
        scan_type: _TY_MTF_SCAN_TYPE | _TY_MTF_SCAN_TYPE_THEODOLITE = "+y",
        use_pol: bool = False,
        remove_vignetting: bool = True,
        field_density: int = 10,
        freq_1: ConvertableToRealScalarQuantityTy = 10.0,
        freq_2: ConvertableToRealScalarQuantityTy = 20.0,
        freq_3: ConvertableToRealScalarQuantityTy = 30.0,
        freq_4: ConvertableToRealScalarQuantityTy = 40.0,
        freq_5: ConvertableToRealScalarQuantityTy = 50.0,
        freq_6: ConvertableToRealScalarQuantityTy = 60.0,
    ) -> "GeometricMtfVsFieldOutput":
        """Execute a new Geometric MTF vs Field analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that all wavelengths in the system are considered.

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: "64x64"

        multiply_by_diff_lim : bool
            Whether to multiply the MTF by the diffraction limit.

            Default: True

        scatter_rays : bool
            Whether to scatter rays in the calculation.

            Default: False

        scan_type : {"+y", "+x", "-y", "-x"} | {"+Elevation", "+Azimuth", "-Elevation", "-Azimuth"}
            The scan type to use. Can be "+y", "+x", "-y", "-x" for standard systems, or
            "+Elevation", "+Azimuth", "-Elevation", "-Azimuth" for theodolite systems.

            Default: "+y"

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        remove_vignetting : bool
            Whether vignetting is removed in the calculation.

            Default: True

        field_density : int
            The field density, controlling the number of field points sampled.

            Default: 10

        freq_1 : :class:`pint.Quantity` | float | int | str
            The first frequency to analyze. Value is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 10.0

        freq_2 : :class:`pint.Quantity` | float | int | str
            The second frequency to analyze. Value is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 20.0

        freq_3 : :class:`pint.Quantity` | float | int | str
            The third frequency to analyze. Value is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 30.0

        freq_4 : :class:`pint.Quantity` | float | int | str
            The fourth frequency to analyze. Value is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 40.0

        freq_5 : :class:`pint.Quantity` | float | int | str
            The fifth frequency to analyze. Value is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 50.0

        freq_6 : :class:`pint.Quantity` | float | int | str
            The sixth frequency to analyze. Value is automatically converted to the
            :attr:`.SystemUnits.mtf_units` of the associated optical system.

            Default: 60.0

        Returns
        -------
        out : :class:`.GeometricMtfVsFieldOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_geometric_mtf_vs_field(
            self.opsys,
            name=name,
            wave=wave,
            sampling=sampling,
            multiply_by_diff_lim=multiply_by_diff_lim,
            scatter_rays=scatter_rays,
            scan_type=scan_type,
            use_pol=use_pol,
            remove_vignetting=remove_vignetting,
            field_density=field_density,
            freq_1=freq_1,
            freq_2=freq_2,
            freq_3=freq_3,
            freq_4=freq_4,
            freq_5=freq_5,
            freq_6=freq_6,
        )

    ##### PSF #####

    def open_fft_psf(self) -> FftPsfAnalysis:
        """Open a new FFT-PSF analysis.

        Returns
        -------
        analysis : :class:`.FftPsfAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_fft_psf(self.opsys)

    def run_fft_psf(
        self,
        name: str | None = None,
        *,
        surf: Surface | str | int = "image",
        field: Field | str | int = 1,
        wave: Wavelength | str | int | Literal["all"] = "all",
        psf_type: Literal["intensity", "phase", "real", "imag"] = "intensity",
        sampling: _TY_PSF_SAMPLING = "128x128",
        rotation: Literal[0, 90, 180, 270] = 0,
        image_delta: ConvertableToRealScalarQuantityTy = 0,
        use_pol: bool = False,
        normalize: bool = False,
    ) -> "FftPsfOutput":
        """Execute a new FFT-PSF analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the PSF is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: "image", such that the image surface (:attr:`.SeqSystem.image_surface`) is used.

        field : :class:`.Field` | str | int
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            Default: 1, such that the first field defined in the system is used.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that all wavelengths in the system are considered.

        psf_type : {"intensity", "phase", "real", "imag"}
            Type of data computed.

            Default: "intensity"

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: "128x128"

        image_delta : :class:`pint.Quantity` | float | int | str
            Distance between points in image space.

            If zero, a default spacing is used. If negative, the image delta is set to the
            maximum allowed value and the full sampling grid is used.

            Default: 0

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        normalize : bool
            Whether peak intensity is normalized to unity.

            Default: False

        Returns
        -------
        out : :class:`.FftPsfOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_fft_psf(
            self.opsys,
            name=name,
            surf=surf,
            field=field,
            wave=wave,
            psf_type=psf_type,
            sampling=sampling,
            rotation=rotation,
            image_delta=image_delta,
            use_pol=use_pol,
            normalize=normalize,
        )

    def open_fft_psf_line_edge_spread(self) -> FftPsfLineEdgeSpreadAnalysis:
        """Open a new FFT-PSF line edge spread analysis.

        Returns
        -------
        analysis : :class:`.FftPsfLineEdgeSpreadAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_fft_psf_line_edge_spread(self.opsys)

    def run_fft_psf_line_edge_spread(
        self,
        name: str | None = None,
        *,
        field: Field | str | int = 1,
        wave: Wavelength | str | int | Literal["all"] = "all",
        spread: Literal["line", "edge"] = "line",
        psf_type: _TY_AX_PSF_TYPE = "x-intensity",
        sampling: _TY_PSF_SAMPLING = "64x64",
        use_pol: bool = False,
        use_coherence: bool = False,
    ) -> "FftPsfLineEdgeSpreadOutput":
        """Execute a new FFT-PSF line edge spread analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        field : :class:`.Field` | str | int
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            Default: 1, such that the first field defined in the system is used.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that all wavelengths in the system are considered.

        spread : {"line", "edge"}
            Whether to compute the line spread function or edge spread function.

            Default: "line"

        psf_type : {"x-intensity", "x-phase", "x-real", "x-imag", "y-intensity", "y-phase", "y-real", "y-imag"}
            Type of data computed.

            Default: "x-intensity"

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: "64x64"

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        use_coherence : bool
            Whether coherent PSF is used in the calculation.

            Default: False

        Returns
        -------
        out : :class:`.FftPsfLineEdgeSpreadOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_fft_psf_line_edge_spread(
            self.opsys,
            name=name,
            field=field,
            wave=wave,
            spread=spread,
            psf_type=psf_type,
            sampling=sampling,
            use_pol=use_pol,
            use_coherence=use_coherence,
        )

    def run_fft_psf_line_spread(
        self,
        name: str | None = None,
        *,
        field: Field | str | int = 1,
        wave: Wavelength | str | int | Literal["all"] = "all",
        psf_type: _TY_AX_PSF_TYPE = "x-intensity",
        sampling: _TY_PSF_SAMPLING = "64x64",
        use_pol: bool = False,
        use_coherence: bool = False,
    ) -> "FftPsfLineEdgeSpreadOutput":
        """Execute a new FFT-PSF line spread analysis with the specified settings.

        See :meth:`.run_fft_psf_line_edge_spread` for parameter descriptions.
        """
        return SeqAnalyses.run_fft_psf_line_spread(
            self.opsys,
            name=name,
            field=field,
            wave=wave,
            psf_type=psf_type,
            sampling=sampling,
            use_pol=use_pol,
            use_coherence=use_coherence,
        )

    def run_fft_psf_edge_spread(
        self,
        name: str | None = None,
        *,
        field: Field | str | int = 1,
        wave: Wavelength | str | int | Literal["all"] = "all",
        psf_type: _TY_AX_PSF_TYPE = "x-intensity",
        sampling: _TY_PSF_SAMPLING = "64x64",
        use_pol: bool = False,
        use_coherence: bool = False,
    ) -> "FftPsfLineEdgeSpreadOutput":
        """Execute a new FFT-PSF edge spread analysis with the specified settings.

        See :meth:`.run_fft_psf_line_edge_spread` for parameter descriptions.
        """
        return SeqAnalyses.run_fft_psf_edge_spread(
            self.opsys,
            name=name,
            field=field,
            wave=wave,
            psf_type=psf_type,
            sampling=sampling,
            use_pol=use_pol,
            use_coherence=use_coherence,
        )

    def open_huygens_psf(self) -> HuygensPsfAnalysis:
        """Open a new Huygens PSF analysis.

        Returns
        -------
        analysis : :class:`.HuygensPsfAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_huygens_psf(self.opsys)

    def run_huygens_psf(
        self,
        name: str | None = None,
        *,
        field: Field | str | int = 1,
        wave: Wavelength | str | int | Literal["all"] = "all",
        psf_type: Literal["intensity", "phase", "real", "imag"] = "intensity",
        image_sampling: _TY_PSF_SAMPLING = "128x128",
        pupil_sampling: _TY_PSF_SAMPLING = "128x128",
        rotation: Literal[0, 90, 180, 270] = 0,
        image_delta: ConvertableToRealScalarQuantityTy = 0,
        use_pol: bool = False,
        normalize: bool = False,
        use_centroid: bool = False,
    ) -> "HuygensPsfOutput":
        """Execute a new Huygens PSF analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        field : :class:`.Field` | str | int
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            Default: 1, such that the first field defined in the system is used.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that all wavelengths in the system are considered.

        psf_type : {"intensity", "phase", "real", "imag"}
            Type of data computed.

            Default: "intensity"

        image_sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the grid on which diffraction image intensity is computed.

            Default: "128x128"

        pupil_sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: "128x128"

        image_delta : :class:`pint.Quantity` | float | int | str
            Distance between points in image space.

            If zero, a default spacing is used. If negative, the image delta is set to the
            maximum allowed value and the full sampling grid is used.

            Default: 0

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        normalize : bool
            Whether peak intensity is normalized to unity.

            Default: False

        use_centroid : bool
            Whether to center on the geometric image centroid, or the chief ray.

            Default: False

        Returns
        -------
        out : :class:`.HuygensPsfOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_huygens_psf(
            self.opsys,
            name=name,
            field=field,
            wave=wave,
            psf_type=psf_type,
            image_sampling=image_sampling,
            pupil_sampling=pupil_sampling,
            rotation=rotation,
            image_delta=image_delta,
            use_pol=use_pol,
            normalize=normalize,
            use_centroid=use_centroid,
        )

    ##### RMS #####

    def open_rms_field(self) -> RmsFieldAnalysis:
        """Open a new RMS vs Field analysis.

        Returns
        -------
        analysis : :class:`.RmsFieldAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_rms_field(self.opsys)

    def run_rms_field(
        self,
        name: str | None = None,
        *,
        wave: Wavelength | str | int | Literal["all"] = "all",
        data_type: Literal["wavefront", "spot", "xspot", "yspot", "strehl"] = "wavefront",
        field_density: _TY_FLD_DENS = 75,
        ray_density: _TY_RAY_DENS_GQ | _TY_RAY_DENS_RA = 10,
        refer_to: Literal["chief", "centroid"] = "centroid",
        method: Literal["gauss_quad", "rect_array"] = "gauss_quad",
        orientation: Literal["-x", "+x", "-y", "+y"] = "+y",
        show_diff_lim: bool = False,
        use_pol: bool = False,
        remove_vign: bool = True,
    ) -> "RmsFieldOutput":
        """Execute a new RMS vs Field analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that polychromatic calculations are performed.

        data_type : {"wavefront", "spot", "xspot", "yspot", "strehl"}
            Type of RMS data to compute.

            If "strehl" is specified, and ``wave`` is "all", ``wave`` is automatically set to the
            primary wavelength of the system.

            Default: "wavefront"

        field_density : int
            An integer multiple of 5 in [5, 100], representing the number of points between zero degrees
            and the maximum field angle.

            Default: 75

        ray_density : str | int
            If the ``method`` is Gaussian Quadrature, then the ray density specifies the number of radial rays
            to be traced. Can be any integer value in [1, 20].

            If the ``method`` is Rectangular Array, then the ray density indicates the grid size. Can be any of:
            "32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192",
            "16384x16384".

            Default: 10

        refer_to : {"chief", "centroid"}
            Either chief ray or centroid reference. For monochromatic calculations, the specified wavelength
            is used for reference. For polychromatic calculations, the primary wavelength of the system is
            used for reference. Both reference methods subtract out wavefront piston. The centroid reference
            mode also subtracts out the tilt of the wavefront.

            Default: "centroid"

        method : {"gauss_quad", "rect_array"}
            Either Gaussian Quadrature or Rectangular Array.

            Default: "gauss_quad"

        orientation : {"-x", "+x", "-y", "+y"}
            Field direction. Note the data is only computed to the limits of the defined system fields
            in the selected direction.

            Default: "+x"

        show_diff_lim : bool
            Whether to also compute the diffraction-limited response.

            Default: False

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        remove_vign : bool
            Whether to remove vignetting factors.

            Default: True

        Returns
        -------
        out : :class:`.RmsFieldOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_rms_field(
            self.opsys,
            name=name,
            wave=wave,
            data_type=data_type,
            field_density=field_density,
            ray_density=ray_density,
            refer_to=refer_to,
            method=method,
            orientation=orientation,
            show_diff_lim=show_diff_lim,
            use_pol=use_pol,
            remove_vign=remove_vign,
        )

    def open_rms_focus(self) -> RmsFocusAnalysis:
        """Open a new RMS vs Focus analysis.

        Returns
        -------
        analysis : :class:`.RmsFocusAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_rms_focus(self.opsys)

    def run_rms_focus(
        self,
        name: str | None = None,
        *,
        wave: Wavelength | str | int | Literal["all"] = "all",
        data_type: Literal["wavefront", "spot", "xspot", "yspot", "strehl"] = "wavefront",
        focus_density: _TY_FOCUS_DENS = 15,
        ray_density: _TY_RAY_DENS_GQ | _TY_RAY_DENS_RA = 10,
        refer_to: Literal["chief", "centroid"] = "centroid",
        method: Literal["gauss_quad", "rect_array"] = "gauss_quad",
        min_defocus: ConvertableToRealScalarQuantityTy = -0.01,
        max_defocus: ConvertableToRealScalarQuantityTy = 0.01,
        show_diff_lim: bool = False,
        use_pol: bool = False,
    ) -> "RmsFocusOutput":
        """Execute a new RMS vs Focus analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that polychromatic calculations are performed.

        data_type : {"wavefront", "spot", "xspot", "yspot", "strehl"}
            Type of RMS data to compute.

            If "strehl" is specified, and ``wave`` is "all", ``wave`` is automatically set to the
            primary wavelength of the system.

            Default: "wavefront"

        focus_density : int
            An integer multiple of 5 in [5, 100], representing the number of points between the minimum and
            maximum defocus.

            Default: 15

        ray_density : str | int
            If the ``method`` is Gaussian Quadrature, then the ray density specifies the number of radial rays
            to be traced. Can be any integer value in [1, 20].

            If the ``method`` is Rectangular Array, then the ray density indicates the grid size. Can be any of:
            "32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192",
            "16384x16384".

            Default: 10

        refer_to : {"chief", "centroid"}
            Either chief ray or centroid reference. For monochromatic calculations, the specified wavelength
            is used for reference. For polychromatic calculations, the primary wavelength of the system is
            used for reference. Both reference methods subtract out wavefront piston. The centroid reference
            mode also subtracts out the tilt of the wavefront.

            Default: "centroid"

        method : {"gauss_quad", "rect_array"}
            Either Gaussian Quadrature or Rectangular Array.

            Default: "gauss_quad"

        min_defocus : :class:`pint.Quantity` | float | int | str
            Minimum value by which to defocus.

            Default: -0.01 in :attr:`.OpticalSystem.lens_units`.

        max_defocus : :class:`pint.Quantity` | float | int | str
            Maximum value by which to defocus.

            Default: +0.01 in :attr:`.OpticalSystem.lens_units`.

        show_diff_lim : bool
            Whether to also compute the diffraction-limited response.

            Default: False

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        Returns
        -------
        out : :class:`.RmsFocusOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_rms_focus(
            self.opsys,
            name=name,
            wave=wave,
            data_type=data_type,
            focus_density=focus_density,
            ray_density=ray_density,
            refer_to=refer_to,
            method=method,
            min_defocus=min_defocus,
            max_defocus=max_defocus,
            show_diff_lim=show_diff_lim,
            use_pol=use_pol,
        )

    def open_rms_wavelength(self) -> RmsWavelengthAnalysis:
        """Open a new RMS vs Wavelength analysis.

        Returns
        -------
        analysis : :class:`.RmsWavelengthAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_rms_wavelength(self.opsys)

    def run_rms_wavelength(
        self,
        name: str | None = None,
        *,
        field: Field | str | int | Literal["all"] = "all",
        data_type: Literal["wavefront", "spot", "xspot", "yspot", "strehl"] = "wavefront",
        wave_density: _TY_WAVE_DENS = 75,
        ray_density: _TY_RAY_DENS_GQ | _TY_RAY_DENS_RA = 10,
        refer_to: Literal["chief", "centroid"] = "centroid",
        method: Literal["gauss_quad", "rect_array"] = "gauss_quad",
        show_diff_lim: bool = False,
        use_pol: bool = False,
    ) -> "RmsWavelengthOutput":
        """Execute a new RMS vs Field analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        field : :class:`.Field` | str | int | {"all"}
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: "all", such that all fields in the system are considered.

        data_type : {"wavefront", "spot", "xspot", "yspot", "strehl"}
            Type of RMS data to compute.

            If "strehl" is specified, and ``wave`` is "all", ``wave`` is automatically set to the
            primary wavelength of the system.

            Default: "wavefront"

        wave_density : int
            An integer multiple of 5 in [5, 100], representing the number of points between the minimum and
            maximum defined system wavelengths (see :attr:`.SystemWavelengths.minimum` and
            :attr:`.SystemWavelengths.maximum`).

            Default: 75

        ray_density : str | int
            If the ``method`` is Gaussian Quadrature, then the ray density specifies the number of radial rays
            to be traced. Can be any integer value in [1, 20].

            If the ``method`` is Rectangular Array, then the ray density indicates the grid size. Can be any of:
            "32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192",
            "16384x16384".

            Default: 10

        refer_to : {"chief", "centroid"}
            Either chief ray or centroid reference. For monochromatic calculations, the specified wavelength
            is used for reference. For polychromatic calculations, the primary wavelength of the system is
            used for reference. Both reference methods subtract out wavefront piston. The centroid reference
            mode also subtracts out the tilt of the wavefront.

            Default: "centroid"

        method : {"gauss_quad", "rect_array"}
            Either Gaussian Quadrature or Rectangular Array.

            Default: "gauss_quad"

        show_diff_lim : bool
            Whether to also compute the diffraction-limited response.

            Default: False

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        Returns
        -------
        out : :class:`.RmsWavelengthOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_rms_wavelength(
            self.opsys,
            name=name,
            field=field,
            data_type=data_type,
            wave_density=wave_density,
            ray_density=ray_density,
            refer_to=refer_to,
            method=method,
            show_diff_lim=show_diff_lim,
            use_pol=use_pol,
        )

    def open_rms_field_map(self) -> RmsFieldMapAnalysis:
        """Open a new RMS vs Field Map analysis.

        Returns
        -------
        analysis : :class:`.RmsFieldMapAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_rms_field_map(self.opsys)

    def run_rms_field_map(
        self,
        name: str | None = None,
        *,
        wave: Wavelength | str | int | Literal["all"] = "all",
        ref_field: Field | str | int = 1,
        surf: Surface | str | int = "image",
        data_type: Literal["wavefront", "spot", "xspot", "yspot", "strehl"] = "wavefront",
        ray_density: _TY_RAY_DENS_GQ | _TY_RAY_DENS_RA = 10,
        x_field_size: ConvertableToRealScalarQuantityTy = "auto",
        y_field_size: ConvertableToRealScalarQuantityTy = "auto",
        x_field_sampling: int = 33,
        y_field_sampling: int = 33,
        refer_to: Literal["chief", "centroid"] = "centroid",
        method: Literal["gauss_quad", "rect_array"] = "gauss_quad",
        show_diff_lim: bool = False,
        use_pol: bool = False,
        remove_vign: bool = True,
    ) -> "RmsFieldMapOutput":
        """Execute a new RMS vs Field Map analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "all", such that polychromatic calculations are performed.

        ref_field : :class:`.Field` | str | int
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            Default: 1, meaning the first field is used as the reference.

        surf : :class:`.Surface` | str | int
            Surface at which the RMS metric is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: "image", meaning the image surface is used.

        data_type : {"wavefront", "spot", "xspot", "yspot", "strehl"}
            Type of RMS data to compute.

            If "strehl" is specified, and ``wave`` is "all", ``wave`` is automatically set to the
            primary wavelength of the system.

            Default: "wavefront"

        ray_density : str | int
            If the ``method`` is Gaussian Quadrature, then the ray density specifies the number of radial rays
            to be traced. Can be any integer value in [1, 20].

            If the ``method`` is Rectangular Array, then the ray density indicates the grid size. Can be any of:
            "32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192",
            "16384x16384".

            Default: 10

        x_field_size : :class:`pint.Quantity` | float | int | str
            Half-width of the field in the X direction.

            Default: "auto", meaning this setting is automatically determined.

        y_field_size : :class:`pint.Quantity` | float | int | str
            Half-width of the field in the Y direction.

            Default: "auto", meaning this setting is automatically determined.

        x_field_sampling : int
            Number of field samples in the X direction.

            Default: 33

        y_field_sampling : int
            Number of field samples in the Y direction.

            Default: 33

        refer_to : {"chief", "centroid"}
            Either chief ray or centroid reference. For monochromatic calculations, the specified wavelength
            is used for reference. For polychromatic calculations, the primary wavelength of the system is
            used for reference. Both reference methods subtract out wavefront piston. The centroid reference
            mode also subtracts out the tilt of the wavefront.

            Default: "centroid"

        method : {"gauss_quad", "rect_array"}
            Either Gaussian Quadrature or Rectangular Array.

            Default: "gauss_quad", meaning Gaussian Quadrature is used.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        remove_vign : bool
            Whether to remove vignetting factors.

            Default: True

        Returns
        -------
        out : :class:`.RmsFieldMapOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_rms_field_map(
            self.opsys,
            name=name,
            wave=wave,
            ref_field=ref_field,
            surf=surf,
            data_type=data_type,
            ray_density=ray_density,
            x_field_size=x_field_size,
            y_field_size=y_field_size,
            x_field_sampling=x_field_sampling,
            y_field_sampling=y_field_sampling,
            refer_to=refer_to,
            method=method,
            show_diff_lim=show_diff_lim,
            use_pol=use_pol,
            remove_vign=remove_vign,
        )

    ##### Wavefront #####

    def open_wavefront_map(self) -> WavefrontMapAnalysis:
        """Open a new Wavefront Map analysis.

        Returns
        -------
        analysis : :class:`.WavefrontMapAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_wavefront_map(self.opsys)

    def run_wavefront_map(
        self,
        name: str | None = None,
        *,
        surf: Surface | str | int = "image",
        field: Field | str | int = 1,
        wave: Wavelength | str | int = "primary",
        sampling: _TY_WM_SAMPLING = "128x128",
        polarization: _TY_WM_POLARIZATION | None | None = None,
        ref_to_primary: bool = False,
        use_exit_pupil: bool = True,
        remove_tilt: bool = False,
        subaper_x: float = 0,
        subaper_y: float = 0,
        subaper_r: float = 1,
    ) -> "WavefrontMapOutput":
        """Execute a new Wavefront Map analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the wavefront is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: "image", such that the image surface (:attr:`.SeqSystem.image_surface`) is used.

        field : :class:`.Field` | str | int
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            Default: 1, meaning the first field defined in the system is used.

        wave : :class:`.Wavelength` | str | int
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)

            Default: "primary", such that the primary wavelength is used.

        sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Size of the ray grid used to sample the pupil.

            Default: "128x128"

        polarization : {"ex", "ey", "ez"} | None
            Type of polarization to consider in the calculations.

            Default: None

        ref_to_primary : bool
            Whether to use the primary wavelength reference sphere.

            Default: False

        use_exit_pupil : bool
            Whether to distort the shape of the pupil to show approximate shape of exit pupil.

            Default: True

        remove_tilt : bool
            Whether to remove linear x and y tilt from the data.

            Default: False

        subaper_x : float
            The x value of a sub-aperture origin.

            Default: 0

        subaper_y : float
            The y value of a sub-aperture origin.

            Default: 0

        subaper_r : float
            The normalized radius value of a sub-aperture origin.

            Default: 1, such that if subaper_x and subaper_y are both zero then no sub-aperture is used.

        Returns
        -------
        out : :class:`.WavefrontMapOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_wavefront_map(
            self.opsys,
            name=name,
            surf=surf,
            field=field,
            wave=wave,
            sampling=sampling,
            polarization=polarization,
            ref_to_primary=ref_to_primary,
            use_exit_pupil=use_exit_pupil,
            remove_tilt=remove_tilt,
            subaper_x=subaper_x,
            subaper_y=subaper_y,
            subaper_r=subaper_r,
        )

    ##### Surface #####

    def open_surface_sag(self) -> SurfaceSagAnalysis:
        """Open a new Surface Sag analysis.

        Returns
        -------
        analysis : :class:`.SurfaceSagAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_surface_sag(self.opsys)

    def run_surface_sag(
        self,
        name: str | None = None,
        *,
        surf: Surface | str | int = "image",
        sampling: _TY_SF_SAMPLING = "129x129",
        remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"] = "none",
        criterion: Literal["minimum_volume", "minimum_rms", "minimum_rms_with_offset"] = "minimum_volume",
        consider_off_axis_aperture: bool = False,
        reversed: bool = False,
    ) -> "SurfaceSagOutput":
        """Execute a new Surface Sag analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the surface sag is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: "image", such that the image surface (:attr:`.SeqSystem.image_surface`) is used.

        sampling : {"33x33", "65x65", "129x129", "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193", "16385x16385"}
            Size of the ray grid used to sample the pupil.

            Default: "129x129"

        remove_option : {"none", "radius", "bfs", "base_sag", "composite_sag"}
            The remove selection gives the option to remove specific components of the surface sag.

            If "radius" is selected, the base radius of curvature of the surface is subtracted from the
            current sag, and the difference is reported.

            If "bfs" is selected, then the ``criterion`` argument applies.

            If "Base Sag" is selected, the analysis displays:

                - in case STAR data is applied to the surface, the sag difference between the surface with
                STAR effects applied and the original surface. This is useful to visualize small changes in
                sag due to the FEA data.

                - in case the surface is a Composite Base or Add-on, the sum of sag profiles of any composite
                Add-on surfaces up to and including the surface above the one considered. This is useful to
                visualize Composite Add-on profiles that are added to the Composite Base.

            If "Composite Sag" is selected, the analysis displays the sag profile of the surface being considered,
            ignoring any Composite Add-on surfaces added to it.

            Default: "none", which means not to remove any sag values.

        criterion : {"minimum_volume", "minimum_rms", "minimum_rms_with_offset"}
            The criterion selection applies when removing the best-fit sphere from the surface sag.

            When "minimum_volume" is selected, a new option "reversed" is used. It changes the sign on the
            radius of curvature of the best-fit sphere. This results in fitting, for example, a concave best fit
            sphere instead of a convex best fit sphere. These selections indicate where the best fit sphere is
            subtracted from the surface.

            Default: "minimum_volume", which means to remove the sag value where the volume between the surface and
            the removed sag is the smallest. Note that this default only applies when the remove option is set to "bfs",
            otherwise it is ignored.

        consider_off_axis_aperture : bool
            If ``True``, the analysis considers any apertures associated with the surface.

            The origin of the coordinate system for the sag computation lies at the vertex of the off-axis part.

            Valid apertures for this option are: Circular Aperture, Rectangular Aperture, Elliptical Aperture,
            User Aperture, and Floating Aperture.

            Default: False

        reversed : bool
            This is only used when the criterion is "minimum_volume".

            Default: False

        Returns
        -------
        out : :class:`.SurfaceSagOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_surface_sag(
            self.opsys,
            name=name,
            surf=surf,
            sampling=sampling,
            remove_option=remove_option,
            criterion=criterion,
            consider_off_axis_aperture=consider_off_axis_aperture,
            reversed=reversed,
        )

    def open_surface_sag_cross(self) -> SurfaceSagCrossAnalysis:
        """Open a new Surface Sag Cross analysis.

        Returns
        -------
        analysis : :class:`.SurfaceSagCrossAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_surface_sag_cross(self.opsys)

    def run_surface_sag_cross(
        self,
        name: str | None = None,
        *,
        surf: Surface | str | int = "image",
        sampling: _TY_CROSS_SAMPLING = "129",
        angle: ConvertableToRealScalarQuantityTy = 0.0,
        remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"] = "none",
        criterion: Literal["minimum_volume", "minimum_rms", "minimum_rms_with_offset"] = "minimum_volume",
        consider_off_axis_aperture: bool = False,
        reversed: bool = False,
    ) -> "SurfaceSagCrossOutput":
        """Execute a new Surface Sag Cross analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the surface sag is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: "image", such that the image surface (:attr:`.SeqSystem.image_surface`) is used.

        sampling : {"33", "65", "129", "257", "513", "1025", "2049", "4097", "8193", "16385"}
            Size of the ray grid used to sample the pupil.

            Default: "129"

        angle : :class:`pint.Quantity` | float | int | str
            Choose the orientation angle in degrees relative to the local x axis for the cross section.

            Default: 0.0

        remove_option : {"none", "radius", "bfs", "base_sag", "composite_sag"}
            The remove selection gives the option to remove specific components of the surface sag.

            If "radius" is selected, the base radius of curvature of the surface is subtracted from the
            current sag, and the difference is reported.

            If "bfs" is selected, then the ``criterion`` argument applies.

            If "Base Sag" is selected, the analysis displays:

                - in case STAR data is applied to the surface, the sag difference between the surface with
                STAR effects applied and the original surface. This is useful to visualize small changes in
                sag due to the FEA data.

                - in case the surface is a Composite Base or Add-on, the sum of sag profiles of any composite
                Add-on surfaces up to and including the surface above the one considered. This is useful to
                visualize Composite Add-on profiles that are added to the Composite Base.

            If "Composite Sag" is selected, the analysis displays the sag profile of the surface being considered,
            ignoring any Composite Add-on surfaces added to it.

            Default: "none", which means not to remove any sag values.

        criterion : {"minimum_volume", "minimum_rms", "minimum_rms_with_offset"}
            The criterion selection applies when removing the best-fit sphere from the surface sag.

            When "minimum_volume" is selected, a new option "reversed" is used. It changes the sign on the
            radius of curvature of the best-fit sphere. This results in fitting, for example, a concave best fit
            sphere instead of a convex best fit sphere. These selections indicate where the best fit sphere is
            subtracted from the surface.

            Default: "minimum_volume", which means to remove the sag value where the volume between the surface and
            the removed sag is the smallest. Note that this default only applies when the remove option is set to "bfs",
            otherwise it is ignored.

        consider_off_axis_aperture : bool
            If ``True``, the analysis considers any apertures associated with the surface.

            The origin of the coordinate system for the sag computation lies at the vertex of the off-axis part.

            Valid apertures for this option are: Circular Aperture, Rectangular Aperture, Elliptical Aperture,
            User Aperture, and Floating Aperture.

            Default: False

        reversed : bool
            This is only used when the criterion is "minimum_volume".

            Default: False

        Returns
        -------
        out : :class:`.SurfaceSagCrossOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_surface_sag_cross(
            self.opsys,
            name=name,
            surf=surf,
            sampling=sampling,
            angle=angle,
            remove_option=remove_option,
            criterion=criterion,
            consider_off_axis_aperture=consider_off_axis_aperture,
            reversed=reversed,
        )

    def open_surface_slope(self) -> SurfaceSlopeAnalysis:
        """Open a new Surface Slope analysis.

        Returns
        -------
        analysis : :class:`.SurfaceSlopeAnalysis`
            The newly instantiated analysis object.
        """
        return SurfaceSlopeAnalysis(self.opsys)

    def run_surface_slope(
        self,
        name: str | None = None,
        *,
        surf: Surface | str | int = "image",
        sampling: _TY_SF_SAMPLING = "129x129",
        data: _TY_DATA = "tangential",
        remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"] = "none",
        criterion: Literal["minimum_volume", "minimum_rms", "minimum_rms_with_offset"] = "minimum_volume",
        consider_off_axis_aperture: bool = False,
        reversed: bool = False,
    ) -> "SurfaceSlopeOutput":
        """Execute a new Surface Slope analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the surface slope is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: "image", such that the image surface (:attr:`.SeqSystem.image_surface`) is used.

        sampling : {"33x33", "65x65", "129x129", "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193", "16385x16385"}
            Size of the ray grid used to sample the pupil.

            Default: "129x129"

        data : {"tangential", "sagittal", "x", "y", "modulus"}
            Choose "tangential", "sagittal", "x", "y", or "modulus". Modulus is defined as the maximum length
            of the slope vector.

            Default: "tangential"

        remove_option : {"none", "radius", "bfs", "base_sag", "composite_sag"}
            The remove selection gives the option to remove specific components of the surface sag.

            If "radius" is selected, the base radius of curvature of the surface is subtracted from the
            current sag, and the difference is reported.

            If "bfs" is selected, then the ``criterion`` argument applies.

            If "Base Sag" is selected, the analysis displays:

                - in case STAR data is applied to the surface, the sag difference between the surface with
                STAR effects applied and the original surface. This is useful to visualize small changes in
                sag due to the FEA data.

                - in case the surface is a Composite Base or Add-on, the sum of sag profiles of any composite
                Add-on surfaces up to and including the surface above the one considered. This is useful to
                visualize Composite Add-on profiles that are added to the Composite Base.

            If "Composite Sag" is selected, the analysis displays the sag profile of the surface being considered,
            ignoring any Composite Add-on surfaces added to it.

            Default: "none", which means not to remove any sag values.

        criterion : {"minimum_volume", "minimum_rms", "minimum_rms_with_offset"}
            The criterion selection applies when removing the best-fit sphere from the surface sag.

            When "minimum_volume" is selected, a new option "reversed" is used. It changes the sign on the
            radius of curvature of the best-fit sphere. This results in fitting, for example, a concave best fit
            sphere instead of a convex best fit sphere. These selections indicate where the best fit sphere is
            subtracted from the surface.

            Default: "minimum_volume", which means to remove the sag value where the volume between the surface and
            the removed sag is the smallest. Note that this default only applies when the remove option is set to "bfs",
            otherwise it is ignored.

        consider_off_axis_aperture : bool
            If ``True``, the analysis considers any apertures associated with the surface.

            The origin of the coordinate system for the sag computation lies at the vertex of the off-axis part.

            Valid apertures for this option are: Circular Aperture, Rectangular Aperture, Elliptical Aperture,
            User Aperture, and Floating Aperture.

            Default: False

        reversed : bool
            This is only used when the criterion is "minimum_volume".

            Default: False

        Returns
        -------
        out : :class:`.SurfaceSlopeOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_surface_slope(
            self.opsys,
            name=name,
            surf=surf,
            sampling=sampling,
            data=data,
            remove_option=remove_option,
            criterion=criterion,
            consider_off_axis_aperture=consider_off_axis_aperture,
            reversed=reversed,
        )

    def open_surface_slope_cross(self) -> SurfaceSlopeCrossAnalysis:
        """Open a new Surface Slope Cross analysis.

        Returns
        -------
        analysis : :class:`.SurfaceSlopeCrossAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_surface_slope_cross(self.opsys)

    def run_surface_slope_cross(
        self,
        name: str | None = None,
        *,
        surf: Surface | str | int = "image",
        sampling: _TY_CROSS_SAMPLING = "129",
        data: _TY_DATA = "tangential",
        angle: ConvertableToRealScalarQuantityTy = 0.0,
        remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"] = "none",
        criterion: Literal["minimum_volume", "minimum_rms", "minimum_rms_with_offset"] = "minimum_volume",
        consider_off_axis_aperture: bool = False,
        reversed: bool = False,
    ) -> "SurfaceSlopeCrossOutput":
        """Execute a new Surface Slope Cross analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the surface sag is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: "image", such that the image surface (:attr:`.SeqSystem.image_surface`) is used.

        sampling : {"33", "65", "129", "257", "513", "1025", "2049", "4097", "8193", "16385"}
            Size of the ray grid used to sample the pupil.

            Default: "129"

        data : {"tangential", "sagittal", "x", "y", "modulus"}
            Choose "tangential", "sagittal", "x", "y", or "modulus". Modulus is defined as the maximum length
            of the slope vector.

            Default: "tangential"

        angle : :class:`pint.Quantity` | float | int | str
            Choose the orientation angle in degrees relative to the local x axis for the cross section.

            Default: 0.0

        remove_option : {"none", "radius", "bfs", "base_sag", "composite_sag"}
            The remove selection gives the option to remove specific components of the surface sag.

            If "radius" is selected, the base radius of curvature of the surface is subtracted from the
            current sag, and the difference is reported.

            If "bfs" is selected, then the ``criterion`` argument applies.

            If "Base Sag" is selected, the analysis displays:

                - in case STAR data is applied to the surface, the sag difference between the surface with
                STAR effects applied and the original surface. This is useful to visualize small changes in
                sag due to the FEA data.

                - in case the surface is a Composite Base or Add-on, the sum of sag profiles of any composite
                Add-on surfaces up to and including the surface above the one considered. This is useful to
                visualize Composite Add-on profiles that are added to the Composite Base.

            If "Composite Sag" is selected, the analysis displays the sag profile of the surface being considered,
            ignoring any Composite Add-on surfaces added to it.

            Default: "none", which means not to remove any sag values.

        criterion : {"minimum_volume", "minimum_rms", "minimum_rms_with_offset"}
            The criterion selection applies when removing the best-fit sphere from the surface sag.

            When "minimum_volume" is selected, a new option "reversed" is used. It changes the sign on the
            radius of curvature of the best-fit sphere. This results in fitting, for example, a concave best fit
            sphere instead of a convex best fit sphere. These selections indicate where the best fit sphere is
            subtracted from the surface.

            Default: "minimum_volume", which means to remove the sag value where the volume between the surface and
            the removed sag is the smallest. Note that this default only applies when the remove option is set to "bfs",
            otherwise it is ignored.

        consider_off_axis_aperture : bool
            If ``True``, the analysis considers any apertures associated with the surface.

            The origin of the coordinate system for the sag computation lies at the vertex of the off-axis part.

            Valid apertures for this option are: Circular Aperture, Rectangular Aperture, Elliptical Aperture,
            User Aperture, and Floating Aperture.

            Default: False

        reversed : bool
            This is only used when the criterion is "minimum_volume".

            Default: False

        Returns
        -------
        out : :class:`.SurfaceSlopeCrossOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_surface_slope_cross(
            self.opsys,
            name=name,
            surf=surf,
            sampling=sampling,
            data=data,
            angle=angle,
            remove_option=remove_option,
            criterion=criterion,
            consider_off_axis_aperture=consider_off_axis_aperture,
            reversed=reversed,
        )

    def open_surface_curvature(self) -> SurfaceCurvatureAnalysis:
        """Open a new Surface Curvature analysis.

        Returns
        -------
        analysis : :class:`.SurfaceCurvatureAnalysis`
            The newly instantiated analysis object.
        """
        return SurfaceCurvatureAnalysis(self.opsys)

    def run_surface_curvature(
        self,
        name: str | None = None,
        *,
        surf: Surface | str | int = "image",
        sampling: _TY_SF_SAMPLING = "129x129",
        data: _TY_DATA = "tangential",
        remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"] = "none",
        criterion: Literal["minimum_volume", "minimum_rms", "minimum_rms_with_offset"] = "minimum_volume",
        consider_off_axis_aperture: bool = False,
        reversed: bool = False,
    ) -> "SurfaceCurvatureOutput":
        """Execute a new Surface Curvature analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the surface sag is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: "image", such that the image surface (:attr:`.SeqSystem.image_surface`) is used.

        sampling : {"33x33", "65x65", "129x129", "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193", "16385x16385"}
            Size of the ray grid used to sample the pupil.

            Default: "129x129"

        data : {"tangential", "sagittal", "x", "y", "modulus"}
            Choose "tangential", "sagittal", "x", "y", or "modulus". Modulus is defined as the maximum length
            of the curvature vector.

            Default: "tangential"

        remove_option : {"none", "radius", "bfs", "base_sag", "composite_sag"}
            The remove selection gives the option to remove specific components of the surface sag.

            If "radius" is selected, the base radius of curvature of the surface is subtracted from the
            current sag, and the difference is reported.

            If "bfs" is selected, then the ``criterion`` argument applies.

            If "Base Sag" is selected, the analysis displays:

                - in case STAR data is applied to the surface, the sag difference between the surface with
                STAR effects applied and the original surface. This is useful to visualize small changes in
                sag due to the FEA data.

                - in case the surface is a Composite Base or Add-on, the sum of sag profiles of any composite
                Add-on surfaces up to and including the surface above the one considered. This is useful to
                visualize Composite Add-on profiles that are added to the Composite Base.

            If "Composite Sag" is selected, the analysis displays the sag profile of the surface being considered,
            ignoring any Composite Add-on surfaces added to it.

            Default: "none", which means not to remove any sag values.

        criterion : {"minimum_volume", "minimum_rms", "minimum_rms_with_offset"}
            The criterion selection applies when removing the best-fit sphere from the surface sag.

            When "minimum_volume" is selected, a new option "reversed" is used. It changes the sign on the
            radius of curvature of the best-fit sphere. This results in fitting, for example, a concave best fit
            sphere instead of a convex best fit sphere. These selections indicate where the best fit sphere is
            subtracted from the surface.

            Default: "minimum_volume", which means to remove the sag value where the volume between the surface and
            the removed sag is the smallest. Note that this default only applies when the remove option is set to "bfs",
            otherwise it is ignored.

        consider_off_axis_aperture : bool
            If ``True``, the analysis considers any apertures associated with the surface.

            The origin of the coordinate system for the sag computation lies at the vertex of the off-axis part.

            Valid apertures for this option are: Circular Aperture, Rectangular Aperture, Elliptical Aperture,
            User Aperture, and Floating Aperture.

            Default: False

        reversed : bool
            This is only used when the criterion is "minimum_volume".

            Default: False

        Returns
        -------
        out : :class:`.SurfaceCurvatureOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_surface_curvature(
            self.opsys,
            name=name,
            surf=surf,
            sampling=sampling,
            data=data,
            remove_option=remove_option,
            criterion=criterion,
            consider_off_axis_aperture=consider_off_axis_aperture,
            reversed=reversed,
        )

    def open_surface_curvature_cross(self) -> SurfaceCurvatureCrossAnalysis:
        """Open a new Surface Curvature Cross analysis.

        Returns
        -------
        analysis : :class:`.SurfaceCurvatureCrossAnalysis`
            The newly instantiated analysis object.
        """
        return SurfaceCurvatureCrossAnalysis(self.opsys)

    def run_surface_curvature_cross(
        self,
        name: str | None = None,
        *,
        surf: Surface | str | int = "image",
        sampling: _TY_CROSS_SAMPLING = "129",
        data: _TY_DATA = "tangential",
        angle: ConvertableToRealScalarQuantityTy = 0.0,
        remove_option: Literal["none", "radius", "bfs", "base_sag", "composite_sag"] = "none",
        criterion: Literal["minimum_volume", "minimum_rms", "minimum_rms_with_offset"] = "minimum_volume",
        consider_off_axis_aperture: bool = False,
        reversed: bool = False,
    ) -> "SurfaceCurvatureCrossOutput":
        """Execute a new Surface Curvature Cross analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the surface sag is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: "image", such that the image surface (:attr:`.SeqSystem.image_surface`) is used.

        sampling : {"33", "65", "129", "257", "513", "1025", "2049", "4097", "8193", "16385"}
            Size of the ray grid used to sample the pupil.

            Default: "129"

        data : {"tangential", "sagittal", "x", "y", "modulus"}
            Choose "tangential", "sagittal", "x", "y", or "modulus". Modulus is defined as the maximum length
            of the curvature vector.

            Default: "tangential"

        angle : :class:`pint.Quantity` | float | int | str
            Choose the orientation angle in degrees relative to the local x axis for the cross section.

            Default: 0.0

        remove_option : {"none", "radius", "bfs", "base_sag", "composite_sag"}
            The remove selection gives the option to remove specific components of the surface sag.

            If "radius" is selected, the base radius of curvature of the surface is subtracted from the
            current sag, and the difference is reported.

            If "bfs" is selected, then the ``criterion`` argument applies.

            If "Base Sag" is selected, the analysis displays:

                - in case STAR data is applied to the surface, the sag difference between the surface with
                STAR effects applied and the original surface. This is useful to visualize small changes in
                sag due to the FEA data.

                - in case the surface is a Composite Base or Add-on, the sum of sag profiles of any composite
                Add-on surfaces up to and including the surface above the one considered. This is useful to
                visualize Composite Add-on profiles that are added to the Composite Base.

            If "Composite Sag" is selected, the analysis displays the sag profile of the surface being considered,
            ignoring any Composite Add-on surfaces added to it.

            Default: "none", which means not to remove any sag values.

        criterion : {"minimum_volume", "minimum_rms", "minimum_rms_with_offset"}
            The criterion selection applies when removing the best-fit sphere from the surface sag.

            When "minimum_volume" is selected, a new option "reversed" is used. It changes the sign on the
            radius of curvature of the best-fit sphere. This results in fitting, for example, a concave best fit
            sphere instead of a convex best fit sphere. These selections indicate where the best fit sphere is
            subtracted from the surface.

            Default: "minimum_volume", which means to remove the sag value where the volume between the surface and
            the removed sag is the smallest. Note that this default only applies when the remove option is set to "bfs",
            otherwise it is ignored.

        consider_off_axis_aperture : bool
            If ``True``, the analysis considers any apertures associated with the surface.

            The origin of the coordinate system for the sag computation lies at the vertex of the off-axis part.

            Valid apertures for this option are: Circular Aperture, Rectangular Aperture, Elliptical Aperture,
            User Aperture, and Floating Aperture.

            Default: False

        reversed : bool
            This is only used when the criterion is "minimum_volume".

            Default: False

        Returns
        -------
        out : :class:`.SurfaceCurvatureCrossOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_surface_curvature_cross(
            self.opsys,
            name=name,
            surf=surf,
            sampling=sampling,
            data=data,
            angle=angle,
            remove_option=remove_option,
            criterion=criterion,
            consider_off_axis_aperture=consider_off_axis_aperture,
            reversed=reversed,
        )

    def open_surface_phase(self) -> SurfacePhaseAnalysis:
        """Open a new Surface Phase analysis.

        Returns
        -------
        analysis : :class:`.SurfacePhaseAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_surface_phase(self.opsys)

    def run_surface_phase(
        self,
        name: str | None = None,
        *,
        surf: Surface | str | int = "image",
        sampling: _TY_SF_SAMPLING = "129x129",
        remove_piston: bool = False,
        remove_tilt_x: bool = False,
        remove_tilt_y: bool = False,
        remove_power: bool = False,
    ) -> "SurfacePhaseOutput":
        """Execute a new Surface Phase analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the surface sag is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: "image", such that the image surface (:attr:`.SeqSystem.image_surface`) is used.

        sampling : {"33x33", "65x65", "129x129", "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193", "16385x16385"}
            Size of the ray grid used to sample the pupil.

            Default: "129x129"

        remove_piston : bool
            Whether to remove piston from the data.

            Default: False

        remove_tilt_x : bool
            Whether to remove X-tilt from the data.

            Default: False

        remove_tilt_y : bool
            Whether to remove Y-tilt from the data.

            Default: False

        remove_power : bool
            Whether to remove power term from the data.

            Default: False

        Returns
        -------
        out : :class:`.SurfacePhaseOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_surface_phase(
            self.opsys,
            name=name,
            surf=surf,
            sampling=sampling,
            remove_piston=remove_piston,
            remove_tilt_x=remove_tilt_x,
            remove_tilt_y=remove_tilt_y,
            remove_power=remove_power,
        )

    def open_surface_phase_cross(self) -> SurfacePhaseCrossAnalysis:
        """Open a new Surface Phase Cross analysis.

        Returns
        -------
        analysis : :class:`.SurfacePhaseCrossAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_surface_phase_cross(self.opsys)

    def run_surface_phase_cross(
        self,
        name: str | None = None,
        *,
        surf: Surface | str | int = "image",
        sampling: _TY_CROSS_SAMPLING = "129",
        angle: ConvertableToRealScalarQuantityTy = 0.0,
        remove_piston: bool = False,
        remove_tilt_x: bool = False,
        remove_tilt_y: bool = False,
        remove_power: bool = False,
    ) -> "SurfacePhaseCrossOutput":
        """Execute a new Surface Phase Cross analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the surface sag is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: "image", such that the image surface (:attr:`.SeqSystem.image_surface`) is used.

        sampling : {"33", "65", "129", "257", "513", "1025", "2049", "4097", "8193", "16385"}
            Size of the ray grid used to sample the pupil.

            Default: "129"

        angle : :class:`pint.Quantity` | float | int | str
            Choose the orientation angle in degrees relative to the local x axis for the cross section.

            Default: 0.0

        remove_piston : bool
            Whether to remove piston from the data.

            Default: False

        remove_tilt_x : bool
            Whether to remove X-tilt from the data.

            Default: False

        remove_tilt_y : bool
            Whether to remove Y-tilt from the data.

            Default: False

        remove_power : bool
            Whether to remove power term from the data.

            Default: False

        Returns
        -------
        out : :class:`.SurfacePhaseCrossOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_surface_phase_cross(
            self.opsys,
            name=name,
            surf=surf,
            sampling=sampling,
            angle=angle,
            remove_piston=remove_piston,
            remove_tilt_x=remove_tilt_x,
            remove_tilt_y=remove_tilt_y,
            remove_power=remove_power,
        )

    def open_surface_phase_slope(self) -> SurfacePhaseSlopeAnalysis:
        """Open a new Surface Phase Slope analysis.

        Returns
        -------
        analysis : :class:`.SurfacePhaseSlopeAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_surface_phase_slope(self.opsys)

    def run_surface_phase_slope(
        self,
        name: str | None = None,
        *,
        surf: Surface | str | int = "image",
        sampling: _TY_SF_SAMPLING = "129x129",
        data: _TY_DATA = "tangential",
        remove_piston: bool = False,
        remove_tilt_x: bool = False,
        remove_tilt_y: bool = False,
        remove_power: bool = False,
    ) -> "SurfacePhaseSlopeOutput":
        """Execute a new Surface Phase Slope analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the surface sag is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: "image", such that the image surface (:attr:`.SeqSystem.image_surface`) is used.

        sampling : {"33x33", "65x65", "129x129", "257x257", "513x513", "1025x1025", "2049x2049", "4097x4097", "8193x8193", "16385x16385"}
            Size of the ray grid used to sample the pupil.

            Default: "129x129"

        data : {"tangential", "sagittal", "x", "y", "modulus"}
            The data of the surface slope.

            Default: "tangential"

        remove_piston : bool
            Whether to remove piston from the data.

            Default: False

        remove_tilt_x : bool
            Whether to remove X-tilt from the data.

            Default: False

        remove_tilt_y : bool
            Whether to remove Y-tilt from the data.

            Default: False

        remove_power : bool
            Whether to remove power term from the data.

            Default: False

        Returns
        -------
        out : :class:`.SurfacePhaseSlopeOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_surface_phase_slope(
            self.opsys,
            name=name,
            surf=surf,
            sampling=sampling,
            data=data,
            remove_piston=remove_piston,
            remove_tilt_x=remove_tilt_x,
            remove_tilt_y=remove_tilt_y,
            remove_power=remove_power,
        )

    def open_surface_phase_slope_cross(self) -> SurfacePhaseSlopeCrossAnalysis:
        """Open a new Surface Phase Slope Cross analysis.

        Returns
        -------
        analysis : :class:`.SurfacePhaseSlopeCrossAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_surface_phase_slope_cross(self.opsys)

    def run_surface_phase_slope_cross(
        self,
        name: str | None = None,
        *,
        surf: Surface | str | int = "image",
        sampling: _TY_CROSS_SAMPLING = "129",
        angle: ConvertableToRealScalarQuantityTy = 0.0,
        data: _TY_DATA = "tangential",
        remove_piston: bool = False,
        remove_tilt_x: bool = False,
        remove_tilt_y: bool = False,
        remove_power: bool = False,
    ) -> "SurfacePhaseSlopeCrossOutput":
        """Execute a new Surface Phase Slope Cross analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        surf : :class:`.Surface` | str | int
            Surface at which the surface sag is to be evaluated.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys[1]``)
                - a string representing the surface name (for example, "Front Surface")
                - an integer surface number (0-based indexing)

            Default: "image", such that the image surface (:attr:`.SeqSystem.image_surface`) is used.

        sampling : {"33", "65", "129", "257", "513", "1025", "2049", "4097", "8193", "16385"}
            Size of the ray grid used to sample the pupil.

            Default: "129"

        angle : :class:`pint.Quantity` | float | int | str
            Choose the orientation angle in degrees relative to the local x axis for the cross section.

            Default: 0.0

        data : {"tangential", "sagittal", "x", "y", "modulus"}
            The data of the surface slope.

            Default: "tangential"

        remove_piston : bool
            Whether to remove piston from the data.

            Default: False

        remove_tilt_x : bool
            Whether to remove X-tilt from the data.

            Default: False

        remove_tilt_y : bool
            Whether to remove Y-tilt from the data.

            Default: False

        remove_power : bool
            Whether to remove power term from the data.

            Default: False

        Returns
        -------
        out : :class:`.SurfacePhaseSlopeCrossOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_surface_phase_slope_cross(
            self.opsys,
            name=name,
            surf=surf,
            sampling=sampling,
            angle=angle,
            data=data,
            remove_piston=remove_piston,
            remove_tilt_x=remove_tilt_x,
            remove_tilt_y=remove_tilt_y,
            remove_power=remove_power,
        )

    def open_relative_illumination(self) -> RelativeIlluminationAnalysis:
        """Open a new Relative Illumination analysis.

        Returns
        -------
        analysis : :class:`.RelativeIlluminationAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_relative_illumination(self.opsys)

    def run_relative_illumination(
        self,
        name: str | None = None,
        *,
        wave: Wavelength | str | int = "primary",
        scan_type: _TY_RI_SCAN_TYPE | _TY_RI_SCAN_TYPE_THEODOLITE = "+y",
        ray_density: int = 10,
        field_density: int = 20,
        use_pol: bool = False,
        remove_vignetting: bool = True,
    ) -> "RelativeIlluminationOutput":
        """Execute a new Relative Illumination analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        wave : :class:`.Wavelength` | str | int
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)

            Default: "primary", such that the primary wavelength defined in the system is used.

        scan_type : {"+y", "+x", "-y", "-x"} | {"+Elevation", "+Azimuth", "-Elevation", "-Azimuth"}
            Direction of field scan. For theodolite angle field types, use
            {"+Elevation", "+Azimuth", "-Elevation", "-Azimuth"}.

            Default: "+y", such that the positive Y field direction is scanned.

        ray_density : int
            Number of rays traced per field point. Must be an integer in the range [5, 99].

            Default: 10

        field_density : int
            Number of field points sampled along the scan direction. Must be an integer in the
            range [5, 100].

            Default: 20

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: False

        remove_vignetting : bool
            Whether to remove the vignetting factor from the calculation.

            Default: True

        Returns
        -------
        out : :class:`.RelativeIlluminationOutput`
            An object containing the results from the analysis execution.
        """
        return SeqAnalyses.run_relative_illumination(
            self.opsys,
            name=name,
            wave=wave,
            scan_type=scan_type,
            ray_density=ray_density,
            field_density=field_density,
            use_pol=use_pol,
            remove_vignetting=remove_vignetting,
        )

    def open_image_simulation(self) -> ImageSimulationAnalysis:
        """Open a new Image Simulation analysis.

        Returns
        -------
        analysis : :class:`.ImageSimulationAnalysis`
            The newly instantiated analysis object.
        """
        return SeqAnalyses.open_image_simulation(self.opsys)

    def run_image_simulation(
        self,
        name: str | None = None,
        *,
        cache_image_data: bool = True,
        input_file: str | Path = "GRID_OF_LINES.BMP",
        wavelength: Wavelength | str | int = "rgb",
        field: Field | str | int = 1,
        field_height: ConvertableToRealScalarQuantityTy = "auto",
        flip_source: _TY_IMAGE_SIMULATION_FLIP = "none",
        rotation_source: _TY_IMAGE_SIMULATION_ROTATION = 0,
        oversampling: _TY_IMAGE_SIMULATION_IS_SAMPLING = "none",
        guard_band: _TY_IMAGE_SIMULATION_IS_SAMPLING = "none",
        pupil_sampling: _TY_IMAGE_SIMULATION_SAMPLING = "32x32",
        image_sampling: _TY_IMAGE_SIMULATION_SAMPLING = "32x32",
        aberrations: _TY_IMAGE_SIMULATION_ABERRATIONS = "geometric",
        psf_x_points: int = 3,
        psf_y_points: int = 3,
        use_polarization: bool = False,
        apply_fixed_apertures: bool = True,
        use_relative_illumination: bool = True,
        reference: _TY_IMAGE_SIMULATION_REFERENCE = "chief_ray",
        flip_image: _TY_IMAGE_SIMULATION_FLIP = "none",
        pixel_size: ConvertableToRealScalarQuantityTy = 0.0,
        xpixels: int = 0,
        ypixels: int = 0,
        suppress_frame: bool = False,
        output_file: Path | str = "temp",
    ) -> "ImageSimulationOutput":
        """Execute a new Image Simulation analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        cache_image_data : bool
            Whether to cache the image data in memory. If False, the image data is not cached and is read
            from the output file each time it is accessed.

            If output_file is set to "temp", then this is automatically set to True as the temporary file is
            deleted after the analysis is complete.

        input_file : str | pathlib.Path
            Input image file name or path. A file name is resolved by OpticStudio against its image file locations.

            Default: "GRID_OF_LINES.BMP"

        wavelength : :class:`.Wavelength` | str | int
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - a string representing a wavelength group (for example, "rgb" or "123")

            Default: "rgb"

        field : :class:`.Field` | str | int
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            Default: 1, such that the first field defined in the system is used.

        field_height : :class:`pint.Quantity` | float | int | str
            Field height for the source image, interpreted in the system field units when no units are supplied. Use
            ``"auto"`` to keep the current OpticStudio default for the opened analysis.

            Default: ``"auto"``.

        flip_source : {"none", "top_bottom", "left_right", "top_bottom_left_right"}
            How to flip the source image.

            Default: ``"none"``.

        rotation_source : {0, 90, 180, 270}
            Source image rotation in degrees.

            Default: 0.

        oversampling : {"none", "2x", "4x", "8x", "16x", "32x", "64x"}
            Source image oversampling factor.

            Default: ``"none"``.

        guard_band : {"none", "2x", "4x", "8x", "16x", "32x", "64x"}
            Source image guard-band factor.

            Default: ``"none"``.

        pupil_sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Resolution of ray grid used to sample the pupil.

            Default: ``"32x32"``.

        image_sampling : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384"}
            Resolution used to sample the image.

            Default: ``"32x32"``.

        aberrations : {"none", "geometric", "diffraction"}
            Aberration model used in the calculation.

            Default: ``"geometric"``.

        psf_x_points : int
            Number of PSF points in the x direction.

            Default: 3.

        psf_y_points : int
            Number of PSF points in the y direction.

            Default: 3.

        use_polarization : bool
            Whether polarization is considered in the calculation.

            Default: False.

        apply_fixed_apertures : bool
            Whether fixed apertures are applied in the calculation.

            Default: True.

        use_relative_illumination : bool
            Whether relative illumination is applied in the calculation.

            Default: True.

        reference : {"chief_ray", "vertex", "primary_chief", "centroid"}
            Reference point for the calculation.

            Default: ``"chief_ray"``.

        flip_image : {"none", "top_bottom", "left_right", "top_bottom_left_right"}
            How to flip the simulated image.

            Default: ``"none"``.

        pixel_size : float
            Image pixel size.

            Default: 0.0, such that this is determined automatically.

        xpixels : int
            Number of pixels in the x direction.

            Default: 0, which defaults to the number of x pixels in the input image file.

        ypixels : int
            Number of pixels in the y direction.

            Default: 0, which defaults to the number of y pixels in the input image file.

        suppress_frame : bool
            Whether to suppress the image frame.

            Default: False.

        output_file : pathlib.Path | str
            Final output image file path.

            Use:

            - ``"default"`` to save the image to the default output file path based on current project file name.
            - ``"temp"`` to save the image to a temporary file, which is deleted when the output object
            is deleted.

            Default: ``"temp"``.

        Returns
        -------
        out : :class:`.ImageSimulationOutput`
            Output object containing the generated image file path and image data.
        """
        return SeqAnalyses.run_image_simulation(
            self.opsys,
            name=name,
            cache_image_data=cache_image_data,
            input_file=input_file,
            wavelength=wavelength,
            field=field,
            field_height=field_height,
            flip_source=flip_source,
            rotation_source=rotation_source,
            oversampling=oversampling,
            guard_band=guard_band,
            pupil_sampling=pupil_sampling,
            image_sampling=image_sampling,
            aberrations=aberrations,
            psf_x_points=psf_x_points,
            psf_y_points=psf_y_points,
            use_polarization=use_polarization,
            apply_fixed_apertures=apply_fixed_apertures,
            use_relative_illumination=use_relative_illumination,
            reference=reference,
            flip_image=flip_image,
            pixel_size=pixel_size,
            xpixels=xpixels,
            ypixels=ypixels,
            suppress_frame=suppress_frame,
            output_file=output_file,
        )

    ##### POP #####

    def open_physical_optics_propagation(self) -> PhysicalOpticsPropagationAnalysis:
        """Open POP on this system."""
        return SeqAnalyses.open_physical_optics_propagation(self.opsys)

    def run_physical_optics_propagation(
        self,
        name: str | None = None,
        *,
        start_surf: Surface | str | int = 1,
        end_surf: Surface | str | int = "image",
        field: Field | str | int = 1,
        wave: Wavelength | str | int = "primary",
        surface_to_beam: ConvertableToRealScalarQuantityTy = 0,
        use_pol: bool = False,
        separate_xy: bool = False,
        use_disk_storage: bool = False,
        beam_type: _TY_POP_BEAM = "gaussian_waist",
        beam_file: str | Path | None = None,
        beam_parameters: _TY_POP_PARAMETERS | None = None,
        x_sampling: int | str = 256,
        y_sampling: int | str = 256,
        x_width: ConvertableToRealScalarQuantityTy | Literal["auto"] = "auto",
        y_width: ConvertableToRealScalarQuantityTy | Literal["auto"] = "auto",
        total_power: ConvertableToRealScalarQuantityTy | None | EllipsisType = ...,
        peak_irradiance: ConvertableToRealScalarQuantityTy | None = None,
        data_type: _TY_POP_DATA = "irradiance",
        projection: _TY_POP_PROJECTION = "along_beam",
        zoom: Literal[1, 2, 4, 8, 16] = 1,
        zero_phase_level: float = 0.001,
        output_beam_file: str | Path | Literal[True] | None = None,
        save_beam_at_all_surfaces: bool = False,
        ignore_fiber_pol: bool = True,
        fiber_type: _TY_POP_FIBER | None = None,
        fiber_file: str | Path | None = None,
        fiber_parameters: _TY_POP_PARAMETERS | None = None,
        fiber_position: Literal["chief_ray", "surface_vertex"] = "chief_ray",
        fiber_tilt_about_x: ConvertableToRealScalarQuantityTy = 0,
        fiber_tilt_about_y: ConvertableToRealScalarQuantityTy = 0,
        fiber_waist_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_waist_y: ConvertableToRealScalarQuantityTy | None = None,
        fiber_decenter_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_decenter_y: ConvertableToRealScalarQuantityTy | None = None,
        fiber_aperture_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_aperture_y: ConvertableToRealScalarQuantityTy | None = None,
        fiber_order_x: int | None = None,
        fiber_order_y: int | None = None,
        fiber_angle_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_angle_y: ConvertableToRealScalarQuantityTy | None = None,
        fiber_size_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_size_y: ConvertableToRealScalarQuantityTy | None = None,
        fiber_waist_position_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_waist_position_y: ConvertableToRealScalarQuantityTy | None = None,
        waist_x: ConvertableToRealScalarQuantityTy | None = None,
        waist_y: ConvertableToRealScalarQuantityTy | None = None,
        decenter_x: ConvertableToRealScalarQuantityTy | None = None,
        decenter_y: ConvertableToRealScalarQuantityTy | None = None,
        aperture_x: ConvertableToRealScalarQuantityTy | None = None,
        aperture_y: ConvertableToRealScalarQuantityTy | None = None,
        order_x: int | None = None,
        order_y: int | None = None,
        angle_x: ConvertableToRealScalarQuantityTy | None = None,
        angle_y: ConvertableToRealScalarQuantityTy | None = None,
        size_x: ConvertableToRealScalarQuantityTy | None = None,
        size_y: ConvertableToRealScalarQuantityTy | None = None,
        seed: int | None = None,
        scale: float | None = None,
        waist_position_x: ConvertableToRealScalarQuantityTy | None = None,
        waist_position_y: ConvertableToRealScalarQuantityTy | None = None,
    ) -> PhysicalOpticsPropagationOutput:
        """Execute a new Physical Optics Propagation analysis on this system.

        The analysis is closed automatically after extracting its results.
        Explicit defaults provide a 256 by 256 irradiance calculation with a
        Gaussian-waist input beam. Named beam defaults are applied only to
        parameters supported by the selected beam type. File- and plugin-specific
        inputs must be supplied where needed.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        start_surf : :class:`.Surface` | str | int
            Surface at which propagation starts.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.front_surface``)
                - a string representing the surface name (for example, "front")
                - an integer surface number (0-based indexing)
                - the string ``"entrance_pupil"`` to start at the entrance pupil

            Default: 1

        end_surf : :class:`.Surface` | str | int
            Surface just after which propagation terminates.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: "image"

        field : :class:`.Field` | str | int
            Field whose chief ray aligns the initial beam.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            Only one field can be specified; ``"all"`` is not supported.

            Default: 1

        wave : :class:`.Wavelength` | str | int
            Propagation wavelength of the beam.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)

            Only one wavelength can be specified; ``"all"`` is not supported.

            Default: "primary"

        surface_to_beam : :class:`pint.Quantity` | float | int | str
            Distance from the starting surface to the initial beam position.

            Negative distances place the beam to the left of the starting surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: 0

        use_pol : bool
            Whether to propagate X and Y polarization components. An input
            beam file can also determine the polarization state. Unpolarized
            input can produce zero phase even when this option is enabled.

            Default: False

        separate_xy : bool
            Whether to propagate X and Y independently, for example for
            astigmatic beams or cylindrical optics.

            Default: False

        use_disk_storage : bool
            Whether to use disk storage to reduce memory requirements, at
            the cost of slower propagation.

            Default: False

        beam_type : {"gaussian_waist", "gaussian_angle", "gaussian_size_angle", "top_hat", "file", "dll", "multimode", "astigmatic_gaussian"}
            Initial beam distribution. The selected type determines the
            available beam parameters.

            Default: "gaussian_waist"

        beam_file : str | pathlib.Path
            Beam, DLL, or multimode filename for the selected beam type.
            See :meth:`.PhysicalOpticsPropagationAnalysis.get_beam_files`.

            Default: None. Supply a filename for file, DLL, or multimode beams.

        beam_parameters : Mapping[str | int, float]
            Dynamic DLL beam parameters only. Keys are DLL-defined names or
            zero-based indices, and values use the DLL's native units. Built-in
            beam types use the individual named beam arguments instead.

            Default: None. DLL-specific values are not inferred by the wrapper.

        x_sampling : int | str
            Number of X samples, as a power of two from 32 through
            1,073,741,824. Accepts integers or strings such as ``"256"``. If either axis
            exceeds 16,384, execution automatically uses ``RunHighSamplingPOP``.

            Default: 256

        y_sampling : int | str
            Number of Y samples, as a power of two from 32 through
            1,073,741,824. Accepts integers or strings such as ``"256"``. If either axis
            exceeds 16,384, execution automatically uses ``RunHighSamplingPOP``.

            Default: 256

        x_width : :class:`pint.Quantity` | float | int | str | "auto"
            Positive initial X extent of the beam array, not the beam waist.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            A value of ``"auto"`` results in the width being calculated automatically.

            Default: "auto"

        y_width : :class:`pint.Quantity` | float | int | str | "auto"
            Positive initial Y extent of the beam array, not the beam waist.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            A value of ``"auto"`` results in the width being calculated automatically.

            Default: "auto"

        total_power : :class:`pint.Quantity` | float | int | str | None
            Initial beam power in system source units.

            A non-None value requests total-power normalization; None does not request this mode.
            For file beams, ``"auto"`` reads the total power from the selected beam file.

            Quantities are converted to system source units; bare numbers use those units.

            Default: Ellipsis, selecting "auto" for file beams and 1.0 otherwise.

        peak_irradiance : :class:`pint.Quantity` | float | int | str | None
            Initial peak irradiance in source-power units per square lens unit.
            The detector-analysis area-unit setting does not change POP irradiance units.

            A non-None value requests peak-irradiance normalization, which takes precedence
            when ``total_power`` is also non-None.

            Quantities are converted to source-power units per square lens unit;
            bare numbers use those units.

            Default: None

        data_type : {"irradiance", "ex_irradiance", "ey_irradiance", "phase", "ex_phase", "ey_phase", "transfer_magnitude", "transfer_phase"}
            Data to calculate. Phase is in radians relative to the pilot-beam
            reference plane or sphere, not absolute optical path. Transfer
            magnitude and phase describe the final surface only.

            Default: "irradiance"

        projection : {"along_beam", "along_normal", "along_local_z"}
            Viewing direction for the output plane. Saved ZBF beam files
            always use the plane normal to the beam.

            Default: "along_beam"

        zoom : {1, 2, 4, 8, 16}
            Native display magnification. Use 1 for no zoom.

            Default: 1

        zero_phase_level : float
            Relative irradiance threshold below which phase is set to zero
            to suppress meaningless phase values in low-irradiance regions.

            Default: 0.001

        output_beam_file : str | pathlib.Path | True | None
            Output beam filename, not a directory or full path.

            A non-None value enables saving; None disables it. True uses the lens filename
            from :attr:`.OpticalSystem.filepath` with a ``.zbf`` suffix and requires a named lens file.

            OpticStudio writes user-requested files in its POP beamfiles folder. These
            files remain after the run and are not removed by the wrapper.

            Default: None

        save_beam_at_all_surfaces : bool
            Whether to save surface-suffixed beam files at each propagated
            surface. Requires a non-None ``output_beam_file``.

            Default: False

        ignore_fiber_pol : bool
            Whether to treat the receiving mode as unpolarized, even if the
            propagated beam is polarized.

            Default: True

        fiber_type : {"gaussian_waist", "gaussian_angle", "gaussian_size_angle", "top_hat", "file", "dll", "astigmatic_gaussian"} | None
            Receiving mode distribution, which determines the available parameters.

            A non-None value enables fiber coupling and reports system, receiver,
            and combined coupling efficiencies. None disables fiber coupling.

            Default: None

        fiber_file : str | pathlib.Path
            Data or DLL filename defining the receiving mode for the selected
            fiber type. See :meth:`.PhysicalOpticsPropagationAnalysis.get_fiber_files`.

            Default: None. Supply a filename when the receiving mode requires one.

        fiber_parameters : Mapping[str | int, float]
            Receiving mode parameters in the selected type's API-defined
            units. Keys accept normalized names, native names, or zero-based
            indices. Only supplied values are changed, after applying the
            fiber type and file.

            Default: None, leaving the native receiving-mode parameters unchanged.
            Fiber coupling is disabled by default.

        fiber_position : {"chief_ray", "surface_vertex"}
            Reference position of the receiving fiber mode.

            Default: "chief_ray"

        fiber_tilt_about_x : :class:`pint.Quantity` | float | int | str
            Receiving mode tilt about X relative to the beam, in degrees.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0

        fiber_tilt_about_y : :class:`pint.Quantity` | float | int | str
            Receiving mode tilt about Y relative to the beam, in degrees.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0

        fiber_waist_x : :class:`pint.Quantity` | float | int | str
            X waist radius for Gaussian-waist or astigmatic receiving fibers, or X half-width for top-hat receiving fibers.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, leaving this fiber parameter unchanged.

        fiber_waist_y : :class:`pint.Quantity` | float | int | str
            Y waist radius for Gaussian-waist or astigmatic receiving fibers, or Y half-width for top-hat receiving fibers.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, leaving this fiber parameter unchanged.

        fiber_decenter_x : :class:`pint.Quantity` | float | int | str
            Initial receiving fiber decenter along X.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, leaving this fiber parameter unchanged.

        fiber_decenter_y : :class:`pint.Quantity` | float | int | str
            Initial receiving fiber decenter along Y.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, leaving this fiber parameter unchanged.

        fiber_aperture_x : :class:`pint.Quantity` | float | int | str
            Gaussian-waist truncation aperture along X. Zero disables truncation.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, leaving this fiber parameter unchanged.

        fiber_aperture_y : :class:`pint.Quantity` | float | int | str
            Gaussian-waist truncation aperture along Y. Zero disables truncation.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, leaving this fiber parameter unchanged.

        fiber_order_x : int
            Gaussian-waist Hermite mode order along X. The fundamental mode has order zero.

            Default: None, leaving this fiber parameter unchanged.

        fiber_order_y : int
            Gaussian-waist Hermite mode order along Y. The fundamental mode has order zero.

            Default: None, leaving this fiber parameter unchanged.

        fiber_angle_x : :class:`pint.Quantity` | float | int | str
            Far-field divergence half-angle in air along X for Gaussian-angle and Gaussian-size-angle receiving fibers.

            If a value is specified without units, it is assumed to be in degrees.

            Default: None, leaving this fiber parameter unchanged.

        fiber_angle_y : :class:`pint.Quantity` | float | int | str
            Far-field divergence half-angle in air along Y for Gaussian-angle and Gaussian-size-angle receiving fibers.

            If a value is specified without units, it is assumed to be in degrees.

            Default: None, leaving this fiber parameter unchanged.

        fiber_size_x : :class:`pint.Quantity` | float | int | str
            Initial Gaussian-size-angle receiving fiber radius along X, not its waist radius.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, leaving this fiber parameter unchanged.

        fiber_size_y : :class:`pint.Quantity` | float | int | str
            Initial Gaussian-size-angle receiving fiber radius along Y, not its waist radius.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, leaving this fiber parameter unchanged.

        fiber_waist_position_x : :class:`pint.Quantity` | float | int | str
            Astigmatic X-waist position relative to the initial receiving fiber. Negative positions place the waist to the left.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, leaving this fiber parameter unchanged.

        fiber_waist_position_y : :class:`pint.Quantity` | float | int | str
            Astigmatic Y-waist position relative to the initial receiving fiber. Negative positions place the waist to the left.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, leaving this fiber parameter unchanged.

        waist_x : :class:`pint.Quantity` | float | int | str
            X waist radius for Gaussian-waist or astigmatic beams, or X half-width for top-hat beams.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: "5 um", for beam types that support this parameter.
            None selects this beam-type-specific default.

        waist_y : :class:`pint.Quantity` | float | int | str
            Y waist radius for Gaussian-waist or astigmatic beams, or Y half-width for top-hat beams.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: "5 um", for beam types that support this parameter.
            None selects this beam-type-specific default.

        decenter_x : :class:`pint.Quantity` | float | int | str
            Initial beam decenter along X.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: 0, for beam types that support this parameter.
            None selects this beam-type-specific default.

        decenter_y : :class:`pint.Quantity` | float | int | str
            Initial beam decenter along Y.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: 0, for beam types that support this parameter.
            None selects this beam-type-specific default.

        aperture_x : :class:`pint.Quantity` | float | int | str
            Gaussian-waist truncation aperture along X. Zero disables truncation.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: 0, for beam types that support this parameter.
            None selects this beam-type-specific default.

        aperture_y : :class:`pint.Quantity` | float | int | str
            Gaussian-waist truncation aperture along Y. Zero disables truncation.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: 0, for beam types that support this parameter.
            None selects this beam-type-specific default.

        order_x : int
            Gaussian-waist Hermite mode order along X. The fundamental mode has order zero.

            Default: 0, for beam types that support this parameter.
            None selects this beam-type-specific default.

        order_y : int
            Gaussian-waist Hermite mode order along Y. The fundamental mode has order zero.

            Default: 0, for beam types that support this parameter.
            None selects this beam-type-specific default.

        angle_x : :class:`pint.Quantity` | float | int | str
            Far-field divergence half-angle in air along X for Gaussian-angle and Gaussian-size-angle beams.

            If a value is specified without units, it is assumed to be in degrees.

            Default: "1 deg", for beam types that support this parameter.
            None selects this beam-type-specific default.

        angle_y : :class:`pint.Quantity` | float | int | str
            Far-field divergence half-angle in air along Y for Gaussian-angle and Gaussian-size-angle beams.

            If a value is specified without units, it is assumed to be in degrees.

            Default: "1 deg", for beam types that support this parameter.
            None selects this beam-type-specific default.

        size_x : :class:`pint.Quantity` | float | int | str
            Initial Gaussian-size-angle beam radius along X, not its waist radius.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: "10 um", for beam types that support this parameter.
            None selects this beam-type-specific default.

        size_y : :class:`pint.Quantity` | float | int | str
            Initial Gaussian-size-angle beam radius along Y, not its waist radius.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: "10 um", for beam types that support this parameter.
            None selects this beam-type-specific default.

        seed : int
            Integer seed for the multimode beam's random-number generator.

            Default: 1, for beam types that support this parameter.
            None selects this beam-type-specific default.

        scale : float
            Dimensionless multimode transverse scale factor. Zero leaves the beam file's transverse dimensions
            unchanged.

            Default: 1.0, for beam types that support this parameter.
            None selects this beam-type-specific default.

        waist_position_x : :class:`pint.Quantity` | float | int | str
            Astigmatic X-waist position relative to the initial beam. Negative positions place the waist to the left.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: 0, for beam types that support this parameter.
            None selects this beam-type-specific default.

        waist_position_y : :class:`pint.Quantity` | float | int | str
            Astigmatic Y-waist position relative to the initial beam. Negative positions place the waist to the left.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: 0, for beam types that support this parameter.
            None selects this beam-type-specific default.

        Returns
        -------
        out : :class:`.PhysicalOpticsPropagationOutput`
            Owned grid, cached text, and available beam, fiber-coupling, and
            pilot-beam data. Parsed results remain usable after closing the analysis.

        Notes
        -----
        High-sampling output has the precision of the native text export and
        does not have a ``TheResults`` handle. Large grids can require substantial
        memory, execution time, and temporary disk space. Extended sampling
        settings can be exported as JSON, but not as an ordinary CFG file.
        """
        if isinstance(total_power, EllipsisType):
            total_power = "auto" if beam_type == "file" else 1.0
        return SeqAnalyses.run_physical_optics_propagation(
            self.opsys,
            name=name,
            total_power=total_power,
            peak_irradiance=peak_irradiance,
            **filter_none_to_dict(
                start_surf=start_surf,
                end_surf=end_surf,
                field=field,
                wave=wave,
                surface_to_beam=surface_to_beam,
                use_pol=use_pol,
                separate_xy=separate_xy,
                use_disk_storage=use_disk_storage,
                beam_type=beam_type,
                beam_file=beam_file,
                beam_parameters=beam_parameters,
                x_sampling=x_sampling,
                y_sampling=y_sampling,
                x_width=x_width,
                y_width=y_width,
                data_type=data_type,
                projection=projection,
                zoom=zoom,
                zero_phase_level=zero_phase_level,
                output_beam_file=output_beam_file,
                save_beam_at_all_surfaces=save_beam_at_all_surfaces,
                ignore_fiber_pol=ignore_fiber_pol,
                fiber_type=fiber_type,
                fiber_file=fiber_file,
                fiber_parameters=fiber_parameters,
                fiber_position=fiber_position,
                fiber_tilt_about_x=fiber_tilt_about_x,
                fiber_tilt_about_y=fiber_tilt_about_y,
                fiber_waist_x=fiber_waist_x,
                fiber_waist_y=fiber_waist_y,
                fiber_decenter_x=fiber_decenter_x,
                fiber_decenter_y=fiber_decenter_y,
                fiber_aperture_x=fiber_aperture_x,
                fiber_aperture_y=fiber_aperture_y,
                fiber_order_x=fiber_order_x,
                fiber_order_y=fiber_order_y,
                fiber_angle_x=fiber_angle_x,
                fiber_angle_y=fiber_angle_y,
                fiber_size_x=fiber_size_x,
                fiber_size_y=fiber_size_y,
                fiber_waist_position_x=fiber_waist_position_x,
                fiber_waist_position_y=fiber_waist_position_y,
                waist_x=waist_x,
                waist_y=waist_y,
                decenter_x=decenter_x,
                decenter_y=decenter_y,
                aperture_x=aperture_x,
                aperture_y=aperture_y,
                order_x=order_x,
                order_y=order_y,
                angle_x=angle_x,
                angle_y=angle_y,
                size_x=size_x,
                size_y=size_y,
                seed=seed,
                scale=scale,
                waist_position_x=waist_position_x,
                waist_position_y=waist_position_y,
            ),
        )
