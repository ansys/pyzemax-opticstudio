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
.. _ref_translated_12_seq_system_explorer:

Sequential system explorer
==========================

This example demonstrates how to change the most common System Explorer settings of a new sequential
system: wavelengths, fields, aperture, polarization, material catalogs, title and notes, default data
files and lens units.

The first step is to import the package and call :func:`.auto_configure` to set up the environment
(logging, plotting theme, etc.).
"""

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

###############################################################################
# Launch OpticStudio
# ------------------
#
# Next, start OpticStudio and reset the primary system to an empty sequential system.

zos = zmx.launch_zos()

opsys = zos.primary_system.reset("seq")
sysdata = opsys.system_data

###############################################################################
# Setup wavelengths and fields
# ----------------------------
#
# Select 6 wavelengths between 0.45 and 0.65 um with the Gaussian Quadrature algorithm and switch the
# fields to paraxial image height. A paraxial lens on surface 1 avoids an error message with this
# field type. Field 1 is then moved to x = 1.0, y = 2.0.

opsys.wavelengths.gauss_quad(0.45, 0.65, num_steps=6)

opsys.fields.field_type = "ParaxialImageHeight"

opsys.aperture_value = "10 mm"
surface_1 = opsys[1].change_type("Paraxial")
surface_1.thickness = 100

field_1 = opsys.fields[1]
field_1.x = 1.0
field_1.y = 2.0

###############################################################################
# Setup polarization and catalogs
# -------------------------------
#
# Use the Y axis as the polarization reference, add the Corning catalog and remove the Schott catalog.

sysdata.polarization.axis_reference = "y"

sysdata.material_catalogs.activate("CORNING")
sysdata.material_catalogs.deactivate("SCHOTT")

###############################################################################
# Setup title, notes and files
# ----------------------------
#
# Add a title and notes, and select the default coating, scatter profile and ABg data files. The files
# reload automatically when set. The file setters check that the file exists in the OpticStudio data
# folders and raise ``ValueError`` otherwise.

sysdata.notes.title = "Add Title Here"
sysdata.notes.notes = "Add Notes Here"

for attribute, filename in (
    ("coating_file", "COATING.DAT"),
    ("scatter_profile_file", "SCATTER_PROFILE.DAT"),
    ("abg_data_file", "ABG_DATA.DAT"),
):
    try:
        setattr(sysdata.files, attribute, filename)
    except ValueError as exc:
        print(f"Could not set {attribute} to {filename!r}: {exc}")

###############################################################################
# Change the lens units
# ---------------------
#
# Change the lens units to inches. As in OpticStudio, this only relabels the units and does not scale
# the lens.

sysdata.units.lens_units = "in"

sysdata.print()

###############################################################################
# Save the system
# ---------------
#

opsys.save(zos.samples_dir / "API" / "Python" / "12_seq_system_explorer.zmx")
print(f"Saved file: {opsys.filepath}")

###############################################################################
# Close OpticStudio
# -----------------
#

zos.close()
