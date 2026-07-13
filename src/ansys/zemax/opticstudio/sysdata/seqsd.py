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
        """Construct from the underlying `SystemData`."""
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
