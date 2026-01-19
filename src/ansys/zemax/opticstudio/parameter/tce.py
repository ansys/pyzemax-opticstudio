"""Thermal coefficient of expansion parameter classes."""

from .. import Unit
from .base import QuantityParameter


# TODO (sjr) Define the available solve types for this class
class TCEParameter(QuantityParameter):
    """A thermal coefficient of expansion parameter type."""

    _name = "TCE"

    def __init__(self, *args, **kwargs):
        """Initialize a TCEParameter instance."""
        super().__init__(Unit("1/MK"), *args, **kwargs)
