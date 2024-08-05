"""System explorer data wrappers for non-sequential mode."""

from .base import SystemData


class NsqSystemData(SystemData):
    """Non-sequential mode specific system explorer wrapper."""

    def __init__(self, TheSystemData, opsys):
        """Construct from the underlying `SystemData`."""
        super().__init__(TheSystemData, opsys)
