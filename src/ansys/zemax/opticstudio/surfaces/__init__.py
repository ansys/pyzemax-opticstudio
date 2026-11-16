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
from .pop import PhysicalOpticsSurfaceSettings
from .spline import CubicSpline, CubicSplineData, ExtendedCubicSpline, ExtendedCubicSplineData
from .standard import BiconicData, Standard, StandardData
from .surface import Surface, SurfaceData
from .zernike import ZernikeStandardSag, ZernikeStandardSagData
