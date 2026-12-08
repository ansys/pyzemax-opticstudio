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

"""Base NSC detector object type and associated logic."""

import abc
from contextlib import contextmanager
from dataclasses import dataclass
import logging
from pathlib import Path
import tempfile
from typing import TYPE_CHECKING, Literal, Optional, Union, overload

import numpy as np

from ... import Unit
from ..._typing import TypeVar
from ...enums import NscObjectType
from ...env import tighten_log_level
from ...utilities._type_aliases import ComplexArrayTy, DoubleArrayQuantityTy, DoubleArrayTy, DoubleQuantityTy
from ...utilities.misc import has_path
from ...utilities.net import get_zosapi_symbol
from ...utilities.plotting import (
    auto_plot_output_2D_data,
    auto_process_figure,
    get_fig_ax,
)
from ...utilities.units import to_quantity, value_magnitude
from ..nscobj import NscObject, NscObjectData

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.colors import Colormap
    from matplotlib.figure import Figure

    from ..faces import NscObjectFace

logger = logging.getLogger(__name__)

_Ty_FluxDataType = Literal["flux", "flux / area", "flux / solid angle", "absorbed flux", "absorbed flux / area"]


@dataclass(init=False, frozen=True)
class DetectorObjectData(NscObjectData, abc.ABC):
    """Data common to non-sequential detector objects."""


T_DetectorObjData = TypeVar("T_DetectorObjData", bound=DetectorObjectData, covariant=True, default=DetectorObjectData)


