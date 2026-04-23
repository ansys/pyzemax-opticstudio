# flake8: noqa

"""Internal typing extensions for help with backwards compatibility."""

try:
    # Prefer stdlib when available
    from typing import Self
except ImportError:  # python < 3.11
    from typing_extensions import Self

try:
    # Use backport implementation to support TypeVar(default=...) consistently
    from typing_extensions import TypeVar
except ImportError:
    from typing import TypeVar
