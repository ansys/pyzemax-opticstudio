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

"""Detector rectangle NSC object."""

import abc
from dataclasses import dataclass
import logging
import numbers
from pathlib import Path
from typing import TYPE_CHECKING, Literal, Optional, Sequence, Union, overload

import numpy as np

from ... import Quantity, Unit
from ..._typing import TypeVar
from ...enums import NscObjectType
from ...enums.detectors import (
    _TY_MIRRORING_MODE,
    _TY_POLARIZATION_MODE,
)
from ...enums.detectors import DetectorMirroringMode as MirrMode
from ...enums.detectors import DetectorPolarizationMode as PolMode
from ...parameter.base import _ParameterInfo
from ...parameter.coord import MaxTransverseAngleParameter, MinTransverseAngleParameter
from ...parameter.detectors import NumPixelsParameter
from ...parameter.sdia import HalfWidthParameter
from ...parameter.validation import _BoundsValidator
from ...utilities._type_aliases import (
    ConvertableToRealScalarQuantityTy,
    DoubleArrayQuantityTy,
    DoubleArrayTy,
    RealQuantityTy,
)
from ...utilities.misc import is_iterable
from ...utilities.plotting import (
    auto_plot_output_2D_data,
    auto_process_figure,
    get_fig_ax,
)
from ...utilities.strings import quoted
from ...utilities.units import lens_quantity, to_quantity, value_magnitude
from .base import DetectorObject, DetectorObjectData

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.colors import Colormap
    from matplotlib.figure import Figure

logger = logging.getLogger(__name__)


