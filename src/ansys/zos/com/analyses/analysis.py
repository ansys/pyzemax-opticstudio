"""Base analysis object and associated logic."""

import logging
import warnings

from ..enums.analyses import AnalysisType
from ..results import Solution, make_output
from ..task import ConfigSettingsView, Task
from ..utilities import com
from ..utilities.misc import timed_op

logger = logging.getLogger(__name__)


class Analysis(Task):
    """A representation of an analysis from the ZOS-API.

    This class acts as a wrapper around the corresponding API analysis object
    and settings interface. Methods are provided for retrieving and updating the
    settings, including temporarily via context managed scopes, and for executing
    the analysis --- returning :class:`.Output` objects which contain the results
    from the execution.

    Each analysis has a pre-defined set of setting name aliases for convenience; see
    :attr:`.Analysis.settings_aliases`.
    """

    def __init__(self, analysis_type, opsys=None):
        """Construct the analysis."""
        from .. import _SESSION

        super().__init__(opsys=opsys)

        if isinstance(analysis_type, str):
            analysis_type = getattr(AnalysisType, analysis_type)
        self.__analysis_type = AnalysisType(analysis_type)

        # Get the AnalysisIDM enum corresponding to analysis_type
        COM_idm = _SESSION.ZOSAPI.Analysis.AnalysisIDM(self.analysis_type.value)
        self.__TheAnalysis = self.opsys.TheSystem.Analyses.New_Analysis_SettingsFirst(COM_idm)
        # and also the COM interface type
        self.__TheSettings = com.getsettingsinterface(self.analysis_type)(
            self.TheAnalysis.GetSettings()
        )

        self._initialize(self.TheSettings, support_cfg_files=True)

        self.__solution = None

    @property
    def analysis_type(self):
        """The analysis type."""
        return self.__analysis_type

    @property
    def settings_view(self) -> ConfigSettingsView:
        """A readable and writable view of the settings for this task."""
        return super().settings_view

    @property
    def solution(self):
        """The :class:`.Solution` object associated with the analysis.

        If not ``None``, then any calls to :meth:`.Analysis.run` on this analysis
        will result in the returned output being appended to the solution.
        """
        return self.__solution

    @property
    @com.raise_if_disconnected
    def TheAnalysis(self):
        """The underlying ZOS-API analysis object.

        Type: ``ZOSAPI.Analysis.IA_``
        """
        return self.__TheAnalysis

    @property
    @com.raise_if_disconnected
    def TheSettings(self):
        """The underlying ZOS-API analysis settings object.

        Type: Derivative of base ``ZOSAPI.Analysis.Settings.IAS_``
        """
        return self.__TheSettings

    def close(self):
        """Close the underlying analysis, cleaning up any resources it holds."""
        if self.is_open:
            self.TheAnalysis.Close()
            self._is_open = False

    def run(self, key: str = None, label: str = None, show_progress: bool = False, **kwargs):
        """Execute the analysis using settings specified via keyword arguments.

        Any settings specified here will be reset to their values prior to this method call
        on completion. To keep setting values, use the :meth:`.Task.settings` method.

        Parameters
        ----------
        key : str | None
            An optional key to assign to the :class:`.Output` object generated from
            this run call. This can be used to conveniently access the results when
            storing the outputs in a :class:`.Solution` instance. If this is not
            specified, but ``label`` is, then the ``key`` will be set equal to the
            ``label``.

            Default: None

        label : str | None
            An optional label to assign to the :class:`.Output` object generated from
            this run call. If the output is stored in a :class:`.Solution` instance,
            then this label is grabbed when performing the automated plotting from that
            object. If this is not specified, but ``key`` is, then the ``label`` will
            be set equal to the ``key``.

            Default: None

        kwargs : Keyword Arguments
            The settings to use for this analysis execution, specified as keyword arguments.

        Returns
        -------
        out : :class:`.Output`
            An object containing the results from the analysis execution.
        """
        from .. import _SESSION

        opsys_name = self.opsys.name
        with self.temp_settings(lock=True, **kwargs):
            logger.info("Running a %s analysis on system '%s'", self.analysis_type.name, opsys_name)
            logger.debug("With the following settings:\n%s", self.settings_view)

            if show_progress:
                logger.warning(
                    "ZOS-API does not currently support active progress reporting for analyses, "
                    "so the enabled show_progress flag will be ignored."
                )

            dur, status = timed_op(lambda: self.TheAnalysis.ApplyAndWaitForCompletion())
            if status and status.ErrorCode != _SESSION.ZOSAPI.Analysis.ErrorType.Success:
                raise RuntimeError(
                    f"Execution of {self.analysis_type.name} analysis, on system '{opsys_name}', "
                    f"failed with message: {status.Text}"
                )
            logger.info(
                f"{self.analysis_type.name} analysis on system '{opsys_name}' completed in {dur:.3f~#P}"
            )

        TheResults = self.TheAnalysis.GetResults()
        if n_msg := TheResults.NumberOfMessages:
            messages = TheResults.Messages
            if n_msg == 1:
                logger.error(
                    "%s analysis execution, on system '%s', resulted in the message:\n\t%s",
                    self.analysis_type.name,
                    opsys_name,
                    messages[0].Text,
                )
            else:
                logger.error(
                    "%s analysis execution, on system '%s', resulted in the following messages:\n%s",
                    self.analysis_type.name,
                    opsys_name,
                    "\t\n".join(f"{i + 1}. {msg.Text}" for i, msg in messages),
                )

        output = make_output(TheResults, self.analysis_type, key, label)
        if self.__solution:
            self.__solution.append(output)

        return output

    # TODO (sjr) Move the solution stuff to Task base class. Need to make improvements to results / output
    #            framework first though probably.
    def use_solution(self, solution: Solution = None, name: str = None):
        """Tells the analysis to store any outputs in the specified :class:`.Solution` instance.

        If no object is specified then a new :class:`.Solution` instance is created.

        Parameters
        ----------
        solution : :class:`.Solution`
            A solution object handle to use in this analysis. If not specified, a new
            solution instance is created and returned.

        Returns
        -------
        soln : :class:`.Solution`
            The solution object to be used by this analysis.
        """
        if solution is None:
            if name is None:
                name = f"{self.analysis_type.name}"
            solution = Solution(name)
        else:
            if name is not None:
                warnings.warn(
                    "Ignoring 'name' arg passed to use_solution as this is only used "
                    "if no 'solution' object is passed to this method."
                )

        if self.solution:
            logger.warn("Replacing the existing solution object handle kept by the analysis.")

        self.__solution = solution
        logger.info('Associated solution "%s" with the analysis.', self.solution.name)
        return self.solution
