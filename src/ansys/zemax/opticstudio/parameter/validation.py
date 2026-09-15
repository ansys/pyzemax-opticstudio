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
