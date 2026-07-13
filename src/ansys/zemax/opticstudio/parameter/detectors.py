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

"""Parameters associated with non-sequential detector objects."""

from typing import Literal

from .base import IntegerParameter


class NumPixelsParameter(IntegerParameter):
    """A number of pixels type parameter."""

    _name = "Num"

    def __init__(self, axis: Literal["x", "y", "a", "p"], *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(vmin=1, *args, **kwargs)
        self.__axis: Literal["x", "y", "a", "p"] = axis
        if axis == "a":
            self._name_suffix = " angular pixels"
        elif axis == "p":
            self._name_suffix = " radial pixels"
        else:
            self._name_suffix = f" {axis} pixels"

    @property
    def axis(self) -> Literal["x", "y", "a", "p"]:
        """Get the axis associated with the number of pixels parameter."""
        return self.__axis
