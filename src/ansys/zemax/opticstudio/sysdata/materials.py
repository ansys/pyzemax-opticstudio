# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
#
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Material catalog system data classes."""

from itertools import chain
import logging
import numbers
from typing import TYPE_CHECKING, Generator
import weakref

from ..utilities.misc import PrintableBase, get_key
from ..utilities.net import raise_if_disconnected, raise_if_owner_destroyed
from ..utilities.refs import get_owning_opsys

if TYPE_CHECKING:
    from .base import SystemData

logger = logging.getLogger(__name__)


class MaterialCatalog:
    """A single catalog of materials."""

    def __init__(self, name: str, owner):
        """Initialize the catalog."""
        self.__name = name
        self.__owner = weakref.ref(owner)

    def __getitem__(self, index: int) -> str:
        """Get the material at the specified integral ``index``.

        Parameters
        ----------
        index : int
            Integral index of the material to retrieve, in the range [0, number of materials in catalog).

        Returns
        -------
        material : str
            Name of the material at the specified index.
        """
        if not isinstance(index, numbers.Integral):
            raise TypeError(f"Expected index to be of integral type but got: {type(index)}")

        size = len(self)
        if index < 0 or index >= size:
            raise ValueError(f"Index {index} is not in valid range [0, {size})")

        return self.materials[index]

    def __contains__(self, material: str) -> bool:
        """Check if this catalog contains the specified ``material``."""
        return material in self.materials

    def __iter__(self) -> Generator[str, None, None]:
        """Enable iterator support via a generator over all material names."""
        for mat in self.materials:
            yield mat

    def __reversed__(self) -> Generator[str, None, None]:
        """Enable iterator support via a generator over all material names in reverse order."""
        for mat in reversed(self.materials):
            yield mat

    def __len__(self) -> int:
        """Get the number of materials defined in the catalog."""
        return len(self.materials)

    def __str__(self) -> str:
        """Make a string representation of the catalog data."""
        return ("IN" if not self.is_active else "") + f"ACTIVE Material Catalog: '{self.name}', {len(self)} materials"

    @property
    def is_active(self) -> bool:
        """Whether this catalog is active, that is if it has been added to the system."""
        return bool(self.owner.TheMaterialCatalogs.IsCatalogInUse(self.name))

    @property
    def name(self) -> str:
        """Name of the catalog."""
        return self.__name

    @property
    @raise_if_owner_destroyed("material catalogs data", "catalog")
    def owner(self) -> "MaterialCatalogs":
        """The :class:`.MaterialCatalogs` instance which owns this catalog."""
        return self.__owner()  # pyright: ignore[reportReturnType]

    @property
    def materials(self) -> tuple[str, ...]:
        """Get a tuple of all the material names defined in the catalog."""
        return tuple(self.owner.TheMaterialCatalogs.GetMaterialsInCatalog(self.name))

    def activate(self):
        """Activate this catalog, adding it to the system."""
        opsys = get_owning_opsys(self)
        if self.is_active:
            logger.warning("Material catalog '%s' is already in use in system '%s'", self.name, opsys.name)
        else:
            if self.owner.TheMaterialCatalogs.AddCatalog(self.name):
                logger.info("Material catalog '%s' is now in use in system '%s'", self.name, opsys.name)
                opsys._auto_check_status("StructuralChanges")
            else:
                logger.warning(
                    "Failed to activate material catalog '%s' in system '%s'!",
                    self.name,
                    opsys.name,
                )

    def deactivate(self):
        """Deactivate this catalog, removing it from the system."""
        opsys = get_owning_opsys(self)
        if not self.is_active:
            logger.warning(
                "Material catalog '%s' is already deactivated in system '%s'",
                self.name,
                opsys.name,
            )
        else:
            if self.owner.TheMaterialCatalogs.RemoveCatalog(self.name):
                logger.info(
                    "Material catalog '%s' has been deactivated in system '%s'",
                    self.name,
                    opsys.name,
                )
                opsys._auto_check_status("StructuralChanges")

                if not self.owner.num_active:
                    logger.warning("There are now no material catalogs active, this may cause issues.")
            else:
                logger.warning(
                    "Failed to deactivate material catalog '%s' in system '%s'!",
                    self.name,
                    opsys.name,
                )


class MaterialCatalogs(PrintableBase):
    """System material catalog data."""

    def __init__(self, TheMaterialCatalogs, owner: "SystemData"):
        """Initialize from the underlying material catalogs data object."""
        self.__TheMaterialCatalogs = TheMaterialCatalogs
        self.__owner = weakref.ref(owner)

    def __getitem__(self, key: str) -> MaterialCatalog:
        """Retrieve a :class:`.MaterialCatalog` by name.

        Parameters
        ----------
        key : str
            The name of the material catalog to retrieve.

        Returns
        -------
        catalog : :class:`.MaterialCatalog`
            The material catalog with the specified name.

        Raises
        ------
        KeyError
            If no catalog with the specified name exists.
        """
        return self.active.get(key) or self.available[key]

    def __str__(self) -> str:
        """Make a string representation of the catalogs data."""
        active = self.active_names
        return f"""Material Catalog data
    Number Available : {len(self.available_names)}
    Number Active    : {len(active)}
    Active Catalogs  : {', '.join(active)}"""

    def _ipython_key_completions_(self) -> tuple[str, ...]:
        return self.available_names

    @property
    def active(self) -> dict[str, MaterialCatalog]:
        """Get a dict of catalogs which are in use."""
        return {
            name: MaterialCatalog(name, self)
            for name in self.TheMaterialCatalogs.GetCatalogsInUse()
            # Note: This check may look odd, but there seems to be a bug (or weird behavior) in ZOS-API
            #       where the catalogs in use includes a name of empty string, so make sure to exclude this
            if name
        }

    @property
    def active_names(self) -> tuple[str, ...]:
        """Get the names of catalogs which are active (in use)."""
        return tuple(name for name in self.TheMaterialCatalogs.GetCatalogsInUse() if name)

    @property
    def available(self) -> dict[str, MaterialCatalog]:
        """Get a dict of all catalogs which can be used."""
        return {name: MaterialCatalog(name, self) for name in self.TheMaterialCatalogs.GetAvailableCatalogs() if name}

    @property
    def available_names(self) -> tuple[str, ...]:
        """Get the names of all catalogs which can be used."""
        return tuple(name for name in self.TheMaterialCatalogs.GetAvailableCatalogs() if name)

    @property
    def inactive(self) -> dict[str, MaterialCatalog]:
        """Get a dict of catalogs which are not in use."""
        return {
            name: MaterialCatalog(name, self)
            for name in self.TheMaterialCatalogs.GetAvailableCatalogs()
            if name and not self.TheMaterialCatalogs.IsCatalogInUse(name)
        }

    @property
    def inactive_names(self) -> tuple[str, ...]:
        """Get the names of catalogs which are inactive (not in use)."""
        return tuple(
            name
            for name in self.TheMaterialCatalogs.GetAvailableCatalogs()
            if name and not self.TheMaterialCatalogs.IsCatalogInUse(name)
        )

    @property
    def num_active(self) -> int:
        """The number of currently activated material catalogs."""
        return len(self.active_names)

    @property
    @raise_if_owner_destroyed("system data", "catalog data")
    def owner(self) -> "SystemData":
        """The :class:`.SystemData` instance which owns these catalog data."""
        return self.__owner()  # pyright: ignore[reportReturnType]

    @property
    @raise_if_disconnected
    def TheMaterialCatalogs(self):
        """A reference to the underlying material catalogs data object.

        Type: ``ZOSAPI.SystemData.ISDMaterialCatalogData``
        """
        return self.__TheMaterialCatalogs

    def activate(self, name: str):
        """Activate the catalog with the specified ``name``.

        Equivalent to: ``catalogs[name].activate()``

        Parameters
        ----------
        name : str
            Name of the catalog to activate.
        """
        self[name].activate()

    def deactivate(self, name: str):
        """Deactivate the catalog with the specified ``name``.

        Equivalent to: ``catalogs[name].deactivate()``

        Parameters
        ----------
        name : str
            Name of the catalog to deactivate.
        """
        self[name].deactivate()

    def find_catalog(self, material: str, active_only: bool = False) -> MaterialCatalog | None:
        """Find the first :class:`.MaterialCatalog` which contains ``material``.

        Parameters
        ----------
        material : str
            Name of the material to search for.

        active_only : bool
            Whether to only search in active catalogs.

            Default: False, such that all catalogs are searched.

        Returns
        -------
        catalog : :class:`.MaterialCatalog` | None
            The first catalog which contains the material, or ``None`` if none found.
        """
        catalogs = self.active if active_only else self.available
        return catalogs.get(get_key(catalogs, lambda cat: material in cat))  # pyright: ignore[reportArgumentType]

    def get(self, name: str, default=None) -> MaterialCatalog | None:
        """Get the :class:`.MaterialCatalog` with the specified ``name``.

        Parameters
        ----------
        name : str
            Name of the catalog.

        Returns
        -------
        catalog : :class:`.MaterialCatalog` | None
            The catalog with the specified name, or ``None`` if not found.
        """
        try:
            return self[name]
        except KeyError:
            return default

    def get_available_materials(self) -> chain[str]:
        """Get an iterator over the names of all materials in active catalogs.

        Returns
        -------
        materials : chain[str]
            An iterator over the names of all materials in active catalogs.
        """
        return chain.from_iterable(self.active.values())

    def replace(self, old_catalog: str, new_catalog: str):
        """Replace an active catalog with another catalog.

        This is functionally equivalent to calling :meth:`.MaterialCatalogs.activate` with
        ``new_catalog``, followed by calling :meth:`.MaterialCatalogs.deactivate` with ``old_catalog``.

        Parameters
        ----------
        old_catalog: str
            Active catalog to deactivate.

        new_catalog: str
            Inactive catalog to activate.
        """
        self.activate(new_catalog)
        self.deactivate(old_catalog)
