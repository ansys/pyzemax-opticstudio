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

"""Detector polar NSC object."""

from dataclasses import dataclass
import logging
import numbers
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal, Optional, Sequence, Union, cast, overload

import numpy as np

from ... import Quantity, Unit
from ...enums import NscObjectType
from ...enums.detectors import DetectorMirroringMode as MirrMode
from ...enums.detectors import _TY_MIRRORING_MODE
from ...parameter.base import IntegerParameter, _ParameterInfo
from ...parameter.coord import MaxPolarAngleParameter
from ...parameter.detectors import NumPixelsParameter
from ...parameter.sdia import RadialSizeParameter
from ...utilities._type_aliases import (
    ConvertableToRealScalarQuantityTy,
    DoubleArrayQuantityTy,
    DoubleArrayTy,
    RealQuantityTy,
)
from ...utilities.net import get_zosapi_symbol
from ...utilities.plotting import auto_process_figure
from ...utilities.strings import quoted
from ...utilities.units import lens_quantity, to_quantity, value_magnitude
from .base import DetectorObject, DetectorObjectData

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.colors import Colormap
    from matplotlib.figure import Figure
    from matplotlib.projections.polar import PolarAxes


logger = logging.getLogger(__name__)


def _validate_num_radial_pixels(value: int) -> int:
    if not isinstance(value, numbers.Integral) or value < 10 or value > 721:
        raise ValueError("num_radial_pixels must be an integer in [10, 721]")
    return int(value)


def _validate_num_angular_pixels(value: int) -> int:
    if not isinstance(value, numbers.Integral) or value < 12 or value > 720:
        raise ValueError("num_angular_pixels must be an integer in [12, 720]")
    if int(value) % 4 != 0:
        raise ValueError("num_angular_pixels must be an integer multiple of 4")
    return int(value)


def _validate_max_angle(value: ConvertableToRealScalarQuantityTy):
    theta = to_quantity(value, "degrees")
    if theta.m < 1 or theta.m > 180:
        raise ValueError("max_angle must be in [1, 180] degrees")
    return theta


def _validate_radial_size(value: ConvertableToRealScalarQuantityTy):
    radius = lens_quantity(value)
    if radius.m <= 0:
        raise ValueError("radial_size must be greater than zero")
    return radius


@dataclass(init=False, frozen=True)
class DetectorPolarObjectData(DetectorObjectData):
    """Data associated with a non-sequential detector polar object."""

    max_angle: RealQuantityTy = Quantity(180.0, "degrees")
    radial_size: RealQuantityTy = Quantity(10.0, "mm")
    num_angular_pixels: int = 180
    num_radial_pixels: int = 181
    mirroring: MirrMode = MirrMode.OFF
    mirroring_conserve_energy: bool = True

    _obj_type = NscObjectType.DetectorPolar

    _name_formatter = {
        **DetectorObjectData._name_formatter,
        "max_angle": "Maximum Angle",
        "num_angular_pixels": "Number of Angular Pixels",
        "num_radial_pixels": "Number of Radial Pixels",
    }

    _value_formatter = {
        **DetectorObjectData._value_formatter,
        "mirroring": lambda v: quoted(v.name.lower()),
    }

    def __init__(
        self,
        x: ConvertableToRealScalarQuantityTy = 0.0,
        y: ConvertableToRealScalarQuantityTy = 0.0,
        z: ConvertableToRealScalarQuantityTy = 0.0,
        tx: ConvertableToRealScalarQuantityTy = 0.0,
        ty: ConvertableToRealScalarQuantityTy = 0.0,
        tz: ConvertableToRealScalarQuantityTy = 0.0,
        material: str = "",
        max_angle: ConvertableToRealScalarQuantityTy = 180.0,
        radial_size: ConvertableToRealScalarQuantityTy = 10.0,
        num_angular_pixels: int = 180,
        num_radial_pixels: int = 181,
        mirroring: MirrMode | _TY_MIRRORING_MODE = MirrMode.OFF,
        mirroring_conserve_energy: bool = True,
    ):
        """Construct the detector polar data."""
        super().__init__(material=material, x=x, y=y, z=z, tx=tx, ty=ty, tz=tz)

        mirroring = MirrMode.from_string(mirroring) if isinstance(mirroring, str) else mirroring

        object.__setattr__(self, "max_angle", _validate_max_angle(max_angle))
        object.__setattr__(self, "radial_size", _validate_radial_size(radial_size))
        object.__setattr__(self, "num_angular_pixels", _validate_num_angular_pixels(num_angular_pixels))
        object.__setattr__(self, "num_radial_pixels", _validate_num_radial_pixels(num_radial_pixels))
        object.__setattr__(self, "mirroring", mirroring)
        object.__setattr__(self, "mirroring_conserve_energy", mirroring_conserve_energy)


