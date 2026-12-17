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
.. _ref_wide_angle_wavefronts:

Wide angle wavefronts
=====================

Run wavefront map analyses on all field and wavelength combinations in a system.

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
# Next, start OpticStudio and load the Wide Angle Lens sample file.

zos = zmx.launch_zos()
opsys = zos.load_seq_sample("Sequential/Objectives/Wide angle lens 210 degree field.zmx")

###############################################################################
# Determine number of wavelengths and fields in the system. The built-in ``len`` function
# can be used here as the underlying :class:`.SystemWavelengths` and
# :class:`.SystemFields` objects support the ``__len__`` method.
nwaves = len(opsys.wavelengths)
nfields = len(opsys.fields)

###############################################################################
# Run wavefront map analyses for all field and wavelength combinations
# --------------------------------------------------------------------
#
# First, create a grid of subplots to hold the wavefront maps for each field and wavelength combination. Then
# natively iterate over the wavelengths and fields, passing each object directly to the analysis function.
#
# The :func:`.temp_log_level` context manager is used to temporarily set the log level to INFO, reducing the
# verbosity of the logs during the analysis. The log level is automatically reset to its previous value after
# the block.

fig, axes = plt.subplots(nrows=nwaves, ncols=nfields)
fig.suptitle(f"Lens File: {opsys.filepath}")

axes = axes.flatten()
count = 0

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

###############################################################################
# Close OpticStudio
# -----------------
#
# After completing the analysis, close the OpticStudio application.

zos.close()
