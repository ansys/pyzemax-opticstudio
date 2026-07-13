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

"""Run wavefront map analyses on all field and wavelength combinations in a system.

Steps:

- Launch Ansys Zemax OpticStudio as a Standalone Application
- Load a sample file
- Execute the Wavefront Map analysis on each system field and wavelength
- Plot the wavefront data as surfaces in a single grid figure
"""

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()  # Set up logging and other run-time environment settings

from pathlib import Path

import matplotlib.pyplot as plt

# Launch the most recent release version of Ansys ZemaxOpticStudio as a Standalone Application
with zmx.launch_zos() as zos:
    # Load a sample file
    zos.load_sample("Sequential/Objectives/Wide angle lens 210 degree field.zmx")
    opsys = zos.primary_system.infer_as("seq")

    # Determine number of wavelengths and fields in the system
    nwaves = len(opsys.wavelengths)
    nfields = len(opsys.fields)

    # Create a grid of subplots, where we will plot the wavefront for
    # each field and wavelength on a separate axis
    fig, axes = plt.subplots(nrows=nwaves, ncols=nfields)
    fig.suptitle(f"Lens File: {opsys.filepath}")

    axes = axes.flatten()
    count = 0

    # Temporarily reduce log level to INFO, from the default DETAIL, to avoid too much
    # noise in the logs from the multiple analyses we are about to run. The log level
    # will automatically be reset to its previous value (DETAIL) after this block.
    with zmx.temp_log_level("INFO"):
        for wave in opsys.wavelengths:
            for field in opsys.fields:
                # Execute a Wavefront Map analysis for each field and wavelength...
                out = opsys.analyses.run_wavefront_map(wave=wave, field=field, sampling="512x512")

                fig.sca(axes[count])
                # ... and use the automated plotting method to add it to our figure. We
                # also specify a plot_type of "surface" here so that a surface plot on
                # a 3D axis is shown.
                out.plot(fig=fig, plot_type="surface", show=False)
                count += 1

    # Do some adjustments to the figure to make it display nicely.
    w, h = fig.get_size_inches()
    fig.set_size_inches(nwaves * w, nfields * h)
    fig.tight_layout()
    fig.subplots_adjust(wspace=0.5)

# And finally save the figure to a file with the same name as this one but with a PNG extension.
img_file = Path(__file__).with_suffix(".png")
fig.savefig(img_file, bbox_inches="tight")
zmx.LOGGER.info("Saved wavefront maps figure to: '%s'", img_file.resolve())
