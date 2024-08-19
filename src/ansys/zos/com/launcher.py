"""Functions for launching the application and creating necessary wrapper objects."""

from pathlib import Path
import warnings

from . import _SESSION


def launch_zos(dll_path: str | Path = None, load: str | Path = None):
    """Launch a new Ansys Zemax OpticStudio instance from the local machine.

    This function will first establish a connection to the ZOS-API, loading the relevant
    DLLs as modules, then it will launch a new OpticStudio application instance. If you
    want to connect to an existing, running OpticStudio instance then you should use the
    :func:`.link_zos` function instead.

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
    dll_path : str | Path
        An optional override path to use for loading the necessary API DLLs. If not
        given then these DLLs will be loaded from the users' Zemax Data root directory.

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

    zos = _SESSION.open(is_standalone=True, dll_path=dll_path)
    if load:
        _handle_load_file(zos, load)

    return zos


def link_zos(dll_path: str | Path = None, load: str | Path = None, instance_id: int = None):
    """Connect to a running Ansys Zemax OpticStudio instance on the local machine.

    This function will first establish a connection to the ZOS-API, loading the relevant
    DLLs as modules, then it will connect to an existing, running OpticStudio application
    instance. If you want to launch a new OpticStudio instance then you should use the
    :func:`.launch_zos` function instead.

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
    dll_path : str | Path
        An optional override path to use for loading the necessary API DLLs. If not
        given then these DLLs will be loaded from the users' Zemax Data root directory.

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

    zos = _SESSION.open(is_standalone=False, dll_path=dll_path, instance_id=instance_id)
    if load:
        _handle_load_file(zos, load)

    return zos


def close_zos():
    """Shuts down the current connection to the ZOS application.

    If the connection was established via :func:`.launch_zos` (i.e., a new standalone application
    instance), then this will close the application before shutting down the API connection. Otherwise,
    if the connection was made via :func:`.link_zos` (i.e., linking to an already running OpticStudio
    instance), the application will remain open and this will just close the API connection.
    """
    if not _SESSION.active:
        warnings.warn("The session is currently inactive, nothing to shutdown.")
    else:
        _SESSION.close()


def _handle_load_file(zos, load: str | Path):
    if parts := Path(load).parts:
        if parts[0] == "Samples":
            zos.load_sample(str(Path(*parts[1:])))
        else:
            zos.load(load)
    else:
        raise ValueError("Empty str / Path given as load argument.")
