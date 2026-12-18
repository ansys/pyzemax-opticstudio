# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
#
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Generic analysis output classes."""

import logging
import math
from pathlib import Path
import tempfile
from typing import TYPE_CHECKING, Any, Literal, Sequence, Union

import numpy as np
from pint.facets.plain import PlainUnit

from .. import Output
from .... import Unit
from ....enums.analyses import AnalysisType
from ....utilities.net import raise_if_disconnected
from ....utilities.plotting import auto_process_figure, get_fig_ax
from ..base import T_ExecMetaData
from .containers import DataGrid, DataSeries

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

logger = logging.getLogger(__name__)


class AnalysisOutput(Output[T_ExecMetaData]):
    """Base class for storing analysis results."""

    def __init__(self, TheResults, analysis_type: AnalysisType, *args, **kwargs):
        """Initialize the output."""
        super().__init__(*args, **kwargs)

        self.__TheResults = TheResults
        self.__analysis_type = analysis_type
        if TheResults is not None and (MetaData := self.TheResults.MetaData):
            self.__base_descr = str(MetaData.FeatureDescription).strip()
        else:
            self.__base_descr = ""

    def __setstate__(self, state):
        """Restore instance attributes."""
        super().__setstate__(state)
        self.__TheResults = None

        if not isinstance(self.__analysis_type, AnalysisType):
            self.__analysis_type = AnalysisType[self.__analysis_type]

    @property
    def analysis_type(self) -> AnalysisType:
        """The analysis type which produced this output."""
        return self.__analysis_type

    @property
    def description(self) -> str:
        """A brief description of the analysis output."""
        return self.__base_descr

    @property
    def labels(self) -> list[str]:
        """A list of labels representing possible legend entries for plotting."""
        return []

    @property
    def units_x(self) -> PlainUnit:
        """Units of the x data."""
        return Unit("")

    @property
    def units_y(self) -> PlainUnit:
        """Units of the y data."""
        return Unit("")

    @property
    def xlabel(self) -> str:
        """Label for the x-axis."""
        return "x" + (f" [{self.units_x:~P}]" if self.units_x != Unit("") else "")

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return "y" + (f" [{self.units_y:~P}]" if self.units_y != Unit("") else "")

    @property
    @raise_if_disconnected
    def TheResults(self) -> Any:
        """The underlying ZOS-API results object.

        Type: ``ZOSAPI.Analysis.Data.IAR_``
        """
        return self.__TheResults

    def retrieve_results_text(self) -> str:
        """Retrieve a text representation of the results as a string.

        Returns
        -------
        text : str
            The text representation of the results.
        """
        # TODO (sjr) Alternative approach: create the temp txt file in AnalysisOutput.__init__ then simply
        #            read from it here, and delete it in __del__. This would avoid the issue with the results
        #            object being closed and unable to write to a file, but would require creating and deleting
        #            a temp file for every analysis output, even if the text representation is never needed. Best
        #            approach will probably be to make this configurable via an argument to __init__, but that is
        #            a non-trivial amount of work (as all tailored output classes would need to be updated to pass
        #            the argument through), so for now we will just create the temp file here and handle the potential
        #            issue with the results object being closed in the error message if writing fails.

        with tempfile.NamedTemporaryFile(suffix=".txt") as tmp:
            tmp_file = Path(tmp.name)

        file = self.write_results_text(tmp_file, on_overwrite="silent")
        # TODO (sjr) Set encoding to UTF-8 if OpticStudio/Preferences/Text File Encoding is set to ASCII,
        #            or UTF-16-LE (current behaviour below) if Unicode.
        txt = file.read_text(encoding="utf-16-le")
        if file.is_file():
            file.unlink()
        return txt

    def write_results_text(self, file: Path | str, on_overwrite: Literal["error", "warn", "silent"] = "warn") -> Path:
        """Write a text representation of the results to the given file.

        Parameters
        ----------
        file : pathlib.Path | str
            The file path to write the results to.

        on_overwrite : {"error", "warn", "silent"}
            What to do if the file already exists.

                - "error": Raise a FileExistsError.
                - "warn": Log a warning and overwrite the file.
                - "silent": Overwrite the file without any warning or error.

            Default: "warn"

        Returns
        -------
        file : pathlib.Path
            The path to the written results file.
        """
        file = Path(file).expanduser().resolve().with_suffix(".txt")
        if file.is_file():
            match on_overwrite:
                case "error":
                    raise FileExistsError(f"File {file} already exists.")
                case "warn":
                    logger.warning("File %s already exists and will be overwritten.", file)

        try:
            success: bool = self.TheResults.GetTextFile(str(file))
        except:
            raise RuntimeError(
                f"The {self.analysis_type.name} has been closed, so the results cannot be written "
                "to a text file. Note that using the one-shot analysis execution methods, such as "
                "`opsys.analyses.run_fft_mtf()`, will automatically close the analysis after execution, "
                "meaning that the underlying IAR_ result object will not be usable. To avoid this, you "
                "could instead use, for example, the context manager open methods to keep the analysis "
                "open within a ``with`` block."
            )
        if success:
            if name := self.name:
                logger.info("Results of %s ('%s') successfully written to %s", self.analysis_type.name, name, file)
            else:
                logger.info("Results of %s successfully written to %s", self.analysis_type.name, file)
        else:
            raise RuntimeError(f"Failed to write results of {self.analysis_type.name} to {file}")

        return file

    def _animate_scan_hook(self, fig: "Figure", **plot_kwargs) -> None:
        """Draw this output as a single frame of a live animation of a parameter scan.

        This is called by :func:`.animate_analysis_scan` for the output generated at each step of the
        scan. By the time this is called, ``fig`` has no axes, and the figure header, logo and
        scan parameter label are managed by the caller, so this should only draw the results.

        The default implementation calls :meth:`.Output.plot`. Sub-classes should override this
        method if their results need drawing differently for an animation, e.g. if the
        automated plot does not draw onto a given figure.

        Parameters
        ----------
        fig : :class:`matplotlib.figure.Figure`
            The figure to draw the results onto.

        plot_kwargs : Keyword Arguments
            Additional arguments to forward to the plotting method.

        Raises
        ------
        NotImplementedError
            If the output has no plotting functionality to draw a frame with.
        """
        if type(self).plot is Output.plot:
            raise NotImplementedError(
                f"Output class {type(self).__name__} has no plotting functionality defined, so cannot be animated."
            )
        self.plot(fig=fig, header=False, show=False, **plot_kwargs)


class MultiSeriesOutput(AnalysisOutput):
    """Output specialization for analysis results holding multiple :class:`.DataSeries`."""

    def __init__(self, TheResults, analysis_type: AnalysisType, *args, **kwargs):
        """Initialize the output."""
        super().__init__(TheResults, analysis_type, *args, **kwargs)
        self.__series = tuple(DataSeries(series, self.description) for series in self.TheResults.DataSeries)

    @property
    def all_series(self) -> tuple[DataSeries, ...]:
        """A tuple consisting of all :class:`.DataSeries` objects produced from the results."""
        return self.__series

    def get(self, index: int) -> DataSeries:
        """Get the :class:`.DataSeries` for the given ``index``.

        Parameters
        ----------
        index : int
            The index of the data series to retrieve.

        Returns
        -------
        :class:`.DataSeries`
            The data series corresponding to the specified index.
        """
        return self.all_series[index]

    @auto_process_figure()
    def plot(
        self,
        fig=None,
        header: str | bool = True,
        title: str | bool = True,
        show: bool = True,
        **kwargs,
    ) -> tuple["Figure", "Axes"]:
        """Automated plotting for all data-series, i.e. all entries in :attr:`.MultiSeriesOutput.series`.

        Parameters
        ----------
        fig : :class:`matplotlib.figure.Figure` | None
            A pre-existing figure to plot the results onto. The current axis of this figure is used.

            Default: None, such that a new figure is created.

        header : str | bool
            A custom Figure super-title, or flag indicating whether to use default header.

            Default: True, such that the default header is used.

        title : str | bool
            A custom Axes title string, or flag indicating whether to use default title.

            Default: True, such that the default title is used.

        show : bool
            Whether to display the resulting figure. This argument is effectively ignored when
            in an IPython environment such as a Jupyter Notebook, as plots are automatically
            shown anyway after the execution of a cell.

            Default: True

        Returns
        -------
        fig : :class:`matplotlib.figure.Figure`
            The figure object.

        ax : :class:`matplotlib.axes.Axes`
            The corresponding axes object(s).
        """
        from matplotlib.axes import Axes

        fig, ax = get_fig_ax(fig)
        assert isinstance(ax, Axes)

        for series in self.all_series:
            series.plot(
                fig,
                header=False,
                title=title,
                show=False,
                append_label=self.name,
                **kwargs,
            )

        return fig, ax


class SingleSeriesOutput(MultiSeriesOutput):
    """Output specialization for analysis results holding a single :class:`.DataSeries`."""

    def __init__(self, TheResults, analysis_type: AnalysisType, *args, **kwargs):
        """Initialize the output."""
        super().__init__(TheResults, analysis_type, *args, **kwargs)

    @property
    def series(self) -> DataSeries:
        """The :class:`.DataSeries` object produced from the results."""
        return self.all_series[0]

    def get(self, *_) -> DataSeries:  # pyright: ignore[reportIncompatibleMethodOverride]
        """Get the :class:`.DataSeries`."""
        return self.series


class MultiGridOutput(AnalysisOutput):
    """Output specialization for analysis results holding multiple :class:`.DataGrid`."""

    def __init__(self, TheResults, analysis_type: AnalysisType, *args, **kwargs):
        """Initialize the output."""
        super().__init__(TheResults, analysis_type, *args, **kwargs)
        self.__grids = tuple(DataGrid(grid, self.description) for grid in self.TheResults.DataGrids)

    @property
    def all_grids(self) -> tuple[DataGrid, ...]:
        """A tuple consisting of all :class:`.DataSeries` objects produced from the results."""
        return self.__grids

    def get(self, index: int) -> DataGrid:
        """Get the :class:`.DataGrid` for the given ``index``.

        Parameters
        ----------
        index : int
            The index of the data grid to retrieve.

        Returns
        -------
        :class:`.DataGrid`
            The data grid corresponding to the specified index.
        """
        return self.all_grids[index]

    @auto_process_figure()
    def plot(
        self,
        fig=None,
        header: str | bool = True,
        title: str | bool = True,
        show: bool = True,
        **kwargs,
    ) -> tuple["Figure", Union["Axes", Sequence["Axes"]]]:
        """Automated plotting for all data-grids, i.e. all entries in :attr:`.MultiGridOutput.grids`.

        Parameters
        ----------
        fig : :class:`matplotlib.figure.Figure` | None
            A pre-existing figure to plot the results onto. The current axis of this figure is used.

            Default: None, such that a new figure is created.

        header : str | bool
            A custom Figure super-title, or flag indicating whether to use default header.

            Default: True, such that the default header is used.

        title : str | bool
            A custom Axes title string, or flag indicating whether to use default title.

            Default: True, such that the default title is used.

        show : bool
            Whether to display the resulting figure. This argument is effectively ignored when
            in an IPython environment such as a Jupyter Notebook, as plots are automatically
            shown anyway after the execution of a cell.

            Default: True

        Returns
        -------
        fig : :class:`matplotlib.figure.Figure`
            The figure object.

        axes : :class:`matplotlib.axes.Axes` | Sequence[:class:`matplotlib.axes.Axes`]
            The corresponding axes object(s).
        """
        from matplotlib.axes import Axes
        from matplotlib.figure import Figure

        N = len(self.all_grids)
        cols = math.ceil(math.sqrt(N))
        rows = math.ceil(N / cols)

        fig, axes = get_fig_ax(fig, nrows=rows, ncols=cols, squeeze=False)
        assert isinstance(fig, Figure)
        assert isinstance(axes, np.ndarray) and isinstance(axes[0, 0], Axes)

        if "title" in kwargs:
            del kwargs["title"]

        for idx, grid in enumerate(self.all_grids):
            if self.name:
                title = f"{grid.name} ({self.name})"
            else:
                title = grid.name

            ax: Axes = axes[divmod(idx, cols)]
            fig.sca(ax)
            grid.plot(fig=fig, title=title, show=False, **kwargs)

        for idx in range(N, rows * cols):
            axes[divmod(idx, cols)].axis("off")

        if N == 1:
            axes = axes[0, 0]
        return fig, axes  # pyright: ignore[reportReturnType]


class SingleGridOutput(MultiGridOutput):
    """Output specialization for analysis results holding a single :class:`.DataGrid`."""

    def __init__(self, TheResults, analysis_type: AnalysisType, *args, **kwargs):
        """Initialize the output."""
        super().__init__(TheResults, analysis_type, *args, **kwargs)

    @property
    def grid(self) -> DataGrid:
        """The :class:`.DataSeries` object produced from the results."""
        return self.all_grids[0]

    def get(self, *_) -> DataGrid:  # pyright: ignore[reportIncompatibleMethodOverride]
        """Get the :class:`.DataGrid`."""
        return self.grid


def _make_generic_output(TheResults, analysis_type: AnalysisType, *args, **kwargs):
    """Construct the appropriate generic output specialization based on the data ``TheResults`` holds."""
    num_data = {
        "series": int(TheResults.NumberOfDataSeries),
        "grids": int(TheResults.NumberOfDataGrids),
        "series_rgb": int(TheResults.NumberOfDataSeriesRgb),
        "grids_rgb": int(TheResults.NumberOfDataGridsRgb),
        "scatter": int(TheResults.NumberOfDataScatterPoints),
        "scatter_rgb": int(TheResults.NumberOfDataScatterPointsRgb),
        "ray_data": int(TheResults.NumberOfRayData),
        "crit_ray_data": 1 if TheResults.CriticalRayData is not None else 0,
        "path_an_data": 1 if TheResults.PathAnalysisData is not None else 0,
        "spot_data": 1 if TheResults.SpotData is not None else 0,
        "nsc_single_trace_data": 1 if TheResults.NSCSingleRayTraceData is not None else 0,
    }

    orig_num_data = num_data.copy()
    if n_series := num_data.pop("series"):
        if any(num_data.values()):
            logger.warning(
                "Found results with %d series, but with other data included. No specialization "
                "yet exists for such an output, so a Series type output will be used. You can then "
                "access any other, non-series, data via the TheResults property.",
                n_series,
            )
        if n_series > 1:
            return MultiSeriesOutput(TheResults, analysis_type, *args, **kwargs)
        return SingleSeriesOutput(TheResults, analysis_type, *args, **kwargs)
    if n_grids := num_data.pop("grids"):
        if any(num_data.values()):
            logger.warning(
                "Found results with %d grids, but with other data included. No specialization "
                "yet exists for such an output, so a Grid type output will be used. You can then "
                "access any other, non-grid, data via the TheResults property.",
                n_grids,
            )
        if n_grids > 1:
            return MultiGridOutput(TheResults, analysis_type, *args, **kwargs)
        return SingleGridOutput(TheResults, analysis_type, *args, **kwargs)

    logger.warning(
        "An output specialization for results with the number of data properties shown "
        "below does not yet exist. Defaulting to a base AnalysisOutput object.\n%s",
        orig_num_data,
    )
    return AnalysisOutput(TheResults, analysis_type, *args, **kwargs)
