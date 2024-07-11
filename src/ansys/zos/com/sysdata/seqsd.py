"""System explorer data wrappers for sequential mode."""

from .base import SystemData
from .field import SystemFields


class SeqSystemData(SystemData):
    """Sequential mode specific system explorer wrapper."""

    def __init__(self, TheSystemData):
        """Construct from the underlying `SystemData`."""
        super().__init__(TheSystemData)
        self.__fields = SystemFields(self.TheData.Fields)

    @property
    def fields(self) -> SystemFields:
        """Get the system fields object."""
        return self.__fields
