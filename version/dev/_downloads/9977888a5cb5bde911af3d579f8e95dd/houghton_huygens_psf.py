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
.. _ref_houghton_huygens_psf:

Houghton Huygens PSF
====================

This example demonstrates how to load the Houghton telescope sample file, export the shaded model layout as a
matplotlib figure, and run a Huygens PSF analysis on the system.

The first step is to import the package and call :func:`.auto_configure` to set up the environment
(logging, plotting theme, etc.).
"""

import matplotlib.pyplot as plt

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

###############################################################################
# Launch OpticStudio and load a sample sequential system
# ------------------------------------------------------
#
# Next, start OpticStudio and immediately load the Houghton telescope sample file.

zos = zmx.launch_zos(load="Samples/Sequential/Telescopes/Houghton.zmx")
opsys = zos.primary_system.infer_as("seq")  # Infer the primary system as sequential for type-hinting purposes

###############################################################################
# Draw the system layout and perform Huygens PSF analysis
# -------------------------------------------------------
#
# First, create a single figure with two subplots for the layout and PSF analysis. For the layout subplot, use
# the static_draw method to visualize the system layout as a shaded model. Then for the PSF subplot, run the
# Huygens PSF analysis at the primary wavelength and plot the results.

fig, (ax_layout, ax_psf) = plt.subplots(1, 2, figsize=(18, 9))

fig.sca(ax_layout)
opsys.static_draw("shaded model", fig=fig, show=False)

out = zos.analyses.seq.run_huygens_psf(wave=opsys.primary_wavelength)

fig.sca(ax_psf)
out.plot(fig=fig, plot_type="surface", log=True)

###############################################################################
# Close OpticStudio
# -----------------
#
# After completing the analysis, close the OpticStudio application.

zos.close()
