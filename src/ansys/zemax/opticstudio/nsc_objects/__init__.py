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

"""Non-sequential object wrappers and tools."""

from . import detectors, sources
from .faces import NscObjectFace, NscObjectFaces
from .nscobj import NscObject, NscObjectData
from .nullobj import NullObject, NullObjectData
from .plane_geometries import (
    AnnulusObject,
    AnnulusObjectData,
    EllipseObject,
    EllipseObjectData,
    RectangleObject,
    RectangleObjectData,
    TriangleObject,
    TriangleObjectData,
)
from .standard import (
    StandardLensObject,
    StandardLensObjectData,
    StandardSurfaceObject,
    StandardSurfaceObjectData,
)
from .stops import (
    StopEllipticalObject,
    StopEllipticalObjectData,
    StopRectangularObject,
    StopRectangularObjectData,
)
