"""Utility functions for generating settings data for analyses and tools."""

from .misc import is_iterable


def _generate_settings(**kwargs) -> dict[str]:
    """Construct a dict of settings, populated only if values are not None."""
    d = {}
    for k, v in kwargs.items():
        if v is None:
            continue

        if is_iterable(v):
            if len(v) != 2:
                raise ValueError()

            value, validator = v
            if not callable(validator):
                raise TypeError()

            if value is None:
                continue

            value = validator(value)
            if value is not None:
                d[k] = value
        else:
            d[k] = v

    return d
