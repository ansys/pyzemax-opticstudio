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
.. _ref_nsc_ray_trace:

Non-sequential ray trace
========================

This example demonstrates how to perform a non-sequential ray trace using a sample digital projector system.

The first step is to import the package and call :func:`.auto_configure` to set up the environment
(logging, plotting theme, etc.).
"""

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

###############################################################################
# Launch OpticStudio
# ------------------
#
# Next, start OpticStudio and load a non-sequential sample system.

zos = zmx.launch_zos()
opsys = zos.load_nsc_sample("Non-sequential/Miscellaneous/Digital_projector_flys_eye_homogenizer.zmx")

################################################################################
# Run a non-sequential ray trace
# -------------------------------
#
# Execute a non-sequential ray trace with ray splitting and polarization enabled.

opsys.tools.run_nsc_ray_trace(split_rays=True, use_pol=True)

###############################################################################
# Plot detector flux data
# -----------------------
#
# Iterate over all detectors in the system and plot their flux data with a logarithmic scale.

for det in opsys.filter_detectors():
    det.plot_flux_data(log=True)

###############################################################################
# Close OpticStudio
# -----------------
#

zos.close()
