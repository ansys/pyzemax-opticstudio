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

import matplotlib.pyplot as plt

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

###############################################################################
# Launch OpticStudio
# ------------------
#
# Next, start OpticStudio and load the Double Gauss sample file.

zos = zmx.launch_zos()
opsys = zos.load_seq_sample("Sequential/Objectives/Double Gauss 28 degree field.zmx")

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
seq_file = opsys.save(out_dir / "Double Gauss seq.zmx")

###############################################################################
# Run a sensitivity analysis
# --------------------------
#
# Run a sensitivity analysis on the RMS spot radius with 20 Monte Carlo runs. There is no dedicated
# executor for the Tolerancing tool, so it is opened with the generic :meth:`open` dispatch and its
# settings are applied on the raw ZOS-API tool object.

tol = opsys.tools.run(
    zmx.ToolType.Tolerancing,
    # Select Sensitivity mode
    SetupMode=zmx.get_zosapi_symbol("Tools.Tolerancing.SetupModes.Sensitivity"),
    # Select Criterion and related settings
    Criterion=zmx.get_zosapi_symbol("Tools.Tolerancing.Criterions.RMSSpotRadius"),
    CriterionSampling=3,
    CriterionComp=zmx.get_zosapi_symbol("Tools.Tolerancing.CriterionComps.OptimizeAll_DLS"),
    CriterionCycle=2,
    CriterionField=zmx.get_zosapi_symbol("Tools.Tolerancing.CriterionFields.UserDefined"),
    # Select number of MC runs and files to save
    NumberOfRuns=20,
    NumberToSave=20,
)

###############################################################################
# Compare MTF of the nominal and toleranced systems
# -------------------------------------------------
#

opsys_tol = zos.load_new_system(out_dir / "MC_T0001.zmx", name="MC1").infer_as("seq")

# Plot the MTF of the nominal and toleranced systems side-by-side for comparison
fig, (ax_nominal, ax_tol) = plt.subplots(1, 2, figsize=(10, 5), constrained_layout=True)

fig.sca(ax_nominal)
opsys.analyses.run_fft_mtf(max_freq=300).plot(fig=fig, cmap="cet_isolum", title="Nominal System", show=False)

fig.sca(ax_tol)
opsys_tol.analyses.run_fft_mtf(max_freq=300).plot(fig=fig, cmap="cet_isolum", title="Toleranced System - MC Run 1")

###############################################################################
# Convert to non-sequential mode
# ------------------------------
#
# Convert the system to non-sequential mode and save it to the same folder. Sources and detectors are
# created automatically.

nsc_opsys = opsys.convert_to_nsc()

nsc_file = nsc_opsys.save(out_dir / "Double Gauss nsc.zmx")
print(f"NSC file saved: {nsc_file}")

###############################################################################
# Close OpticStudio
# -----------------
#

zos.close()
