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
.. _ref_translated_14_seq_tolerance:

Sequential tolerancing
======================

This example demonstrates how to populate the Tolerance Data Editor with the Sequential Tolerance
Wizard, run a sensitivity analysis with Monte Carlo runs, and convert the system to non-sequential
mode.

The first step is to import the package and call :func:`.auto_configure` to set up the environment
(logging, plotting theme, etc.).
"""

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

SAMPLE = "Sequential/Objectives/Double Gauss 28 degree field.zmx"

###############################################################################
# Launch OpticStudio
# ------------------
#
# Next, start OpticStudio and load the Double Gauss sample file.

zos = zmx.launch_zos()
opsys = zos.load_seq_sample(SAMPLE)
print(opsys.filepath)

###############################################################################
# Run the tolerance wizard
# ------------------------
#
# Specify the surface and element tolerances and the tolerances that are not used. PyZemax has no
# wrapper for the Tolerance Data Editor, so the wizard is driven through the raw ZOS-API
# ``opsys.TheSystem.TDE.SEQToleranceWizard``.

twiz = opsys.TheSystem.TDE.SEQToleranceWizard

# Surface tolerances
twiz.SurfaceRadius = 0.1
twiz.SurfaceThickness = 0.1
twiz.SurfaceDecenterX = 0.1
twiz.SurfaceDecenterY = 0.1
twiz.SurfaceTiltX = 0.2
twiz.SurfaceTiltY = 0.2
# Element tolerances
twiz.ElementDecenterX = 0.1
twiz.ElementDecenterY = 0.1
twiz.ElementTiltXDegrees = 0.2
twiz.ElementTiltYDegrees = 0.2
# Tolerances not to be used
twiz.IsSurfaceSandAIrregularityUsed = False
twiz.IsIndexUsed = False
twiz.IsIndexAbbePercentageUsed = False
twiz.OK()

###############################################################################
# Save the sequential system
# --------------------------
#

out_dir = zos.samples_dir / "API" / "Python" / "14_seq_tolerance"
out_dir.mkdir(parents=True, exist_ok=True)

seq_file = opsys.save(out_dir / "Double Gauss (seq).zmx")
print(f"File saved: {seq_file}")

###############################################################################
# Run a sensitivity analysis
# --------------------------
#
# Run a sensitivity analysis on the RMS spot radius with 20 Monte Carlo runs. There is no dedicated
# executor for the Tolerancing tool, so it is opened with the generic :meth:`open` dispatch and its
# settings are applied on the raw ZOS-API tool object.

with opsys.tools.open(zmx.ToolType.Tolerancing) as tool:
    tol = tool.TheTool

    tol.SetupMode = zmx.get_zosapi_symbol("Tools.Tolerancing.SetupModes.Sensitivity")
    tol.Criterion = zmx.get_zosapi_symbol("Tools.Tolerancing.Criterions.RMSSpotRadius")
    tol.CriterionSampling = 3
    tol.CriterionComp = zmx.get_zosapi_symbol("Tools.Tolerancing.CriterionComps.OptimizeAll_DLS")
    tol.CriterionCycle = 2
    tol.CriterionField = zmx.get_zosapi_symbol("Tools.Tolerancing.CriterionFields.UserDefined")
    tol.NumberOfRuns = 20
    tol.NumberToSave = 20

    print("Running the tolerancing analysis...")
    tol.RunAndWaitForCompletion()
    print("Tolerancing analysis completed.")

###############################################################################
# Convert to non-sequential mode
# ------------------------------
#
# Convert the system to non-sequential mode and save it to the same folder. Sources and detectors are
# created automatically.

nsc_opsys = opsys.convert_to_nsc()

ns_file = nsc_opsys.save(out_dir / "Double Gauss (NS).zmx")
print(f"File saved: {ns_file}")

###############################################################################
# Close OpticStudio
# -----------------
#

zos.close()
