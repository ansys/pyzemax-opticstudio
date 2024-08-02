"""Material parameter classes."""

import difflib
from itertools import chain

from ..sysdata.materials import MaterialCatalog
from .base import Parameter


class MaterialParameter(Parameter):
    """A material type parameter."""

    def __init__(self, surf, enabled: bool = True):
        """Construct from the underlying editor cell object."""
        super().__init__(surf, surf.TheLDERow.MaterialCell, enabled)

    def __bool__(self) -> bool:
        """Check if a material has been applied."""
        return self.is_enabled and bool(self.value) and self.value != "None"

    @property
    def catalog(self) -> MaterialCatalog | None:
        """Get the :class:`.MaterialCatalog` which owns the current material value."""
        if not self.value:
            return None
        return self._owner().opsys.system_data.material_catalogs.find_catalog(
            self.value, active_only=True
        )

    @property
    def value(self) -> str:
        """Get and set the material by its name.

        Setting to ``None`` or an empty string will remove the coating.
        """
        return str(self.TheCell.Value)

    @value.setter
    def value(self, value: str):
        if not value:
            self.clear()
        else:
            available = self.get_available()
            if value not in available:
                from ..opsys import OpticalSystem

                opsys: OpticalSystem = self._owner().opsys

                msg = f"Material name '{value}' is invalid."
                if cat := opsys.system_data.material_catalogs.find_catalog(value):
                    msg += (
                        f" But this material exists in the inactive catalog '{cat.name}', activate "
                        f"this via `opsys.system_data.material_catalogs.activate({cat.name})`, "
                        "where opsys is the optical system instance."
                    )
                elif close_matches := difflib.get_close_matches(value, available, n=3, cutoff=0.4):
                    msg += " Did you mean "
                    if len(close_matches) > 1:
                        msg += "any of: "
                    msg += " or ".join(f"'{match}'" for match in close_matches)
                    msg += "?"
                msg += (
                    "\n\nUse the method material.get_available to see which coatings can be used."
                )
                raise ValueError(msg)

            self.TheCell.Value = str(value)

    def clear(self):
        """Remove the material."""
        self.TheCell.Value = ""

    def get_available(self) -> tuple[str]:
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
        from ..opsys import OpticalSystem
        from ..surfaces.surface import Surface

        surf: Surface = self._owner()
        opsys: OpticalSystem = surf.opsys

        active_cats = opsys.system_data.material_catalogs.active
        return tuple(chain.from_iterable(active_cats.values()))
