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

"""Wavelength related parameter classes."""

from .. import Unit
from ..enums.parameters import ParameterCategory
from .base import DimensionlessFloatParameter, QuantityParameter
from .validation import _BoundsValidator


class SystemWavelengthParameter(QuantityParameter):
    """A parameter representing a system wavelength."""

    _name = "Wavelength"

    _category = ParameterCategory.Wavelength

    _static_cell_proxy_name = "owner.TheWavelength"
    _static_cell_proxy_attr = "Wavelength"

    def __init__(self, *args, **kwargs):
        """Initialize the wavelength parameter."""
        kwargs["cell"] = "<Double>"
        super().__init__(Unit("um"), *args, **kwargs)


class SystemWavelengthWeightParameter(DimensionlessFloatParameter):
    """A parameter representing a dimensionless relative weight value."""

    _name = "Wavelength Weight"

    _category = ParameterCategory.Wavelength

    _static_cell_proxy_name = "owner.TheWavelength"
    _static_cell_proxy_attr = "Weight"

    def __init__(self, *args, **kwargs):
        """Initialize the weight parameter."""
        kwargs["cell"] = "<Double>"
        kwargs.setdefault("validator", _BoundsValidator(0.0, 1.0))
        super().__init__(*args, **kwargs)
