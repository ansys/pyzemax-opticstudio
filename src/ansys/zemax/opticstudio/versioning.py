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

"""Useful version related handling for Ansys Zemax OpticStudio version number formats."""

from __future__ import annotations

from dataclasses import astuple, dataclass
from datetime import date
from functools import total_ordering
import re
from typing import Literal

_VERSION_PATTERN = r"""
    (?P<epoch>\d+)
    \s*
    r(?P<major>\d+)
    (\.(?P<patch>\d{2}))?
    \s*
    (?P<pre>
        (?P<spec>alpha|beta)
        \s*
        (?P<date>\d{4}-\d{2}-\d{2})
    )?
"""

VERSION_PATTERN = _VERSION_PATTERN
"""
A string containing the regular expression used to match valid Ansys Zemax OpticStudio versions.

The pattern is not anchored at either end, enabling it to be embedded in larger regular
expressions. The expression should be compiled with the ``re.VERBOSE`` and ``re.IGNORECASE``
flags set.
"""


# The minimum and maximum supported OpticStudio versions for this release of PyZemax. These should be updated
# as needed when new versions of OpticStudio / PyZemax are released.
_SUPPORTED_AZOS_MIN_VERSION_STR = "25R1"
_SUPPORTED_AZOS_MAX_VERSION_STR = "27R1"


@total_ordering
@dataclass(frozen=True)
class VersionInfo:
    """Version number data for an Ansys Zemax OpticStudio application.

    Versions are ordered by release year, major release, and patch, followed by
    pre-release stage (ALPHA before BETA) and build date. Pre-releases sort before
    the corresponding full release.
    """

    epoch: int
    """Release year of the OpticStudio version."""
    major: int
    """Major release number of the OpticStudio version."""
    patch: int
    """Patch release number of the OpticStudio version."""
    pre: tuple[Literal["ALPHA", "BETA"], date] | tuple
    """Pre-release information of the OpticStudio version, if any."""

    def __lt__(self, other: VersionInfo) -> bool:
        """Whether this version evaluates to less than another version."""
        if other.__class__ is not self.__class__:
            return NotImplemented

        return (self.epoch, self.major, self.patch, not self.pre, self.pre) < (
            other.epoch,
            other.major,
            other.patch,
            not other.pre,
            other.pre,
        )

    def __str__(self) -> str:
        """Make a string representation of the version info."""
        vstr = f"{self.epoch} R{self.major}.{self.patch:0>2d}"
        if self.pre:
            spec, bdate = self.pre
            vstr += f" {spec.upper()} {bdate}"
        return vstr


