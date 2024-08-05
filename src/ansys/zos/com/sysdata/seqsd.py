"""System explorer data wrappers for sequential mode."""

from .aperture import SystemAperture
from .base import SystemData
from .field import SystemFields
from .units import SystemUnits


class SeqSystemData(SystemData):
    """Sequential mode specific system explorer wrapper."""

    def __init__(self, TheSystemData, opsys):
        """Construct from the underlying `SystemData`."""
        super().__init__(TheSystemData, opsys)
        self.__fields = SystemFields(self.TheData.Fields)
        self.__aperture = SystemAperture(self.TheData.Aperture)
        self.__units = SystemUnits(self.TheData.Units)

    def __str__(self) -> str:
        """Make a string representation of the sequential system explorer data."""
        s = super().__str__() + "\n\n"
        data = (self.aperture, self.fields, self.units)
        s += "\n\n".join((str(d) for d in data))
        return s

    @property
    def aperture(self) -> SystemAperture:
        """Get the system aperture object."""
        return self.__aperture

    @property
    def fields(self) -> SystemFields:
        """Get the system fields object."""
        return self.__fields

    @property
    def units(self) -> SystemUnits:
        """Get the system units object."""
        return self.__units
