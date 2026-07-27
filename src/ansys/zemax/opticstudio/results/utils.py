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

"""Utility functions for handling and viewing results."""

from pathlib import Path

from .outputs.tools.optimize.global_search import _TY_FILTERING_LEVEL, GlobalSearchDesignCandidatesViewer


def view_global_search_design_candidates(
    folder: str | Path,
    instance_id: int | None = None,
    filtering_level: _TY_FILTERING_LEVEL | None = "medium",
    min_design: int = 1,
    max_design: int | None = None,
) -> GlobalSearchDesignCandidatesViewer:
    """View designs saved during a global search optimization execution.

    Example usage:

    .. code:: python

        import ansys.zemax.opticstudio as zmx
        zmx.auto_configure()

        import matplotlib.pyplot as plt

        zos = zmx.launch_zos()

        gs_viewer = zmx.results.utils.view_global_search_design_candidates("path/to/saved/designs")

        # Quickly compare cross-section images of the first 8 designs:
        gs_viewer.compare_design_images("cross-section", max_designs=8)

        # Iterate over the designs and run wavefront map analysis on each, plotting the results in a single figure:
        fig, axes = plt.subplots(nrows=2, ncols=len(gs_viewer) // 2)
        for i, (design, ax) in enumerate(zip(gs_viewer, axes.flatten())):
            design = design.infer_as("seq")

            fig.sca(ax)
            design.analyses.run_wavefront_map().plot(
                fig=fig, header=False, title=f"Design {i+1}", show=False
            )

        plt.show()

    Parameters
    ----------
    folder : str or Path
        The path to the folder containing the saved designs.

    instance_id : int | None
        The instance ID of the global search optimization execution.

        Default: None, such that the instance ID of the currently connected OpticStudio session will be used.

    min_design : int
        The minimum design number to include in the viewer.

        Default: 1, such that all designs starting from the first design will be included.

    max_design : int | None
        The maximum design number to include in the viewer.

        Default: None, such that all designs up to and including the last design will be included.

    Returns
    -------
    viewer : :class:`.GlobalSearchDesignCandidatesViewer`
        A viewer for the saved designs.
    """
    if instance_id is None:
        from ..launcher import get_zos

        instance_id = get_zos().metadata.instance_id

    return GlobalSearchDesignCandidatesViewer(
        Path(folder), instance_id, filtering_level=filtering_level, min_design=min_design, max_design=max_design
    )
