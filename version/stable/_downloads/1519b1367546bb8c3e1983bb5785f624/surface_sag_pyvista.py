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

.. _ref_surface_sag_pyvista:

Surface sag analysis
====================

This simple example demonstrates how to perform a surface sag analysis and visualize the results using PyVista.

The first step is to import the package and call :func:`.auto_configure` to set up the environment
(logging, plotting theme, etc.).
"""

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
# Run surface sag analysis and visualize the results
# --------------------------------------------------
#
# Execute the surface sag analysis for the front surface of the system, with a 513x513 sampling grid. Then
# use the ``pvplot`` method of the output to visualize the surface sag results via PyVista.


out = opsys.analyses.run_surface_sag(surf=opsys.front_surface, sampling="513x513")
out.pvplot()

###############################################################################
# Close OpticStudio
# -----------------
#
# After completing the analysis, close the OpticStudio application.

zos.close()
