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

"""
.. _ref_single_ray_trace:

Single ray trace
================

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

    opsys = out = zos = None
