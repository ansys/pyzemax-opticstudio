"""System explorer data wrappers for sequential mode."""

from .aperture import SystemAperture
from .base import SystemData
from .field import SystemFields


class SeqSystemData(SystemData):
    """Sequential mode specific system explorer wrapper."""

    def __init__(self, TheSystemData, opsys):
        """Construct from the underlying `SystemData`."""
        super().__init__(TheSystemData, opsys)
        self.__fields = SystemFields(self.TheData.Fields, self)
        self.__aperture = SystemAperture(self.TheData.Aperture, self)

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
    def is_afocal(self) -> bool:
        """Whether the system is in afocal imaging mode."""
        return bool(self.aperture.TheAperture.AFocalImageSpace)
