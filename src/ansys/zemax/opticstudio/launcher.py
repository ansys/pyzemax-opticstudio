# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
#
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

"""Functions for launching the application and creating necessary wrapper objects."""

import logging
from pathlib import Path
from typing import TYPE_CHECKING, Literal, cast
import warnings

from . import _SESSION
from .utilities._type_aliases import ConvertableToRealScalarQuantityTy
from .versioning import AZOSVersion

if TYPE_CHECKING:
    from .zos import ZOS

logger = logging.getLogger(__name__)


def get_zos() -> "ZOS":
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
    from .zos import ZOS

    if not _SESSION.active:
        raise RuntimeError(
            "The session is currently inactive, there is no ZOS instance to retrieve. Use "
            "zmx.launch_zos() to launch a new AZOS instance, or zmx.link_zos() to "
            "connect to an AZOS application instance which is running in interactive mode."
        )

    return cast(ZOS, _SESSION.zos)


def launch_zos(
    version: Literal["stable", "latest"] | str | Path | AZOSVersion = "stable",
    *,
    timeout: ConvertableToRealScalarQuantityTy | None = None,
    load: str | Path | None = None,
    **kwargs,
) -> "ZOS":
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
    version : Literal["stable", "latest"] | str | Path | :class:`.AZOSVersion`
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

        If the connected OpticStudio version lies outside the support window declared by
        this PyZemax release, a warning will be issued after connecting. The connection is
        not blocked.

        Default: "stable", such that the most recent release version of OpticStudio is used.

    timeout : :class:`pint.Quantity` | float | int | str | None
        An optional timeout for establishing the connection to the application instance.

        Default: None, such that the default timeout specified in the ZOS-API connection settings will be used.

    load : str | Path | None
        An optional path to a lens file (``.zmx``) to load immediately after opening the
        application. If the root directory of this path is "Samples", then the corresponding
        file will be automatically loaded from your Zemax/Samples directory.

        Default: None

    kwargs : Keyword Arguments
        Additional keyword arguments to pass to the :meth:`.ZOS.load` or
        :meth:`.ZOS.load_sample` methods when loading the specified file.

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
        zos = _SESSION.open(version=version, is_standalone=True, timeout=timeout)
    except Exception as ex:
        logger.fatal(str(ex))
        raise

    if load is not None:
        if not load:
            warnings.warn("Ignoring empty load argument passed to launch_zos")
        else:
            _handle_load_file(zos, load, **kwargs)

    return zos


def link_zos(
    version: Literal["stable", "latest"] | str | Path | AZOSVersion = "stable",
    *,
    load: str | Path | None = None,
    instance_id: int | None = None,
    **kwargs,
) -> "ZOS":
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
    version : Literal["stable", "latest"] | str | Path | :class:`.AZOSVersion`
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

        If the connected OpticStudio version lies outside the support window declared by
        this PyZemax release, a warning will be issued after connecting. The connection is
        not blocked.

        Default: "stable", such that the most recent release version of OpticStudio is used.

    load : str | Path | None
        An optional path to a lens file (``.zmx``) to load immediately after connecting to the
        application. If the root directory of this path is "Samples", then the corresponding
        file will be automatically loaded from your Zemax/Samples directory.

        Default: None

    instance_id : int | None
        Optional OpticStudio instance number to connect to.

        Default: None, such that a connection will attempt to be established with any available instance.

    kwargs : Keyword Arguments
        Additional keyword arguments to pass to the :meth:`.ZOS.load` or
        :meth:`.ZOS.load_sample` methods when loading the specified file.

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
        zos = _SESSION.open(version=version, is_standalone=False, instance_id=instance_id)
    except Exception as ex:
        logger.fatal(str(ex))
        raise

    if load is not None:
        if not load:
            warnings.warn("Ignoring empty load argument passed to link_zos")
        else:
            _handle_load_file(zos, load, **kwargs)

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


def where_zos_versions(only: Literal["stable", "pre-release"] | None = None) -> dict[AZOSVersion, Path]:
    """Retrieve a dict mapping AZOS versions to their installation paths.

    Parameters
    ----------
    only : {"stable", "pre-release"} | None
        Optionally match to only "stable" or only "pre-release" versions.

        Default: None

    Returns
    -------
    versions : dict[:class:`.AZOSVersion`, Path]
        The versions of AZOS which are currently installed, with their
        corresponding installation paths.

    Raises
    ------
    ex_r : RuntimeError
        If the Program Files directory could not be located.
    """
    return _SESSION.where_zos_versions(only)


def _handle_load_file(zos, load: str | Path, **kwargs):
    root, *rest = Path(load).parts
    if root == "Samples":
        zos.load_sample(Path(*rest), **kwargs)
    else:
        zos.load(load, **kwargs)
