"""Control environment settings for PyZemax."""

from contextlib import contextmanager
import logging
from typing import Literal

from rich.default_styles import DEFAULT_STYLES
from rich.logging import RichHandler
from rich.style import Style
from rich.theme import Theme
import rich.themes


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
    log_datefmt: str | None = "[%X]",
    log_showpath: bool = True,
    rich_tracebacks: bool = True,
):
    """Configure PyZemax run-time environment settings.

    This function can be called immediately after importing PyZemax to set-up
    some useful environment settings.

    Parameters
    ----------
    log_level : int | Literal["DEBUG", "INFO", "WARN", "ERROR", "CRITICAL", "FATAL"]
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

    # TODO (sjr) RichHandler results in big vertical gaps between each log entry in Jupyter
    #            environment. Until this is fixed (will it be fixed?) in rich, may want to
    #            derive from RichHandler and only apply the highlighter parts without using
    #            the _log_render stuff it uses (which is probably where this issue arises).

    logging.basicConfig(
        level=log_level,
        format="%(message)s",
        datefmt=log_datefmt,
        handlers=[
            RichHandler(
                show_time=log_datefmt is not None,
                show_path=log_showpath,
                rich_tracebacks=rich_tracebacks,
                enable_link_path=not is_jpy,
            ),
        ],
    )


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