class DetectorObject(NscObject[T_DetectorObjData], abc.ABC):
    """Base class for non-sequential detector objects."""

    data_class_type = DetectorObjectData

    @property
    def is_detector(self) -> Literal[True]:
        """Return true as this NSC object is of detector type."""
        return True

    @property
    def is_source(self) -> Literal[False]:
        """Return false as this NSC object is not of source type."""
        return False

    @property
    def face(self) -> "NscObjectFace":
        """The face of the detector."""
        return self.faces[0]

    @property
    def num_incident_rays(self) -> int:
        """Return the total number of rays striking the detector."""
        flag, num_rays = self.owner.NCE.GetDetectorData(self.number, -3, 0)
        if not flag:
            raise RuntimeError("Failed to get number of rays incident on detector.")
        return int(num_rays)

    @property
    def num_pixels(self) -> int:
        """Return the total number of pixels in the detector."""
        x_res, y_res = self.resolution
        return x_res * y_res

    @property
    def resolution(self) -> tuple[int, int]:
        """Return the resolution of the detector as a tuple of (x, y) pixels."""
        flag, x_res, y_res = self.owner.NCE.GetDetectorDimensions(self.number)
        if not flag:
            raise RuntimeError("Failed to get detector dimensions.")
        return int(x_res), int(y_res)

    @property
    def total_coherent_amplitude(self) -> DoubleQuantityTy:
        """Return the total coherent amplitude across the detector."""
        ddt = get_zosapi_symbol("Editors.NCE.DetectorDataType.Amplitude")
        flag, total_amp = self.owner.NCE.GetCoherentData(self.number, 0, ddt)
        if not flag:
            raise RuntimeError(f"Failed to get total coherent amplitude from detector: {self.description}.")
        return to_quantity(total_amp, self.opsys.system_data.units.source_units**0.5)

    @property
    def total_coherent_power(self) -> DoubleQuantityTy:
        """Return the total coherent power across the detector."""
        ddt = get_zosapi_symbol("Editors.NCE.DetectorDataType.Power")
        flag, total_pow = self.owner.NCE.GetCoherentData(self.number, 0, ddt)
        if not flag:
            raise RuntimeError(f"Failed to get total coherent power from detector: {self.description}.")
        return to_quantity(total_pow, self.opsys.system_data.units.source_units)

    # fmt: off
    @overload
    def extract_coherent_data(self, data_type: Literal["complex"], from_file: str | Path | None = None) -> ComplexArrayTy: ... # noqa: E501
    @overload
    def extract_coherent_data(self, data_type: Literal["real", "imaginary"], from_file: str | Path | None = None) -> DoubleArrayTy: ... # noqa: E501
    @overload
    def extract_coherent_data(self, data_type: Literal["amplitude", "power", "phase"], from_file: str | Path | None = None) -> DoubleArrayQuantityTy: ... # noqa: E501
    # fmt: on

    def extract_coherent_data(self, data_type, from_file: str | Path | None = None):
        """Return the coherent data from the detector as a quantity-wrapped 2D numpy array.

        Parameters
        ----------
        data_type : {"complex", "real", "imaginary", "amplitude", "power", "phase"}
            The type of coherent data to return. Must be one of "complex", "real", "imaginary", "amplitude",
            "power", or "phase".

        from_file : str | pathlib.Path | None
            A file containing detector data to temporarily load before extracting the coherent data. This allows
            for the extraction of coherent data from a file on disk without permanently altering the state of the
            detector object.

            Default: None, such that the currently loaded detector data is used for extraction.

        Returns
        -------
        out : :class:`numpy.ndarray` | pint.Quantity
            A 2D numpy array containing the requested coherent data from the detector. If ``data_type`` is one of
            "amplitude", "power", or "phase", the array is wrapped as a :class:`pint.Quantity`.
        """

        def func():
            if data_type == "complex":
                real = self.extract_coherent_data("real")
                imag = self.extract_coherent_data("imaginary")
                return real + 1j * imag
            if data_type == "phase":
                return to_quantity(np.angle(self.extract_coherent_data("complex"), deg=True), "deg")

            ddt = get_zosapi_symbol(f"Editors.NCE.DetectorDataType.{data_type.capitalize()}")
            raw_data = self.owner.NCE.GetAllCoherentDataSafe(self.number, ddt)
            if raw_data is None:
                raise RuntimeError(
                    f"Failed to get coherent data of type '{data_type}' from detector: {self.description}."
                )
            data = np.array(raw_data, dtype=np.float64)

            if data_type == "power":
                return to_quantity(data, self.opsys.system_data.units.source_units)
            if data_type == "amplitude":
                return to_quantity(data, self.opsys.system_data.units.source_units**0.5)
            return data

        if from_file is not None:
            with self.temp_load_data(from_file):
                return func()
        else:
            return func()

    def extract_flux_data(
        self, data_type: _Ty_FluxDataType = "flux", from_file: str | Path | None = None
    ) -> DoubleArrayQuantityTy:
        """Return the flux data from the detector as a quantity-wrapped 2D numpy array.

        Parameters
        ----------
        data_type : {"flux", "flux / area", "flux / solid angle", "absorbed flux", "absorbed flux / area"}
            The type of flux data to return. Must be one of "flux", "flux / area", "flux / solid angle",
            "absorbed flux", or "absorbed flux / area".

            Default: "flux"

        from_file : str | pathlib.Path | None
            A file containing detector data to temporarily load before extracting the flux data. This allows
            for the extraction of flux data from a file on disk without permanently altering the state of the
            detector object.

            Default: None, such that the currently loaded detector data is used for extraction.

        Returns
        -------
        out : pint.Quantity
            A 2D numpy array, wrapped as a :class:`pint.Quantity`, containing the flux data from the detector.
        """

        def func():
            match data_type.casefold().replace(" ", ""):
                case "flux":
                    data_id = 0
                    units = self.opsys.system_data.units.source_units
                case "flux/area":
                    data_id = 1
                    units = self.opsys.system_data.units.source_units / self.opsys.lens_units**2
                case "flux/solidangle":
                    data_id = 2
                    units = self.opsys.system_data.units.source_units / Unit("steradian")
                case "absorbedflux":
                    data_id = 4
                    units = self.opsys.system_data.units.source_units
                case "absorbedflux/area":
                    data_id = 5
                    units = self.opsys.system_data.units.source_units / self.opsys.lens_units**2
                case _:
                    raise ValueError(
                        f"Invalid data_type: '{data_type}'. Must be one of 'flux', 'flux / area', 'flux / solid angle'"
                        ", 'absorbed flux', or 'absorbed flux / area'."
                    )

            raw_data = self.owner.NCE.GetAllDetectorDataSafe(self.number, data_id)
            if raw_data is None:
                raise RuntimeError(f"Failed to get flux data of type '{data_type}' from detector: {self.description}.")

            data = np.array(raw_data, dtype=np.float64)
            return to_quantity(data, units)  # type: ignore

        if from_file is not None:
            with self.temp_load_data(from_file):
                return func()
        else:
            return func()

    @auto_process_figure()
    def plot_coherent_data(
        self,
        fig: Optional["Figure"] = None,
        header: str | bool = True,
        title: str | bool = True,
        data_type: Literal["real", "imaginary", "amplitude", "power", "phase"] = "power",
        from_file: str | Path | None = None,
        log: bool = False,
        cmap: Optional[Union[str, "Colormap"]] = None,
        show: bool = True,
    ) -> tuple["Figure", "Axes"]:
        """Plot the coherent data from the detector.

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

        data_type : {"real", "imaginary", "amplitude", "power", "phase"}
            The type of coherent data to plot. Must be one of "real", "imaginary", "amplitude", "power", or "phase".

            Default: "power"

        from_file : str | pathlib.Path | None
            A file containing detector data to temporarily load before extracting and plotting the coherent
            data. This allows for the plotting of coherent data from a file on disk without permanently altering
            the state of the detector.

            Default: None, such that the currently loaded detector data is used for plotting.

        log : bool
            Whether to apply a logarithmic normalization to the data values before plotting.

            Default: False

        cmap : str | :class:`matplotlib.colors.Colormap` | None
            Name of a colormap, or a colormap object itself.

            Default: None, such that the default in ``matplotlib.rcParams["image.cmap"]`` is used.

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
            The corresponding axes object.
        """
        from matplotlib.axes import Axes

        fig, ax = get_fig_ax(fig)
        assert isinstance(ax, Axes)

        det_obj_data = self.getdata()

        x_hw = value_magnitude(getattr(det_obj_data, "x_half_width", 1.0))
        y_hw = value_magnitude(getattr(det_obj_data, "y_half_width", 1.0))

        nx, ny = self.resolution
        X, Y = np.mgrid[-x_hw : x_hw : nx * 1j, -y_hw : y_hw : ny * 1j]
        extent = [-x_hw, x_hw, -y_hw, y_hw]

        Z = self.extract_coherent_data(data_type, from_file=from_file)
        z_units = getattr(Z, "units", None)
        ax, _ = auto_plot_output_2D_data(
            {
                "z": Z,
                "extent": extent,
                "mesh": (X, Y),
                "zlabel": f"{data_type.capitalize()} [{z_units:~P}]" if z_units else data_type.capitalize(),
            },
            ax,
            plot_type="image",
            log=log,
            cmap=cmap,
        )

        if spatial_unit := getattr(getattr(det_obj_data, "x_half_width", None), "units", None):
            ax.set_xlabel(f"X [{spatial_unit:~P}]")
            ax.set_ylabel(f"Y [{spatial_unit:~P}]")
        else:
            ax.set_xlabel("X")
            ax.set_ylabel("Y")

        if title == True:
            title = f"Coherent {data_type.capitalize()} data at Detector: {self.name}"
            if data_type in ("amplitude", "power"):
                title += f"\nTotal {data_type.capitalize()}: {getattr(self, f'total_coherent_{data_type}'):.5g~P}"
        if title:
            ax.set_title(title)

        return fig, ax

    @auto_process_figure()
    def plot_flux_data(
        self,
        fig: Optional["Figure"] = None,
        header: str | bool = True,
        title: str | bool = True,
        data_type: _Ty_FluxDataType = "flux",
        from_file: str | Path | None = None,
        log: bool = False,
        cmap: Optional[Union[str, "Colormap"]] = None,
        show: bool = True,
    ) -> tuple["Figure", "Axes"]:
        """Plot the flux data from the detector.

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

        data_type : {"flux", "flux / area", "flux / solid angle", "absorbed flux", "absorbed flux / area"}
            The type of flux data to plot. Must be one of "flux", "flux / area", "flux / solid angle",
            "absorbed flux", or "absorbed flux / area".

            Default: "flux"

        from_file : str | pathlib.Path | None
            A file containing detector data to temporarily load before extracting and plotting the flux
            data. This allows for the plotting of flux data from a file on disk without permanently altering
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
            in an IPython environment such as a Jupyter Notebook, as plots are automatically
            shown anyway after the execution of a cell.

            Default: True

        Returns
        -------
        fig : :class:`matplotlib.figure.Figure`
            The figure object.

        ax : :class:`matplotlib.axes.Axes`
            The corresponding axes object.
        """
        from matplotlib.axes import Axes

        fig, ax = get_fig_ax(fig)
        assert isinstance(ax, Axes)

        det_obj_data = self.getdata()

        nx, ny = self.resolution
        if data_type == "flux / solid angle":
            x_min = value_magnitude(getattr(det_obj_data, "min_x_angle", -90.0))
            x_max = value_magnitude(getattr(det_obj_data, "max_x_angle", 90.0))
            y_min = value_magnitude(getattr(det_obj_data, "min_y_angle", -90.0))
            y_max = value_magnitude(getattr(det_obj_data, "max_y_angle", 90.0))

            X, Y = np.mgrid[x_min : x_max : nx * 1j, y_min : y_max : ny * 1j]
            extent = [x_min, x_max, y_min, y_max]
        else:
            x_hw = value_magnitude(getattr(det_obj_data, "x_half_width", 1.0))
            y_hw = value_magnitude(getattr(det_obj_data, "y_half_width", 1.0))

            X, Y = np.mgrid[-x_hw : x_hw : nx * 1j, -y_hw : y_hw : ny * 1j]
            extent = [-x_hw, x_hw, -y_hw, y_hw]

        Z = self.extract_flux_data(data_type, from_file=from_file)
        ax, _ = auto_plot_output_2D_data(
            {
                "z": Z,
                "extent": extent,
                "mesh": (X, Y),
                "zlabel": f"{data_type.capitalize()} [{Z.u:~P}]",
            },
            ax,
            plot_type="image",
            log=log,
            cmap=cmap,
        )

        if data_type == "flux / solid angle":
            ax.set_xlabel("X [deg]")
            ax.set_ylabel("Y [deg]")
        else:
            if spatial_unit := getattr(getattr(det_obj_data, "x_half_width", None), "units", None):
                ax.set_xlabel(f"X [{spatial_unit:~P}]")
                ax.set_ylabel(f"Y [{spatial_unit:~P}]")
            else:
                ax.set_xlabel("X")
                ax.set_ylabel("Y")

        if title == True:
            title = (
                f"{data_type.capitalize()} data at Detector: {self.name}"
                f"\nNumber of incident rays: {self.num_incident_rays}"
                f"\nTotal {data_type.capitalize()}: {Z.sum():.5g~P}; "  # pyright: ignore[reportAttributeAccessIssue]
                f"Max. {data_type}: {Z.max():.5g~P}"  # pyright: ignore[reportAttributeAccessIssue]
            )
        if title:
            ax.set_title(title)

        return fig, ax

    def load_data(self, filename: str | Path, append: bool = False):
        """Load detector data from a file on disk.

        Parameters
        ----------
        filename : str | pathlib.Path
            The path to the file containing the detector data to load.

        append : bool
            If True, the data from the file is appended to the existing detector data. If
            False (the default), the existing detector data is cleared before loading the new data.

            Default: False

        Raises
        ------
        ValueError
            If the file extension of the provided filename is not one of the expected types for detector data.
        RuntimeError
            If the underlying ZOS-API call to load the detector data fails.
        """
        if not has_path(filename):
            filename = self.opsys.filepath.parent / filename
        else:
            filename = Path(filename).expanduser().resolve()

        expect_exts = (".ddr", ".ddc", ".ddp", ".ddv")
        if filename.suffix.lower() not in expect_exts:
            raise ValueError(
                f"Invalid file extension for detector data: {filename.suffix}. Expected one of {expect_exts}."
            )

        if not filename.is_file():
            raise FileNotFoundError(f"Detector data file not found: {filename}.")

        flag = self.owner.NCE.LoadDetector(self.number, str(filename), append)
        if not flag:
            raise RuntimeError(f"Failed to load detector data from file: {filename}.")

        logger.info(
            "%s data into detector '%s' (%s) from file: '%s'",
            "Appended" if append else "Loaded",
            self.name,
            self.data_type.name,
            filename,
        )

    @contextmanager
    def temp_load_data(self, filename: str | Path, append: bool = False):
        """Context manager to temporarily load detector data from a file, restoring the original data afterwards.

        Parameters
        ----------
        filename : str | pathlib.Path
            The path to the file containing the detector data to load.

        append : bool
            If True, the data from the file is appended to the existing detector data. If
            False (the default), the existing detector data is cleared before loading the new data.

            Default: False

        Yields
        ------
        None

        Raises
        ------
        ValueError
            If the file extension of the provided filename is not one of the expected types for detector data.
        RuntimeError
            If the underlying ZOS-API call to load or clear the detector data fails.
        """
        match self.data_type:
            case NscObjectType.DetectorColor:
                suffix = ".ddc"
            case NscObjectType.DetectorPolar:
                suffix = ".ddp"
            case NscObjectType.DetectorVolume:
                suffix = ".ddv"
            case _:
                suffix = ".ddr"

        with tighten_log_level("WARNING"):
            # Save original data to a temporary file
            with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp_file:
                tmp_filename = Path(tmp_file.name)
                try:
                    self.save_data(tmp_filename, on_overwrite="pass")
                except Exception:
                    if tmp_filename.is_file():
                        tmp_filename.unlink()  # Ensure temporary file is deleted if saving original data fails
                    raise

            try:
                # Load new data from specified file
                self.load_data(filename, append=append)
                yield
            finally:
                # Restore original data from temporary file, but always delete the backup file
                try:
                    self.load_data(tmp_filename, append=False)
                finally:
                    tmp_filename.unlink()  # Delete temporary file after restoring original data

    def save_data(
        self,
        filename: str | Path | None = None,
        on_overwrite: Literal["pass", "warn", "raise"] = "warn",
    ) -> Path:
        """Save the detector data to a file on disk.

        Parameters
        ----------
        filename : str | pathlib.Path | None
            The path to the file where the detector data should be saved.

            Default: None, such that the data is saved to a file in the lens file directory
            with an automatically generated name.

        on_overwrite : {"pass", "warn", "raise"}
            The behavior when the specified filename already exists. If "pass", the existing file is
            silently overwritten. If "warn", a warning is logged and the file is overwritten. If
            "raise", a FileExistsError is raised.

            Default: "warn"

        Returns
        -------
        out : pathlib.Path
            The path to the file where the detector data was saved.

        Raises
        ------
        ValueError
            If the file extension of the provided filename is not one of the expected types for detector data.
        RuntimeError
            If the underlying ZOS-API call to save the detector data fails.
        """
        if filename is None:
            match self.data_type:
                case NscObjectType.DetectorColor:
                    suffix = ".ddc"
                case NscObjectType.DetectorPolar:
                    suffix = ".ddp"
                case NscObjectType.DetectorVolume:
                    suffix = ".ddv"
                case _:
                    suffix = ".ddr"
            lens_file = self.opsys.filepath
            filename = lens_file.with_name(f"{lens_file.stem}_{self.name}_data").with_suffix(suffix)

        if not has_path(filename):
            filename = self.opsys.filepath.parent / filename
        else:
            filename = Path(filename).expanduser().resolve()

        expect_exts = (".ddr", ".ddc", ".ddp", ".ddv")
        if filename.suffix.lower() not in expect_exts:
            raise ValueError(
                f"Invalid file extension for detector data: {filename.suffix}. Expected one of {expect_exts}."
            )

        if filename.is_file():
            match on_overwrite.casefold():
                case "pass":
                    pass
                case "warn":
                    logger.warning("File already exists and will be overwritten: '%s'", filename)
                case "raise":
                    raise FileExistsError(f"File already exists: '{filename}'.")
                case _:
                    raise ValueError(
                        f"Unsupported value for on_overwrite: {on_overwrite!r}. Expected one of "
                        "'pass', 'warn', or 'raise'."
                    )
        else:
            if not filename.parent.is_dir():
                logger.warning("Directory '%s' does not exist, it will be created.", filename.parent)
                filename.parent.mkdir(parents=True, exist_ok=True)

        flag = self.owner.NCE.SaveDetector(self.number, str(filename))
        if not flag:
            raise RuntimeError(f"Failed to save detector data to file: {filename}.")

        logger.info("Saved data from detector '%s' (%s) to file: '%s'", self.name, self.data_type.name, filename)
        return filename