class AZOSVersion:
    """Class handling Ansys Zemax OpticStudio application version numbers.

    Instances of this class are comparison aware and can be compared and sorted
    using the standard Python interfaces.
    """

    _pattern = re.compile(
        r"^\s*(ansys \s zemax \s opticstudio)?\s*" + VERSION_PATTERN + r"\s*$",
        re.VERBOSE | re.IGNORECASE,
    )

    def __init__(self, version: str):
        """Initialize the version object."""
        match = self._pattern.search(version)
        if not match:
            raise ValueError(
                f"Invalid formatting for specified version string: '{version}'. See "
                "zmx.versioning.VERSION_PATTERN for the regular expression used to "
                "match valid Ansys Zemax OpticStudio version strings."
            )

        epoch_str = match.group("epoch")
        epoch = int(("20" + epoch_str) if len(epoch_str) == 2 else epoch_str)
        major = int(match.group("major"))
        patch = int(match.group("patch")) if match.group("patch") else 0
        if match.group("pre"):
            spec = match.group("spec")
            yyyy, mm, dd = match.group("date").split("-")
            pre = (spec.upper(), date(int(yyyy), int(mm), int(dd)))
        else:
            pre = ()

        self.__version = VersionInfo(
            epoch=epoch,
            major=major,
            patch=patch,
            pre=pre,
        )

    def __repr__(self) -> str:
        """Make a representation of the version showing the internal state."""
        return f"<AZOSVersion('{self.info}')>"

    def __str__(self) -> str:
        """Make a string representation of the OpticStudio application version."""
        return "Ansys Zemax OpticStudio " + str(self.info)

    def __hash__(self) -> int:
        """Return the hash value for the version object."""
        return hash(astuple(self.info))

    def __lt__(self, other: AZOSVersion) -> bool:
        """Whether this version evaluates to less than another version."""
        if not isinstance(other, AZOSVersion):
            return NotImplemented

        return self.info < other.info

    def __le__(self, other: AZOSVersion) -> bool:
        """Whether this version evaluates to less than or equal to another version."""
        if not isinstance(other, AZOSVersion):
            return NotImplemented

        return self.info <= other.info

    def __eq__(self, other) -> bool:
        """Whether this version evaluates equal to another version."""
        if not isinstance(other, AZOSVersion):
            return NotImplemented

        return self.info == other.info

    def __ge__(self, other: AZOSVersion) -> bool:
        """Whether this version evaluates to greater than another version."""
        if not isinstance(other, AZOSVersion):
            return NotImplemented

        return self.info >= other.info

    def __gt__(self, other: AZOSVersion) -> bool:
        """Whether this version evaluates to greater than or equal to another version."""
        if not isinstance(other, AZOSVersion):
            return NotImplemented

        return self.info > other.info

    @property
    def info(self) -> VersionInfo:
        """The version data as a simple dataclass instance."""
        return self.__version

    @property
    def epoch(self) -> int:
        """The release year.

        >>> AZOSVersion("25R1").epoch
        2025
        """
        return self.info.epoch

    @property
    def major(self) -> int:
        """The major version number of the release.

        >>> AZOSVersion("24R2.01").major
        2
        """
        return self.info.major

    @property
    def patch(self) -> int:
        """The patch / service pack number of the release.

        >>> AZOSVersion("25R1.01").patch
        1
        """
        return self.info.patch

    @property
    def service_pack(self) -> int:
        """The patch / service pack number of the release.

        >>> AZOSVersion("25R1.01").patch
        1
        """
        return self.patch

    @property
    def pre_spec(self) -> Literal["ALPHA", "BETA"] | None:
        """The pre-release specification of the version.

        >>> AZOSVersion("25R2 ALPHA 2025-03-01").pre_spec
        'ALPHA'
        """
        return self.info.pre[0] if self.info.pre else None

    @property
    def pre_build_date(self) -> date | None:
        """The pre-release build date of the version.

        >>> AZOSVersion("25R2 BETA 2025-04-05").pre_build_date
        date(2025, 4, 5)
        """
        return self.info.pre[1] if self.info.pre else None

    @property
    def base_version(self) -> str:
        """The base version of the version as a string.

        >>> AZOSVersion("27R1 ALPHA 2026-12-12").base_version
        '27R1.00'
        """
        return str(self.info).split(" ")[0]

    @property
    def is_prerelease(self) -> bool:
        """Whether the version is a pre-release.

        >>> AZOSVersion("25R1.01").is_prerelease
        False
        >>> AZOSVersion("26R2 BETA 2026-02-18").is_prerelease
        True
        """
        return bool(self.info.pre)

    @property
    def is_stable(self) -> bool:
        """Whether the version is a stable (non pre-release) version.

        >>> AZOSVersion("25R1.01").is_stable
        True
        >>> AZOSVersion("26R2 BETA 2026-02-18").is_stable
        False
        """
        return not self.is_prerelease


SUPPORTED_OPTICSTUDIO_MIN = AZOSVersion(_SUPPORTED_AZOS_MIN_VERSION_STR)
"""Inclusive minimum OpticStudio version supported by this PyZemax release."""


SUPPORTED_OPTICSTUDIO_MAX = AZOSVersion(_SUPPORTED_AZOS_MAX_VERSION_STR)
"""Inclusive maximum OpticStudio version supported by this PyZemax release."""


def get_supported_opticstudio_version_range() -> tuple[AZOSVersion, AZOSVersion]:
    """Return the inclusive OpticStudio version window supported by this PyZemax release.

    Returns
    -------
    tuple[:class:`.AZOSVersion`, :class:`.AZOSVersion`]
        The first element is the minimum supported version, and the second element is the maximum supported version.
    """
    return SUPPORTED_OPTICSTUDIO_MIN, SUPPORTED_OPTICSTUDIO_MAX


def is_supported_opticstudio_version(version: AZOSVersion) -> bool:
    """Whether ``version`` lies within the supported OpticStudio version window.

    Parameters
    ----------
    version : :class:`.AZOSVersion`
        The OpticStudio version to check.

    Returns
    -------
    bool
        True if the version is within the supported range, False otherwise.
    """
    min_version, max_version = get_supported_opticstudio_version_range()
    return min_version <= version <= max_version


def get_unsupported_opticstudio_version_warning(version: AZOSVersion) -> str:
    """Build the warning message for an out-of-window OpticStudio version.

    Parameters
    ----------
    version : :class:`.AZOSVersion`
        The OpticStudio version that is out of the supported range.

    Returns
    -------
    str
        A warning message indicating that the specified version is not officially supported.
    """
    from . import __version__

    min_version, max_version = get_supported_opticstudio_version_range()
    msg = (
        f"This PyZemax release ({__version__}) officially supports Ansys Zemax OpticStudio versions from "
        f"'{min_version.info}' to '{max_version.info}', inclusive. The connected application version "
        f"is '{version.info}', which lies outside this supported window. The connection will remain "
        "open, but some features may not work as expected and official support will not be provided "
        "for any issues that may arise from using this version of OpticStudio with this release of PyZemax."
    )
    if version < min_version:
        msg += (
            "\n\nConsider upgrading your OpticStudio application to a supported version to ensure the "
            "best experience with this release of PyZemax."
        )
    else:
        msg += (
            "\n\nConsider upgrading your PyZemax installation to a newer release, if available, that supports "
            "this version of OpticStudio to ensure the best experience."
        )
    return msg
