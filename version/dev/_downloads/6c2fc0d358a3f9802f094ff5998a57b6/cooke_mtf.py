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
.. _ref_cooke_mtf:

Cooke triplet FFT-MTF analysis
==============================

This tutorial demonstrates how to load a sample file, draw the system layout, and perform a FFT-MTF analysis.

The first step is to import the package and call :func:`.auto_configure` to set up the environment
(logging, plotting theme, etc.).
"""

# sphinx_gallery_thumbnail_number = 2

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

###############################################################################
# Launch OpticStudio and load a sample sequential system
# ------------------------------------------------------
#
# Next, start OpticStudio and load the Cooke Triplet sample file.

zos = zmx.launch_zos()
opsys = zos.load_seq_sample("Sequential/Objectives/Cooke 40 degree field.zmx")

###############################################################################
# Draw the system layout
# ----------------------
#
# Use the :meth:`.SeqSystem.draw` method to visualize the system layout via PyVista.

opsys.draw()

###############################################################################
# Perform FFT-MTF analysis
# ------------------------
#
# Run the FFT-MTF analysis with specified settings and plot the results.

out_mtf = opsys.analyses.run_fft_mtf(max_freq=50, sampling="256x256")
out_mtf.plot()

###############################################################################
# Close OpticStudio
# -----------------
#
# After completing the analysis, close the OpticStudio application.

zos.close()
