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
        """Initialize from the underlying ``SystemData``."""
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
