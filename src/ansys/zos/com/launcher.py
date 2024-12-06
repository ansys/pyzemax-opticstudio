"""Functions for launching the application and creating necessary wrapper objects."""

import os
from pathlib import Path
import re
import warnings

from . import _SESSION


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
            "pyzos.launch_zos() to launch a new AZOS instance, or pyzos.link_zos() to "
            "connect to an AZOS application instance which is running in interactive mode."
        )

    return _SESSION.zos


def launch_zos(azos_version: str = None, dll_path: str | Path = None, load: str | Path = None):
    """Launch a new Ansys Zemax OpticStudio instance from the local machine.

    This function will first establish a connection to the ZOS-API, loading the relevant
    DLLs as modules, then it will launch a new OpticStudio application instance. If you
    want to connect to an existing, running OpticStudio instance then you should use the
    :func:`.link_zos` function instead.

    If you have multiple OpticStudio versions installed, then you can use the argument
    `azos_version` to specify which one to use. The argument `dll_path` can be used for
    the same purpose, but requires specifying a manual path whereas `azos_version` just
    needs the AZOS version number. If neither of these are given, then the version used
    will be selected via the appropriate environment variables in the registry - so will
    typically be the latest version to be installed on the local machine.

    Use :func:`.close_zos`, after calling this, to close the application, the connection
    to the ZOS-API, and clean up the session cache. Alternatively, call this function in a
    context-managed scope to handle this resource management automatically:

    .. code:: python

        import ansys.zos.core as pyzos

        with pyzos.launch_zos() as zos:
            # Perform tasks with zos...

        # The application will automatically be closed here (on exit from the with block)

    Parameters
    ----------
    azos_version : str
        An optional override for the Ansys Zemax OpticStudio version to use. The Program
        Files directory will be searched for a corresponding directory with the specified
        version number.

        This should be formatted as ``"<YY>R<v>"``, or ``"<YY>R<v>.<nm>"``. A four-digit year,
        e.g. 2025, is also accepted. If `n` and `m` are omitted (the patch / service pack
        number), then the first OpticStudio version which matches the major version number
        will be selected. One may also include optional alpha / beta specifiers via
        ``"<YY>R<v>.<nm> <ALPHA|BETA> <YYYY>-<MM>-<DD>"``.

        This argument cannot be specified alongside `dll_path` - either one or the other, or
        neither, must be given.

        Default: None

    dll_path : str | Path
        An optional override path to use for loading the necessary API DLLs. If not
        given then these DLLs will be loaded from the users' Zemax Data root directory.

        This argument cannot be specified alongside `azos_version` - either one or the other, or
        neither, must be given.

        Default: None

    load : str | Path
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
            "A session is already active, and must be closed via pyzos.close_zos(), before "
            "attempting to launch another."
        )

    if azos_version and dll_path:
        raise ValueError(
            "Both 'azos_version' and 'dll_path' were given - only one, or neither, "
            "of these may be specified."
        )

    if azos_version:
        dll_path = _determine_path_from_azos_version(azos_version)

    zos = _SESSION.open(is_standalone=True, dll_path=dll_path)
    if load:
        _handle_load_file(zos, load)

    return zos


def link_zos(
    azos_version: str = None,
    dll_path: str | Path = None,
    load: str | Path = None,
    instance_id: int = None,
):
    """Connect to a running Ansys Zemax OpticStudio instance on the local machine.

    This function will first establish a connection to the ZOS-API, loading the relevant
    DLLs as modules, then it will connect to an existing, running OpticStudio application
    instance. If you want to launch a new OpticStudio instance then you should use the
    :func:`.launch_zos` function instead.

    If you have multiple OpticStudio versions installed, then you can use the argument
    `azos_version` to specify which one to use. The argument `dll_path` can be used for
    the same purpose, but requires specifying a manual path whereas `azos_version` just
    needs the AZOS version number. If neither of these are given, then the version used
    will be selected via the appropriate environment variables in the registry - so will
    typically be the latest version to be installed on the local machine.

    Use :func:`.close_zos`, after calling this to close the connection to the ZOS-API, and
    clean up the session cache. Alternatively, call this function in a context-managed scope
    to handle this resource management automatically:

    .. code:: python

        import ansys.zos.core as pyzos

        with pyzos.link_zos() as zos:
            # Perform tasks with zos...

        # The API connection will automatically be closed here (on exit from the with block), but
        # the OpticStudio application will remain open

    Parameters
    ----------
    azos_version : str
        An optional override for the Ansys Zemax OpticStudio version to use. The Program
        Files directory will be searched for a corresponding directory with the specified
        version number.

        This should be formatted as ``"<YY>R<v>"``, or ``"<YY>R<v>.<nm>"``. A four-digit year,
        e.g. 2025, is also accepted. If `n` and `m` are omitted (the patch / service pack
        number), then the first OpticStudio version which matches the major version number
        will be selected. One may also include optional alpha / beta specifiers via
        ``"<YY>R<v>.<nm> <ALPHA|BETA> <YYYY>-<MM>-<DD>"``.

        This argument cannot be specified alongside `dll_path` - either one or the other, or
        neither, must be given.

        Default: None

    dll_path : str | Path
        An optional override path to use for loading the necessary API DLLs. If not
        given then these DLLs will be loaded from the users' Zemax Data root directory.

        This argument cannot be specified alongside `azos_version` - either one or the other, or
        neither, must be given.

        Default: None

    load : str | Path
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
            "A session is already active, and must be closed via pyzos.close_zos(), before "
            "attempting to launch another."
        )

    if azos_version and dll_path:
        raise ValueError(
            "Both 'azos_version' and 'dll_path' were given - only one, or neither, "
            "of these may be specified."
        )

    if azos_version:
        dll_path = _determine_path_from_azos_version(azos_version)

    zos = _SESSION.open(is_standalone=False, dll_path=dll_path, instance_id=instance_id)
    if load:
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


