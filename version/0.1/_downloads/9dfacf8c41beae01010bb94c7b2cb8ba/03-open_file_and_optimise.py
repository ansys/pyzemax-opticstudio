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
.. _ref_translated_03_open_file_and_optimize:

Open file and optimize
======================

This example demonstrates how to open the file created in example 01, make the lens parameters
variable, build a merit function, and run a local optimization followed by a hammer optimization.

The first step is to import the package and call :func:`.auto_configure` to set up the environment
(logging, plotting theme, etc.).
"""

# sphinx_gallery_thumbnail_number = 2

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

###############################################################################
# Launch OpticStudio
# ------------------
#
# Next, start OpticStudio, open the file written by example 01, and save it under a new name.

zos = zmx.launch_zos()

in_file = zos.samples_dir / "API" / "Python" / "01_new_file_quick_focus.zmx"
if not in_file.is_file():
    zos.close()
    raise SystemExit("You need to run Example 01 before running this example")

opsys = zos.load(in_file).infer_as("seq")
opsys.save(zos.samples_dir / "API" / "Python" / "03_open_file_and_optimise.zmx")

###############################################################################
# Make parameters variable
# ------------------------
#
# Make the thicknesses of surfaces 1 to 3 and the front radius of curvature variable.

surface_1 = opsys[1]
surface_2 = opsys[2]
surface_3 = opsys[3]

surface_1.thickness.solver.make_variable()
surface_2.thickness.solver.make_variable()
surface_2.radius.solver.make_variable()
surface_3.thickness.solver.make_variable()

###############################################################################
# Build the merit function
# ------------------------
#
# Build a merit function from ASTI and COMA plus air and glass boundary operands. PyZemax does not
# have awrapper for the Merit Function Editor yet, so the raw ZOS-API editor is used through
# ``opsys.TheSystem.MFE``, with the operand types resolved by :func:`.get_zosapi_symbol`.

the_mfe = opsys.TheSystem.MFE


def set_operand(operand, op_type: str, target: float, weight: float, surf_1=None, surf_2=None):
    """Configure a raw ZOS-API merit operand row."""
    operand.ChangeType(zmx.get_zosapi_symbol(f"Editors.MFE.MeritOperandType.{op_type}"))
    operand.Target = target
    operand.Weight = weight
    if surf_1 is not None:
        operand.GetCellAt(2).IntegerValue = surf_1
    if surf_2 is not None:
        operand.GetCellAt(3).IntegerValue = surf_2
    return operand


set_operand(the_mfe.GetOperandAt(1), "ASTI", target=0.0, weight=10.0)
set_operand(the_mfe.InsertNewOperandAt(2), "COMA", target=0.0, weight=1.0)

# Air min / max
set_operand(the_mfe.AddOperand(), "MNCA", target=0.5, weight=1.0, surf_1=1, surf_2=3)
set_operand(the_mfe.AddOperand(), "MXCA", target=1000.0, weight=1.0, surf_1=1, surf_2=3)
set_operand(the_mfe.AddOperand(), "MNEA", target=0.5, weight=1.0, surf_1=1, surf_2=3)

# Material min / max
set_operand(the_mfe.AddOperand(), "MNCG", target=3.0, weight=1.0, surf_1=1, surf_2=3)
set_operand(the_mfe.AddOperand(), "MXCG", target=15.0, weight=1.0, surf_1=1, surf_2=3)
set_operand(the_mfe.AddOperand(), "MNEG", target=3.0, weight=1.0, surf_1=1, surf_2=3)

print(f"Initial merit function: {opsys.calculate_merit_function():.6g}")

###############################################################################
# Initial spot diagram
# --------------------
#
# Display the initial spot diagram before any optimization is performed.

with zmx.temp_log_level("WARNING"):
    opsys.analyses.run_standard_spot(ray_density=24).plot(cmap="cet_rainbow")

###############################################################################
# Run local and hammer optimization
# ---------------------------------
#
# Run a damped least squares local optimization until completion, then a hammer optimization for
# 10 seconds. Both executors manage the tool lifetime for you.

out_local = opsys.optimize(algorithm="damped least squares", cycles="auto", num_cores=8)
out_hammer = opsys.hammer(duration="10 s")

###############################################################################
# Final spot diagram
# ------------------
#
# Display the final spot diagram after optimization.

with zmx.temp_log_level("WARNING"):
    opsys.analyses.run_standard_spot(ray_density=24).plot(cmap="cet_rainbow")

###############################################################################
# Save the system
# ---------------
#

opsys.save()
print(f"Saved system to: {opsys.filepath}")

###############################################################################
# Close OpticStudio
# -----------------
#

zos.close()
