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

"""System explorer environment data wrapper."""

import logging
from typing import TYPE_CHECKING
import weakref

from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ..utilities.help_files import get_help_topic_link
from ..utilities.misc import PrintableBase
from ..utilities.net import raise_if_disconnected, raise_if_owner_destroyed
from ..utilities.refs import get_owning_opsys
from ..utilities.units import to_quantity

if TYPE_CHECKING:
    from .base import SystemData

logger = logging.getLogger(__name__)


class SystemEnvironment(PrintableBase):
    """Wrapper for system explorer environment data."""

    def __init__(self, TheEnvironment, owner: "SystemData"):
        """Construct from the underlying `ISDEnvironmentData`."""
        self.__TheEnvironment = TheEnvironment
        self.__owner = weakref.ref(owner)

    def __str__(self) -> str:
        """Make a string representation of the system environment data."""
        return f"""Environment Data
    Temperature : {self.temperature:~P}
    Pressure    : {self.pressure:~P}"""

    @property
    def adjust_index(self) -> bool:
        """Get or set whether to adjust index for temperature and pressure."""
        return bool(self.TheEnvironment.AdjustIndexToEnvironment)

    @adjust_index.setter
    def adjust_index(self, value: bool):
        self.TheEnvironment.AdjustIndexToEnvironment = bool(value)
        if not self.adjust_index:
            logger.warning(
                "Switching off index adjustment for environment is not recommended, see the "
                "following help page for more information: " + get_help_topic_link("Environment")
            )

    @property
    def temperature(self) -> RealQuantityTy:
        """The system temperature as a quantity in degrees Celsius (auto-converted)."""
        return to_quantity(float(self.TheEnvironment.Temperature), "degC")

    @temperature.setter
    def temperature(self, value: ConvertableToRealScalarQuantityTy):
        value = to_quantity(value, "degC")
        prev_temp = self.temperature
        self.TheEnvironment.Temperature = float(value.m)
        logger.info(f"Set system temperature to {value:~P}")
        if value != prev_temp:
            logger.warning("System wavelengths may need to be manually adjusted due to temperature change.")
        get_owning_opsys(self)._auto_check_status("MajorValueChanges")

    @property
    def pressure(self) -> RealQuantityTy:
        """The system pressure as a quantity in standard-atmospheres (auto-converted)."""
        return to_quantity(float(self.TheEnvironment.Pressure), "atm")

    @pressure.setter
    def pressure(self, value: ConvertableToRealScalarQuantityTy):
        value = to_quantity(value, "atm")
        prev_pressure = self.pressure
        self.TheEnvironment.Pressure = float(value.m)
        logger.info(f"Set system pressure to {value:~P}")
        if value != prev_pressure:
            logger.warning("System wavelengths may need to be manually adjusted due to pressure change.")
        get_owning_opsys(self)._auto_check_status("MajorValueChanges")

    @property
    @raise_if_owner_destroyed("system", "environment data")
    def owner(self) -> "SystemData":
        """The :class:`.SystemData` which owns this system environment object."""
        return self.__owner()  # pyright: ignore[reportReturnType]

    @property
    @raise_if_disconnected
    def TheEnvironment(self):
        """The underlying system environment object.

        Type: ``ZOSAPI.SystemData.ISDEnvironmentData``
        """
        return self.__TheEnvironment