@dataclass(init=False, frozen=True)
class BaseDetectorRectangleObjectData(DetectorObjectData):
    """Data associated with a non-sequential flat detector rectangle."""

    x_half_width: RealQuantityTy = Quantity(0.0, "mm")
    """Half-width of the detector rectangle along the X-axis."""
    y_half_width: RealQuantityTy = Quantity(0.0, "mm")
    """Half-width of the detector rectangle along the Y-axis."""
    num_x_pixels: int = 0
    """Number of pixels along the X-axis of the detector rectangle."""
    num_y_pixels: int = 0
    """Number of pixels along the Y-axis of the detector rectangle."""
    min_x_angle: RealQuantityTy = Quantity(0.0, "degrees")
    """Minimum transverse angle along the X-axis of the detector rectangle."""
    max_x_angle: RealQuantityTy = Quantity(0.0, "degrees")
    """Maximum transverse angle along the X-axis of the detector rectangle."""
    min_y_angle: RealQuantityTy = Quantity(0.0, "degrees")
    """Minimum transverse angle along the Y-axis of the detector rectangle."""
    max_y_angle: RealQuantityTy = Quantity(0.0, "degrees")
    """Maximum transverse angle along the Y-axis of the detector rectangle."""
    polarization: PolMode = PolMode.IGNORE
    """Polarization mode of the detector rectangle."""
    mirroring: MirrMode = MirrMode.OFF
    """Mirroring mode of the detector rectangle."""
    mirroring_conserve_energy: bool = True
    """Whether mirroring conserves energy."""
    front_only: bool = False
    """Whether the detector only captures light from the front side."""

    _name_formatter = {
        **DetectorObjectData._name_formatter,
        "num_x_pixels": "Number of X Pixels",
        "num_y_pixels": "Number of Y Pixels",
    }

    _value_formatter = {
        **DetectorObjectData._value_formatter,
        "polarization": lambda v: quoted(v.name.lower()),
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
        x_half_width: ConvertableToRealScalarQuantityTy = 1.0,
        y_half_width: ConvertableToRealScalarQuantityTy = 1.0,
        num_x_pixels: int = 1,
        num_y_pixels: int = 1,
        min_x_angle: ConvertableToRealScalarQuantityTy = -90.0,
        max_x_angle: ConvertableToRealScalarQuantityTy = 90.0,
        min_y_angle: ConvertableToRealScalarQuantityTy = -90.0,
        max_y_angle: ConvertableToRealScalarQuantityTy = 90.0,
        polarization: PolMode | _TY_POLARIZATION_MODE = PolMode.IGNORE,
        mirroring: MirrMode | _TY_MIRRORING_MODE = MirrMode.OFF,
        mirroring_conserve_energy: bool = True,
        front_only: bool = False,
    ):
        """Initialize the detector rectangle data.

        Parameters
        ----------
        x : :class:`pint.Quantity` | float | int | str
            Local x coordinate of the object vertex.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        y : :class:`pint.Quantity` | float | int | str
            Local y coordinate of the object vertex.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        z : :class:`pint.Quantity` | float | int | str
            Local z coordinate of the object vertex.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        tx : :class:`pint.Quantity` | float | int | str
            Tilt angle about the local x axis.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0.0.

        ty : :class:`pint.Quantity` | float | int | str
            Tilt angle about the local y axis.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0.0.

        tz : :class:`pint.Quantity` | float | int | str
            Tilt angle about the local z axis.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0.0.

        material : str
            Material name applied to the object.

            Default: "", meaning no material is applied.

        x_half_width : :class:`pint.Quantity` | float | int | str
            Half width of the detector in the local x direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 1.0.

        y_half_width : :class:`pint.Quantity` | float | int | str
            Half width of the detector in the local y direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 1.0.

        num_x_pixels : int
            Number of pixels in the local x direction.

            Default: 1.

        num_y_pixels : int
            Number of pixels in the local y direction.

            Default: 1.

        min_x_angle : :class:`pint.Quantity` | float | int | str
            Minimum acceptance angle in the local x direction.

            If a value is specified without units, it is assumed to be in degrees.

            Default: -90.0.

        max_x_angle : :class:`pint.Quantity` | float | int | str
            Maximum acceptance angle in the local x direction.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 90.0.

        min_y_angle : :class:`pint.Quantity` | float | int | str
            Minimum acceptance angle in the local y direction.

            If a value is specified without units, it is assumed to be in degrees.

            Default: -90.0.

        max_y_angle : :class:`pint.Quantity` | float | int | str
            Maximum acceptance angle in the local y direction.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 90.0.

        polarization : str | :class:`.DetectorPolarizationMode`
            Polarization mode of the detector.

            Default: :attr:`.DetectorPolarizationMode.IGNORE`.

        mirroring : str | :class:`.DetectorMirroringMode`
            Mirroring mode of the detector.

            Default: :attr:`.DetectorMirroringMode.OFF`.

        mirroring_conserve_energy : bool
            Whether to conserve energy when mirroring is applied.

            Default: True.

        front_only : bool
            Whether the detector only detects light from the front side.

            Default: False.
        """
        super().__init__(material=material, x=x, y=y, z=z, tx=tx, ty=ty, tz=tz)

        if not isinstance(num_x_pixels, numbers.Integral) or num_x_pixels <= 0:
            raise ValueError("num_x_pixels must be a positive integer")
        if not isinstance(num_y_pixels, numbers.Integral) or num_y_pixels <= 0:
            raise ValueError("num_y_pixels must be a positive integer")

        object.__setattr__(self, "x_half_width", lens_quantity(x_half_width))
        object.__setattr__(self, "y_half_width", lens_quantity(y_half_width))
        object.__setattr__(self, "num_x_pixels", num_x_pixels)
        object.__setattr__(self, "num_y_pixels", num_y_pixels)
        object.__setattr__(self, "min_x_angle", to_quantity(min_x_angle, "degrees"))
        object.__setattr__(self, "max_x_angle", to_quantity(max_x_angle, "degrees"))
        object.__setattr__(self, "min_y_angle", to_quantity(min_y_angle, "degrees"))
        object.__setattr__(self, "max_y_angle", to_quantity(max_y_angle, "degrees"))
        object.__setattr__(
            self,
            "polarization",
            PolMode.from_string(polarization) if isinstance(polarization, str) else polarization,
        )
        object.__setattr__(
            self,
            "mirroring",
            MirrMode.from_string(mirroring) if isinstance(mirroring, str) else mirroring,
        )
        object.__setattr__(self, "mirroring_conserve_energy", mirroring_conserve_energy)
        object.__setattr__(self, "front_only", front_only)


T_DetRectObjData = TypeVar(
    "T_DetRectObjData", bound=BaseDetectorRectangleObjectData, covariant=True, default=BaseDetectorRectangleObjectData
)


