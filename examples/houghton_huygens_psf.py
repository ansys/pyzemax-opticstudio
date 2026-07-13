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

"""Run a Huygens PSF analysis on the Houghton telescope sample file.

Steps:

- Launch Ansys Zemax OpticStudio as a Standalone Application
- Load a sample file
- Draw the system layout as a static image, using the shaded model export tool
- Execute a Huygens PSF analysis with the primary wavelength
- Plot the results, as a log-scaled surface, via automated output plotting method
"""

import matplotlib.pyplot as plt

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

fig, (ax_layout, ax_psf) = plt.subplots(1, 2, figsize=(18, 9))
with zmx.launch_zos(load="Samples/Sequential/Telescopes/Houghton.zmx") as zos:
    opsys = zos.primary_system.infer_as("seq")

    fig.sca(ax_layout)
    opsys.static_draw("shaded model", fig=fig, show=False)

    out = zos.analyses.seq.run_huygens_psf(wave=opsys.primary_wavelength)

    fig.sca(ax_psf)
    out.plot(fig=fig, plot_type="surface", log=True)
