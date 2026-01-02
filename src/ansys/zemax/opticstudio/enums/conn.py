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
