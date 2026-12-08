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

"""NSC spot diagram output classes."""

from dataclasses import dataclass
import math
from typing import TYPE_CHECKING, Any, ClassVar, Literal, Optional, Sequence, Union, cast, overload

import numpy as np
from pint.facets.plain import PlainUnit

from .... import Quantity
from ....editor_row_base import BasicEditorRowInfo
from ....enums.analyses import AnalysisType
from ....sysdata.wavelength import Wavelength, WavelengthData
from ....utilities._type_aliases import DoubleArrayQuantityTy, DoubleArrayTy, RealQuantityTy
from ....utilities.misc import PrintableBase, is_iterable
from ....utilities.plotting import auto_process_figure, get_fig_ax, has_dark_background
from ....utilities.units import value_magnitude
from ..base import BaseExecMetadata
from .generic import AnalysisOutput

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.colors import Colormap
    from matplotlib.figure import Figure

    from ....opsys.nsc import NscSequence


@dataclass(frozen=True, eq=False)
class NscSpotExecMetadata(BaseExecMetadata):
    """NSC spot analysis execution metadata."""

    surf_info: BasicEditorRowInfo
    """Information about the object used in the NSC spot analysis."""
    face: str
    """The face of the object used in the NSC spot analysis."""
    group: str | None
    """The sequence group on which the spot analysis was performed."""
    sequences: dict[str, str]
    """The sequences involved in the NSC spot analysis."""
    waves: dict[str, WavelengthData | None]
    """The wavelengths used in the analysis."""
    wave_numbers: dict[str, int | None]
    """The wave numbers corresponding to the wavelengths used in the analysis."""
    refer_to: Literal["centroid", "middle", "vertex"]
    """The reference point used in the NSC spot analysis."""
    used_dir_cosines: bool
    """Whether direction cosines were used in the NSC spot analysis."""
    used_pol: bool
    """Whether polarization was used in the NSC spot analysis."""
    scatter_rays: bool
    """Whether ray scattering was enabled in the NSC spot analysis."""
    split_rays: bool
    """Whether ray splitting was enabled in the NSC spot analysis."""
    lens_units: PlainUnit
    """The lens units of the underlying system that the analysis was executed on."""
    source_units: PlainUnit
    """The source units of the underlying system that the analysis was executed on."""

    _exclude_from_auto_str = ("lens_units", "source_units", "wave_numbers")

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "surf_info": "Object",
        "waves": "Wavelengths",
        "refer_to": "Reference",
        "used_dir_cosines": "Direction Cosines",
        "used_pol": "Polarization",
        "scatter_rays": "Scatter Rays",
        "split_rays": "Split Rays",
    }

    _value_formatter = {
        **BaseExecMetadata._value_formatter,
        "sequences": lambda v: "\n".join(f"    {k}: {v}" for k, v in v.items()),
        "refer_to": lambda v: v.capitalize(),
    }

    _exclude_from_title: ClassVar[tuple[str, ...]] = _exclude_from_auto_str + (
        "used_dir_cosines",
        "used_pol",
        "scatter_rays",
        "split_rays",
        "surf_info",
        "face",
    )


@dataclass(frozen=True)
class NscSpotRayData:
    """Ray intercept data for one NSC spot result."""

    x: DoubleArrayQuantityTy
    """The x-coordinates of the ray intercepts, as a :class:`pint.Quantity` with a :class:`numpy.ndarray` magnitude."""
    y: DoubleArrayQuantityTy
    """The y-coordinates of the ray intercepts, as a :class:`pint.Quantity` with a :class:`numpy.ndarray` magnitude."""
    z: DoubleArrayQuantityTy
    """The z-coordinates of the ray intercepts, as a :class:`pint.Quantity` with a :class:`numpy.ndarray` magnitude."""
    l: DoubleArrayTy
    """The direction cosines of the ray intercepts along the x-axis, as a :class:`numpy.ndarray`."""
    m: DoubleArrayTy
    """The direction cosines of the ray intercepts along the y-axis, as a :class:`numpy.ndarray`."""
    n: DoubleArrayTy
    """The direction cosines of the ray intercepts along the z-axis, as a :class:`numpy.ndarray`."""
    flux: DoubleArrayQuantityTy
    """The flux of the ray intercepts, as a :class:`pint.Quantity` with a :class:`numpy.ndarray` magnitude."""


