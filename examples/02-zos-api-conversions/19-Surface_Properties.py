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
.. _ref_translated_19_surface_properties:

Surface properties
==================

This example builds a chain of prisms based on the knowledge base article "How to work in global
coordinates in a sequential system". It demonstrates surface tilts, apertures, coordinate breaks with
chief-ray solves, copying surfaces, and converting between local and global coordinates.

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

out_dir = zos.samples_dir / "API" / "Python"
out_dir.mkdir(parents=True, exist_ok=True)

opsys = zos.primary_system.reset("seq").infer_as("seq")

###############################################################################
# Setup system data
# -----------------
#
# Set a 10 lens unit aperture, afocal image space and a single 0.55 um wavelength, and activate the
# SCHOTT catalog. The afocal image space setting is read-only in PyZemax, so it is set on the raw
# ZOS-API aperture object.

opsys.aperture_value = 10
opsys.system_data.aperture.TheAperture.AFocalImageSpace = True
opsys.wavelengths[1].wavelength = 0.55

opsys.system_data.material_catalogs.activate("SCHOTT")

###############################################################################
# Build the prism
# ---------------
#
# Insert three surfaces at position 2 and make surface 2 an N-BK7 prism.

for _ in range(3):
    opsys.insert(2)

opsys[1].thickness = 30
opsys[2].thickness = 20
opsys[4].thickness = 30
opsys[2].material = "N-BK7"

###############################################################################
# Set tilts and apertures
# -----------------------
#
# Apply before and after surface tilts to both prism faces. The Surface Properties > Tilt/Decenter
# section has no PyZemax wrapper, so it is set through the raw ZOS-API LDE row. Surface 2 gets a
# 10 x 10 rectangular aperture, which surface 3 picks up.

td_2 = opsys[2].TheLDERow.TiltDecenterData
td_2.BeforeSurfaceOrder = zmx.get_zosapi_symbol("Editors.LDE.TiltDecenterOrderType.Decenter_Tilt")
td_2.BeforeSurfaceTiltX = 15
td_2.AfterSurfaceTiltX = -15

td_3 = opsys[3].TheLDERow.TiltDecenterData
td_3.BeforeSurfaceTiltX = -15
td_3.AfterSurfaceTiltX = 15

opsys[2].change_aperture_type("RectangularAperture", half_width_x=10, half_width_y=10)
opsys[3].aperture_pickup_from = opsys[2]

###############################################################################
# Add a coordinate break
# ----------------------
#
# Turn surface 4 into a coordinate break and put chief-ray pickup solves on all five parameters. The
# PyZemax coordinate-break parameters have no solver, so the solves are set on the raw ZOS-API cells.

coord_break = opsys[4].change_type("CoordinateBreak")

cb_row = opsys.TheSystem.LDE.GetSurfaceAt(4)
columns = [zmx.get_zosapi_symbol(f"Editors.LDE.SurfaceColumn.Par{i}") for i in range(1, 6)]
chief_ray_solve = cb_row.GetSurfaceCell(columns[0]).CreateSolveType(
    zmx.get_zosapi_symbol("Editors.SolveType.PickupChiefRay")
)
for column in columns:
    cb_row.GetSurfaceCell(column).SetSolveData(chief_ray_solve)

###############################################################################
# Build the prism chain
# ---------------------
#
# Copy the three prism surfaces starting at surface 2 and paste them at surface 5, ten times over.
# Copying surfaces has no PyZemax wrapper, so the raw ZOS-API ``CopySurfaces`` is used.

TheLDE = opsys.TheSystem.LDE
for _ in range(10):
    TheLDE.CopySurfaces(2, 3, 5)

opsys.save(out_dir / "19_Sample_Prism_Chain.zmx")
print(f"Saved system to: {opsys.filepath}")

###############################################################################
# Convert the coordinates
# -----------------------
#
# Convert surfaces 2 to 35 to global coordinates referenced to surface 1, then convert surfaces 1 to
# 57 back to local coordinates, saving the system after each step. Both conversion tools are called
# on the raw ZOS-API LDE.

TheLDE.RunTool_ConvertLocalToGlobalCoordinates(2, 35, 1)
opsys.save(out_dir / "19_Sample_Prism_Chain_GlobalCoordinate.zmx")
print(f"Saved system to: {opsys.filepath}")

TheLDE.RunTool_ConvertGlobalToLocalCoordinates(1, 57, zmx.get_zosapi_symbol("Editors.LDE.ConversionOrder.Forward"))
opsys.save(out_dir / "19_Sample_Prism_Chain_BackTo_LocalCoordinate.zmx")
print(f"Saved system to: {opsys.filepath}")

###############################################################################
# Close OpticStudio
# -----------------
#

zos.close()
