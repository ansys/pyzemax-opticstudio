"""A package wrapping the Ansys Zemax OpticStudio API (ZOS-API)."""

try:
    from .__version__ import __version__
except ImportError:
    __version__ = "?.?.?"

import logging

LOGGER = logging.getLogger(__package__)
LOGGER.addHandler(logging.NullHandler())

import pint as _pint

ureg = _pint.UnitRegistry(cache_folder=":auto:")
_pint.set_application_registry(ureg)
Quantity = ureg.Quantity
Unit = ureg.Unit

from .session import _ZOSSession

# Make the session to be referenced during
# execution of current Python kernel
_SESSION = _ZOSSession()

from . import analysis
from .enums.analyses import AnalysisType
from .env import configure
from .launcher import close_zos, launch_zos, link_zos
