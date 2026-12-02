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
.. _ref_translated_09_nsc_cad:

NSC CAD objects
===============

This example demonstrates how to use a STEP file as a CAD Part object, map its surfaces to faces,
write a polygon object (``.POB``) file describing a cube, insert it as a Polygon Object, and draw the
resulting non-sequential system.

The first step is to import the package and call :func:`.auto_configure` to set up the environment
(logging, plotting theme, etc.).
"""

from pathlib import Path

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

###############################################################################
# Define the polygon object and helper
# ------------------------------------
#
# Define the contents of the cube ``.POB`` file (see the help files for the syntax). The data file of
# file-based objects has no PyZemax wrapper, so a small helper assigns it through the raw ZOS-API object
# type settings.

CAD_FILE = "ExtPoly.stp"
POB_FILE = "API_cube_demo.POB"

POB_CONTENTS = """\
! A cube
! front face vertices
V 1 -1 -1 0
V 2 1 -1 0
V 3 1 1 0
V 4 -1 1 0
! back face vertices
V 5 -1 -1 2
V 6 1 -1 2
V 7 1 1 2
V 8 -1 1 2
! Front
R 1 2 3 4 0 0
! Back
R 5 6 7 8 0 0
! Top
R 4 3 7 8 0 0
! Bottom
R 1 2 6 5 0 0
! Left Side
R 1 4 8 5 0 0
! Right Side
R 2 3 7 6 0 0
"""


def set_object_file(obj, obj_type_name: str, filename: str):
    """Assign a data file to an NSC object through the raw ZOS-API object type settings."""
    ObjectType = zmx.get_zosapi_symbol(f"Editors.NCE.ObjectType.{obj_type_name}")
    settings = obj.TheRow.GetObjectTypeSettings(ObjectType)
    settings.FileName1 = filename
    obj.TheRow.ChangeType(settings)


###############################################################################
# Launch OpticStudio
# ------------------
#
# Next, start OpticStudio, reset the primary system to an empty non-sequential system and save it. The
# Objects folder is not exposed by PyZemax, so it is read from the raw application object.

zos = zmx.launch_zos()

out_dir = zos.samples_dir / "API" / "Python"
out_dir.mkdir(parents=True, exist_ok=True)

opsys = zos.primary_system.reset("nsc").infer_as("nsc")
opsys.save(out_dir / "09_NSC_CAD.zmx")

objects_dir = Path(zos.TheApplication.ObjectsDir)

cad_path = objects_dir / "CAD Files" / CAD_FILE
if not cad_path.is_file():
    zos.close()
    raise ImportError(f"CAD file not found: {cad_path}")

###############################################################################
# Insert a CAD part
# -----------------
#
# Move object 1 to z = -5 and turn it into a CAD Part: STEP/IGES/SAT object. If face data is available,
# map the last surface onto face 0, so that the first and last surfaces share the same scatter and
# coating properties. The CAD data is accessed through the raw NCE row.

obj_1 = opsys[1]
obj_1.z = -5
print(f"Object 1 z position: {obj_1.z.value:~P}")

cad_obj = obj_1.change_type("CADPartSTEPIGESSAT")
set_object_file(cad_obj, "CADPartSTEPIGESSAT", CAD_FILE)
opsys.reload_all()

cad_data = cad_obj.TheRow.CADData

if cad_data.HasFaceData and cad_data.NumberOfSurfaces > 1:
    cad_data.SetSurfaceFace(0, cad_data.NumberOfSurfaces - 1)
    print(f"Mapped surface 0 onto face {cad_data.NumberOfSurfaces - 1}")

###############################################################################
# Insert a polygon object
# -----------------------
#
# Write the cube ``.POB`` file into the Objects folder and insert a Polygon Object that uses it.

pob_path = objects_dir / "Polygon Objects" / POB_FILE
pob_path.write_text(POB_CONTENTS, encoding="utf-8")
print(f"Wrote polygon object file: {pob_path}")

poly_obj = opsys.append("PolygonObject")
set_object_file(poly_obj, "PolygonObject", POB_FILE)
opsys.reload_all()

# ``opsys.print()`` is not used because PyZemax has no data wrapper for Polygon Objects.
nce = zos.TheApplication.PrimarySystem.NCE
for i in range(1, nce.NumberOfObjects + 1):
    row = nce.GetObjectAt(i)
    print(f"Object {i}: {row.TypeName}, z = {row.ZPosition}")

###############################################################################
# Draw and save the system
# ------------------------
#
# Open an NSC 3D Layout analysis window (stored with the file on save) and save the system.

AnalysisIDM = zmx.get_zosapi_symbol("Analysis.AnalysisIDM")
zos.TheApplication.PrimarySystem.Analyses.New_Analysis(AnalysisIDM.NSC3DLayout)

opsys.save()
print(f"Saved system to: {opsys.filepath}")

###############################################################################
# Close OpticStudio
# -----------------
#

zos.close()
