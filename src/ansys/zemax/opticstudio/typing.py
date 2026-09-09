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
from .nsc_objects.sources.base import SourceObject
from .nsc_objects.sources.ellipse import SourceEllipseObject
from .nsc_objects.sources.point import SourcePointObject
from .nsc_objects.sources.ray import SourceRayObject
from .nsc_objects.sources.volume import SourceVolumeEllipseObject
from .nsc_objects.standard import StandardLensObject, StandardSurfaceObject
from .nsc_objects.stops import StopEllipticalObject, StopRectangularObject
from .opsys import NscSystem, OpticalSystem, SeqSystem
from .opsys.nsc import NscSequence
from .results.outputs.analyses.fans import (
    FullFieldAberrationOutput,
    OpticalPathFanOutput,
    PupilAberrationFanOutput,
    RayFanOutput,
)
from .results.outputs.analyses.image_simulation import ImageSimulationOutput
from .results.outputs.analyses.mtf import FftMtfOutput, GeometricMtfOutput, HuygensMtfOutput, NscGeometricMtfOutput
from .results.outputs.analyses.nscspot import NscSpotOutput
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
from .surfaces.spline import CubicSpline, ExtendedCubicSpline
from .surfaces.standard import BiconicSurface, Standard
from .surfaces.surface import Surface
from .surfaces.zernike import ZernikeStandardSag
