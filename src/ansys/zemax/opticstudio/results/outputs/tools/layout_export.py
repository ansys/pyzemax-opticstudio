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

"""Result classes for layout image exporting."""

from dataclasses import dataclass
import logging
from pathlib import Path
from typing import TYPE_CHECKING, ClassVar, Literal, Optional

import numpy as np

from ...._typing import TypeVar
from ....enums.tools import ToolType
from ....utilities._type_aliases import UInt8ArrayTy
from ....utilities.plotting import auto_process_figure, get_fig_ax, has_dark_background
from ....utilities.strings import quoted
from ..base import BaseExecMetadata
from .generic import ToolOutput

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

logger = logging.getLogger(__name__)


@dataclass(frozen=True, eq=False)
class LayoutExportExecMetadata(BaseExecMetadata):
    """Execution metadata for layout export tool executions."""

    image_file: Path
    """Path to the exported image file."""
    resolution: tuple[int, int]
    """Resolution of the exported image as a tuple (width, height)."""

    _value_formatter = {
        **BaseExecMetadata._value_formatter,
        "resolution": lambda res: quoted(f"{res[0]}x{res[1]}"),
    }

    _exclude_from_title: ClassVar[tuple[str, ...]] = ("image_file", "resolution")


T_LayoutExportExecMetadata = TypeVar("T_LayoutExportExecMetadata", bound=LayoutExportExecMetadata)


class LayoutExportOutput(ToolOutput[T_LayoutExportExecMetadata]):
    """Output for layout export tool executions."""

    def __init__(self, tool_type: ToolType, metadata: T_LayoutExportExecMetadata, *args, **kwargs):
        """Initialize the layout export output with the given metadata."""
        super().__init__(tool_type, metadata, *args, **kwargs)

    def delete_image_file(self) -> bool:
        """Delete the exported image file.

        Returns
        -------
        success : bool
            True if the file existed and was successfully deleted, False otherwise.
        """
        if not self.metadata.image_file.is_file():
            logger.error("The image file '%s' does not exist and cannot be deleted.", self.metadata.image_file)
            return False

        self.metadata.image_file.unlink()
        return not self.metadata.image_file.is_file()

    def read_image_data(self) -> UInt8ArrayTy:
        """Read the exported image data into a NumPy array.

        Returns
        -------
        arr : :class:`numpy.ndarray`
            The image data as a NumPy array of dtype uint8.
        """
        from PIL import Image

        with Image.open(self.metadata.image_file) as img:
            return np.asarray(img)

    @auto_process_figure()
    def plot(
        self,
        fig: Optional["Figure"] = None,
        header: str | bool = True,
        title: str | bool = True,
        show: bool = True,
        invert: bool | Literal["auto"] = "auto",
        **_,
    ) -> tuple["Figure", "Axes"]:
        """Plot the exported layout image.

        Parameters
        ----------
        fig : :class:`matplotlib.figure.Figure` | None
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

        invert : bool | "auto"
            Whether to invert the colors of the image for better visibility when plotted on a dark
            background. If set to "auto", then the colors will be inverted if a dark background is
            detected.

            Default: "auto"

        Returns
        -------
        fig : :class:`matplotlib.figure.Figure`
            The figure object.

        ax : :class:`matplotlib.axes.Axes`
            The corresponding axes object(s).
        """
        from matplotlib.axes import Axes

        if fig is not None:
            current_w, current_h = fig.get_size_inches()
        else:
            current_w, current_h = 0, 0

        fig, ax = get_fig_ax(fig)
        assert isinstance(ax, Axes)
        nx, ny = self.metadata.resolution
        fig.set_size_inches(max(nx / fig.dpi, current_w), max(ny / fig.dpi, current_h))

        image_data = self.read_image_data()
        if invert is True or (invert == "auto" and has_dark_background()):
            image_data = image_data.copy()
            if image_data.ndim == 3 and image_data.shape[-1] == 4:
                image_data[..., :3] = 255 - image_data[..., :3]
            else:
                image_data = 255 - image_data
        ax.imshow(image_data)
        ax.axis("off")

        if title == True:
            title = self.title
        if title:
            ax.set_title(title)

        return fig, ax
