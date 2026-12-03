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
.. _ref_translated_15_seq_optimization:

Sequential optimization
=======================

This example demonstrates how to set up a double Gauss design, draw a shaded model, set solves and
variables, build an RMS spot radius merit function with the Sequential Optimization Wizard, and run a
local optimization, a global search and a hammer optimization.

The first step is to import the package and call :func:`.auto_configure` to set up the environment
(logging, plotting theme, etc.).
"""

import time

import ansys.zemax.opticstudio as zmx

zmx.auto_configure()

SAMPLES = (
    "Short course/sc_dbga1.zmx",
    "Short course/Optical System Design Using OpticStudio/sc_dbga1.zmx",
)

###############################################################################
# Launch OpticStudio
# ------------------
#
# Next, start OpticStudio, load the double Gauss short-course sample from whichever of the two possible
# locations exists, and save a working copy.

zos = zmx.launch_zos()

out_dir = zos.samples_dir / "API" / "Python" / "15_Seq_Optimization"
out_dir.mkdir(parents=True, exist_ok=True)

sample = next(s for s in SAMPLES if (zos.samples_dir / s).is_file())
opsys = zos.load_seq_sample(sample)
print("Double Gauss Design:")

opsys.save(out_dir / "OptimizedFile.zmx")

###############################################################################
# Setup system data
# -----------------
#
# Set a 20 mm entrance pupil diameter, add a field, switch to paraxial image height with 3 equal-area
# fields up to 21.6, and select the F, d, C visible wavelength preset.

opsys.aperture_type = "EntrancePupilDiameter"
opsys.aperture_value = 20

opsys.fields.append(0, 5.0, weight=1.0)
opsys.fields.field_type = "ParaxialImageHeight"
opsys.fields.make_equal_area(3, 21.6)

opsys.wavelengths.select_preset("FdC_Visible")

###############################################################################
# Draw a shaded model
# -------------------
#
# Draw a shaded model layout of the system. The viewing direction is set with the camera arguments.

opsys.static_draw("shaded model", camera_elev=90, camera_azim=0, camera_roll=0)

###############################################################################
# Add a solve and quick focus
# ---------------------------
#
# Remove all variables, put an F-number solve on the last surface radius, change the back focal length
# and run quick focus.

opsys.clear_variable_params()
surface_last = opsys.last_surface
surface_last.radius.solver.f_number(3.1415)
opsys.save(out_dir / "OptimizedFile1.zmx")

surface_last.thickness = 40.0
out_qf = opsys.tools.run_quick_focus(criterion="spot", use_centroid=True)
print(out_qf)
opsys.save(out_dir / "OptimizedFile2.zmx")

###############################################################################
# Set the variables
# -----------------
#
# Make every radius between the object and image surfaces variable, plus the thicknesses of surfaces
# 2, 5, 6, 9 and 11. The thickness of surface 10 picks up from surface 1.

for number in range(1, opsys.num_surfaces - 1):
    radius = opsys[number].radius
    if radius.can_be_variable:
        radius.solver.make_variable()

for number in (2, 5, 6, 9, 11):
    opsys[number].thickness.solver.make_variable()

opsys[10].thickness.solver.pickup_from(opsys[1].thickness, scale_factor=1.0)
opsys.save(out_dir / "OptimizedFile3.zmx")

###############################################################################
# Build the merit function
# ------------------------
#
# Build an RMS spot radius merit function with glass and air boundaries, then save it to a ``.mf``
# file and load it back. PyZemax has no wrapper for the Merit Function Editor or the Sequential
# Optimization Wizard, so the raw ZOS-API ``opsys.TheSystem.MFE`` is used.

TheMFE = opsys.TheSystem.MFE
opt_wizard = TheMFE.SEQOptimizationWizard

opt_wizard.Data = 1  # RMS spot radius
opt_wizard.OverallWeight = 1
opt_wizard.Ring = 2  # Gaussian Quadrature with 3 rings
opt_wizard.IsGlassUsed = True
opt_wizard.GlassMin = 3.0
opt_wizard.GlassMax = 15.0
opt_wizard.GlassEdge = 3.0
opt_wizard.IsAirUsed = True
opt_wizard.AirMin = 0.5
opt_wizard.AirMax = 1000.0
opt_wizard.AirEdge = 0.5
opt_wizard.Apply()

mf_file = out_dir / "RMS_Spot_Radius.mf"
TheMFE.SaveMeritFunction(str(mf_file))
TheMFE.LoadMeritFunction(str(mf_file))

opsys.save(out_dir / "OptimizedFile4.zmx")
print(f"Merit function value: {opsys.calculate_merit_function():g}")

###############################################################################
# Run local optimization
# ----------------------
#
# Run a damped least squares local optimization until completion and measure how long it takes.

print("Local Optimization...")
t0 = time.perf_counter()
out_local = opsys.optimize(algorithm="damped least squares", cycles="auto", num_cores=8)
elapsed = time.perf_counter() - t0
print(f"Initial Merit Function  {out_local.metadata.initial_merit_function:g}")
print(f"Final Merit Function    {out_local.metadata.final_merit_function:g}")
print(f"Time elapsed            {elapsed:.3f}s")

###############################################################################
# Run global search and hammer
# ----------------------------
#
# Run a global search for 5 seconds, keeping the 10 best designs, then a hammer optimization for
# 5 seconds. The global search runs through the raw ZOS-API, because the PyZemax
# ``global_search`` wrapper fails here with "No setting named 'filtering' exists!".

print("Global Optimization for 5 seconds...")
global_opt = opsys.TheSystem.Tools.OpenGlobalOptimization()
global_opt.Algorithm = zmx.get_zosapi_symbol("Tools.Optimization.OptimizationAlgorithm.DampedLeastSquares")
global_opt.NumberOfCores = 8
global_opt.NumberToSave = zmx.get_zosapi_symbol("Tools.Optimization.OptimizationSaveCount.Save_10")
print(f"Initial Merit Function  {global_opt.InitialMeritFunction:g}")
global_opt.RunAndWaitWithTimeout(5)
for j in range(1, 11):
    print(f"{j}: {global_opt.CurrentMeritFunction(j):g}")
global_opt.Cancel()
global_opt.WaitForCompletion()
global_opt.Close()

print("Hammer Optimization for 5 seconds...")
out_hammer = opsys.hammer(algorithm="damped least squares", num_cores=8, duration="5 s")
print(f"Initial Merit Function  {out_hammer.metadata.initial_merit_function:g}")
print(f"Final Merit Function    {out_hammer.metadata.final_merit_function:g}")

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
