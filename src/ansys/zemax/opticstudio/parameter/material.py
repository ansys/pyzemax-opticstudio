"""Material parameter classes."""

from dataclasses import dataclass
import difflib
from itertools import chain
from typing import ClassVar

from ..enums.logs import ActionSystemStatusLogVerbosity
from ..sysdata.materials import MaterialCatalog
from ..utilities.data import BaseFrozenData
from ..utilities.refs import get_owning_opsys
from ..utilities.strings import indent
from .base import StringParameter


@dataclass(frozen=True)
class GlassData(BaseFrozenData):
    """Data associated with a glass material."""

    name: str
    catalog: str
    nd: float
    vd: float
    dpgf: float

    _name_formatter = {
        **BaseFrozenData._name_formatter,
        "nd": "Refractive Index (nd)",
        "vd": "Abbe Number (vd)",
        "dpgf": "Partial Dispersion (dpgf)",
    }

    _exclude_from_auto_str = ("name", "catalog")

    def __str__(self) -> str:
        """Make a string representation of the glass data."""
        return f"{self.name} (in catalog: '{self.catalog}')\n" + indent(super().__str__())


class MaterialParameter(StringParameter):
    """A material type parameter."""

    _name = "Material"

    _value_severity = ActionSystemStatusLogVerbosity.MajorValueChanges

    _special_values: ClassVar[tuple[str, ...]] = ("ABSORB", "MIRROR")

    def __bool__(self) -> bool:
        """Check if a material has been applied."""
        return self.is_enabled and bool(self.value) and self.value != "None"

    def _default_validator(self, name: str, value: str) -> str:  # pyright: ignore[reportIncompatibleMethodOverride]
        if not value:
            return str()

        value = str(value)
        if value.upper() in self._special_values:
            return value.upper()

        available = self.get_available()
        if value not in available:
            msg = f"'{value}' is invalid for parameter {name}."
            if cat := get_owning_opsys(self).system_data.material_catalogs.find_catalog(value):
                msg += (
                    f" But this material exists in the inactive catalog '{cat.name}', activate "
                    f"this via `opsys.system_data.material_catalogs.activate('{cat.name}')`, "
                    "where opsys is the optical system instance."
                )
            elif close_matches := difflib.get_close_matches(value, available, n=3, cutoff=0.4):
                msg += " Did you mean "
                if len(close_matches) > 1:
                    msg += "any of: "
                msg += " or ".join(f"'{match}'" for match in close_matches)
                msg += "?"
            msg += "\n\nUse the method material.get_available to see which materials can be used."
            raise ValueError(msg)
        return value

    @property
    def catalog(self) -> MaterialCatalog | None:
        """Get the :class:`.MaterialCatalog` which owns the current material value."""
        if not self.value:
            return None
        return get_owning_opsys(self).system_data.material_catalogs.find_catalog(self.value, active_only=True)

    def clear(self):
        """Remove the material."""
        self.value = ""

    def get_available(self) -> tuple[str, ...]:
        """Get all the available material name options that can be chosen.

        This will consist of all the material names from the currently active material
        catalogs. See :attr:`.MaterialCatalogs.active` for a dict mapping active catalog
        names to their materials. The material catalog data can be retrieved via the
        :attr:`.SystemData.material_catalogs` property which, in-turn, is accessed from
        the optical system via :attr:`.OpticalSystem.system_data`.

        Returns
        -------
        materials : tuple[str]
            The names of all available materials.
        """
        active_cats = get_owning_opsys(self).system_data.material_catalogs.active
        return tuple(chain.from_iterable(active_cats.values()))

    def get_data(self) -> GlassData | None:
        """Retrieve data associated with the material.

        Returns
        -------
        data : :class:`.GlassData`
            An object holding data associated with the material, or None if there
            is no material applied to this parameter.
        """
        catalog = self.catalog
        if catalog is None:
            return None

        opsys = get_owning_opsys(self)
        Editor = opsys.LDE if opsys.is_seq else opsys.NCE
        success, name, nd, vd, dpgf = Editor.GetGlass(self.owner.number)
        if not success:
            raise RuntimeError(f"Failed to retrieve glass data for {self}!")
        assert name == self.value

        return GlassData(name, catalog.name, nd, vd, dpgf)
