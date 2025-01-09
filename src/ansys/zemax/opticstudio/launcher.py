"""Functions for launching the application and creating necessary wrapper objects."""

import logging
import os
from pathlib import Path
import re
from typing import Literal
import warnings

from . import _SESSION
from .utilities.misc import is_path_like

logger = logging.getLogger(__name__)


def get_zos():
    """Retrieve the :class:`.ZOS` instance of the current session.

    .. hint::

        This could be used in more complex user-programs to obtain a handle to the
        ZOS session instance, rather than needing to carry this object around.

        Remember that one can access any open optical system, including the
        :attr:`.ZOS.primary_system`, via the :class:`.ZOS` object.

    Returns
    -------
    zos : :class:`.ZOS`
        The currently active ZOS object.

    Raises
    ------
    ex : RuntimeError
        If a session is not currently active.
    """
    if not _SESSION.active:
        raise RuntimeError(
            "The session is currently inactive, there is no ZOS instance to retrieve. Use "
            "zmx.launch_zos() to launch a new AZOS instance, or zmx.link_zos() to "
            "connect to an AZOS application instance which is running in interactive mode."
        )

    return _SESSION.zos


def launch_zos(
    version: Literal["stable", "latest"] | str | Path = "stable",
    *,
    load: str | Path | None = None,
):
    """Launch a new Ansys Zemax OpticStudio instance from the local machine.

    This function will first establish a connection to the ZOS-API, loading the relevant
    DLLs as modules, then it will launch a new OpticStudio application instance. If you
    want to connect to an existing, running OpticStudio instance then you should use the
    :func:`.link_zos` function instead.

    If you have multiple OpticStudio versions installed, then you can use the argument
    `version` to specify which one to use. See parameters section below for details.

    Use :func:`.close_zos`, after calling this, to close the application, the connection
    to the ZOS-API, and clean up the session cache. Alternatively, call this function in a
    context-managed scope to handle this resource management automatically:

    .. code:: python

        import ansys.zemax.opticstudio as zmx

        with zmx.launch_zos() as zos:
            # Perform tasks with zos...

        # The application will automatically be closed here (on exit from the with block)

    Parameters
    ----------
    version : Literal["stable", "latest"] | str | Path
        An optional override for the Ansys Zemax OpticStudio version to use. The Program
        Files directory will be searched for a corresponding directory with the specified
        version number.

        This should be formatted as ``"<YY>R<v>"``, or ``"<YY>R<v>.<nm>"``. A four-digit year,
        e.g. 2025, is also accepted. If `n` and `m` are omitted (the patch / service pack
        number), then the first OpticStudio version which matches the major version number
        will be selected. One may also include optional alpha / beta specifiers via
        ``"<YY>R<v>.<nm> <ALPHA|BETA> <YYYY>-<MM>-<DD>"``. The special strings "stable" and
        "latest" can be used instead of an explicit version number, resulting in the most
        recent release version (stable) or most recent version including pre-release candidates
        (latest), respectively.

        Alternatively, a path or path-like string can be specified here in which case the
        given path will be used to attempt to load the necessary DLLs. This should typically
        only need to be used when you have OpticStudio version(s) installed in non-standard
        locations (i.e., not in the Program Files directory).

        Default: "stable", such that the most recent release version of OpticStudio is used.

    load : str | Path | None
        An optional path to a lens file (``.zmx``) to load immediately after opening the
        application. If the root directory of this path is "Samples", then the corresponding
        file will be automatically loaded from your Zemax/Samples directory.

        Default: None

    Returns
    -------
    zos : :class:`.ZOS`
        The currently active ZOS object.

    Raises
    ------
    ex_r : RuntimeError
        If a session is already active, or if the OpticStudio executable folder could not be found.

    ex_f : FileNotFoundError
        If one or more of the API DLL(s) could not be located.
    """
    if _SESSION.active:
        raise RuntimeError(
            "A session is already active, and must be closed via zmx.close_zos(), before "
            "attempting to launch another."
        )

    try:
        zos = _SESSION.open(dll_path=_determine_path_from_azos_version(version), is_standalone=True)
    except Exception as ex:
        logger.fatal(str(ex))
        raise

    if load is not None:
        if not load:
            warnings.warn("Ignoring empty load argument passed to launch_zos")
        else:
            _handle_load_file(zos, load)

    return zos


