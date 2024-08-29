"""MTF output classes."""

from dataclasses import dataclass

import numpy as np

from .... import Quantity, Unit
from ....enums.analyses import AnalysisType
from ....sysdata.field import Field
from ....sysdata.wavelength import Wavelength
from .generic import AnalysisOutput


@dataclass(frozen=True)
class _FftMtfExecMetadata:
    surf_name: str
    fields: tuple[Field]
    waves: tuple[Wavelength]
    mtf_type: str
    includes_diff_lim: bool
    used_pol: bool
    mtf_units: Unit


class FftMtfOutput(AnalysisOutput):
    """Analysis results class for FFT-MTF analysis executions."""

    __xlabel = "Spatial frequency"
    __ylabel = "Modulus of the OTF"

    def __init__(
        self, TheResults, metadata: _FftMtfExecMetadata, key: str = None, label: str = None
    ):
        """Construct the output."""
        super().__init__(TheResults, analysis_type=AnalysisType.FftMtf, key=key, label=label)
        self.__metadata = metadata

        dtypes = []
        self._labels = []
        own_label = f" [{self.label}]" if self.label else ""
        if self.__metadata.includes_diff_lim:
            dtypes = [("diff_lim_tan", float), ("diff_lim_sag", float)]
            self._labels = ["Diff. Lim." + own_label]
        for field in self.__metadata.fields:
            dtypes.append((f"{field.name}_tan", float))
            dtypes.append((f"{field.name}_sag", float))
            self._labels.append(
                f"{field.name}: ($x$, $y$) = ({field.x:.3f}, {field.y:.3f})" + own_label
            )
        dtypes = np.dtype(dtypes)

        self.__x = np.array(self.TheResults.DataSeries[0].XData.Data)
        num_points = self.__x.size
        self.__y = np.zeros(num_points, dtype=dtypes)

        p_iter = iter(dtypes.names)
        for (tan, sag), Series in zip(zip(p_iter, p_iter), self.TheResults.DataSeries):
            assert np.allclose(self.__x, np.array(Series.XData.Data))
            assert Series.YData.Rows == num_points
            assert Series.YData.Cols == 2

            ydata = np.array(Series.YData.Data)
            self.__y[tan][:] = ydata[:, 0]
            self.__y[sag][:] = ydata[:, 1]

    def __getitem__(self, key: Field | str):
        """Get MTF data array(s) by field object or identifying name."""
        if not isinstance(key, (Field, str)):
            raise TypeError()

        y = self.y

        if isinstance(key, Field):
            name = key.name
            return y[f"{name}_tan"], y[f"{name}_sag"]

        if key in y.dtype.names:
            return y[key]

        if key.casefold() == "diff_lim":
            return y["diff_lim_tan"], y["diff_lim_sag"]

        if key.casefold() == "tan":
            return self.tan
        if key.casefold() == "sag":
            return self.sag

        raise ValueError()

    @property
    def description(self) -> str:
        """A brief description of what this FFT-MTF output represents."""
        is_poly = len(self.__metadata.waves) > 1
        return (
            f"{'Poly' if is_poly else 'Mono'}chromatic MTF at Surface: {self.__metadata.surf_name}"
        )

    # TODO (sjr) Might be better for sag, tan properties to return structured numpy
    #            array instead of dict? Could also make these return just a normal
    #            numpy array directly if this output is for just one field.

    @property
    def sag(self):
        """A dict mapping field names to sagittal MTF data."""
        return {
            name.split("_sag")[0]: self.__y[name]
            for name in self.__y.dtype.names
            if name.endswith("_sag")
        }

    @property
    def tan(self):
        """A dict mapping field names to tangential MTF data."""
        return {
            name.split("_tan")[0]: self.__y[name]
            for name in self.__y.dtype.names
            if name.endswith("_tan")
        }

    @property
    def x(self):
        """The spatial frequency values."""
        return Quantity(self.__x.copy(), self.__metadata.mtf_units)

    @property
    def xlabel(self) -> str:
        """Label for the x-axis."""
        mtf_u_str = f"{self.__metadata.mtf_units:~P}".replace("1/", "cycles/")
        return f"{self.__xlabel} [{mtf_u_str}]"

    @property
    def y(self):
        """The Modulus of the OFT (MTF) values as a structured :class:`numpy.ndarray`."""
        return self.__y.copy()

    @property
    def ylabel(self) -> str:
        """Label for the y-axis."""
        return self.__ylabel

    def _scan_solution_plot_hook(self, fig, colors: tuple[tuple[float, float, float, float]]):
        from matplotlib.lines import Line2D
        import matplotlib.pyplot as plt

        if not isinstance(fig, plt.Figure):
            raise TypeError()

        ax = fig.gca()

        p_iter = iter(self.__y.dtype.names)
        for (tan, sag), color in zip(zip(p_iter, p_iter), colors):
            ax.plot(self.__x, self.__y[tan], color=color, ls="-")
            ax.plot(self.__x, self.__y[sag], color=color, ls="--")

        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)
        ax.legend(
            handles=[
                Line2D([0], [0], color="k", linestyle="-", label="Tangential"),
                Line2D([0], [0], color="k", linestyle="--", label="Sagittal"),
            ]
        )

        ax.grid(which="both", axis="both", alpha=0.5)

    def plot(
        self,
        fig=None,
        title: str | bool = None,
        cmap: str = "viridis",
        tight_autoscale: bool = True,
        grid_alpha=0.5,
    ):
        """Plot the FFT-MTF output results on a single figure."""
        import matplotlib.cm as cm
        from matplotlib.lines import Line2D
        import matplotlib.pyplot as plt

        if fig is None:
            fig, ax = plt.subplots()
        else:
            if not isinstance(fig, plt.Figure):
                raise TypeError()
            ax = fig.gca()

        cmap = cm.get_cmap(cmap, int(len(self.__y.dtype.names) / 2))
        colors = [cmap(i) for i in range(cmap.N)]

        p_iter = iter(self.__y.dtype.names)
        legend_elements = []
        for (tan, sag), label, color in zip(zip(p_iter, p_iter), self._labels, colors):
            ax.plot(self.__x, self.__y[tan], color=color, ls="-")
            ax.plot(self.__x, self.__y[sag], color=color, ls="--")
            legend_elements.extend(
                (
                    Line2D([0], [0], color=color, lw=3, label=label),
                    Line2D([0], [0], color=color, lw=2, linestyle="-", label="  Tangential"),
                    Line2D([0], [0], color=color, lw=2, linestyle="--", label="  Sagittal"),
                )
            )

        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)
        ax.legend(handles=legend_elements)

        is_poly = len(self.__metadata.waves) > 1
        if title is None or title == True:
            title = f"""{"Poly" if is_poly else "Mono"}chromatic FFT-MTF at Surface: {self.__metadata.surf_name}
Response Type: {self.__metadata.mtf_type.capitalize()}
Wavelengths: {", ".join(f"{wave.value:.3f~P}" for wave in self.__metadata.waves)}
Polarization: {"on" if self.__metadata.used_pol else "off"}"""
        if title:
            ax.set_title(title)

        ax.grid(which="both", axis="both", alpha=grid_alpha)
        ax.autoscale(enable=True, tight=tight_autoscale)

        return fig, ax
