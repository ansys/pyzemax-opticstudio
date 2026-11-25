# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
#
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Control environment settings for PyZemax."""

from contextlib import contextmanager
import inspect
import logging
import os
from pathlib import Path
import sys
from typing import TYPE_CHECKING, Literal, Optional

import ansys.tools.common.report as pyansys_report
from rich.console import Console
from rich.default_styles import DEFAULT_STYLES
from rich.logging import RichHandler
from rich.style import Style
from rich.theme import Theme
import rich.themes

from . import LOGGER
from .enums.logs import ActionSystemStatusLogVerbosity, _Ty_ActionSystemStatusLogVerbosity
from .utilities.reqs import requires_package

if TYPE_CHECKING:
    from pyvista.jupyter import JupyterBackendOptions

logger = logging.getLogger(__name__)

_Ty_SysStatVerbosity = ActionSystemStatusLogVerbosity | _Ty_ActionSystemStatusLogVerbosity

_TY_LOG_LEVELS = Literal["TRACE", "DEBUG", "DETAIL", "INFO", "WARN", "WARNING", "ERROR", "CRITICAL", "FATAL"]
_TRACE_LOG_LEVEL = 5
_DETAIL_LOG_LEVEL = 15


def _log_trace(logger: logging.Logger, message: str, *args, **kwargs):
    if logger.isEnabledFor(_TRACE_LOG_LEVEL):
        kwargs.setdefault("stacklevel", 2)
        logger._log(_TRACE_LOG_LEVEL, message, args, **kwargs)


def _log_detail(logger: logging.Logger, message: str, *args, **kwargs):
    if logger.isEnabledFor(_DETAIL_LOG_LEVEL):
        kwargs.setdefault("stacklevel", 2)
        logger._log(_DETAIL_LOG_LEVEL, message, args, **kwargs)


def _get_level_names_mapping():
    if sys.version_info.minor < 11:
        return {name: level for level, name in logging._levelToName.items()}
    else:
        return logging.getLevelNamesMapping()


# Make a new log-level, below DEBUG, named "TRACE"
if "TRACE" not in _get_level_names_mapping():
    logging.addLevelName(_TRACE_LOG_LEVEL, "TRACE")
    setattr(logging.Logger, "trace", _log_trace)
# Make a new log-level, between DEBUG and INFO, named "DETAIL"
if "DETAIL" not in _get_level_names_mapping():
    logging.addLevelName(_DETAIL_LOG_LEVEL, "DETAIL")
    setattr(logging.Logger, "detail", _log_detail)


def logtrace(logger: logging.Logger, message: str, *args, **kwargs):
    """Log a message with level TRACE on the specified logger.

    Parameters
    ----------
    logger : :class:`logging.Logger`
        The logger to log the message to.

    message : str
        The log message format string.

    *args
        Arguments for the log message format string.

    **kwargs
        Keyword arguments for the log message.
    """
    kwargs.setdefault("stacklevel", 3)
    getattr(logger, "trace")(message, *args, **kwargs)


def logdetail(logger: logging.Logger, message: str, *args, **kwargs):
    """Log a message with level DETAIL on the specified logger.

    Parameters
    ----------
    logger : :class:`logging.Logger`
        The logger to log the message to.

    message : str
        The log message format string.

    *args
        Arguments for the log message format string.

    **kwargs
        Keyword arguments for the log message.
    """
    kwargs.setdefault("stacklevel", 3)
    getattr(logger, "detail")(message, *args, **kwargs)


def is_jupyter() -> bool:
    """Check if code is currently executing inside a Jupyter or IPython environment.

    Returns
    -------
    flag : bool
        True if in a Jupyter / IPython environment, False otherwise.
    """
    try:
        from IPython.core.getipython import get_ipython

        shell = get_ipython()
        return shell is not None and "IPKernelApp" in shell.config
    except ImportError:
        return False


def get_windows_theme() -> Literal["light", "dark"] | None:
    """Get the current Windows theme (light or dark), if on Windows.

    Returns
    -------
    theme : {"light", "dark"} | None
        The current Windows theme, or None if not on Windows.
    """
    if os.name != "nt":
        return None

    import winreg

    try:
        key_path = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path) as key:
            # Prefer app theme; fall back to system theme if missing
            try:
                apps_theme, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
                return "light" if apps_theme == 1 else "dark"
            except FileNotFoundError:
                pass
            try:
                sys_theme, _ = winreg.QueryValueEx(key, "SystemUsesLightTheme")
                return "light" if sys_theme == 1 else "dark"
            except FileNotFoundError:
                pass
    except OSError:
        pass
    return "light"


def get_current_theme(default: Optional[Literal["light", "dark"]] = None) -> Literal["light", "dark"] | None:
    """Get the current theme for PyZemax, if set.

    Parameters
    ----------
    default : {"light", "dark"} | None
        The default value to return if the current theme is not set.

        Default: None

    Returns
    -------
    theme : {"light", "dark"} | None
        The current theme for PyZemax, or the default value if not set.
    """
    from . import _SESSION

    return _SESSION.theme or default


@requires_package("pyvista", opt_group="graphics")
@requires_package("matplotlib", opt_group="graphics")
def use_light_theme():
    """Set the visualization theme to a light theme for both matplotlib and PyVista."""
    import matplotlib.pyplot as plt
    import pyvista as pv

    from . import _SESSION
    from .utilities.plotting import load_style_sheet

    plt.style.use("default")  # reset to default matplotlib style
    load_style_sheet("pyzemax-default")
    pv.set_plot_theme("default")
    _SESSION.theme = "light"
    if _SESSION.pyvista_jupyter_backend is not None:
        pv.set_jupyter_backend(_SESSION.pyvista_jupyter_backend)

    logger.info("Set PyZemax visualization theme to 'light' mode.")


@requires_package("pyvista", opt_group="graphics")
@requires_package("matplotlib", opt_group="graphics")
def use_dark_theme():
    """Set the visualization theme to a dark theme for both matplotlib and PyVista."""
    import matplotlib.pyplot as plt
    import pyvista as pv

    from . import _SESSION
    from .utilities.plotting import load_style_sheet

    plt.style.use("dark_background")  # reset to default matplotlib dark style
    load_style_sheet("pyzemax-dark")
    pv.set_plot_theme("dark")
    _SESSION.theme = "dark"
    if _SESSION.pyvista_jupyter_backend is not None:
        pv.set_jupyter_backend(_SESSION.pyvista_jupyter_backend)

    logger.info("Set PyZemax visualization theme to 'dark' mode.")


class SkipRenderableFilter(logging.Filter):
    """Logging filter to skip log records with a 'renderable' attribute set to True."""

    def filter(self, record: logging.LogRecord) -> bool:
        """Decide whether to log the specified record.

        Parameters
        ----------
        record : :class:`logging.LogRecord`
            The log record to evaluate.

        Returns
        -------
        flag : bool
            True if the record should be logged, False otherwise.
        """
        return not getattr(record, "renderable", False)


class SkipRenderableIfJupyterFilter(logging.Filter):
    """Logging filter to skip log records with a 'renderable' attribute set to True if in Jupyter."""

    def filter(self, record: logging.LogRecord) -> bool:
        """Decide whether to log the specified record.

        Parameters
        ----------
        record : :class:`logging.LogRecord`
            The log record to evaluate.

        Returns
        -------
        flag : bool
            True if the record should be logged, False otherwise.
        """
        if is_jupyter():
            return not getattr(record, "renderable", False)
        return True


def auto_configure(
    *,
    log_level: int | _TY_LOG_LEVELS = "DETAIL",
    log_to_stream: Literal["stdout", "stderr"] | bool = "stdout",
    log_to_file: Path | str | bool = False,
    log_file_open_mode: Literal["w", "wt", "tw", "a", "at", "ta", "x", "xt", "tx"] = "a",
    log_datefmt: str | None = "[%X]",
    log_showpath: bool = True,
    log_system_status_verbosity: _Ty_SysStatVerbosity = ActionSystemStatusLogVerbosity.All,
    log_disable_nyi_warnings: bool = False,
    theme: Literal["auto", "light", "dark"] | None = "auto",
    pyvista_jupyter_backend: Optional["JupyterBackendOptions"] = "trame",
    rich_tracebacks: bool = True,
):
    """Configure PyZemax run-time environment settings with a sensible set of defaults.

    This function can be called immediately after importing PyZemax to automatically set-up
    some useful environment settings such as logging, and plotting styles.

    Parameters
    ----------
    log_level : int | {"TRACE", "DEBUG", "DETAIL", "INFO", "WARNING", "ERROR", "CRITICAL", "FATAL"}
        The logging level to which to set the root package logger.

        Default: "DETAIL"

    log_to_stream : {"stdout", "stderr"} | bool
        Whether to log to a stream, with optional specification of which standard stream to use.

        Setting this to ``True`` has the same effect as "stdout"; both translating to using
        ``sys.stdout`` as the stream to log to.

        Default: "stdout"

    log_to_file : pathlib.Path | str | bool
        Whether to log to a file, with optional specification of the file path.

        If this is set to ``True``, then:

        - if the current environment is IPython (such as a Jupyter Notebook) or a shell, the log-file
          is named as "messages.pyzemax.log" in the current working directory.
        - otherwise, the log-file is given a path and name equal to the file from which this function
          was called, and with a ".pyzemax.log" extension.

        Default: False, such that no file-based logging is set up.

    log_file_open_mode : {"w", "wt", "tw", "a", "at", "ta", "x", "xt", "tx"}
        The mode for opening the log file if ``log_to_file`` evaluates to a true value. See
        the standard Python :func:`open` function docs for details on this argument.

        This argument is ignored if ``log_to_file`` is False.

        Default: "a", such that the specified log-file (or default log-file if `log_to_file == True`)
        is opened in append-mode. This retains any existing data in the log-file, appending messages
        to the end of it.

    log_datefmt : str | None
        Use the specified date/time format. Set to ``None`` to omit date/time column in the logs.

        Default: "[%X]", which shows only the time in HH:MM:SS format.

    log_showpath : bool
        Whether to show the path to the original log call for each log entry.

        This argument only applies to stream logging mode, it is not used for file logging.

        Default: True

    log_system_status_verbosity : :class:`.ActionSystemStatusLogVerbosity` | str
        The verbosity level for actions which result in logged system status messages.

        Default: "All", which logs all system status messages for actions that trigger them.

    log_disable_nyi_warnings : bool
        Whether to switch off logger warnings indicating not-yet-implemented features.

        Setting this to true can reduce the noise in some logs.

        Default: False

    theme : {"auto", "light", "dark"} | None
        The theme to use for plotting, which sets both the matplotlib and PyVista themes.

        If set to "auto", then the theme is selected based on the current Windows theme (if on Windows).

        Default: "auto"

    pyvista_jupyter_backend : {"static", "client", "server", "trame", "html", "none"} | None
        The PyVista Jupyter backend to use for PyVista-based plotting when in a Jupyter environment. See
        :func:`pyvista.set_jupyter_backend` for details on the options for this argument.

        This argument is ignored if not in a Jupyter environment.

        Default: "trame", which provides the full Trame-based backend that combines both 'server' and 'client'
        into one backend.

    rich_tracebacks : bool
        Whether to enable tracebacks with syntax highlighting and formatting, provided
        via :class:`rich.logging.RichHandler`.

        This argument only applies to stream logging mode, it is not used for file logging.

        Default: True
    """
    return configure(
        log_level=log_level,
        log_to_stream=log_to_stream,
        log_to_file=log_to_file,
        log_file_open_mode=log_file_open_mode,
        log_datefmt=log_datefmt,
        log_showpath=log_showpath,
        log_system_status_verbosity=log_system_status_verbosity,
        log_disable_nyi_warnings=log_disable_nyi_warnings,
        theme=theme,
        pyvista_jupyter_backend=pyvista_jupyter_backend,
        rich_tracebacks=rich_tracebacks,
    )


def configure(
    *,
    log_level: int | _TY_LOG_LEVELS | None = None,
    log_to_stream: Literal["stdout", "stderr"] | bool = False,
    log_to_file: Path | str | bool = False,
    log_file_open_mode: Literal["w", "wt", "tw", "a", "at", "ta", "x", "xt", "tx"] = "a",
    log_datefmt: str | None = None,
    log_showpath: bool = False,
    log_system_status_verbosity: _Ty_SysStatVerbosity | None = None,
    log_disable_nyi_warnings: bool = False,
    theme: Literal["auto", "light", "dark"] | None = None,
    pyvista_jupyter_backend: Optional["JupyterBackendOptions"] = None,
    rich_tracebacks: bool = False,
):
    """Configure PyZemax run-time environment settings.

    Calling this function with no arguments is effectively a no-op, as nothing is
    configured in the default case.

    .. hint::

        This function is intended for users wanting to customize the environment settings
        carefully. If you just want to automatically configure these settings to some
        sensible defaults, use :func:`.auto_configure`.

    Parameters
    ----------
    log_level : int | {"TRACE", "DEBUG", "DETAIL", "INFO", "WARNING", "ERROR", "CRITICAL", "FATAL"}
        The logging level to which to set the root package logger.

        Default: None, such that the log-level of the package logger is not changed.

    log_to_stream : {"stdout", "stderr"} | bool
        Whether to log to a stream, with optional specification of which standard stream to use.

        Setting this to ``True`` has the same effect as "stdout"; both translating to using
        ``sys.stdout`` as the stream to log to.

        Default: False, such that no stream-based logging is set up.

    log_to_file : pathlib.Path | str | bool
        Whether to log to a file, with optional specification of the file path.

        If this is set to ``True``, then:

        - if the current environment is IPython (such as a Jupyter Notebook) or a shell, the log-file
          is named as "messages.pyzemax.log" in the current working directory.
        - otherwise, the log-file is given a path and name equal to the file from which this function
          was called, and with a ".pyzemax.log" extension.

        Default: False, such that no file-based logging is set up.

    log_file_open_mode : {"w", "wt", "tw", "a", "at", "ta", "x", "xt", "tx"}
        The mode for opening the log file if ``log_to_file`` evaluates to a true value. See
        the standard Python :func:`open` function docs for details on this argument.

        This argument is ignored if ``log_to_file`` is False.

        Default: "a", such that the specified log-file (or default log-file if `log_to_file == True`)
        is opened in append-mode. This retains any existing data in the log-file, appending messages
        to the end of it.

    log_datefmt : str | None
        Use the specified date/time format. Set to ``None`` to omit date/time column in the logs.

        Default: None

    log_showpath : bool
        Whether to show the path to the original log call for each log entry.

        This argument only applies to stream logging mode, it is not used for file logging.

        Default: False

    log_system_status_verbosity : _Ty_SysStatVerbosity | None
        The verbosity level for actions which result in logged system status messages.

        Default: None

    log_disable_nyi_warnings : bool
        Whether to switch off logger warnings indicating not-yet-implemented features.

        Setting this to true can reduce the noise in some logs.

        Default: False

    theme : {"auto", "light", "dark"} | None
        The theme to use for plotting, which sets both the matplotlib and PyVista themes.

        If set to "auto", then the theme is selected based on the current Windows theme (if on Windows).

        Default: None

    pyvista_jupyter_backend : {"static", "client", "server", "trame", "html", "none"} | None
        The PyVista Jupyter backend to use for PyVista-based plotting when in a Jupyter environment. See
        :func:`pyvista.set_jupyter_backend` for details on the options for this argument.

        This argument is ignored if not in a Jupyter environment.

        Default: None, such that the PyVista Jupyter backend is not changed. If you want to set
        this to a specific value (e.g. "trame") by default when in a Jupyter environment, use
        :func:`.auto_configure` instead of this function.

    rich_tracebacks : bool
        Whether to enable tracebacks with syntax highlighting and formatting, provided
        via :class:`rich.logging.RichHandler`.

        This argument only applies to stream logging mode, it is not used for file logging.

        Default: False
    """
    from . import _SESSION
    from .utilities.plotting import register_cet_colormaps

    if log_level is not None:
        LOGGER.setLevel(log_level)

    is_jpy = is_jupyter()

    if log_to_stream:
        DEFAULT_STYLES["logging.level.detail"] = Style(color="steel_blue1")
        if is_jpy:
            # The default "blue" defined for INFO level logging in rich is hard to read
            # on a dark background, so here is a workaround to re-define the style for
            # this entry and re-set the default rich theme accordingly.
            DEFAULT_STYLES["logging.level.info"] = Style(color="steel_blue")
        rich.themes.DEFAULT = Theme(DEFAULT_STYLES)

        match log_to_stream:
            case "stdout" | True:
                stderr = False
            case "stderr":
                stderr = True
            case _:
                raise ValueError()

        existing_rich_handler = next((h for h in LOGGER.handlers if isinstance(h, RichHandler)), None)
        if existing_rich_handler is not None:
            LOGGER.removeHandler(existing_rich_handler)

        handler = RichHandler(
            console=Console(stderr=stderr),
            show_time=log_datefmt is not None,
            show_path=log_showpath,
            rich_tracebacks=rich_tracebacks,
            enable_link_path=not is_jpy,
        )
        handler.setFormatter(logging.Formatter(fmt="%(message)s", datefmt=log_datefmt))
        handler.addFilter(SkipRenderableIfJupyterFilter())

        LOGGER.addHandler(handler)

    if log_to_file:
        if log_to_file == True:
            if is_jpy:
                filename = Path(os.getcwd()) / "messages"
            else:
                # Get the file path of the stack frame which called configure
                frame_stack = inspect.stack()
                caller_frame = frame_stack[1]
                if caller_frame.function == "auto_configure":
                    caller_frame = frame_stack[2]
                filename = caller_frame.filename
                if "<" in filename or ">" in filename:
                    # this means we're in a shell (so there is no file)
                    filename = Path(os.getcwd()) / "messages"
            log_to_file = Path(filename).with_suffix(".pyzemax.log")

        log_to_file = Path(log_to_file).resolve()

        existing_file_handler = next((h for h in LOGGER.handlers if isinstance(h, logging.FileHandler)), None)
        if existing_file_handler is not None and existing_file_handler.baseFilename != str(log_to_file):
            LOGGER.removeHandler(existing_file_handler)

        handler = logging.FileHandler(log_to_file, encoding="utf-8", mode=log_file_open_mode)
        handler.addFilter(SkipRenderableFilter())
        handler.setFormatter(
            logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                datefmt=log_datefmt,
            )
        )

        if "a" in log_file_open_mode:
            action = "appended"
        else:
            action = "written"
        LOGGER.info("Log messages will be %s to the file: '%s'", action, log_to_file)

        LOGGER.addHandler(handler)

    action_system_status_log_verbosity(log_system_status_verbosity)

    if theme is not None:
        try:
            import matplotlib  # noqa: F401
            import pyvista  # noqa: F401
        except ImportError:
            LOGGER.warning(
                "Ignoring theme '%s' because matplotlib and/or pyvista is not installed."
                "\n\nTo install the graphical dependency packages for PyZemax, run:"
                "\n    pip install ansys-zemax-opticstudio[graphics]",
                theme,
            )
            theme = None

        if theme == "auto":
            env_override = os.environ.get("PYZEMAX_THEME")
            if env_override is not None:
                env_override = env_override.lower()
                if env_override not in ("light", "dark"):
                    env_override = None
            theme = env_override or get_windows_theme()
            if env_override:
                LOGGER.debug("Environment override for theme detected: %s", env_override)
            else:
                LOGGER.debug("Auto-detected Windows theme: %s", theme)
        match theme:
            case None:
                pass
            case "light":
                use_light_theme()
            case "dark":
                use_dark_theme()
            case _:
                raise ValueError(f"Invalid value for 'theme': {theme!r}")

    if pyvista_jupyter_backend and is_jpy:
        try:
            import pyvista as pv

            pv.set_jupyter_backend(pyvista_jupyter_backend)
            _SESSION.pyvista_jupyter_backend = pyvista_jupyter_backend
            LOGGER.info("Set PyVista Jupyter backend to '%s'.", pyvista_jupyter_backend)
        except ImportError:
            LOGGER.warning(
                "Ignoring PyVista Jupyter backend '%s' because pyvista is not installed."
                "\n\nTo install the graphical dependency packages for PyZemax, run:"
                "\n    pip install ansys-zemax-opticstudio[graphics]",
                pyvista_jupyter_backend,
            )

    if not register_cet_colormaps():
        LOGGER.warning(
            "Failed to register colorcet colormaps for visualizations because colorcet is not installed."
            "\n\nTo install the graphical dependency packages for PyZemax, run:"
            "\n    pip install ansys-zemax-opticstudio[graphics]"
        )

    _SESSION.enable_not_yet_impl_log_warnings = not log_disable_nyi_warnings

    LOGGER.debug("%s", _SESSION)
    try:
        if LOGGER.isEnabledFor(logging.DEBUG):
            LOGGER.debug("%s", pyansys_report.Report())
    except Exception as e:
        LOGGER.warning("Failed to generate PyAnsys environment report: %s", e)


def are_nyi_warnings_enabled(value: bool | None = None) -> bool:
    """Check if not-yet-implemented warnings are enabled in the logger.

    Parameters
    ----------
    value : bool | None
        If specified, set the not-yet-implemented warnings enabled flag to this value.

        Default: None, such that the value is not changed.

    Returns
    -------
    flag : bool
        True if not-yet-implemented warnings are enabled, False otherwise.
    """
    from . import _SESSION

    if value is not None:
        _SESSION.enable_not_yet_impl_log_warnings = bool(value)

    return _SESSION.enable_not_yet_impl_log_warnings


def action_system_status_log_verbosity(value: _Ty_SysStatVerbosity | None = None) -> ActionSystemStatusLogVerbosity:
    """Get or set the current verbosity level for action system status logging.

    Parameters
    ----------
    value : :class:`.enums.logs.ActionSystemStatusLogVerbosity` | None
        New verbosity level for action system status logging. If set to None, the verbosity level is not changed.

        Default: None

    Returns
    -------
    verbosity : :class:`.enums.logs.ActionSystemStatusLogVerbosity`
        Current verbosity level for action system status logging.
    """
    from . import _SESSION

    if value is not None:
        if isinstance(value, str):
            value = ActionSystemStatusLogVerbosity[value]
        _SESSION.system_status_log_verbosity = value

    return _SESSION.system_status_log_verbosity


@contextmanager
def temp_action_system_status_log_verbosity(value: _Ty_SysStatVerbosity):
    """Context manager to temporarily change the action system status log verbosity level.

    Parameters
    ----------
    value : :class:`.enums.logs.ActionSystemStatusLogVerbosity`
        Temporary verbosity level to change to.
    """
    from . import _SESSION

    prev_value = _SESSION.system_status_log_verbosity
    if isinstance(value, str):
        value = ActionSystemStatusLogVerbosity[value]
    _SESSION.system_status_log_verbosity = value
    try:
        yield
    finally:
        _SESSION.system_status_log_verbosity = prev_value


@contextmanager
def temp_log_level(level: int | _TY_LOG_LEVELS, logger_name: str | None = "package"):
    """Context manager to temporarily change the logging level of a logger.

    Parameters
    ----------
    level : int | {"TRACE", "DEBUG", "DETAIL", "INFO", "WARNING", "ERROR", "CRITICAL", "FATAL"}
        Temporary log level to change to. Use a constant from the :mod:`logging` module,
        e.g. ``logging.WARNING``, or a string corresponding to one of these (e.g. "WARNING").

    logger_name : str | None
        Name of the logger to change.

        If set to ``None``, then the root logger is used.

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


