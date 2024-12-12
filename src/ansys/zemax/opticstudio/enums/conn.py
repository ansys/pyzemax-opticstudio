"""Enums for PyZemax session status."""

from enum import Enum, auto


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
