# flake8: noqa

"""Internal typing extensions for help with backwards compatibility."""

try:
    from typing import Self, TypeVar
except ImportError:  # python < 3.12
    from typing_extensions import Self, TypeVar
