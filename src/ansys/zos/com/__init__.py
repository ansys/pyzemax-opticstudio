try:
    from .__version__ import __version__
except ImportError:
    __version__ = "?.?.?"


from .session import _ZOSSession

# Make the session to be referenced during
# execution of current Python kernel
_SESSION = _ZOSSession()

from .launcher import launch_zos, close_zos
from . import analysis
from .enums.analyses import AnalysisType
