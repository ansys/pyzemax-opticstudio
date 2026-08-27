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

"""Base analysis object and associated logic."""

import logging
from typing import Generic, cast

from .._typing import TypeVar
from ..enums.analyses import AnalysisType
from ..env import logtrace
from ..results.outputs.analyses import _make_generic_output
from ..results.outputs.analyses.generic import AnalysisOutput
from ..results.outputs.base import BaseExecMetadata
from ..task import ConfigSettingsView, Task
from ..utilities import net
from ..utilities.misc import timed_op
from ..utilities.strings import indent

logger = logging.getLogger(__name__)


T_Out = TypeVar("T_Out", bound=AnalysisOutput, default=AnalysisOutput, covariant=True)


class Analysis(Task, Generic[T_Out]):
    """A representation of an analysis from the ZOS-API.

    This class acts as a wrapper around the corresponding API analysis object
    and settings interface. Methods are provided for retrieving and updating the
    settings, including temporarily via context managed scopes, and for executing
    the analysis --- returning :class:`.Output` objects which contain the results
    from the execution.

    Each analysis has a pre-defined set of setting name aliases for convenience; see
    :attr:`.Analysis.settings_aliases`.
    """

    def __init__(
        self,
        analysis_type: AnalysisType,
        opsys=None,
        defer_sview_init=False,
        existing_analysis_handle=None,
    ):
        """Construct the analysis."""
        analysis_type.verify_version()
        super().__init__(opsys=opsys)

        self.__analysis_type = analysis_type
        if existing_analysis_handle is None:
            # Get the AnalysisIDM enum corresponding to analysis_type...
            TheIDM = net.get_zosapi_symbol("Analysis.AnalysisIDM")(self.analysis_type.value)
            self.__TheAnalysis = self.opsys.TheSystem.Analyses.New_Analysis_SettingsFirst(TheIDM)
        else:
            self.__TheAnalysis = existing_analysis_handle

        Settings = self.TheAnalysis.GetSettings()
        try:  # ... and also the COM interface type (if one exists)
            SettingsInterface = net.getsettingsinterface(self.analysis_type)
            self.__TheSettings = SettingsInterface(Settings)
            has_interface = True
        except AttributeError:
            if self.TheAnalysis.HasAnalysisSpecificSettings:
                raise

            self.__TheSettings = Settings
            has_interface = False
            if existing_analysis_handle is None:
                logger.warning(
                    "Analysis '%s' has no specific settings interface in the underlying ZOS-API, "
                    "functionality may be limited compared to other analyses.",
                    self.name,
                )

        if not defer_sview_init:
            self._initialize(self.TheSettings, has_interface=has_interface, support_cfg_files=True)

    @staticmethod
    def _from_existing(TheAnalysis, opsys):
        from ._mapper import _get_analysis_cls_from_type

        an_type = AnalysisType(int(TheAnalysis.AnalysisType))
        an_cls = _get_analysis_cls_from_type(an_type)
        logtrace(
            logger,
            "Mapped existing analysis of type %s to class %s",
            an_type.name,
            an_cls.__name__,
        )
        if an_cls is Analysis:
            an = Analysis(an_type, opsys=opsys, existing_analysis_handle=TheAnalysis)
        else:
            an = an_cls(opsys=opsys, existing_analysis_handle=TheAnalysis)  # pyright: ignore[reportCallIssue]
        an._cache_settings()  # assume last execution settings are from loaded state
        return an

    @property
    def analysis_type(self) -> AnalysisType:
        """The analysis type."""
        return self.__analysis_type

    @property
    def default_name(self) -> str:
        """Default name of the analysis."""
        return self.analysis_type.name

    @property
    def settings_view(self) -> ConfigSettingsView:
        """A readable and writable view of the settings for this task."""
        return cast(ConfigSettingsView, super().settings_view)

    @property
    @net.raise_if_disconnected
    def TheAnalysis(self):
        """The underlying ZOS-API analysis object.

        Type: ``ZOSAPI.Analysis.IA_``
        """
        return self.__TheAnalysis

    @property
    @net.raise_if_disconnected
    def TheSettings(self):
        """The underlying ZOS-API analysis settings object.

        Type: Derivative of base ``ZOSAPI.Analysis.Settings.IAS_``
        """
        return self.__TheSettings

    def close(self):
        """Close the underlying analysis, cleaning up any resources it holds."""
        super().close()
        if self.is_open:
            self.TheAnalysis.Close()
            self.settings_view._cleanup()
            self._is_open = False
            logger.debug("Closed analysis '%s' on system '%s'.", self.name, self.opsys.name)

    def _pre_run_hook(self, **kwargs):
        """Execute hook for subclasses to perform pre-run actions."""
        pass

    def _base_run(self, show_progress: bool = False, pre_run_hook_kwargs: dict | None = None, **kwargs):
        from ..launcher import get_zos

        zos = get_zos()
        opsys_name = self.opsys.name
        with self.temp_settings(lock=True, **kwargs):
            if logger.isEnabledFor(logging.DEBUG):
                logger.debug(
                    "Running a %s analysis on system '%s', with the following settings:\n%s",
                    self.name,
                    opsys_name,
                    indent(self.settings_view),
                )
            else:
                logger.info("Running a %s analysis on system '%s'", self.name, opsys_name)

            self._cache_settings()
            self._pre_run_hook(**(pre_run_hook_kwargs or {}))

            if show_progress:
                logger.warning(
                    "ZOS-API does not currently support active progress reporting for analyses, "
                    "so the enabled show_progress flag will be ignored."
                )

            dur, status = timed_op(lambda: self.TheAnalysis.ApplyAndWaitForCompletion())
            if status and status.ErrorCode != zos.ZOSAPI.Analysis.ErrorType.Success:
                raise RuntimeError(
                    f"Execution of {self.name} analysis, on system '{opsys_name}', "
                    f"failed with message: {status.Text}"
                )
            logger.info(f"{self.name} analysis on system '{opsys_name}' completed in {dur:.3f~#P}")

        TheResults = self.TheAnalysis.GetResults()
        if TheResults is None:
            raise RuntimeError(f"Could not acquire results of analysis {self.name}")

        if n_msg := TheResults.NumberOfMessages:
            messages = TheResults.Messages
            if n_msg == 1:
                logger.error(
                    "%s analysis execution, on system '%s', resulted in the message:\n\t%s",
                    self.name,
                    opsys_name,
                    messages[0].Text,
                )
            else:
                logger.error(
                    "%s analysis execution, on system '%s', resulted in the following messages:\n%s",
                    self.name,
                    opsys_name,
                    "\t\n".join(f"{i + 1}. {msg.Text}" for i, msg in messages),
                )

        meta = BaseExecMetadata(
            zos_version=zos.version,
            zos_license=zos.license_type.name,
            lens_file=self.opsys.filepath,
            system_title=self.opsys.title,
            system_author=self.opsys.author,
            system_descr=self.opsys.description,
            exec_time=dur,
        )
        return TheResults, meta

    @Task._wraps_run
    def run(self, name: str | None = None, *, show_progress: bool = False, **kwargs) -> T_Out:
        """Execute the analysis using settings specified via keyword arguments.

        Any settings specified here will be reset to their values prior to this method call
        on completion. To keep setting values, use the :meth:`.Task.settings` method.

        Parameters
        ----------
        name : str | None
            Optional name to assign to the :class:`.Output` object returned by this method.

            Default: None

        kwargs : Keyword Arguments
            The settings to use for this analysis execution, specified as keyword arguments.

        Returns
        -------
        out : :class:`.Output`
            An object containing the results from the analysis execution.
        """
        TheResults, meta = self._base_run(show_progress=show_progress, **kwargs)
        return cast(T_Out, _make_generic_output(TheResults, self.analysis_type, meta, name=name))