def link_zos(
    version: Literal["stable", "latest"] | str | Path = "stable",
    *,
    load: str | Path | None = None,
    instance_id: int | None = None,
):
    """Connect to a running Ansys Zemax OpticStudio instance on the local machine.

    This function will first establish a connection to the ZOS-API, loading the relevant
    DLLs as modules, then it will connect to an existing, running OpticStudio application
    instance. If you want to launch a new OpticStudio instance then you should use the
    :func:`.launch_zos` function instead.

    If you have multiple OpticStudio versions installed, then you can use the argument
    `version` to specify which one to use. See parameters section below for details.

    Use :func:`.close_zos`, after calling this to close the connection to the ZOS-API, and
    clean up the session cache. Alternatively, call this function in a context-managed scope
    to handle this resource management automatically:

    .. code:: python

        import ansys.zemax.opticstudio as zmx

        with zmx.link_zos() as zos:
            # Perform tasks with zos...

        # The API connection will automatically be closed here (on exit from the with block), but
        # the OpticStudio application will remain open

    Parameters
    ----------
    version : Literal["stable", "latest"] | str | Path
        An optional override for the Ansys Zemax OpticStudio version to use. The Program
        Files directory will be searched for a corresponding directory with the specified
        version number.

        This should be formatted as ``"<YY>R<v>"``, or ``"<YY>R<v>.<nm>"``. A four-digit year,
        e.g. 2025, is also accepted. If `n` and `m` are omitted (the patch / service pack
        number), then the first OpticStudio version which matches the major version number
        will be selected. One may also include optional alpha / beta specifiers via
        ``"<YY>R<v>.<nm> <ALPHA|BETA> <YYYY>-<MM>-<DD>"``. The special strings "stable" and
        "latest" can be used instead of an explicit version number, resulting in the most
        recent release version (stable) or most recent version including pre-release candidates
        (latest), respectively.

        Alternatively, a path or path-like string can be specified here in which case the
        given path will be used to attempt to load the necessary DLLs. This should typically
        only need to be used when you have OpticStudio version(s) installed in non-standard
        locations (i.e., not in the Program Files directory).

        Default: "stable", such that the most recent release version of OpticStudio is used.

    load : str | Path | None
        An optional path to a lens file (``.zmx``) to load immediately after connecting to the
        application. If the root directory of this path is "Samples", then the corresponding
        file will be automatically loaded from your Zemax/Samples directory.

        Default: None

    instance_id : int | None
        Optional OpticStudio instance number to connect to.

        Default: None, such that a connection will attempt to be established with any available instance.

    Returns
    -------
    zos : :class:`.ZOS`
        The currently active ZOS object.

    Raises
    ------
    ex_r : RuntimeError
        If a session is already active, or if the OpticStudio executable folder could not be found.

    ex_f : FileNotFoundError
        If one or more of the API DLL(s) could not be located.
    """
    if _SESSION.active:
        raise RuntimeError(
            "A session is already active, and must be closed via zmx.close_zos(), before "
            "attempting to launch another."
        )

    try:
        zos = _SESSION.open(
            dll_path=_determine_path_from_azos_version(version),
            is_standalone=False,
            instance_id=instance_id,
        )
    except Exception as ex:
        logger.fatal(str(ex))
        raise

    if load is not None:
        if not load:
            warnings.warn("Ignoring empty load argument passed to link_zos")
        else:
            _handle_load_file(zos, load)

    return zos


def close_zos():
    """Shuts down the current connection to the Ansys Zemax OpticStudio application.

    If the connection was established via :func:`.launch_zos` (i.e., a new standalone application
    instance), then this will close the application before shutting down the API connection. Otherwise,
    if the connection was made via :func:`.link_zos` (i.e., linking to an already running OpticStudio
    instance), the application will remain open and this will just close the API connection.
    """
    if not _SESSION.active:
        warnings.warn("The session is currently inactive, nothing to shutdown.")
    else:
        _SESSION.close()