@contextmanager
def tighten_log_level(level: int | _TY_LOG_LEVELS, logger_name: str | None = "package"):
    """Context manager to temporarily tighten the logging level of a logger.

    This function only changes the log level if the specified level is more restrictive
    than the current log level of the logger.

    Parameters
    ----------
    level : int | {"TRACE", "DEBUG", "DETAIL", "INFO", "WARNING", "ERROR", "CRITICAL", "FATAL"}
        Temporary log level to change to. Use a constant from the :mod:`logging` module,
        e.g. ``logging.WARNING``, or a string corresponding to one of these (e.g. "WARNING").

    logger_name : str | None
        Name of the logger to change.

        If set to ``None``, then the root logger is used.

        Default: "package", such that the root PyZemax package logger is used.
    """
    if logger_name and logger_name.casefold() == "package":
        logger = LOGGER
    else:
        logger = logging.getLogger(logger_name)

    if isinstance(level, str):
        level = _get_level_names_mapping()[level.upper()]

    prev_level = logger.getEffectiveLevel()
    if level > prev_level:
        logger.setLevel(level)
    try:
        yield
    finally:
        logger.setLevel(prev_level)


@contextmanager
def suppress_logs(logger_name: str | None = "package"):
    """Context manager to temporarily suppress all log messages from a logger.

    Parameters
    ----------
    logger_name : str | None
        Name of the logger to suppress.

        If set to ``None``, then the root logger is used.

        Default: "package", such that the root PyZemax package logger is used.
    """
    max_level = max(_get_level_names_mapping().values())
    with tighten_log_level(max_level + 1, logger_name=logger_name):
        yield
