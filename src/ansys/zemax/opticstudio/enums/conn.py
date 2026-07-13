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
        """Check whether this license type is supported by `license`.

        Parameters
        ----------
        license : :class:`.LicenseType`
            Required license level.

        Returns
        -------
        flag : bool
            Flag indicating whether this license matches or exceeds required `license` level.
        """
        rank = self.rank
        try:
            return rank.index(self) >= rank.index(license)
        except ValueError:
            return False
