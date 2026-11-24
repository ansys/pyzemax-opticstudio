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
================================================

This example builds and optimizes a total internal reflection (TIR) lens for an illumination system. The complete
non-sequential system is created programmatically using PyZemax, without loading a starting ZMX file.

Step 1: Build and evaluate the initial TIR lens
Create the initial TIR lens system and evaluate its performance using an ideal Source Point.

    - Configure the system units, wavelength, and material catalog.
    - Add the CPC, entrance cutout, Source Point, and Detector Rectangle.
    - Trace the Source Point through the initial TIR lens.
    - Save the initial detector data for comparison after optimization.

Step 2: Optimize and evaluate the TIR lens
Optimize the TIR lens for improved collimation using individual Source Rays, then evaluate the optimized design using
the original Source Point.

    - Add nine Source Rays spanning directions from 0 to 80 degrees.
    - Define the CPC angle, back radius, and back conic as optimization variables.
    - Build a merit function of NSRA operands targeting a y-direction cosine of zero.
    - Run a local optimization.
    - Compare the Source Ray propagation before and after optimization.
    - Remove the temporary Source Rays and NSRA operands.
    - Trace the Source Point through the optimized TIR lens.
    - Compare the detector flux per area and flux per solid angle before and after optimization in a 2x2 grid.

Step 3: Replace the ideal source with a measured LED Source File
Replace the ideal Source Point with a measured LED source and further optimize the TIR lens for the realistic
source distribution.
    - Replace the Source Point with a Source File object.
    - Load and configure the measured LED source data.
    - Trace the measured source through the TIR lens.
    - Define the merit function and variables for the second optimization.
    - Run the second optimization.
    - Evaluate and compare the final detector results.


