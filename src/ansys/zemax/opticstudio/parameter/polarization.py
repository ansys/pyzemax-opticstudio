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
