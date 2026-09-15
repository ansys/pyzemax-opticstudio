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

"""Polarization-related parameter classes."""

from typing import Literal

from .base import DimensionlessFloatParameter


class JonesMatrixCoefficientParameter(DimensionlessFloatParameter):
    """A scalar coefficient of a Jones matrix surface."""

    _name = "Jones Matrix"

    def __init__(self, element: Literal["A", "B", "C", "D"], part: Literal["Real", "Imag"], *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(*args, **kwargs)
        self._name_suffix = f" {element} {part}"


class MuellerMatrixElementParameter(DimensionlessFloatParameter):
    """A scalar element of a Mueller matrix surface."""

    _name = "Mueller Matrix"

    def __init__(self, row: Literal[0, 1, 2, 3], col: Literal[0, 1, 2, 3], *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(*args, **kwargs)
        self._name_suffix = f" M{row}{col}"


class ABCDMatrixElementParameter(DimensionlessFloatParameter):
    """A scalar element of an ABCD surface matrix."""

    _name = "ABCD Matrix"

    def __init__(self, axis: Literal["X", "Y"], element: Literal["A", "B", "C", "D"], *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(*args, **kwargs)
        self._name_suffix = f" {axis} {element}"
