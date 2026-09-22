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

"""Non-sequential source object wrappers and tools."""

from .base import SourceObject, SourceObjectData
from .diffractive import SourceDiffractiveObject, SourceDiffractiveObjectData
from .diode import SourceDiodeObject, SourceDiodeObjectData
from .ellipse import SourceEllipseObject, SourceEllipseObjectData
from .filament import SourceFilamentObject, SourceFilamentObjectData
from .file import (
    SourceDLLObject,
    SourceDLLObjectData,
    SourceEULUMDATFileObject,
    SourceEULUMDATFileObjectData,
    SourceFileObject,
    SourceFileObjectData,
    SourceIESNAFileObject,
    SourceIESNAFileObjectData,
    SourceImportedObject,
    SourceImportedObjectData,
)
from .gauss import SourceGaussianObject, SourceGaussianObjectData
from .point import SourcePointObject, SourcePointObjectData
from .radial import SourceRadialObject, SourceRadialObjectData
from .ray import SourceRayObject, SourceRayObjectData
from .rectangle import SourceRectangleObject, SourceRectangleObjectData
from .reference import SourceReferenceObject, SourceReferenceObjectData
from .tube import SourceTubeObject, SourceTubeObjectData
from .two_angle import SourceTwoAngleObject, SourceTwoAngleObjectData
from .volume import (
    SourceVolumeCylindricalObject,
    SourceVolumeCylindricalObjectData,
    SourceVolumeEllipseObject,
    SourceVolumeEllipseObjectData,
    SourceVolumeRectangularObject,
    SourceVolumeRectangularObjectData,
)
