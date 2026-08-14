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

"""Common system explorer data wrappers."""

import abc
from typing import TYPE_CHECKING, Union
import weakref

from ..utilities.misc import PrintableBase
from ..utilities.net import raise_if_disconnected, raise_if_owner_destroyed
from .environment import SystemEnvironment
from .files import SystemFiles
from .materials import MaterialCatalogs
from .notes import SystemNotes
from .polarization import BaseSystemPolarization
from .units import SystemUnits
from .wavelength import SystemWavelengths

if TYPE_CHECKING:
    from ..opsys import NscSystem, SeqSystem


class SystemData(abc.ABC, PrintableBase):
    """Base class for wrapped system explorer data."""

    def __init__(self, TheSystemData, opsys: Union["NscSystem", "SeqSystem"]):
        """Construct from the underlying `SystemData`."""
        self.__opsys = weakref.ref(opsys)

        self.__TheData = TheSystemData
        self.__environment = SystemEnvironment(self.TheData.Environment, self)
        self.__materials = MaterialCatalogs(self.TheData.MaterialCatalogs, self)
        self.__notes = SystemNotes(self.TheData.TitleNotes, self)
        self._polarization = BaseSystemPolarization(self.TheData.Polarization, self)
        self.__wavelengths = SystemWavelengths(self.TheData.Wavelengths, self)
        self.__units = SystemUnits(self.TheData.Units, self)
        self.__files = SystemFiles(self.TheData.Files, self)

    def __str__(self) -> str:
        """Make a string representation of the system explorer data."""
        s = "System Explorer Data:\n\n"
        data = (
            self.notes,
            self.environment,
            self.units,
            self.material_catalogs,
            self.wavelengths,
            self.polarization,
            self.files,
        )
        s += "\n\n".join((str(d) for d in data))
        return s

    @property
    def environment(self) -> SystemEnvironment:
        """Get the system environment object."""
        return self.__environment

    @property
    def material_catalogs(self) -> MaterialCatalogs:
        """Get the material catalogs object."""
        return self.__materials

    @property
    def notes(self) -> SystemNotes:
        """Get the system notes object."""
        return self.__notes

    @property
    @raise_if_owner_destroyed("system", "data")
    def opsys(self) -> Union["NscSystem", "SeqSystem"]:
        """The :class:`.OpticalSystem` which owns this system data object."""
        return self.__opsys()  # pyright: ignore[reportReturnType]

    @property
    def polarization(self) -> BaseSystemPolarization:
        """Get the system polarization object."""
        return self._polarization

    @property
    def wavelengths(self) -> SystemWavelengths:
        """Get the system wavelengths object."""
        return self.__wavelengths

    @property
    def units(self) -> SystemUnits:
        """Get the system units object."""
        return self.__units

    @property
    def files(self) -> SystemFiles:
        """Get the system files object."""
        return self.__files

    @property
    @raise_if_disconnected
    def TheData(self):
        """The underlying system data object.

        Type: ``ZOSAPI.SystemData.ISystemData``
        """
        return self.__TheData