PyZemax is used for the main non-sequential workflow. Direct ZOS-API access is used where the required operation
is not currently available through a PyZemax wrapper.
"""


import os
from pathlib import Path
import matplotlib.pyplot as plt

import ansys.zemax.opticstudio as zmx

zmx.auto_configure(log_level="INFO")

OUT = Path.cwd() / "Example 2"
OUT.mkdir(exist_ok=True)

###############################################################################
# Launch OpticStudio
# ------------------
#
# Start OpticStudio in the standalone mode.

zos = zmx.launch_zos()

###############################################################################
# Step 1: Build and evaluate the initial TIR lens
# -----------------------------------------------

###############################################################################
# Create a non-sequential system
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Start a new non-sequential OpticStudio system.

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
# Build the initial TIR lens
# ^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Add the CPC, entrance cutout, ideal Source Point, and Detector Rectangle.

# Object 1: CPC representing the main body of the TIR lens.
# PyZemax does not currently provide a dedicated wrapper for this object type.
# Its parameters therefore use their native ZOS-API names.
cpc = opsys[1].change_type("CPC")
cpc.setdata(
    comment="TIR lens",
    RadialAperture=5,
    AngleDegrees=5,
    Length=12,
    IsVolume=True,
)
# The CPC must be defined as a volume before its material can be assigned.
cpc.setdata(material="PMMA", VolumeIndex =1)

# Object 2: Standard Lens used to create the entrance cutout.
# The inside_object setting places the cutout inside the CPC according to
# the non-sequential object-nesting rules.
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

# Object 3: Ideal point source used to evaluate the initial and optimized TIR lens designs.
main_source = opsys.append("SourcePoint")
main_source.setdata(
    comment="main source",
    inside_object=2,
    z=0.5,
    power=1,
    cone_angle = 80,
    num_analysis_rays=int(1E5),
    num_layout_rays=50
)

# Object 4: Rectangular detector used to evaluate the output distribution.
# The detector position is referenced to the Source Point.
# The ABSORB material prevents detected rays from propagating farther.
detector = opsys.append("DetectorRectangle")
detector.setdata(
    ref_object=3,
    z=20,
    material="ABSORB",
    x_half_width=20,
    y_half_width=20,
    num_x_pixels=100,
    num_y_pixels=100,
)

# Check the system before running the initial ray trace.
status = opsys.check_current_status()
print("System status:", status or "OK (no warnings)")
print("Elements OK:", len(opsys), "objects;", opsys.num_sources, "source(s),", opsys.num_detectors, "detector(s)")

###############################################################################
# Tabulate the starting system
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Display the Non-sequential Component Editor (NCE) in a table and save the starting system in a .zmx file.

opsys.tabulate(strip_zero_columns=True)

title = "TIR for Source Point - start"
opsys.title = title
opsys.save(OUT / f"1- {title}.zmx")

###############################################################################
# Raytracing with Source Point
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Trace the ideal source through the initial TIR lens and record the raytrace results.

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
# Save the initial detector results
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Save the detector data so it can be compared with the optimized design later.

detector_data_before = detector.save_data(OUT / "2- Detector with Source Point - initial.DDR")


###############################################################################
# Step 2: Add Source Rays for optimization
# --------------------------------
#
# Add nine Source Rays spanning 0 to 80 degrees for the first optimization.

# Add nine Source Rays spanning directions from 0 to
# 80 degrees. These provide a small, repeatable ray set for optimization.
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
# Vary the CPC angle, cutout back radius, and cutout back conic.

# Optimize the CPC angle together with the back radius and back conic of
# the entrance cutout.
#
# The CPC is a proxy object, so its angle must be set as variable using
# the native ZOS-API. The Standard Lens parameters use PyZemax solvers.

ZOSAPI = zos.ZOSAPI
nce = opsys.TheSystem.NCE
cpc_native = nce.GetObjectAt(1)
angle_cell = cpc_native.GetObjectCell(ZOSAPI.Editors.NCE.ObjectColumn.Par2)
angle_cell.MakeSolveVariable()

cutout.back_radius.solver.make_variable()
cutout.back_conic.solver.make_variable()

###############################################################################
# Build the Source Ray merit function
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Add NSRA operands that drive the sampled Source Rays toward collimation.

def build_merit_function_from_zosapi(zos, opsys, step, clear_only=False):
    """Add or clear NSRA operands in merit function used for optimization.

    When clear_only is False, one NSRA operand is added for each temporary
    Source Ray. Data=5 evaluates the ray's y-direction cosine, which is
    targeted to zero to drive the sampled rays toward collimation.

    When clear_only is True, all merit-function rows are removed.
    """
    mfe = opsys.TheSystem.MFE
    mfe.DeleteAllRows()

    if clear_only:
        return

    ZOSAPI = zos.ZOSAPI

    if step == 2:
        # The nine Source Ray objects occupy NSC rows 5 through 13.
        for source_row in range(5, 14):
            operand = mfe.AddOperand()
            operand.ChangeType(
                ZOSAPI.Editors.MFE.MeritOperandType.NSRA
            )

            operand.GetCellAt(3).IntegerValue = source_row
            operand.GetCellAt(4).IntegerValue = 0           # Do not split rays
            operand.GetCellAt(5).IntegerValue = 0           # Ignore polarization
            operand.GetCellAt(6).IntegerValue = -1          # Evaluate last segment
            operand.GetCellAt(7).IntegerValue = 5           # Y-direction cosine
            operand.Target = 0
            operand.Weight = 1

    if step ==3:
        wizard = mfe.NSCOptimizationWizard
        wizard.Initialize()

        # Clear data settings
        wizard.IsClearDataSettingsUsed = True
        wizard.ClearDetector = 0  # All

        # General settings
        wizard.StartAt = 1
        wizard.IsOverwriteUsed = True
        wizard.OverallWeight = 1.0

        # Raytrace settings
        wizard.IsRaytraceSettingsUsed = True
        wizard.UseSource = 0 # All

        wizard.IsSplitRaysUsed = False
        wizard.IsScatterRaysUsed = False
        wizard.IsUsePolarizationUsed = False
        wizard.IsIgnoreErrorsUsed = True
        wizard.IsUseLightningTraceUsed = False

        # Criteria settings
        wizard.IsCriterionSettingsUsed = True
        wizard.UseDetector = 1
        wizard.Criterion = 3 # Angular Radius
        wizard.Boundary = 0
        wizard.IsTargetSettingsUsed = True
        wizard.Target = 0.0
        wizard.IsMinimumFluxUsed = True
        wizard.MinimumFlux = 0.8

        # Build the merit function.
        wizard.OK()


# Add one NSRA operand for each Source Ray. Each operand targets a
# y-direction cosine of zero to drive the sampled rays toward collimation.
build_merit_function_from_zosapi(zos, opsys, step = 2, clear_only=False)

# Hide the Source Point layout rays so the saved designs display only
# the nine Source Rays used for optimization.
main_source.setdata(num_layout_rays=0)

# Save the initial design with the Source Rays and optimization setup.
title = "TIR for Source Rays - initial"
opsys.title = title
opsys.save(OUT / f"2- {title}.zmx")

###############################################################################
# Run a local optimization
# ^^^^^^^^^^^^^^^^^^^^^^^^
#
# Optimize the TIR lens using the temporary Source Rays.

opsys.optimize(algorithm="damped least squares", cycles="auto")

# Save the optimized design with the same Source Rays for comparison with the starting design.
title = "TIR for Source Rays - optimized"
opsys.title = title
opsys.save(OUT / f"2- {title}.zmx")

###############################################################################
# Compare Source Ray propagation
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Draw the starting and optimized saved designs with the same shaded-model settings.

# Plot the saved initial and optimized designs using the same shaded-model
# settings for a direct comparison of the Source Ray propagation.
zmx.visualize.static_draw_design_files(
    OUT,
    mode = "shaded model",
    file_pattern="2- TIR for Source Rays*.zmx",
    nrows=1,
    # titler = lambda _, opsys: opsys.title,
    titler = lambda _, opsys: opsys.title.replace(" - ", "\n"),
    header="Source Rays before and after optimization",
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
# Restore the Source Point evaluation setup
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Remove the temporary Source Rays and merit-function operands before evaluating the optimized design.

# Remove the Source Rays and NSRA operands used for optimization before
# evaluating the optimized design with the original Source Point.
build_merit_function_from_zosapi(zos, opsys, step = 2, clear_only=True)

source_rays = list(opsys.filter_type("SourceRay"))

for source_ray in source_rays:
    opsys.remove(source_ray)

title = "TIR for Source Point - optimized"
opsys.title = title
opsys.save(OUT / f"2- {title}.zmx")

###############################################################################
# Trace the optimized design with the Source Point
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Re-evaluate the optimized lens using the original ideal Source Point.

# Run a ray trace.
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

# Save the optimized detector data for comparison with the initial result.
detector_data_after = detector.save_data(OUT / "2- Detector with Source Point - optimized.DDR")

###############################################################################
# Compare Source Point detector results
# ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#
# Compare flux per area and flux per solid angle before and after optimization.

# Compare flux per area and flux per solid angle before and after
# optimization in a 2x2 grid.
fig, axes = plt.subplots(nrows=2, ncols=2)

plots = [
    (axes[0, 0], detector_data_before, "flux / area", "Before optimization"),
    (axes[0, 1], detector_data_after, "flux / area", "After optimization"),
    (axes[1, 0], detector_data_before, "flux / solid angle", "Before optimization"),
    (axes[1, 1], detector_data_after, "flux / solid angle", "After optimization"),
]

for ax, data, data_type, title in plots:
    fig.sca(ax)
    detector.plot_flux_data(
        fig=fig,
        from_file=data,
        data_type=data_type,
        title=title,
        header=False,
        cmap="jet",
        show=False,
    )

fig.suptitle("Source Point detector results")
fig.tight_layout()
fig.savefig(OUT / "2- Detector Results with Source Point.png", dpi=300,bbox_inches="tight")

###############################################################################
# Close OpticStudio
# -----------------

zos.close()
