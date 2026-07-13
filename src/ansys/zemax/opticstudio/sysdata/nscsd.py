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

"""System explorer data wrappers for non-sequential mode."""

from typing import TYPE_CHECKING

from .base import SystemData
from .namedfilters import SystemNamedFilters
from .nscsettings import SystemNSCSettings

if TYPE_CHECKING:
    from ..opsys.nsc import NscSystem


class NscSystemData(SystemData):
    """Non-sequential mode specific system explorer wrapper."""

    def __init__(self, TheSystemData, opsys: "NscSystem"):
        """Construct from the underlying `SystemData`."""
        super().__init__(TheSystemData, opsys)
        self.__nsc_settings = SystemNSCSettings(self.TheData.NonSequentialData, self)
        self.__named_filters = SystemNamedFilters(self.TheData.NamedFiltersData, self)

    def __str__(self) -> str:
        """Make a string representation of the non-sequential system explorer data."""
        s = super().__str__() + "\n\n"
        data = (self.nsc_settings, self.named_filters)
        s += "\n\n".join((str(d) for d in data))
        return s

    @property
    def named_filters(self) -> SystemNamedFilters:
        """The system named filters object."""
        return self.__named_filters

    @property
    def nsc_settings(self) -> SystemNSCSettings:
        """The system non-sequential mode settings object."""
        return self.__nsc_settings

    @property
    def opsys(self) -> "NscSystem":
        """The :class:`.NscSystem` which owns this system data object."""
        return super().opsys  # pyright: ignore[reportReturnType]
