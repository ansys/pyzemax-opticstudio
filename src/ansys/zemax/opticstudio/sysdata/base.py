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
        """Initialize from the underlying ``SystemData``."""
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
