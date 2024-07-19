"""Wrappers around the OpticStudio instance."""

from collections.abc import Callable
import logging
import numbers
import os
import time
from typing import Any

import numpy as np

from . import Quantity
from .enums.analyses import AnalysisType
from .opsys import NsqSystem, SeqSystem, make_optical_system
from .parameter.base import Parameter
from .utilities.units import to_quantity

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

        logger.info("%s", self)

        TheSystem = self.TheApplication.PrimarySystem
        if TheSystem is None:
            raise RuntimeError("Unable to acquire Primary System!")

        self.__opsys = make_optical_system(TheSystem)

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

    def __str__(self) -> str:
        """Make a string of meta-data associated with the running OpticStudio instance."""
        from . import _SESSION

        App = self.TheApplication
        return f"""Ansys Zemax OpticStudio (connected in {_SESSION.connection_type.name} mode)
    Version                 : {App.ZOSMajorVersion}R{App.ZOSMinorVersion}.0{App.ZOSSPVersion}
    License Status          : {str(App.LicenseStatus)}
    Is Subscription License : {App.IsSubscriptionLicense}
    Expiration Date         : {App.ExpirationYear}/{App.ExpirationMonth:0>2d}/{App.ExpirationDay:0>2d}
    Program Directory       : {App.ProgramDir}
    Data Directory          : {App.ZemaxDataDir}"""

    @property
    def optical_system(self):
        """The optical system wrapper object.

        This will be a :class:`.SeqSystem` instance if the system mode is
        sequential, otherwise it will be a :class:`.NsqSystem` object.
        """
        return self.__opsys

    @property
    def TheApplication(self):
        """A reference to the underlying application object.

        Type: ``ZOSAPI.IZOSAPI_Application``
        """
        return self.__TheApplication

    @property
    def TheSystem(self):
        """A reference to the underlying optical system object.

        Type: ``ZOSAPI.IOpticalSystem``
        """
        return self.optical_system.TheSystem

    @property
    def ZOSAPI(self):
        """A handle to the underlying `ZOSAPI` namespace / module.

        Type: ``ZOSAPI``
        """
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

        self.__opsys = None

    def load(self, filename: str):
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

        prev_mode = int(self.TheSystem.Mode)
        if not self.TheSystem.LoadFile(filename, False):
            raise RuntimeError(f"The file '{filename}' could not be loaded.")

        if int(self.TheSystem.Mode) != prev_mode:
            self.__opsys = make_optical_system(self.TheSystem)

    def load_sample(self, filename: str):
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
        self.load(filename)

    def make_analysis(self, analysis_type: AnalysisType, opsys: SeqSystem | NsqSystem = None):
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

        opsys : :class:`.SeqSystem` | :class:`.NsqSystem`
            The optical system to open the analysis on. If not given then this will default
            to the primary system as given by :attr:`.ZOS.optical_system`.

        Returns
        -------
        analysis : :class:`.Analysis`
            The newly instantiated analysis object.
        """
        from .analysis import Analysis

        return Analysis(analysis_type, opsys=opsys)

    def run_analysis(
        self, analysis_type: AnalysisType, opsys: SeqSystem | NsqSystem = None, **kwargs
    ):
        """Execute a new analysis of the specified :enum:`.AnalysisType`, with settings given via keyword arguments.

        Parameters
        ----------
        analysis_type : (:class:`.AnalysisType` | str)
            The type of analysis to run, either as an enum instance of :class:`.AnalysisType` or
            a string corresponding to the name of one of these instances.

        opsys : :class:`.SeqSystem` | :class:`.NsqSystem`
            The optical system to run the analysis on. If not given then this will default
            to the primary system as given by :attr:`.ZOS.optical_system`.

        Returns
        -------
        out : :class:`.BaseOutput`
            An object containing the results from the analysis execution.

        Examples
        --------
        Run a FFT-MTF analysis, using only the primary wavelength and on-axis field:

        .. code:: python

            opsys = zos.primary_system
            on_ax_fld = opsys.get_field(lambda f: f.x == 0 and f.y == 0)
            assert on_ax_fld is not None

            fft_out = zos.run_analysis("FftMtf", wave=opsys.primary_wavelength, field=on_ax_fld)

        Same as above, but run it on a copy of the system and for all fields this time:

        .. code:: python

            from copy import deepcopy

            opsys_c = deepcopy(opsys)
            for surf in opsys_c: # Do something with the copy...
                if not surf.is_flat:
                    # e.g. (random example), divide each non-flat surface thickness by its radius of curvature
                    surf.thickness /= surf.radius

            fft_out = zos.run_analysis("FftMtf", opsys_c, wave=opsys_c.primary_wavelength, field="all")
        """
        return self.make_analysis(analysis_type, opsys=opsys).run(**kwargs)

    def save(self, filename: str = None):
        """Save the current system.

        Parameters
        ----------
        filename : str, optional
            The name of the file (if in current working directory), or path to it, to save the system
            to. If not specified then the current :attr:`.ZOS.optical_system.filepath` will be used.
        """
        self.optical_system.save(filename)

    def scan_param(
        self,
        func: Callable[[Quantity], Any],
        param: Parameter,
        a: float | Quantity | str,
        b: float | Quantity | str,
        num: int = 50,
    ):
        """Scan the specified parameter, calling `func` at each step.

        The given `param` is varied from ``[a, b]``, in `num` steps.

        At each step, the unary function `func` is called. This must be a function which takes a single
        :class:`pint.Quantity` as an argument - this quantity will be the value of the parameter at each
        step.

        The initial value for `param` will be restored on completion, including if an exception is thrown
        during the scan.

        Parameters
        ----------
        func : Callable[[Quantity], Any]
            A unary function to call at each step, taking the value of the parameter as its sole argument.

        param : :class:`.Parameter`
            A parameter of the system to vary.

        a : float | :class:`pint.Quantity` | str
            Start value for `param`.

        a : float | :class:`pint.Quantity` | str
            Final value for `param`.

        num : int, optional; default = 50
            Number of steps.

        Returns
        -------
        results : list
            A list of all the return values from the `func` calls.
        """
        if not callable(func):
            raise TypeError("func must be a unary function taking a single Quantity as an argument")
        if not isinstance(num, numbers.Integral) or num < 1:
            raise ValueError("num must be a positive integer")

        initial = param.value
        a = to_quantity(a, param.value.u)
        b = to_quantity(b, param.value.u)
        results = []
        try:
            for x in np.linspace(a, b, num):
                param.value = x
                results.append(func(x))
        finally:
            # Reset once we're done with the scan
            param.value = initial

        return results

    def scan_param_delta(
        self,
        func: Callable[[Quantity], Any],
        param: Parameter,
        a: float | Quantity | str,
        b: float | Quantity | str = None,
        num: int = 51,
    ):
        """Scan the specified parameter, deviated from its current value, calling `func` at each step.

        The given `param` is varied from ``[x - a, x + b]``, in `num` steps, where ``x`` is the current
        value of `param`. If `b` is not specified this will be automatically set to `a`, such that a
        symmetric scan around ``x`` is performed.

        At each step, the unary function `func` is called. This must be a function which takes a single
        :class:`pint.Quantity` as an argument - this quantity will be the value of the parameter at each
        step.

        The initial value for `param` will be restored on completion, including if an exception is thrown
        during the scan.

        Parameters
        ----------
        func : Callable[[Quantity], Any]
            A unary function to call at each step, taking the value of the parameter as its sole argument.

        param : :class:`.Parameter`
            A parameter of the system to vary.

        a : float | :class:`pint.Quantity` | str
            Value subtracted from the initial `param` value to give the minimum scan value.

        a : float | :class:`pint.Quantity` | str, optional
            Optional value added tp the initial `param` value to give the minimum scan value. If not
            given this will default to `a`, such that a symmetric scan is performed.

        num : int
            Number of steps.

        Returns
        -------
        results : list | None
            A list of all the return values from the `func` calls.
        """
        if not callable(func):
            raise TypeError("func must be a unary function taking a single Quantity as an argument")
        if not isinstance(num, numbers.Integral) or num < 1:
            raise ValueError("num must be a positive integer")

        if b is None:  # do a symmetric scan
            b = a

        initial = param.value
        a = to_quantity(a, param.value.u)
        b = to_quantity(b, param.value.u)
        results = []
        try:
            for x in np.linspace(param.value - a, param.value + b, num):
                param.value = x
                results.append(func(x))
        finally:
            # Reset once we're done with the scan
            param.value = initial

        return results
