"""Control environment settings for PyZemax."""

from contextlib import contextmanager
import logging
from typing import Literal

from rich.default_styles import DEFAULT_STYLES
from rich.logging import RichHandler
from rich.style import Style
from rich.theme import Theme
import rich.themes

from . import LOGGER

_TY_LOG_LEVELS = Literal["TRACE", "DEBUG", "INFO", "WARN", "ERROR", "CRITICAL", "FATAL"]
_TRACE_LOG_LEVEL = 5


def _log_trace(logger: logging.Logger, message: str, *args, **kwargs):
    if logger.isEnabledFor(_TRACE_LOG_LEVEL):
        kwargs.setdefault("stacklevel", 2)
        logger._log(_TRACE_LOG_LEVEL, message, args, **kwargs)


# Make a new log-level, below DEBUG, named "TRACE"
if "TRACE" not in logging.getLevelNamesMapping():
    logging.addLevelName(_TRACE_LOG_LEVEL, "TRACE")
    logging.Logger.trace = _log_trace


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
    log_level: int | _TY_LOG_LEVELS = "INFO",
    log_datefmt: str | None = "[%X]",
    log_showpath: bool = True,
    rich_tracebacks: bool = True,
):
    """Configure PyZemax run-time environment settings.

    This function can be called immediately after importing PyZemax to set-up
    some useful environment settings.

    Parameters
    ----------
    log_level : int | Literal["TRACE", "DEBUG", "INFO", "WARN", "ERROR", "CRITICAL", "FATAL"]
        The logging level to which to set the root logger.

        Default: "INFO", such that ``logging.INFO`` is the level used.

    log_datefmt : str | None
        Use the specified date/time format. Set to ``None`` to omit date/time column in the logs.

        Default: `"[%X]"`, such that the time is shown and the date is omitted.

    log_showpath : bool
        Whether to show the path to the original log call for each log entry.

        Default: True

    rich_tracebacks : bool
        Whether to enable tracebacks with syntax highlighting and formatting, provided
        via :class:`rich.logging.RichHandler`.

        Default: True
    """
    is_jpy = is_jupyter()
    if is_jpy:
        # The default "blue" defined for INFO level logging in rich is hard to read
        # on a dark background, so here is a workaround to re-define the style for
        # this entry and re-set the default rich theme accordingly.
        DEFAULT_STYLES["logging.level.info"] = Style(color="steel_blue")
        rich.themes.DEFAULT = Theme(DEFAULT_STYLES)

    handler = RichHandler(
        show_time=log_datefmt is not None,
        show_path=log_showpath,
        rich_tracebacks=rich_tracebacks,
        enable_link_path=not is_jpy,
    )
    formatter = logging.Formatter(fmt="%(message)s", datefmt=log_datefmt)
    handler.setFormatter(formatter)
    LOGGER.addHandler(handler)
    LOGGER.setLevel(log_level)


@contextmanager
def temp_log_level(level: int | _TY_LOG_LEVELS, logger_name: str | None = "package"):
    """Context manager to temporarily change the logging level of a logger.

    Parameters
    ----------
    level : int | Literal["TRACE", "DEBUG", "INFO", "WARN", "ERROR", "CRITICAL", "FATAL"]
        Temporary log level to change to. Use a constant from the :mod:`logging` module,
        e.g. ``logging.WARN``, or a string corresponding to one of these (e.g. "WARN").

    logger_name : str
        Name of the logger to change.

        If set to `None`, then the root logger will be used.

        Default: "package", such that the root PyZemax package logger is used.
    """
    if logger_name and logger_name.casefold() == "package":
        logger = LOGGER
    else:
        logger = logging.getLogger(logger_name)
    prev_level = logger.getEffectiveLevel()
    logger.setLevel(level)
    try:
        yield
    finally:
        logger.setLevel(prev_level)
