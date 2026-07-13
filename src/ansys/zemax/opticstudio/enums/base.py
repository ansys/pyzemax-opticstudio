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

"""Base enum types providing common functionality."""

from enum import Enum
from typing import Any, Mapping

from ..versioning import AZOSVersion


class VersionedEnum(Enum):
    """Version-aware enum."""

    @staticmethod
    def get_version_constraints() -> Mapping[str, tuple[AZOSVersion | str | None, Any | str | None]]:
        """Retrieve a map of enum member names to their minimum required AZOS versions."""
        return {}

    def verify_version(self):
        """Verify that this enum member satisfies its AZOS version constraints (if any)."""
        from ..launcher import get_zos
        from .conn import LicenseType  # cannot import at module level due to circular import

        if requirements := self.get_version_constraints().get(self.name):
            req_ver, req_license = requirements
            if isinstance(req_ver, str):
                req_ver = AZOSVersion(req_ver)
            if isinstance(req_license, str):
                req_license = LicenseType[req_license]

            zos = get_zos()
            if req_ver is not None:
                act_ver = zos.version
                if act_ver < req_ver:
                    raise RuntimeError(
                        f"{self.name} requires {req_ver} or higher, but the " f"current version is {act_ver}"
                    )
            if req_license is not None:
                act_license = zos.license_type
                if not act_license.is_sufficient_for(req_license):
                    raise RuntimeError(
                        f"{self.name} requires {req_license} or greater, but the "
                        f"current license type is {act_license}"
                    )
