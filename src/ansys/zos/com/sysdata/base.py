"""Common system explorer data wrappers."""

import abc

from ..utilities.com import raise_if_disconnected
from .materials import MaterialCatalogs
from .wavelength import SystemWavelengths


class SystemData(abc.ABC):
    """Base class for wrapped system explorer data."""

    def __init__(self, TheSystemData):
        """Construct from the underlying `SystemData`."""
        self.__TheData = TheSystemData
        self.__materials = MaterialCatalogs(self.TheData.MaterialCatalogs)
        self.__wavelengths = SystemWavelengths(self.TheData.Wavelengths)

    def __str__(self) -> str:
        """Make a string representation of the system explorer data."""
        s = "System Explorer Data:\n\n"
        data = (self.material_catalogs, self.wavelengths)
        s += "\n\n".join((str(d) for d in data))
        return s

    @property
    def material_catalogs(self) -> MaterialCatalogs:
        """Get the material catalogs object."""
        return self.__materials

    @property
    def wavelengths(self) -> SystemWavelengths:
        """Get the system wavelengths object."""
        return self.__wavelengths

    @property
    @raise_if_disconnected
    def TheData(self):
        """The underlying system data object.

        Type: ``ZOSAPI.SystemData.ISystemData``
        """
        return self.__TheData