class BaseDetectorRectangleObject(DetectorObject[T_DetRectObjData], abc.ABC):
    """Base non-sequential detector rectangle object."""

    data_class_type = BaseDetectorRectangleObjectData

    _param_metadata = {
        **DetectorObject._param_metadata,
        "x_half_width": _ParameterInfo(HalfWidthParameter, "TheData.XHalfWidthCell", axis="x"),
        "y_half_width": _ParameterInfo(HalfWidthParameter, "TheData.YHalfWidthCell", axis="y"),
        "num_x_pixels": _ParameterInfo(NumPixelsParameter, "TheData.NumberXPixelsCell", axis="x"),
        "num_y_pixels": _ParameterInfo(NumPixelsParameter, "TheData.NumberYPixelsCell", axis="y"),
        "min_x_angle": _ParameterInfo(
            MinTransverseAngleParameter,
            "TheData.XAngleMinCell",
            axis="x",
            validator=_BoundsValidator(vmin=-90, vmax=90 - 1e-13),
        ),
        "max_x_angle": _ParameterInfo(
            MaxTransverseAngleParameter,
            "TheData.XAngleMaxCell",
            axis="x",
            validator=_BoundsValidator(vmin=-90 + 1e-13, vmax=90),
        ),
        "min_y_angle": _ParameterInfo(
            MinTransverseAngleParameter,
            "TheData.YAngleMinCell",
            axis="y",
            validator=_BoundsValidator(vmin=-90, vmax=90 - 1e-13),
        ),
        "max_y_angle": _ParameterInfo(
            MaxTransverseAngleParameter,
            "TheData.YAngleMaxCell",
            axis="y",
            validator=_BoundsValidator(vmin=-90 + 1e-13, vmax=90),
        ),
    }

    @property
    def front_only(self) -> bool:
        """Whether the detector only detects rays from the front side."""
        return int(self.TheData.FrontOnly) == 1

    @front_only.setter
    def front_only(self, value: bool):
        self.TheData.FrontOnly = 1 if value else 0

    @property
    def min_x_angle(self) -> MinTransverseAngleParameter:
        """Minimum detection angle in the x direction.

        .. note::

            This only applies when detecting radiant intensity or radiance in angle space.
        """
        return self._min_x_angle

    @min_x_angle.setter
    def min_x_angle(self, value: ConvertableToRealScalarQuantityTy):
        self._min_x_angle.value = value

    @property
    def max_x_angle(self) -> MaxTransverseAngleParameter:
        """Maximum detection angle in the x direction.

        .. note::

            This only applies when detecting radiant intensity or radiance in angle space.
        """
        return self._max_x_angle

    @max_x_angle.setter
    def max_x_angle(self, value: ConvertableToRealScalarQuantityTy):
        self._max_x_angle.value = value

    @property
    def min_y_angle(self) -> MinTransverseAngleParameter:
        """Minimum detection angle in the y direction.

        .. note::

            This only applies when detecting radiant intensity or radiance in angle space.
        """
        return self._min_y_angle

    @min_y_angle.setter
    def min_y_angle(self, value: ConvertableToRealScalarQuantityTy):
        self._min_y_angle.value = value

    @property
    def max_y_angle(self) -> MaxTransverseAngleParameter:
        """Maximum detection angle in the y direction.

        .. note::

            This only applies when detecting radiant intensity or radiance in angle space.
        """
        return self._max_y_angle

    @max_y_angle.setter
    def max_y_angle(self, value: ConvertableToRealScalarQuantityTy):
        self._max_y_angle.value = value

    @property
    def num_x_pixels(self) -> NumPixelsParameter:
        """Number of pixels in the x direction."""
        return self._num_x_pixels

    @num_x_pixels.setter
    def num_x_pixels(self, value: int):
        self._num_x_pixels.value = value

    @property
    def num_y_pixels(self) -> NumPixelsParameter:
        """Number of pixels in the y direction."""
        return self._num_y_pixels

    @num_y_pixels.setter
    def num_y_pixels(self, value: int):
        self._num_y_pixels.value = value

    @property
    def mirroring(self) -> MirrMode:
        """Get or set detector mirroring mode."""
        flag = int(self.TheData.Mirroring)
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
        self.TheData.Mirroring = int(value.value)

    @property
    def mirroring_conserve_energy(self) -> bool:
        """Get or set detector mirroring conserve energy flag."""
        return int(self.TheData.Mirroring) <= 3

    @mirroring_conserve_energy.setter
    def mirroring_conserve_energy(self, value: bool):
        mirr_flag = int(self.TheData.Mirroring)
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
        self.TheData.Mirroring = mirr_flag

    @property
    def polarization(self) -> PolMode:
        """Get or set detector polarization mode.

        Returns an enum indicating how polarization is handled. Setting accepts
        either a DetectorPolarizationMode enum or a case-insensitive string with one of:
        - "ignore" (ignore polarization)
        - "x_with_phase", "y_with_phase", "z_with_phase"
        - "xy_no_phase", "xz_no_phase", "yz_no_phase"
        - "x_no_phase", "y_no_phase", "z_no_phase"
        """
        flag = int(self.TheData.Polarization)
        if flag < 0 or flag > 9:
            flag = 0
        return PolMode(flag)

    @polarization.setter
    def polarization(self, value: PolMode | _TY_POLARIZATION_MODE):
        if isinstance(value, str):
            value = PolMode.from_string(value)
        if not isinstance(value, PolMode):
            raise TypeError("polarization must be a DetectorPolarizationMode or string alias")
        self.TheData.Polarization = int(value.value)

    @property
    def nx(self) -> int:
        """Get the number of pixels in the x direction.

        .. note::

            This is an alias for :attr:`num_x_pixels.value`.
        """
        return self.num_x_pixels.value

    @property
    def ny(self) -> int:
        """Get the number of pixels in the y direction.

        .. note::

            This is an alias for :attr:`num_y_pixels.value`.
        """
        return self.num_y_pixels.value

    @property
    def dx(self) -> RealQuantityTy:
        """Get the pixel size in the x direction."""
        return (2 * self.x_half_width.value) / self.nx

    @property
    def dy(self) -> RealQuantityTy:
        """Get the pixel size in the y direction."""
        return (2 * self.y_half_width.value) / self.ny

    @property
    def shape(self) -> tuple[int, int]:
        """Get the detector resolution as (num_x_pixels, num_y_pixels)."""
        return self.nx, self.ny

    @property
    def x_half_width(self) -> HalfWidthParameter:
        """Half width in the x direction."""
        return self._x_half_width

    @x_half_width.setter
    def x_half_width(self, value: ConvertableToRealScalarQuantityTy):
        self._x_half_width.value = value

    @property
    def y_half_width(self) -> HalfWidthParameter:
        """Half width in the y direction."""
        return self._y_half_width

    @y_half_width.setter
    def y_half_width(self, value: ConvertableToRealScalarQuantityTy):
        self._y_half_width.value = value


