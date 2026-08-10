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

# pyright: reportReturnType=false

"""Export to Speos Whitebox tool related classes."""

import logging
from pathlib import Path

from .. import Quantity
from ..enums.tools import ToolType
from ..results.outputs.tools.export_to_speos_whitebox import (
    ExportToSpeosWhiteboxExecMetadata,
    ExportToSpeosWhiteboxOutput,
)
from ..task import Task
from ..utilities.reqs import suggest_package
from .tool import Tool

logger = logging.getLogger(__name__)


class ExportToSpeosWhiteboxTool(Tool):
    """A wrapper around the OpticStudio Export to Speos Whitebox tool."""

    @suggest_package(
        "ansys-speos-core",
        reason="This may enable more streamlined workflows when using both OpticStudio and Speos together via Python.",
    )
    def __init__(self, opsys=None):
        """Construct the tool."""
        super().__init__(ToolType.ExportToSpeosWhitebox, opsys=opsys)

    @property
    def output_file(self) -> Path:
        """Output file path for the exported Whitebox model."""
        return Path(self.TheTool.OutputFilename).resolve()

    @property
    def error_code(self) -> int:
        """Tool error code from the underlying API."""
        return int(self.TheTool.ErrorCode)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        output_file: Path | str | None = None,
        **_,
    ) -> ExportToSpeosWhiteboxOutput:
        """Execute Export to Speos Whitebox with the specified settings.

        Parameters
        ----------
        show_progress : bool
            Whether to display a progress bar during execution.

            Default: False

        output_file : Path | str
            Output file path for the exported Whitebox model. If set to "default", the output file
            will be set to the current system file path with a ".ODX" extension.

            Default: None, meaning this setting is not updated.

        Returns
        -------
        out : :class:`.ExportToSpeosWhiteboxOutput`
            Output object containing execution metadata and file helpers.
        """
        base_meta = self._base_run(show_progress=show_progress)

        out_file = self.output_file
        if out_file.is_file():
            logger.debug("Speos Whitebox exporter generated automatic output file: '%s'", out_file)
            if output_file is not None:
                if output_file == "default":
                    output_file = self.opsys.filepath
                output_file = Path(output_file).resolve().with_suffix(".ODX")
                if out_file != output_file:
                    if output_file.is_file():
                        output_file.unlink()
                        logger.warning("Overwriting existing file: '%s'", output_file)
                    if not output_file.parent.exists():
                        output_file.parent.mkdir(parents=True, exist_ok=True)
                    out_file = out_file.rename(output_file)
            logger.info("Successfully exported Speos Whitebox file to: '%s'", out_file)
        else:
            raise RuntimeError(f"Export to Speos Whitebox failed. Expected output file not generated: '{out_file}'")

        meta = ExportToSpeosWhiteboxExecMetadata(
            **base_meta.asdict(),
            output_file=out_file,
            output_file_size=Quantity(out_file.stat().st_size, "byte"),
            error_code=self.error_code,
        )

        return ExportToSpeosWhiteboxOutput(meta, name=name)
