"""A package wrapping the Ansys Zemax OpticStudio API (ZOS-API)."""

try:
    from .__version__ import __version__
except ImportError:
    __version__ = "?.?.?"


from .session import _ZOSSession

# Make the session to be referenced during
# execution of current Python kernel
_SESSION = _ZOSSession()

from . import analysis
from .enums.analyses import AnalysisType
from .launcher import close_zos, launch_zos
