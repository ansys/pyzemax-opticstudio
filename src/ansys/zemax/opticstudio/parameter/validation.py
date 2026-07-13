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

"""Parameter value validation."""

import logging
from typing import Any, Literal
import warnings

from .. import Quantity, Unit
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, QuantityTy

logger = logging.getLogger(__name__)


class _BoundsValidator:
    """Validator for min/max bound parameters."""

    def __init__(
        self,
        vmin: ConvertableToRealScalarQuantityTy | None = None,
        vmax: ConvertableToRealScalarQuantityTy | None = None,
        action: Literal["logwarn", "raise", "warn"] = "logwarn",
    ):
        """Construct the validator."""
        self.vmin = vmin
        self.vmax = vmax
        self.action = action

    def __call__(self, name: str, value: ConvertableToRealScalarQuantityTy | Any) -> QuantityTy | float | Any:
        """Validate the bound value."""
        msg = None
        vunits = value.units if isinstance(value, Quantity) else Unit("")
        if self.vmin is not None:
            self.vmin = Quantity(self.vmin, vunits)
            if value < self.vmin:
                msg = f"{name} must be greater than or equal to {self.vmin:~P}."
                value = self.vmin
        if self.vmax is not None:
            self.vmax = Quantity(self.vmax, vunits)
            if value > self.vmax:
                msg = f"{name} must be less than or equal to {self.vmax:~P}."
                value = self.vmax
        if msg:
            match self.action:
                case "logwarn":
                    logger.warning(msg + f" Automatically readjusted to {value:~P}.")
                case "raise":
                    raise ValueError(msg)
                case "warn":
                    warnings.warn(msg + f" Automatically readjusted to {value:~P}.")
        return value
