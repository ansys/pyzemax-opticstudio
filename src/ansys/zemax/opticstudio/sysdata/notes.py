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
        """Construct from the underlying `SystemNotes`."""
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
