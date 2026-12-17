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
.. _ref_translated_05_read_zrd_file:

Read a ZRD file
===============

This example demonstrates how to run a non-sequential ray trace that saves a ray database (ZRD) file,
read that file back with the Ray Database Reader, and print every ray with all of its segment data.

The first step is to import the package and call :func:`.auto_configure` to set up the environment
(logging, plotting theme, etc.).
"""

import ansys.zemax.opticstudio as zmx
from ansys.zemax.opticstudio.utilities.strings import indent

zmx.auto_configure()

###############################################################################
# Launch OpticStudio
# ------------------
#
# Next, start OpticStudio and load the non-sequential sample system.

zos = zmx.launch_zos()
opsys = zos.load_nsc_sample("Non-sequential/Miscellaneous/Digital_projector_flys_eye_homogenizer.zmx")

###############################################################################
# Limit the source rays
# ---------------------
#
# Set the first source object to emit only 2 analysis rays, which keeps the printed output short.

source = next(opsys.filter_sources())
source.num_analysis_rays = 2

###############################################################################
# Run a ray trace and save a ZRD file
# -----------------------------------
#
# Trace with ray splitting and polarization enabled, saving the result to a ZRD file.

out = opsys.tools.run_nsc_ray_trace(
    split_rays=True,
    use_pol=True,
    rayfile=True,  # this saves a ZRD file with the same name as the lens file
)

###############################################################################
# Read the ZRD file
# -----------------
#
# Open the generated file with the Ray Database Reader and read every ray into a structured
# container. Coordinates, intensity, path length and phases are returned with units attached.
# The :meth:`.read_all_rays` convenience method is used here, which automatically opens the
# Ray Database Reader and reads all rays into memory.

rays = out.read_all_rays()

wavelengths = rays.wavelengths
for ray_number, segments in enumerate(rays):
    print(f"\n\nRay: {ray_number + 1}, Wavelength: {wavelengths[ray_number]:~P}, Segments: {segments.num_segments}\n")

    for i in range(segments.num_segments):
        print("\n" + indent(segments.get_segment(i)))

###############################################################################
# Draw the rays in the system
# ---------------------------
#
# This enables visualization of the previously traced rays in a PyVista model of the system.

opsys.draw(rays=rays)

###############################################################################
# Close OpticStudio
# -----------------
#

zos.close()
