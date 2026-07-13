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

"""Image Simulation output classes."""

from dataclasses import dataclass
import logging
from pathlib import Path
from typing import TYPE_CHECKING, ClassVar, Optional

import numpy as np

from ....enums.analyses import AnalysisType
from ....utilities._type_aliases import UInt8ArrayTy
from ....utilities.plotting import auto_process_figure, get_fig_ax
from ....utilities.strings import quoted
from ..base import BaseExecMetadata
from .generic import AnalysisOutput

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure
    from pyvista import Texture

logger = logging.getLogger(__name__)


@dataclass(frozen=True, eq=False)
class ImageSimulationExecMetadata(BaseExecMetadata):
    """Image Simulation analysis execution metadata."""

    image_file: Path | None
    image_shape: tuple[int, ...]

    _value_formatter = {
        **BaseExecMetadata._value_formatter,
        "image_file": lambda v: quoted(str(v)) if v is not None else None,
        "image_shape": lambda shape: quoted("x".join(str(v) for v in shape)),
    }

    _exclude_from_title: ClassVar[tuple[str, ...]] = ("image_file", "image_shape")


class ImageSimulationOutput(AnalysisOutput[ImageSimulationExecMetadata]):
    """Image Simulation output results."""

    def __init__(
        self, TheResults, metadata: ImageSimulationExecMetadata, cache_image_data: bool | Path, *args, **kwargs
    ):
        """Construct the output."""
        super().__init__(TheResults, AnalysisType.ImageSimulation, metadata, *args, **kwargs)
        self._image_data: Optional[UInt8ArrayTy] = None
        if cache_image_data:
            if isinstance(cache_image_data, Path):
                self._image_data = self._read_image_data_from_file(cache_image_data)
                cache_image_data.unlink()  # Delete the temporary file after reading its data
            else:
                assert self.metadata.image_file is not None, "Cannot cache image data when image_file is None."
                self._image_data = self._read_image_data_from_file(self.metadata.image_file)

    @staticmethod
    def _read_image_data_from_file(image_file: Path) -> UInt8ArrayTy:
        """Read image data from a file into a NumPy array."""
        from PIL import Image

        with Image.open(image_file) as img:
            return np.asarray(img)

    @property
    def image_file(self) -> Path | None:
        """The image file produced by the analysis."""
        return self.metadata.image_file

    @property
    def image_data(self) -> UInt8ArrayTy:
        """The image data as a NumPy array of dtype uint8."""
        if self._image_data is None:
            assert self.metadata.image_file is not None, "Cannot read image data when image_file is None."
            return self._read_image_data_from_file(self.metadata.image_file)
        return self._image_data.copy()

    def read_image_data(self) -> UInt8ArrayTy:
        """Read the stored image data into a NumPy array."""
        if self._image_data is not None:
            return self._image_data.copy()

        assert self.metadata.image_file is not None, "Cannot read image data when image_file is None."
        return self._read_image_data_from_file(self.metadata.image_file)

    def delete_image_file(self) -> bool:
        """Delete the output image file."""
        if self.image_file is None:
            logger.warning("Image file was temporary and has already been deleted.")
            return False

        if not self.image_file.is_file():
            logger.error("The image file '%s' does not exist and cannot be deleted.", self.image_file)
            return False

        self.image_file.unlink()
        return not self.image_file.is_file()

    def to_pyvista_texture(self) -> "Texture":
        """Convert the image data to a PyVista Texture object.

        Returns
        -------
        tex : :class:`pyvista.Texture`
            The image data as a PyVista Texture object.
        """
        import pyvista as pv

        return pv.numpy_to_texture(self.image_data)

    @auto_process_figure()
    def plot(
        self,
        fig: Optional["Figure"] = None,
        header: str | bool = True,
        title: str | bool = True,
        show: bool = True,
        invert: bool = False,
        **_,
    ) -> tuple["Figure", "Axes"]:
        """Plot the Image Simulation output image."""
        from matplotlib.axes import Axes

        if fig is not None:
            current_w, current_h = fig.get_size_inches()
        else:
            current_w, current_h = 0, 0

        fig, ax = get_fig_ax(fig)
        assert isinstance(ax, Axes)

        image_data = self.image_data
        ny, nx = image_data.shape[:2]
        fig.set_size_inches(max(nx / fig.dpi, current_w), max(ny / fig.dpi, current_h))

        if invert:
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
