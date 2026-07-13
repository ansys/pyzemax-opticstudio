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

"""
Example demonstrating parameter scan of diffraction grating spacing and effect on geometric MTF.

Steps:

- Launch OpticStudio and load a sample sequential system with a diffraction grating.
- Access the diffraction grating surface and its spacing parameter.
- Open a geometric MTF analysis and configure it for a specific field and wavelength.
- Perform a parameter scan on the grating spacing from 2 to 5 um with 40 steps.
- Auto-plot the resulting MTF curves to visualize the impact of grating frequency variations.
"""

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

if __name__ == "__main__":
    zos = zmx.launch_zos()
    opsys = zos.load_seq_sample("Sequential/Diffractive components/Grating.zmx")

    grating = opsys.find_type("DiffractionGrating")
    with opsys.analyses.open_geometric_mtf() as geometric_mtf:
        geometric_mtf.settings(wave=opsys.primary_wavelength)
        out = zmx.parameter.actions.scan_param_analysis(
            geometric_mtf,
            grating.spacing,
            "2 um",
            "5 um",
            num=40,
            show_progress=True,
        )
        out.plot()

    zos.close()
