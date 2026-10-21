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

"""Enums for PyZemax session status."""

from enum import Enum, auto

from ..utilities.misc import classproperty


class ZOSConnectionType(Enum):
    """Mode of connection to OpticStudio."""

    NotConnected = 0
    Standalone = 1
    Interactive = 2


class LicenseType(Enum):
    """Type or status of OpticStudio license."""

    Unknown = 0
    KeyNotWorking = auto()
    NewLicenseNeeded = auto()
    StandardEdition = auto()
    ProfessionalEdition = auto()
    PremiumEdition = auto()
    TooManyInstances = auto()
    NotAuthorized = auto()
    KeyNotFound = auto()
    KeyExpired = auto()
    Timeout = auto()
    InstanceConflict = auto()
    OpticsViewer = auto()
    OpticStudioHPCEdition = auto()
    EnterpriseEdition = auto()
    StudentEdition = auto()

    @classproperty
    def rank(cls):
        """Ascending priority order of license types."""
        return (
            cls.StudentEdition,
            cls.StandardEdition,
            cls.ProfessionalEdition,
            cls.PremiumEdition,
            cls.EnterpriseEdition,
            cls.OpticStudioHPCEdition,
        )

    def is_sufficient_for(self, license: "LicenseType") -> bool:
        """Check whether this license type is supported by ``license``.

        Parameters
        ----------
        license : :class:`.LicenseType`
            Required license level.

        Returns
        -------
        flag : bool
            Flag indicating whether this license matches or exceeds required ``license`` level.
        """
        rank = self.rank
        try:
            return rank.index(self) >= rank.index(license)
        except ValueError:
            return False
