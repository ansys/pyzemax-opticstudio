"""Functions for launching the application and creating necessary wrapper objects."""

from pathlib import Path
import warnings

from . import _SESSION


# TODO (sjr) Add an interactive / graphical optional arg here, for launching ZOS as an Interactive Application
def launch_zos(dll_path: str = None, load: str = None):
    """Launch a ZOS instance from the local machine.

    Use :func:`.close_zos` to close the connection to the application, and clean
    up the session cache. Alternatively, call this function in a context-managed
    scope to release these resources automatically:

    .. code:: python

        import ansys.zos.core as pyzos

        with pyzos.launch_zos() as zos:
            # Perform tasks with zos...

        # The application will automatically be closed here (on exit from the with block)

    Parameters
    ----------
    dll_path : (str | None)
        An optional override path to use for loading the necessary API DLLs. If not
        given then these DLLs will be loaded from the users' Zemax Data root directory.
        This path must be an absolute path.

    load : (str | None)
        An optional path to a lens file (``.zmx``) to load immediately after opening the
        application. If the root directory of this path is "Samples", then the corresponding
        file will be automatically loaded from your Zemax/Samples directory.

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

    zos = _SESSION.open(dll_path)
    if load:
        parts = Path(load).parts
        if parts[0] == "Samples":
            zos.load_sample_file(str(Path(*parts[1:])))
        else:
            zos.load_file(load)

    return zos


def close_zos():
    """Shuts down the current connection to the ZOS application."""
    if not _SESSION.active:
        warnings.warn("The session is currently inactive, nothing to shutdown.")
    else:
        _SESSION.close()
