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

"""Spot diagram output classes."""

from dataclasses import dataclass
import math
from typing import TYPE_CHECKING, Any, ClassVar, Literal, Optional, Sequence, Union, cast, overload

import numpy as np
from pint.facets.plain import PlainUnit

from .... import Quantity
from ....editor_row_base import BasicEditorRowInfo
from ....enums.analyses import AnalysisType
from ....sysdata.field import Field, FieldData
from ....sysdata.wavelength import Wavelength, WavelengthData
from ....utilities._type_aliases import RealQuantityTy
from ....utilities.misc import PrintableBase, is_iterable
from ....utilities.plotting import auto_process_figure, get_fig_ax
from ..base import BaseExecMetadata
from .generic import AnalysisOutput

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.colors import Colormap
    from matplotlib.figure import Figure

    from ..tools.seq_ray_trace import BatchRayTraceResults, StructuredBatchRayTraceData


@dataclass(frozen=True, eq=False)
class StandardSpotExecMetadata(BaseExecMetadata):
    """Standard spot analysis execution metadata."""

    surf_info: BasicEditorRowInfo
    fields: dict[str, FieldData]
    waves: dict[str, WavelengthData]
    refer_to: Literal["chief", "centroid", "middle", "vertex"]
    used_dir_cosines: bool
    used_pol: bool
    spatial_units: PlainUnit
    lens_units: PlainUnit

    _exclude_from_auto_str = ("spatial_units", "lens_units")

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "surf_info": "Surface",
        "waves": "Wavelengths",
        "refer_to": "Reference",
        "used_dir_cosines": "Direction Cosines",
        "used_pol": "Polarization",
    }

    _value_formatter = {
        **BaseExecMetadata._value_formatter,
        "refer_to": lambda v: v.capitalize(),
    }

    _exclude_from_title: ClassVar[tuple[str, ...]] = _exclude_from_auto_str + ("used_dir_cosines", "surf_info")


# TODO (sjr) Change this to dataclass inheriting from BaseFrozenData?
class SpotResultInfo(PrintableBase):
    """Information about spot analysis results."""

    def __init__(
        self,
        output: "StandardSpotOutput",
        trace_data: "StructuredBatchRayTraceData",
        field_number: int,
        field_name: str,
        field: FieldData,
        wave_number: int,
        wave_name: str,
        wave: WavelengthData,
    ):
        """Construct the info."""
        self.__trace_data = trace_data
        self.__field = field
        self.__field_name = field_name
        self.__wave = wave
        self.__wave_name = wave_name

        fnum, wnum = field_number, wave_number

        self.__x_ref = Quantity(
            output.TheSpotData.GetReferenceCoordinate_X_For(fnum, wnum),
            output.metadata.lens_units,
        )
        self.__y_ref = Quantity(
            output.TheSpotData.GetReferenceCoordinate_Y_For(fnum, wnum),
            output.metadata.lens_units,
        )

        dx = (self.trace_data.x - self.x_reference).to(output.metadata.spatial_units).m
        dy = (self.trace_data.y - self.y_reference).to(output.metadata.spatial_units).m
        self.__geo_spot_size = Quantity(np.max(np.sqrt(dx**2 + dy**2)), output.metadata.spatial_units)
        self.__rms_spot_size = Quantity(np.sqrt(np.mean(dx**2 + dy**2)), output.metadata.spatial_units)

    def __str__(self) -> str:
        """Make a string representation of the spot data."""
        return f"""Spot Info for Field '{self.__field_name}', Wave '{self.__wave_name}':
    GEO Spot Radius : {self.__geo_spot_size:~P}
    RMS Spot Radius : {self.__rms_spot_size:~P}
    Reference X     : {self.__x_ref:~P}
    Reference Y     : {self.__y_ref:~P}"""

    @property
    def trace_data(self) -> "StructuredBatchRayTraceData":
        """The trace data corresponding to these results."""
        return self.__trace_data

    @property
    def field(self) -> FieldData:
        """The field corresponding to these data."""
        return self.__field

    @property
    def wavelength(self) -> WavelengthData:
        """The wavelength corresponding to these data."""
        return self.__wave

    @property
    def geo_spot_size(self) -> RealQuantityTy:
        """Radius of the circle, centered at the reference point, which encloses all the rays."""
        return self.__geo_spot_size

    @property
    def rms_spot_size(self) -> RealQuantityTy:
        """The root-mean-square radial size."""
        return self.__rms_spot_size

    @property
    def x_reference(self) -> RealQuantityTy:
        """Reference point x coordinate."""
        return self.__x_ref

    @property
    def y_reference(self) -> RealQuantityTy:
        """Reference point y coordinate."""
        return self.__y_ref


