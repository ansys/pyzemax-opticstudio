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

"""System explorer NSC named filters wrapper."""

from typing import TYPE_CHECKING, Generator
import weakref

from ..utilities.misc import PrintableBase
from ..utilities.net import raise_if_disconnected, raise_if_owner_destroyed
from ..utilities.strings import quoted, truncated

if TYPE_CHECKING:
    from .nscsd import NscSystemData


class SystemNamedFilters(PrintableBase):
    """Wrapper for system explorer named filters data.

    Behaves like a dictionary mapping filter names to their definitions.
    """

    def __init__(self, TheNamedFilters, owner: "NscSystemData"):
        """Initialize from the underlying ``ISDNamedFilters``."""
        self.__TheNamedFilters = TheNamedFilters
        self.__owner = weakref.ref(owner)

    def __str__(self) -> str:
        """Make a string representation of the system named filters data."""
        if len(self) == 0:
            return "Named Filters: None"
        s = "Named Filters:\n"
        for name, definition in self.items():
            s += f"    {name} : {quoted(truncated(definition))}\n"
        return s.strip()

    def __getitem__(self, key: str) -> str:
        """Get a named filter definition by name.

        Parameters
        ----------
        key : str
            Name of the named filter.

        Returns
        -------
        definition : str
            The definition of the named filter.

        Raises
        ------
        KeyError
            If the named filter with the specified name is not found.
        """
        full_block = self.text
        for line in full_block.splitlines():
            if line.startswith(key + ";"):
                return line[len(key) + 1 :].strip()
        raise KeyError(f'Named filter "{key}" not found.')

    def __setitem__(self, key: str, value: str):
        """Set a named filter definition by name.

        Parameters
        ----------
        key : str
            Name of the named filter.

        value : str
            The definition of the named filter.
        """
        value = str(value).strip()
        full_block = self.text
        lines = full_block.splitlines()
        for i, line in enumerate(lines):
            if line.startswith(key + ";"):
                lines[i] = f"{key};{value}"
                break
        else:
            lines.append(f"{key};{value}")
        self.TheNamedFilters.NamedFilters = "\r\n".join(lines)

    def __delitem__(self, key: str):
        """Delete a named filter definition by name."""
        full_block = self.text
        lines = full_block.splitlines()
        for i, line in enumerate(lines):
            if line.startswith(key + ";"):
                del lines[i]
                self.TheNamedFilters.NamedFilters = "\r\n".join(lines)
                return
        raise KeyError(f'Named filter "{key}" not found.')

    def __contains__(self, key: str) -> bool:
        """Check if a named filter definition exists by name."""
        try:
            _ = self[key]
            return True
        except KeyError:
            return False

    def __iter__(self):
        """Get an iterator over the named filter names."""
        return self.keys()

    def __reversed__(self):
        """Get a reversed iterator over the named filter names."""
        return reversed(list(self.keys()))

    def __len__(self) -> int:
        """Get the number of named filters."""
        full_block = self.text
        if not full_block.strip():
            return 0
        return len(full_block.splitlines())

    @property
    def num(self) -> int:
        """The number of named filters."""
        return len(self)

    @property
    @raise_if_owner_destroyed("system", "named filters")
    def owner(self) -> "NscSystemData":
        """The :class:`.SystemData` which owns this system named filters object."""
        return self.__owner()  # pyright: ignore[reportReturnType]

    @property
    def text(self) -> str:
        """The full named filters text block."""
        return str(self.TheNamedFilters.NamedFilters)

    @property
    @raise_if_disconnected
    def TheNamedFilters(self):
        """The underlying system named filters object.

        Type: ``ZOSAPI.SystemData.ISDNamedFilters``
        """
        return self.__TheNamedFilters

    def _ipython_key_completions_(self) -> tuple[str, ...]:
        """Get the list of named filter names for IPython tab completion."""
        return tuple(self.keys())

    def clear(self):
        """Clear all named filter definitions."""
        self.TheNamedFilters.NamedFilters = ""

    def get(self, key: str, default=None) -> str | None:
        """Get a named filter definition by name, or a default value if not found.

        Parameters
        ----------
        key : str
            Name of the named filter.

        default : str | None
            The value to return if the named filter is not found.

            Default: None

        Returns
        -------
        definition : str | None
            The definition of the named filter, or the default value if not found.
        """
        try:
            return self[key]
        except KeyError:
            return default

    def pop(self, key: str, default=None) -> str | None:
        """Get and remove a named filter definition by name, or a default value if not found.

        Parameters
        ----------
        key : str
            Name of the named filter.

        default : str | None
            The value to return if the named filter is not found.

            Default: None

        Returns
        -------
        definition : str | None
            The definition of the named filter, or the default value if not found.
        """
        try:
            value = self[key]
            del self[key]
            return value
        except KeyError:
            if default is not None:
                return default
            raise

    def keys(self) -> Generator[str, None, None]:
        """Get an iterator over the named filter names.

        Yields
        ------
        name : str
            The name of the named filter.
        """
        full_block = self.text
        for line in full_block.splitlines():
            if ";" in line:
                name, _ = line.split(";", 1)
                yield name.strip()

    def items(self) -> Generator[tuple[str, str], None, None]:
        """Get an iterator over the named filter (name, definition) pairs.

        Yields
        ------
        name : str
            The name of the named filter.

        definition : str
            The definition of the named filter.
        """
        full_block = self.text
        for line in full_block.splitlines():
            if ";" in line:
                name, definition = line.split(";", 1)
                yield name.strip(), definition.strip()

    def values(self) -> Generator[str, None, None]:
        """Get an iterator over the named filter definitions.

        Yields
        ------
        definition : str
            The definition of the named filter.
        """
        full_block = self.text
        for line in full_block.splitlines():
            if ";" in line:
                _, definition = line.split(";", 1)
                yield definition.strip()
