"""Generic analysis launchers and executors."""

from ...enums.analyses import AnalysisType
from ...opsys import NsqSystem, SeqSystem
from ..analysis import Analysis


class Analyses:
    """An interface through which to open and run analyses on an optical system."""

    # TODO (sjr) Add a constructor which takes opsys as an argument, then implement overloads
    #            for open, run which are non-static and will use self.opsys.

    @staticmethod
    def open(analysis_type: AnalysisType | str, opsys: SeqSystem | NsqSystem | str = None):
        """Open a new analysis of the specified type.

        Use :meth:`.Analysis.close` to close the returned analysis object once you
        are finished with it. Alternatively, and the recommended way, call this
        method in a context-managed scope to do this automatically, e.g.:

        .. code:: python

            with zos.analyses.open("OpticalPathFan") as ray_fan:
                out_x = ray_fan.run(sagittal="Aberration_X")
                out_y = ray_fan.run(sagittal="Aberration_Y")

            # On exit from the with block, the ray_fan analysis will
            # automatically be closed and resources cleaned up

        .. note::

            This is a generic, catch-all method for opening any analysis type; returning
            a base :class:`.Analysis` instance. If a specific method exists for the analysis
            type you need, then you may prefer to use that as you will then get a more
            tailored API for that analysis. For example, to open a FFT-MTF analysis you
            could call :meth:`.ZOS.analyses.open_fft_mtf` instead of calling this method
            with the corresponding type specified.

        Parameters
        ----------
        analysis_type : :class:`.AnalysisType` | str
            The type of analysis to open.

        opsys : :class:`.SeqSystem` | :class:`.NsqSystem` | str
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        Returns
        -------
        analysis : :class:`.Analysis`
            The newly instantiated analysis object.
        """
        return Analysis(analysis_type, opsys=opsys)

    @classmethod
    def run(
        cls, analysis_type: AnalysisType | str, opsys: SeqSystem | NsqSystem | str = None, **kwargs
    ):
        """Execute a new analysis of the specified type, with settings given via keyword arguments.

        .. note::

            This is a generic, catch-all method for running any analysis type. If a specific method
            exists for the analysis type you need, then you may prefer to use that as you will then
            get a more tailored API for that analysis. For example, to run a FFT-MTF analysis you
            could call :meth:`.ZOS.analyses.run_fft_mtf` instead of calling this method with the
            corresponding type specified.

        Parameters
        ----------
        analysis_type : :class:`.AnalysisType` | str
            The type of analysis to open.

        opsys : :class:`.SeqSystem` | :class:`.NsqSystem`
            The optical system to open the analysis on. If not given then this will
            default to the primary system as given by :attr:`.ZOS.primary_system`.

            If a string is given, then the system will be looked-up via the
            method :meth:`.ZOS.get_system`.

        kwargs : Keyword Arguments
            Settings to pass to the analysis before execution.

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

            fft_out = zos.analyses.run("FftMtf", wave=opsys.primary_wavelength, field=on_ax_fld)
        """
        return cls.open(analysis_type, opsys=opsys).run(**kwargs)
