"""Control environment settings for PyZOS."""

from contextlib import contextmanager
import logging
from typing import Literal


class _ColorFormatter(logging.Formatter):
    """Custom formatter to color-code log entries by their level."""

    COLORS = {
        logging.DEBUG: "\033[94m",  # Blue
        logging.INFO: "\033[0m",
        logging.WARNING: "\033[93m",  # Yellow
        logging.ERROR: "\033[91m",  # Red
        logging.CRITICAL: "\033[95m",  # Magenta
    }
    RESET = "\033[0m"

    def format(self, record: logging.LogRecord) -> str:
        """Format the specified record as text."""
        color = self.COLORS.get(record.levelno, self.RESET)
        message = super().format(record)
        return f"{color}{message}{self.RESET}"


class _JupyterColorHandler(logging.StreamHandler):
    """Handle logging records when in a Jupyter / IPython environment."""

    def __init__(self, log_format: str):
        """Initialize the handler."""
        super().__init__()
        self.__log_format = log_format

    def emit(self, record: logging.LogRecord):
        """Log the record using the `_ColorFormatter` above."""
        formatter = _ColorFormatter(self.__log_format)
        self.setFormatter(formatter)
        super().emit(record)


def is_jupyter():
    """Check if code is currently executing inside a Jupter or IPython environment.

    Returns
    -------
    flag : bool
        True if in a Jupyter / IPython environment, False otherwise.
    """
    try:
        from IPython import get_ipython

        shell = get_ipython()
        return shell is not None and "IPKernelApp" in shell.config
    except ImportError:
        return False


# TODO (sjr) Add any other necessary stuff to this, e.g., options for logging to
#            a file, plotting style defaults, etc.
def configure(
    log_level: int | Literal["DEBUG", "INFO", "WARN", "ERROR", "CRITICAL", "FATAL"] = "INFO",
    log_format: str = "[%(levelname)s] (%(name)s): %(message)s",
):
    """Configure PyZOS run-time environment settings.

    This function can be called immediately after importing PyZOS to set-up
    some useful environment settings.

    Parameters
    ----------
    log_level : int | Literal["DEBUG", "INFO", "WARN", "ERROR", "CRITICAL", "FATAL"]
        The logging level to which to set the root logger.

        Default: "INFO", such that ``logging.INFO`` is the level used.

    log_format : str
        Format of the log messages.
    """
    logger = logging.getLogger()
    if isinstance(log_level, str):
        log_level = getattr(logging, log_level)
    logger.setLevel(log_level)
    if is_jupyter() and not logger.hasHandlers():
        logger.addHandler(_JupyterColorHandler(log_format))
    else:
        logging.basicConfig(level=log_level, format=log_format)


@contextmanager
def temp_log_level(
    level: int | Literal["DEBUG", "INFO", "WARN", "ERROR", "CRITICAL", "FATAL"],
    logger_name: str = None,
):
    """Context manager to temporarily change the logging level of a logger.

    Parameters
    ----------
    level : int | Literal["DEBUG", "INFO", "WARN", "ERROR", "CRITICAL", "FATAL"]
        Temporary log level to change to. Use a constant from the :mod:`logging` module,
        e.g. ``logging.WARN``, or a string corresponding to one of these (e.g. "WARN").

    logger_name : str
        Name of the logger to change.

        Default: None, such that the root logger is used.
    """
    logger = logging.getLogger(logger_name)
    prev_level = logger.getEffectiveLevel()
    if isinstance(level, str):
        level = getattr(logging, level)
    logger.setLevel(level)
    try:
        yield
    finally:
        logger.setLevel(prev_level)
