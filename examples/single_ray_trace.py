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
Example of running a single ray trace analysis then tabulating and plotting the results.

Steps:

- Launch Ansys Zemax OpticStudio as a Standalone Application
- Load a sample file
- Execute a single ray trace analysis with specified settings
- Tabulate the results via automated output tabulation method
- Plot the results via automated output plotting method
"""

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

if __name__ == "__main__":
    zos = zmx.launch_zos()
    opsys = zos.load_seq_sample("Sequential/Objectives/Wide angle lens 100 degree field.zmx")

    out = opsys.analyses.run_single_ray_trace(use_global=True)
    out.real_ray_data.tabulate()

    # Plot the ray trace results, using the built-in plotting method. The plot_type argument specifies
    # which properties to plot on each axis. In this case, we are plotting the ray height (y) vs the
    # axial position (z). plot_type can alternatively be "ray" to plot the ray path in 3D space.
    out.plot(plot_type=("z", "y"))

    zos.close()
