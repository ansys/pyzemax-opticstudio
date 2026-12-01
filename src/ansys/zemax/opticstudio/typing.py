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

"""Common types exposed by PyZemax, to be used for type hinting to enhance API usage."""

from .nsc_objects.detectors.base import DetectorObject
from .nsc_objects.detectors.polar import DetectorPolarObject
from .nsc_objects.detectors.rectangle import (
    DetectorColorObject,
    DetectorRectangleObject,
)
from .nsc_objects.faces import NscObjectFace, NscObjectFaces
from .nsc_objects.nscobj import NscObject
from .nsc_objects.nullobj import NullObject
from .nsc_objects.plane_geometries import (
    AnnulusObject,
    EllipseObject,
    RectangleObject,
    TriangleObject,
)
from .nsc_objects.sources.base import (
    CircularSourceArraySettings,
    HexagonalSourceArraySettings,
    HexapolarSourceArraySettings,
    RectangularSourceArraySettings,
    SourceObject,
)
from .nsc_objects.sources.diffractive import SourceDiffractiveObject
from .nsc_objects.sources.diode import SourceDiodeObject
from .nsc_objects.sources.ellipse import SourceEllipseObject
from .nsc_objects.sources.filament import SourceFilamentObject
from .nsc_objects.sources.file import (
    SourceDLLObject,
    SourceEULUMDATFileObject,
    SourceFileObject,
    SourceIESNAFileObject,
    SourceImportedObject,
)
from .nsc_objects.sources.gauss import SourceGaussianObject
from .nsc_objects.sources.point import SourcePointObject
from .nsc_objects.sources.radial import SourceRadialObject
from .nsc_objects.sources.ray import SourceRayObject
from .nsc_objects.sources.rectangle import SourceRectangleObject
from .nsc_objects.sources.reference import SourceReferenceObject
from .nsc_objects.sources.tube import SourceTubeObject
from .nsc_objects.sources.two_angle import SourceTwoAngleObject
from .nsc_objects.sources.volume import (
    SourceVolumeCylindricalObject,
    SourceVolumeEllipseObject,
    SourceVolumeRectangularObject,
)
from .nsc_objects.standard import StandardLensObject, StandardSurfaceObject
from .nsc_objects.stops import StopEllipticalObject, StopRectangularObject
from .opsys import NscSystem, OpticalSystem, SeqSystem
from .opsys.nsc import NscSequence
from .results.outputs.analyses.detector import (
    DetectorColorViewerOutput,
    DetectorPolarViewerOutput,
    DetectorRectangleViewerOutput,
)
from .results.outputs.analyses.fans import (
    FullFieldAberrationOutput,
    OpticalPathFanOutput,
    PupilAberrationFanOutput,
    RayFanOutput,
)
from .results.outputs.analyses.image_simulation import ImageSimulationOutput
from .results.outputs.analyses.mtf import FftMtfOutput, GeometricMtfOutput, HuygensMtfOutput, NscGeometricMtfOutput
from .results.outputs.analyses.nscspot import NscSpotOutput
from .results.outputs.analyses.pop import PhysicalOpticsPropagationOutput, PopFiberCouplingData, PopPilotBeamData
from .results.outputs.analyses.psf import FftPsfOutput, HuygensPsfOutput
from .results.outputs.analyses.rms import RmsFieldOutput, RmsFocusOutput, RmsWavelengthOutput
from .results.outputs.analyses.spot import StandardSpotOutput
from .results.outputs.analyses.wavefront import WavefrontMapOutput
from .results.outputs.tools.seq_ray_trace import BatchRayTraceResults
from .surfaces.abcd import ABCDSurface
from .surfaces.apertures import (
    CircularApertureSettings,
    CircularObscurationSettings,
    EllipticalApertureSettings,
    EllipticalObscurationSettings,
    FloatingApertureSettings,
    RectangularApertureSettings,
    RectangularObscurationSettings,
    SpiderApertureSettings,
    UserDefinedApertureSettings,
    UserDefinedObscurationSettings,
)
from .surfaces.asphere import (
    AlternateEvenAsphere,
    AlternateOddAsphere,
    EvenAsphere,
    ExtendedEvenAsphere,
    ExtendedOddAsphere,
    OddAsphere,
    QTypeAsphere,
)
from .surfaces.atmospheric import AtmosphericSurface
from .surfaces.blackbox import BlackBoxSurface
from .surfaces.coordbrk import CoordinateBreak
from .surfaces.fresnel import CylinderFresnelSurface, ExtendedFresnelSurface, FresnelSurface, GeneralizedFresnelSurface
from .surfaces.geometries import TiltedSurface
from .surfaces.grating import DiffractionGratingSurface
from .surfaces.gridsag import GridSagSurface
from .surfaces.irregular import IrregularSurface
from .surfaces.paraxial import ParaxialSurface, ParaxialXYSurface
from .surfaces.polarizers import JonesMatrixSurface, MuellerMatrixSurface
from .surfaces.polynomial import ExtendedPolynomialSurface, PolynomialSurface
from .surfaces.pop import PhysicalOpticsSurfaceSettings
from .surfaces.spline import CubicSpline, ExtendedCubicSpline
from .surfaces.standard import BiconicSurface, Standard
from .surfaces.surface import Surface
from .surfaces.zernike import ZernikeStandardSag
