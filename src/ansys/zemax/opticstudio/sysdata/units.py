"""System explorer units data classes."""

import logging
from typing import TYPE_CHECKING
import weakref

from pint.facets.plain import PlainUnit

from .. import Unit, ureg
from ..utilities.misc import PrintableBase
from ..utilities.net import get_zosapi_symbol, raise_if_disconnected, raise_if_owner_destroyed
from ..utilities.refs import get_owning_opsys

if TYPE_CHECKING:
    from .base import SystemData

logger = logging.getLogger(__name__)


class SystemUnits(PrintableBase):
    """A wrapper around the system explorer units data."""

    def __init__(self, TheUnits, owner: "SystemData"):
        """Construct the system units data wrapper."""
        self.__TheUnits = TheUnits
        self.__owner = weakref.ref(owner)

    def __str__(self) -> str:
        """Make a string representation of the system units data."""
        return f"""Units data
    Lens Units : {self.lens_units:~P}"""

    @property
    def afocal_units(self) -> PlainUnit:
        """Get and set the afocal imaging mode units."""
        opsys = get_owning_opsys(self)
        if not getattr(opsys.system_data, "is_afocal", False):
            logger.warning("System '%s' is not in afocal imaging mode.", opsys.name)

        ZAU = get_zosapi_symbol("SystemData.ZemaxAfocalModeUnits")
        match self.TheUnits.AfocalModeUnits:
            case ZAU.Microradians:
                return Unit("urad")
            case ZAU.Milliradians:
                return Unit("mrad")
            case ZAU.Radians:
                return Unit("rad")
            case ZAU.ArcSeconds:
                return Unit("arcsec")
            case ZAU.ArcMinutes:
                return Unit("arcmin")
            case ZAU.Degrees:
                return Unit("deg")

        return Unit("urad")

    @afocal_units.setter
    def afocal_units(self, value: PlainUnit | str):
        opsys = get_owning_opsys(self)
        if not getattr(opsys.system_data, "is_afocal", False):
            logger.warning("System '%s' is not in afocal imaging mode.", opsys.name)

        if isinstance(value, str):
            value = Unit(value)

        if value == self.afocal_units:
            logger.warning("System '%s' already has afocal mode units '%s'", opsys.name, value)

        ZAU = get_zosapi_symbol("SystemData.ZemaxAfocalModeUnits")
        match value:
            case ureg.urad:
                self.TheUnits.AfocalModeUnits = ZAU.Microradians
            case ureg.mrad:
                self.TheUnits.AfocalModeUnits = ZAU.Milliradians
            case ureg.rad:
                self.TheUnits.AfocalModeUnits = ZAU.Radians
            case ureg.arcsec:
                self.TheUnits.AfocalModeUnits = ZAU.ArcSeconds
            case ureg.arcmin:
                self.TheUnits.AfocalModeUnits = ZAU.ArcMinutes
            case ureg.degrees:
                self.TheUnits.AfocalModeUnits = ZAU.Degrees
            case _:
                raise ValueError(
                    f"Invalid value '{value}' for afocal mode units, must be one of: "
                    "(urad, mrad, rad, arcsec, arcmin, deg)"
                )

        logger.info("System '%s' is now using afocal mode units: %s", opsys.name, self.lens_units)

    @property
    def lens_units(self) -> PlainUnit:
        """Get and set the system lens units."""
        ZSU = get_zosapi_symbol("SystemData.ZemaxSystemUnits")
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
    def lens_units(self, value: PlainUnit | str):
        if isinstance(value, str):
            value = Unit(value)

        opsys_name = get_owning_opsys(self).name
        if value == self.lens_units:
            logger.warning("System '%s' already has lens units '%s'", opsys_name, value)

        ZSU = get_zosapi_symbol("SystemData.ZemaxSystemUnits")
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
                raise ValueError(f"Invalid value '{value}' for lens units, must be one of: " "(mm, cm, inches, meters)")

        logger.info("System '%s' is now using lens units: %s", opsys_name, self.lens_units)

    @property
    def mtf_units(self) -> PlainUnit:
        """Get and set the system MTF units."""
        # Check if the optical system is in afocal imaging mode (set False as
        # default here as non-seq systems do not have this property)
        if getattr(get_owning_opsys(self).system_data, "is_afocal", False):
            return 1 / self.afocal_units

        ZMU = get_zosapi_symbol("SystemData.ZemaxMTFUnits")
        match self.TheUnits.MTFUnits:
            case ZMU.CyclesPerMillimeter:
                return Unit("1/mm")
            case ZMU.CyclesPerMilliradian:
                return Unit("1/mrad")

        return Unit("1/mm")

    @mtf_units.setter
    def mtf_units(self, value: PlainUnit | str):
        opsys = get_owning_opsys(self)
        if getattr(opsys.system_data, "is_afocal", False):
            logger.error(
                "Cannot set MTF units when system is in afocal imaging mode. The MTF "
                "units will always be the inverse of afocal_units, i.e: %s",
                self.mtf_units,
            )
        else:
            if isinstance(value, str):
                # In pint "cycles" translates to "turns" which has units of radians,
                # that's not what we want here as it is a spatial frequency with units
                # of 1/<length> that we need. So if given str has cycles prefix, remove it.
                value = Unit(value.removeprefix("cycles"))

            opsys_name = opsys.name
            if value == self.mtf_units:
                logger.warning("System '%s' already has MTF units '%s'", opsys_name, value)

            ZMU = get_zosapi_symbol("SystemData.ZemaxMTFUnits")
            match str(value):
                case "1/mm":
                    self.TheUnits.MTFUnits = ZMU.CyclesPerMillimeter
                case "1/mrad":
                    self.TheUnits.MTFUnits = ZMU.CyclesPerMilliradian
                case _:
                    raise ValueError(
                        f"Invalid value '{value}' for MTF units, must be one of: "
                        "(1/mm, 1/mrad) or (cycles/mm, cycles/mrad)"
                    )

            logger.info("System '%s' is now using MTF units: %s", opsys_name, self.mtf_units)

    @property
    def source_units(self) -> PlainUnit:
        """Get and set the system source units."""
        prefix = _match_unit_prefix(self.TheUnits.SourceUnitPrefix)

        ZSU = get_zosapi_symbol("SystemData.ZemaxSourceUnits")
        match self.TheUnits.SourceUnits:
            case ZSU.Watts:
                return Unit(f"{prefix}W")
            case ZSU.Lumens:
                return Unit(f"{prefix}lumen")
            case ZSU.Joules:
                return Unit(f"{prefix}J")

        return Unit(f"{prefix}W")

    @source_units.setter
    def source_units(self, value: PlainUnit | str):
        if isinstance(value, str):
            value = Unit(value)

        opsys_name = get_owning_opsys(self).name
        if value == self.lens_units:
            logger.warning("System '%s' already has source units '%s'", opsys_name, value)

        self.TheUnits.SourceUnitPrefix = _parse_unit_prefix(value)

        ZSU = get_zosapi_symbol("SystemData.ZemaxSourceUnits")
        sv = str(value).casefold()
        if "watt" in sv:
            self.TheUnits.SourceUnits = ZSU.Watts
        elif "lumen" in sv:
            self.TheUnits.SourceUnits = ZSU.Lumens
        elif "joule" in sv:
            self.TheUnits.SourceUnits = ZSU.Joules
        else:
            raise ValueError(
                f"Invalid value '{value}' for source units, must be one of: "
                "Watts, Lumens, or Joules (or any of these with a valid prefix)"
            )

        logger.info("System '%s' is now using source units: %s", opsys_name, self.source_units)

    @property
    @raise_if_owner_destroyed("system data", "units data")
    def owner(self) -> "SystemData":
        """The :class:`.SystemData` which owns this units data object."""
        return self.__owner()  # pyright: ignore[reportReturnType]

    @property
    @raise_if_disconnected
    def TheUnits(self):
        """A reference to the underlying units data object.

        Type: ``ZOSAPI.SystemData.ISDUnitsData``
        """
        return self.__TheUnits


