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
.. _ref_diffr_grating:

Diffraction grating parameter scan
==================================

In this example, an automatic parameter scan is performed on the spacing of a diffraction grating in a
sequential system. The effect of varying the grating spacing on the Huygens MTF is analyzed and plotted.

The first step is to import the package and call :func:`.auto_configure` to set up the environment
(logging, plotting theme, etc.).
"""

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

###############################################################################
# Launch OpticStudio and load a sample sequential system
# ------------------------------------------------------
#
# Next, start OpticStudio and load the Grating sample file.

zos = zmx.launch_zos()
opsys = zos.load_seq_sample("Sequential/Diffractive components/Grating.zmx")

###############################################################################
# The :meth:`.SeqSystem.find_type` method can be used to retrieve the first instance of a specific
# type of surface in the sequential system. Here it is used to find the diffractive grating surface.
# Note that the type system automatically infers the correct type for the retrieved surface, in this
# case resolving to a :class:`.DiffractionGratingSurface` object.

grating = opsys.find_type("DiffractionGrating")

################################################################################
# Perform a parameter scan on the grating spacing
# -----------------------------------------------
#
# The following code opens a Huygens MTF analysis within a context manager and performs a parameter
# scan on the grating spacing. This parameter is varied from 2 microns to 5 microns in 40 steps.

with opsys.analyses.open_huygens_mtf() as huygens_mtf:
    huygens_mtf.settings(wave=opsys.primary_wavelength, max_freq=800)
    out = zmx.parameter.actions.scan_param_analysis(
        huygens_mtf,
        grating.spacing,
        "2 um",
        "5 um",
        num=40,
        show_progress=True,
    )
    out.plot()

###############################################################################
# Close OpticStudio
# -----------------
#
# After completing the analysis, close the OpticStudio application.

zos.close()
