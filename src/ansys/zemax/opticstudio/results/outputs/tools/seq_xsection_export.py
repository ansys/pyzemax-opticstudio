"""Result classes for sequential cross-section exporting."""

from dataclasses import dataclass
import logging
from pathlib import Path
from typing import TYPE_CHECKING, ClassVar, Literal, Optional

import numpy as np

from ....enums.tools import ToolType
from ....utilities._type_aliases import UInt8ArrayTy
from ....utilities.plotting import auto_process_figure, get_fig_ax, has_dark_background
from ..base import BaseExecMetadata
from .generic import ToolOutput

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

logger = logging.getLogger(__name__)


@dataclass(frozen=True, eq=False)
class SeqCrossSectionExportExecMetadata(BaseExecMetadata):
    """Execution metadata for sequential cross-section export tool executions."""

    image_file: Path
    resolution: tuple[int, int]

    _value_formatter = {
        **BaseExecMetadata._value_formatter,
        "resolution": lambda res: f"{res[0]}x{res[1]}",
    }

    _exclude_from_title: ClassVar[tuple[str, ...]] = ("image_file",)


class SeqCrossSectionExportOutput(ToolOutput[SeqCrossSectionExportExecMetadata]):
    """Output for sequential cross-section export tool executions."""

    def __init__(self, metadata: SeqCrossSectionExportExecMetadata, *args, **kwargs):
        """Initialize the sequential cross-section export output with the given metadata."""
        super().__init__(ToolType.CrossSectionExport, metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """Description of the output."""
        return "Sequential Cross-Section Export"

    def delete_image_file(self) -> bool:
        """Delete the exported image file."""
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
        """Plot the exported cross-section image."""
        from matplotlib.axes import Axes

        fig, ax = get_fig_ax(fig)
        assert isinstance(ax, Axes)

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
