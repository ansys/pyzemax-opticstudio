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

This tutorial demonstrates how to perform a single ray trace analysis in a sequential optical system. The results
are both tabulated and plotted.

The first step is to import the package and call :func:`.auto_configure` to set up the environment
(logging, plotting theme, etc.).
"""

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

###############################################################################
# Launch OpticStudio and load a sample sequential system
# ------------------------------------------------------
#
# Next, start OpticStudio and use :meth:`.ZOS.find_sample` to locate the desired sample file. This method can
# be useful when the exact file path or name is not known in advance. Here it is used to find and load the
# wide angle lens 100 degree field sample file.

zos = zmx.launch_zos()
opsys = zos.load_seq_sample(zos.find_sample("wide angle*100"))

###############################################################################
# Perform a single ray trace analysis
# -----------------------------------
#
# In this example, a single ray trace is performed using the global coordinate system. The results include
# both the real and paraxial ray data, which can be tabulated and plotted.

out = opsys.analyses.run_single_ray_trace(use_global=True, hx=-0.3, hy=0.7, py=0.0)
out.real_ray_data.tabulate()
out.paraxial_ray_data.tabulate()

###############################################################################
# Plot the ray trace results, using the built-in plotting method. The ``plot_type`` argument specifies
# which properties to plot on each axis. In this case, the ray height (``y``) is plotted against the axial
# position (``z``).

out.plot(plot_type=("z", "y"))

###############################################################################
# If you wanted to plot, for example, the angle of incidence (``angle``) against the axial position (``z``), you
# could use:

out.plot(plot_type=("z", "angle"))

###############################################################################
# The single ray trace output can also be visualized in the system geometry using the :meth:`.SeqSystem.draw`
# method. This results in both the real and paraxial ray paths being shown in the system.

opsys.draw(rays=out)

###############################################################################
# Close OpticStudio
# -----------------
#
# After completing the analysis, close the OpticStudio application.

zos.close()
