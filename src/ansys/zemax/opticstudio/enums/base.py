"""Base enum types providing common functionality."""

from enum import Enum

from ..versioning import AZOSVersion


class VersionedEnum(Enum):
    """Version-aware enum."""

    @staticmethod
    def get_version_constraints() -> dict[str, str]:
        """Retrieve a map of enum member names to their minimum required AZOS versions."""
        return {}

    def verify_version(self):
        """Verify that this enum member satisfies its AZOS version constraints (if any)."""
        from ..launcher import get_zos

        if req_ver := self.get_version_constraints().get(self.name):
            req_ver = AZOSVersion(req_ver)
            act_ver = get_zos().version
            if act_ver < req_ver:
                raise RuntimeError(
                    f"{self.name} requires {req_ver} or higher, but the "
                    f"current version is {act_ver}"
                )
