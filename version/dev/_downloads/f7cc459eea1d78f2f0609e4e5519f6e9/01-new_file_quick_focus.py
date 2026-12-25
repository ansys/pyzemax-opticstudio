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
.. _ref_new_file_quick_focus:

New file and quick focus
========================

This example demonstrates how to create a new optical system file, set up fields and wavelengths, build a simple
lens system, run quick focus, and save the system state.

The first step is to import the package and call :func:`.auto_configure` to set up the environment
(logging, plotting theme, etc.).
"""

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

###############################################################################
# Launch OpticStudio
# ------------------
#
# Next, start OpticStudio and get a handle to the primary system. This is a :class:`.SeqSystem` object
# by default, so the ``infer_as("seq")`` call ensures it is treated as a sequential system by any static
# analysis / type-hinting system.

zos = zmx.launch_zos()
opsys = zos.primary_system.infer_as("seq")

opsys.system_data.material_catalogs.activate("SCHOTT")
opsys.aperture_value = "40 mm"

###############################################################################
# Setup fields and wavelengths
# ----------------------------
#
# Add a field point and select the d-line (587 nm) wavelength preset.

opsys.fields.append(0, 5.0, weight=1.0)
opsys.wavelengths.select_preset("d_0p587")

###############################################################################
# Build the optical system stack
# ------------------------------
#
# Build the stack: a free-moving stop surface, then a singlet lens whose rear
# radius is left unsolved for now (an F-number solve is applied to it below).
# The first created surface automatically becomes the stop, since none of the
# construction items explicitly define one.

stop, front, rear = opsys.construct(
    zmx.surfaces.StandardData(thickness="50 mm"),
    zmx.surfaces.StandardData(radius="100 mm", thickness="10 mm", material="N-BK7"),
    zmx.surfaces.StandardData(),
)

stop.comment = "Stop is free to move"
front.comment = "front of lens"
rear.comment = "rear of lens"

# Apply an F-number solve to the rear surface's radius.
rear.radius.solver.f_number(10)

###############################################################################
# Run quick focus and draw the system
# -----------------------------------
#
# Execute Quick Focus to set the final image-plane distance, then draw the system.

opsys.tools.run_quick_focus(criterion="spot", use_centroid=True)

opsys.draw(ray_color_by="field")

###############################################################################
# Save the current system state
# -----------------------------
#
# Save the current system to a new file in the samples directory. If the directory does not exist,
# it is created automatically.

opsys.save(zos.samples_dir / "API" / "Python" / "01_new_file_quick_focus.zmx")

###############################################################################
# Close OpticStudio
# -----------------
#

zos.close()
