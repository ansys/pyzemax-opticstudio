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
.. _ref_translated_20_export_cad_file:

Export a CAD file
=================

This example demonstrates how to export objects of a non-sequential system to a STEP file with the
Export to CAD tool.

The first step is to import the package and call :func:`.auto_configure` to set up the environment
(logging, plotting theme, etc.).
"""

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

###############################################################################
# Launch OpticStudio
# ------------------
#
# Next, start OpticStudio and load the non-sequential sample system. The CAD file is written to the
# Objects/CAD Files folder.

zos = zmx.launch_zos()
opsys = zos.load_nsc_sample("Non-sequential/Miscellaneous/Digital_projector_flys_eye_homogenizer.zmx")

output_file = zos.objects_dir / "CAD Files" / "API_CADexport_sample.step"

###############################################################################
# Draw the system
# ---------------
#

opsys.draw()

###############################################################################
# Export to CAD
# -------------
#
# Export objects 1 to 8 of the current configuration as a STEP file. The executor opens the tool,
# applies the settings, runs it to completion with a progress bar and closes it.

out = opsys.tools.run_export_to_cad(
    show_progress=True,
    output_file=output_file,
    file_type="step",
    configuration_mode="current",
    first_comp=1,
    last_comp=8,
    ray_layer=1,
    lens_layer=0,
    dummy_thickness=1,
    spline_segments=32,
    tolerance=1e-4,
    surfaces_as_solids=True,
    export_dummy_surfaces=False,
    scatter_nsc_rays=False,
    split_nsc_rays=False,
    use_polarization=False,
)

###############################################################################
# Close OpticStudio
# -----------------
#

out.delete_output_file()
zos.close()