def _match_unit_prefix(ThePrefix):
    ZUP = get_zosapi_symbol("SystemData.ZemaxUnitPrefix")
    match ThePrefix:
        case ZUP.Femto:
            return "f"
        case ZUP.Pico:
            return "p"
        case ZUP.Nano:
            return "n"
        case ZUP.Micro:
            return "u"
        case ZUP.Milli:
            return "m"
        case ZUP.Kilo:
            return "k"
        case ZUP.Mega:
            return "M"
        case ZUP.Giga:
            return "G"
        case ZUP.Tera:
            return "T"
        case _:
            return ""


def _parse_unit_prefix(unit: PlainUnit):
    ZUP = get_zosapi_symbol("SystemData.ZemaxUnitPrefix")
    us = str(unit).casefold()
    if us.startswith("femto"):
        return ZUP.Femto
    if us.startswith("pico"):
        return ZUP.Pico
    if us.startswith("nano"):
        return ZUP.Nano
    if us.startswith("micro"):
        return ZUP.Micro
    if us.startswith("milli"):
        return ZUP.Milli
    if us.startswith("kilo"):
        return ZUP.Kilo
    if us.startswith("mega"):
        return ZUP.Mega
    if us.startswith("giga"):
        return ZUP.Giga
    if us.startswith("tera"):
        return ZUP.Tera

    return getattr(ZUP, "None")
