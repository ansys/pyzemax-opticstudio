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

"""Base enum types providing common functionality."""

from enum import Enum
from typing import Any, Mapping

from ..versioning import AZOSVersion


class VersionedEnum(Enum):
    """Version-aware enum."""

    @staticmethod
    def get_version_constraints() -> Mapping[str, tuple[AZOSVersion | str | None, Any | str | None]]:
        """Retrieve a map of enum member names to their minimum required AZOS versions.

        Returns
        -------
        out : Mapping[str, tuple[:class:`.AZOSVersion` | str | None, Any | str | None]]
            A dictionary mapping enum member names to their version and license requirements.
        """
        return {}

    def verify_version(self):
        """Verify that this enum member satisfies its AZOS version constraints (if any).

        Raises
        ------
        RuntimeError
            If the enum member does not satisfy its AZOS version or license constraints.
        """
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
