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
.. _ref_tabulate_system:

Tabulate and draw systems
=========================

This simple tutorial demonstrates how to tabulate and draw both sequential and non-sequential optical systems.

The first step is to import the package and call :func:`.auto_configure` to set up the environment
(logging, plotting theme, etc.). For this example, the log level is reduced to "INFO" from the default
"DETAIL" level to avoid repeated system tabulations in the output.
"""

import ansys.zemax.opticstudio as zmx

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
