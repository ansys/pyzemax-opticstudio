# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
#
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

"""Material parameter classes."""

from dataclasses import dataclass
from typing import ClassVar

from ..enums.logs import ActionSystemStatusLogVerbosity
from ..enums.parameters import ParameterCategory
from ..sysdata.materials import MaterialCatalog
from ..utilities.data import BaseFrozenData
from ..utilities.refs import get_owning_opsys
from ..utilities.strings import indent, suggest_matches
from .base import StringParameter
from .solvers.material import MaterialParameterSolver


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
        "nd": "Refractive Index (Nd)",
        "vd": "Abbe Number (Vd)",
        "dpgf": "Partial Dispersion (dPgF)",
    }

    _exclude_from_auto_str = ("name", "catalog")

    def __str__(self) -> str:
        """Make a string representation of the glass data."""
        return f"{self.name} (in catalog: '{self.catalog}')\n" + indent(super().__str__())


class MaterialParameter(StringParameter[MaterialParameterSolver]):
    """A material type parameter."""

    _name = "Material"

    _category = ParameterCategory.Material

    _solver_class_type = MaterialParameterSolver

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
            elif close_matches := suggest_matches(value, available):
                msg += " " + close_matches
            msg += "\n\nAvailable materials are: " + ", ".join(available)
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
        materials : tuple[str, ...]
            The names of all available materials.
        """
        return tuple(get_owning_opsys(self).system_data.material_catalogs.get_available_materials())

    def get_data(self) -> GlassData | None:
        """Retrieve data associated with the material.

        Returns
        -------
        data : :class:`.GlassData` | None
            An object holding data associated with the material, or None if there
            is no material applied to this parameter.

        Raises
        ------
        RuntimeError
            If there was an issue retrieving the material data from the Zemax API.
        """
        catalog = self.catalog
        if catalog is None:
            return None

        opsys = get_owning_opsys(self)
        Editor = opsys.LDE if opsys.is_seq else opsys.NCE
        success, name, nd, vd, dpgf = Editor.GetGlass(self.owner.number)  # pyright: ignore[reportAttributeAccessIssue]
        if not success:
            raise RuntimeError(f"Failed to retrieve glass data for {self}!")
        assert name == self.value

        return GlassData(name, catalog.name, nd, vd, dpgf)
