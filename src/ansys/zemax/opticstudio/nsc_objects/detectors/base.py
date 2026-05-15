"""Base NSC detector object type and associated logic."""

import abc
from dataclasses import dataclass
import logging
from pathlib import Path
from typing import TYPE_CHECKING, Literal, Optional, Union, overload

import numpy as np

from ..._typing import TypeVar
from ...utilities._type_aliases import ComplexArrayTy, DoubleArrayQuantityTy, DoubleArrayTy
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

logger = logging.getLogger(__name__)


@dataclass(init=False, frozen=True)
class DetectorObjectData(NscObjectData, abc.ABC):
    """Data common to non-sequential detector objects."""


T_DetectorObjData = TypeVar("T_DetectorObjData", bound=DetectorObjectData, covariant=True, default=DetectorObjectData)


class DetectorObject(NscObject[T_DetectorObjData], abc.ABC):
    """Base class for non-sequential detector objects."""

    data_class_type = DetectorObjectData

    @property
    def is_detector(self):
        """Return true as this NSC object is of detector type."""
        return True

    @property
    def is_source(self):
        """Return false as this NSC object is not of source type."""
        return False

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

    # fmt: off
    @overload
    def get_coherent_data(self, data_type: Literal["complex"]) -> ComplexArrayTy: ...
    @overload
    def get_coherent_data(self, data_type: Literal["real", "imaginary"]) -> DoubleArrayTy: ...
    @overload
    def get_coherent_data(self, data_type: Literal["amplitude", "power"]) -> DoubleArrayQuantityTy: ...
    # fmt: on

    def get_coherent_data(self, data_type):
        """Return the coherent data from the detector as a 2D numpy array.

        Parameters
        ----------
        data_type : {"complex", "real", "imaginary", "amplitude", "power"}
            The type of coherent data to return. Must be one of "complex", "real", "imaginary", "amplitude",
            or "power".

        Returns
        -------
        out : :class:`numpy.ndarray` | :class:`pint.Quantity`[:class:`numpy.ndarray`]
            A 2D numpy array containing the requested coherent data from the detector.
        """
        if data_type == "complex":
            real = self.get_coherent_data("real")
            imag = self.get_coherent_data("imaginary")
            return real + 1j * imag

        ddt = get_zosapi_symbol(f"Editors.NCE.DetectorDataType.{data_type.capitalize()}")
        data = np.array(self.owner.NCE.GetAllCoherentDataSafe(self.number, ddt), dtype=np.float64)
        if data is None:
            raise RuntimeError(f"Failed to get coherent data of type '{data_type}' from detector: {self.description}.")

        if data_type == "power":
            return to_quantity(data, self.opsys.system_data.units.source_units)
        if data_type == "amplitude":
            return to_quantity(data, self.opsys.system_data.units.source_units**0.5)
        return data

    @auto_process_figure()
    def plot_coherent_data(
        self,
        fig: Optional["Figure"] = None,
        header: str | bool = True,
        title: str | bool = True,
        data_type: Literal["real", "imaginary", "amplitude", "power", "phase"] = "power",
        log: bool = False,
        cmap: Optional[Union[str, "Colormap"]] = None,
        show: bool = True,
    ) -> tuple["Figure", "Axes"]:
        """Plot the coherent data from the detector.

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

        data_type : {"real", "imaginary", "amplitude", "power", "phase"}
            The type of coherent data to plot. Must be one of "real", "imaginary", "amplitude", "power", or "phase".

            Default: "power"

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

        ax : :class:`matplotlib.Axes`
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

        if data_type == "phase":
            Z = np.angle(self.get_coherent_data("complex"), deg=True)
        else:
            Z = self.get_coherent_data(data_type)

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
            title = f"{data_type.capitalize()} data at Detector: {self.name}"
        if title:
            ax.set_title(title)

        return fig, ax

    def load_data(self, filename: str | Path, append: bool = False):
        """Load detector data from a file on disk.

        Parameters
        ----------
        filename : str or Path
            The path to the file containing the detector data to load.

        append : bool, optional
            If True, the data from the file will be appended to the existing detector data. If
            False (the default), the existing detector data will be cleared before loading the new data.

        Raises
        ------
        ValueError
            If the file extension of the provided filename is not one of the expected types for detector data.
        RuntimeError
            If the underlying ZOS-API call to load the detector data fails.
        """
        if not has_path(filename):
            filename = self.opsys.filepath / filename
        else:
            filename = Path(filename).expanduser().resolve()

        expect_exts = (".ddr", ".ddc", ".ddp", ".ddv")
        if filename.suffix.lower() not in expect_exts:
            raise ValueError(
                f"Invalid file extension for detector data: {filename.suffix}. Expected one of {expect_exts}."
            )

        flag = self.owner.NCE.LoadDetector(self.number, str(filename), append)
        if not flag:
            raise RuntimeError(f"Failed to load detector data from file: {filename}.")

        logger.info(
            "%s data into detector '%s' (%s) from file: %s",
            "Appended" if append else "Loaded",
            self.name,
            self.data_type.name,
            filename,
        )

    def save_data(self, filename: str | Path):
        """Save the detector data to a file on disk.

        Parameters
        ----------
        filename : str or Path
            The path to the file where the detector data should be saved.

        Raises
        ------
        ValueError
            If the file extension of the provided filename is not one of the expected types for detector data.
        RuntimeError
            If the underlying ZOS-API call to save the detector data fails.
        """
        if not has_path(filename):
            filename = self.opsys.filepath / filename
        else:
            filename = Path(filename).expanduser().resolve()

        expect_exts = (".ddr", ".ddc", ".ddp", ".ddv")
        if filename.suffix.lower() not in expect_exts:
            raise ValueError(
                f"Invalid file extension for detector data: {filename.suffix}. Expected one of {expect_exts}."
            )

        flag = self.owner.NCE.SaveDetector(self.number, str(filename))
        if not flag:
            raise RuntimeError(f"Failed to save detector data to file: {filename}.")

        logger.info("Saved data from detector '%s' (%s) to file: %s", self.name, self.data_type.name, filename)
