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

"""Result classes for NSC Quick Focus tool executions."""

from dataclasses import dataclass

import numpy as np

from ....enums.tools import ToolType
from ....utilities._type_aliases import DoubleArrayQuantityTy, DoubleArrayTy
from ..base import BaseExecMetadata
from .generic import ToolOutput


@dataclass(frozen=True, eq=False)
class NscQuickFocusExecMetadata(BaseExecMetadata):
    """NSC quick focus execution metadata."""

    detector: int
    sequence: str
    snap_to_sequence: str
    enable_first_ray_snapping: bool
    criterion: str
    wavelength: int | str
    sampling: str
    initial_detector_position: DoubleArrayQuantityTy
    initial_detector_tilt: DoubleArrayQuantityTy
    final_detector_position: DoubleArrayQuantityTy
    final_detector_tilt: DoubleArrayQuantityTy
    initial_detector_rotation: DoubleArrayTy
    final_detector_rotation: DoubleArrayTy

    _exclude_from_auto_str = ("initial_detector_rotation", "final_detector_rotation")


class NscQuickFocusOutput(ToolOutput[NscQuickFocusExecMetadata]):
    """Results from the execution of :meth:`.NscQuickFocus.run`."""

    def __init__(self, metadata: NscQuickFocusExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(ToolType.NSCQuickFocus, metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """Brief description of the output."""
        return "NSC Quick Focus Execution"

    @property
    def coordinate_transform(self) -> DoubleArrayTy:
        """Homogeneous transform mapping the initial detector pose to the final detector pose.

        The returned 4x4 matrix is ``T_final @ inv(T_initial)``. Translation values are expressed in the units of
        :attr:`metadata.initial_detector_position`.
        """
        initial = self._homogeneous_transform(
            self.metadata.initial_detector_rotation,
            self.metadata.initial_detector_position.m,
        )
        final = self._homogeneous_transform(
            self.metadata.final_detector_rotation,
            self.metadata.final_detector_position.to(self.metadata.initial_detector_position.units).m,
        )
        return final @ np.linalg.inv(initial)

    @staticmethod
    def _homogeneous_transform(rotation: DoubleArrayTy, position: DoubleArrayTy) -> DoubleArrayTy:
        transform = np.eye(4, dtype=np.float64)
        transform[:3, :3] = rotation
        transform[:3, 3] = position
        return transform