def _determine_path_from_azos_version(azos_version: str):
    pattern = re.compile(r"(\d+)\s?R(\d+)(\.\d{2})?\s?((?:ALPHA|BETA) \d{4}-\d{2}-\d{2})?")
    if av_match := pattern.match(azos_version):
        av_year = av_match.group(1)
        if len(av_year) == 2:
            av_year = "20" + av_year
        av_major = av_match.group(2)
        av_patch = av_match.group(3)
        av_cand = av_match.group(4)
    else:
        raise ValueError(f"Invalid 'azos_version' argument: {azos_version}")

    if program_files := os.environ.get("ProgramFiles"):
        dll_path = None
        matches: list[str] = []
        for subdir in Path(program_files).iterdir():
            if subdir.is_dir() and subdir.name.casefold().startswith("ansys zemax opticstudio"):
                if sd_match := pattern.search(subdir.name):
                    matches.append(sd_match.group())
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
                msg = "The following installed versions were detected: " + ", ".join(matches)
            else:
                msg = (
                    "There are no versions in the Program Files directory. Try specifying a "
                    "manual 'dll_path' argument instead of 'azos_version' if you have OpticStudio "
                    "versions installed in a non-standard location."
                )
            raise ValueError(f"Could not locate Ansys Zemax OpticStudio {azos_version}. " + msg)
    else:
        raise RuntimeError(
            "Could not locate Program Files directory! Try specifying a manual 'dll_path' "
            "instead of 'azos_version' if you need to use a specific OpticStudio version."
        )

    return dll_path


def _handle_load_file(zos, load: str | Path):
    if parts := Path(load).parts:
        if parts[0] == "Samples":
            zos.load_sample(str(Path(*parts[1:])))
        else:
            zos.load(load)
    else:
        raise ValueError("Empty str / Path given as load argument.")
