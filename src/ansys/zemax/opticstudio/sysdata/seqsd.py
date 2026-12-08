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

"""System explorer data wrappers for sequential mode."""

from typing import TYPE_CHECKING, cast

from .aperture import SystemAperture
from .base import SystemData
from .field import SystemFields
from .polarization import SeqSystemPolarization
from .rayaiming import SystemRayAimingSettings

if TYPE_CHECKING:
    from ..opsys.seq import SeqSystem


class SeqSystemData(SystemData):
    """Sequential mode specific system explorer wrapper."""

    def __init__(self, TheSystemData, opsys: "SeqSystem"):
        """Initialize from the underlying ``SystemData``."""
        super().__init__(TheSystemData, opsys)
        self.__fields = SystemFields(self.TheData.Fields, self)
        self.__aperture = SystemAperture(self.TheData.Aperture, self)
        self.__ray_aiming = SystemRayAimingSettings(self.TheData.RayAiming, self)
        self._polarization.__class__ = SeqSystemPolarization

    def __str__(self) -> str:
        """Make a string representation of the sequential system explorer data."""
        s = super().__str__() + "\n\n"
        data = (self.aperture, self.fields, self.ray_aiming)
        s += "\n\n".join((str(d) for d in data))
        return s

    @property
    def aperture(self) -> SystemAperture:
        """Get the system aperture object."""
        return self.__aperture

    @property
    def fields(self) -> SystemFields:
        """Get the system fields object."""
        return self.__fields

    @property
    def opsys(self) -> "SeqSystem":
        """The :class:`.SeqSystem` which owns this system data object."""
        return super().opsys  # pyright: ignore[reportReturnType]

    @property
    def polarization(self) -> SeqSystemPolarization:
        """Get the system polarization object."""
        return cast(SeqSystemPolarization, self._polarization)

    @property
    def ray_aiming(self) -> SystemRayAimingSettings:
        """Get the system ray aiming settings object."""
        return self.__ray_aiming

    @property
    def is_afocal(self) -> bool:
        """Whether the system is in afocal imaging mode."""
        return bool(self.aperture.TheAperture.AFocalImageSpace)

    @is_afocal.setter
    def is_afocal(self, value: bool):
        self.aperture.TheAperture.AFocalImageSpace = bool(value)
