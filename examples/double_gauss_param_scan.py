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
.. _ref_double_gauss_param_scan:

Double Gauss parameter scan
===========================

Scan over parameters of a system to observe impact on specific analysis results.

Steps:

- Launch Ansys Zemax OpticStudio as a Standalone Application
- Load a sample file
- Determine the surface with the smallest curvature
- Open an RMS vs Field analysis and execute whilst scanning over
  these properties of the above surface:
    1. conic constant
    2. radius of curvature
    3. thickness
    4. material (cycled between two different materials)
- Additionally, also scan over the system primary wavelength parameter in the visible
  range to see the chromatic response of the system.
- Plot the results via automated solution plotting method
"""

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()  # Set up logging and other run-time environment settings

import matplotlib.pyplot as plt

# Launch the most recent release version of Ansys ZemaxOpticStudio as a Standalone Application
with zmx.launch_zos() as zos:
    # Load a sample file
    opsys = zos.load_seq_sample("Sequential/Objectives/Double Gauss 28 Degree Field.zmx")

    # Determine the surface with the smallest curvature (largest RoC); excluding
    # surfaces which are flat or have infinite thickness
    surf = min(
        (s for s in opsys if not s.is_flat and not s.is_inf_thick),
        key=lambda s: abs(s.curv.value),
    )
    # Set an alias / name for this surface. This can be used as a look-up key, and
    # will also automatically be used as a label in automated plotting routines.
    surf.name = "Smallest Curv Surf"

    # Open an RMS vs Field analysis...
    with opsys.analyses.open_rms_field() as an:
        # ... and set some of its settings. In this case, only consider the
        # primary wavelength; and set spot radius as the data to compute.
        an.settings(wave=opsys.primary_wavelength, data_type="spot")

        # Run the analysis whilst scanning over...
        out_conic = zmx.parameter.scan_param_delta_analysis(
            an,
            # ... the conic parameter...
            surf.conic,
            # ... deviated +/- 0.2 from its initial value...
            0.2,
            # ... in 199 steps.
            num=199,
            show_progress=True,  # display a progress bar
        )

        # Run the analysis whilst scanning over...
        out_radius = zmx.parameter.scan_param_delta_analysis(
            an,
            # ... the radius of curvature parameter...
            surf.radius,
            # ... deviated +/- 250 microns from its initial value...
            "250 um",
            # ... in 101 steps.
            num=101,
            show_progress=True,
        )

        # Run the analysis whilst scanning over...
        out_thick = zmx.parameter.scan_param_delta_analysis(
            an,
            # ... the thickness parameter...
            surf.thickness,
            # ... deviated +/- 125 microns from its initial value...
            "125 um",
            # ... in 251 steps.
            num=251,
            show_progress=True,
        )

    # Open an RMS vs Focus analysis...
    with opsys.analyses.open_rms_focus() as an:
        an.settings(wave=opsys.primary_wavelength)

        # Run the analysis whilst cycling through the material parameter
        out_mat = zmx.parameter.actions.cycle_param_analysis(
            an,
            surf.material,
            ["SK16", "F2"],
            show_progress=True,
        )

        # Run the analysis whilst scanning over...
        out_wave = zmx.parameter.scan_param_analysis(
            an,
            # ... the system primary wavelength parameter...
            opsys.primary_wavelength.wavelength,
            # ... from 400 nm to 700 nm; with default 50 steps
            "400 nm",
            "700 nm",
            show_progress=True,
        )

    # Open a chromatic focal shift analysis...
    with opsys.analyses.open_chromatic_focal_shift() as an:
        front_surf = opsys.front_surface
        front_surf.name = "Front Surface"

        # Run the analysis whilst scanning over...
        out_cfs = zmx.parameter.actions.scan_param_delta_analysis(
            an,
            # ... the radius of curvature of the front surface...
            front_surf.radius,
            # ... deviated +/- 800 microns from its initial value...
            "800 um",
            num=199,
            show_progress=True,
        )

# Plot each of the solutions...
out_conic.plot(show=False)
out_radius.plot(show=False)
out_thick.plot(show=False, cmap="cet_cwr")
out_mat.plot(show=False)
out_wave.plot(show=False, cmap="cet_rainbow")
out_cfs.plot(show=False)

# Don’t block gallery execution
plt.close("all")
opsys = out_conic = out_radius = out_thick = out_mat = out_wave = out_cfs = zos = None
