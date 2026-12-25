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

Multiple Double Gauss parameter scans
=====================================

Scan over parameters of a system to observe impact on specific analysis results.

The first step is to import the package and call :func:`.auto_configure` to set up the environment
(logging, plotting theme, etc.).
"""

# sphinx_gallery_thumbnail_number = 6

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

###############################################################################
# Launch OpticStudio and load a sample sequential system
# ------------------------------------------------------
#
# Next, start OpticStudio and load the Double Gauss 28 Degree Field sample file.

zos = zmx.launch_zos()
opsys = zos.load_seq_sample("Sequential/Objectives/Double Gauss 28 Degree Field.zmx")

###############################################################################
# Determine the surface with the smallest curvature (largest RoC); excluding
# surfaces which are flat or have infinite thickness. This can be achieved using
# the built-in min function, with a custom key function, as the optical system object
# provides an iterable interface over its surfaces.

surf = min(
    (s for s in opsys if not s.is_flat and not s.is_inf_thick),
    key=lambda s: abs(s.curv.value),
)
# Set an alias / name for this surface. This can be used as a look-up key, and
# will also automatically be used as a label in automated plotting routines.
surf.name = "Smallest Curv Surf"

################################################################################
# RMS vs field against surface conic
# ----------------------------------
#
# Here an RMS vs field analysis is opened and executed over a range of conic constant
# values for the surface with the smallest curvature.

with opsys.analyses.open_rms_field() as an:
    # Only consider the primary wavelength, and set spot radius as the data to compute.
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
    out_conic.plot()

################################################################################
# RMS vs field against surface radius of curvature
# ------------------------------------------------
#
# Here an RMS vs field analysis is opened and executed over a range of radius of curvature
# values for the surface with the smallest curvature.

with opsys.analyses.open_rms_field() as an:
    # Only consider the primary wavelength, and set spot radius as the data to compute.
    an.settings(wave=opsys.primary_wavelength, data_type="spot")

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
    out_radius.plot()

################################################################################
# RMS vs field against surface thickness
# --------------------------------------
#
# Here an RMS vs field analysis is opened and executed over a range of thickness
# values for the surface with the smallest curvature.

with opsys.analyses.open_rms_field() as an:
    # Only consider the primary wavelength, and set spot radius as the data to compute.
    an.settings(wave=opsys.primary_wavelength, data_type="spot")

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
    out_thick.plot(cmap="cet_cwr")

################################################################################
# RMS vs Focus against material
# -----------------------------
#
# Here an RMS vs Focus analysis is opened and executed over a range of materials
# for the surface with the smallest curvature.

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
    out_mat.plot()

################################################################################
# RMS vs Focus against primary wavelength
# ---------------------------------------
#
# Here an RMS vs Focus analysis is opened and executed over a range of primary
# wavelengths for the system.

with opsys.analyses.open_rms_focus() as an:
    an.settings(wave=opsys.primary_wavelength)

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
    out_wave.plot(cmap="cet_rainbow")

################################################################################
# Chromatic Focal Shift against front surface radius
# --------------------------------------------------
#
# Here a Chromatic Focal Shift analysis is opened and executed over a range of
# front surface radii.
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
    out_cfs.plot()

###############################################################################
# Close OpticStudio
# -----------------
#
# After completing the parameter scans, close the OpticStudio application.

zos.close()