@dataclass(init=False, frozen=True)
class DetectorRectangleObjectData(BaseDetectorRectangleObjectData):
    """Data associated with a non-sequential detector rectangle object."""

    _obj_type = NscObjectType.DetectorRectangle


class DetectorRectangleObject(BaseDetectorRectangleObject[DetectorRectangleObjectData]):
    """Base non-sequential detector rectangle object."""

    data_class_type = DetectorRectangleObjectData

    _api_data_name = "IObjectDetectorRectangle"


@dataclass(init=False, frozen=True)
class DetectorColorObjectData(BaseDetectorRectangleObjectData):
    """Data associated with a non-sequential detector color object."""

    _obj_type = NscObjectType.DetectorColor


_Ty_ColorDataType = Literal[
    "power",
    "power / area",
    "power lumens",
    "power / area lumens",
    "CIE 1931 xy",
    "CIE 1976 u'v'",
    "CIE 1931 tristimulus xyz",
]


class DetectorColorObject(BaseDetectorRectangleObject[DetectorColorObjectData]):
    """Base non-sequential detector color object."""

    data_class_type = DetectorColorObjectData

    _api_data_name = "IObjectDetectorColor"

    @property
    def num_incident_rays(self) -> int:
        """Return the total number of rays striking the detector."""
        flag, num_rays = self.owner.NCE.GetColorDetectorData(
            self.number, -3, False, 1, 0, self.opsys.primary_wavelength.wavelength.value.m
        )
        if not flag:
            raise RuntimeError("Failed to get number of rays incident on detector.")
        return int(num_rays)

    # fmt: off
    @overload
    def extract_color_data(
        self,
        data_type: Literal["power", "power / area", "power lumens", "power / area lumens", "CIE 1931 tristimulus xyz"],
        angle_space: bool = ...,
        from_file: str | Path | None = ...,
    ) -> DoubleArrayQuantityTy: ...
    @overload # noqa: E301
    def extract_color_data(
        self,
        data_type: Literal["CIE 1931 xy", "CIE 1976 u'v'"],
        angle_space: bool = ...,
        from_file: str | Path | None = ...,
    ) -> DoubleArrayTy: ...
    # fmt: on

    def extract_color_data(
        self,
        data_type="power",
        angle_space: bool = False,
        from_file: str | Path | None = None,
    ):
        """Return the color data, of the given type, from the detector.

        Parameters
        ----------
        data_type : {"power", "power / area", "power lumens", "power / area lumens",
        "CIE 1931 xy", "CIE 1976 u'v'", "CIE 1931 tristimulus xyz"}
            The type of color data to extract.

        angle_space : bool
            Whether to extract the data in angle space instead of position space.

            Default: False

        from_file : str | pathlib.Path | None
            A file containing detector data to temporarily load before extracting the color data. This allows
            for the extraction of color data from a file on disk without permanently altering the state of the
            detector object.

            Default: None, such that the currently loaded detector data is used for extraction.

        Returns
        -------
        out : :class:`numpy.ndarray` | :class:`pint.Quantity`[:class:`numpy.ndarray`]
            A numpy array containing the requested color data from the detector.
        """

        def func():
            units = None
            match data_type.casefold().replace(" ", ""):
                case "power":
                    data_id = 1
                    units = self.opsys.system_data.units.source_units
                case "power/area":
                    data_id = 2
                    if angle_space:
                        units = Unit("W/sr")
                    else:
                        units = self.opsys.system_data.units.analysis_units
                case "powerlumens":
                    data_id = 3
                    units = self.opsys.system_data.units.source_units * Unit("lumens") / Unit("W")
                case "power/arealumens":
                    data_id = 4
                    if angle_space:
                        units = Unit("lumens/sr")
                    else:
                        units = self.opsys.system_data.units.analysis_units * Unit("lumens") / Unit("W")
                case "cie1931xy":
                    data_id = (5, 6)  # returns two arrays, x and y
                case "cie1976u'v'":
                    data_id = (7, 8)  # returns two arrays, u' and v'
                case "cie1931tristimulusxyz":
                    data_id = (9, 10, 11)  # returns three arrays, x, y, and z
                    if angle_space:
                        units = Unit("lm/sr")
                    else:
                        units = self.opsys.system_data.units.analysis_units * Unit("lumens") / Unit("W")
                case _:
                    raise ValueError(f"Invalid data_type: '{data_type}'. Must be one of {_Ty_ColorDataType.__args__}")

            if not isinstance(data_id, tuple):
                data_id = (data_id,)

            data_arrays: list[DoubleArrayTy] = []
            for id_ in data_id:
                raw_data = self.owner.NCE.GetAllColorDetectorDataSafe(self.number, angle_space, id_)
                if raw_data is None:
                    raise RuntimeError(f"Failed to get data of type '{data_type}' from detector: {self.description}.")
                data = np.array(raw_data, dtype=np.float64).reshape(
                    self.shape[::-1]
                )  # reshape to (num_y_pixels, num_x_pixels)
                data_arrays.append(data)

            data = np.stack(data_arrays) if len(data_arrays) > 1 else data_arrays[0]

            if units is None:
                return data
            return to_quantity(data, units)  # type: ignore

        if from_file is not None:
            with self.temp_load_data(from_file):
                return func()
        else:
            return func()

    @auto_process_figure()
    def plot_color_data(
        self,
        fig: Optional["Figure"] = None,
        header: str | bool = True,
        title: str | bool = True,
        data_type: _Ty_ColorDataType = "power",
        angle_space: bool = False,
        from_file: str | Path | None = None,
        log: bool = False,
        cmap: Optional[Union[str, "Colormap"]] = None,
        show: bool = True,
    ) -> tuple["Figure", Sequence["Axes"]]:
        """Plot the color data from the detector.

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

        data_type : str
            The type of color data to plot. Must be one of "power", "power / area", "power lumens",
            "power / area lumens", "CIE 1931 xy", "CIE 1976 u'v'", or "CIE 1931 tristimulus xyz".

            Default: "power"

        from_file : str | pathlib.Path | None
            A file containing detector data to temporarily load before extracting and plotting the color
            data. This allows for the plotting of color data from a file on disk without permanently altering
            the state of the detector object.

            Default: None, such that the currently loaded detector data is used for plotting.

        log : bool
            Whether to apply a logarithmic normalization to the data values before plotting.

            Default: False

        cmap : str | :class:`matplotlib.colors.Colormap` | None
            Name of a colormap, or a colormap object itself.

            Default: None, such that the default in ``matplotlib.rcParams["image.cmap"]`` is used.

        show : bool
            Whether to display the resulting figure. This argument is effectively ignored when
            in an IPython environment such as a Jupyter Notebook, as plots will automatically
            be shown anyway after the execution of a cell.

            Default: True

        Returns
        -------
        fig : :class:`matplotlib.Figure`
            The figure object.

        ax : Sequence[:class:`matplotlib.axes.Axes`]
            The corresponding axes object(s).
        """
        from matplotlib.axes import Axes

        det_obj_data = self.getdata()

        x_hw = value_magnitude(getattr(det_obj_data, "x_half_width", 1.0))
        y_hw = value_magnitude(getattr(det_obj_data, "y_half_width", 1.0))
        spatial_unit = getattr(getattr(det_obj_data, "x_half_width", None), "units", None)

        nx, ny = self.resolution
        X, Y = np.mgrid[-x_hw : x_hw : nx * 1j, -y_hw : y_hw : ny * 1j]
        extent = [-x_hw, x_hw, -y_hw, y_hw]

        Z = self.extract_color_data(data_type, angle_space=angle_space, from_file=from_file)

        ncols = Z.shape[0] if Z.ndim == 3 else 1  # pyright: ignore[reportAttributeAccessIssue]
        autoscale_fig = fig is None
        fig, axes = get_fig_ax(fig, ncols=ncols, nrows=1)
        if not is_iterable(axes):
            axes = [axes]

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

        for i, ax in enumerate(axes):  # pyright: ignore[reportArgumentType]
            assert isinstance(ax, Axes)

            Zi = Z[i] if Z.ndim == 3 else Z  # pyright: ignore[reportIndexIssue]
            ax, _ = auto_plot_output_2D_data(
                {
                    "z": Zi,
                    "extent": extent,
                    "mesh": (X, Y),
                    "zlabel": f"{data_types[i]} [{Z.u:~P}]" if hasattr(Z, "u") else f"{data_types[i]}",  # type: ignore
                },
                ax,
                plot_type="image",
                log=log,
                cmap=cmap,
            )

            if spatial_unit is not None:
                ax.set_xlabel(f"X [{spatial_unit:~P}]")
                ax.set_ylabel(f"Y [{spatial_unit:~P}]")
            else:
                ax.set_xlabel("X")
                ax.set_ylabel("Y")

            ax_title = title
            if ax_title == True:
                max_str = (
                    f"{Zi.max():.5g~P}"
                    if isinstance(Zi, Quantity)
                    else f"{Zi.max():.5g}"  # pyright: ignore[reportAttributeAccessIssue]
                )
                ax_title = f"{data_types[i]} data at Detector: {self.name}" f"\nMax. {data_types[i]}: {max_str}"
            if ax_title:
                ax.set_title(ax_title)

        if autoscale_fig and ncols > 1:
            w, h = fig.get_size_inches()
            fig.set_size_inches(w * ncols, h)  # adjust width to accommodate multiple subplots

        return fig, axes  # pyright: ignore[reportReturnType]
