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
    """Detector object number used in the NSC quick focus execution."""
    sequence: str
    """Sequence used in the NSC quick focus execution."""
    snap_to_sequence: str
    """The snap-to sequence used in the NSC quick focus execution."""
    enable_first_ray_snapping: bool
    """Whether first ray snapping is enabled in the NSC quick focus execution."""
    criterion: str
    """Criterion used in the NSC quick focus execution."""
    wavelength: int | str
    """Wavelength used in the NSC quick focus execution."""
    sampling: str
    """Number of rays per source used in the NSC quick focus execution."""
    initial_detector_position: DoubleArrayQuantityTy
    """Initial position of the detector before the NSC quick focus execution."""
    initial_detector_tilt: DoubleArrayQuantityTy
    """Initial tilt of the detector before the NSC quick focus execution."""
    final_detector_position: DoubleArrayQuantityTy
    """Final position of the detector after the NSC quick focus execution."""
    final_detector_tilt: DoubleArrayQuantityTy
    """Final tilt of the detector after the NSC quick focus execution."""
    initial_detector_rotation: DoubleArrayTy
    """Initial rotation matrix of the detector before the NSC quick focus execution."""
    final_detector_rotation: DoubleArrayTy
    """Final rotation matrix of the detector after the NSC quick focus execution."""

    _exclude_from_auto_str = ("initial_detector_rotation", "final_detector_rotation")


class NscQuickFocusOutput(ToolOutput[NscQuickFocusExecMetadata]):
    """Results from the execution of :meth:`.NscQuickFocus.run`."""

    def __init__(self, metadata: NscQuickFocusExecMetadata, *args, **kwargs):
        """Initialize the output."""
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
