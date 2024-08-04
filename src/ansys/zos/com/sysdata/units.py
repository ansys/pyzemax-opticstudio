"""System explorer units data classes."""

from .. import Unit
from ..utilities.com import raise_if_disconnected


class SystemUnits:
    """A wrapper around the system explorer units data."""

    def __init__(self, TheUnits):
        """Construct the system units data wrapper."""
        self.__TheUnits = TheUnits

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

        ZSU = _SESSION.ZOSAPI.SystemData.ZemaxSystemUnits
        # TODO (sjr) Do we need to run the Scale Lens tool after setting this?
        match value:
            case Unit("mm"):
                self.TheUnits.LensUnits = ZSU.Millimeters
            case Unit("cm"):
                self.TheUnits.LensUnits = ZSU.Centimeters
            case Unit("in"):
                self.TheUnits.LensUnits = ZSU.Inches
            case Unit("m"):
                self.TheUnits.LensUnits = ZSU.Meters
            case _:
                raise ValueError(
                    f"Invalid value '{value}' for lens units, must be one of: "
                    "(mm, cm, inches, meters)"
                )

    @property
    @raise_if_disconnected
    def TheUnits(self):
        """A reference to the underlying units data object.

        Type: ``ZOSAPI.SystemData.ISDUnitsData``
        """
        return self.__TheUnits
