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
.. _ref_translated_18_multi_configuration:

Multi-configuration
===================

This example demonstrates how to build a 3-configuration system with THIC operands and refocus each
configuration, and how to reproduce the "Make Thermal" tool manually with temperature, pressure and
thermal pickup operands.

The first step is to import the package and call :func:`.auto_configure` to set up the environment
(logging, plotting theme, etc.).
"""

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

MC_OP = "Editors.MCE.MultiConfigOperandType."
SOLVE = "Editors.SolveType."

###############################################################################
# Launch OpticStudio
# ------------------
#
# Next, start OpticStudio and load the Double Gauss sample file.

zos = zmx.launch_zos()

out_dir = zos.samples_dir / "API" / "Python"

opsys = zos.load_seq_sample("Sequential/Objectives/Double Gauss 28 degree field.zmx")

###############################################################################
# Add configurations and operands
# -------------------------------
#
# Add two configurations and two THIC operands, for the object surface and surface 11, and set the
# object distance of each configuration. PyZemax does not wrap the Multi-Configuration Editor, so the
# raw ZOS-API ``opsys.TheSystem.MCE`` is used, with operand types resolved by
# :func:`.get_zosapi_symbol`.

TheMCE = opsys.TheSystem.MCE

TheMCE.AddConfiguration(False)
TheMCE.AddConfiguration(False)
TheMCE.AddOperand()

mc_operand_1 = TheMCE.GetOperandAt(1)
mc_operand_2 = TheMCE.GetOperandAt(2)
mc_operand_1.ChangeType(zmx.get_zosapi_symbol(MC_OP + "THIC"))
mc_operand_2.ChangeType(zmx.get_zosapi_symbol(MC_OP + "THIC"))

# For a THIC operand, the first parameter is the surface number
mc_operand_1.Param1 = 0
mc_operand_2.Param1 = 11

mc_operand_1.GetOperandCell(1).DoubleValue = 10000.0
mc_operand_1.GetOperandCell(2).DoubleValue = 5000.0
mc_operand_1.GetOperandCell(3).DoubleValue = 1000.0

###############################################################################
# Refocus each configuration
# --------------------------
#
# Make each configuration current in turn and run quick focus on it.

for config in (1, 2, 3):
    TheMCE.SetCurrentConfiguration(config)
    out_focus = opsys.tools.run_quick_focus()
    print(f"Configuration {config}: {out_focus}")

###############################################################################
# Save the system
# ---------------
#

opsys.save(out_dir / "18_Double_Gauss_28_degree_field_MultiConfig.zmx")
print(f"Saved system to: {opsys.filepath}")

###############################################################################
# Reproduce the make thermal tool
# -------------------------------
#
# Load the Doublet sample, add a second configuration and 13 operands, and set their types and
# surface numbers.

opsys = zos.load_seq_sample("Sequential/Objectives/Doublet.zmx")
TheMCE = opsys.TheSystem.MCE

TheMCE.AddConfiguration(False)
for _ in range(12):
    TheMCE.AddOperand()

operand_types = [
    "TEMP",
    "PRES",
    "CRVT",
    "THIC",
    "GLSS",
    "SDIA",
    "CRVT",
    "THIC",
    "GLSS",
    "SDIA",
    "CRVT",
    "THIC",
    "SDIA",
]

param1_values = [1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3]
for i, param1 in enumerate(param1_values):
    TheMCE.GetOperandAt(i + 3).Param1 = param1

for i, op_name in enumerate(operand_types):
    TheMCE.GetOperandAt(i + 1).ChangeType(zmx.get_zosapi_symbol(MC_OP + op_name))

###############################################################################
# Add thermal and config pickup solves
# ------------------------------------
#
# Configuration 2 picks up the surface data thermally from configuration 1, and the two GLSS operands
# pick up their materials from configuration 1.

thermal_pickup = (
    TheMCE.GetOperandAt(1).GetOperandCell(1).CreateSolveType(zmx.get_zosapi_symbol(SOLVE + "ThermalPickup"))
)
thermal_pickup._S_ThermalPickup.Configuration = 1
for i in (3, 4, 6, 7, 8, 10, 11, 12, 13):
    TheMCE.GetOperandAt(i).GetOperandCell(2).SetSolveData(thermal_pickup)

config_pickup = TheMCE.GetOperandAt(1).GetOperandCell(1).CreateSolveType(zmx.get_zosapi_symbol(SOLVE + "ConfigPickup"))
config_pickup._S_ConfigPickup.Configuration = 1
for i in (5, 9):
    config_pickup._S_ConfigPickup.Operand = i
    TheMCE.GetOperandAt(i).GetOperandCell(2).SetSolveData(config_pickup)

###############################################################################
# Set the temperature and save
# ----------------------------
#
# Set configuration 2 to 100 degrees Celsius, enable index adjustment, and save the system.

TheMCE.GetOperandAt(1).GetOperandCell(2).DoubleValue = 100
opsys.system_data.environment.adjust_index = True

opsys.save(out_dir / "18_Doublet_MakeTermal.zmx")
print(f"Saved system to: {opsys.filepath}")

###############################################################################
# Close OpticStudio
# -----------------
#

zos.close()