def where_zos_versions(only: Literal["stable", "pre-release"] = None) -> dict[str, Path]:
    """Retrieve a dict mapping AZOS versions to their installation paths.

    Parameters
    ----------
    only : Literal["stable", "pre-release"]
        Optionally match to only "stable" or only "pre-release" versions.

        Default: None

    Returns
    -------
    versions : dict[str, Path]
        The versions of AZOS which are currently installed, with their
        corresponding installation paths.

    Raises
    ------
    ex_r : RuntimeError
        If the Program Files directory could not be located.
    """
    versions = _get_installed_zos_versions()
    match only:
        case "stable":
            return {m.group().upper(): p for p, m in versions if m.group(4) is None}
        case "pre-release":
            return {m.group().upper(): p for p, m in versions if m.group(4) is not None}
        case _:
            return {m.group().upper(): p for p, m in versions}


def _compile_zos_version_pattern():
    return re.compile(r"(\d+)\s?r(\d+)(\.\d{2})?\s?((?:alpha|beta) \d{4}-\d{2}-\d{2})?")


def _get_installed_zos_versions(pattern: re.Pattern = None):
    if not pattern:
        pattern = _compile_zos_version_pattern()

    def _match_sort_key(x: tuple[Path, re.Match[str]]):
        """Sort key function for matched AZOS versions in descending order of version number."""
        _, m = x
        year = int(m.group(1))
        major = int(m.group(2))
        patch = int(m.group(3).split(".")[1])
        if rc := m.group(4):
            _, date = rc.split()
            yyyy, mm, dd = date.split("-")
            yyyy = int(yyyy)
            mm = int(mm)
            dd = int(dd)
        else:
            yyyy = mm = dd = 0

        return (-year, -major, -patch, -yyyy, -mm, -dd)

    if program_files := os.environ.get("ProgramFiles"):
        program_files = Path(program_files)
        matches: list[tuple[Path, re.Match[str]]] = []
        for subdir in program_files.iterdir():
            name = subdir.name.casefold()
            if subdir.is_dir() and name.startswith("ansys zemax opticstudio"):
                if sd_match := pattern.search(name):
                    matches.append((subdir, sd_match))

        return sorted(matches, key=_match_sort_key)

    raise RuntimeError("Could not locate Program Files directory!")


def _determine_path_from_azos_version(azos_version: str | Path):
    if is_path_like(azos_version):
        azos_version = Path(azos_version).expanduser().resolve()
        if not azos_version.is_dir():
            raise ValueError(f"The specified version path '{azos_version}' does not exist!")

        return azos_version

    pattern = _compile_zos_version_pattern()

    version = str(azos_version).casefold()
    match version:
        case "stable" | "latest":
            pass
        case _:
            if av_match := pattern.match(version):
                logger.debug("Attempting to find version matching: %s", av_match.group())
                av_year = av_match.group(1)
                if len(av_year) == 2:
                    av_year = "20" + av_year
                av_major = av_match.group(2)
                av_patch = av_match.group(3)
                av_cand = av_match.group(4)
            else:
                raise ValueError(f"Invalid version argument: '{azos_version}'")

    matches = _get_installed_zos_versions(pattern)
    if matches:
        logger.debug(
            "Detected versions: %s; installed in '%s'",
            ", ".join((m.group().upper() for _, m in matches)),
            Path(os.environ.get("ProgramFiles")),
        )

    dll_path = None
    match version:
        case "stable":
            dll_path = next((p for p, m in matches if m.group(4) is None), None)
        case "latest":
            dll_path = next((p for p, _ in matches), None)
        case _:
            for subdir, sd_match in matches:
                sd_year = sd_match.group(1)
                sd_major = sd_match.group(2)
                sd_patch = sd_match.group(3)
                sd_cand = sd_match.group(4)

                if sd_year == av_year and sd_major == av_major:
                    if (not av_patch or sd_patch == av_patch) and (
                        not av_cand or av_cand == sd_cand
                    ):
                        dll_path = subdir
                        break

    if not dll_path:
        if matches:
            msg = "The following installed versions were detected: " + ", ".join(
                (m.group().upper() for _, m in matches)
            )
        else:
            msg = (
                "There are no versions in the Program Files directory. Try specifying a "
                "manual path as the version argument if you have OpticStudio version(s) "
                "installed in a non-standard location."
            )
        raise ValueError(f"Could not locate Ansys Zemax OpticStudio {azos_version}. " + msg)
    else:
        logger.debug(
            "Determined DLL path '%s' for requested version: '%s'",
            dll_path,
            version,
        )

    return dll_path


def _handle_load_file(zos, load: str | Path):
    root, *rest = Path(load).parts
    if root == "Samples":
        zos.load_sample(Path(*rest))
    else:
        zos.load(load)
