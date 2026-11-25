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
.. _ref_example_sequential_design_optimization:

Build and optimize a sequential optical system
==============================================

This example uses PyZemax to build and optimize a four-element, F/4
Double Gauss objective with a maximum field angle of 10 degrees.

The optical system is created directly in the Lens Data Editor without
loading an existing ZMX file. The starting prescription is based on the
OpticStudio 4-Glass F/4 10-degree Double Gauss sample. Its radii and
thicknesses are rounded to the nearest 0.5 mm to provide an intentionally
non-optimized starting design.

The example demonstrates how to:

#. Build a sequential optical system and define its system settings.
#. Apply solves and assess the starting design.
#. Define optimization variables and build a merit function.
#. Run local and Hammer optimization.
#. Assess and save the optimized design.

PyZemax is used for the main operations. Native ZOS-API access is used
to configure the Sequential Optimization Wizard.

All generated files are saved in an ``output`` folder next to this script.
"""

# %%
# Imports and configuration
# -------------------------
# Import the required packages, configure PyZemax, and define the output directory.

from pathlib import Path
import matplotlib.pyplot as plt
import ansys.zemax.opticstudio as zmx

# Configure PyZemax and show INFO-level messages during execution.
zmx.auto_configure(log_level="INFO")

###############################################################################
# Launch OpticStudio
# ------------------

zos = zmx.launch_zos()

################################################################################
# Load and tabulate a sequential optical system
# ---------------------------------------------
#
# The Double Gauss 28 degree field sequential system is loaded and tabulated below.

seq_opsys = zos.load_seq_sample("Sequential/Objectives/Double Gauss 28 degree field.zmx")
seq_opsys.tabulate()

###############################################################################
# Draw the sequential optical system
# ----------------------------------
#
# The sequential optical system is drawn below, with rays colored by field. See the
# :meth:`.SeqSystem.draw` method for more details.

seq_opsys.draw(ray_color_by="field")

###############################################################################
# Load and tabulate a non-sequential optical system
# -------------------------------------------------

nsc_opsys = zos.load_nsc_sample("Short course/Illumination & Stray Light/Double Gauss for Sun Shield.zmx")
nsc_opsys.tabulate()

###############################################################################
# Draw the non-sequential optical system
# --------------------------------------
#
# The non-sequential optical system is drawn below, with all arguments left as default. See the
# :meth:`.NscSystem.draw` method for more details.

nsc_opsys.draw()

###############################################################################
# Close OpticStudio
# -----------------

zos.close()
