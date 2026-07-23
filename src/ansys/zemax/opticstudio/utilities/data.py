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

"""Data-class utilities."""

from collections.abc import Callable
from dataclasses import Field, dataclass, fields
from typing import Any, Callable, ClassVar

import numpy as np

from .. import Quantity, Unit
from .arrays import check_arrays_match
from .misc import PrintableBase, is_iterable
from .strings import get_longest, make_flag_str


@dataclass(frozen=True)
class BaseFrozenData(PrintableBase):
    """A base frozen dataclass providing common utility."""

    _name_formatter: ClassVar[dict[str, str]] = {}
    _value_formatter: ClassVar[dict[str, str | Callable[[Any], str | Any | None]]] = {}
    _short_value_formatter: ClassVar[dict[str, str | Callable[[Any], str | Any | None]]] = {}

    _exclude_from_auto_str: ClassVar[tuple[str, ...]] = ()

    def __post_init__(self):
        """Post-init to set up the instance."""
        object.__setattr__(self, "_use_compact_str", False)  # add a flag to allow switching to compact str

    def toggle_compact_str(self, use_compact: bool | None = None):
        """Toggle the use of compact string formatting for this instance.

        Parameters
        ----------
        use_compact : bool | None
            Whether to use compact string formatting. If None, the current state is toggled.

            Default: None
        """
        if use_compact is None:
            use_compact = not getattr(self, "_use_compact_str", False)

        object.__setattr__(self, "_use_compact_str", use_compact)

    def __str__(self) -> str:
        """Make a string representation of the execution meta-data."""
        meta_fields = fields(self)
        nf = self._name_formatter
        excl = self._exclude_from_auto_str

        len_longest_name = len(get_longest((nf.get(f.name) or f.name for f in meta_fields if f.name not in excl)))

        s = ""
        for f in meta_fields:
            if f.name in excl:
                continue
            name = self.format_name(f.name)
            pad = " " * (len_longest_name - len(name))
            s += name + pad + " : "
            s += self.format_value(f.name)
            s += "\n"

        return s.strip()

    def __eq__(self, other) -> bool:
        """Check equality of frozen data objects."""
        if self is other:
            return True

        if type(self) == type(other):
            for fs, fc in zip(fields(self), fields(other)):
                if fs.name != fc.name:
                    return False

                vs = getattr(self, fs.name)
                vo = getattr(other, fc.name)

                if type(vs) != type(vo):
                    return False

                if isinstance(vs, np.ndarray):
                    vals_equal = check_arrays_match(vs, vo)
                else:
                    vals_equal = vs == vo
                    if is_iterable(vals_equal):
                        vals_equal = np.array(vals_equal).flatten().all()

                if not vals_equal:
                    return False

            return True

        return False

    @classmethod
    def datafield_origin(cls, name: str) -> type | None:
        """Retrieve the dataclass type which first introduced a specified field.

        Parameters
        ----------
        name : str
            Name of the field to inspect.

        Returns
        -------
        orig : type
            The dataclass type which first introduced field `name`, or None if
            `name` is not in `cls` or any base of `cls`.
        """
        for dataclass_cls in reversed(cls.__mro__):
            if dc_fields := getattr(dataclass_cls, "__dataclass_fields__", None):
                if name in dc_fields:
                    return dataclass_cls

        return None

    @classmethod
    def only_class_fields(cls, levels: int = 0) -> tuple[Field]:
        """Return a tuple of the fields of this dataclass and all those of `levels` above.

        Parameters
        ----------
        levels : int
            Number of base type levels above `cls` to include fields from.

            Default: 0, such that only fields from this exact dataclass instance are included.
        """
        if levels < 0:
            # set to some arbitrary large value (there won't be more bases in hierarchy than this)
            levels = 1000

        acc = []
        for f in fields(cls):
            orig = cls.datafield_origin(f.name)

            if orig == cls:
                acc.append(f)
            else:
                base = cls.__base__
                lvl = levels
                while lvl and base != object and base is not None:
                    if orig == base:
                        acc.append(f)
                        break
                    base = base.__base__
                    lvl -= 1

        return tuple(acc)

    def asdict(self, levels: int = -1) -> dict[str, Any]:
        """Construct a dict of the fields of this dataclass and all those of `levels` above.

        Parameters
        ----------
        levels : int
            Number of base type levels above `type(self)` to include fields from.

            Default: -1, such that all fields from all base dataclasses of `self` are included.

        Returns
        -------
        d : dict[str, Any]
            A dict mapping the names of each member to its current value.
        """
        return {field.name: getattr(self, field.name) for field in self.only_class_fields(levels=levels)}

    @classmethod
    def format_name(cls, name: str) -> str:
        """Return a formatted string for the given field `name`.

        Parameters
        ----------
        name : str
            Field name.

        Returns
        -------
        s : str
            The formatted field name.
        """
        return cls._name_formatter.get(name) or _default_name_format(name)

    def _format_rich_table_header(self, name: str) -> str:
        formatted_name = self.format_name(name)
        value = getattr(self, name)
        if isinstance(value, Quantity) and value.units != Unit(""):
            return rf"{formatted_name} \[{value.units:~P}]"
        return formatted_name

    def format_value(self, name: str, spec: str | None = None) -> str:
        """Return a formatted string with the value of the given field `name`.

        Parameters
        ----------
        name : str
            Name of the field to format.

        spec : str
            Additional formatting specifier to apply to the value.

            Default: None

        Returns
        -------
        s : str
            The formatted value.
        """
        value = getattr(self, name)
        if getattr(self, "_use_compact_str", False) and (fmt := self._short_value_formatter.get(name)):
            if callable(fmt):
                return str(fmt(value))
            else:
                return f"{value:{fmt}}"

        if fmt := self._value_formatter.get(name):
            if callable(fmt):
                return str(fmt(value))
            else:
                return f"{value:{fmt}}"

        def _format_single(val, sp: str | None = None):
            if descr := getattr(val, "description", None):  # use short-form via descr prop
                return descr
            elif isinstance(val, (Quantity, Unit)):
                if sp:
                    if "~" not in sp:
                        sp += "~"
                    if "P" not in sp:
                        sp += "P"

                return f"{val:{sp}}" if sp else f"{val:~P}"
            elif isinstance(val, bool):
                return make_flag_str(val)

            return f"{val:{sp}}" if sp else str(val)

        if is_iterable(value):
            if isinstance(value, dict):
                return ", ".join(f"'{k}': {_format_single(v, sp=spec)}" for k, v in value.items())

            return ", ".join(_format_single(x, sp=spec) for x in value)

        return _format_single(value, sp=spec)


def _default_name_format(name: str):
    return " ".join((x.capitalize() for x in name.split("_")))