class NscSpotResultInfo(PrintableBase):
    """Information about one NSC spot analysis result."""

    def __init__(
        self,
        output: "NscSpotOutput",
        sequence_number: int,
        sequence_name: str,
        sequence_description: str,
        wave_number: int | None,
        wave_name: str,
        wave: WavelengthData | None,
    ):
        """Initialize the info."""
        self.__sequence_name = sequence_name
        self.__sequence_description = sequence_description
        self.__wave_name = wave_name
        self.__wave = wave

        results = output.TheNscSpotResults
        args = (sequence_number,) if wave_number is None else (sequence_number, wave_number)

        self.__is_valid = bool(results.GetIsValid_For(*args))
        self.__num_points = int(results.GetNumberOfPoints_For(*args))
        self.__total_flux = Quantity(float(results.GetTotalFlux_For(*args)), output.metadata.source_units)

        lu = output.metadata.lens_units
        self.__x_ref = Quantity(float(results.GetRefCoord_X_For(*args)), lu)
        self.__y_ref = Quantity(float(results.GetRefCoord_Y_For(*args)), lu)
        self.__z_ref = Quantity(float(results.GetRefCoord_Z_For(*args)), lu)
        self.__rms_spot_x = Quantity(float(results.GetRMSSpot_X_For(*args)), "um")
        self.__rms_spot_y = Quantity(float(results.GetRMSSpot_Y_For(*args)), "um")
        self.__rms_spot_size = Quantity(float(results.GetRMSSpotSize_For(*args)), "um")
        self.__geo_spot_size = Quantity(float(results.GetGeoSpotSize_For(*args)), "um")
        self.__airy_disk = Quantity(float(results.GetAiryDisk_For(*args)), "um")
        self.__airy_is_valid = bool(results.GetAiryIsValid_For(*args))
        self.__airy_error_code = str(results.GetAiryErrorCode_For(*args))

        self.__ray_data = NscSpotRayData(
            x=Quantity(_vector_to_array(results.GetSpotData_X_For(*args)), "um").to(lu),
            y=Quantity(_vector_to_array(results.GetSpotData_Y_For(*args)), "um").to(lu),
            z=Quantity(_vector_to_array(results.GetSpotData_Z_For(*args)), "um").to(lu),
            l=_vector_to_array(results.GetSpotData_L_For(*args)),
            m=_vector_to_array(results.GetSpotData_M_For(*args)),
            n=_vector_to_array(results.GetSpotData_N_For(*args)),
            flux=Quantity(_vector_to_array(results.GetSpotData_Flux_For(*args)), output.metadata.source_units),
        )

    def __str__(self) -> str:
        """Make a string representation of the spot data."""
        return f"""NSC Spot Info for Sequence '{self.__sequence_name}', Wave '{self.__wave_name}':
    Number of Points : {self.__num_points}
    Total Flux       : {self.__total_flux:~P}
    GEO Spot Radius  : {self.__geo_spot_size:~P}
    RMS Spot Radius  : {self.__rms_spot_size:~P}
    Reference X      : {self.__x_ref:~P}
    Reference Y      : {self.__y_ref:~P}
    Reference Z      : {self.__z_ref:~P}
    Airy Disk Radius : {self.__airy_disk:~P}"""

    @property
    def sequence_name(self) -> str:
        """The sequence name corresponding to these data."""
        return self.__sequence_name

    @property
    def sequence_description(self) -> str:
        """The sequence path corresponding to these data."""
        return self.__sequence_description

    @property
    def wavelength(self) -> WavelengthData | None:
        """The wavelength corresponding to these data, or None for source wavelength mode."""
        return self.__wave

    @property
    def wave_name(self) -> str:
        """The wavelength name corresponding to these data."""
        return self.__wave_name

    @property
    def ray_data(self) -> NscSpotRayData:
        """Ray intercept and direction data corresponding to these results."""
        return self.__ray_data

    @property
    def is_valid(self) -> bool:
        """Whether the spot result is valid."""
        return self.__is_valid

    @property
    def num_points(self) -> int:
        """Number of ray intercept points in the result."""
        return self.__num_points

    @property
    def total_flux(self) -> RealQuantityTy:
        """Total flux in the result."""
        return self.__total_flux

    @property
    def geo_spot_size(self) -> RealQuantityTy:
        """Geometric spot size reported by the analysis."""
        return self.__geo_spot_size

    @property
    def rms_spot_size(self) -> RealQuantityTy:
        """Root-mean-square radial spot size reported by the analysis."""
        return self.__rms_spot_size

    @property
    def rms_spot_x(self) -> RealQuantityTy:
        """RMS spot size in x reported by the analysis."""
        return self.__rms_spot_x

    @property
    def rms_spot_y(self) -> RealQuantityTy:
        """RMS spot size in y reported by the analysis."""
        return self.__rms_spot_y

    @property
    def x_reference(self) -> RealQuantityTy:
        """Reference point x coordinate."""
        return self.__x_ref

    @property
    def y_reference(self) -> RealQuantityTy:
        """Reference point y coordinate."""
        return self.__y_ref

    @property
    def z_reference(self) -> RealQuantityTy:
        """Reference point z coordinate."""
        return self.__z_ref

    @property
    def airy_disk_radius(self) -> RealQuantityTy:
        """Airy disk radius reported by the analysis."""
        return self.__airy_disk

    @property
    def airy_is_valid(self) -> bool:
        """Whether the Airy disk value is valid."""
        return self.__airy_is_valid

    @property
    def airy_error_code(self) -> str:
        """Airy disk error code reported by the analysis."""
        return self.__airy_error_code


