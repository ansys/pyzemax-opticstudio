"""Miscellaneous utility functions and classes."""


class classproperty(property):
    """Decorator for defining class-level properties."""

    def __get__(self, _, owner_cls):
        """Return instance attribute."""
        return self.fget(owner_cls)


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
