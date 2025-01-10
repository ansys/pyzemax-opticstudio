"""Longitudinal aberration output classes."""

from typing import ClassVar

import numpy as np

from .... import Quantity, Unit
from ....enums.analyses import AnalysisType
from ....sysdata.wavelength import Wavelength, WavelengthData
from ....utilities._type_aliases import DoubleArrayQuantityTy, DoubleArrayTy, StructArrayTy
from ....utilities.data import derived_frozen_dataclass
from ....utilities.plotting import auto_process_figure, get_fig_ax, has_dark_background
from ..base import BaseExecMetadata
from .generic import AnalysisOutput


@derived_frozen_dataclass
class LongitudinalAberrationExecMetadata(BaseExecMetadata):
    """Metadata for longitudinal aberration analysis executions."""

    waves: dict[str, WavelengthData]
    units_x: Unit

    @property
    def is_afocal_mode(self) -> bool:
        """Whether the output is from an afocal system."""
        return self.units_x.dimensionality["[length]"] == -1

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "waves": "Wavelengths",
    }

    _exclude_from_title: ClassVar[tuple[str]] = ("waves", "units_x")


class LongitudinalAberrationOutput(AnalysisOutput):
    """Analysis results class for longitudinal aberration analysis executions."""

    def __init__(self, TheResults, metadata: LongitudinalAberrationExecMetadata, *args, **kwargs):
        """Construct the output."""
        super().__init__(
            TheResults,
            AnalysisType.LongitudinalAberration,
            metadata,
            *args,
            **kwargs,
        )

        dtypes = np.dtype([(wave, float) for wave in self.metadata.waves])

        assert len(self.TheResults.DataSeries) == 1
        Series = self.TheResults.DataSeries[0]
        self._x: DoubleArrayQuantityTy = Quantity(np.array(Series.XData.Data), self.units_x)
        num_points = self._x.m.size

        assert Series.YData.Rows == num_points
        assert Series.YData.Cols == len(self.metadata.waves)
        self._y: StructArrayTy = np.zeros(self._x.m.size, dtype=dtypes)

        ydata = np.array(Series.YData.Data)
        for i, wave_name in enumerate(dtypes.names):
            self._y[wave_name][:] = ydata[:, i]

    def __getitem__(self, key: Wavelength | str) -> DoubleArrayTy:
        """Get longitudinal aberration data by wavelength object or name."""
        if not isinstance(key, (Wavelength, str)):
            raise TypeError("Expected key to be a Wavelength object or a string.")

        if isinstance(key, Wavelength):
            key = key.name

        return self.y[key]

    @property
    def metadata(self) -> LongitudinalAberrationExecMetadata:
        """Meta-data associated with the output."""
        return self._meta

    @property
    def labels(self) -> list[str]:
        """A list of labels for each wavelength."""
        own_label = f" [{self.name}]" if self.name else ""
        return [wave.description + own_label for wave in self.metadata.waves.values()]

    @property
    def description(self) -> str:
        """Description of the output."""
        return "Longitudinal Aberration versus Pupil Height"

    @property
    def xlabel(self) -> str:
        """Label for the x-axis."""
        return "Normalized distance to entrance pupil edge"

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        if self.metadata.is_afocal_mode:
            return f"Power required to collimate rays [{self.units_x:~P}]"
        return f"Distance from image surface to zonal marginal ray focus [{self.units_x:~P}]"

    @property
    def x(self) -> DoubleArrayQuantityTy:
        """The x-axis values.

        This represents different data in focal, afocal systems:

        - Focal: distance from image surface to the point where the ray crosses the optical axis.
        - Afocal: diopters of power required to bring the rays to collimation.
        """
        return self._x.copy()

    @property
    def y(self) -> StructArrayTy:
        """The longitudinal aberration data for each wavelength."""
        return self._y.copy()

    @property
    def units_x(self) -> Unit:
        """Units of the x data."""
        return self.metadata.units_x

    def _ipython_key_completions_(self):
        return tuple(self.metadata.waves.keys())

    def get(self, key: Wavelength | str) -> DoubleArrayTy | None:
        """Retrieve the longitudinal aberration data for a given wavelength or its name.

        Parameters
        ----------
        key : :class:`.Wavelength` | str
            This can be: a wavelength object or the name of a wavelength.

        Returns
        -------
        out : :class:`numpy.ndarray` | None
            The array containing the relevant data, as outlined above. If the output does
            not hold data corresponding to `key`, then `None` will be returned instead.
        """
        try:
            return self[key]
        except KeyError:
            return None

    def has_wave_data(self, wave: Wavelength | str) -> bool:
        """Check whether the output holds data for the specified wavelength or its name.

        Parameters
        ----------
        wave : :class:`.Wavelength` | str
            The wave object, or name of the wave, to query this object for.

        Returns
        -------
        flag : bool
            True if the output holds data for the given wave, False otherwise.
        """
        if isinstance(wave, Wavelength):
            wave = wave.name

        return wave in self._y.dtype.names

    def keys(self) -> tuple[str]:
        """Retrieve the entry names of the structured array :attr:`LongitudinalAberrationOutput.y`."""
        return self.y.dtype.names

    @auto_process_figure()
    def plot(
        self,
        fig=None,
        header: str | bool = True,
        title: str | bool = True,
        show: bool = True,
        cmap: str = None,
        tight_autoscale: bool = True,
    ):
        """Plot the longitudinal aberration output results on a single figure.

        .. note ::

            See :meth:`.Output.plot` for details on the arguments `fig`, `title`, `show`; and
            on the return values.

        Parameters
        ----------
        cmap : str | :class:`matplotlib.colors.Colormap`
            Name of a colormap, or a colormap object itself. This will be sampled from
            to plot the individual wavelength data traces.

            Default: None, such that the default in ``matplotlib.rcParams["image.cmap"]`` is used.

        tight_autoscale : bool
            See the `tight` argument in :meth:`matplotlib.Axes.autoscale`.

            Default: True
        """
        import matplotlib.pyplot as plt

        fig, ax = get_fig_ax(fig)

        cmap = plt.get_cmap(cmap, len(self.keys()))
        colors = [cmap(i) for i in range(cmap.N)]

        ax_x_max = 0
        for wave_name, label, color in zip(self._y.dtype.names, self.labels, colors):
            ax_x_max = max(ax_x_max, np.max(np.abs(self._y[wave_name])))
            ax.plot(self._y[wave_name], self._x.m, color=color, label=label)

        ax.axvline(
            color="w" if has_dark_background() else "k",
            linestyle="--",
        )
        ax.set_xlim(-2 * ax_x_max, 2 * ax_x_max)

        ax.set_xlabel(self.ylabel)
        ax.set_ylabel(self.xlabel)
        ax.legend()

        if title == True:
            title = self.title
        if title:
            ax.set_title(title)

        ax.autoscale(enable=True, axis="y", tight=tight_autoscale)

        return fig, ax