class NscSpotOutput(AnalysisOutput[NscSpotExecMetadata]):
    """Analysis results class for NSC Spot analysis executions."""

    def __init__(self, TheResults, metadata: NscSpotExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(TheResults, AnalysisType.NSCSpotStandardNative, metadata, *args, **kwargs)

        self.__spot_info: dict[tuple[str, str], NscSpotResultInfo] = {}
        for ns, (sequence_name, sequence_description) in enumerate(self.metadata.sequences.items(), start=1):
            for wave_name, wave_data in self.metadata.waves.items():
                wave_number = self.metadata.wave_numbers[wave_name]
                self.__spot_info[(sequence_name, wave_name)] = NscSpotResultInfo(
                    self,
                    ns,
                    sequence_name,
                    sequence_description,
                    wave_number,
                    wave_name,
                    wave_data,
                )

    def __str__(self) -> str:
        """Make a string representation of the spot result data."""
        return (
            super().__str__()
            + "\n\n"
            + f"Flux-weighted GEO Spot Radius : {self.weighted_geo_spot_size:~P}\n"
            + f"Flux-weighted RMS Spot Radius : {self.weighted_rms_spot_size:~P}\n\n"
            + "\n\n".join((str(info) for info in self.__spot_info.values()))
        )

    @overload
    def __getitem__(self, key: tuple[Union["NscSequence", str], Wavelength | str]) -> NscSpotResultInfo: ...
    @overload
    def __getitem__(self, key: Union["NscSequence", Wavelength]) -> tuple[NscSpotResultInfo, ...]: ...

    def __getitem__(self, key):
        """Get spot result info by sequence and / or wavelength.

        Parameters
        ----------
        key : tuple[:class:`.NscSequence` | str, :class:`.Wavelength` | str]
            | :class:`.NscSequence` | :class:`.Wavelength`
            The key specifying the sequence and / or wavelength for which to retrieve the spot result info.

        Returns
        -------
        :class:`.NscSpotResultInfo` | tuple[:class:`.NscSpotResultInfo`, ...]
            The spot result info corresponding to the specified key.
        """
        from ....opsys.nsc import NscSequence

        _make_type_error = lambda: TypeError(
            "Expected key to be a tuple of the (sequence, wavelength), or the names "
            "of the sequence, wavelength; or a single sequence, or single wavelength."
        )

        if is_iterable(key):
            if len(key) != 2:
                raise _make_type_error()

            maybe_sequence, maybe_wave = key
            if maybe_sequence is None or maybe_wave is None:
                raise ValueError(
                    "Neither sequence nor wavelength in the key tuple can be None. This likely indicates "
                    "that you used one of the lookup methods with no valid input."
                )
            if not isinstance(maybe_sequence, (NscSequence, str)):
                raise _make_type_error()
            if not isinstance(maybe_wave, (Wavelength, str)):
                raise _make_type_error()

            sequence = maybe_sequence.name if isinstance(maybe_sequence, NscSequence) else maybe_sequence
            wave = maybe_wave.name if isinstance(maybe_wave, Wavelength) else maybe_wave
            return self.__spot_info[(sequence, wave)]

        if isinstance(key, NscSequence):
            return tuple(info for (sequence_name, _), info in self.__spot_info.items() if sequence_name == key.name)
        if isinstance(key, Wavelength):
            return tuple(info for (_, wave_name), info in self.__spot_info.items() if wave_name == key.name)

        raise _make_type_error()

    @property
    def description(self) -> str:
        """A brief description of the NSC spot output."""
        nseq, nwaves = len(self.metadata.sequences), len(self.metadata.waves)
        return f"NSC Spot Info for {nseq} sequences, {nwaves} wavelengths at Object: {self.metadata.surf_info.label}"

    @property
    def spot_info(self) -> dict[tuple[str, str], NscSpotResultInfo]:
        """The spot result information for each computed sequence and wavelength name pair."""
        return self.__spot_info.copy()

    @property
    def weighted_geo_spot_size(self) -> RealQuantityTy:
        """The flux-weighted geometric spot size over all sequences and wavelengths."""
        return self._flux_weighted_spot_size("geo_spot_size")

    @property
    def weighted_rms_spot_size(self) -> RealQuantityTy:
        """The flux-weighted RMS spot size over all sequences and wavelengths."""
        return self._flux_weighted_spot_size("rms_spot_size")

    def _flux_weighted_spot_size(self, attr: str) -> RealQuantityTy:
        weights = 0.0
        spot: RealQuantityTy = Quantity(0.0, "um")
        for info in self.__spot_info.values():
            weight = float(info.total_flux.m)
            weights += weight
            spot += cast(RealQuantityTy, weight * getattr(info, attr))

        if weights == 0.0:
            return Quantity(math.nan, "um")
        return spot / weights

    @property
    def units_x(self) -> PlainUnit:
        """Units for the x coordinate."""
        return self.metadata.lens_units

    @property
    def units_y(self) -> PlainUnit:
        """Units for the y coordinate."""
        return self.metadata.lens_units

    @property
    def TheNscSpotResults(self) -> Any:
        """The underlying ZOS-API NSC spot results object.

        Type: ``ZOSAPI.Analysis.Data.IAR_NSCSpotResults``
        """
        if TheResults := self.TheResults:
            return TheResults.NSCSpotData
        return None

    @overload
    def get(self, key: tuple[Union["NscSequence", str] | None, Wavelength | str | None]) -> NscSpotResultInfo: ...
    @overload
    def get(self, key: Union["NscSequence", Wavelength] | None) -> tuple[NscSpotResultInfo, ...]: ...

    def get(self, key):
        """Retrieve the spot result info for a given sequence and wavelength.

        Parameters
        ----------
        key : tuple[:class:`.NscSequence` | str, :class:`.Wavelength` | str]
            | :class:`.NscSequence` | :class:`.Wavelength`
            The key specifying the sequence and / or wavelength for which to retrieve the spot result info.

        Returns
        -------
        :class:`.NscSpotResultInfo` | tuple[:class:`.NscSpotResultInfo`, ...] | None
            The spot result info corresponding to the specified key, or ``None`` if not found.
        """
        try:
            return self[key]
        except (KeyError, TypeError, ValueError):
            return None

    @auto_process_figure()
    def plot(
        self,
        fig: Optional["Figure"] = None,
        header: str | bool = True,
        title: str | bool = True,
        show: bool = True,
        cmap: Optional[Union[str, "Colormap"]] = None,
        split: Literal["sequence", "sequence + wave", "wave + sequence"] | None = "sequence",
        show_reference: bool = False,
        show_airy_disk: bool = False,
        marker: str | dict[str, str] = ".",
        markersize: float | dict[str, float] = 1.0,
        tight_autoscale: bool = True,
        **_,
    ) -> tuple["Figure", Union["Axes", Sequence["Axes"]]]:
        """Plot the NSC spot diagram results on a single figure.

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

        cmap : str | :class:`matplotlib.colors.Colormap` | None
            Name of a colormap, or a colormap object itself. This is sampled from
            to plot the individual wavelength data traces.

            Default: None, such that the default in ``matplotlib.rcParams["image.cmap"]`` is used.

        split : {"sequence", "sequence + wave", "wave + sequence"} | None
            The method to split the plots into subplots.

            Default: "sequence", such that one subplot is created for each sequence.

        show_reference : bool
            Whether to display the reference point(s) on the plot(s).

            Default: False

        show_airy_disk : bool
            Whether to display the Airy disk(s) on the plot(s).

            Default: False

        marker : str | dict[str, str]
            Marker style for the plotted points. Can be a single string for all wavelengths
            or a dictionary mapping each wavelength name to a marker style.

            Default: "."

        markersize : float | dict[str, float]
            Marker size for the plotted points. Can be a single float for all wavelengths
            or a dictionary mapping each wavelength name to a marker size.

            Default: 1.0

        tight_autoscale : bool
            See the ``tight`` argument in :meth:`matplotlib.Axes.autoscale`.

            Default: True

        Returns
        -------
        fig : :class:`matplotlib.figure.Figure`
            The figure object.

        axes : :class:`matplotlib.axes.Axes` | Sequence[:class:`matplotlib.axes.Axes`]
            The corresponding axes object(s).
        """
        import matplotlib.pyplot as plt

        sequence_names = tuple(self.metadata.sequences.keys())
        wave_names = tuple(self.metadata.waves.keys())

        cmap_ = plt.get_cmap(cmap, len(wave_names))
        colors = [cmap_(i) for i in range(cmap_.N)]

        if isinstance(marker, str):
            marker = {wave_name: marker for wave_name in wave_names}
        if isinstance(markersize, (int, float)):
            markersize = {wave_name: markersize for wave_name in wave_names}

        match split:
            case "sequence":
                N = len(sequence_names)
                cols = math.ceil(math.sqrt(N)) if N > 1 else max(N, 1)
                rows = math.ceil(N / cols) if N > 1 else 1

                fig, axes = get_fig_ax(fig, nrows=rows, ncols=cols, squeeze=False)
                assert isinstance(axes, np.ndarray)

                for ax in axes.flatten()[N:]:
                    fig.delaxes(ax)

                for idx, sequence_name in enumerate(sequence_names):
                    ax = cast("Axes", axes[divmod(idx, cols)])
                    self._plot_sequence_axis(
                        ax,
                        sequence_name,
                        wave_names,
                        colors,
                        marker,
                        markersize,
                        show_reference,
                        show_airy_disk,
                    )
                    ax.autoscale(enable=True, tight=tight_autoscale)
                    ax.set_aspect("equal", adjustable="datalim")
            case "sequence + wave" | "wave + sequence":
                if split == "sequence + wave":
                    rows = len(sequence_names)
                    cols = len(wave_names)
                    enumer = enumerate(((s, w) for s in sequence_names for w in wave_names))
                else:
                    rows = len(wave_names)
                    cols = len(sequence_names)
                    enumer = enumerate(((s, w) for w in wave_names for s in sequence_names))
                N = rows * cols

                fig, axes = get_fig_ax(fig, nrows=rows, ncols=cols, squeeze=False)
                assert isinstance(axes, np.ndarray)

                for idx, (sequence_name, wave_name) in enumer:
                    ax = cast("Axes", axes[divmod(idx, cols)])
                    self._plot_single_axis(
                        ax,
                        sequence_name,
                        wave_name,
                        colors[idx % len(colors)],
                        marker,
                        markersize,
                        show_reference,
                        show_airy_disk,
                    )
                    ax.autoscale(enable=True, tight=tight_autoscale)
                    ax.set_aspect("equal", adjustable="datalim")
            case None:
                N = rows = cols = 1
                fig, axes = get_fig_ax(fig, nrows=1, ncols=1, squeeze=False)
                assert isinstance(axes, np.ndarray)
                ax = cast("Axes", axes[0, 0])
                for idx, (sequence_name, wave_name) in enumerate(((s, w) for s in sequence_names for w in wave_names)):
                    self._plot_single_axis(
                        ax,
                        sequence_name,
                        wave_name,
                        colors[idx % len(colors)],
                        marker,
                        markersize,
                        show_reference,
                        show_airy_disk,
                        add_title=False,
                    )
                ax.legend()
                if title == True:
                    title = self.title + (
                        f"\nFlux-weighted GEO Spot: {self.weighted_geo_spot_size:.3f~P}"
                        f"\nFlux-weighted RMS Spot: {self.weighted_rms_spot_size:.3f~P}"
                    )
                if title:
                    ax.set_title(title)
                ax.autoscale(enable=True, tight=tight_autoscale)
                ax.set_aspect("equal", adjustable="datalim")
            case _:
                raise ValueError(
                    f"Invalid value for 'split': {split}. Expected 'sequence', 'sequence + wave', "
                    "'wave + sequence', or None."
                )

        w, h = fig.get_size_inches()
        fig.set_size_inches(cols * w, rows * h)

        if N == 1:
            return fig, axes[0, 0]
        return fig, axes  # type: ignore

    def _plot_sequence_axis(
        self,
        ax,
        sequence_name,
        wave_names,
        colors,
        marker,
        markersize,
        show_reference,
        show_airy_disk,
    ):
        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)
        geo_spot: RealQuantityTy = Quantity(0.0, "um")
        rms_spot: RealQuantityTy = Quantity(0.0, "um")
        for wave_name, color in zip(wave_names, colors):
            info = self.__spot_info[(sequence_name, wave_name)]
            self._scatter_or_quiver(
                ax,
                info,
                wave_name,
                color,
                marker,
                markersize,
                show_reference,
                show_airy_disk=color if show_airy_disk else None,
                label=True,
            )
            weight = float(info.total_flux.m)
            geo_spot += cast(RealQuantityTy, info.geo_spot_size * weight)
            rms_spot += cast(RealQuantityTy, info.rms_spot_size * weight)

        weights = sum(self.__spot_info[sequence_name, wave_name].total_flux for wave_name in wave_names)
        num_hits = sum(self.__spot_info[sequence_name, wave_name].num_points for wave_name in wave_names)
        ax.legend()
        ax_title = sequence_name
        if value_magnitude(weights) != 0.0:
            ax_title += f"\nTotal Flux: {weights:.3g~P}"
            ax_title += f"\nTotal Hits: {num_hits}"
            geo_spot /= weights.m
            rms_spot /= weights.m
            if len(wave_names) > 1:
                ax_title += f"\nFlux-weighted GEO Spot: {geo_spot:.3f~#P}\nFlux-weighted RMS Spot: {rms_spot:.3f~#P}"
            else:
                ax_title += f"\nGEO Spot: {geo_spot:.3f~#P}\nRMS Spot: {rms_spot:.3f~#P}"
        ax.set_title(ax_title)

    def _plot_single_axis(
        self,
        ax,
        sequence_name,
        wave_name,
        color,
        marker,
        markersize,
        show_reference,
        show_airy_disk,
        add_title=True,
    ):
        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)
        info = self.__spot_info[(sequence_name, wave_name)]
        if show_airy_disk:
            airy_disk_color = "white" if has_dark_background() else "black"
        else:
            airy_disk_color = None
        self._scatter_or_quiver(
            ax,
            info,
            wave_name,
            color,
            marker,
            markersize,
            show_reference,
            show_airy_disk=airy_disk_color,
            label=not add_title,
        )
        if add_title:
            wave_data = self.metadata.waves[wave_name]
            wave_label = wave_name if wave_data is None else wave_data.description
            ax.set_title(
                f"{sequence_name}; {wave_label}"
                f"\nTotal Flux: {info.total_flux:.3g~P}"
                f"\nTotal Hits: {info.num_points}"
                f"\nGEO Spot: {info.geo_spot_size:.3f~#P}"
                f"\nRMS Spot: {info.rms_spot_size:.3f~#P}"
                f"\nAiry Disk Radius: {info.airy_disk_radius:.3f~#P}"
                if info.airy_is_valid
                else ""
            )

    def _scatter_or_quiver(
        self,
        ax,
        info: NscSpotResultInfo,
        wave_name,
        color,
        marker,
        markersize,
        show_reference,
        show_airy_disk: str | None,
        label=False,
    ):
        from matplotlib.patches import Circle

        data = info.ray_data
        x = data.x.m
        y = data.y.m
        wave_data = self.metadata.waves[wave_name]
        wave_label = wave_name if wave_data is None else wave_data.description
        m = marker.get(wave_name, marker.get("*", "."))
        s = markersize.get(wave_name, markersize.get("*", 1.0))
        plot_label = wave_label if label else None

        if not self.metadata.used_dir_cosines:
            ax.scatter(x, y, color=color, label=plot_label, marker=m, s=s)
            if show_reference:
                ref_label = f"Reference for {wave_label}" if plot_label else None
                ax.scatter(
                    info.x_reference.m,
                    info.y_reference.m,
                    color=color,
                    label=ref_label,
                    marker="D",
                    s=10,
                    alpha=0.5,
                )
            if show_airy_disk and info.airy_is_valid:
                adr = info.airy_disk_radius
                ax.add_patch(
                    Circle(
                        (info.x_reference.m, info.y_reference.m),
                        adr.to(self.metadata.lens_units).m,
                        fill=True,
                        color=show_airy_disk,
                        alpha=0.25,
                        linestyle="-",
                        linewidth=1,
                        label=f"Airy Disk (r = {adr:.3f~P}) for {wave_label}" if plot_label else None,
                    )
                )
        else:
            ax.quiver(x, y, data.l, data.m, color=color, label=plot_label, angles="xy", scale_units="xy", scale=s)


def _vector_to_array(vector) -> DoubleArrayTy:
    data = getattr(vector, "Data", None)
    if data is None:
        data = getattr(vector, "Values", vector)
    return np.array(data, dtype=float)
