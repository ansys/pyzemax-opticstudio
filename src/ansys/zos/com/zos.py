"""Wrappers around the OpticStudio instance."""

import logging
import os
import time

from .enums.analyses import AnalysisType

logger = logging.getLogger(__name__)


class ZOS:
    """The main point of interaction, this class represents the OpticStudio instance as a Python wrapper.

    Construction of this object occurs automatically when calling :func:`.launch_zos`. Manual
    instantiation of classes of this type should never be required nor desired.
    """

    def __init__(self, instance_id=None):
        """Construct the ZOS instance."""
        from . import _SESSION
        from .session import _ZOSConnectionType

        if _SESSION.connection_type == _ZOSConnectionType.Standalone:
            logger.info("Launching a new OpticStudio application instance.")
            start = time.time()
            self.__TheApplication = _SESSION.TheConnection.CreateNewApplication()
            end = time.time()
            logger.info(
                "Successfully launched a new OpticStudio application instance in %.3f s",
                end - start,
            )
        elif _SESSION.connection_type == _ZOSConnectionType.Interactive:
            zemax_id = 0 if not instance_id else int(instance_id)
            if zemax_id:
                logger.info("Connecting to running OpticStudio application instance %d", zemax_id)
            else:
                logger.info("Connecting to first available OpticStudio application instance")
            self.__TheApplication = _SESSION.TheConnection.ConnectAsExtension(zemax_id)
            logger.info("Successfully established connection to OpticStudio instance.")
        else:  # shouldn't happen but check anyway
            raise RuntimeError(
                "Connection to API is not open! Make sure you create a connection with "
                "the recommended launch_zos and / or link_zos functions, rather than "
                "trying to instantiate a ZOS object manually."
            )

        if self.TheApplication is None:
            raise RuntimeError("Unable to acquire ZOS-API application!")

        if not self.TheApplication.IsValidLicenseForAPI:
            raise RuntimeError("License is not valid for ZOS-API use!")

        self.__TheSystem = self.TheApplication.PrimarySystem
        if self.TheSystem is None:
            raise RuntimeError("Unable to acquire Primary System!")

    def __del__(self):
        """Shuts down the ZOS application on deletion."""
        self._shutdown()

    def __enter__(self):
        """Context-manager entry point, returns this instance."""
        return self

    def __exit__(self, *exc):
        """Context-manager exit point, closes connection to application."""
        from .launcher import close_zos

        close_zos()

    # TODO (sjr) Add a system property which should retrieve a Python wrapper around the
    #            primary editor of the optical system. E.g. it would return either a
    #            SeqSystem or NsqSystem instance, both of which should inherit from some base
    #            System class for common behaviour. Through this system property, the user
    #            can then, e.g., get the surface at a specified index, add and remove surfaces,
    #            and so on.

    @property
    def is_sequential(self) -> bool:
        """Whether the system mode is sequential."""
        return self.TheSystem.Mode == self.ZOSAPI.SystemType.Sequential

    @property
    def is_nonsequential(self) -> bool:
        """Whether the system mode is non-sequential."""
        return self.TheSystem.Mode == self.ZOSAPI.SystemType.NonSequential

    @property
    def TheApplication(self):
        """A reference to the underlying `IZOSAPI_Application` object."""
        return self.__TheApplication

    @property
    def TheSystem(self):
        """A reference to the underlying `IOpticalSystem` object."""
        return self.__TheSystem

    @property
    def ZOSAPI(self):
        """A handle to the underlying `ZOSAPI` namespace."""
        from . import _SESSION

        return _SESSION.ZOSAPI

    def _shutdown(self):
        from . import _SESSION
        from .session import _ZOSConnectionType

        if _SESSION.connection_type == _ZOSConnectionType.Standalone:
            if self.TheApplication is not None:
                logger.info("Closing the OpticStudio application instance.")
                self.TheApplication.CloseApplication()
                logger.info("Successfully closed the OpticStudio application instance.")
            self.__TheApplication = None

        self.__TheSystem = None

    def load_file(self, filename: str):
        """Load a lens system (.zmx) file.

        Parameters
        ----------
        filename : str
            The name of the lens file (if in current working directory), or path to it. This
            path can include directories in either Windows or *nix form.

        Raises
        ------
        ex_f : FileNotFoundError
            If the specified file could not be found.

        ex_r : RuntimeError
            If the specified file could not be loaded.
        """
        if not filename.casefold().endswith((".zmx", ".zos")):
            filename += ".zmx"

        filename = os.path.normpath(os.path.abspath(filename))
        if not os.path.isfile(filename):
            raise FileNotFoundError(f"The file '{filename}' could not be found.")

        if not self.TheSystem.LoadFile(filename, False):
            raise RuntimeError(f"The file '{filename}' could not be loaded.")

    def load_sample_file(self, filename: str):
        """Load a lens system (.zmx) file from the Zemax/Samples directory (or any sub-directory of this).

        Parameters
        ----------
        filename : str
            The name (including relative path) to the sample file to load.

        Raises
        ------
        ex_f : FileNotFoundError
            If the specified file could not be found.

        ex_r : RuntimeError
            If the specified file could not be loaded.

        Examples
        --------
        To load the file "<ZemaxData>/Samples/Sequential/Objectives/Doublet.zmx", one can simply do:

        .. code:: python

            import ansys.zos.core as pyzos

            zos = pyzos.launch_zos()
            zos.load_sample_file("Sequential/Objectives/Doublet.zmx")
        """
        filename = os.path.join(self.TheApplication.SamplesDir, filename)
        self.load_file(filename)

    def make_analysis(self, analysis_type: AnalysisType, **kwargs):
        """Construct an analysis object of the specified :enum:`.AnalysisType`.

        Use :meth:`.Analysis.close` to close the returned :class:`.Analysis` object
        once you are finished with it. Alternatively, call this method in a
        context-managed scope to do this automatically:

        .. code:: python

            import ansys.zos.core as pyzos

            with pyzos.launch_zos(load_sample="Sequential/Objective/Double Gauss 28 degree field") as zos:
                with zos.make_analysis("OpticalPathFan") as ray_fan:
                    out_x = ray_fan.run(sagittal="Aberration_X")
                    out_y = ray_fan.run(sagittal="Aberration_Y")

                # The Ray Fan analysis will be automatically closed here (on
                # exit from the with block)

        Parameters
        ----------
        analysis_type : (:class:`.AnalysisType` | str)
            The type of analysis to create, either as an enum instance of :class:`.AnalysisType` or
            a string corresponding to the name of one of these instances.

        kwargs : dict
            Keyword arguments to pass for initialization of the analysis.

        Returns
        -------
        analysis : :class:`.Analysis`
            The newly instantiated analysis object.
        """
        from .analysis import Analysis

        return Analysis(analysis_type, **kwargs)

    def run_analysis(self, analysis_type: AnalysisType, analysis_opts: dict = None, **kwargs):
        """Execute a new analysis of the specified :enum:`.AnalysisType`, with settings given via keyword arguments.

        Returns
        -------
        out : :class:`.Output`
            An object containing the results from the analysis execution.
        """
        if not analysis_opts:
            analysis_opts = {}

        return self.make_analysis(analysis_type, **analysis_opts).run(**kwargs)
