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