_Ty_PolarDataType = Literal[
    "power",
    "power / solid angle",
    "lumens",
    "lumens / solid angle",
    "CIE 1931 xy",
    "CIE 1976 u'v'",
    "CIE 1931 tristimulus xyz",
]


class DetectorPolarObject(DetectorObject[DetectorPolarObjectData]):
    """Non-sequential detector polar object."""

    data_class_type = DetectorPolarObjectData

    _api_data_name = "IObjectDetectorPolar"

    _param_metadata = {
        **DetectorObject._param_metadata,
        "max_angle": _ParameterInfo(MaxPolarAngleParameter, "TheData.MaxAngleCell"),
        "radial_size": _ParameterInfo(RadialSizeParameter, "TheData.RadialSizeCell"),
        "num_angular_pixels": _ParameterInfo(NumPixelsParameter, "TheData.NumberAPixelsCell", axis="a"),
        "num_radial_pixels": _ParameterInfo(NumPixelsParameter, "TheData.NumberPPixelsCell", axis="p"),
        "mirroring": _ParameterInfo(IntegerParameter, "TheData.MirroringCell"),
    }

    @property
    def max_angle(self) -> MaxPolarAngleParameter:
        """Maximum polar angle in degrees."""
        return self._max_angle

    @max_angle.setter
    def max_angle(self, value: ConvertableToRealScalarQuantityTy):
        self._max_angle.value = _validate_max_angle(value)

    @property
    def radial_size(self) -> RadialSizeParameter:
        """Radial size of the detector."""
        return self._radial_size

    @radial_size.setter
    def radial_size(self, value: ConvertableToRealScalarQuantityTy):
        self._radial_size.value = _validate_radial_size(value)

    @property
    def num_angular_pixels(self) -> NumPixelsParameter:
        """Number of pixels in the azimuthal angle direction."""
        return self._num_angular_pixels

    @num_angular_pixels.setter
    def num_angular_pixels(self, value: int):
        self._num_angular_pixels.value = _validate_num_angular_pixels(value)

    @property
    def num_radial_pixels(self) -> NumPixelsParameter:
        """Number of pixels in the polar angle direction."""
        return self._num_radial_pixels

    @num_radial_pixels.setter
    def num_radial_pixels(self, value: int):
        self._num_radial_pixels.value = _validate_num_radial_pixels(value)

    @property
    def mirroring(self) -> MirrMode:
        """Get or set detector mirroring mode."""
        flag = int(self._mirroring.value)
        if flag > 3:
            flag -= 3
        if flag < 0:
            flag = 0
        return MirrMode(flag)

    @mirroring.setter
    def mirroring(self, value: MirrMode | _TY_MIRRORING_MODE):
        if isinstance(value, str):
            value = MirrMode.from_string(value)
        if not isinstance(value, MirrMode):
            raise TypeError("mirroring must be a DetectorMirroringMode or string alias")
        self._mirroring.value = int(value.value)

    @property
    def mirroring_conserve_energy(self) -> bool:
        """Get or set detector mirroring energy conservation flag."""
        return int(self._mirroring.value) <= 3

    @mirroring_conserve_energy.setter
    def mirroring_conserve_energy(self, value: bool):
        mirr_flag = int(self._mirroring.value)
        if value:
            if mirr_flag > 3:
                mirr_flag -= 3
        else:
            if mirr_flag == 0:
                logger.warning(
                    "Mirroring is switched off, so attempting to disable "
                    "mirroring energy conservation has no effect."
                )
            elif mirr_flag <= 3:
                mirr_flag += 3
        self._mirroring.value = mirr_flag

    @property
    def resolution(self) -> tuple[int, int]:
        """Get detector resolution as (num_radial_pixels, num_angular_pixels)."""
        return self.num_radial_pixels.value, self.num_angular_pixels.value

    @property
    def shape(self) -> tuple[int, int]:
        """Get detector shape as (num_radial_pixels, num_angular_pixels)."""
        return self.resolution

    # fmt: off
    @overload
    def extract_polar_data(
        self,
        data_type: Literal["power", "power / solid angle", "lumens", "lumens / solid angle", "CIE 1931 tristimulus xyz"], # noqa: E501
        from_file: str | Path | None = ...,
    ) -> DoubleArrayQuantityTy: ...
    @overload # noqa: E301
    def extract_polar_data(
        self,
        data_type: Literal["CIE 1931 xy", "CIE 1976 u'v'"],
        from_file: str | Path | None = ...,
    ) -> DoubleArrayTy: ...
    # fmt: on

    def extract_polar_data(
        self,
        data_type="power",
        from_file: str | Path | None = None,
    ):
        """Return the polar data, of the given type, from the detector.

        Parameters
        ----------
        data_type : {"power", "power / solid angle", "lumens", "lumens / solid angle", "CIE 1931 xy",
        "CIE 1976 u'v'", "CIE 1931 tristimulus xyz"}
            The type of polar data to extract.

        from_file : str or Path, optional
            A file containing detector data to temporarily load before extracting the polar data. This allows
            for the extraction of polar data from a file on disk without permanently altering the state of the
            detector object.

            Default: None, such that the currently loaded detector data is used for extraction.

        Returns
        -------
        out : :class:`numpy.ndarray` | :class:`pint.Quantity`[:class:`numpy.ndarray`]
            A numpy array containing the requested polar data from the detector.
        """

        def func():
            units = None
            match data_type.casefold().replace(" ", ""):
                case "power":
                    ddt = get_zosapi_symbol("Editors.NCE.PolarDetectorDataType.Power")
                    units = self.opsys.system_data.units.source_units
                case "power/solidangle":
                    ddt = get_zosapi_symbol("Editors.NCE.PolarDetectorDataType.PowerSolidAngle")
                    units = self.opsys.system_data.units.source_units / Unit("steradian")
                case "lumens":
                    ddt = get_zosapi_symbol("Editors.NCE.PolarDetectorDataType.Lumens")
                    units = self.opsys.system_data.units.source_units * Unit("lumens") / Unit("W")
                case "lumens/solidangle":
                    ddt = get_zosapi_symbol("Editors.NCE.PolarDetectorDataType.LumensSolidAngle")
                    units = self.opsys.system_data.units.source_units * Unit("lumens") / Unit("W") / Unit("steradian")
                case "cie1931xy":
                    ddt = (
                        get_zosapi_symbol("Editors.NCE.PolarDetectorDataType.Cx"),
                        get_zosapi_symbol("Editors.NCE.PolarDetectorDataType.Cy"),
                    )
                case "cie1976u'v'":
                    ddt = (
                        get_zosapi_symbol("Editors.NCE.PolarDetectorDataType.u_T"),
                        get_zosapi_symbol("Editors.NCE.PolarDetectorDataType.u_V"),
                    )
                case "cie1931tristimulusxyz":
                    ddt = (
                        get_zosapi_symbol("Editors.NCE.PolarDetectorDataType.TriX"),
                        get_zosapi_symbol("Editors.NCE.PolarDetectorDataType.TriY"),
                        get_zosapi_symbol("Editors.NCE.PolarDetectorDataType.TriZ"),
                    )
                    units = self.opsys.system_data.units.analysis_units * Unit("lumens") / Unit("W")
                case _:
                    raise ValueError(f"Invalid data_type: '{data_type}'. Must be one of {_Ty_PolarDataType.__args__}.")

            if not isinstance(ddt, tuple):
                ddt = (ddt,)

            data_arrays = []
            for dt in ddt:
                raw_data = self.owner.NCE.GetAllPolarDetectorDataSafe(self.number, dt)
                if raw_data is None:
                    raise RuntimeError(
                        f"Failed to extract polar data of type {data_type} from detector {self.description}"
                    )
                data = np.array(raw_data, dtype=np.float64).reshape(self.shape[::-1])
                data_arrays.append(data)

            data = np.stack(data_arrays) if len(data_arrays) > 1 else data_arrays[0]
            if units is None:
                return data
            return to_quantity(data, units)

        if from_file is not None:
            with self.temp_load_data(from_file):
                return func()
        else:
            return func()

    @auto_process_figure()
    def plot_polar_data(
        self,
        fig: Optional["Figure"] = None,
        header: str | bool = True,
        title: str | bool = True,
        data_type: _Ty_PolarDataType = "power",
        from_file: str | Path | None = None,
        log: bool = False,
        cmap: Optional[Union[str, "Colormap"]] = None,
        show: bool = True,
    ) -> tuple["Figure", Sequence["Axes"]]:
        """Plot polar detector data as an image on a polar projection.

        Parameters
        ----------
        fig : :class:`matplotlib.Figure` | None
            A pre-existing figure to plot the results onto.

        header : str | bool
            A custom Figure super-title, or flag indicating whether to use default header.

        title : str | bool
            A custom Axes title string, or flag indicating whether to use default title.

        data_type : str
            The type of polar detector data to plot.

        from_file : str | Path | None
            Optional detector data file to temporarily load before plotting.

        log : bool
            Whether to apply logarithmic color normalization.

        cmap : str | :class:`matplotlib.colors.Colormap` | None
            Colormap for the image.

        show : bool
            Whether to display the resulting figure.

        Returns
        -------
        fig : :class:`matplotlib.Figure`
            The figure object.

        ax : Sequence[:class:`matplotlib.axes.Axes`]
            The corresponding polar axes object(s).
        """
        from matplotlib.axes import Axes
        from matplotlib.colors import LogNorm
        import matplotlib.pyplot as plt

        Z = self.extract_polar_data(data_type, from_file=from_file)
        ncols = Z.shape[0] if Z.ndim == 3 else 1  # pyright: ignore[reportAttributeAccessIssue]

        if fig is None:
            autoscale_fig = True
            fig, axes = plt.subplots(
                1,
                ncols,
                subplot_kw={"projection": "polar"},
                squeeze=False,
                constrained_layout=True,
            )
            axes = list(axes[0])
        else:
            autoscale_fig = False
            fig.clear()
            axes = [fig.add_subplot(1, ncols, i + 1, projection="polar") for i in range(ncols)]

        match data_type.casefold().replace(" ", ""):
            case "cie1931xy":
                data_types = ["CIE 1931 chromaticity x", "CIE 1931 chromaticity y"]
            case "cie1976u'v'":
                data_types = ["CIE 1976 chromaticity u'", "CIE 1976 chromaticity v'"]
            case "cie1931tristimulusxyz":
                data_types = ["CIE 1931 tristimulus X", "CIE 1931 tristimulus Y", "CIE 1931 tristimulus Z"]
            case _:
                data_types = [data_type]

        assert len(data_types) == ncols

        max_angle = float(self.max_angle.value.m)
        theta_edges = np.linspace(0.0, 2.0 * np.pi, self.num_angular_pixels.value + 1)
        r_edges = np.linspace(0.0, max_angle, self.num_radial_pixels.value + 1)

        for i, ax in enumerate(axes):
            assert isinstance(ax, Axes)
            axp = cast("PolarAxes", ax)
            Zi = Z[i] if Z.ndim == 3 else Z  # pyright: ignore[reportIndexIssue]
            Zi_mag = value_magnitude(Zi)

            mesh_kwargs: dict[str, Any] = {"shading": "auto"}
            if cmap is not None:
                mesh_kwargs["cmap"] = cmap
            if log:
                positive = Zi_mag[Zi_mag > 0]
                if positive.size > 0:
                    mesh_kwargs["norm"] = LogNorm(vmin=float(np.min(positive)), vmax=float(np.max(positive)))
                else:
                    logger.warning("Log scaling requested for non-positive data; using linear color normalization.")

            pcm = axp.pcolormesh(theta_edges, r_edges, Zi_mag.T, **mesh_kwargs)
            cbar = fig.colorbar(pcm, ax=axp, pad=0.12)

            unit = getattr(Zi, "u", None)
            if unit is not None:
                cbar.set_label(f"{data_types[i]} [{unit:~P}]")
            else:
                cbar.set_label(data_types[i])

            axp.set_ylim(0, max_angle)
            axp.set_theta_zero_location("E")
            axp.set_theta_direction(1)
            axp.set_rlabel_position(22.5)
            axp.set_ylabel("Polar angle [deg]")

            ax_title = title
            if ax_title == True:
                max_str = (
                    f"{Zi.max():.5g~P}"
                    if isinstance(Zi, Quantity)
                    else f"{Zi.max():.5g}"  # pyright: ignore[reportAttributeAccessIssue]
                )
                ax_title = f"{data_types[i]} at Detector: {self.name}\nMax. {data_types[i]}: {max_str}"
            if ax_title:
                axp.set_title(ax_title)

        if autoscale_fig and ncols > 1:
            w, h = fig.get_size_inches()
            fig.set_size_inches(w * ncols, h)

        return fig, axes
