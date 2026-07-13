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

"""Base classes and logic for editor row-like objects."""

import abc
from dataclasses import dataclass
from functools import reduce
import logging
from typing import Any, ClassVar

from ._typing import TypeVar
from .model_dep_base import OpticalModelDependentBase, OpticalModelDependentData, T_Owner
from .utilities.data import BaseFrozenData
from .utilities.misc import classproperty
from .utilities.net import raise_if_disconnected
from .utilities.refs import get_owning_opsys
from .utilities.strings import indent, quoted

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class EditorRowData(OpticalModelDependentData):
    """Abstract dataclass for editor row-like data objects."""

    pass


T_RowData = TypeVar("T_RowData", bound=EditorRowData, covariant=True)


@dataclass(frozen=True)
class BasicEditorRowInfo(BaseFrozenData):
    """Basic metadata associated with a row-like object."""

    number: int
    name: str
    label: str
    description: str


class EditorRowBase(OpticalModelDependentBase[T_RowData, T_Owner], abc.ABC):
    """Abstract base type for editor row-like classes."""

    data_class_type = EditorRowData

    _api_editor_name: ClassVar[str]
    _api_row_getter: ClassVar[str]

    @classproperty
    def _attr_name(cls):
        return cls.type_name

    def __init__(self, Row, owner: T_Owner):
        """Construct the row base."""
        self.__TheRow: Any = Row
        self.__alias: str | None = None
        self.__invalid = False
        super().__init__(owner)

    def __getattribute__(self, attr) -> Any:
        """Intercept access to attributes, checking if the row has been removed."""
        if attr == "_EditorRowBase__invalid":
            try:
                return super().__getattribute__(attr)
            except AttributeError:
                return False  # If __invalid doesn't exist, treat it as False (not invalid)

        if self.__invalid:
            raise RuntimeError(
                f"{self.type_name} {repr(self)} has been removed from system "
                f"'{get_owning_opsys(self).name}', and is now unusable."
            )

        return super().__getattribute__(attr)

    def __str__(self) -> str:
        """Make a string representation of the row-like object."""
        alias = f'["{self.__alias}"] ' if self.has_alias else ""

        comment = ""
        if comm := getattr(self, "comment", None):
            comment = f' ("{comm}")'

        data_type = ""
        if dt := getattr(self, "data_type", None):
            data_type = f" {getattr(dt, 'name', dt)}"

        spec = self._special_str
        extra = self._extra_type_info_str
        num = self.number
        return f"{alias}{self.type_name} {num}{spec}{comment}:{data_type}{extra}\n" + indent(self.getdata())

    @property
    def _special_str(self) -> str:
        return ""

    @property
    def _extra_type_info_str(self) -> str:
        return ""

    @property
    def description(self) -> str:
        """A brief, one-liner description of the row-like object."""
        return f"{self.type_name} {self.number}, {self.label} " + self.getdata().description

    @property
    def has_alias(self) -> bool:
        """Whether an alias string has been assigned to the row object."""
        return self.__alias is not None

    @property
    def label(self) -> str:
        """Short label descriptor for the row-like object, typically used in automated plotting."""
        return quoted(self.name) + self._special_str

    @property
    def name(self) -> str:
        """Name of the row object."""
        return self.__alias or f"{self._attr_name[0]}{self.number}"

    @name.setter
    def name(self, value: str | None):
        if not value:
            if alias := self.__alias:
                logger.info(
                    "Removed alias '%s' from %s number %d in system '%s'",
                    alias,
                    self.type_name,
                    self.number,
                    get_owning_opsys(self).name,
                )
            self.__alias = None
        else:
            if not isinstance(value, str):
                raise TypeError("Expected name to be a string.")

            owner = self.owner
            reserved = getattr(owner, "reserved_aliases", ())

            if value.casefold() in reserved:
                raise ValueError(
                    f"Cannot use any of the following reserved names for {self.type_name} "
                    f"aliases: {', '.join(reserved)}"
                )

            if obj := owner.get(value):  # pyright: ignore[reportAttributeAccessIssue]
                if obj is not self:
                    obj.name = None
                    logger.warning(
                        "Key '%s' currently aliases %s number %d, re-assigning " "this alias to %s number %d",
                        value,
                        self.type_name,
                        obj.number,
                        self.type_name,
                        self.number,
                    )

            self.__alias = value
            logger.info(
                "%s number %d can now be aliased with '%s' in system '%s'",
                self.type_name,
                self.number,
                value,
                get_owning_opsys(self).name,
            )

    @property
    def number(self) -> int:
        """Number of the object in the underlying editor."""
        return int(getattr(self.TheRow, f"{self._attr_name}Number"))

    @property
    @raise_if_disconnected
    def TheRow(self):
        """The underlying editor row-like object."""
        return self.__TheRow

    def _invalidate(self):
        self.__invalid = True

    def _reset_row_handle(self, off: int):
        prev_num = self.number
        new_num = self.number + off

        Getter = reduce(getattr, self._api_row_getter.split("."), self.owner)
        assert callable(Getter)

        NewRow = Getter(new_num)
        if NewRow is None:
            raise RuntimeError(f"Could not retrieve {self.type_name} number: {new_num}")
        self.__TheRow = NewRow

        logger.debug(
            "Updated %s '%s' from row number %d -> %d",
            self.type_name,
            self.name,
            prev_num,
            new_num,
        )

        self._reset_param_handles()

    def get_basic_info(self) -> BasicEditorRowInfo:
        """Get basic metadata associated with the row-like object.

        Returns
        -------
        info : :class:`.BasicEditorRowInfo`
            The info data object.
        """
        return BasicEditorRowInfo(
            number=self.number,
            name=self.name,
            label=self.label,
            description=self.description,
        )
