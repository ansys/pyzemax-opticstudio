"""System explorer data wrappers for non-sequential mode."""

from typing import TYPE_CHECKING

from .base import SystemData
from .namedfilters import SystemNamedFilters

if TYPE_CHECKING:
    from ..opsys.nsc import NscSystem


class NscSystemData(SystemData):
    """Non-sequential mode specific system explorer wrapper."""

    def __init__(self, TheSystemData, opsys: "NscSystem"):
        """Construct from the underlying `SystemData`."""
        super().__init__(TheSystemData, opsys)
        self.__named_filters = SystemNamedFilters(self.TheData.NamedFiltersData, self)

    def __str__(self) -> str:
        """Make a string representation of the non-sequential system explorer data."""
        s = super().__str__() + "\n\n"
        data = (self.named_filters,)
        s += "\n\n".join((str(d) for d in data))
        return s

    @property
    def named_filters(self) -> SystemNamedFilters:
        """The system named filters object."""
        return self.__named_filters

    @property
    def opsys(self) -> "NscSystem":
        """The :class:`.NscSystem` which owns this system data object."""
        return super().opsys  # pyright: ignore[reportReturnType]
