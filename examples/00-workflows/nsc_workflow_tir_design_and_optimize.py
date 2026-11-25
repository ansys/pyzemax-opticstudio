# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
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
.. _ref_nonsequential_tir_workflow:

Non-sequential TIR lens design and optimization
===============================================

This example demonstrates a non-sequential workflow for designing and optimizing
a total internal reflection (TIR) lens for an illumination system. The complete
system is built programmatically using PyZemax, without loading a starting ZMX
file.

The workflow consists of three main steps:

**Step 1- Build and assess the starting TIR design**
    Build the TIR lens with an ideal Source Point and evaluate its starting performance.

**Step 2- Optimize for collimation**
    Replace the Source Point with a small set of Source Rays and optimize the lens for improved collimation.
    The rotational symmetry of the TIR lens allows a small number of representative rays to be used,
    reducing the ray-tracing time and speeding up the optimization. The optimized design is then evaluated
    with the original Source Point and compared with the starting design.

**Step 3- Evaluate with a measured LED source**
    Replace the ideal Source Point with a measured LED Source File and continue the optimization
    using a more realistic source distribution.

PyZemax is used for the main non-sequential workflow. Direct ZOS-API access is
used where the required functionality is not currently available through
PyZemax.
"""


# %%
# Imports and configuration
# -------------------------
# Import the required packages, configure PyZemax, and define the output directory.

import os
from pathlib import Path
import matplotlib.pyplot as plt
import ansys.zemax.opticstudio as zmx

# Configure PyZemax and show INFO-level messages during execution.
zmx.auto_configure(log_level="INFO")

# Specify an output directory to save the OpticStudio files generated in this example.
OUT = Path.cwd() / "Example 2"
OUT.mkdir(exist_ok=True)

###############################################################################
# Launch OpticStudio
# ------------------
#
# Launch a new OpticStudio instance in standalone mode.

zos = zmx.launch_zos()

###############################################################################
# Step 1: Build and assess the starting TIR design
# ------------------------------------------------
#
# In this step, create the non-sequential system and build the starting TIR lens
# using an ideal Source Point. Define the lens geometry, material, and source
# units, trace the rays through the system, and save the detector data as
# a baseline for comparison with the optimized design.

###############################################################################
# Create a non-sequential system
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# OpticStudio starts with a sequential system by default. Reset the system and
# switch to non-sequential mode to create the TIR lens.

opsys = zos.reset_system(mode="nsc")

###############################################################################
# Configure the System Explorer
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Set the material catalog, source and detector units, and wavelength.

# Find and activate a material catalog containing PMMA.
catalogs = opsys.system_data.material_catalogs
catalog = catalogs.find_catalog("PMMA", False)
catalog.activate()

# Set the source-power and detector-analysis units.
opsys.system_data.units.source_units = "W"
opsys.system_data.units.analysis_units = "W/mm^2"

# Define a single wavelength at 0.55 micron.
opsys.wavelengths[1].setdata(wavelength=0.55, weight=1.0)

###############################################################################
# Build the starting TIR lens
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Add a CPC that forms the main body of the TIR lens, followed by the entrance
# cutout, ideal Source Point, and a Detector Rectangle.

# Object 1: CPC forming the main body of the TIR lens.
# The CPC object is not currently wrapped by PyZemax, so its parameters are set using their native ZOS-API names.
cpc = opsys[1].change_type("CPC")
cpc.setdata(
    comment="TIR lens",
    RadialAperture=5,
    AngleDegrees=5,
    Length=12,
    IsVolume=True,
)

# Define the CPC as a volume before assigning the PMMA material.
cpc.setdata(material="PMMA", VolumeIndex=1.49175)

# Object 2: Standard Lens used to create the entrance cutout.
# Place the cutout inside the CPC using the non-sequential object nesting rule.
cutout = opsys.append("StandardLens")
cutout.setdata(
    comment="cutout",
    inside_object=1,
    z=-0.5,
    front_radius=0,
    front_clear_sdia=3,
    front_mech_sdia=3,
    thickness=4,
    back_radius=10,
    back_clear_sdia=3,
    back_mech_sdia=3,
)

# Object 3: Ideal Source Point used to represent the source in the starting design.
main_source = opsys.append("SourcePoint")
main_source.setdata(
    comment="main source",
    inside_object=2,
    z=0.5,
    power=1,
    cone_angle=80,
    num_analysis_rays=int(1E5),
    num_layout_rays=50,
)

# Object 4: Detector Rectangle used to record the output irradiance distribution.
# Position the detector relative to the Source Point and use ABSORB to stop rays after they reach the detector.
detector = opsys.append("DetectorRectangle")
detector.setdata(
    ref_object=3,
    z=20,
    material="ABSORB",
    x_half_width=20,
    y_half_width=20,
    num_x_pixels=201,
    num_y_pixels=201,
)

# Check the system for any warnings before tracing the rays.
status = opsys.check_current_status()
print("System status:", status or "OK (no warnings)")
print(
    "Elements OK:", len(opsys), "objects;",
    opsys.num_sources, "source(s),",
    opsys.num_detectors, "detector(s)"
)

###############################################################################
# Review and save the starting design
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Display the Non-Sequential Component Editor (NCE) as a table to review the
# starting system, then set the system title and save the design as a ZMX file.

opsys.tabulate(strip_zero_columns=True)

title = "TIR with Source Point - starting"
opsys.title = title
opsys.save(OUT / f"1- {title}.zmx")

###############################################################################
# Run the ray trace for the starting design
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Run a non-sequential ray trace for the starting TIR lens using the Source
# Point. Clear any existing detector data before tracing. Use a filter string to
# save only the rays that reach the detector to a ZRD file.

initial_trace = opsys.tools.run_nsc_ray_trace(
    num_cores="auto",
    clear_detectors=True,
    use_pol=False,
    split_rays=False,
    scatter_rays=False,
    rayfile=True,
    ray_filter=f"H{detector.number}",
    ignore_err=True,
    show_progress=False,
)

initial_metadata = initial_trace.metadata
print(
    "Ray trace: "
    f"total energy = {initial_metadata.total_energy:.6g~P}, "
    f"lost energy = {initial_metadata.lost_energy:.3g~P}"
)

opsys.save()

###############################################################################
# Save the detector data for the starting design
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Save the detector data from the Source Point ray trace for later comparison
# with the optimized design.

detector_data_before = detector.save_data(OUT / "2- Detector with Source Point - starting.DDR")

###############################################################################
# Step 2: Optimize for collimation
# --------------------------------
#
# In this step, add nine Source Rays spanning directions from 0 to 80 degrees
# to provide a small ray set for optimization. Define the CPC angle, back
# radius, and back conic as optimization variables, and build a merit function
# using individual NSRA operands to target a y-direction cosine of zero. Run a local
# optimization and compare the Source Ray propagation before and after
# optimization.
#
# After optimization, remove the temporary Source Rays and NSRA operands, and
# restore the Source Point. Trace the Source Point through the optimized TIR
# lens, then compare the detector flux per area and flux per solid angle before
# and after optimization in a 2x2 plot.

###############################################################################
# Add Source Rays for optimization
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Add nine Source Rays with directions from 0 to 80 degrees in 10-degree
# increments.

for angle in range(0, 90, 10):
    opsys.append("SourceRay").setdata(
        comment=f"Optimization ray: {angle} degrees",
        inside_object=2,
        z=0.5,
        tx=angle,
        power=1,
        num_analysis_rays=1,
        num_layout_rays=1,
    )

###############################################################################
# Define the optimization variables
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Set the CPC angle and the back radius and back conic of the entrance cutout
# as variables for optimization.
#
# Since the CPC object is not currently wrapped by PyZemax, use the native
# ZOS-API to make its angle variable. The Standard Lens parameters can be made
# variable directly using the PyZemax solver interface.

ZOSAPI = zos.ZOSAPI
nce = opsys.TheSystem.NCE
cpc_native = nce.GetObjectAt(1)
angle_cell = cpc_native.GetObjectCell(ZOSAPI.Editors.NCE.ObjectColumn.Par2)
angle_cell.MakeSolveVariable()

cutout.back_radius.solver.make_variable()
cutout.back_conic.solver.make_variable()

###############################################################################
# Build the merit function for collimation
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Build the merit function using the native ZOS-API. Add one NSRA operand for
# each Source Ray to evaluate the y-direction cosine of its last ray segment.
# A target value of zero drives the rays toward collimation.

def build_merit_function_step2(zos, opsys, clear_only=False):
    """Build or clear the Step 2 merit function using the native ZOS-API."""

    mfe = opsys.TheSystem.MFE
    mfe.DeleteAllRows()

    if clear_only:
        return

    ZOSAPI = zos.ZOSAPI

    # The nine Source Ray objects occupy NCE rows 5 through 13.
    for source_row in range(5, 14):
        operand = mfe.AddOperand()
        operand.ChangeType(ZOSAPI.Editors.MFE.MeritOperandType.NSRA)

        operand.GetCellAt(3).IntegerValue = source_row
        operand.GetCellAt(4).IntegerValue = 0   # Do not split rays
        operand.GetCellAt(5).IntegerValue = 0   # Ignore polarization
        operand.GetCellAt(6).IntegerValue = -1  # Evaluate the last ray segment
        operand.GetCellAt(7).IntegerValue = 5   # Y-direction cosine
        operand.Target = 0
        operand.Weight = 1


build_merit_function_step2(zos, opsys)

# Hide the Source Point layout rays so that only the nine Source Rays used for
# optimization are displayed in the saved design.
main_source.setdata(num_layout_rays=0)

# Save the starting design with the Source Rays and merit function.
title = "TIR with Source Rays - starting"
opsys.title = title
opsys.save(OUT / f"2- {title}.zmx")

###############################################################################
# Run a local optimization
# ^^^^^^^^^^^^^^^^^^^^^^^^
#
# Run a local optimization using the merit function based on NSRA operands to
# adjust the CPC angle, cutout back radius, and cutout back conic for improved
# collimation.

opsys.optimize(algorithm="damped least squares", cycles="auto")

# Save the optimized design with the Source Rays for comparison with the starting design.
title = "TIR with Source Rays - optimized"
opsys.title = title
opsys.save(OUT / f"2- {title}.zmx")

###############################################################################
# Compare the starting and optimized designs
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Display the starting and optimized designs side by side in shaded model,
# using the same Source Rays to show how the ray propagation changes after optimization.

zmx.visualize.static_draw_design_files(
    OUT,
    mode="shaded model",
    file_pattern="2- TIR with Source Rays*.zmx",
    nrows=1,
    titler=lambda _, opsys: opsys.title.replace(" - ", " [") + "]",
    header="TIR lens with Source Rays before and after optimization",
    show_progress=False,
    fletch_rays=True,
    ray_line_thickness="thick",
    opacity="50%",
    camera_elev=0,
    camera_azim=0,
    camera_roll=0,
    show=False,
)

###############################################################################
# Restore the Source Point for evaluation
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Remove the NSRA merit-function operands and the temporary Source Rays used
# for optimization. The optimized TIR lens can then be evaluated using the
# original Source Point.

build_merit_function_step2(zos, opsys, clear_only=True)

source_rays = list(opsys.filter_type("SourceRay"))
for source_ray in source_rays:
    opsys.remove(source_ray)

# Save the optimized design with the original Source Point.
title = "TIR with Source Point - optimized"
opsys.title = title
opsys.save(OUT / f"2- {title}.zmx")

###############################################################################
# Run the ray trace for the optimized design
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Run a non-sequential ray trace for the optimized TIR lens using the original
# Source Point. Clear any existing detector data before tracing. Use a filter string
# to save only the rays that reach the detector to a ZRD file.

optimized_trace = opsys.tools.run_nsc_ray_trace(
    num_cores="auto",
    clear_detectors=True,
    use_pol=False,
    split_rays=False,
    scatter_rays=False,
    rayfile=True,
    ray_filter=f"H{detector.number}",
    ignore_err=True,
    show_progress=False,
)

optimized_metadata = optimized_trace.metadata
print(
    "Ray trace: "
    f"total energy = {optimized_metadata.total_energy:.6g~P}, "
    f"lost energy = {optimized_metadata.lost_energy:.3g~P}"
)

###############################################################################
# Save the detector data for the optimized design
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Save the detector data from the optimized Source Point ray trace for
# comparison with the starting design.

detector_data_after = detector.save_data(OUT / "2- Detector with Source Point - optimized.DDR")

###############################################################################
# Compare the Source Point detector results
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Compare the detector results for the starting and optimized designs. Plot
# flux per area and flux per solid angle in separate figures, with the starting
# and optimized results shown side by side.

# Compare flux per area before and after optimization.
fig, axes = plt.subplots(nrows=1, ncols=2)

for ax, data, title in zip(axes, [detector_data_before, detector_data_after], ["Starting", "Optimized"]):
    fig.sca(ax)
    detector.plot_flux_data(
        fig=fig,
        from_file=data,
        data_type="flux / area",
        title=title,
        header=False,
        cmap="jet",
        show=False,
    )

fig.suptitle("Flux per area before and after optimization")
fig.tight_layout()
fig.savefig(OUT / "2- Detector with Source Point - Flux per Area.png", dpi=300, bbox_inches="tight")

# %%
# Compare flux per solid angle before and after optimization.
fig, axes = plt.subplots(nrows=1, ncols=2)

for ax, data, title in zip(axes, [detector_data_before, detector_data_after], ["Starting", "Optimized"]):
    fig.sca(ax)
    detector.plot_flux_data(
        fig=fig,
        from_file=data,
        data_type="flux / solid angle",
        title=title,
        header=False,
        cmap="jet",
        show=False,
    )

fig.suptitle("Flux per solid angle before and after optimization")
fig.tight_layout()
fig.savefig(OUT / "2- Detector with Source Point - Flux per Solid Angle.png", dpi=300, bbox_inches="tight")

###############################################################################
# Step 3: Evaluate with a measured LED source
# -------------------------------------------
#
# In this step, replace the ideal Source Point with a Source File and load the
# measured CREE LED source distribution. Configure and trace the measured source
# through the TIR lens, then build the merit function for a second optimization.
# Run the optimization and compare the final detector results before and after optimization.

###############################################################################
# Replace the Source Point with a Source File
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Replace the ideal Source Point with the CREE measured LED Source File. The
# source file contains one million rays. Increase the maximum number of Source
# File rays that can be loaded into memory so that ray randomization can be
# used.

opsys.system_data.nsc_settings.max_source_file_rays_in_memory = int(1E6) + 1000

sdf_file = "CREE_XTE_1M.SDF"

main_source = main_source.change_type("SourceFile").setdata(filepath=sdf_file)
main_source.setdata(
    num_analysis_rays=int(1E6),
    num_layout_rays=100,
    randomize=True,
)

# Save the starting design with the measured LED Source File.
title = "TIR with LED Source File - starting"
opsys.title = title
opsys.save(OUT / f"3- {title}.zmx")

###############################################################################
# Run the ray trace with the measured LED source
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Run a non-sequential ray trace with the measured LED Source File. Clear any
# existing detector data before tracing. Use a filter string to save only the rays
# that reach the detector to a ZRD file.

initial_trace = opsys.tools.run_nsc_ray_trace(
    num_cores="auto",
    clear_detectors=True,
    use_pol=False,
    split_rays=False,
    scatter_rays=False,
    rayfile=True,
    ray_filter=f"H{detector.number}",
    ignore_err=True,
    show_progress=False,
)

###############################################################################
# Save the detector data for the starting design
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Save the detector data from the measured LED Source File ray trace for later
# comparison with the optimized design.

detector_data_before = detector.save_data(OUT / "3- Detector with LED Source File - starting.DDR")

###############################################################################
# Build the merit function with optimization wizard
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Build the merit function using the Non-Sequential Optimization Wizard through
# the native ZOS-API. Configure the wizard to minimize the angular radius at the
# detector while maintaining a minimum flux of 0.8 W.

def build_merit_function_step3(zos, opsys, clear_only=False):
    """Build or clear the merit function used for the Step 3 optimization."""

    mfe = opsys.TheSystem.MFE
    mfe.DeleteAllRows()

    if clear_only:
        return

    wizard = mfe.NSCOptimizationWizard
    wizard.Initialize()

    # Clear all detector data before each ray trace.
    wizard.IsClearDataSettingsUsed = True
    wizard.ClearDetector = 0  # All detectors

    # Overwrite the current merit function and use an overall weight of 1.
    wizard.StartAt = 1
    wizard.IsOverwriteUsed = True
    wizard.OverallWeight = 1.0

    # Trace all active sources without splitting, scattering, or polarization.
    wizard.IsRaytraceSettingsUsed = True
    wizard.UseSource = 0  # All sources
    wizard.IsSplitRaysUsed = False
    wizard.IsScatterRaysUsed = False
    wizard.IsUsePolarizationUsed = False
    wizard.IsIgnoreErrorsUsed = True
    wizard.IsUseLightningTraceUsed = False

    # Minimize the angular radius at the detector while maintaining the
    # specified minimum flux.
    wizard.IsCriterionSettingsUsed = True
    wizard.UseDetector = 1
    wizard.Criterion = 3  # Angular radius
    wizard.Boundary = 0
    wizard.IsTargetSettingsUsed = True
    wizard.Target = 0.0
    wizard.IsMinimumFluxUsed = True
    wizard.MinimumFlux = 0.8

    # Apply the wizard settings and build the merit function.
    wizard.OK()


build_merit_function_step3(zos, opsys, clear_only=False)

opsys.save()

###############################################################################
# Run the second local optimization
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Run a local optimization using the merit function created with the
# Non-Sequential Optimization Wizard to improve collimation for the measured
# LED source. [REMEMBER TO CHANGE DURATION]

opsys.optimize(algorithm="damped least squares", duration="10 s")

# Save the optimized design with the measured LED Source File.
title = "TIR with LED Source File - optimized"
opsys.title = title
opsys.save(OUT / f"3- {title}.zmx")

###############################################################################
# Run the ray trace for the optimized design
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Run a non-sequential ray trace for the optimized TIR lens using the measured
# LED Source File. Clear any existing detector data before tracing. Use a ray
# filter to save only the rays that reach the detector to a ZRD file for later
# analysis.

optimized_trace = opsys.tools.run_nsc_ray_trace(
    num_cores="auto",
    clear_detectors=True,
    use_pol=False,
    split_rays=False,
    scatter_rays=False,
    rayfile=True,
    ray_filter=f"H{detector.number}",
    ignore_err=True,
    show_progress=False,
)

###############################################################################
# Save the detector data for the optimized design
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Save the detector data from the optimized LED Source File ray trace for
# comparison with the starting design.

detector_data_final = detector.save_data(OUT / "3- Detector with LED Source File - optimized.DDR")

###############################################################################
# Plot the final detector results
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Plot the flux per area and flux per solid angle for the optimized design with
# the measured LED Source File.

fig, axes = plt.subplots(nrows=1, ncols=2)

for ax, data_type, title in zip(
    axes,
    ["flux / area", "flux / solid angle"],
    ["Flux per area", "Flux per solid angle"],
):
    fig.sca(ax)
    detector.plot_flux_data(
        fig=fig,
        from_file=detector_data_final,
        data_type=data_type,
        title=title,
        header=False,
        cmap="jet",
        show=False,
    )

fig.suptitle("Detector results for the optimized TIR lens with LED Source File")
fig.tight_layout()


###############################################################################
# Visualize the final TIR lens
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Display the optimized TIR lens with rays from the measured LED Source File.

plotter = opsys.draw(
    title="Optimized TIR lens with LED Source File",
    color_by="object",
    cmap="Pastel1",
    surface_opacity=0.75,
    ray_max=100,
    ray_line_width=2,
    ray_color_by="segment",
    show_ray_read_progress=False,
    show=False,
)

# Display the interactive model without blocking gallery execution.
plotter.show(interactive_update=True, auto_close=False)
plt.show()

###############################################################################
# Close OpticStudio
# -----------------

zos.close()
