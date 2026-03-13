"""Miscellaneous utility functions and classes."""

from collections.abc import Callable
import logging
import os
from pathlib import Path
import time
from typing import IO, Any, Literal, Optional

import rich

from .. import Quantity
from .._typing import TypeVar
from ._type_aliases import RealQuantityTy

logger = logging.getLogger(__name__)


class classproperty(property):
    """Decorator for defining class-level properties."""

    def __get__(self, _, owner_cls=None):
        """Return instance attribute."""
        return self.fget(owner_cls)  # pyright: ignore[reportOptionalCall]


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
