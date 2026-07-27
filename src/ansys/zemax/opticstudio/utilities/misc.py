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

"""Miscellaneous utility functions and classes."""

from abc import ABCMeta
from collections.abc import Callable, Iterable, Iterator
import itertools
import logging
import os
from pathlib import Path
import sys
import time
from typing import IO, TYPE_CHECKING, Any, Literal, Optional
from typing import TypeVar as _TypeVar
import uuid

import rich

from .. import Quantity
from .._typing import TypeVar
from ._type_aliases import RealQuantityTy

if TYPE_CHECKING:
    _CheckT = TypeVar("_CheckT")

logger = logging.getLogger(__name__)

_T = _TypeVar("_T")

if sys.version_info >= (3, 12):
    from itertools import batched
else:

    def batched(iterable: "Iterable[_T]", n: int) -> "Iterator[tuple[_T, ...]]":
        """Backport of itertools.batched for Python < 3.12."""
        if n < 1:
            raise ValueError("n must be at least one")
        it = iter(iterable)
        while chunk := tuple(itertools.islice(it, n)):
            yield chunk


class classproperty(property):
    """Decorator for defining class-level properties."""

    def __get__(self, _, owner_cls=None):
        """Return instance attribute."""
        return self.fget(owner_cls)  # pyright: ignore[reportOptionalCall]


class _AutoFreezeMeta(type):
    """Metaclass to automatically freeze a class when called."""

    def __call__(cls: type["_T"], *args, **kwargs) -> "_T":
        obj = super().__call__(*args, **kwargs)  # type: ignore[misc]
        obj._no_new_attributes(cls)
        return obj


class _AutoFreezeABCMeta(_AutoFreezeMeta, ABCMeta):
    """Metaclass to combine automatic attribute freezing with ABC support."""


class _NoNewAttributesMixin(metaclass=_AutoFreezeABCMeta):
    """Mixin to prevent adding new attributes.

    This class is mainly used to prevent users from setting the wrong attributes on an
    object. It freezes the attributes when called and prevents setting new ones via
    "normal" methods like ``obj.foo = 42``.
    """

    def _no_new_attributes(self, this_class: type) -> None:
        """Prevent setting additional attributes."""
        object.__setattr__(self, "__frozen", True)
        object.__setattr__(self, "__frozen_by_class", this_class)

    def _check_new_attribute(self, key: str) -> None:
        # Check sys.meta_path to avoid dynamic imports when Python is shutting down
        if sys.meta_path is not None:
            if not key.startswith("_"):
                # Check if this class froze itself. Any frozen state already set by parent classes,
                # e.g. by calling super().__init__(), will be ignored. This allows subclasses to
                # set attributes during init without being affected by a parent class init.
                frozen = self.__dict__.get("__frozen", False)
                frozen_by = self.__dict__.get("__frozen_by_class", None)
                if frozen and frozen_by is type(self) and not (key in type(self).__dict__ or hasattr(self, key)):
                    msg = f"Attribute {key!r} does not exist and cannot be added to class {self.__class__.__name__!r}"
                    logger.error(msg, stacklevel=2)
                    raise AttributeError(msg)

    def __setattr__(self, key: str, value: Any) -> None:
        """Prevent adding new attributes to classes using "normal" methods."""
        self._check_new_attribute(key)
        object.__setattr__(self, key, value)


class PrintableBase:
    """A simple base class for allowing an object to be printed in different styles."""

    def print(
        self,
        style: Literal["rich"] | None = "rich",
        end: str = "\n",
        file: Optional[IO[str]] = None,
    ):
        r"""Print the string representation of this object to `file` (stdout by default).

        Parameters
        ----------
        style: Literal["rich"] | None
            Style to use for printing. Set to `None` to use the built-in Python print
            function.

            Default: "rich", such that the function :func:`rich.print` is used.

        end : str
            Character(s) to write at end of output.

            Default: "\n"

        file : IO[str] | None
            File to write to, or None for stdout.

            Default: None, such that the current stdout is used.
        """
        if style and style != "rich":
            logger.warning("Invalid style argument '%s', defaulting to no style.", style)
            style = None

        match style:
            case "rich":
                rich.print(str(self), end=end, file=file)
            case _:
                print(str(self), end=end, file=file)


def filter_none_to_dict(**kwargs) -> dict[str, Any]:
    """Make a dict from keyword arguments, with any ``None``-valued args being excluded.

    Parameters
    ----------
    kwargs : Keyword Arguments
        The keyword arguments to turn into a dict.

    Returns
    -------
    d : dict
        A dict of the keyword arguments, with ``None``-valued arguments excluded.
    """
    return {k: v for k, v in kwargs.items() if v is not None}


def get_key(d: dict, value: Any | Callable[[Any], bool], default=None):
    """Retrieve the key of a dict corresponding to a `value`.

    The `value` can also be a unary predicate, taking in the value type and returning
    a bool. In any case, this function will return the first key for which `value`
    matches an entry in ``d.values()``; or `default` if there are no matches.

    Parameters
    ----------
    d : dict
        The dictionary to search.

    value : Any | Callable[[Any], bool]
        Either a value to match, or a unary predicate to call on each value.

    default: Any, optional
        The default to return if there are no value matches.
    """
    via_predicate = callable(value)
    for k, v in d.items():
        if via_predicate:
            if value(v):
                return k
        else:
            if v == value:
                return k

    return default


def is_iterable(obj):
    """Check for whether an object is iterable.

    Note that strings are treated as non-iterable objects
    when performing this check.

    Returns
    -------
    flag : bool
        True if `obj` is iterable (and not a string), False otherwise.
    """
    try:
        iter(obj)
    except Exception:
        return False
    else:
        return not isinstance(obj, str)


def is_path_like(s: str | Path) -> bool:
    """Check if the input string has a path component.

    Parameters
    ----------
    s : str
        An input string to check for path-like format.

    Returns
    -------
    flag : bool
        True if `s` has a path component, False otherwise.
    """
    try:
        path = Path(s)
        return bool(path.root) or str(path.parent) != "."
    except Exception:
        return False


def has_path(file: str | Path) -> bool:
    """Check if an input string has a path component before the filename.

    Parameters
    ----------
    file : str
        An input filename / filepath. Note this doesn't have to exist.

    Returns
    -------
    flag : bool
        True if `file` has a path component, False otherwise.
    """
    head, _ = os.path.split(file)
    return head != ""


def random_system_name() -> str:
    """Generate a random system name.

    Returns
    -------
    name : str
        A random system name.
    """
    return f"__pyzemax_internal_tmp{uuid.uuid4().hex[:8]}__"


T_FuncReturn = TypeVar("T_FuncReturn")


def timed_op(func: Callable[..., T_FuncReturn], **kwargs) -> tuple[RealQuantityTy, T_FuncReturn]:
    """Call a function and return how long it took to execute in seconds.

    Parameters
    ----------
    func : Callable
        A function to execute and time.

    kwargs : Keyword Arguments
        Optional keyword arguments to forward to `func`.

    Returns
    -------
    timed_result : tuple[:class:`pint.Quantity`, Any]
        The time, in seconds, to execute `func`, and the return value of this function call.
    """
    if not callable(func):
        raise TypeError("func must be a callable object")

    start = time.time()
    result = func(**kwargs)
    end = time.time()

    return Quantity(end - start, "s"), result
