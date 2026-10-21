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

"""System explorer notes data wrapper."""

from typing import TYPE_CHECKING
import weakref

from ..utilities.misc import PrintableBase
from ..utilities.net import raise_if_disconnected, raise_if_owner_destroyed

if TYPE_CHECKING:
    from .base import SystemData


class SystemNotes(PrintableBase):
    """Wrapper for system explorer notes data."""

    def __init__(self, TheNotes, owner: "SystemData"):
        """Initialize from the underlying ``SystemNotes``."""
        self.__TheNotes = TheNotes
        self.__owner = weakref.ref(owner)

    def __str__(self) -> str:
        """Make a string representation of the system notes data."""
        return f"""Notes
    Title  : {self.title}
    Author : {self.author}
    Notes  : {self.notes}"""

    @property
    def title(self) -> str:
        """Get or set the title."""
        s = str(self.TheNotes.Title).strip()
        if s.casefold() == "lens has no title.":
            return ""
        return s

    @title.setter
    def title(self, value: str):
        self.TheNotes.Title = str(value).strip()

    @property
    def notes(self) -> str:
        """Get or set the notes text."""
        return str(self.TheNotes.Notes).strip()

    @notes.setter
    def notes(self, value: str):
        self.TheNotes.Notes = str(value).strip()

    @property
    def author(self) -> str:
        """Get or set the author."""
        return str(self.TheNotes.Author).strip()

    @author.setter
    def author(self, value: str):
        self.TheNotes.Author = str(value).strip()

    @property
    @raise_if_owner_destroyed("system", "notes")
    def owner(self) -> "SystemData":
        """The :class:`.SystemData` which owns this system notes object."""
        return self.__owner()  # pyright: ignore[reportReturnType]

    @property
    @raise_if_disconnected
    def TheNotes(self):
        """The underlying system notes object.

        Type: ``ZOSAPI.SystemData.ISystemNotes``
        """
        return self.__TheNotes
