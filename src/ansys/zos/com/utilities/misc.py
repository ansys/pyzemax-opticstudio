"""Miscellaneous utility functions and classes."""

from collections.abc import Callable
from typing import Any


class classproperty(property):
    """Decorator for defining class-level properties."""

    def __get__(self, _, owner_cls):
        """Return instance attribute."""
        return self.fget(owner_cls)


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