class StandardSpotOutput(AnalysisOutput[StandardSpotExecMetadata]):
    """Analysis results class for Standard Spot analysis executions."""

    def __init__(
        self,
        TheResults,
        metadata: StandardSpotExecMetadata,
        batch_trace_results: dict[str, "BatchRayTraceResults"],
        *args,
        **kwargs,
    ):
        """Construct the output."""
        super().__init__(TheResults, AnalysisType.StandardSpot, metadata, *args, **kwargs)

        self.__spot_info: dict[tuple[str, str], SpotResultInfo] = {}
        for nf, (field, fdata) in enumerate(self.metadata.fields.items()):
            batch_trace = batch_trace_results[field]
            for nw, (wave, wdata) in enumerate(self.metadata.waves.items()):
                self.__spot_info[(field, wave)] = SpotResultInfo(
                    self, batch_trace[wave], nf + 1, field, fdata, nw + 1, wave, wdata
                )

    def __str__(self) -> str:
        """Make a string representation of the spot result data."""
        return (
            super().__str__()
            + "\n\n"
            + f"Weighted GEO Spot Radius : {self.weighted_geo_spot_size:~P}\n"
            + f"Weighted RMS Spot Radius : {self.weighted_rms_spot_size:~P}\n\n"
            + "\n\n".join((str(info) for info in self.__spot_info.values()))
        )

    @overload
    def __getitem__(self, key: tuple[Field | str, Wavelength | str]) -> SpotResultInfo: ...
    @overload
    def __getitem__(self, key: Field | Wavelength) -> tuple[SpotResultInfo, ...]: ...

    def __getitem__(self, key):
        """Get spot result info by field and / or wavelength.

        Parameters
        ----------
        key : tuple[:class:`Field` | str, :class:`Wavelength` | str] | :class:`Field` | :class:`Wavelength`
            The key to retrieve the spot result info. Can be either a tuple of (field, wave)
            or a single field or wavelength. If a single field is provided, will return results
            for all wavelengths corresponding to that field. If a single wavelength is provided,
            will return results for all fields corresponding to that wavelength.

        Returns
        -------
        out : :class:`SpotResultInfo` | tuple[:class:`SpotResultInfo`, ...]
            The spot result info for the given key. If a single field and wavelength are provided,
            a single SpotResultInfo object will be returned. If only a field or wavelength is provided,
            a tuple of SpotResultInfo objects will be returned corresponding to all results for that
            field or wavelength.

        Raises
        ------
        KeyError
            If the key is not found in the spot result info.
        TypeError
            If the key is not of the expected type.
        ValueError
            If the key is a tuple but does not contain exactly two elements, or if either element of the tuple is None.
        """
        _make_type_error = lambda: TypeError(
            "Expected key to be a tuple of the (field, wavelength), or the names "
            "of the field, wavelength; or a single field, or single wavelength."
        )

        if is_iterable(key):
            if len(key) != 2:
                raise _make_type_error()

            maybe_field, maybe_wave = key
            if maybe_field is None or maybe_wave is None:
                raise ValueError(
                    "Neither field nor wavelength in the key tuple can be None. This likely indicates "
                    "that you used one of the 'get_field' or 'get_wavelength' methods with no valid input."
                )
            if not isinstance(maybe_field, (Field, str)):
                raise _make_type_error()
            if not isinstance(maybe_wave, (Wavelength, str)):
                raise _make_type_error()

            if isinstance(maybe_field, Field):
                field = maybe_field.name
            else:
                field = maybe_field
            if isinstance(maybe_wave, Wavelength):
                wave = maybe_wave.name
            else:
                wave = maybe_wave

            return self.__spot_info[(field, wave)]

        if isinstance(key, (Field, Wavelength)):
            return tuple(info for k, info in self.__spot_info.items() if key.name in k)

        raise _make_type_error()

    @property
    def description(self) -> str:
        """A brief description of the standard spot output."""
        nfields, nwaves = len(self.metadata.fields), len(self.metadata.waves)
        return (
            f"Standard Spot Info for {nfields} fields, {nwaves} wavelengths at Surface: {self.metadata.surf_info.label}"
        )

    @property
    def spot_info(self) -> dict[tuple[str, str], SpotResultInfo]:
        """The spot result information for each computed field and wavelength name pair."""
        return self.__spot_info.copy()

    @property
    def weighted_geo_spot_size(self) -> RealQuantityTy:
        """The weighted geometric spot size over all fields and wavelengths."""
        weights = 0.0
        geo_spot: RealQuantityTy = Quantity(0.0, self.metadata.spatial_units)
        for field_name, fdata in self.metadata.fields.items():
            for wave_name, wdata in self.metadata.waves.items():
                weight = fdata.weight * wdata.weight
                weights += weight
                spot_size = self.__spot_info[(field_name, wave_name)].geo_spot_size
                geo_spot += cast(RealQuantityTy, weight * spot_size)

        if weights == 0.0:
            return Quantity(math.nan, self.metadata.spatial_units)
        return geo_spot / weights

    @property
    def weighted_rms_spot_size(self) -> RealQuantityTy:
        """The weighted RMS spot size over all fields and wavelengths."""
        weights = 0.0
        rms_spot: RealQuantityTy = Quantity(0.0, self.metadata.spatial_units)
        for field_name, fdata in self.metadata.fields.items():
            for wave_name, wdata in self.metadata.waves.items():
                weight = fdata.weight * wdata.weight
                weights += weight
                spot_size = self.__spot_info[(field_name, wave_name)].rms_spot_size
                rms_spot += cast(RealQuantityTy, weight * spot_size)

        if weights == 0.0:
            return Quantity(math.nan, self.metadata.spatial_units)
        return rms_spot / weights

    @property
    def units_x(self) -> PlainUnit:
        """Units for the x coordinate."""
        return self.metadata.lens_units

    @property
    def units_y(self) -> PlainUnit:
        """Units for the y coordinate."""
        return self.metadata.lens_units

    @property
    def TheSpotData(self) -> Any:
        """The underlying ZOS-API spot data result matrix object.

        Type: ``ZOSAPI.Analysis.Data.IAR_SpotDataResultMatrix``
        """
        if TheResults := self.TheResults:
            return TheResults.SpotData
        return None

    @overload
    def get(self, key: tuple[Field | str | None, Wavelength | str | None]) -> SpotResultInfo: ...
    @overload
    def get(self, key: Field | Wavelength | None) -> tuple[SpotResultInfo, ...]: ...

    def get(self, key):
        """Retrieve the spot result info for a given field and wavelength.

        Parameters
        ----------
        key : tuple[:class:`Field` | str, :class:`Wavelength` | str] | :class:`Field` | :class:`Wavelength`
            The key to retrieve the spot result info. Can be either a tuple of (field, wave)
            or a single field or wavelength. If a single field is provided, will return results
            for all wavelengths corresponding to that field. If a single wavelength is provided,
            will return results for all fields corresponding to that wavelength.

        Returns
        -------
        out : :class:`SpotResultInfo` | tuple[:class:`SpotResultInfo`, ...]
            The spot result info for the given key. If a single field and wavelength are provided,
            a single SpotResultInfo object will be returned. If only a field or wavelength is provided,
            a tuple of SpotResultInfo objects will be returned corresponding to all results for that
            field or wavelength.

            If the key is not found in the spot result info, or if the key is not of the expected type,
            None will be returned.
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
        split: Literal["field", "field + wave", "wave + field"] | None = "field",
        show_reference: bool = False,
        marker: str | dict[str, str] = ".",
        markersize: float | dict[str, float] = 1.0,
        tight_autoscale: bool = True,
        **_,
    ) -> tuple["Figure", Union["Axes", Sequence["Axes"]]]:
        """Plot the spot diagram results on a single figure.

        Parameters
        ----------
        fig : :class:`matplotlib.Figure` | None
            A pre-existing figure to plot the results onto. The current axis of this figure will
            be used.

            Default: None, such that a new figure is created.

        header : str | bool
            A custom Figure super-title, or flag indicating whether to use default header.

            Default: True, such that the default header is used.

        title : str | bool
            A custom Axes title string, or flag indicating whether to use default title.

            Default: True, such that the default title is used.

        show : bool
            Whether to display the resulting figure. This argument is effectively ignored when
            in an IPython environment such as a Jupyter Notebook, as plots will automatically
            be shown anyway after the execution of a cell.

            Default: True

        cmap : str | :class:`matplotlib.colors.Colormap` | None
            Name of a colormap, or a colormap object itself. This will be sampled from
            to plot the individual wavelength data traces.

            Default: None, such that the default in ``matplotlib.rcParams["image.cmap"]`` is used.

        split : {'field', 'field + wave', 'wave + field'} | None
            Whether to split the results into multiple subplots. If 'field', will create a subplot for each field,
            with rays for all wavelengths overlaid on each field's subplot. If 'field + wave', will create a subplot
            for each field and wavelength combination. If 'wave + field', will create a subplot for each wavelength
            and field combination. If None, will plot all rays for all fields and wavelengths on a single plot.

            Default: 'field'

        show_reference : bool
            Whether to show reference coordinate point for each wavelength in the plot. Not applicable
            if the analysis was run using direction cosines.

            Default: False

        marker : str | dict[str, str]
            The marker style to use for the rays corresponding to each wavelength. Can be a single
            marker style string, or a dictionary mapping wavelength names to marker styles. If a
            dictionary is provided but does not contain an entry for a given wavelength, the marker
            specified by the `'*'` key will be used if present; otherwise, the default marker `'.'`
            will be used.

            Default: ``'.'`` (point marker)

        markersize : float | dict[str, float]
            The marker size to use for the rays corresponding to each wavelength. Can be a single
            marker size value, or a dictionary mapping wavelength names to marker sizes. If a
            dictionary is provided but does not contain an entry for a given wavelength, the marker
            size specified by the `'*'` key will be used if present; otherwise, the default marker
            size will be used.

            Default: ``1.0`` (point marker size)

        Returns
        -------
        fig : :class:`matplotlib.Figure`
            The figure object.

        axes : :class:`matplotlib.axes.Axes` | Sequence[:class:`matplotlib.axes.Axes`]
            The corresponding axes object(s).
        """
        from matplotlib.axes import Axes
        import matplotlib.pyplot as plt

        field_names = tuple(self.metadata.fields.keys())
        wave_names = tuple(self.metadata.waves.keys())

        cmap_ = plt.get_cmap(cmap, len(wave_names))
        colors = [cmap_(i) for i in range(cmap_.N)]

        if isinstance(marker, str):
            marker = {wave_name: marker for wave_name in wave_names}
        if isinstance(markersize, (int, float)):
            markersize = {wave_name: markersize for wave_name in wave_names}

        match split:
            case "field":
                N = len(field_names)
                if N > 1:
                    cols = math.ceil(math.sqrt(N))
                    rows = math.ceil(N / cols)
                else:
                    rows = 1
                    cols = N

                fig, axes = get_fig_ax(fig, nrows=rows, ncols=cols, squeeze=False)
                assert isinstance(axes, np.ndarray)

                for ax in axes.flatten()[N:]:
                    fig.delaxes(ax)

                for idx in range(N):
                    ax = cast(Axes, axes[divmod(idx, cols)])

                    ax.set_xlabel(self.xlabel)
                    ax.set_ylabel(self.ylabel)

                    field_name = field_names[idx]
                    weights = 0.0
                    geo_spot: RealQuantityTy = Quantity(0.0, self.metadata.spatial_units)
                    rms_spot: RealQuantityTy = Quantity(0.0, self.metadata.spatial_units)
                    for wave_name, color in zip(wave_names, colors):
                        info = self.__spot_info[(field_name, wave_name)]

                        trace_data = info.trace_data
                        x = trace_data.x.m
                        y = trace_data.y.m
                        wave_label = self.metadata.waves[wave_name].description
                        m = marker.get(wave_name, marker.get("*", "."))
                        s = markersize.get(wave_name, markersize.get("*", 1.0))

                        if not self.metadata.used_dir_cosines:
                            ax.scatter(x, y, color=color, label=wave_label, marker=m, s=s)

                            wave_data = self.metadata.waves[wave_name]
                            weights += wave_data.weight
                            geo_spot += cast(RealQuantityTy, info.geo_spot_size * wave_data.weight)
                            rms_spot += cast(RealQuantityTy, info.rms_spot_size * wave_data.weight)

                            if show_reference:
                                xr = info.x_reference.m
                                yr = info.y_reference.m
                                ref_label = f"Reference for {wave_label}" if wave_label else None
                                ax.scatter(xr, yr, color=color, label=ref_label, marker="D", s=10, alpha=0.5)
                        else:
                            ld = trace_data.l
                            md = trace_data.m
                            ax.quiver(
                                x, y, ld, md, color=color, label=wave_label, angles="xy", scale_units="xy", scale=s
                            )

                    ax.legend()

                    ax_title = self.metadata.fields[field_name].description
                    if weights != 0.0:
                        geo_spot /= weights
                        rms_spot /= weights
                        if len(wave_names) > 1:
                            ax_title += f"\nWeighted GEO Spot: {geo_spot:.3f~P}\nWeighted RMS Spot: {rms_spot:.3f~P}"
                        else:
                            ax_title += f"\nGEO Spot: {geo_spot:.3f~P}\nRMS Spot: {rms_spot:.3f~P}"
                    ax.set_title(ax_title)

                    ax.autoscale(enable=True, tight=tight_autoscale)
                    ax.set_aspect("equal", adjustable="datalim")
            case "field + wave" | "wave + field":
                if split == "field + wave":
                    rows = len(field_names)
                    cols = len(wave_names)
                else:
                    rows = len(wave_names)
                    cols = len(field_names)
                N = rows * cols

                fig, axes = get_fig_ax(fig, nrows=rows, ncols=cols, squeeze=False)
                assert isinstance(axes, np.ndarray)

                if split == "field + wave":
                    enumer = enumerate(((f, w) for f in field_names for w in wave_names))
                else:
                    enumer = enumerate(((f, w) for w in wave_names for f in field_names))

                for idx, (field_name, wave_name) in enumer:
                    ax = cast(Axes, axes[divmod(idx, cols)])

                    ax.set_xlabel(self.xlabel)
                    ax.set_ylabel(self.ylabel)

                    info = self.__spot_info[(field_name, wave_name)]
                    trace_data = info.trace_data
                    x = trace_data.x.m
                    y = trace_data.y.m

                    m = marker.get(wave_name, marker.get("*", "."))
                    s = markersize.get(wave_name, markersize.get("*", 1.0))

                    color = colors[idx % len(colors)]
                    if not self.metadata.used_dir_cosines:
                        ax.scatter(x, y, color=color, marker=m, s=s)

                        if show_reference:
                            xr = info.x_reference.m
                            yr = info.y_reference.m
                            ax.scatter(xr, yr, color=color, marker="D", s=10, alpha=0.5)
                    else:
                        ld = trace_data.l
                        md = trace_data.m
                        ax.quiver(x, y, ld, md, color=color, angles="xy", scale_units="xy", scale=s)

                    wave_label = self.metadata.waves[wave_name].description
                    field_label = self.metadata.fields[field_name].description
                    ax_title = (
                        f"{field_label}; {wave_label}"
                        f"\nGEO Spot: {info.geo_spot_size:.3f~P}"
                        f"\nRMS Spot: {info.rms_spot_size:.3f~P}"
                    )
                    ax.set_title(ax_title)

                    ax.autoscale(enable=True, tight=tight_autoscale)
                    ax.set_aspect("equal", adjustable="datalim")

                for idx in range(N, rows * cols):
                    fig.delaxes(cast(Axes, axes.flatten()[idx]))

            case None:
                N = rows = cols = 1
                fig, axes = get_fig_ax(fig, nrows=1, ncols=1, squeeze=False)
                assert isinstance(axes, np.ndarray)

                ax = cast(Axes, axes[0, 0])
                ax.set_xlabel(self.xlabel)
                ax.set_ylabel(self.ylabel)

                for idx, (field_name, wave_name) in enumerate(((f, w) for f in field_names for w in wave_names)):
                    info = self.__spot_info[(field_name, wave_name)]
                    trace_data = info.trace_data
                    x = trace_data.x.m
                    y = trace_data.y.m
                    wave_label = self.metadata.waves[wave_name].description if idx < len(field_names) else None

                    m = marker.get(wave_name, marker.get("*", "."))
                    s = markersize.get(wave_name, markersize.get("*", 1.0))

                    color = colors[idx % len(colors)]
                    if not self.metadata.used_dir_cosines:
                        ax.scatter(x, y, color=color, label=wave_label, marker=m, s=s)

                        if show_reference:
                            xr = info.x_reference.m
                            yr = info.y_reference.m
                            ref_label = f"Reference for {wave_label}" if wave_label else None
                            ax.scatter(xr, yr, color=color, label=ref_label, marker="D", s=10, alpha=0.5)
                    else:
                        ld = trace_data.l
                        md = trace_data.m
                        ax.quiver(x, y, ld, md, color=color, angles="xy", scale_units="xy", scale=s)

                    ax.legend()

                if title == True:
                    title = self.title + (
                        f"\nWeighted GEO Spot: {self.weighted_geo_spot_size:.3f~P}"
                        f"\nWeighted RMS Spot: {self.weighted_rms_spot_size:.3f~P}"
                    )
                if title:
                    ax.set_title(title)
            case _:
                raise ValueError(
                    f"Invalid value for 'split': {split}. Expected 'field', 'field + wave', 'wave + field', or None."
                )

        w, h = fig.get_size_inches()
        fig.set_size_inches(rows * w, cols * h)

        if N == 1:
            return fig, axes[0, 0]
        return fig, axes  # type: ignore
