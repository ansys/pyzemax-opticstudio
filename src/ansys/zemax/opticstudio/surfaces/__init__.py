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

"""Sequential surface wrappers and tools."""

from .abcd import ABCDData, ABCDSurface
from .apertures import (
    CircularApertureData,
    CircularObscurationData,
    EllipticalApertureData,
    EllipticalObscurationData,
    FloatingApertureData,
    RectangularApertureData,
    RectangularObscurationData,
)
from .asphere import (
    AlternateEvenAsphereData,
    AlternateOddAsphereData,
    EvenAsphereData,
    ExtendedEvenAsphereData,
    ExtendedOddAsphereData,
    OddAsphereData,
    QTypeAsphereData,
)
from .atmospheric import AtmosphericData, AtmosphericSurface
from .blackbox import BlackBoxSurface, BlackBoxSurfaceData
from .coordbrk import CoordinateBreakData
from .fresnel import (
    CylinderFresnelSurface,
    CylinderFresnelSurfaceData,
    ExtendedFresnelSurfaceData,
    FresnelSurfaceData,
    GeneralizedFresnelSurface,
    GeneralizedFresnelSurfaceData,
)
from .geometries import TiltedSurfaceData
from .grating import DiffractionGratingData
from .gridsag import GridSagData, GridSagSurface
from .irregular import IrregularData, IrregularSurface
from .paraxial import ParaxialData, ParaxialSurface, ParaxialXYData, ParaxialXYSurface
from .polarizers import JonesMatrixSurface, JonesMatrixSurfaceData, MuellerMatrixSurface, MuellerMatrixSurfaceData
from .polynomial import (
    ExtendedPolynomialSurfaceData,
    PolynomialSurfaceData,
)
from .spline import CubicSpline, CubicSplineData, ExtendedCubicSpline, ExtendedCubicSplineData
from .standard import BiconicData, Standard, StandardData
from .surface import Surface, SurfaceData
from .zernike import ZernikeStandardSag, ZernikeStandardSagData
