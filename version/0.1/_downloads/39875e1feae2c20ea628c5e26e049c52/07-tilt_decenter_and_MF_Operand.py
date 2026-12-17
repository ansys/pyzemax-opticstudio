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
.. _ref_translated_07_tilt_decenter_mf_operand:

Tilt/decenter and merit function operand
========================================

This example demonstrates how to lock down a design, tilt and decenter a lens element with coordinate
breaks and solves, and read back the global rotation matrix of a surface, both natively and through a
merit function operand.

The first step is to import the package and call :func:`.auto_configure` to set up the environment
(logging, plotting theme, etc.).
"""

import numpy as np

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

SAMPLE = "Sequential/Objectives/Cooke 40 degree field.zmx"
CB_PARAMS = ("xdec", "ydec", "xtilt", "ytilt", "ztilt")

###############################################################################
# Launch OpticStudio
# ------------------
#
# Next, start OpticStudio and load the Cooke Triplet sample file.

zos = zmx.launch_zos()
opsys = zos.load_seq_sample(SAMPLE)

###############################################################################
# Run the design lockdown tool
# ----------------------------
#
# Fix the diameters and remove the solves, rounding to 2 decimals. There is no dedicated executor for
# this tool yet, so it is opened with the generic :meth:`open` dispatch and its settings are applied on the
# raw ZOS-API tool object.

with opsys.tools.open(zmx.ToolType.DesignLockdown) as tool:
    tool.TheTool.UsePrecisionRounding = True
    tool.TheTool.DecimalPrecision = 2
    tool.run()

###############################################################################
# Tilt and decenter the second element
# ------------------------------------
#
# Recreate the Tilt/Decenter Elements tool by hand: place coordinate breaks around the second lens
# element, add a dummy surface carrying the original thickness, and move the stop onto surface 1.

cb_in = opsys.insert(3, zmx.SurfaceType.CoordinateBreak)
cb_out = opsys.insert(6, zmx.SurfaceType.CoordinateBreak)

dummy = opsys.insert(7)
dummy.thickness = opsys[5].thickness.value

opsys[1].set_as_stop()

###############################################################################
# Set solves on the coordinate breaks
# -----------------------------------
#
# Surface 5 returns to the position of surface 3, and the second coordinate break picks up the
# thickness of surface 5 with a scale factor of -1. Random tilts and decenters are applied to the first
# coordinate break and mirrored on the second one, which also flips the transformation order.
# Coordinate break parameters are addressed by name rather than by column number.

opsys[5].thickness.solver.position(from_surf=3, distance=0)
cb_out.thickness.solver.pickup_from(opsys[5].thickness, scale_factor=-1, offset=0)

rng = np.random.default_rng()
for param_name in CB_PARAMS:
    setattr(cb_in, param_name, rng.uniform(-0.1, 0.01))

# PyZemax does not yet expose solvers on decenter parameters, so the decenter pickups (LDE columns
# 12 and 13) are set with the raw ZOS-API. The tilts use the PyZemax solver.
SurfacePickup = zmx.get_zosapi_symbol("Editors.SolveType.SurfacePickup")
raw_cb_out = opsys.TheSystem.LDE.GetSurfaceAt(6)
for column in (12, 13):
    cell = raw_cb_out.GetCellAt(column)
    pickup = cell.CreateSolveType(SurfacePickup)
    pickup._S_SurfacePickup.Surface = 3
    pickup._S_SurfacePickup.ScaleFactor = -1
    pickup._S_SurfacePickup.Offset = 0
    pickup._S_SurfacePickup.MakePickupFromCurrentColumn()
    cell.SetSolveData(pickup)

for param_name in ("xtilt", "ytilt", "ztilt"):
    getattr(cb_out, param_name).solver.pickup_from(getattr(cb_in, param_name), scale_factor=-1, offset=0)

cb_out.order = "tilt -> decenter"

print(cb_in)
print(cb_out)

###############################################################################
# Check the global rotation matrix
# --------------------------------
#
# Read the global rotation matrix of surface 5 natively. For comparison, the same matrix is also built
# from the GLCR merit function operand. PyZemax has no Merit Function Editor wrapper, so this uses the
# raw ZOS-API ``GetOperandValue``, which always expects 8 inputs.

rotation_matrix = opsys[5].global_rotation
print(f"Global rotation matrix of surface 5:\n{rotation_matrix}")

GLCR = zmx.get_zosapi_symbol("Editors.MFE.MeritOperandType.GLCR")
the_mfe = opsys.TheSystem.MFE
rotation_matrix_mfe = np.array(
    [[the_mfe.GetOperandValue(GLCR, 5, 3 * row + col + 1, 0, 0, 0, 0, 0, 0) for col in range(3)] for row in range(3)]
)
print(f"Same matrix via the GLCR merit function operand:\n{rotation_matrix_mfe}")

###############################################################################
# Draw the system
# ---------------
#
# Here the system with the tilted and decentered surfaces is drawn via PyVista.

opsys.draw(ray_color_by="field")

###############################################################################
# Save the system
# ---------------
#

saved = opsys.save(zos.samples_dir / "API" / "Python" / "07_TiltDecenterAndMFOperand.zmx")
print(f"Saved file: {saved}")

###############################################################################
# Close OpticStudio
# -----------------
#

zos.close()
