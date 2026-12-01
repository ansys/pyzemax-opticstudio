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
.. _ref_translated_06_nsc_phase:

Non-sequential phase
====================

This example demonstrates how to build a simple non-sequential system with a point source and a
rectangular detector, trace it, and extract and plot both the incoherent irradiance and the coherent
phase on the detector.

The first step is to import the package and call :func:`.auto_configure` to set up the environment
(logging, plotting theme, etc.).
"""

import matplotlib.pyplot as plt

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

###############################################################################
# Launch OpticStudio
# ------------------
#
# Next, start OpticStudio and reset the primary system to an empty non-sequential system. The
# ``infer_as("nsc")`` call ensures it is treated as a :class:`.NscSystem` by any static analysis /
# type-hinting system.

zos = zmx.launch_zos()

out_dir = zos.samples_dir / "API" / "Python"
out_dir.mkdir(parents=True, exist_ok=True)

opsys = zos.primary_system.reset("nsc").infer_as("nsc")

###############################################################################
# Build the source and detector
# -----------------------------
#
# Object 1 already exists in a fresh non-sequential system, so change it into a point source. Then
# append a 100 x 100 pixel rectangular detector one lens unit downstream.

source = opsys[1].change_type(zmx.NscObjectType.SourcePoint)
source.num_analysis_rays = int(1e6)
source.num_layout_rays = 10
source.cone_angle = 2.5

detector = opsys.append(
    zmx.NscObjectType.DetectorRectangle,
    z=1,
    x_half_width=0.1,
    y_half_width=0.1,
    num_x_pixels=100,
    num_y_pixels=100,
)

###############################################################################
# Run a non-sequential ray trace
# ------------------------------
#
# Trace with scattering enabled and without ray splitting or polarization. No ray file is saved.

out = opsys.tools.run_nsc_ray_trace(
    clear_detectors=True,
    split_rays=False,
    scatter_rays=True,
    use_pol=False,
    ignore_err=True,
)
print(out)

###############################################################################
# Extract irradiance and phase
# ----------------------------
#
# Extract the incoherent irradiance (flux / area) and the coherent phase. The phase is computed from
# the real and imaginary coherent data and returned directly in degrees.

irradiance = detector.extract_flux_data("flux / area")
print(f"Peak incoherent irradiance: {irradiance.max():~P}")

phase = detector.extract_coherent_data("phase")
print(f"Coherent phase range: {phase.min():~P} to {phase.max():~P}")

###############################################################################
# Plot detector data
# ------------------
#
# Plot both maps. The figures are shown together once OpticStudio has been closed.

detector.plot_flux_data(data_type="flux / area", cmap="jet", show=False)
detector.plot_coherent_data(data_type="phase", cmap="jet", show=False)

###############################################################################
# Save the system
# ---------------
#

saved = opsys.save(out_dir / "06_nsc_phase.zmx")
print(f"Saved system to: {saved}")

###############################################################################
# Close OpticStudio
# -----------------
#

zos.close()
plt.show()
