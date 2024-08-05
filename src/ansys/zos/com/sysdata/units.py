"""System explorer units data classes."""

import logging
import weakref

from .. import Unit, ureg
from ..utilities.com import raise_if_disconnected, raise_if_owner_destroyed
from ..utilities.refs import get_owning_opsys

logger = logging.getLogger(__name__)


class SystemUnits:
    """A wrapper around the system explorer units data."""

    def __init__(self, TheUnits, owner):
        """Construct the system units data wrapper."""
        self.__TheUnits = TheUnits
        self.__owner = weakref.ref(owner)

    def __str__(self) -> str:
        """Make a string representation of the system units data."""
        return f"""Units data
    Lens Units : {self.lens_units:~P}"""

    @property
    def lens_units(self) -> Unit:
        """Get and set the system lens units."""
        from .. import _SESSION

        ZSU = _SESSION.ZOSAPI.SystemData.ZemaxSystemUnits
        match self.TheUnits.LensUnits:
            case ZSU.Millimeters:
                return Unit("mm")
            case ZSU.Centimeters:
                return Unit("cm")
            case ZSU.Inches:
                return Unit("in")
            case ZSU.Meters:
                return Unit("m")

        return Unit("mm")

    @lens_units.setter
    def lens_units(self, value: Unit | str):
        from .. import _SESSION

        if isinstance(value, str):
            value = Unit(value)

        opsys_name = get_owning_opsys(self).name
        if value == self.lens_units:
            logger.warn("System '%s' already has lens units '%s'", opsys_name, value)

        ZSU = _SESSION.ZOSAPI.SystemData.ZemaxSystemUnits
        # TODO (sjr) Do we need to run the Scale Lens tool after setting this?
        match value:
            case ureg.mm:
                self.TheUnits.LensUnits = ZSU.Millimeters
            case ureg.cm:
                self.TheUnits.LensUnits = ZSU.Centimeters
            case ureg.inch:
                self.TheUnits.LensUnits = ZSU.Inches
            case ureg.m:
                self.TheUnits.LensUnits = ZSU.Meters
            case _:
                raise ValueError(
                    f"Invalid value '{value}' for lens units, must be one of: "
                    "(mm, cm, inches, meters)"
                )

        logger.info("System '%s' is now using lens units: %s", opsys_name, self.lens_units)

    @property
    @raise_if_owner_destroyed("system data", "units data")
    def owner(self):
        """The :class:`.SystemData` which owns this units data object."""
        return self.__owner()

    @property
    @raise_if_disconnected
    def TheUnits(self):
        """A reference to the underlying units data object.

        Type: ``ZOSAPI.SystemData.ISDUnitsData``
        """
        return self.__TheUnits
